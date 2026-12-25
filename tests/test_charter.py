"""The Charter: a writer that settles every gap, a format check, and questions that survive a closed window."""

from __future__ import annotations

import io
import json
import re
from dataclasses import dataclass
from pathlib import Path

import pytest
from conftest import sh
from samples import SECRETS
from test_prompt_factory import FORM, fake_agent, good, reply

from steerme import (
    charter,
    charter_check,
    config,
    engine,
    initial_prompt,
    log,
    personas,
    prompt_factory,
    recall,
    store,
    worktree,
)
from steerme.adapters import CallResult
from steerme.worktree import git

KIT = Path(__file__).resolve().parents[1]
TEAM = personas.load(KIT / "personas")
BODY = """## Summary
You want `subtract(a, b)` next to `add` ("subtract two numbers"), so you can balance a sum.

## In scope
- A `subtract` function that returns a minus b. (you)

## Out of scope
- Decimal numbers. (A-1)

## Assumptions
A-1: Only whole numbers are needed, like `add`.

## Acceptance criteria
AC-1 [unit] When I call subtract(5, 3), the result is 2. (you)
AC-2 [unit] When I call subtract(3, 5), the result is -2. (A-1)

## Risks
- Nobody has asked for decimals yet.
"""
GAPS = [{"id": "G-1", "how": "assumption", "ref": "A-1", "note": "whole numbers, like add"}]


def charter_reply(body: str = BODY, gaps: list | None = None, **more) -> CallResult:
    control = {"status": "charter", "gaps": GAPS if gaps is None else gaps}
    text = f"```json\n{json.dumps(control)}\n```\n<charter>\n{body}</charter>\n"
    return reply(text, **more)


def say(**control) -> CallResult:
    return reply(f"```json\n{json.dumps(control)}\n```\n")


def question(text="Whole numbers only?", gap="G-1") -> CallResult:
    return say(status="question", gap=gap, question=text, why="it decides the criteria")


def split(*titles: str) -> CallResult:
    return say(status="split", why="two separate jobs",
               parts=[{"title": t, "summary": f"the {t} part"} for t in titles])


@pytest.fixture(autouse=True)
def no_notes(monkeypatch):
    monkeypatch.setattr(recall, "recall", lambda db, change_id, query, **kw: recall.Recall("none"))


@pytest.fixture(autouse=True)
def nobody_answers(monkeypatch):
    """Unless a test says who answers, the owner is away."""
    monkeypatch.setattr(charter, "ask_owner", lambda text: None)


def answers(monkeypatch, *given: str | None) -> list[str]:
    """The owner answers with these, in order; the questions put to the owner are kept."""
    seen, queue = [], list(given)
    monkeypatch.setattr(charter, "ask_owner", lambda text: (seen.append(text), queue.pop(0) if queue else None)[1])
    return seen


@dataclass
class World:
    db: object
    id: str
    folder: Path
    repo: Path

    def run(self, **more):
        project = config.load_project("lab", "", self.repo)
        stages = {k: engine.REGISTRY[k] for k in ("prompt-factory", "charter")}
        return engine.run(self.db, self.id, folder=self.folder, project=project, team=TEAM, stages=stages, **more)

    def state(self):
        row = store.get_change(self.db, self.id)
        return row["stage"], row["status"]

    def file(self, name: str, change: str | None = None) -> str:
        return git(self.folder, "show", f"HEAD:.steer/{change or self.id}/{name}")

    def questions(self) -> dict:
        return json.loads(self.file("charter-questions.json"))

    def kind(self):
        row = store.open_intervention(self.db, self.id)
        return row["kind"] if row else None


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

def test_the_charter_has_its_own_persona_on_the_planners_model():
    who = TEAM.pick("charter")
    assert (who.name, who.tool, who.model, who.effort, who.role, who.fallback) == (
        "charter", "claude", "opus", "high", "read-only", "backup-gemini")
    stage = engine.REGISTRY["charter"]
    assert stage.writes == ("charter.md",) and stage.approval
    assert stage.maybe == ("charter-questions.json", "charter-approval.json")


# --- the format check: no AI, never a repair -------------------------------------------------------------------

def problems(body: str, **more) -> list[str]:
    return charter_check.check(body, **more)[0]


def test_the_example_charter_in_the_prompt_passes_the_check():
    text = (KIT / "prompts" / "charter.md").read_text(encoding="utf-8")
    assert problems(re.search(r"<charter>\n(.*?)</charter>", text, re.DOTALL)[1]) == []


def test_the_good_body_passes_and_its_assumptions_are_found():
    errors, assumptions = charter_check.check(BODY)
    assert errors == [] and assumptions == {"A-1"}


@pytest.mark.parametrize("change, error", [
    (lambda b: b.replace("AC-2 [unit]", "AC-2 [integration]"), "AC-2"),
    (lambda b: b.replace("AC-2 [unit] When I call subtract(3, 5), the result is -2. (A-1)",
                         "AC-2 [unit] When I call subtract(3, 5), the result is -2."), "AC-2"),
    (lambda b: b.replace("AC-2", "AC-1"), "twice"),
    (lambda b: b.replace("(A-1)\n\n## Assumptions", "(A-9)\n\n## Assumptions"), "A-9"),
    (lambda b: b.replace("AC-2 [unit]", "The page must also be fast.\nAC-2 [unit]"), "must also be fast"),
    (lambda b: b.replace("- A `subtract` function that returns a minus b. (you)",
                         "- A `subtract` function that returns a minus b."), "In scope"),
    (lambda b: b.replace("## Risks", "## Open questions\n- Which format?\n\n## Risks"), "Open questions"),
    (lambda b: b.replace("## Out of scope\n- Decimal numbers. (A-1)\n\n", ""), "Out of scope"),
    (lambda b: "# My own title\n\n" + b, "before the first"),
    (lambda b: b.replace("## In scope", "## Risks\n- x\n\n## In scope", 1), "order"),
    (lambda b: b + "- two\n- three\n- four\n", "Risks"),
    (lambda b: b.replace("AC-1 [unit] When I call subtract(5, 3), the result is 2. (you)\n"
                         "AC-2 [unit] When I call subtract(3, 5), the result is -2. (A-1)\n", ""), "criteria"),
    (lambda b: b.replace("A-1: Only whole numbers are needed, like `add`.", "Only whole numbers."), "Assumptions"),
])
def test_a_wrong_charter_is_named(change, error):
    assert any(error in line for line in problems(change(BODY)))


def test_a_criterion_may_carry_an_indented_example_and_a_manual_level():
    body = BODY.replace("(you)\nAC-2", "(you)\n  Example: 5 - 3 gives 2.\nAC-2") + "\n"
    body = body.replace("## Risks", "AC-3 [manual] The page looks right to me. (you)\n\n## Risks")
    assert problems(body) == []


def test_none_is_a_fine_list_of_assumptions():
    body = BODY.replace("A-1: Only whole numbers are needed, like `add`.", "None.").replace("(A-1)", "(you)")
    assert problems(body) == []


def test_every_listed_gap_must_be_settled_and_each_way_needs_what_it_rests_on():
    found = lambda gaps, **kw: charter_check.settled(gaps, ["G-1", "G-2"], {"Q-1"}, {"A-1"}, **kw)  # noqa: E731
    both = [{"id": "G-1", "how": "project", "ref": None, "note": "see app.py"},
            {"id": "G-2", "how": "asked", "ref": "Q-1", "note": "you said whole numbers"}]
    assert found(both) == []
    assert any("G-2" in e for e in found(both[:1]))
    assert any("G-1" in e for e in found([{**both[0], "note": " "}, both[1]]))
    assert any("Q-7" in e for e in found([both[0], {**both[1], "ref": "Q-7"}]))
    assert any("A-5" in e for e in found([both[0], {"id": "G-2", "how": "assumption", "ref": "A-5", "note": "x"}]))
    assert any("how" in e for e in found([both[0], {**both[1], "how": "guess"}]))
    assert found([*both, {"id": "G-3", "how": "project", "ref": None, "note": "found while writing"}]) == []
    assert any("twice" in e for e in found([*both, both[0]]))


# --- the stage: a Charter ----------------------------------------------------------------------------------------

def test_a_charter_is_written_with_the_judgement_on_top_and_waits_for_the_owner(world, monkeypatch, capsys):
    seen = fake_agent(monkeypatch, reply(good()), charter_reply())
    report = world.run()
    assert world.state() == ("charter", "human-checkpoint") and world.kind() == "approval"
    assert "steer approve LAB-1" in str(report)
    text = world.file("charter.md")
    assert text.startswith("# LAB-1: Add subtract\n") and "**Status:** draft v1" in text
    assert "type feature · clarity gaps · size S · risk low · confidence medium" in text
    assert text.endswith(BODY) and git(world.folder, "log", "--format=%s", "-1").strip() == "LAB-1: charter"
    assert seen[1]["persona"].name == "charter" and seen[1]["access"] == "read-only"
    assert "Should floats work?" in seen[1]["prompt"] and "G-1" in seen[1]["prompt"]
    assert "subtract(a, b)" in seen[1]["prompt"]  # the owner's words reach the writer through prompt-factory.md
    assert "Add subtract" in capsys.readouterr().out


def test_the_value_the_owner_set_is_on_top_of_the_charter(world, monkeypatch):
    fake_agent(monkeypatch, reply(good()), charter_reply())
    world.run()
    store.set_state(world.db, world.id, stage="prompt-factory", status="queued")
    prompt_factory.set_owner(world.db, world.id, world.folder, {"risk": "high"})
    store.set_state(world.db, world.id, stage="charter", status="queued")
    world.run()
    assert "risk high (you set it)" in world.file("charter.md")


def test_a_gap_nobody_settled_is_sent_back_once_in_the_same_session(world, monkeypatch):
    seen = fake_agent(monkeypatch, reply(good()), charter_reply(gaps=[]), charter_reply())
    world.run()
    assert len(seen) == 3 and seen[2]["session"] == "s1" and "G-1" in seen[2]["prompt"]
    assert "subtract(a, b)" not in seen[2]["prompt"]  # the session already has it
    assert world.state() == ("charter", "human-checkpoint")


def test_the_second_mistake_stops_the_change_and_writes_no_charter(world, monkeypatch):
    seen = fake_agent(monkeypatch, reply(good()), charter_reply(gaps=[]))
    world.run()
    assert len(seen) == 3 and world.state() == ("charter", "parked")
    assert "G-1" in store.open_intervention(world.db, world.id)["note"]
    assert not (world.folder / ".steer" / world.id / "charter.md").exists()


def test_an_untagged_line_is_refused_and_corrected_once(world, monkeypatch):
    bad = BODY.replace("(A-1)\nAC", "\nAC").replace("is -2. (A-1)", "is -2.")
    seen = fake_agent(monkeypatch, reply(good()), charter_reply(bad), charter_reply())
    world.run()
    assert "AC-2" in seen[2]["prompt"] and world.state() == ("charter", "human-checkpoint")


def test_a_failed_call_or_a_time_out_stops_the_change(world, monkeypatch):
    fake_agent(monkeypatch, reply(good()), CallResult(ok=False, error="timeout", message="timed out", tokens_in=3))
    world.run()
    assert world.state() == ("charter", "parked") and "timeout" in store.open_intervention(world.db, world.id)["note"]


def test_a_charter_that_holds_a_secret_is_not_written(world, monkeypatch):
    leaky = BODY.replace("balance a sum", f"balance a sum (key {SECRETS['github-token']})")
    fake_agent(monkeypatch, reply(good()), charter_reply(leaky))
    world.run()
    note = store.open_intervention(world.db, world.id)["note"]
    assert world.state() == ("charter", "parked") and "secret" in note and SECRETS["github-token"] not in note
    assert SECRETS["github-token"] not in log_text()


# --- questions: one at a time, kept when the window is closed -----------------------------------------------------

def test_a_question_is_asked_alone_and_the_answer_reaches_the_next_call(world, monkeypatch):
    asked = answers(monkeypatch, "Whole numbers only.")
    gaps = [{"id": "G-1", "how": "asked", "ref": "Q-1", "note": "you said whole numbers"}]
    seen = fake_agent(monkeypatch, reply(good()), question(), charter_reply(gaps=gaps))
    world.run()
    assert len(asked) == 1 and "Whole numbers only?" in asked[0] and "it decides the criteria" in asked[0]
    assert "Whole numbers only." in seen[2]["prompt"] and "Q-1" in seen[2]["prompt"]
    assert world.state() == ("charter", "human-checkpoint") and world.kind() == "approval"
    saved = world.questions()["asked"][0]
    assert (saved["id"], saved["answer"]) == ("Q-1", "Whole numbers only.")
    assert "Whole numbers only" not in world.file("charter.md")  # the Charter has no Q and A, only what it settled
    row = world.db.execute("SELECT COUNT(*) FROM interventions WHERE kind = 'answer'").fetchone()[0]
    assert row == 0  # answered at once: no stop, so no intervention


def test_a_closed_window_keeps_the_question_and_run_asks_it_again(world, monkeypatch):
    seen = fake_agent(monkeypatch, reply(good()), question(), charter_reply(
        gaps=[{"id": "G-1", "how": "asked", "ref": "Q-1", "note": "whole numbers"}]))
    world.run()  # the owner is away
    assert world.state() == ("charter", "human-checkpoint") and world.kind() == "answer"
    assert "needs you" in log_text() and "Whole numbers only?" in store.open_intervention(world.db, world.id)["note"]
    saved = world.questions()["asked"][0]
    assert saved["answer"] is None and saved["question"] == "Whole numbers only?"
    assert len(seen) == 2
    asked = answers(monkeypatch, "Whole numbers.")
    world.run()
    assert len(asked) == 1 and len(seen) == 3  # the question was asked again, the writer not called for it again
    assert world.state() == ("charter", "human-checkpoint") and world.kind() == "approval"
    row = world.db.execute("SELECT kind, answered_at FROM interventions WHERE kind = 'answer'").fetchone()
    assert row and row["answered_at"]


def test_an_answer_that_holds_a_secret_is_not_saved(world, monkeypatch):
    answers(monkeypatch, f"use {SECRETS['github-token']}")
    fake_agent(monkeypatch, reply(good()), question())
    world.run()
    saved = world.questions()["asked"][0]
    assert saved["answer"] is None and world.state() == ("charter", "human-checkpoint")
    assert SECRETS["github-token"] not in world.file("charter-questions.json")
    assert "secret" in store.open_intervention(world.db, world.id)["note"]


def test_answers_given_before_a_failure_are_not_lost(world, monkeypatch):
    answers(monkeypatch, "Whole numbers.")
    fake_agent(monkeypatch, reply(good()), question(), charter_reply(gaps=[]))
    world.run()
    assert world.state() == ("charter", "parked")
    assert world.questions()["asked"][0]["answer"] == "Whole numbers."  # committed, not left to be cleaned up
    assert git(world.folder, "status", "--porcelain").strip() == ""


def test_a_writer_that_keeps_asking_is_stopped_by_a_cap_not_by_a_number_of_questions(world, monkeypatch):
    answers(monkeypatch, *["yes"] * 30)
    fake_agent(monkeypatch, reply(good()), question())
    world.run()
    assert world.state() == ("charter", "parked") and "rounds" in store.open_intervention(world.db, world.id)["note"]


class Terminal(io.StringIO):
    def isatty(self) -> bool:
        return True


def test_the_terminal_step_waits_for_a_line_and_gives_up_when_nobody_is_there(monkeypatch, capsys):
    monkeypatch.undo()
    monkeypatch.setattr("sys.stdin", Terminal("an answer\n"))
    assert charter.ask_owner("LAB-1 · question 1: what?") == "an answer"
    assert "what?" in capsys.readouterr().out
    monkeypatch.setattr("sys.stdin", Terminal(""))
    assert charter.ask_owner("again?") is None  # the window was closed
    monkeypatch.setattr("sys.stdin", Terminal("\n"))
    assert charter.ask_owner("nothing typed?") is None
    monkeypatch.setattr("sys.stdin", io.StringIO("never read\n"))
    assert charter.ask_owner("away?") is None  # not a terminal: nobody to ask


# --- a split --------------------------------------------------------------------------------------------------------

def test_no_to_a_split_keeps_one_change_and_the_writer_is_told(world, monkeypatch):
    asked = answers(monkeypatch, "no")
    seen = fake_agent(monkeypatch, reply(good()), split("subtract", "multiply"), charter_reply())
    world.run()
    assert "1. subtract" in asked[0] and "2. multiply" in asked[0] and "yes or no" in asked[0]
    assert "declined" in seen[2]["prompt"] and world.state() == ("charter", "human-checkpoint")
    assert [c["id"] for c in store.list_changes(world.db, None)] == ["LAB-1"]
    assert world.questions()["split"]["accepted"] is False


def test_yes_to_a_split_makes_a_second_change_that_does_not_start_by_itself(world, monkeypatch):
    answers(monkeypatch, "yes")
    seen = fake_agent(monkeypatch, reply(good()), split("subtract", "multiply"), charter_reply())
    world.run()
    changes = {c["id"]: c for c in store.list_changes(world.db, None)}
    assert set(changes) == {"LAB-1", "LAB-2"} and changes["LAB-2"]["title"] == "multiply"
    assert (changes["LAB-2"]["stage"], changes["LAB-2"]["status"]) == ("initial-prompt", "queued")
    assert "LAB-2" in seen[2]["prompt"] and "multiply" in seen[2]["prompt"] and "part 1" in seen[2]["prompt"]
    assert world.state() == ("charter", "human-checkpoint")  # this change keeps part 1 and goes on
    draft = initial_prompt.draft_path("LAB-2").read_text(encoding="utf-8")
    assert "# multiply" in draft and "When I add numbers, I want to subtract too" in draft  # the owner's words
    assert "Split from LAB-1" in draft and "part 2 of 2" in draft
    assert initial_prompt.problems(draft, "feature") == []  # a valid form: the owner can check it and start it
    assert git(world.repo, "rev-parse", "--verify", "steer/LAB-2").strip()
    assert world.questions()["split"]["created"] == ["LAB-2"]
    assert store.open_intervention(world.db, "LAB-2") is None


def test_a_split_is_made_once_even_when_the_window_is_closed_afterwards(world, monkeypatch):
    answers(monkeypatch, "yes", None)
    fake_agent(monkeypatch, reply(good()), split("subtract", "multiply"), question(),
               charter_reply(gaps=[{"id": "G-1", "how": "asked", "ref": "Q-1", "note": "whole numbers"}]))
    world.run()
    assert world.kind() == "answer" and len(store.list_changes(world.db, None)) == 2
    answers(monkeypatch, "Whole numbers.")
    world.run()
    assert len(store.list_changes(world.db, None)) == 2 and world.kind() == "approval"


def test_a_split_that_could_not_be_made_is_made_when_the_change_runs_again(world, monkeypatch):
    answers(monkeypatch, "yes")
    seen = fake_agent(monkeypatch, reply(good()), split("subtract", "multiply"), charter_reply())
    real = worktree.taken_numbers

    def unreachable(*args, **kwargs):
        raise ValueError("cannot reach origin, so I cannot tell which ids are free")

    monkeypatch.setattr(worktree, "taken_numbers", unreachable)
    report = world.run()
    assert report.status == "parked" and len(store.list_changes(world.db, None)) == 1  # "yes" kept, no part made
    assert world.questions()["split"]["accepted"] is True and world.questions()["split"]["created"] == []
    monkeypatch.setattr(worktree, "taken_numbers", real)
    world.run()
    assert {c["id"] for c in store.list_changes(world.db, None)} == {"LAB-1", "LAB-2"}
    assert world.questions()["split"]["created"] == ["LAB-2"] and "LAB-2" in seen[2]["prompt"]
    assert world.state() == ("charter", "human-checkpoint")


def test_the_writer_is_never_told_of_parts_that_were_not_made():
    state = {"split": {"accepted": True, "created": ["LAB-2"],
                       "parts": [{"title": "a", "summary": "s"}, {"title": "b", "summary": "s"},
                                 {"title": "c", "summary": "s"}]}}
    with pytest.raises(ValueError):
        charter._split_text(state)


def test_a_split_answer_that_holds_a_secret_is_not_kept(world, monkeypatch):
    secret = SECRETS["github-token"]
    answers(monkeypatch, f"yes {secret}")
    fake_agent(monkeypatch, reply(good()), split("subtract", "multiply"))
    report = world.run()
    kept = report.message + "".join(str(tuple(r)) for r in world.db.execute("SELECT note FROM interventions"))
    assert report.status == "human-checkpoint" and "secret" in report.message and secret not in kept
    assert world.questions()["split"]["accepted"] is None and len(store.list_changes(world.db, None)) == 1


def test_a_split_that_is_not_a_split_is_sent_back(world, monkeypatch):
    seen = fake_agent(monkeypatch, reply(good()), split("only one"), charter_reply())
    world.run()
    assert "parts" in seen[2]["prompt"] and world.state() == ("charter", "human-checkpoint")
    assert len(store.list_changes(world.db, None)) == 1


# --- an answer that changes the whole idea ---------------------------------------------------------------------------

def test_an_answer_that_changes_the_idea_sends_the_change_back_to_the_prompt_factory(world, monkeypatch):
    answers(monkeypatch, "Actually I want a calculator app, not a function.")
    seen = fake_agent(monkeypatch, reply(good()), question(),
                      say(status="restart", reason="the request is about an app now"),
                      reply(good(summary="A calculator app, which the request now asks for.")), charter_reply())
    world.run()
    assert [s["persona"].name for s in seen] == ["prompt-factory", "charter", "charter", "prompt-factory", "charter"]
    assert "Actually I want a calculator app" in seen[3]["prompt"]  # the Prompt Factory looks again with it
    assert world.state() == ("charter", "human-checkpoint")
    doc = json.loads(world.file("prompt-factory.json"))
    assert len(doc["history"]) == 2 and doc["owner"]["notes"] == [
        "Asked at the Charter: Whole numbers only? The owner answered: Actually I want a calculator app, not a "
        "function."]
    assert "Actually I want a calculator app" in world.file("prompt-factory.md")
    assert "Actually I want a calculator app" in seen[4]["prompt"] and world.questions()["restarts"] == 1


def test_the_idea_may_change_only_once_by_itself(world, monkeypatch):
    answers(monkeypatch, "a", "b", "c")
    fake_agent(monkeypatch, reply(good()), question(), say(status="restart", reason="new idea"), reply(good()),
               question(), say(status="restart", reason="again"))
    world.run()
    note = store.open_intervention(world.db, world.id)["note"]
    assert world.state()[1] == "parked" and "changed" in note


def test_unhashable_gap_ref_returns_validation_error_instead_of_crashing():
    from steerme import charter_check

    errors = charter_check.settled(
        [{"id": "G-1", "how": "asked", "ref": ["Q-1", "Q-2"], "note": "both"}],
        ["G-1"], {"Q-1"}, set(),
    )
    assert any("G-1" in e for e in errors)
