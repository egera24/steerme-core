"""The stage engine: one shape for every stage, a written table of allowed moves, and stops that survive the process.

A stage reads files from `.steer/<id>/` in the change's worktree, does its job, writes files, and says what happened:
`Done`, `Wait` (it needs the owner: a question or an approval) or, by raising `gates.Parked`, a stop with a reason. The
engine commits the files on `steer/<id>`, moves the change in the store, records every agent call and enforces the
caps.
A change runs by itself until it needs the owner. It then waits, saved in the store, and `steer run` goes on from there,
also after a restart. Own table-driven engine, no framework (DECISIONS, 2026-12-11).
"""

from __future__ import annotations

import hashlib
import sqlite3
import sys
import traceback
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from steerme import freeze, lock, log, records, runner, store, watch
from steerme.config import Project
from steerme.gates import Budget, Parked
from steerme.personas import Persona, Team
from steerme.worktree import git

# What each stage may do at most; a call gets the lower of this and the persona's role. The phase that builds a stage
# confirms its level (phase 3: the first four read only, and the runner commits their files).
NEEDS = {"initial-prompt": "read-only", "prompt-factory": "read-only",
         "agent-workshop": "read-only", "devils-advocate": "read-only", "charter": "read-only",
         "planitarium": "read-only", "decomposer": "read-only", "forge": "edit", "guardian": "read-only",
         "assembler": "edit", "gatekeeper": "edit", "sage": "read-only"}
# Stages that nothing builds yet and that a change simply passes (phase 7 builds them; the Prompt Factory records
# whether each would run).
OPTIONAL = {"agent-workshop", "devils-advocate"}
# Every allowed move of the status. `running` to `running` is the next stage; a change leaves `human-checkpoint` for
# `queued` when the owner approves or rejects, and for `running` when the owner answered.
STATUS_MOVES = frozenset({
    ("queued", "running"), ("queued", "closed"),
    ("running", "running"), ("running", "queued"), ("running", "human-checkpoint"), ("running", "parked"),
    ("running", "closed"),
    ("human-checkpoint", "queued"), ("human-checkpoint", "running"), ("human-checkpoint", "closed"),
    ("parked", "running"), ("parked", "closed"),
})
# A stage may move to the next one, stay, or step back here (an answer that changes the whole idea; a wrong request;
# the owner rejects what he approved, before the next stage started: `reopen`).
STEPS_BACK = frozenset({("charter", "prompt-factory"), ("prompt-factory", "initial-prompt"),
                        ("planitarium", "charter")})
REGISTRY: dict[str, Stage] = {}  # the stage modules add themselves here


@dataclass(frozen=True)
class Done:
    """The stage did its job."""


@dataclass(frozen=True)
class Wait:
    """The stage needs the owner: `answer` (a question; `steer run` asks it again) or `approval`."""

    reason: str
    kind: str = "answer"


@dataclass(frozen=True)
class Back:
    """The stage found that an earlier one must run again (an answer that changes the whole idea). Only the steps back
    in `STEPS_BACK` are allowed; the earlier stage runs at once."""

    stage: str
    reason: str


@dataclass(frozen=True)
class Stage:
    id: str
    run: Callable[[Context], Done | Wait | Back]
    writes: tuple[str, ...] = ()  # files in `.steer/<id>/` it must have made when it is done
    maybe: tuple[str, ...] = ()  # files it may make, and need not (a saved question)
    approval: bool = False  # when it is done the owner approves before the change moves on
    when: Callable[[Context], bool] | None = None  # False: this change skips the stage


@dataclass
class Report:
    change: str
    stage: str
    status: str
    message: str

    def __str__(self) -> str:
        return f"{self.change} · {self.stage} · {self.status}: {self.message}"


@dataclass
class Asked:
    done: runner.Outcome
    warnings: list[str]
    problem: str | None  # why this must stop, in SteerMe's own words

    @property
    def result(self):
        return self.done.result

    @property
    def text(self) -> str:
        return self.done.result.text


@dataclass
class Context:
    db: sqlite3.Connection
    change: sqlite3.Row
    stage: Stage
    folder: Path  # the change's worktree
    project: Project
    team: Team
    budget: Budget
    note: str | None = None  # the owner's note that sent this stage back
    warnings: list[str] = field(default_factory=list)

    @property
    def dir(self) -> Path:
        return self.folder / ".steer" / self.change["id"]

    def exists(self, name: str) -> bool:
        return (self.dir / name).is_file()

    def read(self, name: str) -> str:
        if not self.exists(name):
            raise ValueError(f"no such file: {name}")
        return (self.dir / name).read_text(encoding="utf-8")

    def write(self, name: str, text: str) -> None:
        if name not in (*self.stage.writes, *self.stage.maybe):
            raise Parked(f"{self.stage.id} tried to write {name}, which it did not declare")
        self.dir.mkdir(parents=True, exist_ok=True)
        (self.dir / name).write_text(text, encoding="utf-8", newline="\n")

    def save(self, message: str) -> None:
        """Commit what the stage wrote so far, so a later stop or crash does not lose it (an answer of the owner)."""
        _commit(self, f"{self.change['id']}: {message}")

    def call(self, prompt: str, *, persona: str | None = None, version: str | None = None,
             session: str | None = None, previous: dict | None = None) -> Asked:
        """One agent call for this stage: recorded, counted against the caps, and parked when a cap is hit."""
        self.budget.check()
        try:
            who = self.team.pick(self.stage.id, self.project.personas, persona)
            asked = ask(self.db, self.change["id"], self.stage.id, NEEDS[self.stage.id], self.team, who, prompt,
                        self.folder, self.project, session=session, previous=previous, version=version)
        except ValueError as exc:  # no persona for the stage, or SteerMe refused to start the tool
            raise Parked(f"the call could not start: {exc}") from exc
        self.warnings += asked.warnings
        for attempt in asked.done.attempts:
            self.budget.spend(attempt.result, f"{self.stage.id}: {attempt.persona.name}")
        if asked.problem:
            raise Parked(asked.problem)
        return asked


def worktree_of(change_id: str) -> Path:
    return store.home() / "wt" / change_id


def ask(db: sqlite3.Connection, change_id: str, stage: str, need: str, team: Team, persona: Persona, prompt: str,
        folder: Path, project: Project, *, session: str | None = None, previous: dict | None = None,
        version: str | None = None) -> Asked:
    """One call with a persona: watched, recorded with its full record, and its session kept. Used by every caller."""
    read_only = need == "read-only"
    before, main = watch.snapshot(folder), watch.remote_head(folder, project.base)
    try:
        done = runner.call(team, persona, need, prompt, folder, session=session, previous=previous, stage=stage)
    except ValueError as exc:  # SteerMe refused to start the tool
        log.warn(f"call refused: {persona.name}, {exc}", change=change_id)
        raise
    changed = read_only and watch.snapshot(folder) != before
    after_main = watch.remote_head(folder, project.base)
    moved = main is not None and after_main is not None and after_main != main
    run_id, heard = uuid.uuid4().hex, []
    for number, attempt in enumerate(done.attempts):
        result, who = attempt.result, attempt.persona
        ok = result.ok and not changed
        _log_attempt(change_id, attempt)
        call_id = store.record_call(
            db, change_id, stage=stage, persona=who.name, persona_sha=who.fingerprint,
            setup_sha=store.save_setup(db, result.loaded) if result.loaded else None,
            tool=who.tool, lab=who.lab, provider=who.provider, model=result.model or who.model,
            effort=None if result.effort_ignored else who.effort, role=need,
            run_id=run_id, session_id=result.session_id, started_at=attempt.started_at,
            seconds=result.seconds, ttft_ms=result.ttft_ms, turns=result.turns, tokens_in=result.tokens_in,
            tokens_out=result.tokens_out, tokens_cache_read=result.tokens_cache_read,
            tokens_cache_write=result.tokens_cache_write, startup_tokens=result.startup_tokens,
            outcome="ok" if ok else result.error if result.error in ("timeout", "quota") else "failed",
            error=result.error, error_status=result.status, incomplete=1 if result.incomplete else None,
            fallback_from=persona.name if number else None, prompt_version=version,
            prompt_sha=hashlib.sha256(prompt.encode()).hexdigest())
        heard += records.save(db, change_id, call_id, prompt, result)
    last = done.attempts[-1]
    if last.result.session_id and (last.result.ok or last.result.error == "timeout"):
        store.save_session(db, last.result.session_id, change_id, persona=last.persona.name, tool=last.persona.tool,
                           role=need, folder=folder, totals=last.result.totals)
    for warning in done.warnings:
        log.warn(warning, change=change_id)
    problem = None
    if changed or moved:
        problem = (f"the agent changed the project folder, which a read-only call must not do; check {folder}"
                   if changed else f"'{project.base}' on the remote moved while the agent was working; "
                                   "check who moved it")
        log.error(problem, change=change_id)
    elif done.park:
        problem = done.park
        log.warn(f"needs you: {done.park}", change=change_id)
    return Asked(done, [*done.warnings, *heard], problem)


def _log_attempt(change_id: str, attempt: runner.Attempt) -> None:
    result, who = attempt.result, attempt.persona
    text = f"{who.name} ({who.tool}, {result.model or who.model}), {result.seconds:.0f} s"
    if result.ok:
        log.info(f"call ok: {text}, tokens {result.tokens_in} in, {result.tokens_out} out", change=change_id)
    else:
        # The tool's own message stays out, except here: for `setup` it is SteerMe's.
        why = f"setup: {result.message}" if result.error == "setup" else result.error
        log.warn(f"call failed: {text}, {why}", change=change_id)


def _after(stage: str) -> str | None:
    order = store.STAGES
    return order[order.index(stage) + 1] if stage in order and order.index(stage) + 1 < len(order) else None


def move(db: sqlite3.Connection, change_id: str, *, status: str, stage: str | None = None,
         outcome: str | None = None, kind: str | None = None, note: str | None = None,
         ask: str | None = None) -> None:
    """Every move the engine makes goes through the table. (`steer change set` stays free: it is the owner's hand.)"""
    change = store.get_change(db, change_id)
    if (change["status"], status) not in STATUS_MOVES:
        raise ValueError(f"{change['id']}: a move from {change['status']} to {status} is not allowed")
    if stage and stage not in (change["stage"], _after(change["stage"])) \
            and (change["stage"], stage) not in STEPS_BACK:
        raise ValueError(f"{change['id']}: a move from {change['stage']} to {stage} is not allowed")
    store.set_state(db, change["id"], stage=stage, status=status, outcome=outcome, kind=kind, note=note, ask=ask)


def approve(db: sqlite3.Connection, change_id: str, *, during: Callable[[sqlite3.Row], None] | None = None) -> None:
    """The owner says yes. The change moves to the next stage and waits for `steer run`.

    `during(change)` runs under the lock, once the change is known to wait for this, and before anything moves: it may
    refuse (ValueError) or freeze the file (`approval.py`).
    """
    change_id = store.get_change(db, change_id)["id"]
    with lock.change_lock(change_id):
        change, waiting = store.get_change(db, change_id), store.open_intervention(db, change_id)
        if change["status"] != "human-checkpoint" or waiting is None or waiting["kind"] != "approval":
            raise ValueError(f"{change_id} is not waiting for an approval")
        if during:
            during(change)
        move(db, change_id, stage=_after(change["stage"]), status="queued", kind="approval",
             note=f"{change['stage']} approved")
        log.info(f"{change['stage']} approved", change=change_id)


def reject(db: sqlite3.Connection, change_id: str, note: str, *,
           during: Callable[[sqlite3.Row], None] | None = None) -> None:
    """The owner says no, with the reason. The same stage runs again and sees the note."""
    if not note.strip():
        raise ValueError("a rejection needs a note: what should change?")
    change_id = store.get_change(db, change_id)["id"]
    with lock.change_lock(change_id):
        change, waiting = store.get_change(db, change_id), store.open_intervention(db, change_id)
        if change["status"] != "human-checkpoint" or waiting is None or waiting["kind"] != "approval":
            raise ValueError(f"{change_id} is not waiting for an approval")
        if during:
            during(change)
        move(db, change_id, status="queued", kind="approval", note=f"rejected: {note.strip()}")
        log.info(f"{change['stage']} rejected", change=change_id)


def reopen(db: sqlite3.Connection, change_id: str, note: str, *,
           during: Callable[[sqlite3.Row], None] | None = None) -> str:
    """The owner rejects what was approved, while the next stage has not started: the approved stage is a draft again,
    queued, and sees the note. Returns that stage. (The next stage has started once a call or a finished stage is
    there.)"""
    if not note.strip():
        raise ValueError("a rejection needs a note: what should change?")
    change_id = store.get_change(db, change_id)["id"]
    with lock.change_lock(change_id):
        change = store.get_change(db, change_id)
        now = change["stage"]
        back = store.STAGES[store.STAGES.index(now) - 1] if now != store.STAGES[0] else None
        if back not in freeze.SUBJECTS or (now, back) not in STEPS_BACK or change["status"] == "closed":
            raise ValueError(f"{change_id} is at {now} ({change['status']}); there is nothing to reject")
        later = store.STAGES[store.STAGES.index(now):]
        marks = ",".join("?" * len(later))
        started = db.execute(
            f"SELECT 1 FROM calls WHERE change_id = ? AND stage IN ({marks}) UNION ALL SELECT 1 FROM events "
            f"WHERE change_id = ? AND stage IN ({marks}) AND reason = 'done'", (change_id, *later, change_id, *later)
        ).fetchone()
        if started or change["status"] != "queued" or store.open_intervention(db, change_id):
            raise ValueError(f"{now} has started on {change_id} ({change['status']}), so {back} can no longer be "
                             "rejected here; what the plan does to it is decided in phase 4")
        if during:
            during(change)
        move(db, change_id, status="running", note=f"reopening {back}")
        move(db, change_id, stage=back, status="running", note=f"rejected: {note.strip()}")
        move(db, change_id, status="queued")
        log.info(f"{back} rejected after its approval", change=change_id)
        return back


def run(db: sqlite3.Connection, change_id: str, *, folder: Path, project: Project, team: Team,
        stages: dict[str, Stage] | None = None, one_stage: bool = False) -> Report:
    """Run a change from where it stands until it needs the owner, ends, or (`one_stage`) has done one stage."""
    stages = REGISTRY if stages is None else stages
    change_id = store.get_change(db, change_id)["id"]
    with lock.change_lock(change_id):
        fresh = _begin(db, change_id)  # True: the last run did not finish its stage
        ran = None
        while True:
            change = store.get_change(db, change_id)
            name, stage = change["stage"], stages.get(change["stage"])
            if stage is None:
                if name not in OPTIONAL:
                    move(db, change_id, status="queued")
                    return Report(change_id, name, "queued", f"no module for {name} yet")
                _pass(db, change_id, name, "not built")
                continue
            ctx = Context(db, change, stage, folder, project, team, Budget(project.caps),
                          note=_note(db, change_id, name))
            try:
                if stage.when and not stage.when(ctx):
                    _pass(db, change_id, name, "skipped")
                    continue
                if one_stage and ran:
                    move(db, change_id, status="queued")
                    return Report(change_id, name, "queued",
                                  f"{ran} is done; steer run {change_id} goes on with {name}")
                if reason := _disagreement(ctx, stages, fresh):
                    raise Parked(reason)
                fresh = False
                result = stage.run(ctx)
                missing = [w for w in stage.writes if not ctx.exists(w)]
                if isinstance(result, Done) and missing:
                    raise Parked(f"{name} finished without writing {', '.join(missing)}")
            except Parked as exc:
                _say(ctx)
                return _park(db, ctx, str(exc))
            except Exception as exc:  # the message may hold anything, so the log gets the kind and the place only
                _say(ctx)
                place = traceback.extract_tb(exc.__traceback__)[-1]
                return _park(db, ctx, f"{name} crashed: {type(exc).__name__} at {Path(place.filename).name}:"
                                      f"{place.lineno}")
            _say(ctx)
            if isinstance(result, Back):
                _commit(ctx, f"{change_id}: {name} goes back to {result.stage}")
                move(db, change_id, stage=result.stage, status="running", note=result.reason)
                log.warn(f"{name} goes back to {result.stage}: {result.reason}", change=change_id)
                continue
            if isinstance(result, Wait):
                _commit(ctx, f"{change_id}: {name} is waiting")
                move(db, change_id, status="human-checkpoint", ask=result.kind, note=result.reason)
                log.warn(f"needs you: {result.reason}", change=change_id)
                return Report(change_id, name, "human-checkpoint",
                              f"{result.reason}" + (f"; steer run {change_id} asks it again" if result.kind == "answer"
                                                    else f"; steer approve {change_id}"))
            _commit(ctx, f"{change_id}: {name}")
            move(db, change_id, status="running", note="done")
            log.info(f"{name} done", change=change_id)
            if stage.approval:
                move(db, change_id, status="human-checkpoint", ask="approval", note=f"{name} is ready for you")
                log.warn(f"needs you: {name} is ready for your approval", change=change_id)
                return Report(change_id, name, "human-checkpoint",
                              f"{name} is ready; steer approve {change_id}, "
                              f"or steer reject {change_id} \"what to change\"")
            nxt = _after(name)
            if nxt is None:
                move(db, change_id, status="queued")
                return Report(change_id, name, "queued", f"{name} is done and no stage follows it")
            move(db, change_id, stage=nxt, status="running", note=f"after {name}")
            ran = name


def _say(ctx: Context) -> None:
    """What the stage noticed on the way (a backup was used, a secret was masked), also when it then stops."""
    for line in ctx.warnings:
        print(f"warning: {line}", file=sys.stderr)


def _begin(db: sqlite3.Connection, change_id: str) -> bool:
    """Take the change from where it stopped. Returns whether its last run was cut off or parked mid-stage."""
    change, waiting = store.get_change(db, change_id), store.open_intervention(db, change_id)
    status, stage = change["status"], change["stage"]
    if status == "closed":
        raise ValueError(f"{change_id} is closed")
    if status == "queued":
        move(db, change_id, status="running")
        return False
    if status == "running":  # nobody holds the lock, so the last run died
        log.warn(f"resuming {stage}: the last run was cut off", change=change_id)
        return True
    if status == "parked":
        move(db, change_id, status="running", kind="unpark")
        return True
    if waiting is not None and waiting["kind"] == "answer":
        move(db, change_id, status="running", kind="answer")
        return False
    what = f"your approval of {stage}: steer approve {change_id}, or steer reject {change_id} \"note\"" \
        if waiting is None or waiting["kind"] == "approval" else "you"
    raise ValueError(f"{change_id} is waiting for {what}")


def _pass(db: sqlite3.Connection, change_id: str, stage: str, why: str) -> None:
    move(db, change_id, status="running", note=why)  # the event names the stage that was passed
    nxt = _after(stage)
    if nxt is None:
        raise ValueError(f"{change_id}: no stage follows {stage}")
    move(db, change_id, stage=nxt, status="running", note=f"after {stage}")


def _note(db: sqlite3.Connection, change_id: str, stage: str) -> str | None:
    """The owner's note of the last rejection, until this or an earlier stage is done again."""
    upto = store.STAGES[:store.STAGES.index(stage) + 1]
    marks = ",".join("?" * len(upto))
    row = db.execute(
        "SELECT reason FROM events WHERE change_id = ? AND stage = ? AND reason LIKE 'rejected: %' AND id > "
        f"COALESCE((SELECT MAX(id) FROM events WHERE change_id = ? AND stage IN ({marks}) AND reason = 'done'), 0) "
        "ORDER BY id DESC LIMIT 1", (change_id, stage, change_id, *upto)).fetchone()
    return row[0].removeprefix("rejected: ") if row else None


def _park(db: sqlite3.Connection, ctx: Context, reason: str) -> Report:
    change_id = ctx.change["id"]
    move(db, change_id, status="parked", note=reason)
    log.error(reason, change=change_id) if "crashed" in reason or "disagree" in reason else log.warn(
        f"needs you: {reason}", change=change_id)
    return Report(change_id, ctx.change["stage"], "parked", f"{reason}; steer run {change_id} tries again")


def _disagreement(ctx: Context, stages: dict[str, Stage], fresh: bool) -> str | None:
    """Do git and the store agree? Before a stage starts. Leftovers of a run that was cut off are cleaned."""
    change_id, folder = ctx.change["id"], ctx.folder
    where = f".steer/{change_id}"
    branch = git(folder, "rev-parse", "--abbrev-ref", "HEAD").strip()
    if branch != f"steer/{change_id}":
        return f"the folder of {change_id} is on branch {branch}, not steer/{change_id}; they disagree"
    mine = {f"{where}/{n}" for n in (*ctx.stage.writes, *ctx.stage.maybe)}
    by_hand, strays = [], []
    for line in git(folder, "status", "--porcelain", "--untracked-files=all", "--", where).splitlines():
        code, path = line[:2], line[3:].strip('"')
        if fresh and path in mine:  # the stage's own, left by a run that did not finish
            if code == "??":
                (folder / path).unlink()
            else:
                git(folder, "checkout", "-q", "HEAD", "--", path)
        elif code == "??":
            strays.append(path)
        else:
            by_hand.append(path)
    if by_hand:
        return f"changed by hand, which only steer reject may do: {', '.join(by_hand)}; they disagree"
    if strays:
        return f"files that SteerMe did not make are in the change's folder: {', '.join(strays)}; they disagree"
    for stage_id in freeze.SUBJECTS:  # saved by someone else, or different from what the owner approved
        if why := freeze.problem(folder, change_id, stage_id):
            return f"{why}; they disagree"
    kept = set(git(folder, "ls-tree", "-r", "--name-only", "HEAD", "--", where).splitlines())
    for row in ctx.db.execute("SELECT DISTINCT stage FROM events WHERE change_id = ? AND reason = 'done'",
                              (change_id,)):
        for name in stages[row[0]].writes if row[0] in stages else ():
            if f"{where}/{name}" not in kept:
                return f"the store says {row[0]} is done, but git has no {name} on steer/{change_id}; they disagree"
    return None


def _commit(ctx: Context, message: str) -> bool:
    """Commit what the stage wrote, and only that. Nothing to commit is no commit, so a re-run never doubles one."""
    where = f".steer/{ctx.change['id']}"
    names = [f"{where}/{n}" for n in (*ctx.stage.writes, *ctx.stage.maybe) if (ctx.folder / where / n).is_file()]
    if not names:
        return False
    git(ctx.folder, "add", "--", *names)
    if not git(ctx.folder, "status", "--porcelain", "--", *names).strip():
        return False
    git(ctx.folder, "-c", "user.name=SteerMe", "-c", "user.email=steerme@localhost", "commit", "-q", "-m", message,
        "--", *names)
    return True
