"""Knowledge-base recall: one search per change through the ai-memory command line, and it never stops a change."""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import pytest

from steerme import cli, initial_prompt, log, recall, settings, store

HIT = {"path": "lessons/cap-the-embedding-input.md", "title": "Cap every embedding input", "heading": "Latency",
       "snippet": "… a long note goes through the pieces …", "type": "lesson", "status": "current",
       "updated": "2026-11-25", "project": "ai-memory", "state": "", "valid_until": "2027-11-30", "outdated": False,
       "match": "keyword", "score": 0.2, "exact": True, "weak": False}
OTHER = HIT | {"path": "plans/x.md", "title": "Plan X", "heading": "", "type": "plan", "weak": True}


@pytest.fixture
def db(tmp_path):
    conn = store.connect(tmp_path / "steer.db")
    store.add_project(conn, "lab", "agent-delivery-lab", tmp_path)
    store.add_change(conn, "lab", "Add subtract")
    yield conn
    conn.close()


def fake(tmp_path: Path, stdout: str = "", code: int = 0, stderr: str = "", sleep: float = 0) -> list[str]:
    """A stand-in for `ai-memory`: it keeps the arguments it got and prints what the test says."""
    script = tmp_path / "fake_ai_memory.py"
    script.write_text(
        "import json, sys, time\n"
        f"open({str(tmp_path / 'argv.json')!r}, 'w').write(json.dumps(sys.argv[1:]))\n"
        f"time.sleep({sleep})\n"
        f"sys.stdout.write({stdout!r}); sys.stderr.write({stderr!r}); sys.exit({code})\n", encoding="utf-8")
    return [sys.executable, str(script)]


def said(hits: list[dict], degraded=None) -> str:
    return json.dumps({"degraded": degraded, "hits": hits})


def rows(db):
    return [dict(r) for r in db.execute("SELECT * FROM recalls ORDER BY id")]


def logged() -> str:
    return "\n".join(log.read())


def test_the_hits_are_read_and_the_search_is_recorded(db, tmp_path):
    command = fake(tmp_path, said([HIT, OTHER]))
    found = recall.recall(db, "LAB-1", "subtract numbers", command=command)
    assert found.outcome == "ok" and [h.path for h in found.hits] == [HIT["path"], OTHER["path"]]
    first, second = found.hits
    assert (first.title, first.heading, first.type, first.updated, first.weak) == (
        "Cap every embedding input", "Latency", "lesson", "2026-11-25", False)
    assert second.weak and not second.outdated
    [row] = rows(db)
    assert (row["change_id"], row["outcome"], row["hits"]) == ("LAB-1", "ok", 2)
    assert json.loads(row["paths"]) == [HIT["path"], OTHER["path"]] and row["seconds"] >= 0


def test_it_asks_for_json_and_passes_the_words_as_they_are(db, tmp_path):
    command = fake(tmp_path, said([]))
    recall.recall(db, "LAB-1", "subtract two numbers", project="ai-coding", limit=7, command=command)
    argv = json.loads((tmp_path / "argv.json").read_text())
    assert argv[:1] == ["search"] and "--json" in argv and "--" in argv
    assert argv[argv.index("--limit") + 1] == "7" and argv[argv.index("--project") + 1] == "ai-coding"
    assert "subtract two numbers" in " ".join(argv)


def test_no_hits_is_not_a_problem(db, tmp_path):
    found = recall.recall(db, "LAB-1", "nothing like it", command=fake(tmp_path, said([])))
    assert found.outcome == "none" and found.hits == ()
    assert rows(db)[0]["outcome"] == "none" and rows(db)[0]["hits"] == 0
    assert log.read(level="WARN") == []


def test_no_knowledge_base_set_up_stops_nothing(db, monkeypatch):
    monkeypatch.setattr(recall.shutil, "which", lambda name: None)
    found = recall.recall(db, "LAB-1", "anything")
    assert found.outcome == "unavailable" and found.hits == ()
    assert rows(db)[0]["outcome"] == "unavailable"
    assert any("steer config ai_memory_command" in line for line in log.read(level="WARN"))


def test_a_command_that_does_not_exist_stops_nothing(db, tmp_path):
    found = recall.recall(db, "LAB-1", "anything", command=[str(tmp_path / "gone" / "ai-memory.exe")])
    assert found.outcome == "unavailable" and rows(db)[0]["outcome"] == "unavailable"


def test_a_failing_search_stops_nothing_and_its_error_text_is_not_logged(db, tmp_path):
    command = fake(tmp_path, code=3, stderr="Traceback ... password=hunter2hunter2")
    found = recall.recall(db, "LAB-1", "anything", command=command)
    assert found.outcome == "failed" and found.hits == () and rows(db)[0]["outcome"] == "failed"
    assert "hunter2" not in logged() and any("failed" in line for line in log.read(level="WARN"))


@pytest.mark.parametrize("output", ["not json at all", json.dumps({"results": []}), json.dumps({"hits": "x"}),
                                    json.dumps({"hits": [{"title": "no path"}]})])
def test_a_changed_output_format_is_a_failure_not_a_guess(db, tmp_path, output):
    found = recall.recall(db, "LAB-1", "anything", command=fake(tmp_path, output))
    assert found.outcome == "failed" and found.hits == ()
    assert any("not readable" in line for line in log.read(level="WARN"))


def test_a_search_that_takes_too_long_is_stopped(db, tmp_path):
    found = recall.recall(db, "LAB-1", "anything", command=fake(tmp_path, said([HIT]), sleep=30), timeout=1)
    assert found.outcome == "timeout" and found.hits == () and rows(db)[0]["outcome"] == "timeout"


def test_the_words_of_the_search_are_never_stored_or_logged(db, tmp_path):
    secret = "my very private sentence about payroll"
    recall.recall(db, "LAB-1", secret, command=fake(tmp_path, said([HIT])))
    assert "payroll" not in logged()
    assert "payroll" not in json.dumps(rows(db))


def test_a_long_snippet_is_cut_and_extra_hits_are_dropped(db, tmp_path):
    many = [HIT | {"path": f"n/{i}.md", "snippet": "x" * 5000} for i in range(5)]
    found = recall.recall(db, "LAB-1", "q", limit=3, command=fake(tmp_path, said(many)))
    assert len(found.hits) == 3 and all(len(h.snippet) <= recall.SNIPPET_MAX for h in found.hits)


def test_a_degraded_search_is_marked(db, tmp_path):
    found = recall.recall(db, "LAB-1", "q", command=fake(tmp_path, said([HIT], degraded="semantic search is off")))
    assert found.outcome == "ok" and found.degraded == "semantic search is off"
    assert rows(db)[0]["degraded"] == "semantic search is off"
    assert any("degraded" in line for line in log.read(level="WARN"))


def test_the_command_comes_from_the_setting_then_from_the_path(tmp_path, monkeypatch):
    on_path = tmp_path / "on-path" / "ai-memory.exe"
    monkeypatch.setattr(recall.shutil, "which", lambda name: str(on_path))
    assert recall.program() == [str(on_path)]
    chosen = tmp_path / "chosen.exe"
    chosen.write_text("")
    settings.put("ai_memory_command", str(chosen))
    assert recall.program() == [str(chosen)]


def test_steer_config_takes_a_file_for_the_command(tmp_path, capsys):
    program = tmp_path / "ai-memory.exe"
    program.write_text("")
    cli.main(["config", "ai_memory_command", str(program)])
    assert settings.get("ai_memory_command") == str(program.resolve())
    with pytest.raises(SystemExit, match="no such file"):
        cli.main(["config", "ai_memory_command", str(tmp_path / "missing.exe")])


def test_the_query_is_the_title_and_the_story_and_not_the_housekeeping():
    form = ("# Add subtract\n\n## The problem\nWhen I add numbers, I want to subtract too.\n\n"
            "## What should happen\n`subtract(a, b)` returns a minus b.\n\n## Priority\nnow\n\n"
            "## Out of scope / don't touch\nthe parser\n\n## Links, screenshots, logs\nhttps://x.example/log\n")
    query = recall.query_for(form)
    assert query.startswith("Add subtract") and "subtract too" in query and "minus b" in query
    assert "now" not in query.split() and "parser" not in query and "x.example" not in query
    assert "\n" not in query


def test_a_long_form_gives_a_short_query_cut_at_a_word():
    form = "# T\n\n## The problem\n" + "word " * 500
    query = recall.query_for(form)
    assert len(query) <= recall.QUERY_MAX and not query.endswith("wor") and query.endswith("word")


def test_the_query_of_a_real_form_template_is_not_empty(tmp_path):
    text = initial_prompt.clean(initial_prompt.template("bug", "Crash on save").replace(
        "## What happened *\n", "## What happened *\nIt crashes.\n"))
    assert recall.query_for(text).startswith("Crash on save")


def test_an_older_database_gets_the_recalls_table(tmp_path):
    path = tmp_path / "old.db"
    old = sqlite3.connect(path)
    for script in store.MIGRATIONS[:5]:
        for statement in script.split(";"):
            old.execute(statement)
    old.execute("PRAGMA user_version = 5")
    old.commit()
    old.close()
    conn = store.connect(path)
    assert conn.execute("SELECT count(*) FROM recalls").fetchone()[0] == 0
    conn.close()
