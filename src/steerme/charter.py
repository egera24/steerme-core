"""The Charter: the spec the owner approves. A writer settles every gap the Prompt Factory listed, from the project, by
asking the owner one question at a time, or as an assumption; a script checks the format before the owner sees it.

The writer answers in one of four ways (a `json` block, and for a Charter a `<charter>` block): a question, a proposed
split, "the answer changed the whole idea" (the change goes back to the Prompt Factory), or the Charter. What the owner
answered and decided is saved in `charter-questions.json` and committed at once, so a closed window or a failure loses
nothing and `steer run` asks the open question again.
"""

from __future__ import annotations

import html
import json
import re
import sqlite3
import sys
import threading
from functools import partial

from steerme import charter_check, engine, freeze, initial_prompt, log, prompt_factory, prompting, secrets, store
from steerme.config import Config
from steerme.engine import Back, Context, Done, Wait
from steerme.gates import Parked

QUESTIONS_FILE, CHARTER_FILE = "charter-questions.json", "charter.md"
APPROVAL_FILE = freeze.SUBJECTS["charter"].record
REWRITE_ROUNDS = 1  # rejections that get an edit; from the next one the writer asks questions first (question 12)
MAX_ROUNDS = 12  # writer calls in one run: a stop against a writer that never finishes, not a limit on questions
ANSWER_WAIT = 30 * 60  # seconds the terminal waits for the owner before the question is kept for later
_CHARTER = re.compile(r"<charter>\n?(.*?)</charter>", re.DOTALL)


def template_version() -> str:
    return prompting.template_version(Config.kit / "prompts", "charter")


def checklist(change_id: str) -> str:
    """The four things to look at before deciding (question 12): shown above the choice."""
    return ("Before you decide:\n"
            "  1. Does the Summary match what you asked for?\n"
            "  2. Is the scope right: what it does, and what it leaves out?\n"
            "  3. Do the criteria say what you expect, errors included?\n"
            "  4. Are the assumptions fine? Would you answer any of them differently?")


def rejections(db: sqlite3.Connection, change_id: str) -> int:
    """How often the owner rejected the Charter (a draft, or one already approved)."""
    return db.execute("SELECT COUNT(*) FROM events WHERE change_id = ? AND stage = 'charter' "
                      "AND reason LIKE 'rejected: %'", (change_id,)).fetchone()[0]


def ask_owner(text: str) -> str | None:
    """Show a question in the terminal and wait for one line. None: nobody is there, so the question is kept."""
    if not sys.stdin or not sys.stdin.isatty():
        return None
    print(text, flush=True)
    print("> ", end="", flush=True)
    box: list[str] = []

    def read() -> None:
        try:
            box.append(sys.stdin.readline())
        except (OSError, ValueError):
            box.append("")

    reader = threading.Thread(target=read, daemon=True)
    reader.start()
    reader.join(ANSWER_WAIT)
    return (box[0].strip() or None) if box and not reader.is_alive() else None


# --- what the owner has answered, saved ---------------------------------------------------------------------------

def _load(ctx: Context) -> dict:
    if ctx.exists(QUESTIONS_FILE):
        return json.loads(ctx.read(QUESTIONS_FILE))
    return {"asked": [], "split": None, "restarts": 0}


def _save(ctx: Context, state: dict, message: str) -> None:
    ctx.write(QUESTIONS_FILE, json.dumps(state, indent=2, ensure_ascii=False) + "\n")
    ctx.save(message)


def _answered(state: dict) -> set[str]:
    return {item["id"] for item in state["asked"] if item["answer"]}


def _secret_stop(ctx: Context, what: str) -> Wait:
    return Wait(f"{what} seems to hold a secret; nothing was saved. steer run {ctx.change['id']} asks it again",
                "answer")


def _form_for(form: str, part: dict, parent: str, number: int, total: int) -> str:
    """The form of a later part: the owner's own form, with this part's title and a note saying where it comes from."""
    head, _, rest = form.partition("\n")
    prefix = head[2:].split(":", 1)[0] if ":" in head else None
    title = f"# {prefix}: {part['title']}" if prefix else f"# {part['title']}"
    note = (f"Split from {parent}: this is part {number} of {total}, {part['title']} ({part['summary']}). The whole "
            f"request is above; the Charter of {parent} says what part 1 covers.")
    links = "## Links, screenshots, logs"
    rest = rest.rstrip("\n")
    rest = rest.replace(links, f"{links}\n{note}", 1) if links in rest else f"{rest}\n\n{links}\n{note}"
    return f"{title}\n{rest}\n"


def _split_off(ctx: Context, state: dict) -> None:
    """Part 1 stays; every later part becomes a change of its own that waits until the owner starts it."""
    split, form = state["split"], ctx.read("initial-prompt.md")
    project = store.get_project(ctx.db, ctx.change["project"])
    parts = split["parts"]
    for number, part in enumerate(parts, 1):
        if number == 1 or number - 1 <= len(split["created"]):
            continue
        new_id = initial_prompt.create(ctx.db, project, part["title"], ctx.change["type"])
        initial_prompt.draft_path(new_id).write_text(_form_for(form, part, ctx.change["id"], number, len(parts)),
                                                     encoding="utf-8", newline="\n")
        split["created"].append(new_id)
        _save(ctx, state, f"part {number} became {new_id}")
        log.info(f"split: part {number} of {len(parts)} became {new_id}", change=ctx.change["id"])


def _ask_pending(ctx: Context, state: dict) -> Wait | None:
    """Put every open question to the owner, one at a time. Nobody there: it waits, and `steer run` asks it again."""
    change_id = ctx.change["id"]
    for item in state["asked"]:
        if item["answer"] is not None:
            continue
        number = item["id"].split("-")[1]
        given = ask_owner(f"{change_id} · question {number}: {item['question']}\n  (why it matters: {item['why']})")
        if given is None:
            return Wait(f"question {item['id']}: {item['question']}", "answer")
        if secrets.find(given):
            return _secret_stop(ctx, "your answer")
        item["answer"] = given
        _save(ctx, state, f"question {item['id']} answered")
    split = state["split"]
    if split and split["accepted"] is None:
        parts = "\n".join(f"  {n}. {p['title']}" + (" (this change keeps it)" if n == 1 else
                                                     " (becomes its own change, which waits until you start it)")
                          + f" — {p['summary']}" for n, p in enumerate(split["parts"], 1))
        given = ask_owner(f"{change_id} · this looks like {len(split['parts'])} separate jobs ({split['why']}). "
                          f"Split it?\n{parts}\n  Answer yes or no.")
        if given is None:
            return Wait("split? yes or no", "answer")
        if secrets.find(given):
            return _secret_stop(ctx, "your answer")
        if given.lower() not in ("yes", "y", "no", "n"):
            return Wait(f"split? the answer must be yes or no, not '{given[:20]}'", "answer")
        split["accepted"] = given.lower() in ("yes", "y")
        _save(ctx, state, "split " + ("agreed" if split["accepted"] else "declined"))
    if split and split["accepted"]:
        _split_off(ctx, state)  # also on a later run: it makes only the parts that are not made yet
    return None


# --- the writer ---------------------------------------------------------------------------------------------------

def _gaps(pf: dict) -> list[tuple[str, str]]:
    return [(f"G-{n}", f"{g['gap']} ({g['why']})") for n, g in enumerate(pf["current"]["gaps"], 1)]


def _split_text(state: dict) -> str:
    split = state["split"]
    if split is None:
        return ("No split has been proposed. Only if the request is really two or more separate jobs that each work on "
                "their own, propose one (status `split`), once.")
    if not split["accepted"]:
        return "The owner declined a split. Write one Charter for everything, and do not propose a split again."
    later = "\n".join(f"- {new}: {part['title']} — {part['summary']}"
                      for new, part in zip(split["created"], split["parts"][1:], strict=True))
    return (f"The owner agreed to a split. This change keeps part 1, {split['parts'][0]['title']}, and only that. "
            f"These parts are now changes of their own; name each, with its id, in Out of scope, with the source "
            f"(you):\n{later}")


def _prompt(state: dict, pf: dict, pf_md: str, revision: str = "") -> str:
    gaps = "\n".join(f"- {gap}: {text}" for gap, text in _gaps(pf)) or "(none were listed)"
    said = "\n\n".join(f"{item['id']} (about {item['gap']}): {item['question']}\nThe owner answered: {item['answer']}"
                       for item in state["asked"] if item["answer"]) or "(no questions asked yet)"
    again = ("The idea has already changed once after an answer, so do not use `restart` again."
             if state["restarts"] else "")
    return prompting.render(Config.kit / "prompts", "charter", "read-only", rules=False, context=pf_md, gaps=gaps,
                            answers=said, split=_split_text(state), restart=again, revision=revision)


# --- after a rejection: an edit, not a rewrite ------------------------------------------------------------------------

def _previous(ctx: Context) -> tuple[str, list[str]] | None:
    """The Charter as it stands, without its top and its revision log, and the log's lines: None unless the owner
    rejected it."""
    if not (ctx.note and ctx.exists(CHARTER_FILE)):
        return None
    text = ctx.read(CHARTER_FILE)
    start = text.find("\n## Summary")
    if start < 0:
        raise Parked("charter.md has no Summary section, so SteerMe cannot edit it; "
                     "it changes only through steer reject")
    body, _, written = text[start + 1:].partition("\n## Revision log\n")
    return body.rstrip("\n") + "\n", [line for line in written.splitlines() if line.strip()]


def _ask_first(state: dict, rejected: int) -> bool:
    """From the rejection after the rewrites, the writer asks first (once an answer is in, it may write)."""
    return rejected > REWRITE_ROUNDS and not any(
        item["answer"] and item.get("round") == rejected + 1 for item in state["asked"])


_IDS = ("Keep every criterion's id: never renumber one and never reuse one. A criterion that no longer applies "
        "stays as one line, `AC-3 retired: why`; a new criterion gets the next free number. Do not write a "
        "Revision log: SteerMe adds it, and shows the owner what changed, found by a script.")


def _revision_text(note: str, previous: str, rejected: int, ask: bool) -> str:
    head = (f"### The owner rejected the Charter\n\nThe owner read the Charter below and rejected it (rejection "
            f"{rejected}). Their words, exactly (use their wording where they gave some):\n\n<owner-rejection>\n"
            f"{html.escape(note, quote=False)}\n</owner-rejection>\n\nThe Charter as it stands:\n\n"
            f"<current-charter>\n{previous}</current-charter>\n\n")
    if ask:
        return head + (f"The owner has now rejected the Charter {rejected} times, and editing it did not get it right: "
                       "do not rewrite it yet. Ask the owner what is wrong, one question at a time (status `question`, "
                       "gap `new`), in plain words, starting with what the words above leave unclear. When you "
                       "understand, write the Charter again; this time you may change more than the words above name, "
                       f"where the owner's answers need it. {_IDS}")
    if rejected > REWRITE_ROUNDS:
        return head + (f"The owner answered your questions above. Now write the Charter again; you may change more "
                       f"than the words above name, where the answers need it. {_IDS}")
    return head + ("Edit it; do not rewrite it. Change only the parts the owner's words are about, and copy every "
                   "other line exactly as it is. If the words are too vague to act on, ask one question (status "
                   f"`question`, gap `new`). {_IDS}")


def _log_line(number: int, note: str, found: charter_check.Changes) -> str:
    said = " ".join(note.split()).replace('"', "'")
    said = said if len(said) <= 160 else said[:157] + "..."
    where = ", ".join(found.sections) + (f" ({', '.join(found.ids)})" if found.ids else "")
    return f'- v{number}, {store.now()[:10]}: you said "{said}"; changed {where}.'


def _fields(control: dict, names: tuple[str, ...], errors: list[str]) -> None:
    errors += [f"{name}: missing" for name in names if name not in control]
    errors += [f"{name}: unknown field" for name in control if name not in names]
    errors += [f"{name}: must be some text" for name in names if name in control and name not in ("parts", "gaps")
               and name != "status" and not (isinstance(control[name], str) and control[name].strip())]


def _check_reply(text: str, state: dict, listed: list[str], previous: str | None = None,
                 ask_first: bool = False) -> tuple[tuple[dict, str | None] | None, list[str]]:
    """(the control block and the Charter text, errors). Never repairs anything. `previous` is the Charter the owner
    rejected, `ask_first` that the writer must ask a question before it writes one again."""
    try:
        control = prompt_factory.parse_answer(text)
    except ValueError as exc:
        return None, [str(exc)]
    errors: list[str] = []
    status = control.get("status")
    body = None
    if status == "question":
        _fields(control, ("status", "gap", "question", "why"), errors)
        if control.get("gap") not in (*listed, "new"):
            errors.append(f"gap: must be one of {', '.join(listed)} or new")
    elif status == "split":
        _fields(control, ("status", "why", "parts"), errors)
        parts = control.get("parts")
        if state["split"] is not None:
            errors.append("status: a split was already decided; do not propose one again")
        if not isinstance(parts, list) or len(parts) < 2 or not all(
                isinstance(p, dict) and set(p) == {"title", "summary"} and all(
                    isinstance(v, str) and v.strip() for v in p.values()) for p in parts):
            errors.append("parts: a split needs at least two parts, each with a title and a summary; part 1 stays here")
    elif status == "restart":
        _fields(control, ("status", "reason"), errors)
    elif status == "charter":
        _fields(control, ("status", "gaps"), errors)
        found = _CHARTER.findall(text)
        if not found:
            errors.append("the Charter must be inside <charter> ... </charter>")
        else:
            body = found[-1].strip("\n") + "\n"
            problems, assumptions = charter_check.check(body)
            errors += problems
            errors += charter_check.settled(control.get("gaps"), listed, _answered(state), assumptions)
            if re.search(r"^## Revision log", body, re.MULTILINE):
                errors.append("Revision log: SteerMe writes it; leave the section out")
            if ask_first:
                errors.append("the owner has rejected the Charter twice or more: ask the owner a question (status "
                              "`question`, gap `new`) before you write it again")
            elif previous is not None and not problems:
                errors += charter_check.kept(previous, body)
                if not charter_check.changes(previous, body).sections:
                    errors.append("the Charter did not change, but the owner asked for a change")
    else:
        errors.append("status: must be question, split, restart or charter")
    return ((control, body), errors) if not errors else (None, errors)


def _header(ctx: Context, pf: dict) -> str:
    number = rejections(ctx.db, ctx.change["id"]) + 1
    return (f"# {ctx.change['id']}: {ctx.change['title']}\n\n**Status:** draft v{number}\n\n"
            f"**Judged by the Prompt Factory** (AI-made; yours where marked): {prompt_factory.values_line(pf)}\n\n")


def run(ctx: Context) -> Done | Wait | Back:
    state = _load(ctx)
    pf, pf_md = json.loads(ctx.read(prompt_factory.JSON_FILE)), ctx.read(prompt_factory.PROMPT_FILE)
    listed = [gap for gap, _ in _gaps(pf)]
    previous, rejected = _previous(ctx), rejections(ctx.db, ctx.change["id"])
    for _ in range(MAX_ROUNDS):
        if wait := _ask_pending(ctx, state):
            return wait
        ask = previous is not None and _ask_first(state, rejected)
        revision = _revision_text(ctx.note, previous[0], rejected, ask) if previous else ""
        check = partial(_check_reply, state=state, listed=listed, previous=previous[0] if previous else None,
                        ask_first=ask)
        _, (control, body) = prompt_factory.ask_checked(
            ctx, _prompt(state, pf, pf_md, revision), check, template_version())
        status = control["status"]
        if status == "charter":
            text = _header(ctx, pf) + body
            if previous:  # an edit: say what changed, found by a script, and add the round to the log
                found = charter_check.changes(previous[0], body)
                written = [*previous[1], _log_line(rejected + 1, ctx.note, found)]
                text += "\n## Revision log\n" + "\n".join(written) + "\n"
                print(f"What changed in draft v{rejected + 1}, after you said: {ctx.note}")
                print("\n".join([*found.lines, ""]))
            ctx.write(CHARTER_FILE, text)
            print(text + "\n" + checklist(ctx.change["id"]))
            return Done()
        if status == "question":
            number = len(state["asked"]) + 1
            state["asked"].append({"id": f"Q-{number}", "gap": control["gap"], "question": control["question"].strip(),
                                   "why": control["why"].strip(), "answer": None, "round": rejected + 1})
            _save(ctx, state, f"question Q-{number} asked")
        elif status == "split":
            state["split"] = {"why": control["why"].strip(), "parts": control["parts"], "accepted": None, "created": []}
            _save(ctx, state, "a split is proposed")
        else:
            if state["restarts"]:
                raise Parked("an answer changed the whole idea again after the Prompt Factory looked a second time; "
                             "look at the request yourself (steer judge, or the form) before going on")
            state["restarts"] += 1
            _save(ctx, state, "an answer changed the idea")
            return Back("prompt-factory", control["reason"].strip())
    raise Parked(f"the Charter writer was stopped after {MAX_ROUNDS} rounds of questions in one run; "
                 "steer run goes on")


engine.REGISTRY["charter"] = engine.Stage(id="charter", run=run, writes=(CHARTER_FILE,),
                                          maybe=(QUESTIONS_FILE, APPROVAL_FILE), approval=True)
