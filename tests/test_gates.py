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
    wt = Worktree(repo, tmp_path / "wt", "DEMO-7")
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


def test_time_cap_parks():
    budget = gates.Budget(Caps(minutes=1))
    budget.start -= 120
    with pytest.raises(gates.Parked, match="time cap"):
        budget.check()


def test_the_round_cap_parks_on_the_round_after_the_last():
    budget = gates.Budget(Caps(rounds=2))
    budget.round()
    budget.round()
    with pytest.raises(gates.Parked, match="round cap"):
        budget.round()


def test_the_review_round_cap_parks():
    budget = gates.Budget(Caps(review_rounds=1))
    budget.review_round()
    with pytest.raises(gates.Parked, match="review round cap"):
        budget.review_round()


def used(**tokens) -> CallResult:
    return CallResult(ok=True, **tokens)


def test_the_token_cap_counts_every_token_a_call_reports_and_parks():
    budget = gates.Budget(Caps(tokens=100))
    budget.spend(used(tokens_in=10, tokens_out=5, tokens_cache_read=30, tokens_cache_write=5), "first")
    assert budget.tokens == 50
    with pytest.raises(gates.Parked, match="token cap"):
        budget.spend(used(tokens_in=60), "second")
    assert budget.tokens == 110  # the call that broke the cap is counted


def test_with_no_token_cap_tokens_are_still_counted_and_never_park():
    budget = gates.Budget(Caps(tokens=None))
    budget.spend(used(tokens_in=50_000_000), "huge")
    assert budget.tokens == 50_000_000


def test_a_call_with_no_token_figure_is_unknown_never_zero_and_lifts_no_other_cap():
    budget = gates.Budget(Caps(tokens=100, rounds=1, minutes=1))
    budget.spend(used(), "a tool that reports nothing")
    assert budget.unknown == 1 and budget.tokens == 0
    budget.round()
    with pytest.raises(gates.Parked, match="round cap"):
        budget.round()
    budget.start -= 120
    with pytest.raises(gates.Parked, match="time cap"):
        budget.check()


def test_a_cap_hit_says_how_many_calls_were_unknown():
    budget = gates.Budget(Caps(tokens=10))
    budget.spend(used(), "x")
    with pytest.raises(gates.Parked, match="1 call.* no token figure"):
        budget.spend(used(tokens_in=50), "y")
