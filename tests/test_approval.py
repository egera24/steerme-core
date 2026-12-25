"""Step 12: `steer show / approve / reject`. The Charter is frozen with a hash, changed only by a rejection with a note
(a targeted edit that keeps the AC ids and writes the revision log), and a hand edit is noticed before and after."""

from __future__ import annotations

import hashlib
import json

import pytest
from conftest import sh
from test_charter import (  # noqa: F401  (the fixtures are picked up by name)
    BODY,
    TEAM,
    answers,
    charter_reply,
    no_notes,
    nobody_answers,
    question,
)
from test_charter import world as charter_world  # noqa: F401
from test_prompt_factory import FORM, fake_agent, good, reply

from steerme import approval, charter_check, cli, config, engine, freeze, prompt_factory, store
from steerme.worktree import git

AC2 = "AC-2 [unit] When I call subtract(3, 5), the result is -2. (A-1)"
STRICTER = BODY.replace(AC2, 'AC-2 [unit] When I call subtract(3, 5), the result is -2, never "-2". (you)')
RETIRED = BODY.replace(AC2, 'AC-2 retired: the owner dropped negative results\n'
                            'AC-3 [unit] When I call subtract(3, 5), an error says "too small". (you)')


@pytest.fixture
def world(charter_world):  # noqa: F811  (the imported fixture, asked for by name)
    """The change of the Charter tests: at the Prompt Factory, with its form committed."""
    return charter_world


def first_draft(world, monkeypatch):
    fake_agent(monkeypatch, reply(good()), charter_reply())
    world.run()
    assert world.state() == ("charter", "human-checkpoint")


def reject(world, note="make AC-2 stricter", *, body=STRICTER, monkeypatch=None, **more):
    """The owner rejects; the writer answers with `body`. Returns what the writer was asked."""
    approval.reject(world.db, world.id, world.folder, note)
    seen = fake_agent(monkeypatch, charter_reply(body, **more))
    world.run()
    return seen


def hand_edit(world, *, commit=False):
    path = world.folder / ".steer" / world.id / "charter.md"
    path.write_text(path.read_text(encoding="utf-8").replace("subtract two numbers", "do more"), encoding="utf-8")
    if commit:
        sh(world.folder, "git", "add", ".")
        sh(world.folder, "git", "-c", "user.name=owner", "-c", "user.email=owner@x", "commit", "-m", "by hand")


# --- the format check keeps the ids ----------------------------------------------------------------------------------

def test_the_ids_of_an_earlier_charter_are_kept_never_renumbered_and_only_retired():
    assert charter_check.kept(BODY, BODY) == []
    assert charter_check.kept(BODY, RETIRED) == []
    assert any("AC-2" in e and "retired" in e for e in charter_check.kept(BODY, BODY.replace(AC2 + "\n", "")))
    assert any("AC-2" in e for e in charter_check.kept(BODY, BODY.replace("AC-2", "AC-3")))  # renumbered
    back = RETIRED.replace("AC-2 retired: the owner dropped negative results", AC2)
    assert any("AC-2" in e and "retired" in e for e in charter_check.kept(RETIRED, back))  # not live again
    gap = BODY.replace("AC-2", "AC-3")  # an earlier Charter with AC-1 and AC-3: AC-2 is not free any more
    late = gap.replace("AC-3 [unit] When", "AC-2 [unit] When I call it twice, nothing breaks. (you)\nAC-3 [unit] When")
    assert any("AC-2" in e and "next free" in e for e in charter_check.kept(gap, late))


def test_a_retired_criterion_is_a_line_of_its_own_and_not_a_requirement():
    assert problems(RETIRED) == []
    only = BODY.replace(AC2 + "\n", "AC-2 retired: no\n").replace("AC-1 [unit]", "AC-1 retired: no\nAC-9 retired: no\n")
    assert any("at least one criterion" in e for e in problems(only))
    assert any("AC-2" in e for e in problems(BODY.replace(AC2, AC2 + "\nAC-2 retired: twice")))


def problems(body: str) -> list[str]:
    return charter_check.check(body)[0]


def test_what_changed_is_found_by_a_script_section_by_section():
    same = charter_check.changes(BODY, BODY)
    assert same.sections == [] and same.ids == []
    now = charter_check.changes(BODY, STRICTER)
    assert now.sections == ["Acceptance criteria"] and now.ids == ["AC-2"]
    shown = "\n".join(now.lines)
    assert f"- {AC2}" in shown and "+ AC-2 [unit]" in shown and "AC-1" not in shown
    assert "Unchanged: Summary, In scope, Out of scope, Assumptions, Risks" in shown
    added = charter_check.changes(BODY, RETIRED)
    assert added.ids == ["AC-2", "AC-3"]


# --- steer show -------------------------------------------------------------------------------------------------------

def test_show_prints_the_charter_then_four_questions_then_the_choice(world, monkeypatch):
    first_draft(world, monkeypatch)
    text = approval.show(world.db, world.id, world.folder)
    top = text.index("# LAB-1: Add subtract")
    asks = [text.index(f"  {n}. ") for n in (1, 2, 3, 4)]
    choice = [text.index("steer approve LAB-1"), text.index("steer reject LAB-1")]
    assert top < asks[0] < asks[1] < asks[2] < asks[3] < choice[0] < choice[1]
    for words in ("Summary match what you asked", "scope", "errors included", "assumptions"):
        assert words in text[asks[0]:]
    assert BODY.strip().splitlines()[1] in text


def test_show_of_a_change_without_a_charter_says_so(world):
    with pytest.raises(ValueError, match="no Charter yet"):
        approval.show(world.db, world.id, world.folder)


def test_show_of_an_approved_charter_says_so_and_offers_no_approval(world, monkeypatch):
    first_draft(world, monkeypatch)
    approval.approve(world.db, world.id, world.folder)
    text = approval.show(world.db, world.id, world.folder)
    assert "approved (v1)" in text and "Approved" in text.split("\n\n")[-1] and "steer approve LAB-1" not in text
    assert "steer reject LAB-1" in text  # still possible while planning has not started


# --- steer approve ----------------------------------------------------------------------------------------------------

def test_approve_freezes_the_charter_with_status_time_hash_and_commit(world, monkeypatch):
    first_draft(world, monkeypatch)
    before = git(world.folder, "rev-parse", "--short", "HEAD").strip()
    said = approval.approve(world.db, world.id, world.folder)
    assert "approved" in said and world.state() == ("planitarium", "queued")
    text = world.file("charter.md")
    assert "**Status:** approved (v1)" in text and "draft v1" not in text and text.endswith(BODY)
    record = json.loads(world.file("charter-approval.json"))
    assert record["sha256"] == hashlib.sha256(text.encode()).hexdigest() and record["version"] == 1
    assert record["draft_commit"] == before and record["approved_at"].startswith("20")
    assert git(world.folder, "log", "-1", "--format=%s|%an").strip() == "LAB-1: charter approved (v1)|SteerMe"
    assert git(world.folder, "status", "--porcelain").strip() == ""
    row = world.db.execute("SELECT kind, asked_at, answered_at FROM interventions").fetchone()
    assert row["kind"] == "approval" and row["answered_at"] >= row["asked_at"]


def test_an_approval_that_could_not_move_the_change_can_be_repeated(world, monkeypatch):
    first_draft(world, monkeypatch)
    real = engine.move

    def failing(*args, **kwargs):
        raise RuntimeError("database is locked")

    monkeypatch.setattr(engine, "move", failing)
    with pytest.raises(RuntimeError, match="locked"):
        approval.approve(world.db, world.id, world.folder)  # frozen and committed, but the store did not move
    assert world.state() == ("charter", "human-checkpoint")
    monkeypatch.setattr(engine, "move", real)
    assert "approved (v1)" in approval.approve(world.db, world.id, world.folder)
    assert world.state() == ("planitarium", "queued")
    assert git(world.folder, "log", "--format=%s").count("charter approved") == 1  # frozen once
    assert world.file("charter.md").count("**Status:**") == 1


def test_only_a_charter_that_waits_for_approval_can_be_approved(world, monkeypatch):
    with pytest.raises(ValueError, match="not waiting for an approval"):
        approval.approve(world.db, world.id, world.folder)
    first_draft(world, monkeypatch)
    approval.approve(world.db, world.id, world.folder)
    with pytest.raises(ValueError, match="not waiting for an approval"):
        approval.approve(world.db, world.id, world.folder)  # twice


@pytest.mark.parametrize("commit", [False, True])
def test_a_hand_edit_before_the_approval_stops_everything_and_changes_nothing(world, monkeypatch, commit):
    first_draft(world, monkeypatch)
    hand_edit(world, commit=commit)
    for call in (lambda: approval.approve(world.db, world.id, world.folder),
                 lambda: approval.show(world.db, world.id, world.folder),
                 lambda: approval.reject(world.db, world.id, world.folder, "no")):
        with pytest.raises(ValueError, match="charter.md.*by hand|charter.md.*someone other than SteerMe"):
            call()
    assert world.state() == ("charter", "human-checkpoint") and not world.db.execute(
        "SELECT 1 FROM events WHERE reason LIKE 'rejected%'").fetchone()
    assert "approved" not in git(world.folder, "log", "--format=%s", "-1")


@pytest.mark.parametrize("commit", [False, True])
def test_a_hand_edit_after_the_approval_is_noticed_by_show_reject_and_the_next_stage(world, monkeypatch, commit):
    first_draft(world, monkeypatch)
    approval.approve(world.db, world.id, world.folder)
    hand_edit(world, commit=commit)
    for call in (lambda: approval.show(world.db, world.id, world.folder),
                 lambda: approval.reject(world.db, world.id, world.folder, "no")):
        with pytest.raises(ValueError, match="stops here.*(changed|someone other than SteerMe)"):
            call()
    project = config.load_project("lab", "", world.repo)
    planning = {"planitarium": engine.Stage("planitarium", lambda ctx: engine.Done())}
    report = engine.run(world.db, world.id, folder=world.folder, project=project, team=TEAM, stages=planning)
    assert report.status == "parked" and "disagree" in report.message and "charter.md" in report.message


def test_the_record_of_an_approval_cannot_be_edited_either(world, monkeypatch):
    first_draft(world, monkeypatch)
    approval.approve(world.db, world.id, world.folder)
    path = world.folder / ".steer" / world.id / "charter-approval.json"
    path.write_text(path.read_text(encoding="utf-8").replace(" ", "  "), encoding="utf-8")
    assert "by hand" in freeze.problem(world.folder, world.id, "charter")
    sh(world.folder, "git", "add", ".")
    sh(world.folder, "git", "-c", "user.name=owner", "-c", "user.email=owner@x", "commit", "-m", "edited the record")
    assert "charter-approval.json was saved by someone other" in freeze.problem(world.folder, world.id, "charter")


@pytest.mark.parametrize("commit", [False, True])
def test_taking_the_approval_record_away_is_noticed(world, monkeypatch, commit):
    first_draft(world, monkeypatch)
    approval.approve(world.db, world.id, world.folder)
    sh(world.folder, "git", "rm", "-q", f".steer/{world.id}/charter-approval.json")
    if commit:
        sh(world.folder, "git", "-c", "user.name=owner", "-c", "user.email=owner@x", "commit", "-m", "gone")
    else:
        sh(world.folder, "git", "reset", "-q")  # deleted in the folder, not saved
    assert freeze.problem(world.folder, world.id, "charter")
    for call in (lambda: approval.show(world.db, world.id, world.folder),
                 lambda: approval.reject(world.db, world.id, world.folder, "no")):
        with pytest.raises(ValueError, match="stops here"):
            call()


def test_a_charter_that_says_approved_without_a_record_is_not_trusted(world, monkeypatch):
    first_draft(world, monkeypatch)
    path = world.folder / ".steer" / world.id / "charter.md"
    path.write_text(path.read_text(encoding="utf-8").replace("draft v1", "approved (v1)"), encoding="utf-8")
    sh(world.folder, "git", "add", ".")
    sh(world.folder, "git", "-c", "user.name=SteerMe", "-c", "user.email=steerme@localhost", "commit", "-m", "x")
    assert "approval record" in freeze.problem(world.folder, world.id, "charter")


def test_a_value_set_after_the_charter_was_written_makes_the_charter_again(world, monkeypatch):
    first_draft(world, monkeypatch)
    before = world.file("charter.md")
    said = prompt_factory.set_owner(world.db, world.id, world.folder, {"size": "L"})
    assert world.state() == ("charter", "queued") and "again" in said
    fake_agent(monkeypatch, charter_reply())
    world.run()
    assert world.state() == ("charter", "human-checkpoint")
    assert "size L" in world.file("charter.md") and "size L" not in before  # the top of the Charter is not stale


def test_a_value_cannot_be_set_once_the_charter_is_approved(world, monkeypatch):
    first_draft(world, monkeypatch)
    approval.approve(world.db, world.id, world.folder)
    with pytest.raises(ValueError, match="approved.*steer reject"):
        prompt_factory.set_owner(world.db, world.id, world.folder, {"size": "L"})


def test_a_sentence_of_only_spaces_is_nothing(world, monkeypatch):
    first_draft(world, monkeypatch)
    with pytest.raises(ValueError, match="nothing to set"):
        prompt_factory.set_owner(world.db, world.id, world.folder, {}, "   ")


# --- steer reject: a targeted edit ------------------------------------------------------------------------------------

def test_a_rejection_needs_a_note_and_a_note_with_a_secret_is_refused(world, monkeypatch):
    first_draft(world, monkeypatch)
    with pytest.raises(ValueError, match="needs a note"):
        approval.reject(world.db, world.id, world.folder, "   ")
    from samples import SECRETS
    with pytest.raises(ValueError, match="secret"):
        approval.reject(world.db, world.id, world.folder, f"use {SECRETS['github-token']}")
    assert world.state() == ("charter", "human-checkpoint")


def test_a_rejection_edits_only_what_the_note_is_about_and_shows_what_changed_first(world, monkeypatch, capsys):
    first_draft(world, monkeypatch)
    note = 'AC-2 must say "never a string" <b>'
    approval.reject(world.db, world.id, world.folder, note)
    assert world.state() == ("charter", "queued")
    capsys.readouterr()
    seen = fake_agent(monkeypatch, charter_reply(STRICTER))
    report = world.run()
    prompt = seen[0]["prompt"]
    assert seen[0]["persona"].name == "charter" and "never a string" in prompt  # the owner's own words
    assert "<current-charter>" in prompt and "AC-1 [unit] When I call subtract(5, 3)" in prompt
    assert "Edit it; do not rewrite it" in prompt and "never renumber" in prompt
    text = world.file("charter.md")
    assert "**Status:** draft v2" in text and world.state() == ("charter", "human-checkpoint")
    body, _, log_part = text.partition("\n## Revision log\n")
    assert body.endswith(STRICTER) and text.rstrip().endswith(log_part.rstrip())
    lines = [line for line in log_part.splitlines() if line.strip()]
    assert len(lines) == 1 and "v2" in lines[0] and "never a string" in lines[0] and "AC-2" in lines[0]
    out = capsys.readouterr().out
    assert out.index("What changed") < out.index("# LAB-1: Add subtract") and "+ AC-2" in out.split("# LAB-1")[0]
    assert "steer approve LAB-1" in str(report)


def test_a_rejection_that_changes_nothing_is_sent_back(world, monkeypatch):
    first_draft(world, monkeypatch)
    approval.reject(world.db, world.id, world.folder, "make AC-2 stricter")
    seen = fake_agent(monkeypatch, charter_reply(BODY), charter_reply(STRICTER))
    world.run()
    assert len(seen) == 2 and "did not change" in seen[1]["prompt"] and world.state()[1] == "human-checkpoint"


def test_a_writer_may_not_write_the_revision_log_or_drop_an_id(world, monkeypatch):
    first_draft(world, monkeypatch)
    approval.reject(world.db, world.id, world.folder, "make AC-2 stricter")
    dropped = STRICTER.replace("AC-2 [unit] When I call subtract(3, 5), the result is -2, never \"-2\". (you)\n", "")
    logged = STRICTER + "\n## Revision log\n- v2: I did it\n"
    seen = fake_agent(monkeypatch, charter_reply(dropped), charter_reply(logged), charter_reply(STRICTER))
    report = world.run()
    assert "AC-2" in seen[1]["prompt"] and "retired" in seen[1]["prompt"]
    assert world.state() == ("charter", "parked") and "wrong twice" in str(report)


def test_a_retired_criterion_and_a_new_one_are_accepted_and_logged(world, monkeypatch):
    first_draft(world, monkeypatch)
    reject(world, "drop the negative case and say 'too small'", body=RETIRED, monkeypatch=monkeypatch)
    text = world.file("charter.md")
    assert "AC-2 retired" in text and "AC-3 [unit]" in text and "AC-2, AC-3" in text.split("## Revision log")[1]


def test_the_revision_log_grows_one_line_per_round_and_the_version_counts_rejections(world, monkeypatch):
    first_draft(world, monkeypatch)
    reject(world, "first", monkeypatch=monkeypatch)
    answers(monkeypatch, "Whole numbers.")
    approval.reject(world.db, world.id, world.folder, "second")
    fake_agent(monkeypatch, question(gap="new"), charter_reply(STRICTER.replace("never \"-2\"", "never a word")))
    world.run()
    text = world.file("charter.md")
    assert "draft v3" in text
    lines = [line for line in text.split("## Revision log\n")[1].splitlines() if line.strip()]
    assert len(lines) == 2 and "v2" in lines[0] and "first" in lines[0] and "v3" in lines[1] and "second" in lines[1]


# --- after one edit it asks ------------------------------------------------------------------------------------------

def test_the_second_rejection_asks_questions_first(world, monkeypatch):
    first_draft(world, monkeypatch)
    reject(world, "one", monkeypatch=monkeypatch)
    said = answers(monkeypatch, "I want an error message for negatives.")
    approval.reject(world.db, world.id, world.folder, "two")
    final = STRICTER.replace("never \"-2\"", "and an error message for negatives")
    seen = fake_agent(monkeypatch, question("What should happen with negatives?", gap="new"), charter_reply(final))
    world.run()
    assert "do not rewrite it yet" in seen[0]["prompt"].lower() and len(said) == 1
    assert "I want an error message for negatives" in seen[1]["prompt"]
    assert world.state() == ("charter", "human-checkpoint") and "draft v3" in world.file("charter.md")
    assert world.questions()["asked"][0]["round"] == 3


def test_the_first_rejection_is_an_edit_without_questions(world, monkeypatch):
    first_draft(world, monkeypatch)
    asked = answers(monkeypatch)
    seen = reject(world, "one", monkeypatch=monkeypatch)
    assert "Edit it; do not rewrite it" in seen[0]["prompt"] and asked == []


def test_a_charter_written_without_asking_after_the_edit_is_sent_back(world, monkeypatch):
    first_draft(world, monkeypatch)
    reject(world, "one", monkeypatch=monkeypatch)
    answers(monkeypatch, "Only whole numbers.")
    approval.reject(world.db, world.id, world.folder, "two")
    again = STRICTER.replace("never \"-2\"", "never a word")
    seen = fake_agent(monkeypatch, charter_reply(again), question(gap="new"), charter_reply(again))
    world.run()
    assert "ask" in seen[1]["prompt"] and len(seen) == 3


def test_when_nobody_is_there_the_question_waits_and_run_asks_it_again(world, monkeypatch):
    first_draft(world, monkeypatch)
    reject(world, "one", monkeypatch=monkeypatch)
    approval.reject(world.db, world.id, world.folder, "two")
    fake_agent(monkeypatch, question(gap="new"))
    world.run()
    assert world.state() == ("charter", "human-checkpoint") and world.kind() == "answer"
    answers(monkeypatch, "Whole numbers.")
    fake_agent(monkeypatch, charter_reply(STRICTER.replace("never \"-2\"", "whole numbers only")))
    world.run()
    assert world.kind() == "approval" and "draft v3" in world.file("charter.md")


# --- rejecting an approved Charter ------------------------------------------------------------------------------------

def test_a_rejected_approved_charter_is_a_draft_again_until_it_is_approved_again(world, monkeypatch):
    first_draft(world, monkeypatch)
    approval.approve(world.db, world.id, world.folder)
    approval.reject(world.db, world.id, world.folder, "make AC-2 stricter")
    assert world.state() == ("charter", "queued")
    assert "approved" not in world.file("charter.md").split("## Summary")[0] and "draft v1" in world.file("charter.md")
    kept = git(world.folder, "ls-tree", "--name-only", "HEAD", f".steer/{world.id}/")
    assert "charter-approval.json" not in kept
    assert freeze.read_record(world.folder, world.id, "charter") is None
    seen = fake_agent(monkeypatch, charter_reply(STRICTER))
    world.run()
    assert "make AC-2 stricter" in seen[0]["prompt"] and "draft v2" in world.file("charter.md")
    assert world.state() == ("charter", "human-checkpoint") and world.kind() == "approval"
    approval.approve(world.db, world.id, world.folder)
    assert json.loads(world.file("charter-approval.json"))["version"] == 2
    assert "approved (v2)" in world.file("charter.md") and world.file("charter.md").count("## Revision log") == 1


def test_once_planning_has_started_the_charter_can_no_longer_be_rejected_here(world, monkeypatch):
    first_draft(world, monkeypatch)
    approval.approve(world.db, world.id, world.folder)
    store.record_call(world.db, world.id, stage="planitarium", run_id="r", started_at=store.now(), seconds=1.0,
                      outcome="ok")
    with pytest.raises(ValueError, match="started"):
        approval.reject(world.db, world.id, world.folder, "too late")
    assert world.state() == ("planitarium", "queued")
    assert freeze.read_record(world.folder, world.id, "charter") is not None


def test_a_change_that_is_not_at_the_charter_has_nothing_to_reject(world):
    with pytest.raises(ValueError, match="nothing"):
        approval.reject(world.db, world.id, world.folder, "no")


def test_every_approval_and_rejection_is_an_intervention_with_its_wait(world, monkeypatch):
    first_draft(world, monkeypatch)
    reject(world, monkeypatch=monkeypatch)
    approval.approve(world.db, world.id, world.folder)
    rows = world.db.execute("SELECT kind, asked_at, answered_at, note FROM interventions ORDER BY id").fetchall()
    assert [r["kind"] for r in rows] == ["approval", "approval"] and all(r["answered_at"] for r in rows)
    assert rows[0]["note"].startswith("rejected: make AC-2 stricter")
    stats = {r["key"]: r["count"] for r in store.intervention_stats(world.db)}
    assert stats == {"approval": 2}


# --- the commands -----------------------------------------------------------------------------------------------------

@pytest.fixture
def at_the_charter(repo, steer_home, monkeypatch):
    """The same change as the `world`, in the folder `steer run` looks in."""
    db = store.connect()
    store.add_project(db, "LAB", "lab", repo)
    change = store.add_change(db, "LAB", "Add subtract", type="feature")
    folder = store.home() / "wt" / change
    git(repo, "worktree", "add", "-b", f"steer/{change}", str(folder), "main")
    (folder / "tests").mkdir()
    (folder / "tests" / "test_app.py").write_text("def test_x():\n    pass\n")
    (folder / ".steer" / change).mkdir(parents=True)
    (folder / ".steer" / change / "initial-prompt.md").write_text(FORM, encoding="utf-8", newline="\n")
    sh(folder, "git", "add", ".")
    sh(folder, "git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-m", "form")
    store.set_state(db, change, stage="prompt-factory")
    db.close()
    return change


def test_the_three_commands_work_from_the_terminal(at_the_charter, monkeypatch, capsys):
    fake_agent(monkeypatch, reply(good()), charter_reply())
    cli.main(["run", "LAB-1"])
    cli.main(["show", "LAB-1"])
    shown = capsys.readouterr().out
    assert "steer approve LAB-1" in shown and "errors included" in shown
    fake_agent(monkeypatch, charter_reply(STRICTER))
    cli.main(["reject", "LAB-1", "make AC-2 stricter"])
    out = capsys.readouterr().out
    assert "What changed" in out and "+ AC-2" in out and "draft v2" in out
    cli.main(["approve", "LAB-1"])
    assert "approved" in capsys.readouterr().out
    with pytest.raises(SystemExit, match="not waiting for an approval"):
        cli.main(["approve", "LAB-1"])
    cli.main(["status"])
    assert "nothing waits" in capsys.readouterr().out


def test_a_rejection_without_a_note_is_refused_by_the_command(at_the_charter, monkeypatch, capsys):
    fake_agent(monkeypatch, reply(good()), charter_reply())
    cli.main(["run", "LAB-1"])
    with pytest.raises(SystemExit):
        cli.main(["reject", "LAB-1"])
    with pytest.raises(SystemExit, match="needs a note"):
        cli.main(["reject", "LAB-1", " "])


def test_restarting_to_prompt_factory_clears_a_stale_charter_rejection_note(world, monkeypatch):
    first_draft(world, monkeypatch)
    approval.reject(world.db, world.id, world.folder, "fix CSV header")
    prompt_factory.set_owner(world.db, world.id, world.folder, {}, note="Make this a web dashboard instead.")
    seen = fake_agent(monkeypatch, reply(good()), charter_reply(STRICTER))
    world.run()
    assert len(seen) == 2 and "Edit it; do not rewrite it" not in seen[1]["prompt"]
    assert "fix CSV header" not in seen[1]["prompt"]


def test_missing_charter_file_after_approval_is_flagged_instead_of_crashing_reject(world, monkeypatch):
    first_draft(world, monkeypatch)
    approval.approve(world.db, world.id, world.folder)
    (world.folder / ".steer" / world.id / "charter.md").unlink()
    assert "missing" in freeze.problem(world.folder, world.id, "charter")
    with pytest.raises(ValueError, match="missing"):
        approval.reject(world.db, world.id, world.folder, "change it")
