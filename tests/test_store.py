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
    fields = {"stage": "forge", "persona": "reviewer", "provider": "anthropic", "run_id": "r1",
              "session_id": "s1", "seconds": 2.0, "tokens_in": 10, "tokens_out": 5, "outcome": "ok",
              "prompt_sha": "abc", "started_at": "2026-12-08T10:00:00+00:00"} | over
    store.record_call(db, change_id, **fields)


def test_connect_creates_the_tables_once(tmp_path):
    path = tmp_path / "sub" / "steer.db"
    store.connect(path).close()
    conn = store.connect(path)  # a second start must not migrate again
    names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert {"projects", "changes", "groups", "tasks", "calls", "interventions", "events"} <= names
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
    assert open_one["asked_at"] and open_one["answered_at"] is None and open_one["kind"] is None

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
