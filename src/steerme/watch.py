"""What a call must leave alone. A read-only call is compared before and after."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

from steerme.worktree import git


def _fingerprint(path: Path) -> str:
    if path.is_symlink():
        return f"link to {os.readlink(path)}"
    if path.is_dir():
        return "folder"
    try:
        with path.open("rb") as handle:
            return hashlib.file_digest(handle, "sha256").hexdigest()
    except OSError:  # held open by another program
        info = path.lstat()
        return f"unreadable, {info.st_size} bytes, {info.st_mtime_ns}"


def _git_path(folder: Path, *what: str) -> Path:
    return (folder / git(folder, "rev-parse", *what).strip()).resolve()


def snapshot(folder: Path) -> tuple:
    """The content of every file of this folder (ignored ones included), where it stands in git, and git's settings
    and hooks. Branches, objects and other worktrees are left out: other work moves them while a call runs."""
    folder = folder.resolve()
    state = (git(folder, "status", "--porcelain"), git(folder, "rev-parse", "HEAD", check=False),
             git(folder, "symbolic-ref", "-q", "HEAD", check=False))
    common = _git_path(folder, "--git-common-dir")
    others = {Path(line.removeprefix("worktree ")).resolve()
              for line in git(folder, "worktree", "list", "--porcelain").splitlines()
              if line.startswith("worktree ")} - {folder}
    watched = [common / "config", _git_path(folder, "--git-dir") / "config.worktree"]
    for top in (folder, common / "hooks", common / "info"):
        for root, dirs, names in os.walk(top):
            dirs[:] = [d for d in dirs if d != ".git" and Path(root, d) not in others]
            watched += (Path(root, name) for name in dirs + names if name != ".git" or Path(root, name).is_file())
    return (*state, {path: _fingerprint(path) for path in watched if os.path.lexists(path)})


def remote_head(folder: Path, branch: str) -> str | None:
    """Where `branch` stands on the remote right now; None when the remote cannot be reached."""
    try:
        return git(folder, "ls-remote", "origin", f"refs/heads/{branch}").strip()
    except RuntimeError:
        return None
