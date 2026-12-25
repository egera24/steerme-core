"""The local store: ids, states, interventions, call rows and rollups."""

from __future__ import annotations

import sqlite3

import pytest

from steerme import store


@pytest.fixture
def db(tmp_path):
    conn = store.connect(tmp_path / "steer.db")
    store.add_project(conn, "lab", "agent-delivery-lab", tmp_path)
    yield conn
    conn.close()


def rows(db, table):
    return [dict(r) for r in db.execute(f"SELECT * FROM {table} ORDER BY rowid")]


def call(db, change_id, **over):
    fields = {"stage": "forge", "persona": "reviewer", "tool": "claude", "lab": "anthropic", "provider": "Anthropic",
              "run_id": "r1", "session_id": "s1", "seconds": 2.0, "tokens_in": 10, "tokens_out": 5, "outcome": "ok",
              "prompt_sha": "abc", "started_at": "2026-12-08T10:00:00+00:00"} | over
    store.record_call(db, change_id, **fields)


def test_connect_creates_the_tables_once(tmp_path):
    path = tmp_path / "sub" / "steer.db"
    store.connect(path).close()
    conn = store.connect(path)  # a second start must not migrate again
    names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert {"projects", "changes", "groups", "tasks", "calls", "interventions", "events", "findings"} <= names
    assert conn.execute("PRAGMA user_version").fetchone()[0] == len(store.MIGRATIONS)
    assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"


def test_a_newer_database_is_refused(tmp_path):
    conn = sqlite3.connect(tmp_path / "steer.db")
    conn.execute("PRAGMA user_version = 99")
    conn.close()
    with pytest.raises(ValueError, match="newer"):
        store.connect(tmp_path / "steer.db")


def test_ids_count_up_per_project(db, tmp_path):
    store.add_project(db, "APP", "app", tmp_path)
    assert [store.add_change(db, "LAB", "a"), store.add_change(db, "lab", "b"),
            store.add_change(db, "APP", "c")] == ["LAB-1", "LAB-2", "APP-1"]


def test_ids_are_never_reused(db):
    store.add_change(db, "LAB", "a")
    for table in ("events", "changes"):
        db.execute(f"DELETE FROM {table}")
    assert store.add_change(db, "LAB", "b") == "LAB-2"


def test_numbers_that_exist_elsewhere_are_skipped(db):
    """After a lost database the counter restarts at 1, but LAB-1 and LAB-3 still have branches or folders."""
    assert store.add_change(db, "LAB", "a", taken={1, 3}) == "LAB-2"
    assert store.add_change(db, "LAB", "b", taken={1, 3}) == "LAB-4"  # LAB-3 is skipped, and not handed out later
    assert store.add_change(db, "LAB", "c") == "LAB-5"


def test_a_run_of_taken_numbers_is_skipped_whole(db):
    assert store.add_change(db, "LAB", "a", taken={1, 2, 3, 4}) == "LAB-5"


def test_only_changes_up_to_the_charter_are_early(db):
    early = [s for s in store.STAGES if store.is_early(s)]
    assert early == ["initial-prompt", "prompt-factory", "agent-workshop", "devils-advocate", "charter"]


def test_a_key_or_name_cannot_be_used_twice(db, tmp_path):
    with pytest.raises(ValueError, match="already"):
        store.add_project(db, "LAB", "other", tmp_path)
    with pytest.raises(ValueError, match="already"):
        store.add_project(db, "NEW", "agent-delivery-lab", tmp_path)


@pytest.mark.parametrize("key", ["", "1AB", "LA-B", "TOOLONGKEY1", "..\\x"])
def test_a_bad_key_is_refused(db, tmp_path, key):
    with pytest.raises(ValueError, match="key"):
        store.add_project(db, key, "x", tmp_path)


def test_a_new_change_starts_queued_at_the_first_stage(db):
    change = store.get_change(db, store.add_change(db, "LAB", "Add subtract", type="feature"))
    assert (change["stage"], change["status"], change["outcome"]) == ("initial-prompt", "queued", None)
    assert [e["status"] for e in rows(db, "events")] == ["queued"]


def test_unknown_change_or_project(db):
    with pytest.raises(ValueError, match="no change"):
        store.get_change(db, "LAB-9")
    with pytest.raises(ValueError, match="no project"):
        store.add_change(db, "NOPE", "x")


@pytest.mark.parametrize("bad", [
    {"stage": "building"}, {"status": "waiting"}, {"status": "closed"},
    {"status": "closed", "outcome": "done"}, {"status": "running", "outcome": "merged"},
    {"status": "running", "kind": "approval"}, {},
])
def test_invalid_state_changes_are_refused_and_leave_no_trace(db, bad):
    change_id = store.add_change(db, "LAB", "x")
    with pytest.raises(ValueError):
        store.set_state(db, change_id, **bad)
    assert len(rows(db, "events")) == 1 and rows(db, "interventions") == []


def test_every_state_change_writes_an_event(db):
    change_id = store.add_change(db, "LAB", "x")
    store.set_state(db, change_id, stage="charter", status="running", note="writing the spec")
    event = rows(db, "events")[-1]
    assert (event["stage"], event["status"], event["reason"]) == ("charter", "running", "writing the spec")


def test_a_human_checkpoint_records_the_wait(db):
    change_id = store.add_change(db, "LAB", "x")
    store.set_state(db, change_id, status="human-checkpoint", note="approve the spec")
    [open_one] = rows(db, "interventions")
    assert open_one["asked_at"] and open_one["answered_at"] is None and open_one["kind"] == "approval"

    store.set_state(db, change_id, status="running")
    [done] = rows(db, "interventions")
    assert done["kind"] == "approval" and done["answered_at"] >= done["asked_at"]
    assert done["note"] == "approve the spec"


def test_moving_stage_while_parked_keeps_one_intervention(db):
    change_id = store.add_change(db, "LAB", "x")
    store.set_state(db, change_id, status="parked", note="retry limit")
    store.set_state(db, change_id, stage="forge")
    store.set_state(db, change_id, status="queued", kind="manual-fix")
    assert [i["kind"] for i in rows(db, "interventions")] == ["manual-fix"]


def test_unpark_is_the_default_kind_for_a_parked_change(db):
    change_id = store.add_change(db, "LAB", "x")
    store.set_state(db, change_id, status="parked")
    store.set_state(db, change_id, status="running")
    assert rows(db, "interventions")[0]["kind"] == "unpark"


def test_cancelling_a_stopped_change_counts_as_an_answer(db):
    change_id = store.add_change(db, "LAB", "x")
    store.set_state(db, change_id, status="parked")
    store.set_state(db, change_id, outcome="cancelled")  # an outcome closes the change
    assert store.get_change(db, change_id)["status"] == "closed"
    assert rows(db, "interventions")[0]["kind"] == "answer"


def test_closed_is_final(db):
    change_id = store.add_change(db, "LAB", "x")
    store.set_state(db, change_id, outcome="rejected")
    with pytest.raises(ValueError, match="closed"):
        store.set_state(db, change_id, status="running")


def test_stats_roll_up_calls(db):
    one, two = store.add_change(db, "LAB", "a"), store.add_change(db, "LAB", "b")
    call(db, one)
    call(db, one, stage="guardian", session_id="s2", tokens_in=None, tokens_out=None)
    call(db, two)

    by_stage = {r["key"]: r for r in store.stats(db, by="stage")}
    assert by_stage["forge"]["calls"] == 2 and by_stage["forge"]["tokens_in"] == 20
    assert by_stage["guardian"]["tokens_in"] is None  # not reported is not the same as zero

    assert {r["key"] for r in store.stats(db, by="session", change=one)} == {"s1", "s2"}
    assert store.stats(db, by="persona", project="lab")[0]["seconds"] == 6.0
    with pytest.raises(ValueError):
        store.stats(db, by="phase")


def test_intervention_stats(db):
    change_id = store.add_change(db, "LAB", "x")
    store.set_state(db, change_id, status="human-checkpoint")
    store.set_state(db, change_id, status="running")
    store.set_state(db, change_id, status="parked")
    [done, waiting] = store.intervention_stats(db, change=change_id)
    assert (done["key"], done["count"]) == ("approval", 1) and done["wait_seconds"] >= 0
    assert (waiting["key"], waiting["count"], waiting["wait_seconds"]) == ("still open", 1, None)


def test_an_older_database_keeps_its_rows(tmp_path):
    path = tmp_path / "old.db"
    old = sqlite3.connect(path)
    for script in store.MIGRATIONS[:2]:
        for statement in script.split(";"):
            old.execute(statement)
    old.execute("PRAGMA user_version = 2")
    old.execute("INSERT INTO projects VALUES ('LAB', 'lab', '.', 2, 'then')")
    old.execute("INSERT INTO changes VALUES ('LAB-1', 'LAB', 1, NULL, 'x', 'triage', 'queued', NULL, 'then', 'then')")
    old.execute("INSERT INTO calls (change_id, stage, provider, run_id, started_at, seconds, outcome, cost_usd) "
                "VALUES ('LAB-1', 'triage', 'claude', 'r', 'then', 1, 'ok', 0.5)")
    old.execute("INSERT INTO sessions VALUES ('s', 'LAB-1', NULL, 'p', 'codex', 'read-only', '.', NULL, 'then', "
                "'then', 'open')")
    old.commit()
    old.close()
    conn = store.connect(path)
    [row], [session] = rows(conn, "calls"), rows(conn, "sessions")
    conn.close()
    assert (row["tool"], row["lab"], row["provider"], row["persona_sha"], row["setup_sha"]) == (
        "claude", None, None, None, None)
    assert "cost_usd" not in row and session["tool"] == "codex"


def test_a_setup_is_stored_once(db):
    one = store.save_setup(db, {"version": "1", "tools": ["Read"]})
    assert store.save_setup(db, {"tools": ["Read"], "version": "1"}) == one
    assert store.save_setup(db, {"version": "2", "tools": ["Read"]}) != one
    assert len(rows(db, "setups")) == 2


def test_a_stop_says_what_it_waits_for_and_the_wait_is_timed(db):
    change = store.add_change(db, "LAB", "x")
    assert store.open_intervention(db, change) is None
    store.set_state(db, change, status="human-checkpoint", note="which database?", ask="answer")
    waiting = store.open_intervention(db, change)
    assert (waiting["kind"], waiting["note"]) == ("answer", "which database?")
    assert [(r["id"], r["status"], r["kind"]) for r in store.stopped(db)] == [(change, "human-checkpoint", "answer")]
    store.set_state(db, change, status="running", kind="answer")
    assert store.open_intervention(db, change) is None and store.stopped(db) == []
    row = db.execute("SELECT kind, answered_at FROM interventions").fetchone()
    assert row["kind"] == "answer" and row["answered_at"]


def test_a_park_waits_to_be_unparked_and_a_wait_for_what_the_owner_does_is_checked(db):
    change = store.add_change(db, "LAB", "x")
    store.set_state(db, change, status="parked", note="a cap")
    assert store.open_intervention(db, change)["kind"] == "unpark"
    with pytest.raises(ValueError, match="ask"):
        store.set_state(db, change, status="running", kind="unpark", ask="coffee")
    with pytest.raises(ValueError, match="only applies"):
        store.set_state(db, change, stage="charter", ask="answer")


def test_a_call_may_be_marked_incomplete(db):
    change = store.add_change(db, "LAB", "x")
    call = store.record_call(db, change, stage="charter", run_id="r", started_at="then", seconds=1.0, outcome="timeout",
                             incomplete=1)
    assert db.execute("SELECT incomplete FROM calls WHERE id = ?", (call,)).fetchone()[0] == 1


def test_save_session_keeps_earlier_totals_when_a_resume_reports_none(db, tmp_path):
    change = store.add_change(db, "LAB", "x")
    store.save_session(db, "s1", change, persona="p", tool="codex", role="read-only", folder=tmp_path,
                       totals={"input_tokens": 100})
    store.save_session(db, "s1", change, persona="p", tool="codex", role="read-only", folder=tmp_path, totals=None)
    assert store.last_session(db, change)["totals"] == '{"input_tokens": 100}'
