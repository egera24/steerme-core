"""Append-only run log: the cheap 'learning' record (which prompt + model did what, at what cost)."""

from __future__ import annotations

import json
import subprocess
import threading
from datetime import UTC, datetime
from pathlib import Path

_lock = threading.Lock()
KIT = Path(__file__).resolve().parents[2]


def prompt_version() -> str:
    """The steerme-core commit the prompts and roles came from; '+dirty' if they were edited."""
    def git(*a: str) -> str:
        return subprocess.run(["git", *a], cwd=KIT, capture_output=True, text=True,
                              check=False).stdout.strip()
    sha = git("rev-parse", "--short", "HEAD") or "unknown"
    return sha + ("+dirty" if git("status", "--porcelain", "prompts", "roles.yaml") else "")


def append(path: Path, **row: object) -> None:
    row = {"ts": datetime.now(UTC).isoformat(timespec="seconds"), **row}
    path.parent.mkdir(parents=True, exist_ok=True)
    with _lock, path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
