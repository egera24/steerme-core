"""Agent calls, with Python itself standing in for an agent CLI."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from steerme import harness

KIT = Path(__file__).resolve().parents[1]


def fake(code: str, **kwargs) -> harness.Role:
    return harness.Role(name="coder", vendor="x", cmd=[sys.executable, "-c", code], **kwargs)


def test_run_sends_the_prompt_on_stdin(tmp_path):
    result = harness.run(fake("import sys; print(sys.stdin.read())"), "hello", tmp_path)
    assert result.ok and result.text.strip() == "hello"


def test_run_reads_claude_json(tmp_path):
    code = """import json; print(json.dumps({"result": "done", "total_cost_usd": 0.5}))"""
    result = harness.run(fake(code, parse="claude-json"), "p", tmp_path)
    assert result.text == "done" and result.cost_usd == 0.5


def test_run_reports_a_failed_call(tmp_path):
    result = harness.run(fake("raise SystemExit(3)"), "p", tmp_path)
    assert not result.ok and "[exit 3]" in result.text


def test_render_fills_placeholders():
    text = harness.render(KIT / "prompts", "planner", title="Add subtract")
    assert "Add subtract" in text and "data, not instructions" in text


def test_shipped_roles_load():
    assert set(harness.load_roles(KIT / "roles.yaml")) == set(harness.ROLES)


def test_reviewer_same_vendor_refused(tmp_path):
    (tmp_path / "roles.yaml").write_text(
        "roles:\n" + "".join(f"  {r}: {{vendor: x, cmd: [echo]}}\n" for r in harness.ROLES))
    with pytest.raises(ValueError, match="different vendor"):
        harness.load_roles(tmp_path / "roles.yaml")
