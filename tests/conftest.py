"""Shared fixtures: tests use a real git repo with a local `origin`, never GitHub or a real agent."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from steerme import keys


def sh(cwd: Path, *args: str) -> None:
    out = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr


@pytest.fixture(autouse=True)
def steer_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """No test may touch the real `~/.steer`."""
    home = tmp_path / "steer-home"
    monkeypatch.setenv("STEER_HOME", str(home))
    return home


@pytest.fixture(autouse=True)
def stored_keys(monkeypatch: pytest.MonkeyPatch) -> dict[str, bytes]:
    """No test may touch the real Windows Credential Manager (but one, under a name of its own)."""
    kept: dict[str, bytes] = {}
    monkeypatch.setattr(keys, "read", kept.get)
    monkeypatch.setattr(keys, "write", kept.__setitem__)
    return kept


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A clone with one commit on `main`, pushed to a bare `origin`."""
    origin, clone = tmp_path / "origin.git", tmp_path / "clone"
    sh(tmp_path, "git", "init", "--bare", "-b", "main", str(origin))
    sh(tmp_path, "git", "clone", str(origin), str(clone))
    (clone / "app.py").write_text("X = 1\n")
    sh(clone, "git", "add", ".")
    sh(clone, "git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-m", "init")
    sh(clone, "git", "push", "origin", "main")
    return clone
