"""One git worktree and one branch per issue. A worktree isolates changes; it is not a security sandbox."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path


def git(cwd: Path, *args: str, check: bool = True) -> str:
    out = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True,
                         encoding="utf-8", errors="replace", check=False)
    if check and out.returncode != 0:
        raise RuntimeError(f"git {' '.join(args[:2])} failed: {out.stderr.strip()[:500]}")
    return out.stdout


def taken_numbers(clone: Path, key: str, base: str) -> set[int]:
    """Numbers of project `key` that already exist as a `steer/<id>` branch (here or on GitHub) or as a `.steer/<id>/`
    folder on the base branch. A lost database restarts the counter at 1; these numbers must not be handed out again.

    If GitHub cannot be reached this is an error: a guess could hand out a number that is already used.
    """
    try:
        git(clone, "fetch", "origin", base)
        remote = git(clone, "ls-remote", "--heads", "origin", f"refs/heads/steer/{key}-*")
    except RuntimeError as exc:
        raise ValueError(f"cannot reach origin, so I cannot tell which ids are free: {exc}") from exc
    names = [line.split("refs/heads/", 1)[1] for line in remote.splitlines() if "refs/heads/" in line]
    names += git(clone, "branch", "--list", f"steer/{key}-*", "--format=%(refname:short)").split()
    folders = git(clone, "ls-tree", "--name-only", f"origin/{base}", ".steer/")
    names += [Path(line).name for line in folders.splitlines()]
    found = (re.fullmatch(rf"(?:steer/)?{re.escape(key)}-(\d+)", name, re.IGNORECASE) for name in names)
    return {int(m.group(1)) for m in found if m}


class Worktree:
    """The branch `steer/<id>` and its folder `<root>/<id>` for one change, e.g. `steer/LAB-12`."""

    def __init__(self, clone: Path, root: Path, change_id: str, base: str = "main"):
        self.clone = clone
        self.base = base
        self.branch = f"steer/{change_id}"
        self.path = root / change_id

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

    def drop(self) -> None:
        """Take an early change away: its folder, its branch here and its branch on GitHub, if it got there."""
        pushed = bool(git(self.clone, "ls-remote", "--heads", "origin", f"refs/heads/{self.branch}").strip())
        self.remove()  # asked first, so that a GitHub that cannot be reached leaves everything as it was
        if self.path.exists():
            raise RuntimeError(f"could not remove worktree {self.path}; close any terminal or editor open in it "
                               "and try again")
        git(self.clone, "worktree", "prune", check=False)
        if git(self.clone, "branch", "--list", self.branch).strip():
            git(self.clone, "branch", "-D", self.branch)
        if pushed:
            git(self.clone, "push", "origin", "--delete", self.branch)
