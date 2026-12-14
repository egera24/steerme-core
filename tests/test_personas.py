"""Persona files: what loads, what is refused, and which one a stage gets."""

from __future__ import annotations

from pathlib import Path

import pytest

from steerme import personas
from steerme.store import STAGES

KIT = Path(__file__).resolve().parents[1]
GOOD = "tool: claude\nlab: anthropic\nmodel: m\neffort: low\nrole: read-only\ntimeout_min: 5\n"


def folder(tmp_path: Path, stages: str = "", **files: str) -> Path:
    for name, text in files.items():
        (tmp_path / f"{name.replace('_', '-')}.yaml").write_text(text, encoding="utf-8")
    (tmp_path / "_stages.yaml").write_text(stages, encoding="utf-8")
    return tmp_path


def test_the_shipped_personas_are_the_ones_decided():
    team = personas.load(KIT / "personas")
    assert {n: (p.tool, p.model, p.role, p.fallback) for n, p in team.people.items()} == {
        "fast-cheap": ("claude", "haiku", "read-only", "backup-deepseek"),
        "deep-planner": ("claude", "opus", "read-only", "backup-gemini"),
        "prompt-factory": ("claude", "sonnet", "read-only", "backup-deepseek"),
        "charter": ("claude", "opus", "read-only", "backup-gemini"),
        "builder": ("opencode", "opencode-go/deepseek-v4.1-flash", "git", "backup-sonnet"),
        "careful-reviewer": ("antigravity", "gemini-4-neon", "read-only", "backup-opus"),
        "backup-deepseek": ("opencode", "opencode-go/deepseek-v4.1-flash", "read-only", None),
        "backup-gemini": ("antigravity", "gemini-4-neon", "read-only", None),
        "backup-sonnet": ("claude", "sonnet", "git", None),
        "backup-opus": ("claude", "opus", "read-only", None),
        "personal": ("claude", "opus", "read-only", None),
    }
    assert {p.effort for p in team.people.values()} == {"high"}
    assert [n for n, p in team.people.items() if p.setup == "personal"] == ["personal"] and team.extras == {}
    assert set(team.stages) == set(STAGES) - {"initial-prompt"}  # that one is the owner's form
    assert (team.stages["forge"], team.stages["guardian"], team.stages["sage"]) == (
        "builder", "careful-reviewer", "deep-planner")


def test_a_stage_gets_default_then_project_then_choice():
    team = personas.load(KIT / "personas")
    assert team.pick("charter").name == "charter" and team.pick("planitarium").name == "deep-planner"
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
    (GOOD.replace("tool: claude", "tool: shell"), "tool"),
    (GOOD + "setup: messy\n", "setup"),
    (GOOD.replace("tool: claude", "tool: antigravity") + "setup: personal\n", "full setup"),
    (GOOD + "fallback: ghost\n", "ghost"),
])
def test_a_wrong_persona_file_is_refused(tmp_path, text, message):
    with pytest.raises(ValueError, match=message):
        personas.load(folder(tmp_path, one=text))


def test_a_backup_may_not_have_its_own_backup(tmp_path):
    files = {"a": GOOD + "fallback: b\n", "b": GOOD + "fallback: a\n"}
    with pytest.raises(ValueError, match="backup of a backup"):
        personas.load(folder(tmp_path, **files))


def test_builder_and_reviewer_models_differ_backups_included(tmp_path):
    other = GOOD.replace("model: m", "model: other")
    files = {"builder": GOOD + "fallback: spare\n", "reviewer": other, "spare": other}
    stages = "forge: builder\nguardian: reviewer\n"
    with pytest.raises(ValueError, match="different model"):
        personas.load(folder(tmp_path, stages, **files))
    files["spare"] = GOOD.replace("model: m", "model: third")
    assert personas.load(folder(tmp_path, stages, **files)).stages  # one lab is allowed, one model is not


@pytest.mark.parametrize("one, two, same", [
    ("opus", "claude-opus-5-5", True),
    ("opencode-go/deepseek-v4.1-flash", "routeme-opencode/opencode/deepseek-v4.1-flash", True),
    ("Gemini-4-Neon", "gemini-4-neon", True),
    ("opus", "sonnet", False),
    ("gemini-4-neon", "gemini-4-hydrogen", False),
])
def test_one_model_under_two_names_is_the_same_model(tmp_path, one, two, same):
    files = {"builder": GOOD.replace("model: m", f"model: {one}"),
             "reviewer": GOOD.replace("model: m", f"model: {two}")}
    kit = folder(tmp_path, "forge: builder\nguardian: reviewer\n", **files)
    if not same:
        assert personas.load(kit).stages
        return
    with pytest.raises(ValueError, match="different model"):
        personas.load(kit)


def test_a_project_cannot_break_the_reviewer_rule():
    with pytest.raises(ValueError, match="different model"):
        personas.load(KIT / "personas").pick("guardian", project={"guardian": "fast-cheap"})


@pytest.mark.parametrize("stage, chosen", [("guardian", "fast-cheap"), ("forge", "careful-reviewer")])
def test_a_persona_chosen_by_hand_cannot_break_the_reviewer_rule(stage, chosen):
    with pytest.raises(ValueError, match="different model"):
        personas.load(KIT / "personas").pick(stage, chosen=chosen)


def test_the_full_personal_setup_is_only_ever_chosen_by_hand(tmp_path):
    team = personas.load(KIT / "personas")
    assert team.pick("charter", chosen="personal").setup == "personal"
    with pytest.raises(ValueError, match="by hand"):
        team.pick("charter", project={"charter": "personal"})
    with pytest.raises(ValueError, match="by hand"):
        personas.load(folder(tmp_path, "charter: one\n", one=GOOD + "setup: personal\n"))


@pytest.mark.parametrize("tool, model, provider", [
    ("claude", "opus", "Anthropic"),
    ("codex", "gpt-6-luna", "OpenAI"),
    ("antigravity", "gemini-4-neon", "Google"),
    ("opencode", "opencode-go/deepseek-v4.1-flash", "OpenCode Go"),
    ("opencode", "routeme-opencode/opencode/hy4-flash", "RouteMe"),
    ("opencode", "someone-else/model", "someone-else"),
])
def test_who_serves_a_model_is_read_from_its_name(tmp_path, tool, model, provider):
    text = GOOD.replace("tool: claude", f"tool: {tool}").replace("model: m", f"model: {model}")
    assert personas.load(folder(tmp_path, one=text)).get("one").provider == provider


def test_the_fingerprint_follows_the_settings_and_not_the_text(tmp_path):
    def mark(text):
        return personas.load(folder(tmp_path, one=text)).get("one").fingerprint

    assert mark(GOOD) == mark("# a comment\n\n" + GOOD.replace("effort: low", "effort:   low"))
    assert mark(GOOD) != mark(GOOD.replace("effort: low", "effort: high"))


def test_extras_belong_to_a_stage_and_a_persona_together(tmp_path):
    kit = folder(tmp_path, "charter: one\n", one=GOOD)
    (kit / "extras").mkdir()
    (kit / "extras" / "kb.json").write_text("{}")
    (kit / "_extras.yaml").write_text("charter+one: [kb]\n")
    team = personas.load(kit)
    assert [p.stem for p in team.extras_for("charter", "one")] == ["kb"]
    assert team.extras_for("prompt-factory", "one") == ()
    for wrong, message in (("charter+one: [ghost]", "ghost"), ("chartr+one: [kb]", "chartr"),
                           ("charter+nobody: [kb]", "nobody")):
        (kit / "_extras.yaml").write_text(wrong)
        with pytest.raises(ValueError, match=message):
            personas.load(kit)


def test_a_call_gets_what_the_stage_needs_and_no_more():
    team = personas.load(KIT / "personas")
    assert personas.access("read-only", team.people["builder"]) == "read-only"
    with pytest.raises(ValueError, match="needs 'edit'"):
        personas.access("edit", team.people["fast-cheap"])
