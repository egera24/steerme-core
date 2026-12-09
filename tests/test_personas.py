"""Persona files: what loads, what is refused, and which one a stage gets."""

from __future__ import annotations

from pathlib import Path

import pytest

from steerme import personas
from steerme.store import STAGES

KIT = Path(__file__).resolve().parents[1]
GOOD = "provider: claude\nvendor: anthropic\nmodel: m\neffort: low\nrole: read-only\ntimeout_min: 5\n"


def folder(tmp_path: Path, stages: str = "", **files: str) -> Path:
    for name, text in files.items():
        (tmp_path / f"{name.replace('_', '-')}.yaml").write_text(text, encoding="utf-8")
    (tmp_path / "_stages.yaml").write_text(stages, encoding="utf-8")
    return tmp_path


def test_the_shipped_personas_are_the_ones_decided():
    team = personas.load(KIT / "personas")
    assert {n: (p.provider, p.model, p.effort, p.role, p.fallback) for n, p in team.people.items()} == {
        "fast-cheap": ("claude", "haiku", "medium", "read-only", "backup-hy4"),
        "deep-planner": ("claude", "opus", "medium", "read-only", "backup-deepseek"),
        "builder": ("claude", "sonnet", "medium", "git", "backup-deepseek"),
        "careful-reviewer": ("codex", "gpt-6-luna", "high", "read-only", "backup-hy4"),
        "backup-deepseek": ("opencode", "opencode-go/deepseek-v4.1-flash", "high", "git", None),
        "backup-hy4": ("opencode", "routeme-opencode/opencode/hy4-flash", "medium", "read-only", None),
    }
    assert set(team.stages) == set(STAGES) - {"initial-prompt"}  # that one is the owner's form
    assert (team.stages["forge"], team.stages["guardian"]) == ("builder", "careful-reviewer")


def test_a_stage_gets_default_then_project_then_choice():
    team = personas.load(KIT / "personas")
    assert team.pick("charter").name == "deep-planner"
    assert team.pick("charter", project={"charter": "fast-cheap"}).name == "fast-cheap"
    assert team.pick("charter", project={"charter": "fast-cheap"}, chosen="builder").name == "builder"
    assert team.pick("initial-prompt", chosen="fast-cheap").name == "fast-cheap"


@pytest.mark.parametrize("kwargs, message", [
    ({"chosen": "nobody"}, "no persona 'nobody'"),
    ({"project": {"charter": "nobody"}}, "no persona 'nobody'"),
    ({"project": {"chartr": "builder"}}, "unknown stage 'chartr'"),
])
def test_wrong_names_are_refused(kwargs, message):
    with pytest.raises(ValueError, match=message):
        personas.load(KIT / "personas").pick("charter", **kwargs)


@pytest.mark.parametrize("text, message", [
    (GOOD + "prompt: coder\n", "unknown field"),
    (GOOD.replace("model: m\n", ""), "missing"),
    (GOOD.replace("role: read-only", "role: admin"), "role"),
    (GOOD.replace("effort: low", "effort: xhigh"), "effort"),
    (GOOD.replace("provider: claude", "provider: shell"), "provider"),
    (GOOD + "fallback: ghost\n", "ghost"),
])
def test_a_wrong_persona_file_is_refused(tmp_path, text, message):
    with pytest.raises(ValueError, match=message):
        personas.load(folder(tmp_path, one=text))


def test_a_backup_may_not_have_its_own_backup(tmp_path):
    files = {"a": GOOD + "fallback: b\n", "b": GOOD + "fallback: a\n"}
    with pytest.raises(ValueError, match="backup of a backup"):
        personas.load(folder(tmp_path, **files))


def test_builder_and_reviewer_vendors_differ_backups_included(tmp_path):
    other = GOOD.replace("anthropic", "openai")
    files = {"builder": GOOD + "fallback: spare\n", "reviewer": other, "spare": other}
    stages = "forge: builder\nguardian: reviewer\n"
    with pytest.raises(ValueError, match="different vendor"):
        personas.load(folder(tmp_path, stages, **files))


def test_a_project_cannot_break_the_vendor_rule():
    with pytest.raises(ValueError, match="different vendor"):
        personas.load(KIT / "personas").pick("guardian", project={"guardian": "fast-cheap"})


@pytest.mark.parametrize("stage, chosen", [("guardian", "fast-cheap"), ("forge", "careful-reviewer")])
def test_a_persona_chosen_by_hand_cannot_break_the_vendor_rule(stage, chosen):
    with pytest.raises(ValueError, match="different vendor"):
        personas.load(KIT / "personas").pick(stage, chosen=chosen)


def test_a_call_gets_what_the_stage_needs_and_no_more():
    team = personas.load(KIT / "personas")
    assert personas.access("read-only", team.people["builder"]) == "read-only"
    with pytest.raises(ValueError, match="needs 'edit'"):
        personas.access("edit", team.people["fast-cheap"])
