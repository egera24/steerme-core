"""The Initial Prompt: the five forms, the check on the owner's text, and `steer new` / `steer form` end to end."""

from __future__ import annotations

import io
import re
import subprocess

import pytest
from conftest import sh
from samples import SECRETS, planted

from steerme import cli, engine, initial_prompt, log, store
from steerme.worktree import git

TYPES = ("feature", "bug", "design-gap", "maintenance", "not-sure")
FEATURE = {"The problem": "When I add numbers, I want to subtract too, so I can balance a sum.",
           "What should happen": "`subtract(a, b)` returns a minus b."}


def steer(capsys, *argv: str) -> str:
    cli.main(list(argv))
    return capsys.readouterr().out


def fill(monkeypatch, answers: dict[str, str], seen: list | None = None) -> None:
    """Stand in for the owner's editor: put each answer under its heading, below the hint."""
    def edit(path):
        text = path.read_text(encoding="utf-8")
        if seen is not None:
            seen.append(path)
        for name, body in answers.items():
            heading = re.compile(rf"(## {re.escape(name)}\b[^\n]*\n(?:<!--.*?-->\n)?)", re.S)
            text = heading.sub(lambda m, body=body: m[1] + body + "\n", text, count=1)
        path.write_text(text, encoding="utf-8")
    monkeypatch.setattr(initial_prompt, "open_editor", edit)


def committed(repo, change_id: str) -> str | None:
    """The change's form as git has it on its branch, or None."""
    out = subprocess.run(["git", "show", f"steer/{change_id}:.steer/{change_id}/initial-prompt.md"], cwd=repo,
                         capture_output=True, text=True, encoding="utf-8")
    return out.stdout if out.returncode == 0 else None


@pytest.fixture(autouse=True)
def stops_after_the_form(monkeypatch):
    """These tests are about the form: the stage after it (the Prompt Factory, which calls an agent) does not run."""
    monkeypatch.delitem(engine.REGISTRY, "prompt-factory", raising=False)


@pytest.fixture
def lab(repo, capsys, monkeypatch):
    monkeypatch.chdir(repo)
    steer(capsys, "project", "add", "LAB", "agent-delivery-lab", str(repo))
    return repo


def stage_of(change_id: str) -> tuple[str, str]:
    db = store.connect()
    try:
        change = store.get_change(db, change_id)
        return change["stage"], change["status"]
    finally:
        db.close()


# --- the forms and the check ----------------------------------------------------------------------------------------

@pytest.mark.parametrize("kind", TYPES)
def test_every_form_has_its_title_and_required_fields(kind):
    text = initial_prompt.template(kind, "Add subtract")
    assert text.startswith("# ") and "Add subtract" in text.splitlines()[0] and "<title>" not in text
    assert initial_prompt.required(kind)
    assert "## Priority: soon" in text and "## Advanced" in text


def test_a_form_nobody_filled_in_names_every_required_field():
    assert initial_prompt.problems(initial_prompt.template("bug", "x"), "bug") == [
        "What happened is empty", "What should have happened is empty"]


def test_a_hint_is_not_an_answer():
    text = initial_prompt.template("feature", "x").replace(
        "<!-- When I …, I want …, so I can … -->", "<!-- When I …, I want …, so I can … -->\n<!-- one more -->")
    assert "The problem is empty" in initial_prompt.problems(text, "feature")


def test_unknown_counts_as_empty_even_where_it_is_allowed():
    text = initial_prompt.template("feature", "x").replace("## Who it's for", "## Who it's for\nUnknown")
    assert "Who it's for" not in initial_prompt.clean(text)
    assert initial_prompt.problems(text, "feature")  # and it is no answer to a required field either


def test_the_clean_form_has_only_what_the_owner_wrote():
    text = initial_prompt.template("feature", "Add subtract")
    text = re.sub(r"(## The problem \*\n<!--.*?-->\n)", lambda m: m[1] + "Real problem.\n", text, flags=re.S)
    text = re.sub(r"(## What should happen \*\n<!--.*?-->\n)", lambda m: m[1] + "Real result.\n", text, flags=re.S)
    clean = initial_prompt.clean(text)
    assert clean.splitlines()[0] == "# Feature: Add subtract"
    assert "## The problem\nReal problem." in clean and "## What should happen\nReal result." in clean
    assert "<!--" not in clean and "*" not in clean and "Examples" not in clean and "Advanced" not in clean
    assert "## Priority\nsoon" in clean


def test_the_advanced_lines_that_are_filled_stay():
    text = initial_prompt.template("feature", "x").replace("Skip optional steps:", "Skip optional steps: all")
    assert "## Advanced\nSkip optional steps: all" in initial_prompt.clean(text)


def test_a_priority_must_be_now_soon_or_later():
    text = initial_prompt.template("not-sure", "x").replace("Priority: soon", "Priority: yesterday")
    assert any("Priority" in p for p in initial_prompt.problems(text, "not-sure"))
    assert "Priority" not in " ".join(initial_prompt.problems(text.replace("yesterday", "later"), "not-sure"))


def test_maintenance_is_a_type():
    assert "maintenance" in store.TYPES


def test_a_leak_names_the_line_and_the_kind_never_the_value():
    text = f"first\nthe key is {planted('github-token')}\nlast"
    assert initial_prompt.leaks(text) == [(2, "github-token")]


# --- steer new ------------------------------------------------------------------------------------------------------

def test_new_makes_the_change_the_branch_and_the_commit(lab, capsys, monkeypatch):
    fill(monkeypatch, FEATURE)
    out = steer(capsys, "new", "--type", "feature", "Add subtract")
    assert "LAB-1 created in agent-delivery-lab" in out
    form = committed(lab, "LAB-1")
    assert form and "## The problem\nWhen I add numbers" in form and "<!--" not in form and "Examples" not in form
    assert git(lab, "log", "-1", "--format=%s", "steer/LAB-1").strip() == "LAB-1: initial-prompt"
    assert stage_of("LAB-1")[0] != "initial-prompt"  # the change went on by itself


def test_the_editor_gets_the_type_form_with_the_title(lab, capsys, monkeypatch):
    seen = []
    fill(monkeypatch, {}, seen)
    steer(capsys, "new", "--type", "bug", "Crash on save")
    [path] = seen
    assert "# Bug: Crash on save" in path.read_text(encoding="utf-8")  # the draft is kept, so the owner can go back


def test_an_empty_required_field_keeps_the_text_and_the_change_waits(lab, capsys, monkeypatch):
    fill(monkeypatch, {"The problem": FEATURE["The problem"]})
    out = steer(capsys, "new", "--type", "feature", "Add subtract")
    assert "What should happen" in out and "steer form LAB-1" in out
    assert stage_of("LAB-1") == ("initial-prompt", "human-checkpoint")
    assert committed(lab, "LAB-1") is None
    assert "When I add numbers" in initial_prompt.draft_path("LAB-1").read_text(encoding="utf-8")  # kept

    fill(monkeypatch, {"What should happen": FEATURE["What should happen"]})  # the owner comes back
    steer(capsys, "form", "LAB-1")
    form = committed(lab, "LAB-1")
    assert form and "When I add numbers" in form and "`subtract(a, b)`" in form


def test_the_form_cannot_be_skipped(lab, capsys, monkeypatch):
    fill(monkeypatch, {})
    steer(capsys, "new", "--type", "maintenance", "Tidy")
    assert stage_of("LAB-1") == ("initial-prompt", "human-checkpoint") and committed(lab, "LAB-1") is None


def test_a_typed_key_wins_over_the_folder(lab, tmp_path, capsys, monkeypatch):
    other = tmp_path / "other"
    sh(tmp_path, "git", "clone", str(tmp_path / "origin.git"), str(other))
    steer(capsys, "project", "add", "OTH", "other-project", str(other))
    fill(monkeypatch, FEATURE)
    monkeypatch.chdir(lab)  # standing in LAB's folder
    assert "OTH-1 created in other-project" in steer(capsys, "new", "OTH", "--type", "feature", "x")


def test_the_folder_decides_when_no_key_is_typed(lab, capsys, monkeypatch):
    (lab / "src").mkdir()
    monkeypatch.chdir(lab / "src")
    fill(monkeypatch, FEATURE)
    assert "LAB-1 created in agent-delivery-lab" in steer(capsys, "new", "--type", "feature", "x")


def test_an_unknown_folder_creates_nothing_and_lists_the_projects(lab, tmp_path, capsys, monkeypatch):
    nowhere = tmp_path / "nowhere"
    nowhere.mkdir()
    monkeypatch.chdir(nowhere)
    fill(monkeypatch, FEATURE)
    with pytest.raises(SystemExit, match="LAB .*agent-delivery-lab"):
        cli.main(["new", "--type", "feature", "x"])
    assert steer(capsys, "changes").strip().splitlines() == ["change  stage  status  outcome  title"]
    assert git(lab, "branch", "--list", "steer/*").strip() == ""


def test_an_unknown_key_creates_nothing(lab, capsys, monkeypatch):
    with pytest.raises(SystemExit, match="no project"):
        cli.main(["new", "NOPE", "--type", "feature", "x"])


def test_without_a_type_and_without_a_terminal_it_asks_for_one(lab, monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO(""))  # not a terminal
    with pytest.raises(SystemExit, match="--type"):
        cli.main(["new", "x"])


def test_a_number_that_exists_elsewhere_is_skipped(lab, capsys, monkeypatch):
    sh(lab, "git", "push", "origin", "main:refs/heads/steer/LAB-1")  # a branch of a change the database lost
    fill(monkeypatch, FEATURE)
    assert "LAB-2 created" in steer(capsys, "new", "--type", "feature", "x")


def test_an_unreachable_origin_creates_nothing(lab, tmp_path, capsys, monkeypatch):
    sh(lab, "git", "remote", "set-url", "origin", str(tmp_path / "nowhere.git"))
    with pytest.raises(SystemExit, match="cannot reach origin"):
        cli.main(["new", "--type", "feature", "x"])
    assert steer(capsys, "changes").strip().splitlines() == ["change  stage  status  outcome  title"]


# --- secrets (question 15) ------------------------------------------------------------------------------------------

def test_a_secret_in_the_title_creates_nothing(lab, capsys):
    with pytest.raises(SystemExit, match="github-token") as stopped:
        cli.main(["new", "--type", "feature", f"use {SECRETS['github-token']}"])
    assert SECRETS["github-token"] not in str(stopped.value)
    assert steer(capsys, "changes").strip().splitlines() == ["change  stage  status  outcome  title"]


def test_a_secret_in_the_form_is_neither_committed_nor_shown(lab, capsys, monkeypatch):
    secret = SECRETS["github-token"]
    fill(monkeypatch, {**FEATURE, "Links, screenshots, logs": f"token: {planted('github-token')}"})
    cli.main(["new", "--type", "feature", "Add subtract"])
    shown = capsys.readouterr()
    seen = shown.out + shown.err + "\n".join(log.read(level="INFO"))
    assert "github-token" in shown.out and "line" in shown.out and secret not in seen
    assert committed(lab, "LAB-1") is None
    assert "ghp_" not in git(lab, "log", "--all", "-p")
    assert stage_of("LAB-1") == ("initial-prompt", "human-checkpoint")
    assert secret in initial_prompt.draft_path("LAB-1").read_text(encoding="utf-8")  # the text is kept, as written


def test_removing_the_secret_lets_the_change_go_on(lab, capsys, monkeypatch):
    fill(monkeypatch, {**FEATURE, "Links, screenshots, logs": planted("github-token")})
    steer(capsys, "new", "--type", "feature", "Add subtract")
    path = initial_prompt.draft_path("LAB-1")
    path.write_text(path.read_text(encoding="utf-8").replace(planted("github-token"), "see the ticket"),
                    encoding="utf-8")
    steer(capsys, "run", "LAB-1")
    assert "see the ticket" in committed(lab, "LAB-1")


def test_a_false_alarm_goes_on_and_is_logged_without_the_text(lab, capsys, monkeypatch):
    secret = SECRETS["github-token"]
    fill(monkeypatch, {**FEATURE, "Links, screenshots, logs": planted("github-token")})
    steer(capsys, "new", "--type", "feature", "Add subtract")
    steer(capsys, "form", "LAB-1", "--false-alarm")
    assert committed(lab, "LAB-1") is not None  # the owner's words are not changed
    lines = "\n".join(log.read(level="INFO", change="LAB-1"))
    assert "false alarm" in lines and "github-token" in lines and secret not in lines


def test_a_false_alarm_covers_only_the_text_it_was_said_about(lab, capsys, monkeypatch):
    fill(monkeypatch, {**FEATURE, "Links, screenshots, logs": planted("github-token")})
    steer(capsys, "new", "--type", "feature", "Add subtract")
    path = initial_prompt.draft_path("LAB-1")
    initial_prompt.accept_false_alarm("LAB-1")
    path.write_text(path.read_text(encoding="utf-8") + f"\n{planted('openai-key')}\n", encoding="utf-8")
    out = steer(capsys, "run", "LAB-1")
    assert "openai-key" in out and committed(lab, "LAB-1") is None  # an edit afterwards is looked at again


def test_a_false_alarm_where_nothing_was_flagged_is_refused(lab, capsys, monkeypatch):
    fill(monkeypatch, {"The problem": "x"})
    steer(capsys, "new", "--type", "feature", "Add subtract")
    with pytest.raises(SystemExit, match="nothing"):
        cli.main(["form", "LAB-1", "--false-alarm"])


def test_a_form_of_a_change_that_is_past_the_initial_prompt_is_refused(lab, capsys, monkeypatch):
    fill(monkeypatch, FEATURE)
    steer(capsys, "new", "--type", "feature", "Add subtract")
    with pytest.raises(SystemExit, match="past the Initial Prompt"):
        cli.main(["form", "LAB-1"])


def test_an_editor_with_a_quoted_path_with_spaces_starts(monkeypatch, tmp_path):
    seen = []
    monkeypatch.setattr(initial_prompt.subprocess, "run", lambda command, **kwargs: seen.append(command))
    monkeypatch.delenv("VISUAL", raising=False)
    monkeypatch.setenv("EDITOR", '"C:\\Program Files\\Ed\\ed.exe" -w')
    initial_prompt.open_editor(tmp_path / "form.md")
    assert seen == [["C:\\Program Files\\Ed\\ed.exe", "-w", str(tmp_path / "form.md")]]


def test_parse_keeps_horizontal_rule_inside_a_field_and_drops_footer_divider():
    text = "# Title\n## The problem *\nLine 1\n---\nLine 2\n---\n## Priority: soon\n"
    _, sections = initial_prompt.parse(text)
    assert dict(sections)["The problem"] == "Line 1\n---\nLine 2"
    assert dict(sections)["Priority"] == "soon"


def test_open_editor_resolves_cmd_shims_and_handles_blank_editor(monkeypatch, tmp_path):
    seen = []
    monkeypatch.setattr(initial_prompt.subprocess, "run", lambda command, **kwargs: seen.append(command))
    monkeypatch.setattr(initial_prompt.shutil, "which", lambda name: "C:\\VSCode\\code.cmd" if name == "code" else None)
    monkeypatch.setenv("VISUAL", "   ")
    monkeypatch.setenv("EDITOR", "code --wait")
    initial_prompt.open_editor(tmp_path / "form.md")
    assert seen == [["C:\\VSCode\\code.cmd", "--wait", str(tmp_path / "form.md")]]
    seen.clear()
    monkeypatch.setenv("EDITOR", "   ")
    initial_prompt.open_editor(tmp_path / "form.md")
    assert seen == [["notepad", str(tmp_path / "form.md")]]
