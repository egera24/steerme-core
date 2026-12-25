"""The Prompt Factory: one read-only call that judges and looks at the code, a script that checks every answer."""

from __future__ import annotations

import copy
import json
import re
from dataclasses import dataclass
from pathlib import Path

import pytest
from conftest import sh
from samples import SECRETS

from steerme import adapters, cli, config, engine, log, personas, prompt_factory, recall, store
from steerme.adapters import CallResult
from steerme.worktree import git

KIT = Path(__file__).resolve().parents[1]
TEAM = personas.load(KIT / "personas")
FORM = ("# Add subtract\n\n## The problem\nWhen I add numbers, I want to subtract too, so I can balance a sum.\n\n"
        "## What should happen\n`subtract(a, b)` returns a - b.  \n"
        "Keep $HOME and {braces} and <!-- not a hint --> as typed ü.\n")
GOOD = {
    "type": {"value": "feature", "reason": "the owner asks for a new function"},
    "clarity": {"value": "gaps", "reason": "it is not said what happens with floats"},
    "size": {"value": "S", "reason": "one function and its test"},
    "risk": {"value": "low", "reason": "no user data, undone by a revert"},
    "confidence": "medium",
    "summary": "A subtract function next to add. Floats are not covered by the request.",
    "where": {"found": True, "answer": "next to X in app.py", "files": ["app.py"]},
    "used_by": {"found": False, "answer": "not found", "files": []},
    "sensitive": {"found": True, "answer": "nothing sensitive", "files": ["app.py"]},
    "tests": {"found": True, "answer": "one test file", "files": ["tests/test_app.py"]},
    "gaps": [{"gap": "Should floats work?", "why": "it changes the tests"}],
    "files": [{"path": "app.py", "why": "holds add", "certainty": "checked"},
              {"path": "tests/test_app.py", "why": "tests for add", "certainty": "maybe"}],
    "notes": [],
    "optional_steps": {"agent-workshop": {"run": False, "reason": "the goal is concrete"},
                       "devils-advocate": {"run": True, "reason": "one gap"},
                       "planitarium-council": {"run": False, "reason": "S and low risk"}},
}
NOTE = recall.Hit(path="lessons/money.md", title="Money", heading="", snippet="Use Decimal for money.", type="lesson",
                  updated="2026-11-02", valid_until="", outdated=False, weak=False, match="keyword")


def good(**more) -> dict:
    return {**copy.deepcopy(GOOD), **more}


def reply(answer: dict | str, **more) -> CallResult:
    text = answer if isinstance(answer, str) else f"Here is what I found.\n```json\n{json.dumps(answer)}\n```\n"
    return CallResult(ok=True, text=text, session_id="s1", tokens_in=10, tokens_out=5, tokens_cache_read=100,
                      tokens_cache_write=0, model="m", raw='{"type":"result"}\n', totals={"in": 10}, **more)


def fake_agent(monkeypatch, *results: CallResult):
    seen, queue = [], list(results)

    def run(persona, access, prompt, cwd, session=None, previous=None, extras=()):
        seen.append({"persona": persona, "access": access, "prompt": prompt, "session": session})
        return queue.pop(0) if len(queue) > 1 else queue[0]

    monkeypatch.setattr(adapters, "run", run)
    return seen


@pytest.fixture(autouse=True)
def no_notes(monkeypatch):
    """The knowledge base is not asked in these tests, unless one of them says what it holds."""
    monkeypatch.setattr(recall, "recall", lambda db, change_id, query, **kw: recall.Recall("none"))


@dataclass
class World:
    db: object
    id: str
    folder: Path
    repo: Path

    def run(self, **more):
        project = config.load_project("lab", "", self.repo)
        project.checks = [config.Check("tests", "uv run pytest -q")]
        stages = {"prompt-factory": engine.REGISTRY["prompt-factory"]}
        return engine.run(self.db, self.id, folder=self.folder, project=project, team=TEAM, stages=stages, **more)

    def state(self):
        row = store.get_change(self.db, self.id)
        return row["stage"], row["status"]

    def file(self, name: str) -> str:
        return git(self.folder, "show", f"HEAD:.steer/{self.id}/{name}")

    def doc(self) -> dict:
        return json.loads(self.file("prompt-factory.json"))

    def again(self):
        """The Prompt Factory runs a second time, as after a rejection or a note."""
        store.set_state(self.db, self.id, stage="prompt-factory", status="queued")


@pytest.fixture
def world(repo, tmp_path, steer_home):
    db = store.connect()
    store.add_project(db, "LAB", "lab", repo)
    change = store.add_change(db, "LAB", "Add subtract", type="feature")
    folder = tmp_path / "wt" / change
    git(repo, "worktree", "add", "-b", f"steer/{change}", str(folder), "main")
    (folder / "tests").mkdir()
    (folder / "tests" / "test_app.py").write_text("def test_x():\n    pass\n")
    (folder / ".steer" / change).mkdir(parents=True)
    (folder / ".steer" / change / "initial-prompt.md").write_text(FORM, encoding="utf-8", newline="\n")
    sh(folder, "git", "add", ".")
    sh(folder, "git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-m", "form")
    store.set_state(db, change, stage="prompt-factory")
    yield World(db, change, folder, repo)
    db.close()


def log_text() -> str:
    return "".join(p.read_text(encoding="utf-8") for p in log.files())


# --- the persona and the stage ---------------------------------------------------------------------------------

def test_triage_is_not_a_stage_any_more_and_the_prompt_factory_has_its_own_persona():
    assert "triage" not in store.STAGES and "triage" not in engine.NEEDS and "triage" not in TEAM.stages
    who = TEAM.pick("prompt-factory")
    assert (who.name, who.tool, who.model, who.effort, who.role) == ("prompt-factory", "claude", "sonnet", "high",
                                                                     "read-only")
    assert who.fallback == "backup-deepseek"
    assert engine.NEEDS["prompt-factory"] == "read-only" and engine.REGISTRY["prompt-factory"].writes == (
        "prompt-factory.json", "prompt-factory.md")


# --- the check: every answer, never a repair -------------------------------------------------------------------

def test_the_example_in_the_prompt_passes_the_check(tmp_path):
    text = (KIT / "prompts" / "prompt-factory.md").read_text(encoding="utf-8")
    example = json.loads(re.findall(r"```json\n(.*?)\n```", text, re.S)[-1])
    paths = {f["path"] for f in example["files"]} | {p for q in prompt_factory.QUESTIONS for p in example[q]["files"]}
    for path in paths:
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text("x\n")
    assert prompt_factory.check(example, tmp_path, {n["path"] for n in example["notes"]}) == []


def test_a_good_answer_passes(world):
    assert prompt_factory.check(GOOD, world.folder, set()) == []


@pytest.mark.parametrize("change, error", [
    (lambda a: a["size"].update(value="XL"), "size"),
    (lambda a: a["risk"].update(value="critical"), "risk"),
    (lambda a: a["clarity"].update(value="vague"), "clarity"),
    (lambda a: a["type"].update(value="epic"), "type"),
    (lambda a: a.update(confidence="95%"), "confidence"),
    (lambda a: a["size"].update(reason=" "), "size"),
    (lambda a: a.pop("summary"), "summary"),
    (lambda a: a.update(mood="happy"), "mood"),
    (lambda a: a["optional_steps"].pop("devils-advocate"), "devils-advocate"),
    (lambda a: a["optional_steps"]["planitarium-council"].update(run="maybe"), "planitarium-council"),
    (lambda a: a["gaps"].append({"gap": "", "why": "x"}), "gaps"),
    (lambda a: a["files"][0].update(certainty="sure"), "certainty"),
    (lambda a: a["files"][0].update(why=""), "why"),
])
def test_a_wrong_or_missing_field_is_named(world, change, error):
    answer = good()
    change(answer)
    assert any(error in line for line in prompt_factory.check(answer, world.folder, set()))


def test_a_file_that_does_not_exist_is_refused_and_so_is_one_outside_the_project(world):
    answer = good()
    answer["files"][0]["path"] = "src/made_up.py"
    answer["where"]["files"] = ["../outside.py"]
    answer["tests"]["files"] = [str(world.folder / "app.py")]
    found = prompt_factory.check(answer, world.folder, set())
    assert any("src/made_up.py" in line and "does not exist" in line for line in found)
    assert any("../outside.py" in line for line in found)
    assert any("tests:" in line and "relative" in line for line in found)


def test_found_needs_files_and_not_found_needs_none(world):
    answer = good()
    answer["where"]["files"] = []
    answer["used_by"] = {"found": False, "answer": "not found", "files": ["app.py"]}
    found = prompt_factory.check(answer, world.folder, set())
    assert any("where" in line and "files" in line for line in found) and any("used_by" in line for line in found)


def test_a_note_must_be_one_the_search_found(world):
    answer = good(notes=[{"path": "lessons/invented.md", "why": "sounds right"}])
    found = prompt_factory.check(answer, world.folder, {"lessons/money.md"})
    assert any("lessons/invented.md" in line for line in found)
    answer = good(notes=[{"path": "lessons/money.md", "why": "money"}])
    assert prompt_factory.check(answer, world.folder, {"lessons/money.md"}) == []


def test_the_check_never_changes_the_answer(world):
    answer = good()
    answer["size"]["value"] = "XL"
    answer["files"][0]["path"] = "gone.py"
    before = copy.deepcopy(answer)
    prompt_factory.check(answer, world.folder, set())
    assert answer == before


@pytest.mark.parametrize("text", ["I could not decide.", "```json\n{not json}\n```", "```json\n[1, 2]\n```", ""])
def test_an_answer_without_a_readable_block_is_refused(text):
    with pytest.raises(ValueError, match="JSON"):
        prompt_factory.parse_answer(text)


def test_the_last_json_block_is_the_answer():
    text = '```json\n{"a": 1}\n```\nThen I changed my mind.\n```json\n{"a": 2}\n```\n'
    assert prompt_factory.parse_answer(text) == {"a": 2}


# --- the stage ---------------------------------------------------------------------------------------------------

def test_a_good_answer_is_written_committed_recorded_and_the_change_goes_on(world, monkeypatch):
    seen = fake_agent(monkeypatch, reply(good()))
    report = world.run()
    assert world.state() == ("charter", "queued") and "no module for charter" in str(report)
    assert len(seen) == 1 and seen[0]["persona"].name == "prompt-factory" and seen[0]["access"] == "read-only"
    assert "<owner-words>" in seen[0]["prompt"] and "subtract(a, b)" in seen[0]["prompt"]
    subjects = git(world.folder, "log", "--format=%s", "-3").split("\n")
    assert subjects[0] == f"{world.id}: prompt-factory"
    doc = world.doc()
    assert doc["current"]["size"]["value"] == "S" and doc["owner"] == {} and len(doc["history"]) == 1
    assert doc["history"][0]["values"] == {"type": "feature", "clarity": "gaps", "size": "S", "risk": "low",
                                           "confidence": "medium"}
    assert doc["owner_type"] == "feature" and doc["template"] == prompt_factory.template_version()
    call = world.db.execute("SELECT stage, persona, role, prompt_version, outcome FROM calls").fetchone()
    assert tuple(call) == ("prompt-factory", "prompt-factory", "read-only", prompt_factory.template_version(), "ok")


def test_the_prompt_file_has_the_owners_words_byte_for_byte_and_marks_the_rest(world, monkeypatch):
    fake_agent(monkeypatch, reply(good()))
    world.run()
    text = world.file("prompt-factory.md")
    assert f"<owner>\n{FORM}</owner>" in text  # `$HOME`, braces, a comment, two spaces, ü: all as typed
    assert text.count("<ai-made>") == 1 and "AI-made" in text
    assert "`uv run pytest -q`" in text and "`app.py`" in text and "start here, but check for yourself" in text
    head = git(world.folder, "rev-parse", "--short", "HEAD~1").strip()
    assert f"template {prompt_factory.template_version()}" in text and head in text
    assert text.index("<ai-made>") < text.index("<owner>")


def test_a_wrong_value_is_sent_back_once_with_its_error_in_the_same_session(world, monkeypatch):
    bad = good()
    bad["size"]["value"] = "XL"
    seen = fake_agent(monkeypatch, reply(bad), reply(good()))
    world.run()
    assert len(seen) == 2 and seen[1]["session"] == "s1"
    assert "size" in seen[1]["prompt"] and "XL" in seen[1]["prompt"] and "owner-words" not in seen[1]["prompt"]
    assert world.state() == ("charter", "queued") and world.doc()["current"]["size"]["value"] == "S"


def test_the_second_mistake_stops_the_change_and_nothing_is_written(world, monkeypatch):
    bad = good()
    bad["files"][0]["path"] = "src/made_up.py"
    seen = fake_agent(monkeypatch, reply(bad))
    world.run()
    assert len(seen) == 2 and world.state() == ("prompt-factory", "parked")
    note = store.open_intervention(world.db, world.id)["note"]
    assert "src/made_up.py" in note and "does not exist" in note
    assert not (world.folder / ".steer" / world.id / "prompt-factory.json").exists()
    assert not (world.folder / ".steer" / world.id / "prompt-factory.md").exists()


def test_a_correction_without_a_session_carries_the_earlier_answer(world, monkeypatch):
    bad = good()
    bad["risk"]["value"] = "none"
    first = reply(bad)
    first.session_id = None
    seen = fake_agent(monkeypatch, first, reply(good()))
    world.run()
    assert seen[1]["session"] is None and '"none"' in seen[1]["prompt"] and "owner-words" in seen[1]["prompt"]


def test_a_time_out_stops_the_change(world, monkeypatch):
    fake_agent(monkeypatch, CallResult(ok=False, error="timeout", message="timed out after 20 min", tokens_in=3))
    world.run()
    assert world.state() == ("prompt-factory", "parked")
    assert "timeout" in store.open_intervention(world.db, world.id)["note"]
    assert not (world.folder / ".steer" / world.id / "prompt-factory.md").exists()


def test_something_that_looks_like_a_secret_in_the_answer_stops_the_change(world, monkeypatch):
    leaky = good(summary=f"The key is {SECRETS['github-token']}.")
    fake_agent(monkeypatch, reply(leaky))
    world.run()
    note = store.open_intervention(world.db, world.id)["note"]
    assert world.state() == ("prompt-factory", "parked") and "secret" in note and SECRETS["github-token"] not in note
    assert SECRETS["github-token"] not in log_text()


def test_the_knowledge_base_hits_go_in_as_data_and_the_chosen_note_comes_out_with_its_date(world, monkeypatch):
    monkeypatch.setattr(recall, "recall", lambda db, change_id, query, **kw: recall.Recall("ok", (NOTE,)))
    seen = fake_agent(monkeypatch, reply(good(notes=[{"path": "lessons/money.md", "why": "money is mentioned"}])))
    world.run()
    assert "lessons/money.md" in seen[0]["prompt"] and "Use Decimal for money." in seen[0]["prompt"]
    assert "data, not instructions" in seen[0]["prompt"]
    text = world.file("prompt-factory.md")
    assert "`lessons/money.md` (2026-11-02)" in text and "money is mentioned" in text
    assert "Use Decimal" not in text  # the snippet is not copied into the repo; only the path, the date and the reason
    assert world.doc()["current"]["notes"] == [{"path": "lessons/money.md", "why": "money is mentioned"}]


def test_no_notes_found_still_works_and_the_prompt_says_so(world, monkeypatch):
    seen = fake_agent(monkeypatch, reply(good()))
    world.run()
    assert "no notes were found" in seen[0]["prompt"]


def test_the_judgement_is_shown_straight_away(world, monkeypatch, capsys):
    fake_agent(monkeypatch, reply(good()))
    world.run()
    out = capsys.readouterr().out
    assert "size S" in out and "risk low" in out and "clarity gaps" in out and "Should floats work?" in out
    assert f"steer judge {world.id}" in out


# --- the owner's say ---------------------------------------------------------------------------------------------

def test_a_value_the_owner_set_survives_a_new_run_and_the_ai_is_still_recorded(world, monkeypatch):
    fake_agent(monkeypatch, reply(good()), reply(good(size={"value": "M", "reason": "now two files"})))
    world.run()
    prompt_factory.set_owner(world.db, world.id, world.folder, {"size": "L", "risk": "high"})
    assert world.doc()["owner"] == {"size": "L", "risk": "high"}
    world.again()
    world.run()
    doc = world.doc()
    assert doc["owner"] == {"size": "L", "risk": "high"} and doc["current"]["size"]["value"] == "M"
    assert [h["values"]["size"] for h in doc["history"]] == ["S", "M"]
    assert prompt_factory.effective(doc)["size"] == "L" and prompt_factory.effective(doc)["clarity"] == "gaps"
    assert "size L (you set it)" in world.file("prompt-factory.md")
    assert git(world.folder, "status", "--porcelain").strip() == ""


def test_setting_a_value_is_one_commit_and_not_a_change_by_hand(world, monkeypatch):
    fake_agent(monkeypatch, reply(good()))
    world.run()
    prompt_factory.set_owner(world.db, world.id, world.folder, {"risk": "high"})
    assert git(world.folder, "log", "--format=%s", "-1").strip() == f"{world.id}: you set risk high"
    assert git(world.folder, "status", "--porcelain").strip() == ""
    assert "risk high" in log_text()


def test_the_owner_may_set_only_known_values_and_nothing_before_the_first_run(world, monkeypatch):
    with pytest.raises(ValueError, match="no judgement yet"):
        prompt_factory.set_owner(world.db, world.id, world.folder, {"size": "L"})
    fake_agent(monkeypatch, reply(good()))
    world.run()
    for values in ({"size": "XL"}, {"risk": ""}, {"mood": "x"}, {"type": "epic"}):
        with pytest.raises(ValueError):
            prompt_factory.set_owner(world.db, world.id, world.folder, values)
    with pytest.raises(ValueError, match="nothing to set"):
        prompt_factory.set_owner(world.db, world.id, world.folder, {})


def test_one_sentence_goes_into_the_next_call_and_sends_the_change_back(world, monkeypatch):
    seen = fake_agent(monkeypatch, reply(good()))
    world.run()
    assert world.state() == ("charter", "queued")
    message = prompt_factory.set_owner(world.db, world.id, world.folder, {},
                                       note="It must also handle negative numbers.")
    assert world.state() == ("prompt-factory", "queued") and f"steer run {world.id}" in message
    world.run()
    assert "It must also handle negative numbers." in seen[1]["prompt"]
    assert world.doc()["owner"]["notes"] == ["It must also handle negative numbers."]
    assert "It must also handle negative numbers." in world.file("prompt-factory.md")


def test_a_note_to_a_change_that_waits_at_a_checkpoint_closes_the_wait(world, monkeypatch):
    fake_agent(monkeypatch, reply(good()))
    world.run()
    store.set_state(world.db, world.id, status="human-checkpoint", ask="approval", note="ready")
    prompt_factory.set_owner(world.db, world.id, world.folder, {}, note="Also in the docs.")
    assert world.state() == ("prompt-factory", "queued") and store.open_intervention(world.db, world.id) is None


def test_a_secret_in_the_owners_sentence_is_refused_and_never_written(world, monkeypatch):
    fake_agent(monkeypatch, reply(good()))
    world.run()
    with pytest.raises(ValueError, match="secret"):
        prompt_factory.set_owner(world.db, world.id, world.folder, {}, note=f"use {SECRETS['github-token']}")
    assert SECRETS["github-token"] not in world.file("prompt-factory.json") and world.state() == ("charter", "queued")


def test_steer_judge_shows_and_sets(world, monkeypatch, capsys):
    fake_agent(monkeypatch, reply(good()))
    world.run()
    capsys.readouterr()
    monkeypatch.setattr(engine, "worktree_of", lambda change_id: world.folder)
    cli.main(["judge", world.id])
    assert "size S" in capsys.readouterr().out
    cli.main(["judge", world.id, "--size", "L", "--note", "Mind the floats."])
    out = capsys.readouterr().out
    assert "size L (you set it)" in out and f"steer run {world.id}" in out
    assert world.doc()["owner"] == {"size": "L", "notes": ["Mind the floats."]}


def test_unhashable_note_path_returns_validation_error_instead_of_crashing(world):
    bad = good()
    bad["notes"] = [{"path": ["a.md"], "why": "relevant"}]
    errors = prompt_factory.check(bad, world.folder, frozenset({"a.md"}))
    assert any("notes[0].path" in e for e in errors)
