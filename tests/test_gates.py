"""The gates a change must pass: test-guard + project checks, evidence-bound review, hard caps."""

from __future__ import annotations

from pathlib import Path

import pytest

from steerme import gates
from steerme.adapters import CallResult
from steerme.config import Caps, Check, Project
from steerme.worktree import Worktree

GOOD = {"app.py": "X = 2\n", "tests/test_app.py": "def test_x():\n    assert True\n"}


def changed(repo: Path, tmp_path: Path, files: dict[str, str], check: str = "git --version"):
    project = Project(name="demo", repo="o/r", clone=repo, checks=[Check("ok", check)])
    wt = Worktree(repo, tmp_path / "wt", "demo", 7)
    cwd = wt.prepare()
    for path, text in files.items():
        (cwd / path).parent.mkdir(parents=True, exist_ok=True)
        (cwd / path).write_text(text)
    wt.commit_all("work")
    return project, wt, cwd


def test_verify_passes_a_tested_change(repo, tmp_path):
    failure, summary = gates.verify(*changed(repo, tmp_path, GOOD))
    assert failure == "" and "ok: pass" in summary


def test_verify_refuses_code_without_a_test(repo, tmp_path):
    failure, _ = gates.verify(*changed(repo, tmp_path, {"app.py": "X = 3\n"}))
    assert "test-guard" in failure


def test_verify_reports_a_failing_check(repo, tmp_path):
    failure, _ = gates.verify(*changed(repo, tmp_path, GOOD, check="git definitely-not-a-command"))
    assert "Check `ok`" in failure


def test_evidenced_block_blocks():
    blocking, advisory, ok = gates.parse_review(
        '```json\n{"findings": [{"severity": "blocking", "file": "app.py", "line": 1, '
        '"check": "pytest -k x", "text": "wrong"}]}\n```')
    assert ok and len(blocking) == 1 and advisory == []
    assert "app.py:1" in gates.fmt_findings(blocking)


def test_unevidenced_block_is_advisory():
    blocking, advisory, ok = gates.parse_review(
        '```json\n{"findings": [{"severity": "blocking", "text": "I dislike this"}]}\n```')
    assert ok and blocking == [] and len(advisory) == 1


def test_unreadable_review_is_reported():
    assert gates.parse_review("looks fine to me") == ([], [], False)


def test_cost_cap_parks():
    budget = gates.Budget(Caps(usd=0.1))
    budget.spend(CallResult(text="done", ok=True, seconds=1.0, cost_usd=0.2), "coder")
    with pytest.raises(gates.Parked, match="cost cap"):
        budget.check()


def test_time_cap_parks():
    budget = gates.Budget(Caps(minutes=1))
    budget.start -= 120
    with pytest.raises(gates.Parked, match="time cap"):
        budget.check()
