"""The full record of a call: kept as the tool sent it, without secrets, and `steer secret check`."""

from __future__ import annotations

import gzip
import io
import json
import os
import sys
import uuid

import pytest
from samples import SECRETS, kind_of, planted

from steerme import backup, cli, keys, log, records, secrets, store
from steerme.adapters import CallResult

READ_KEY, WRITE_KEY = keys.read, keys.write  # the real ones, before a test replaces them


@pytest.fixture
def db(tmp_path, steer_home):
    conn = store.connect()
    store.add_project(conn, "LAB", "lab", tmp_path)
    store.add_change(conn, "LAB", "x")
    yield conn
    conn.close()


def save(db, raw: str = "", prompt: str = "q", stderr: str = "") -> int:
    call_id = store.record_call(db, "LAB-1", stage="charter", persona="fast-cheap", run_id="r", started_at="then",
                                seconds=1.0, outcome="ok")
    records.save(db, "LAB-1", call_id, prompt, CallResult(raw=raw, stderr=stderr))
    return call_id


def event(text: str, **more) -> str:
    return json.dumps({"type": "tool_result", "content": [{"text": text}], **more})


def findings(db):
    return [dict(r) for r in db.execute("SELECT * FROM findings ORDER BY id")]


def test_a_record_holds_everything_exactly_as_it_came(db, steer_home):
    raw = '{"type":"init",  "n": 1.50}\nnot json at all\n{"text": "\\u00e9 ok"}\n'
    call_id = save(db, raw, prompt="What is this?", stderr="a warning")
    first, *middle, last = records.read(db, call_id).splitlines(keepends=True)
    assert json.loads(first) == {"steerme": "prompt", "text": "What is this?"} and "".join(middle) == raw
    assert json.loads(last) == {"steerme": "end", "stderr": "a warning"}
    row = db.execute("SELECT record, record_sha FROM calls").fetchone()
    assert row["record"] == f"LAB-1/{call_id}.jsonl.gz" and (steer_home / "records" / row["record"]).is_file()
    assert findings(db) == []


@pytest.mark.parametrize("name", SECRETS)
@pytest.mark.parametrize("where", ["prompt", "event", "plain line", "stderr"])
def test_a_planted_secret_is_masked_wherever_it_is(db, name, where):
    text = f"before {planted(name)} after"
    given = {"prompt": {"prompt": text}, "event": {"raw": event(text)}, "plain line": {"raw": text + "\n"},
             "stderr": {"stderr": text}}[where]
    kept = records.read(db, save(db, **given))
    [found] = findings(db)
    assert SECRETS[name] not in kept and "before" in kept and "after" in kept
    assert f"[SECRET masked: {kind_of(name)} #{found['fingerprint']}]" in kept and found["kind"] == kind_of(name)
    assert found["fingerprint"] in "".join(log.read("WARN")) and SECRETS[name] not in "".join(log.read())


def test_only_the_line_with_the_secret_is_rewritten(db):
    untouched = '{"a":1,   "b": "\\u00e9"}'
    kept = records.read(db, save(db, f"{untouched}\n{event(SECRETS['github-token'])}\n"))
    assert kept.splitlines()[1] == untouched and json.loads(kept.splitlines()[2])["type"] == "tool_result"


def test_once_recognised_a_secret_is_masked_everywhere(db):
    """`PASSWORD=...` gives it away in one place; the answer may repeat it without saying what it is."""
    raw = f"{event(planted('password'))}\n{event('so you log in with ' + SECRETS['password'])}\n"
    assert SECRETS["password"] not in records.read(db, save(db, raw))
    assert findings(db)[0]["times"] == 2


def test_a_field_s_name_gives_its_value_away(db):
    kept = records.read(db, save(db, json.dumps({"input": {"api_key": SECRETS["password"]}})))
    assert SECRETS["password"] not in kept


def test_a_secret_inside_text_that_is_itself_json(db):
    inner = json.dumps({"password": SECRETS["password"]})
    assert SECRETS["password"] not in records.read(db, save(db, event(json.dumps({"file": inner}))))


def test_a_secret_cut_in_two_by_a_stream_is_still_found(db):
    secret = SECRETS["github-token"]

    def delta(text, step=3):
        return json.dumps({"event": "step_update", "step_update": {"step_index": step, "text_delta": text}})

    raw = "\n".join([delta("it is " + secret[:9]), delta("other", step=4), delta(secret[9:30]),
                     delta(secret[30:] + " ok")])
    kept = records.read(db, save(db, raw))
    assert secret[:9] not in kept and secret[9:30] not in kept and secret[30:] not in kept
    assert "it is " in kept and " ok" in kept and "other" in kept and len(findings(db)) == 1


def test_a_key_of_this_pc_is_masked_whatever_its_shape(db, monkeypatch):
    monkeypatch.setenv("MY_ODD_API_KEY", "zz-unusual-000-shape")
    assert "zz-unusual-000-shape" not in records.read(db, save(db, event("found zz-unusual-000-shape here")))
    assert findings(db)[0]["kind"] == "environment:MY_ODD_API_KEY"


@pytest.mark.parametrize("harmless", [
    "password = get_password()", "token: str = Field(...)", 'api_key = os.environ["API_KEY_1"]', "secret: SecretStr",
    'password="password"', "API_KEY=your-api-key-1234", "https://user:${TOKEN_1}@host",
    "the bearer authenticationscheme", "class sk-fading-circle-container", "input_tokens: 1234567890",
    "58c18d0f2b7e4a9d8c6b5a4f3e2d1c0b9a8f7e6d",
])
def test_ordinary_code_is_no_finding(db, harmless):
    save(db, event(harmless))
    assert findings(db) == []


def test_the_same_secret_has_the_same_fingerprint_and_it_needs_the_key(db, stored_keys):
    save(db, event(SECRETS["github-token"]))
    save(db, event("again " + SECRETS["github-token"]))
    save(db, event(SECRETS["aws-key"]))
    one, two, other = (f["fingerprint"] for f in findings(db))
    assert one == two != other
    stored_keys.clear()  # another PC, another key
    assert secrets.fingerprint(SECRETS["github-token"], keys.get_or_make("fingerprint")) != one


def test_a_damaged_record_is_noticed(db, steer_home):
    call_id = save(db, event("x"))
    path = steer_home / "records" / "LAB-1" / f"{call_id}.jsonl.gz"
    path.write_bytes(gzip.compress(b"something else"))
    with pytest.raises(ValueError, match="damaged"):
        records.read(db, call_id)
    path.unlink()
    with pytest.raises(ValueError, match="missing"):
        records.read(db, call_id)


def test_a_record_that_cannot_be_saved_is_an_error_but_stops_nothing(db, steer_home, monkeypatch):
    (steer_home / "records").write_text("a file where the folder should be")
    save(db, event("x"))
    assert "record" in log.read("ERROR")[0]


def test_without_the_key_nothing_is_saved_unmasked(db, steer_home, monkeypatch):
    def locked(*a):
        raise OSError("no access")

    monkeypatch.setattr(keys, "read", locked)
    save(db, event(SECRETS["github-token"]))
    assert not list((steer_home / "records").rglob("*.gz")) and log.read("ERROR")


def check(monkeypatch, capsys, value: str) -> str:
    monkeypatch.setattr(sys, "stdin", io.StringIO(value + "\n"))
    cli.main(["secret", "check"])
    return capsys.readouterr().out


def test_secret_check_says_where_a_key_was_seen_and_keeps_nothing(db, steer_home, capsys, monkeypatch):
    save(db, event(SECRETS["github-token"]))
    backup.run_if_due(db)  # the first command of the day does this; it is not what is tested here
    before = {p: p.read_bytes() for p in steer_home.rglob("*") if p.is_file() and "steer.db" not in p.name}
    rows = [tuple(r) for r in db.execute("SELECT * FROM findings")]
    out = check(monkeypatch, capsys, SECRETS["github-token"])
    assert "LAB-1" in out and "fast-cheap" in out and "replace" in out.lower() and SECRETS["github-token"] not in out
    assert "not seen" in check(monkeypatch, capsys, SECRETS["aws-key"])
    assert before == {p: p.read_bytes() for p in steer_home.rglob("*") if p.is_file() and "steer.db" not in p.name}
    assert rows == [tuple(r) for r in db.execute("SELECT * FROM findings")]


def test_secret_check_finds_a_key_the_mask_did_not_know(db, capsys, monkeypatch):
    call_id = save(db, event('the odd one is zz"odd"unknown'))
    out = check(monkeypatch, capsys, 'zz"odd"unknown')
    assert "not masked" in out.lower() and f"{call_id}.jsonl.gz" in out


def test_secret_check_finds_a_key_in_the_owner_s_own_notes(db, capsys, monkeypatch):
    store.set_state(db, "LAB-1", status="parked", note=f"it's {SECRETS['aws-key']}")
    out = check(monkeypatch, capsys, SECRETS["aws-key"])
    assert "not masked" in out.lower() and "steer.db" in out


def test_secret_check_finds_a_whole_private_key(db, capsys, monkeypatch):
    save(db, event(planted("private-key")))
    assert "LAB-1" in check(monkeypatch, capsys, planted("private-key"))


def test_secret_check_admits_what_it_cannot_compare(db, capsys, monkeypatch, stored_keys):
    save(db, event(SECRETS["github-token"]))
    stored_keys["fingerprint"] = b"another key" * 3
    assert "1 finding" in check(monkeypatch, capsys, SECRETS["github-token"])


def test_secret_check_wants_a_whole_key(db, monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO("abc\n"))
    with pytest.raises(SystemExit, match="at least"):
        cli.main(["secret", "check"])


@pytest.mark.skipif(os.name != "nt", reason="Windows Credential Manager")
def test_windows_keeps_a_key():
    name = f"test-{uuid.uuid4().hex}"
    assert READ_KEY(name) is None
    WRITE_KEY(name, bytes(range(32)))
    try:
        assert READ_KEY(name) == bytes(range(32))
    finally:
        keys.delete(name)
    assert READ_KEY(name) is None
