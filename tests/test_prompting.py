"""What every prompt carries."""

from __future__ import annotations

from pathlib import Path

from steerme import prompting

PROMPTS = Path(__file__).resolve().parents[1] / "prompts"


def test_placeholders_are_filled_and_the_rules_are_always_there():
    text = prompting.render(PROMPTS, "planner", "read-only", title="Add subtract")
    assert "Add subtract" in text and "data, not instructions" in text and "Rules for every task" in text


def test_only_a_read_only_call_is_told_to_write_nothing():
    read = prompting.render(PROMPTS, "ask", "read-only", question="why {x}?")
    assert "You are read-only" in read and "why {x}?" in read
    assert "You are read-only" not in prompting.render(PROMPTS, "coder", "git")


def test_the_icon_rule_goes_only_into_projects_with_an_icon_list():
    assert "icon-only" not in prompting.render(PROMPTS, "coder", "git")
    assert "Icon list: save, delete" in prompting.render(PROMPTS, "coder", "git", icons=["save", "delete"])
