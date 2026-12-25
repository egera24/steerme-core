"""The Initial Prompt: the owner's form for a change, the check on it (no AI), and the first stage of the pipeline.

`steer new` writes the form for the change's type into a draft, the owner fills it in, and the stage checks it: no
secret in it (question 15) and every required field filled. Only then the cleaned form (no hints, no empty fields) is
written to `.steer/<id>/initial-prompt.md` and committed; before that no agent and no commit has seen the text. The
draft lives in `~/.steer/drafts/`, outside the worktree, so a half-filled form is not a stray file of the change (the
engine compares git and the store at every stage start).
"""

from __future__ import annotations

import hashlib
import os
import re
import shlex
import shutil
import sqlite3
import subprocess
from pathlib import Path

from steerme import config, engine, log, secrets, store, worktree
from steerme.config import Config
from steerme.engine import Context, Done, Wait
from steerme.gates import Parked
from steerme.worktree import Worktree

PRIORITIES = ("now", "soon", "later")
_HINT = re.compile(r"<!--.*?-->", re.DOTALL)
_UNKNOWN = re.compile(r"unknown\.?", re.IGNORECASE)


def _templates() -> Path:
    return Config.kit / "templates" / "initial-prompt"


def draft_path(change_id: str) -> Path:
    return store.home() / "drafts" / f"{change_id}.md"


def template(kind: str, title: str) -> str:
    """The form for a type: its own fields, then the ending every form has."""
    if kind not in store.TYPES:
        raise ValueError(f"unknown type '{kind}'; use one of: {', '.join(store.TYPES)}")
    form = (_templates() / f"{kind}.md").read_text(encoding="utf-8")
    ending = (_templates() / "_footer.md").read_text(encoding="utf-8")
    return (form + ending).replace("<title>", title)


def required(kind: str) -> list[str]:
    """The fields marked `*` in the type's own form. They come from the template, not from the owner's copy of it."""
    lines = (_templates() / f"{kind}.md").read_text(encoding="utf-8").splitlines()
    return [line[3:].strip().removesuffix("*").strip() for line in lines if line.startswith("## ")
            and line.rstrip().endswith("*")]


def parse(text: str) -> tuple[str, list[tuple[str, str]]]:
    """The title and the (field, answer) pairs, with the hints gone. `## Priority: soon` is the field Priority."""
    title, sections, current = "", [], None
    for line in _HINT.sub("", text).replace("\r\n", "\n").split("\n"):
        if not title and line.startswith("# "):
            title = line[2:].strip().removesuffix("*").strip()
        elif line.startswith("## "):
            name = line[3:].strip().removesuffix("*").strip()
            inline = re.fullmatch(r"(Priority)\s*:\s*(.*)", name, re.IGNORECASE)
            if inline and current is not None:  # drop the footer's divider line before `## Priority:`
                while current[1] and not current[1][-1].strip():
                    current[1].pop()
                if current[1] and current[1][-1].strip() == "---":
                    current[1].pop()
            name, first = (inline[1], [inline[2]]) if inline else (name, [])
            current = (name, first)
            sections.append(current)
        elif current is not None:
            current[1].append(line)
    return title, [(name, "\n".join(body).strip()) for name, body in sections]


def _empty(answer: str) -> bool:
    return not answer.strip() or bool(_UNKNOWN.fullmatch(answer.strip()))


def problems(text: str, kind: str) -> list[str]:
    """What is wrong with the form, in the owner's words. It never changes or repairs an answer."""
    answers = {name.lower(): answer for name, answer in parse(text)[1]}
    found = [f"{name} is empty" for name in required(kind) if _empty(answers.get(name.lower(), ""))]
    priority = answers.get("priority", "")
    if not _empty(priority) and priority.strip().lower() not in PRIORITIES:
        found.append("Priority must be now, soon or later")
    return found


def clean(text: str) -> str:
    """What the agents read: the title and the fields that have an answer. Hints and empty fields are gone."""
    title, sections = parse(text)
    out = [f"# {title}"]
    for name, answer in sections:
        if name.lower() == "priority":
            answer = answer.strip().lower() or "soon"
        elif name.lower() == "advanced":  # "Other personas:" with nothing after it is empty
            answer = "\n".join(line.strip() for line in answer.split("\n")
                               if re.match(r"[^:\n]+:\s*\S", line) and not _empty(line.split(":", 1)[1]))
        if not _empty(answer):
            out.append(f"\n## {name}\n{answer}")
    return "\n".join(out) + "\n"


def leaks(text: str) -> list[tuple[int, str]]:
    """(line, kind) of every secret in the text. Never the value: the text must not reach the screen or the log."""
    found = set()
    for value, kind in secrets.find(text).items():
        at = text.find(value)
        while at != -1:
            found.add((text.count("\n", 0, at) + 1, kind))
            at = text.find(value, at + 1)
    return sorted(found)


def _marker(change_id: str) -> Path:
    return draft_path(change_id).with_suffix(".ok")


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def accept_false_alarm(change_id: str) -> list[tuple[int, str]]:
    """The owner says the flagged text is no secret. It holds for this exact text only: any edit looks at it again."""
    text = draft_path(change_id).read_text(encoding="utf-8")
    flagged = leaks(text)
    if not flagged:
        raise ValueError(f"nothing in the form of {change_id} looks like a secret, so there is no false alarm to "
                         "accept")
    _marker(change_id).write_text(_hash(text), encoding="utf-8")
    log.warn(f"false alarm accepted for the form: {', '.join(f'line {n} ({kind})' for n, kind in flagged)}",
             change=change_id)
    return flagged


def _accepted(change_id: str, text: str) -> bool:
    marker = _marker(change_id)
    return marker.is_file() and marker.read_text(encoding="utf-8") == _hash(text)


def create(db: sqlite3.Connection, project: sqlite3.Row, title: str, kind: str) -> str:
    """The id, the branch, the worktree and the draft of a new change. If anything fails, nothing is left behind."""
    title = " ".join(title.split())
    if not title:
        raise ValueError("give the change a title")
    if kinds := sorted(set(secrets.find(title).values())):
        raise ValueError(f"the title looks like it holds a secret ({', '.join(kinds)}); nothing was created. "
                         "Write the title without it")
    clone = Path(project["path"])
    base = config.load_project(project["name"], "", clone).base
    taken = worktree.taken_numbers(clone, project["key"], base)
    change_id = store.add_change(db, project["key"], title, type=kind, taken=taken)
    wt = Worktree(clone, engine.worktree_of(change_id).parent, change_id, base)
    try:
        wt.prepare()
        draft = draft_path(change_id)
        draft.parent.mkdir(parents=True, exist_ok=True)
        draft.write_text(template(kind, title), encoding="utf-8", newline="\n")
    except BaseException:
        try:
            wt.drop()
        except RuntimeError:
            pass
        store.set_state(db, change_id, outcome="cancelled", note="could not be created")
        raise
    return change_id


def open_editor(path: Path) -> None:
    """Open the form in the owner's editor ($VISUAL, $EDITOR, or Notepad) and wait until it is closed."""
    chosen = (os.environ.get("VISUAL") or "").strip() or (os.environ.get("EDITOR") or "").strip() or "notepad"
    parts = shlex.split(chosen, posix=os.name != "nt")
    command = [p[1:-1] if len(p) > 1 and p[0] == p[-1] and p[0] in "\"'" else p for p in parts]  # Windows keeps quotes
    if not command:
        command = ["notepad"]
    exe = shutil.which(command[0]) or command[0]
    try:
        subprocess.run([exe, *command[1:], str(path)], check=False)
    except OSError as exc:
        raise ValueError(f"could not start the editor '{command[0]}' ({exc.strerror}); the form is at {path}") from exc


def run(ctx: Context) -> Done | Wait:
    change_id, path = ctx.change["id"], draft_path(ctx.change["id"])
    if not path.is_file():
        raise Parked(f"the form of {change_id} is not at {path}")
    kind = ctx.change["type"]
    if kind not in store.TYPES:
        raise Parked(f"{change_id} has no type, so its form cannot be checked")
    text = path.read_text(encoding="utf-8")
    flagged = leaks(text)
    if flagged and not _accepted(change_id, text):
        where = ", ".join(f"line {n} ({what})" for n, what in flagged)
        return Wait(f"the form seems to hold a secret: {where}. Nothing was committed or sent. Take it out "
                    f"(steer form {change_id} opens the form), or if it is not a secret: "
                    f"steer form {change_id} --false-alarm", "answer")
    if wrong := problems(text, kind):
        return Wait(f"the form is not complete: {'; '.join(wrong)}. Your text is kept; steer form {change_id} "
                    "opens it", "answer")
    ctx.write("initial-prompt.md", clean(text))
    return Done()


engine.REGISTRY["initial-prompt"] = engine.Stage(id="initial-prompt", run=run, writes=("initial-prompt.md",))
