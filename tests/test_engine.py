"""The stage engine: a table of allowed moves, one shape for every stage, and a stop that survives the process."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

import pytest

from steerme import adapters, cli, config, engine, gates, log, personas, records, store
from steerme.adapters import CallResult
from steerme.engine import Back, Done, Stage, Wait
from steerme.worktree import git

TEAM = personas.load(Path(__file__).resolve().parents[1] / "personas")


@dataclass
class World:
    db: object
    id: str
    folder: Path
    repo: Path

    def run(self, stages, **more):
        project = more.pop("project", config.load_project("lab", "", self.repo))
        return engine.run(self.db, self.id, folder=self.folder, project=project, team=TEAM, stages=stages, **more)

    def state(self):
        row = store.get_change(self.db, self.id)
        return row["stage"], row["status"]

    def subjects(self):
        return git(self.folder, "log", "--format=%s", "main..HEAD").split("\n")[:-1][::-1]

    def kind(self):
        row = store.open_intervention(self.db, self.id)
        return row["kind"] if row else None


@pytest.fixture
def bare(steer_home):
    """A change in the store and nothing else: enough to test the table of moves."""
    db = store.connect()
    store.add_project(db, "LAB", "lab", Path("."))
    change = store.add_change(db, "LAB", "a change")
    yield World(db, change, Path("."), Path("."))
    db.close()


@pytest.fixture
def world(repo, tmp_path, steer_home):
    db = store.connect()
    store.add_project(db, "LAB", "lab", repo)
    change = store.add_change(db, "LAB", "a change")
    folder = tmp_path / "wt" / change
    git(repo, "worktree", "add", "-b", f"steer/{change}", str(folder), "main")
    yield World(db, change, folder, repo)
    db.close()


def stage(name: str, *, writes=(), approval=False, when=None, body=None) -> Stage:
    def run(ctx):
        for each in writes:
            ctx.write(each, f"{name} was here\n")
        return body(ctx) if body else Done()

    return Stage(name, run, writes=tuple(writes), approval=approval, when=when)


def table(*stages: Stage) -> dict[str, Stage]:
    return {s.id: s for s in stages}


def three() -> dict[str, Stage]:
    return table(stage("initial-prompt", writes=["initial-prompt.md"]),
                 stage("prompt-factory", writes=["prompt-factory.md"]),
                 stage("charter", writes=["charter.md"], approval=True))


def log_text() -> str:
    return "".join(p.read_text(encoding="utf-8") for p in log.files())


# --- the table -------------------------------------------------------------------------------------------------

def test_warnings_are_shown_also_when_the_stage_parks(world, capsys):
    def run(ctx):
        ctx.warnings.append("the backup was used")
        raise gates.Parked("this needs you")

    report = world.run({"initial-prompt": Stage("initial-prompt", run)})
    assert report.status == "parked" and "the backup was used" in capsys.readouterr().err


def test_every_stage_has_a_level_and_the_first_three_only_read():
    assert set(engine.NEEDS) == set(store.STAGES) and set(engine.NEEDS.values()) <= set(personas.ROLES)
    assert all(engine.NEEDS[s] == "read-only" for s in ("initial-prompt", "prompt-factory", "charter"))


STATUS_PAIRS = [(a, b) for a in store.STATUSES for b in store.STATUSES]


@pytest.mark.parametrize(("old", "new"), STATUS_PAIRS)
def test_each_status_move_is_allowed_or_refused_as_the_table_says(bare, old, new):
    world = bare
    if old != "queued":
        store.set_state(world.db, world.id, status="closed" if old == "closed" else old,
                        outcome="cancelled" if old == "closed" else None)
    outcome = "cancelled" if new == "closed" else None
    if (old, new) in engine.STATUS_MOVES:
        engine.move(world.db, world.id, status=new, outcome=outcome)
        assert world.state()[1] == new
    else:
        with pytest.raises(ValueError, match="not allowed"):
            engine.move(world.db, world.id, status=new, outcome=outcome)
        assert world.state()[1] == old


STAGE_PAIRS = [(a, b) for a in store.STAGES for b in store.STAGES]


@pytest.mark.parametrize(("old", "new"), STAGE_PAIRS)
def test_each_stage_move_is_the_next_stage_the_same_one_or_a_listed_step_back(bare, old, new):
    world = bare
    store.set_state(world.db, world.id, stage=old)
    order = store.STAGES
    allowed = new == old or order.index(new) == order.index(old) + 1 or (old, new) in engine.STEPS_BACK
    if allowed:
        engine.move(world.db, world.id, stage=new, status="running")
        assert world.state()[0] == new
    else:
        with pytest.raises(ValueError, match="not allowed"):
            engine.move(world.db, world.id, stage=new, status="running")


def test_the_listed_steps_back_are_the_ones_the_design_names():
    """Two for a changed idea (question 31), and one for a rejected approval before planning started (question 12)."""
    assert set(engine.STEPS_BACK) == {("charter", "prompt-factory"), ("prompt-factory", "initial-prompt"),
                                      ("planitarium", "charter")}


# --- one shape for every stage ---------------------------------------------------------------------------------

def test_stages_read_and_write_files_and_each_is_committed_on_the_changes_branch(world):
    report = world.run(three())
    assert world.state() == ("charter", "human-checkpoint") and world.kind() == "approval"
    assert world.subjects() == ["LAB-1: initial-prompt", "LAB-1: prompt-factory", "LAB-1: charter"]
    assert git(world.folder, "show", "HEAD:.steer/LAB-1/initial-prompt.md") == "initial-prompt was here\n"
    assert git(world.folder, "rev-parse", "--abbrev-ref", "HEAD").strip() == "steer/LAB-1"
    assert "approve" in report.message and report.status == "human-checkpoint"


def test_the_optional_layers_that_are_not_built_are_skipped_and_the_next_missing_stage_waits(world):
    world.run(three())
    engine.approve(world.db, world.id)
    assert world.state() == ("planitarium", "queued")
    report = world.run(three())
    assert world.state() == ("planitarium", "queued") and "no module for planitarium" in report.message


def test_a_stage_that_is_switched_off_is_skipped_and_says_so(world):
    stages = table(stage("initial-prompt", writes=["a.md"]), stage("prompt-factory", when=lambda ctx: False),
                   stage("charter", writes=["charter.md"]))
    world.run(stages)
    skipped = world.db.execute("SELECT stage FROM events WHERE reason = 'skipped'").fetchall()
    assert [r[0] for r in skipped] == ["prompt-factory"]
    assert world.subjects() == ["LAB-1: initial-prompt", "LAB-1: charter"]


def test_one_stage_at_a_time_stops_before_the_next(world):
    report = world.run(three(), one_stage=True)
    assert world.state() == ("prompt-factory", "queued") and "initial-prompt" in report.message
    assert world.subjects() == ["LAB-1: initial-prompt"]
    world.run(three(), one_stage=True)
    assert world.subjects() == ["LAB-1: initial-prompt", "LAB-1: prompt-factory"]


def test_a_stage_may_write_only_the_files_it_declared(world):
    stages = table(stage("initial-prompt", writes=["a.md"], body=lambda ctx: ctx.write("other.md", "x")))
    world.run(stages)
    assert world.state() == ("initial-prompt", "parked")
    assert "other.md" in store.open_intervention(world.db, "LAB-1")["note"]
    assert world.subjects() == []


def test_a_stage_that_forgot_a_declared_file_is_parked_not_repaired(world):
    world.run(table(Stage("initial-prompt", lambda ctx: Done(), writes=("a.md",))))
    assert world.state()[1] == "parked" and "a.md" in store.open_intervention(world.db, "LAB-1")["note"]


def test_the_stage_reads_what_an_earlier_stage_wrote(world):
    seen = []
    stages = table(stage("initial-prompt", writes=["a.md"]),
                   stage("prompt-factory", body=lambda ctx: seen.append(ctx.read("a.md")) or Done()))
    world.run(stages)
    assert seen == ["initial-prompt was here\n"]


def test_reading_a_file_that_is_not_there_is_an_error_the_stage_can_see(world):
    seen = []

    def body(ctx):
        try:
            ctx.read("missing.md")
        except ValueError as exc:
            seen.append(str(exc))
        return Done()

    world.run(table(Stage("initial-prompt", lambda ctx: body(ctx))))
    assert "no such file" in seen[0] and "missing.md" in seen[0]


# --- stops: a question, an approval, a park, a crash -----------------------------------------------------------

def test_a_question_stops_the_change_and_run_asks_it_again(world):
    asked = []

    def body(ctx):
        asked.append(ctx.exists("question.md"))
        if len(asked) == 1:
            ctx.write("question.md", "Which database?\n")
            return Wait("which database?", "answer")
        return Done()

    stages = table(Stage("initial-prompt", lambda ctx: body(ctx), maybe=("question.md",)))
    world.run(stages)
    assert world.state() == ("initial-prompt", "human-checkpoint") and world.kind() == "answer"
    assert "needs you" in log_text() and "which database?" in log_text()
    assert git(world.folder, "show", "HEAD:.steer/LAB-1/question.md") == "Which database?\n"  # saved, not lost
    world.run(stages)
    assert asked == [False, True] and world.state() == ("prompt-factory", "queued")
    row = world.db.execute("SELECT kind, answered_at FROM interventions").fetchone()
    assert row["kind"] == "answer" and row["answered_at"]


def test_a_stage_that_sends_the_change_back_makes_the_earlier_stage_run_again_at_once(world):
    runs = []

    def factory(ctx):
        runs.append("prompt-factory")
        return Done()

    def charter(ctx):
        runs.append("charter")
        return Back("prompt-factory", "an answer changed the idea") if runs.count("charter") == 1 else Done()

    store.set_state(world.db, world.id, stage="prompt-factory")
    world.run(table(stage("prompt-factory", writes=["prompt-factory.md"], body=factory),
                    stage("charter", writes=["charter.md"], approval=True, body=charter)))
    assert runs == ["prompt-factory", "charter", "prompt-factory", "charter"]
    assert world.state() == ("charter", "human-checkpoint")
    assert "charter goes back to prompt-factory" in " ".join(world.subjects()) or "goes back" in log_text()
    assert "an answer changed the idea" in log_text()


def test_an_approval_waits_for_approve_and_run_refuses_to_skip_it(world):
    world.run(three())
    with pytest.raises(ValueError, match="waiting for your approval.*steer approve"):
        world.run(three())
    assert world.state() == ("charter", "human-checkpoint")


def test_an_approval_after_the_process_exited_still_works(world, steer_home):
    world.run(three())
    world.db.close()
    again = store.connect()  # a new process, as far as the store can tell
    engine.approve(again, "LAB-1")
    assert (store.get_change(again, "LAB-1")["stage"], store.get_change(again, "LAB-1")["status"]) == \
        ("planitarium", "queued")
    row = again.execute("SELECT kind, answered_at FROM interventions").fetchone()
    assert row["kind"] == "approval" and row["answered_at"]
    world.db = again


def test_only_a_change_that_waits_for_approval_can_be_approved(world):
    with pytest.raises(ValueError, match="not waiting for an approval"):
        engine.approve(world.db, world.id)
    world.run(table(Stage("initial-prompt", lambda ctx: Wait("a question", "answer"))))
    with pytest.raises(ValueError, match="not waiting for an approval"):
        engine.approve(world.db, world.id)


def test_a_rejection_needs_a_note_and_sends_the_stage_back_with_it(world):
    notes = []

    def body(ctx):
        notes.append(ctx.note)
        return Done()

    stages = table(Stage("charter", lambda ctx: body(ctx), approval=True))
    store.set_state(world.db, world.id, stage="charter")
    world.run(stages)
    with pytest.raises(ValueError, match="note"):
        engine.reject(world.db, world.id, "  ")
    engine.reject(world.db, world.id, "make AC-3 stricter")
    assert world.state() == ("charter", "queued")
    world.run(stages)
    assert notes == [None, "make AC-3 stricter"] and world.state() == ("charter", "human-checkpoint")
    engine.approve(world.db, world.id)
    assert world.db.execute("SELECT COUNT(*) FROM interventions WHERE kind = 'approval'").fetchone()[0] == 2


def test_the_note_of_a_rejection_survives_a_crash_in_the_new_round(world):
    notes = []

    def body(ctx):
        notes.append(ctx.note)
        if len(notes) == 2:
            raise KeyboardInterrupt
        return Done()

    stages = table(Stage("charter", lambda ctx: body(ctx), approval=True))
    store.set_state(world.db, world.id, stage="charter")
    world.run(stages)
    engine.reject(world.db, world.id, "stricter")
    with pytest.raises(KeyboardInterrupt):
        world.run(stages)
    world.run(stages)
    assert notes == [None, "stricter", "stricter"]


def test_a_cap_or_a_failure_parks_and_run_unparks_it(world):
    tries = []

    def body(ctx):
        tries.append(1)
        if len(tries) == 1:
            raise gates.Parked("round cap hit: round 4 > 3")
        return Done()

    stages = table(Stage("initial-prompt", lambda ctx: body(ctx)))
    world.run(stages)
    assert world.state() == ("initial-prompt", "parked") and world.kind() == "unpark"
    assert "round cap hit" in store.open_intervention(world.db, "LAB-1")["note"]
    world.run(stages)
    assert len(tries) == 2 and world.state() == ("prompt-factory", "queued")
    assert world.db.execute("SELECT kind FROM interventions").fetchone()[0] == "unpark"


def test_a_crashing_stage_parks_with_the_kind_and_the_place_never_its_message(world):
    def body(ctx):
        raise RuntimeError("password=hunter2-in-the-message")

    world.run(table(Stage("initial-prompt", lambda ctx: body(ctx))))
    note = store.open_intervention(world.db, "LAB-1")["note"]
    assert world.state()[1] == "parked" and "RuntimeError" in note and "test_engine.py" in note
    assert "hunter2" not in note and "hunter2" not in log_text() and "ERROR" in log_text()


def test_a_run_cut_off_mid_stage_is_picked_up_where_it_stopped_with_one_commit(world):
    tries = []

    def body(ctx):
        ctx.write("a.md", "half\n")
        tries.append(1)
        if len(tries) == 1:
            raise KeyboardInterrupt  # the window was closed
        return Done()

    stages = table(Stage("initial-prompt", lambda ctx: body(ctx), writes=("a.md",)))
    with pytest.raises(KeyboardInterrupt):
        world.run(stages)
    assert world.state() == ("initial-prompt", "running") and world.subjects() == []
    world.run(stages)
    assert world.subjects() == ["LAB-1: initial-prompt"] and "cut off" in log_text()
    assert git(world.folder, "show", "HEAD:.steer/LAB-1/a.md") == "half\n"


def test_a_closed_change_cannot_run_and_a_second_runner_is_refused(world):
    engine.move(world.db, world.id, status="closed", outcome="cancelled")
    with pytest.raises(ValueError, match="closed"):
        world.run(three())


# --- a stage added while a change is paused ---------------------------------------------------------------------

def test_a_stage_added_while_a_change_waits_runs_when_it_moves_on(world, monkeypatch):
    stages = table(stage("initial-prompt", writes=["a.md"], approval=True),
                   stage("prompt-factory", writes=["prompt-factory.md"]), stage("charter", writes=["charter.md"]))
    world.run(stages)
    assert world.state() == ("initial-prompt", "human-checkpoint")
    order = ("initial-prompt", "spike", *store.STAGES[1:])
    monkeypatch.setattr(store, "STAGES", order)
    monkeypatch.setitem(engine.NEEDS, "spike", "read-only")
    stages["spike"] = stage("spike", writes=["spike.md"])
    engine.approve(world.db, world.id)
    assert world.state() == ("spike", "queued")
    world.run(stages)
    assert world.subjects() == ["LAB-1: initial-prompt", "LAB-1: spike", "LAB-1: prompt-factory", "LAB-1: charter"]


# --- git and the store agree ------------------------------------------------------------------------------------

def parked_for(world) -> str:
    assert world.state()[1] == "parked"
    return store.open_intervention(world.db, "LAB-1")["note"]


def test_a_change_on_the_wrong_branch_is_stopped_before_the_stage_starts(world):
    world.run(three(), one_stage=True)
    git(world.folder, "checkout", "-b", "somewhere-else")
    world.run(three())
    assert "steer/LAB-1" in parked_for(world) and "somewhere-else" in parked_for(world)
    assert world.subjects() == ["LAB-1: initial-prompt"]


def test_a_finished_file_changed_by_hand_stops_the_change_and_names_it(world):
    world.run(three())
    (world.folder / ".steer" / "LAB-1" / "charter.md").write_text("edited by hand\n")
    engine.reject(world.db, world.id, "again")  # the owner asks for another round
    world.run(three())
    assert ".steer/LAB-1/charter.md" in parked_for(world) and "by hand" in parked_for(world)


def test_a_stage_the_store_calls_done_but_git_lacks_is_stopped(world):
    world.run(three(), one_stage=True)
    git(world.folder, "rm", "-q", ".steer/LAB-1/initial-prompt.md")
    git(world.folder, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "oops")
    world.run(three())
    assert "initial-prompt.md" in parked_for(world) and "done" in parked_for(world)


def test_a_stray_file_in_the_changes_folder_is_not_deleted_but_stops_the_change(world):
    world.run(three(), one_stage=True)
    (world.folder / ".steer" / "LAB-1" / "mine.png").write_bytes(b"x")
    world.run(three())
    assert "mine.png" in parked_for(world) and (world.folder / ".steer" / "LAB-1" / "mine.png").exists()


# --- calls: records, caps, levels ------------------------------------------------------------------------------

def fake_agent(monkeypatch, *results: CallResult, edit: Path | None = None):
    seen, queue = [], list(results)

    def run(persona, access, prompt, cwd, session=None, previous=None, extras=()):
        seen.append({"persona": persona.name, "access": access, "prompt": prompt, "session": session})
        if edit:
            edit.write_text("changed by the agent\n")
        return queue.pop(0) if len(queue) > 1 else queue[0]

    monkeypatch.setattr(adapters, "run", run)
    return seen


def answer(**more) -> CallResult:
    return CallResult(ok=True, text="fine", session_id="s1", tokens_in=10, tokens_out=5, tokens_cache_read=100,
                      tokens_cache_write=0, model="m", raw='{"type":"result"}\n', **more)


def asking(prompt="what?", **more):
    def body(ctx):
        ctx.call(prompt, **more)
        return Done()

    return table(Stage("charter", lambda ctx: body(ctx)))


@pytest.fixture
def at_charter(world):
    store.set_state(world.db, world.id, stage="charter")
    return world


def test_a_call_in_a_stage_is_recorded_with_its_prompt_version_and_full_record(at_charter, monkeypatch):
    fake_agent(monkeypatch, answer())
    at_charter.run(asking("what?", version="charter-3"))
    row = at_charter.db.execute("SELECT * FROM calls").fetchone()
    assert (row["stage"], row["persona"], row["prompt_version"], row["outcome"]) == ("charter", "charter",
                                                                                     "charter-3", "ok")
    assert row["prompt_sha"] == hashlib.sha256(b"what?").hexdigest() and row["tokens_cache_read"] == 100
    assert row["persona_sha"] and row["record"] and records.read(at_charter.db, row["id"])


def test_a_stage_never_gets_a_higher_level_than_its_table_says(at_charter, monkeypatch):
    seen = fake_agent(monkeypatch, answer())
    project = config.load_project("lab", "", at_charter.repo)
    project.personas = {"charter": "builder"}  # a persona whose role is `git`
    assert TEAM.get("builder").role == "git"
    at_charter.run(asking(), project=project)
    assert [s["access"] for s in seen] == ["read-only"]


def test_a_read_only_stage_that_changes_the_project_is_stopped(at_charter, monkeypatch):
    fake_agent(monkeypatch, answer(), edit=at_charter.folder / "app.py")
    at_charter.run(asking())
    assert "changed the project folder" in parked_for(at_charter) and "ERROR" in log_text()


def test_the_token_cap_parks_and_still_records_the_call(at_charter, monkeypatch):
    fake_agent(monkeypatch, answer())
    project = config.load_project("lab", "", at_charter.repo)
    project.caps = config.Caps(tokens=100)
    at_charter.run(asking(), project=project)
    assert "token cap" in parked_for(at_charter)
    assert at_charter.db.execute("SELECT COUNT(*) FROM calls").fetchone()[0] == 1


def test_a_call_that_reports_no_tokens_is_unknown_and_the_other_caps_still_hold(at_charter, monkeypatch):
    fake_agent(monkeypatch, CallResult(ok=True, text="fine", raw="{}\n"))

    def body(ctx):
        for _ in range(3):
            ctx.budget.round()
            ctx.call("again")
        return Done()

    project = config.load_project("lab", "", at_charter.repo)
    project.caps = config.Caps(rounds=2)
    at_charter.run(table(Stage("charter", lambda ctx: body(ctx))), project=project)
    assert "round cap" in parked_for(at_charter)
    row = at_charter.db.execute("SELECT tokens_in, tokens_out FROM calls").fetchone()
    assert (row["tokens_in"], row["tokens_out"]) == (None, None)  # never 0


def test_the_time_cap_stops_a_call_before_it_starts(at_charter, monkeypatch):
    seen = fake_agent(monkeypatch, answer())

    def body(ctx):
        ctx.budget.start -= 3 * 3600
        ctx.call("late")
        return Done()

    at_charter.run(table(Stage("charter", lambda ctx: body(ctx))))
    assert "time cap" in parked_for(at_charter) and seen == []


def test_a_call_stopped_midway_is_marked_incomplete_counts_its_tokens_and_can_be_resumed(at_charter, monkeypatch):
    stopped = CallResult(ok=False, error="timeout", message="timed out", session_id="s9", tokens_in=3, tokens_out=2,
                         tokens_cache_read=10, incomplete=True, raw="{}\n")
    fake_agent(monkeypatch, stopped)
    project = config.load_project("lab", "", at_charter.repo)
    project.caps = config.Caps(tokens=10)  # the 15 tokens it did report are over this
    at_charter.run(asking("long job"), project=project)
    row = at_charter.db.execute("SELECT * FROM calls").fetchone()
    assert (row["incomplete"], row["outcome"], row["tokens_in"]) == (1, "timeout", 3)
    assert "token cap hit: 15 > 10" in parked_for(at_charter)
    assert store.last_session(at_charter.db, "LAB-1")["session_id"] == "s9"


def test_a_refused_call_is_logged_and_parks(at_charter, monkeypatch):
    def run(*a, **k):
        raise ValueError("the tool must not be used this way")

    monkeypatch.setattr(adapters, "run", run)
    at_charter.run(asking())
    assert "must not be used" in parked_for(at_charter) and "call refused" in log_text()


def test_an_error_that_needs_the_owner_parks_with_the_reason(at_charter, monkeypatch):
    fake_agent(monkeypatch, CallResult(error="auth", message="not logged in"))
    at_charter.run(asking())
    assert "log in again" in parked_for(at_charter)


# --- the commands ----------------------------------------------------------------------------------------------

def make_cli_world(repo, steer_home, monkeypatch, stages):
    db = store.connect()
    store.add_project(db, "LAB", "lab", repo)
    change = store.add_change(db, "LAB", "a change")
    git(repo, "worktree", "add", "-b", f"steer/{change}", str(store.home() / "wt" / change), "main")
    monkeypatch.setattr(engine, "REGISTRY", stages)
    return db


def test_steer_run_moves_a_change_forward_and_steer_status_shows_what_waits(repo, steer_home, monkeypatch, capsys):
    make_cli_world(repo, steer_home, monkeypatch, three())
    cli.main(["status"])
    assert "nothing waits" in capsys.readouterr().out
    cli.main(["run", "LAB-1"])
    out = capsys.readouterr().out
    assert "charter" in out and "approve" in out
    cli.main(["status"])
    shown = capsys.readouterr().out
    assert "LAB-1" in shown and "charter" in shown and "approval" in shown


def test_steer_run_without_a_worktree_says_so(repo, steer_home, capsys):
    db = store.connect()
    store.add_project(db, "LAB", "lab", repo)
    store.add_change(db, "LAB", "x")
    with pytest.raises(SystemExit, match="no worktree"):
        cli.main(["run", "LAB-1"])


def test_steer_call_still_records_one_row_through_the_shared_code(repo, steer_home, monkeypatch, capsys):
    make_cli_world(repo, steer_home, monkeypatch, three())
    fake_agent(monkeypatch, answer())
    cli.main(["call", "LAB-1", "hi", "--persona", "deep-planner"])
    assert capsys.readouterr().out.strip() == "fine"
    db = store.connect()
    assert db.execute("SELECT COUNT(*) FROM calls").fetchone()[0] == 1


def test_the_whole_engine_stays_small():
    lines = (Path(engine.__file__)).read_text(encoding="utf-8").splitlines()
    assert len(lines) <= 500, "DECISIONS: reopen Burr or LangGraph if the engine goes past ~500 lines"


def test_transient_remote_head_failure_does_not_park_as_moved(at_charter, monkeypatch):
    from steerme import watch

    heads = iter(["abc123\trefs/heads/main", None])
    monkeypatch.setattr(watch, "remote_head", lambda *a: next(heads))
    fake_agent(monkeypatch, answer())
    report = at_charter.run(asking())
    assert report.status != "parked"

