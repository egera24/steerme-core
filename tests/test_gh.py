import subprocess

import pytest

from steerme import gh


def answer(monkeypatch, returncode: int, stdout: str = "", stderr: str = ""):
    seen = {}

    def fake_run(cmd, **kwargs):
        seen["cmd"], seen["input"] = cmd, kwargs.get("input")
        return subprocess.CompletedProcess(cmd, returncode, stdout, stderr)

    monkeypatch.setattr(gh.subprocess, "run", fake_run)
    return seen


def test_create_pr_returns_the_url(monkeypatch):
    seen = answer(monkeypatch, 0, "https://github.com/o/r/pull/1\n")
    assert gh.create_pr("o/r", "steer/7", "main", "feat: x", "body") == "https://github.com/o/r/pull/1"
    assert seen["cmd"][:3] == ["gh", "pr", "create"] and seen["input"] == "body"


def test_create_pr_failure_raises(monkeypatch):
    answer(monkeypatch, 1, stderr="no permission")
    with pytest.raises(RuntimeError, match="no permission"):
        gh.create_pr("o/r", "steer/7", "main", "feat: x", "body")
