"""The local store: one SQLite file for every project (`~/.steer/steer.db`).

It holds changes and their state, one row per agent call, and every time a human had to act. Prompts and answers are
not in here but in the call's record (`records.py`).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
from collections.abc import Collection, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

# Stage ids and their order: docs/pipeline.md#stage-names.
STAGES = ("initial-prompt", "prompt-factory", "agent-workshop", "devils-advocate", "charter",
          "planitarium", "decomposer", "forge", "guardian", "assembler", "gatekeeper", "sage")
STATUSES = ("queued", "running", "human-checkpoint", "parked", "closed")
OUTCOMES = ("merged", "rejected", "cancelled")
KINDS = ("approval", "answer", "unpark", "manual-fix")
TYPES = ("feature", "bug", "design-gap", "maintenance", "not-sure")
STOPPED = {"human-checkpoint": "approval", "parked": "unpark"}  # waiting on the owner -> usual kind
GROUPINGS = {"stage": "stage", "persona": "persona", "session": "session_id"}

# Never edit a released migration; add the next one. Statements are split on ";".
MIGRATIONS = (
    """
    CREATE TABLE projects (
        key TEXT PRIMARY KEY, name TEXT NOT NULL UNIQUE, path TEXT NOT NULL,
        next_number INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL);
    CREATE TABLE changes (
        id TEXT PRIMARY KEY, project TEXT NOT NULL REFERENCES projects(key), number INTEGER NOT NULL,
        type TEXT, title TEXT NOT NULL, stage TEXT NOT NULL,
        status TEXT NOT NULL CHECK (status IN ('queued','running','human-checkpoint','parked','closed')),
        outcome TEXT CHECK (outcome IN ('merged','rejected','cancelled')),
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
        UNIQUE (project, number), CHECK ((status = 'closed') = (outcome IS NOT NULL)));
    CREATE TABLE "groups" (
        id INTEGER PRIMARY KEY, change_id TEXT NOT NULL REFERENCES changes(id), name TEXT NOT NULL,
        branch TEXT, stage TEXT NOT NULL, status TEXT NOT NULL, UNIQUE (change_id, name));
    CREATE TABLE tasks (
        id INTEGER PRIMARY KEY, group_id INTEGER NOT NULL REFERENCES "groups"(id), title TEXT NOT NULL,
        status TEXT NOT NULL, rounds INTEGER NOT NULL DEFAULT 0);
    CREATE TABLE calls (
        id INTEGER PRIMARY KEY, change_id TEXT NOT NULL REFERENCES changes(id),
        group_id INTEGER REFERENCES "groups"(id), task_id INTEGER REFERENCES tasks(id), stage TEXT NOT NULL,
        persona TEXT, provider TEXT, model TEXT, effort TEXT, role TEXT, run_id TEXT NOT NULL, session_id TEXT,
        started_at TEXT NOT NULL, seconds REAL NOT NULL, ttft_ms INTEGER, turns INTEGER,
        tokens_in INTEGER, tokens_out INTEGER, tokens_cache_read INTEGER, tokens_cache_write INTEGER, tps REAL,
        outcome TEXT NOT NULL CHECK (outcome IN ('ok','failed','timeout','quota','fallback')),
        fallback_from TEXT, prompt_version TEXT, prompt_sha TEXT, cost_usd REAL);
    CREATE TABLE interventions (
        id INTEGER PRIMARY KEY, change_id TEXT NOT NULL REFERENCES changes(id),
        kind TEXT CHECK (kind IN ('approval','answer','unpark','manual-fix')),
        asked_at TEXT NOT NULL, answered_at TEXT, note TEXT);
    CREATE TABLE events (
        id INTEGER PRIMARY KEY, change_id TEXT NOT NULL REFERENCES changes(id), at TEXT NOT NULL,
        stage TEXT NOT NULL, status TEXT NOT NULL, outcome TEXT, reason TEXT)
    """,
    """
    CREATE TABLE sessions (
        session_id TEXT PRIMARY KEY, change_id TEXT NOT NULL REFERENCES changes(id),
        task_id INTEGER REFERENCES tasks(id), persona TEXT NOT NULL, provider TEXT NOT NULL, role TEXT NOT NULL,
        folder TEXT NOT NULL, totals TEXT, created_at TEXT NOT NULL, last_used TEXT NOT NULL,
        status TEXT NOT NULL CHECK (status IN ('open','closed')));
    ALTER TABLE calls ADD COLUMN error TEXT;
    ALTER TABLE calls ADD COLUMN error_status INTEGER;
    ALTER TABLE calls ADD COLUMN startup_tokens INTEGER
    """,
    # What was called `provider` is the tool; the new `provider` is who served the model.
    """
    ALTER TABLE calls RENAME COLUMN provider TO tool;
    ALTER TABLE calls DROP COLUMN cost_usd;
    ALTER TABLE calls ADD COLUMN lab TEXT;
    ALTER TABLE calls ADD COLUMN provider TEXT;
    ALTER TABLE calls ADD COLUMN persona_sha TEXT;
    ALTER TABLE calls ADD COLUMN setup_sha TEXT;
    ALTER TABLE sessions RENAME COLUMN provider TO tool;
    CREATE TABLE setups (sha TEXT PRIMARY KEY, loaded TEXT NOT NULL, first_seen TEXT NOT NULL)
    """,
    """
    ALTER TABLE calls ADD COLUMN record TEXT;
    ALTER TABLE calls ADD COLUMN record_sha TEXT;
    CREATE TABLE findings (
        id INTEGER PRIMARY KEY, call_id INTEGER NOT NULL REFERENCES calls(id), kind TEXT NOT NULL,
        fingerprint TEXT NOT NULL, key_id TEXT NOT NULL, times INTEGER NOT NULL, at TEXT NOT NULL)
    """,
    # A call stopped before its tool's last event: its output tokens are too low (adapters/claude.py).
    "ALTER TABLE calls ADD COLUMN incomplete INTEGER",
    # One row per knowledge-base search (`recall.py`): counts and note paths, never the words searched for.
    """
    CREATE TABLE recalls (
        id INTEGER PRIMARY KEY, change_id TEXT NOT NULL REFERENCES changes(id), at TEXT NOT NULL,
        seconds REAL NOT NULL,
        outcome TEXT NOT NULL CHECK (outcome IN ('ok','none','unavailable','failed','timeout')),
        hits INTEGER NOT NULL, paths TEXT NOT NULL, degraded TEXT)
    """,
)


def home() -> Path:
    return Path(os.environ.get("STEER_HOME") or Path.home() / ".steer")


def now() -> str:
    return datetime.now(UTC).isoformat()


def fingerprint(data: dict) -> str:
    """The same content gives the same short code, whatever the order of its keys."""
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()[:16]


def connect(path: Path | None = None) -> sqlite3.Connection:
    path = path or home() / "steer.db"
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=30, isolation_level=None)  # transactions are explicit, see `write`
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA journal_mode = WAL")
    db.execute("PRAGMA foreign_keys = ON")
    try:
        _migrate(db)
    except Exception:
        db.close()
        raise
    return db


@contextmanager
def write(db: sqlite3.Connection) -> Iterator[None]:
    """All or nothing, and only one writer at a time, so a read inside cannot go stale."""
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
    except BaseException:
        db.execute("ROLLBACK")
        raise
    db.execute("COMMIT")


def _migrate(db: sqlite3.Connection) -> None:
    with write(db):
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version > len(MIGRATIONS):
            raise ValueError("the database was made by a newer SteerMe; update this one")
        for script in MIGRATIONS[version:]:
            for statement in script.split(";"):
                db.execute(statement)
        db.execute(f"PRAGMA user_version = {len(MIGRATIONS)}")


def _insert(db: sqlite3.Connection, table: str, **fields: object) -> int:
    columns = ", ".join(fields)
    marks = ", ".join("?" * len(fields))
    return db.execute(f"INSERT INTO {table} ({columns}) VALUES ({marks})", tuple(fields.values())).lastrowid


def _check(what: str, value: str | None, allowed: tuple[str, ...]) -> None:
    if value is not None and value not in allowed:
        raise ValueError(f"unknown {what} '{value}'; use one of: {', '.join(allowed)}")


def add_project(db: sqlite3.Connection, key: str, name: str, path: Path) -> str:
    key = key.upper()
    if not re.fullmatch(r"[A-Z][A-Z0-9]{1,9}", key):
        raise ValueError(f"a project key is 2-10 letters or digits and starts with a letter, not '{key}'")
    with write(db):
        if db.execute("SELECT 1 FROM projects WHERE key = ? OR name = ?", (key, name)).fetchone():
            raise ValueError(f"project key '{key}' or name '{name}' is already used")
        _insert(db, "projects", key=key, name=name, path=str(path), created_at=now())
    return key


def list_projects(db: sqlite3.Connection) -> list[sqlite3.Row]:
    return db.execute("SELECT * FROM projects ORDER BY key").fetchall()


def get_project(db: sqlite3.Connection, key: str) -> sqlite3.Row:
    row = db.execute("SELECT * FROM projects WHERE key = ?", (key.upper(),)).fetchone()
    if row is None:
        raise ValueError(f"no project with key '{key.upper()}'")
    return row


def is_early(stage: str) -> bool:
    """Only a change that has not got past the Charter may be dropped: later, work and decisions hang on it."""
    return STAGES.index(stage) <= STAGES.index("charter")


def add_change(db: sqlite3.Connection, project: str, title: str, type: str | None = None,
               taken: Collection[int] = ()) -> str:
    """Take the project's next number and create the change in one step. A number is never reused.

    `taken` are numbers that exist elsewhere (a branch or a `.steer/<id>/` folder; `worktree.taken_numbers`): skipped.
    """
    _check("type", type, TYPES)
    with write(db):
        row = get_project(db, project)
        key, number, at = row["key"], row["next_number"], now()
        while number in taken:
            number += 1
        change_id = f"{key}-{number}"
        db.execute("UPDATE projects SET next_number = ? WHERE key = ?", (number + 1, key))
        _insert(db, "changes", id=change_id, project=key, number=number, type=type, title=title,
                stage=STAGES[0], status="queued", created_at=at, updated_at=at)
        _insert(db, "events", change_id=change_id, at=at, stage=STAGES[0], status="queued", reason="created")
    return change_id


def get_change(db: sqlite3.Connection, change_id: str) -> sqlite3.Row:
    row = db.execute("SELECT * FROM changes WHERE id = ?", (change_id.upper(),)).fetchone()
    if row is None:
        raise ValueError(f"no change '{change_id.upper()}'")
    return row


def list_changes(db: sqlite3.Connection, project: str | None = None) -> list[sqlite3.Row]:
    where, args = ("WHERE project = ?", (get_project(db, project)["key"],)) if project else ("", ())
    return db.execute(f"SELECT * FROM changes {where} ORDER BY project, number", args).fetchall()


def set_state(db: sqlite3.Connection, change_id: str, *, stage: str | None = None, status: str | None = None,
              outcome: str | None = None, kind: str | None = None, note: str | None = None,
              ask: str | None = None) -> None:
    """Move a change. Stopping for the owner opens an intervention; moving on closes it, which times the wait.

    `ask` is what the stop waits for (default: approval at a checkpoint, unpark at a park); `kind` is what the owner
    did when the change leaves it.
    """
    _check("stage", stage, STAGES)
    _check("status", status, STATUSES)
    _check("outcome", outcome, OUTCOMES)
    _check("kind", kind, KINDS)
    _check("ask", ask, KINDS)
    if outcome and status is None:
        status = "closed"
    if not (stage or status):
        raise ValueError("nothing to change: give a stage, a status or an outcome")
    with write(db):
        change = get_change(db, change_id)
        change_id, old = change["id"], change["status"]
        new = status or old
        if old == "closed":
            raise ValueError(f"{change_id} is closed; start a new change instead")
        if (new == "closed") != (outcome is not None):
            raise ValueError("closed needs an outcome, and only a closed change has one")
        leaving = old in STOPPED and new != old
        if kind and not leaving:
            raise ValueError(f"a kind only applies when {change_id} leaves a human checkpoint or a park")
        at, stage = now(), stage or change["stage"]
        db.execute("UPDATE changes SET stage = ?, status = ?, outcome = ?, updated_at = ? WHERE id = ?",
                   (stage, new, outcome, at, change_id))
        _insert(db, "events", change_id=change_id, at=at, stage=stage, status=new, outcome=outcome, reason=note)
        if leaving:
            usual = "answer" if outcome in ("rejected", "cancelled") else STOPPED[old]
            db.execute("UPDATE interventions SET kind = ?, answered_at = ?, note = COALESCE(?, note) "
                       "WHERE change_id = ? AND answered_at IS NULL", (kind or usual, at, note, change_id))
        stopping = new in STOPPED and new != old
        if ask and not stopping:
            raise ValueError(f"ask only applies when {change_id} stops for the owner")
        if stopping:
            _insert(db, "interventions", change_id=change_id, asked_at=at, note=note, kind=ask or STOPPED[new])
        if new == "closed":
            db.execute("UPDATE sessions SET status = 'closed' WHERE change_id = ?", (change_id,))


def open_intervention(db: sqlite3.Connection, change_id: str) -> sqlite3.Row | None:
    """What a stopped change waits for: `kind`, the reason in `note`, and since when (`asked_at`)."""
    return db.execute("SELECT * FROM interventions WHERE change_id = ? AND answered_at IS NULL "
                      "ORDER BY id DESC LIMIT 1", (change_id.upper(),)).fetchone()


def stopped(db: sqlite3.Connection) -> list[sqlite3.Row]:
    """Every change that waits for the owner, longest wait first."""
    return db.execute(
        "SELECT c.id, c.stage, c.status, c.title, i.kind, i.note, i.asked_at FROM changes c "
        "JOIN interventions i ON i.change_id = c.id AND i.answered_at IS NULL "
        "WHERE c.status IN ('human-checkpoint', 'parked') ORDER BY i.asked_at").fetchall()


def record_call(db: sqlite3.Connection, change_id: str, **fields: object) -> int:
    """One agent call; returns its id. `fields` are columns of `calls`; leave out what the agent did not report."""
    _check("stage", fields.get("stage"), STAGES)
    with write(db):
        return _insert(db, "calls", change_id=get_change(db, change_id)["id"], **fields)


def record_recall(db: sqlite3.Connection, change_id: str, *, seconds: float, outcome: str, paths: list[str],
                  degraded: str | None = None) -> int:
    """One knowledge-base search: how long, what came of it, and the paths of the notes found."""
    with write(db):
        return _insert(db, "recalls", change_id=get_change(db, change_id)["id"], at=now(), seconds=seconds,
                       outcome=outcome, hits=len(paths), paths=json.dumps(paths), degraded=degraded)


def save_record(db: sqlite3.Connection, call_id: int, name: str, sha: str, found: dict[tuple[str, str], int],
                key_id: str) -> None:
    """Where a call's full record is, and the secrets masked in it: (kind, fingerprint) -> how often."""
    at = now()
    with write(db):
        db.execute("UPDATE calls SET record = ?, record_sha = ? WHERE id = ?", (name, sha, call_id))
        for (kind, mark), times in found.items():
            _insert(db, "findings", call_id=call_id, kind=kind, fingerprint=mark, key_id=key_id, times=times, at=at)


def findings(db: sqlite3.Connection, mark: str, key_id: str) -> list[sqlite3.Row]:
    return db.execute("SELECT f.at, c.change_id, c.id AS call, c.stage, c.persona, f.kind, f.times FROM findings f "
                      "JOIN calls c ON c.id = f.call_id WHERE f.fingerprint = ? AND f.key_id = ? ORDER BY f.id",
                      (mark, key_id)).fetchall()


def other_findings(db: sqlite3.Connection, key_id: str) -> int:
    return db.execute("SELECT COUNT(*) FROM findings WHERE key_id != ?", (key_id,)).fetchone()[0]


def save_setup(db: sqlite3.Connection, loaded: dict) -> str:
    """What a tool had loaded when it answered, kept once. Returns its fingerprint."""
    sha = fingerprint(loaded)
    with write(db):
        db.execute("INSERT OR IGNORE INTO setups VALUES (?, ?, ?)", (sha, json.dumps(loaded, sort_keys=True), now()))
    return sha


def save_session(db: sqlite3.Connection, session_id: str, change_id: str, *, persona: str, tool: str,
                 role: str, folder: Path, totals: dict | None) -> None:
    """Remember a tool's session so it can be resumed. `totals` is for a tool that only reports running totals."""
    at, counted = now(), json.dumps(totals) if totals else None
    with write(db):
        db.execute(
            "INSERT INTO sessions (session_id, change_id, persona, tool, role, folder, totals, created_at, "
            "last_used, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'open') "
            "ON CONFLICT (session_id) DO UPDATE SET totals = COALESCE(excluded.totals, sessions.totals), "
            "last_used = excluded.last_used",
            (session_id, get_change(db, change_id)["id"], persona, tool, role, str(folder), counted, at, at))


def last_session(db: sqlite3.Connection, change_id: str) -> sqlite3.Row:
    change_id = get_change(db, change_id)["id"]
    row = db.execute("SELECT * FROM sessions WHERE change_id = ? AND status = 'open' ORDER BY last_used DESC "
                     "LIMIT 1", (change_id,)).fetchone()
    if row is None:
        raise ValueError(f"{change_id} has no open session to follow up; ask without --follow-up")
    return row


def _scope(db: sqlite3.Connection, project: str | None, change: str | None) -> tuple[str, list[str]]:
    clauses, args = [], []
    if project:
        clauses.append("c.project = ?")
        args.append(get_project(db, project)["key"])
    if change:
        clauses.append("c.id = ?")
        args.append(get_change(db, change)["id"])
    return ("WHERE " + " AND ".join(clauses) if clauses else ""), args


def stats(db: sqlite3.Connection, by: str = "stage", project: str | None = None,
          change: str | None = None) -> list[sqlite3.Row]:
    """Call totals. A sum is empty, not zero, when no call reported that number."""
    _check("grouping", by, tuple(GROUPINGS))
    where, args = _scope(db, project, change)
    return db.execute(
        f"SELECT x.{GROUPINGS[by]} AS key, COUNT(*) AS calls, SUM(x.seconds) AS seconds, SUM(x.turns) AS turns, "
        "SUM(x.tokens_in) AS tokens_in, SUM(x.tokens_out) AS tokens_out, "
        "SUM(x.tokens_cache_read) AS cache_read, SUM(x.tokens_cache_write) AS cache_write, "
        "SUM(x.startup_tokens) AS startup "
        f"FROM calls x JOIN changes c ON c.id = x.change_id {where} GROUP BY 1 ORDER BY 1", args).fetchall()


def intervention_stats(db: sqlite3.Connection, project: str | None = None,
                       change: str | None = None) -> list[sqlite3.Row]:
    where, args = _scope(db, project, change)
    return db.execute(
        "SELECT CASE WHEN i.answered_at IS NULL THEN 'still open' ELSE COALESCE(i.kind, 'unknown') END AS key, "
        "COUNT(*) AS count, "
        "SUM((julianday(i.answered_at) - julianday(i.asked_at)) * 86400) AS wait_seconds "
        f"FROM interventions i JOIN changes c ON c.id = i.change_id {where} "
        "GROUP BY key ORDER BY key = 'still open', key", args).fetchall()
