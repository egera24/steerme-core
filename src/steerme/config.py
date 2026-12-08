"""Runner config (steer.config.yaml) and per-project config (.steer.yaml in each project repo)."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class Caps:
    rounds: int = 3  # coder <-> checks rounds per pass
    review_rounds: int = 1  # review -> fix passes
    usd: float = 3.0
    minutes: float = 60


@dataclass
class Check:
    name: str
    run: str
    timeout_min: float = 15


@dataclass
class Project:
    name: str
    repo: str  # owner/name on GitHub
    clone: Path  # local clone the worktrees hang off
    base: str = "main"
    deliver: str = "pr"  # pr | local  (used by the Prefect prototype)
    checks: list[Check] = field(default_factory=list)
    protected: list[str] = field(default_factory=lambda: [".github/", ".steer.yaml"])
    test_paths: list[str] = field(default_factory=lambda: ["tests/", "test_", "_test.", ".test."])
    caps: Caps = field(default_factory=Caps)


@dataclass
class Config:
    projects: list[Project]
    concurrency: int = 2
    poll_seconds: int = 60
    worktree_root: Path = Path.home() / ".steer" / "wt"
    runs_log: Path = Path.home() / ".steer" / "runs.jsonl"
    kit: Path = Path(__file__).resolve().parents[2]  # where roles.yaml and prompts/ live


def load_project(name: str, repo: str, clone: Path) -> Project:
    """Read the project's own .steer.yaml from its clone."""
    path = clone / ".steer.yaml"
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}
    raw = raw or {}
    p = Project(name=name, repo=repo, clone=clone, base=raw.get("base", "main"))
    p.deliver = raw.get("deliver", p.deliver)
    p.checks = [Check(**c) for c in raw.get("checks", [])]
    p.protected = raw.get("protected", p.protected)
    p.test_paths = raw.get("test_paths", p.test_paths)
    p.caps = Caps(**raw.get("caps", {}))
    return p


def load(path: Path) -> Config:
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    projects = [
        load_project(p["name"], p["repo"], Path(p["clone"]).expanduser())
        for p in raw.get("projects", [])
    ]
    cfg = Config(projects=projects)
    cfg.concurrency = raw.get("concurrency", cfg.concurrency)
    cfg.poll_seconds = raw.get("poll_seconds", cfg.poll_seconds)
    for key in ("worktree_root", "runs_log"):
        if key in raw:
            setattr(cfg, key, Path(raw[key]).expanduser())
    return cfg
