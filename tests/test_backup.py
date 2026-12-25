"""The daily backup: a whole copy, seven kept, one encrypted copy off this PC, and a way back."""

from __future__ import annotations

import io
import json
import sqlite3
import sys
import threading
from datetime import date, timedelta

import pytest

from steerme import backup, cli, keys, log, records, settings, store
from steerme.adapters import CallResult


@pytest.fixture
def db(tmp_path, steer_home):
    conn = store.connect()
    store.add_project(conn, "LAB", "lab", tmp_path)
    store.add_change(conn, "LAB", "first change")
    yield conn
    conn.close()


@pytest.fixture
def drive(tmp_path):
    folder = tmp_path / "drive" / "SteerMe Backup"
    folder.mkdir(parents=True)
    settings.put("backup_folder", str(folder))
    return folder


@pytest.fixture
def day(monkeypatch):
    """The date of "today", which a test can move on."""
    now = {"date": date(2026, 12, 13)}
    monkeypatch.setattr(backup, "today", lambda: now["date"])
    return now


def local(steer_home):
    return sorted(p.name for p in (steer_home / "backups").glob("steer-*.db"))


def log_text() -> str:
    return "".join(p.read_text(encoding="utf-8") for p in log.files())


def record(db, text: str = "an answer") -> int:
    call_id = store.record_call(db, "LAB-1", stage="charter", persona="p", run_id="r", started_at="then",
                                seconds=1.0, outcome="ok")
    records.save(db, "LAB-1", call_id, "question", CallResult(raw=text + "\n"))
    return call_id


def test_a_copy_taken_during_writes_is_whole(db, steer_home, tmp_path):
    stop = threading.Event()

    def write():
        other = store.connect()
        while not stop.is_set():
            store.add_change(other, "LAB", "busy")
        other.close()

    writer = threading.Thread(target=write)
    writer.start()
    try:
        for n in range(5):
            copy = tmp_path / f"copy-{n}.db"
            backup.take(db, copy)
            check = sqlite3.connect(copy)
            assert check.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            assert check.execute("PRAGMA foreign_key_check").fetchall() == []
            assert check.execute("SELECT count(*) FROM changes").fetchone()[0] >= 1
            check.close()
    finally:
        stop.set()
        writer.join()


def test_the_first_command_of_the_day_makes_a_copy_and_the_second_does_not(db, steer_home, day):
    assert backup.run_if_due(db) != []  # no Drive folder yet: it says so
    assert local(steer_home) == ["steer-2026-12-13.db"]
    first = (steer_home / "backups" / "steer-2026-12-13.db").stat().st_mtime_ns
    store.add_change(db, "LAB", "later")
    assert backup.run_if_due(db) == []
    assert (steer_home / "backups" / "steer-2026-12-13.db").stat().st_mtime_ns == first


def test_the_eighth_copy_removes_the_oldest(db, steer_home, day):
    for _ in range(8):
        backup.run_if_due(db)
        day["date"] += timedelta(days=1)
    names = local(steer_home)
    assert len(names) == 7
    assert names[0] == "steer-2026-12-14.db" and names[-1] == "steer-2026-12-20.db"


def test_a_copy_opens_like_the_database(db, steer_home, day):
    backup.run_if_due(db)
    copy = sqlite3.connect(steer_home / "backups" / "steer-2026-12-13.db")
    assert copy.execute("SELECT title FROM changes").fetchall() == [("first change",)]
    copy.close()


def test_no_drive_folder_runs_the_local_copy_and_warns_once_a_day(db, steer_home, day):
    said = backup.run_if_due(db)
    assert local(steer_home) and len(said) == 1 and "off this PC" in said[0] and "steer config" in said[0]
    assert "WARN" in log_text()
    assert backup.run_if_due(db) == []  # not again today
    day["date"] += timedelta(days=1)
    assert len(backup.run_if_due(db)) == 1


def test_the_off_pc_copy_is_encrypted_and_opens_with_the_key(db, steer_home, drive, day):
    backup.run_if_due(db)
    blob = (drive / "steer.db.enc").read_bytes()
    assert b"SQLite format" not in blob and b"first change" not in blob
    assert backup.decrypt(blob, keys.read("backup"), "steer.db").startswith(b"SQLite format 3")


def test_it_also_opens_with_the_recovery_key_when_windows_lost_the_key(db, steer_home, drive, day, stored_keys):
    backup.run_if_due(db)
    recovery = backup.recovery_key(keys.read("backup"))
    stored_keys.clear()  # a new PC: Windows has nothing
    blob = (drive / "steer.db.enc").read_bytes()
    assert backup.decrypt(blob, backup.parse_recovery_key(recovery), "steer.db").startswith(b"SQLite format 3")
    assert backup.parse_recovery_key(recovery.lower().replace("-", " ")) == backup.parse_recovery_key(recovery)


def test_a_wrong_key_or_a_changed_file_is_refused(db, steer_home, drive, day):
    backup.run_if_due(db)
    blob = (drive / "steer.db.enc").read_bytes()
    with pytest.raises(ValueError, match="wrong key"):
        backup.decrypt(blob, b"x" * 32, "steer.db")
    with pytest.raises(ValueError, match="wrong key"):
        backup.decrypt(blob[:-1] + bytes([blob[-1] ^ 1]), keys.read("backup"), "steer.db")
    with pytest.raises(ValueError, match="wrong key"):  # a file moved under another name
        backup.decrypt(blob, keys.read("backup"), "records/LAB-1/1.jsonl.gz")
    with pytest.raises(ValueError, match="not a SteerMe backup"):
        backup.decrypt(b"hello", keys.read("backup"), "steer.db")


def test_the_new_key_is_announced_once_with_the_way_to_save_it(db, steer_home, drive, day):
    said = backup.run_if_due(db)
    assert len(said) == 1 and "recovery key" in said[0] and "steer backup key" in said[0]
    day["date"] += timedelta(days=1)
    assert backup.run_if_due(db) == []


def test_records_are_added_and_never_removed(db, steer_home, drive, day):
    first = record(db, "one")
    backup.run_if_due(db)
    name = db.execute("SELECT record FROM calls WHERE id = ?", (first,)).fetchone()[0]
    assert (drive / "records" / f"{name}.enc").is_file()
    (steer_home / "records" / name).unlink()  # gone from this PC
    second = record(db, "two")
    day["date"] += timedelta(days=1)
    assert backup.run_if_due(db) == []
    names = sorted(p.name for p in (drive / "records" / "LAB-1").iterdir())
    assert names == [f"{first}.jsonl.gz.enc", f"{second}.jsonl.gz.enc"]


def test_a_damaged_record_is_an_error_and_is_not_copied(db, steer_home, drive, day):
    call_id = record(db, "one")
    path = next((steer_home / "records").rglob("*.gz"))
    path.write_bytes(path.read_bytes() + b"x")
    said = backup.run_if_due(db)
    assert any("damaged" in line for line in said)
    assert not (drive / "records" / "LAB-1" / f"{call_id}.jsonl.gz.enc").exists()
    assert "ERROR" in log_text() and (drive / "steer.db.enc").is_file()  # the rest still went


def test_a_missing_drive_is_an_error_and_it_tries_again_at_the_next_command(db, steer_home, drive, day):
    gone = drive.parent.parent / "not-mounted" / "SteerMe Backup"
    settings.put("backup_folder", str(gone))
    said = backup.run_if_due(db)
    assert any("Google Drive" in line for line in said) and "ERROR" in log_text()
    assert local(steer_home)  # the local copy does not depend on it
    assert not gone.parent.exists()  # no stray folder made in its place
    settings.put("backup_folder", str(drive))
    assert all("recovery key" in line for line in backup.run_if_due(db))  # only the news of the new key
    assert (drive / "steer.db.enc").is_file()


def test_the_same_error_is_logged_once_a_day_but_always_shown(db, steer_home, drive, day):
    settings.put("backup_folder", str(drive.parent.parent / "not-mounted" / "SteerMe Backup"))
    assert backup.run_if_due(db) and backup.run_if_due(db)
    assert log_text().count(" ERROR ") == 1


def test_a_copy_that_cannot_be_made_is_an_error_but_stops_nothing(db, steer_home, day):
    (steer_home / "backups").write_text("a file, where the folder should be")
    said = backup.run_if_due(db)
    assert said and "ERROR" in log_text()


def test_a_new_pc_gets_everything_back(db, steer_home, drive, day, tmp_path):
    call_id = record(db, "one")
    backup.run_if_due(db)
    into = tmp_path / "new-pc"
    backup.restore(drive, into, keys.read("backup"))
    copy = sqlite3.connect(into / "steer.db")
    assert copy.execute("SELECT title FROM changes").fetchall() == [("first change",)]
    copy.close()
    assert (into / "records" / "LAB-1" / f"{call_id}.jsonl.gz").read_bytes() == \
        (steer_home / "records" / "LAB-1" / f"{call_id}.jsonl.gz").read_bytes()


def test_a_restore_never_writes_over_something(db, steer_home, drive, day, tmp_path):
    backup.run_if_due(db)
    into = tmp_path / "busy"
    into.mkdir()
    (into / "steer.db").write_text("mine")
    with pytest.raises(ValueError, match="not empty"):
        backup.restore(drive, into, keys.read("backup"))
    assert (into / "steer.db").read_text() == "mine"


def test_the_first_command_of_the_day_does_it(steer_home, monkeypatch, capsys, day):
    cli.main(["project", "add", "LAB", "lab", str(steer_home.parent)])
    assert local(steer_home) == ["steer-2026-12-13.db"]
    assert "off this PC" in capsys.readouterr().err


def test_steer_config_sets_the_folder(steer_home, capsys, tmp_path, day):
    target = tmp_path / "drive"
    target.mkdir()
    cli.main(["config", "backup_folder", str(target)])
    assert settings.get("backup_folder") == str(target.resolve())
    capsys.readouterr()
    cli.main(["config"])
    assert str(target.resolve()) in capsys.readouterr().out
    with pytest.raises(SystemExit, match="unknown setting"):
        cli.main(["config", "colour", "red"])
    with pytest.raises(SystemExit, match="no such folder"):
        cli.main(["config", "backup_folder", str(tmp_path / "missing" / "deeper")])


def test_steer_backup_key_shows_the_recovery_key(steer_home, capsys, day):
    cli.main(["backup", "key"])
    shown = capsys.readouterr().out
    assert backup.parse_recovery_key(shown.splitlines()[0]) == keys.read("backup")
    assert "password manager" in shown


def test_a_new_pc_never_writes_over_the_copy_in_the_drive(db, steer_home, drive, day, stored_keys):
    backup.run_if_due(db)
    before = (drive / "steer.db.enc").read_bytes()
    recovery = backup.recovery_key(keys.read("backup"))
    stored_keys.clear()  # a new PC: Windows has no key, and the Drive folder holds the only copy
    day["date"] += timedelta(days=1)
    said = backup.run_if_due(db)
    assert any("restore" in line for line in said) and "ERROR" in log_text()
    assert (drive / "steer.db.enc").read_bytes() == before and keys.read("backup") is None  # no key made either
    assert backup.decrypt(before, backup.parse_recovery_key(recovery), "steer.db").startswith(b"SQLite format 3")


def test_a_restore_on_a_new_pc_runs_before_any_backup(db, steer_home, drive, day, stored_keys, tmp_path, monkeypatch):
    backup.run_if_due(db)
    before = (drive / "steer.db.enc").read_bytes()
    recovery = backup.recovery_key(keys.read("backup"))
    stored_keys.clear()
    day["date"] += timedelta(days=1)
    monkeypatch.setattr(sys, "stdin", io.StringIO(recovery))
    cli.main(["backup", "restore", str(tmp_path / "new-pc")])
    assert (tmp_path / "new-pc" / "steer.db").is_file()
    assert (drive / "steer.db.enc").read_bytes() == before
    assert keys.read("backup") == backup.parse_recovery_key(recovery)  # this PC now has the key too


def test_the_copy_in_the_drive_is_the_database_as_it_is_when_it_goes_up(db, steer_home, day, tmp_path):
    backup.run_if_due(db)  # the morning: no Drive folder yet, so only the local copy
    store.add_change(db, "LAB", "made after the morning copy")
    folder = tmp_path / "drive" / "SteerMe Backup"
    folder.mkdir(parents=True)
    settings.put("backup_folder", str(folder))
    backup.run_if_due(db)
    sent = backup.decrypt((folder / "steer.db.enc").read_bytes(), keys.read("backup"), "steer.db")
    (tmp_path / "sent.db").write_bytes(sent)
    titles = [r[0] for r in sqlite3.connect(tmp_path / "sent.db").execute("SELECT title FROM changes")]
    assert "made after the morning copy" in titles


def test_the_same_problem_is_kept_once_in_the_state_file(db, steer_home, drive, day):
    settings.put("backup_folder", str(drive.parent.parent / "not-mounted" / "SteerMe Backup"))
    for _ in range(3):
        backup.run_if_due(db)
    state = json.loads((steer_home / "backups" / "state.json").read_text(encoding="utf-8"))
    assert len(state["logged"]["texts"]) == 1


def test_backup_key_on_a_new_pc_does_not_make_a_second_key(db, steer_home, drive, day, stored_keys):
    backup.run_if_due(db)
    stored_keys.clear()
    with pytest.raises(SystemExit, match="restore"):
        cli.main(["backup", "key"])
    assert keys.read("backup") is None


def test_keys_get_or_make_rechecks_under_lock_without_overwriting(steer_home, stored_keys, monkeypatch):
    def fake_lock(fd):
        stored_keys["backup"] = b"x" * 32  # simulates another window writing the key before we got the lock

    monkeypatch.setattr(keys, "_wait_lock", fake_lock)
    assert keys.get_or_make("backup") == b"x" * 32
    assert stored_keys["backup"] == b"x" * 32
