"""`steer show / approve / reject`: the owner's three moves on what SteerMe wrote for approval (phase 3, question 12).

Written for the Charter; the plan in phase 4 adds its own entry to `freeze.SUBJECTS` and to `CHECKLISTS`.
`show` prints the file with the questions to ask yourself, `approve` freezes it (status, time, hash, commit), and
`reject` needs a note: the writer then edits only what the note is about (`charter.py`). Each of them is an
intervention with its wait time (the store records that when the change leaves its checkpoint). Nothing here calls an
agent.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from steerme import charter, engine, freeze, log, secrets, store

CHECKLISTS = {"charter": charter.checklist}


def _subject(change: sqlite3.Row) -> freeze.Subject:
    """What the owner decides on: the Charter, from the stage that writes it onwards (phase 4 adds the plan)."""
    if store.STAGES.index(change["stage"]) < store.STAGES.index("charter"):
        raise ValueError(f"{change['id']} has no Charter yet (it is at {change['stage']}); steer run {change['id']}")
    return freeze.SUBJECTS["charter"]


def _trusted(folder: Path, change_id: str, subject: freeze.Subject) -> None:
    """Refuse when anyone but SteerMe touched the file, before or after the approval: the change stops here."""
    if why := freeze.problem(folder, change_id, subject.stage):
        log.error(f"{subject.file} was touched by someone else: {why}", change=change_id)
        raise ValueError(f"{change_id} stops here: {why}. Undo that change in {folder} (git restore for an unsaved "
                         "one, git revert for a saved one); then try again")


def _text(folder: Path, change_id: str, subject: freeze.Subject) -> str:
    path = folder / ".steer" / change_id / subject.file
    if not path.is_file():
        raise ValueError(f"{change_id} has no {subject.what} yet; steer run {change_id}")
    return path.read_text(encoding="utf-8")


def show(db: sqlite3.Connection, change_id: str, folder: Path) -> str:
    change = store.get_change(db, change_id)
    change_id = change["id"]
    subject = _subject(change)
    text = _text(folder, change_id, subject)
    _trusted(folder, change_id, subject)
    record = freeze.read_record(folder, change_id, subject.stage)
    waiting = store.open_intervention(db, change_id)
    out = [text.rstrip("\n"), ""]
    if record:
        out.append(f"Approved {record['approved_at'][:16].replace('T', ' ')} UTC (v{record['version']}), fingerprint "
                   f"{record['sha256'][:12]}. Not happy? Until planning starts: "
                   f"steer reject {change_id} \"what to change\"")
        return "\n".join(out)
    out += [CHECKLISTS[subject.stage](change_id), ""]
    if change["status"] == "human-checkpoint" and waiting and waiting["kind"] == "approval":
        out += [f"Looks right:        steer approve {change_id}",
                f"Something to change: steer reject {change_id} \"what to change\""]
    else:
        out.append(f"This is a draft and {change_id} is {change['status']}: steer run {change_id} goes on.")
    return "\n".join(out)


def approve(db: sqlite3.Connection, change_id: str, folder: Path) -> str:
    change_id = store.get_change(db, change_id)["id"]
    done: list[dict] = []

    def freeze_it(change: sqlite3.Row) -> None:
        if change["stage"] not in freeze.SUBJECTS:
            raise ValueError(f"approving {change['stage']} is not built yet")
        subject = freeze.SUBJECTS[change["stage"]]
        _text(folder, change_id, subject)
        _trusted(folder, change_id, subject)
        # A record already there, and trusted, means an earlier approval froze it but the store did not move: finish it.
        earlier = freeze.read_record(folder, change_id, subject.stage)
        done.append(earlier or freeze.freeze(folder, change_id, subject.stage))

    engine.approve(db, change_id, during=freeze_it)
    record = done[0]
    return (f"{change_id} · approved (v{record['version']}) and frozen, fingerprint {record['sha256'][:12]}. "
            f"Planning is next: steer run {change_id}")


def reject(db: sqlite3.Connection, change_id: str, folder: Path, note: str) -> str:
    """The owner says what is wrong. The stage runs again and edits only that (the caller then runs it)."""
    note = (note or "").strip()
    if not note:
        raise ValueError("a rejection needs a note: steer reject ID \"what should change\"")
    if kinds := sorted(set(secrets.find(note).values())):
        raise ValueError(f"the note looks like it holds a secret ({', '.join(kinds)}); nothing was saved")
    change = store.get_change(db, change_id)
    change_id, waiting = change["id"], store.open_intervention(db, change_id)

    def check(stage: str) -> None:
        if stage not in freeze.SUBJECTS:
            raise ValueError(f"rejecting {stage} is not built yet")
        _trusted(folder, change_id, freeze.SUBJECTS[stage])

    def withdraw(now: sqlite3.Row) -> None:  # already approved: it is a draft again
        approved = store.STAGES[store.STAGES.index(now["stage"]) - 1]
        check(approved)
        freeze.thaw(folder, change_id, approved)

    if change["status"] == "human-checkpoint" and waiting is not None and waiting["kind"] == "approval":
        engine.reject(db, change_id, note, during=lambda now: check(now["stage"]))
        stage = change["stage"]
    else:  # approved, and planning has not started
        stage = engine.reopen(db, change_id, note, during=withdraw)
    count = charter.rejections(db, change_id)
    after = ("SteerMe will ask you questions first, because editing did not get it right"
             if count > charter.REWRITE_ROUNDS else "the writer edits only what you named")
    return f"{change_id} · {stage} rejected (rejection {count}): {after}."
