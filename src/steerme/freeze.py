"""Freezing what the owner approved, and noticing that anyone but SteerMe touched it (phase 3, question 32, point 11).

An approval writes `charter-approval.json` next to the Charter: the status, the time, a hash of the approved text and
the commit it was approved from. The Charter changes only through `steer reject` with a note, never by hand. Any other
change, before or after the approval (unsaved, saved by someone else, or different from the hash), is found here and
stops the change. Phase 4 adds the plan to `SUBJECTS`.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

from steerme import store
from steerme.worktree import git

AUTHOR = ("SteerMe", "steerme@localhost")  # the only name SteerMe's own commits carry
_STATUS = re.compile(r"^\*\*Status:\*\* .*$", re.MULTILINE)
_DRAFT = re.compile(r"\*\*Status:\*\* draft v(\d+)")
_APPROVED = re.compile(r"\*\*Status:\*\* approved")


@dataclass(frozen=True)
class Subject:
    stage: str
    file: str  # what the owner approves
    record: str  # the approval, next to it
    what: str  # in the owner's words


SUBJECTS = {"charter": Subject("charter", "charter.md", "charter-approval.json", "the Charter")}


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def _dir(folder: Path, change_id: str) -> Path:
    return folder / ".steer" / change_id


def digest(text: str) -> str:
    return hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def version(text: str) -> int:
    """The round of a draft: `draft v2`."""
    found = _DRAFT.search(text)
    if not found:
        raise ValueError("the file has no 'Status: draft vN' line, so it is not a draft SteerMe made")
    return int(found[1])


def set_status(text: str, status: str) -> str:
    if not _STATUS.search(text):
        raise ValueError("the file has no Status line")
    return _STATUS.sub(lambda _: f"**Status:** {status}", text, count=1)


def read_record(folder: Path, change_id: str, stage: str) -> dict | None:
    path = _dir(folder, change_id) / SUBJECTS[stage].record
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def _commit(folder: Path, message: str, *paths: str) -> None:
    git(folder, "-c", f"user.name={AUTHOR[0]}", "-c", f"user.email={AUTHOR[1]}", "commit", "-q", "-m", message,
        "--", *paths)


def problem(folder: Path, change_id: str, stage: str) -> str | None:
    """Why this file (or its approval) cannot be trusted, or None. Nothing yet is fine."""
    subject = SUBJECTS[stage]
    where = f".steer/{change_id}"
    names = [f"{where}/{subject.file}", f"{where}/{subject.record}"]
    if not (folder / names[0]).is_file():
        dirty = git(folder, "status", "--porcelain", "--untracked-files=all", "--", *names).strip()
        if (folder / names[1]).is_file() or dirty:
            return (f"{subject.file} is missing (or was deleted by hand). {_cap(subject.what)} "
                    f"changes only through steer reject with a note")
        return None
    if git(folder, "status", "--porcelain", "--untracked-files=all", "--", *names).strip():
        return (f"{subject.file} (or its approval) was changed by hand and not saved. {_cap(subject.what)} "
                f"changes only through steer reject with a note")
    for name in names:
        if (folder / name).is_file():
            who = git(folder, "log", "-1", "--format=%ae", "--", name).strip()
            if who != AUTHOR[1]:
                return (f"{Path(name).name} was saved by someone other than SteerMe ({who or 'nobody'}). "
                        f"{_cap(subject.what)} changes only through steer reject with a note")
    record = read_record(folder, change_id, stage)
    if record is None and _APPROVED.search((folder / names[0]).read_text(encoding="utf-8")):
        return (f"{subject.file} says it is approved, but its approval record {subject.record} is gone, so nobody can "
                f"tell what was approved")
    if record and digest((folder / names[0]).read_text(encoding="utf-8")) != record["sha256"]:
        return f"{subject.file} was changed after you approved it, so it is no longer what you approved"
    return None


def freeze(folder: Path, change_id: str, stage: str) -> dict:
    """The owner approves: the status says so, and the hash, time and commit are kept and committed together."""
    subject = SUBJECTS[stage]
    where = _dir(folder, change_id)
    draft_commit = git(folder, "rev-parse", "--short", "HEAD").strip()
    old = (where / subject.file).read_text(encoding="utf-8")
    number = version(old)
    text = set_status(old, f"approved (v{number})")
    (where / subject.file).write_text(text, encoding="utf-8", newline="\n")
    record = {"stage": stage, "file": subject.file, "version": number, "approved_at": store.now(),
              "sha256": digest(text), "draft_commit": draft_commit}
    (where / subject.record).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n")
    names = [f".steer/{change_id}/{subject.file}", f".steer/{change_id}/{subject.record}"]
    git(folder, "add", "--", *names)
    _commit(folder, f"{change_id}: {stage} approved (v{number})", *names)
    return record


def thaw(folder: Path, change_id: str, stage: str) -> None:
    """The owner rejects what was approved: it is a draft again, and the approval is gone."""
    subject = SUBJECTS[stage]
    where = _dir(folder, change_id)
    record = read_record(folder, change_id, stage)
    if record is None:
        raise ValueError(f"{subject.what} of {change_id} is not approved")
    text = set_status((where / subject.file).read_text(encoding="utf-8"),
                      f"draft v{record['version']} (rejected, being rewritten)")
    (where / subject.file).write_text(text, encoding="utf-8", newline="\n")
    names = [f".steer/{change_id}/{subject.file}", f".steer/{change_id}/{subject.record}"]
    git(folder, "rm", "-q", "--", names[1])
    git(folder, "add", "--", names[0])
    _commit(folder, f"{change_id}: {stage} approval withdrawn", *names)
