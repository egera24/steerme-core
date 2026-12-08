"""One git worktree and one branch per issue. A worktree isolates changes; it is not a security sandbox."""

from __future__ import annotations

import subprocess
from pathlib import Path


def git(cwd: Path, *args: str, check: bool = True) -> str:
    out = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True,
                         encoding="utf-8", errors="replace", check=False)
    if check and out.returncode != 0:
        raise RuntimeError(f"git {' '.join(args[:2])} failed: {out.stderr.strip()[:500]}")
    return out.stdout


class Worktree:
    def __init__(self, clone: Path, root: Path, project: str, number: int, base: str = "main"):
        self.clone = clone
        self.base = base
        self.branch = f"steer/{number}"
        self.path = root / f"{project}-{number}"

    def prepare(self) -> Path:
        """Create the worktree from origin/<base>, or reuse it (and its work) if it exists."""
        git(self.clone, "fetch", "origin", self.base)
        if self.path.exists():
            return self.path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        has_branch = git(self.clone, "branch", "--list", self.branch).strip()
        if has_branch:
            git(self.clone, "worktree", "add", str(self.path), self.branch)
        else:
            git(self.clone, "worktree", "add", "-b", self.branch, str(self.path),
                f"origin/{self.base}")
        return self.path

    def commit_all(self, message: str) -> bool:
        """Commit whatever the agent left uncommitted. Returns True if the branch differs from base."""
        git(self.path, "add", "-A")
        if git(self.path, "status", "--porcelain").strip():
            git(self.path, "-c", "user.name=SteerMe", "-c", "user.email=steerme@localhost",
                "commit", "-m", message)
        return bool(self.diff_names())

    def diff(self) -> str:
        return git(self.path, "diff", f"origin/{self.base}...HEAD")

    def diff_names(self) -> list[tuple[str, str]]:
        """[(status, path)] of the branch against base, e.g. ('D', 'tests/test_x.py')."""
        out = git(self.path, "diff", "--name-status", f"origin/{self.base}...HEAD")
        rows = []
        for line in out.splitlines():
            parts = line.split("\t")
            if len(parts) >= 2:
                rows.append((parts[0][0], parts[-1]))
        return rows

    def push(self) -> None:
        git(self.path, "push", "--force-with-lease", "-u", "origin", self.branch)

    def remove(self) -> None:
        if self.path.exists():
            git(self.clone, "worktree", "remove", "--force", str(self.path), check=False)
