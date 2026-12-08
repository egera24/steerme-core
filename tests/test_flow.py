"""The Prefect prototype end to end: fake agents, auto-answered approval forms, local delivery."""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("prefect")

from prefect.testing.utilities import prefect_test_harness  # noqa: E402

from steerme import flow  # noqa: E402
from tests.test_loop import APPROVE, BLOCK, GOOD, FakeAgent, sh  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def prefect_server():
    with prefect_test_harness():
        yield


@pytest.fixture
def setup(tmp_path: Path):
    origin, clone = tmp_path / "origin.git", tmp_path / "clone"
    sh(tmp_path, "git", "init", "--bare", "-b", "main", str(origin))
    sh(tmp_path, "git", "clone", str(origin), str(clone))
    (clone / "app.py").write_text("X = 1\n")
    (clone / ".steer.yaml").write_text(
        "deliver: local\nchecks:\n  - {name: ok, run: git --version}\ncaps: {rounds: 2, review_rounds: 1}\n")
    sh(clone, "git", "add", ".")
    sh(clone, "git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-m", "init")
    sh(clone, "git", "push", "origin", "main")
    cfg = tmp_path / "steer.config.yaml"
    cfg.write_text(f"worktree_root: {(tmp_path / 'wt').as_posix()}\nruns_log: {(tmp_path / 'runs.jsonl').as_posix()}\n"
                   f"projects:\n  - {{name: demo, repo: o/r, clone: {clone.as_posix()}}}\n")
    return clone, cfg


def answers(monkeypatch, decisions):
    asked = []

    def fake_pause(wait_for_input, timeout):
        asked.append(timeout)
        return decisions.pop(0)

    monkeypatch.setattr(flow, "pause_flow_run", fake_pause)
    return asked


def test_plan_approve_build_accept_merges_locally(setup, monkeypatch):
    clone, cfg = setup
    agent = FakeAgent([GOOD], [APPROVE])
    monkeypatch.setattr(flow.harness, "run", agent)
    asked = answers(monkeypatch, [flow.Decision(), flow.Decision()])
    state = flow.steer_flow("demo", "Do it", config_path=str(cfg), return_state=True)
    assert state.is_completed(), state.message
    assert agent.calls == ["planner", "coder", "reviewer"] and len(asked) == 2
    assert (clone / "tests" / "test_app.py").exists()  # merged into the local main checkout


def test_plan_feedback_replans_then_review_block_fix(setup, monkeypatch):
    _, cfg = setup
    agent = FakeAgent([GOOD, {"app.py": "X = 5\n", "tests/test_app.py": "def test_z(): pass\n"}], [BLOCK, APPROVE])
    monkeypatch.setattr(flow.harness, "run", agent)
    answers(monkeypatch, [flow.Decision(approve=False, comment="smaller"), flow.Decision(), flow.Decision()])
    state = flow.steer_flow("demo", "Do it", config_path=str(cfg), return_state=True)
    assert state.is_completed(), state.message
    assert agent.calls == ["planner", "planner", "coder", "reviewer", "coder", "reviewer"]


def test_owner_stop_fails_the_run(setup, monkeypatch):
    _, cfg = setup
    monkeypatch.setattr(flow.harness, "run", FakeAgent([GOOD], [APPROVE]))
    answers(monkeypatch, [flow.Decision(), flow.Decision(approve=False)])
    state = flow.steer_flow("demo", "Do it", config_path=str(cfg), return_state=True)
    assert state.is_failed() and "stopped by the owner" in state.message
