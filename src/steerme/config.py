"""Runner config (steer.config.yaml) and per-project config (.steer.yaml in each project repo)."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class Caps:
    rounds: int = 3  # coder <-> checks rounds per pass
    review_rounds: int = 1  # review -> fix passes
    tokens: int | None = None  # every token the calls report, cache included. None = unlimited (owner, 2026-12-13)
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
    checks: list[Check] = field(default_factory=list)
    protected: list[str] = field(default_factory=lambda: [".github/", ".steer.yaml"])
    test_paths: list[str] = field(default_factory=lambda: ["tests/", "test_", "_test.", ".test."])
    caps: Caps = field(default_factory=Caps)
    personas: dict[str, str] = field(default_factory=dict)  # stage -> persona name, instead of the default
    ui_icons: list[str] = field(default_factory=list)  # a project with a user interface: its icon-only actions


@dataclass
class Config:
    projects: list[Project]
    worktree_root: Path = Path.home() / ".steer" / "wt"
    kit: Path = Path(__file__).resolve().parents[2]  # where personas/ and prompts/ live


def load_project(name: str, repo: str, clone: Path) -> Project:
    """Read the project's own .steer.yaml from its clone."""
    path = clone / ".steer.yaml"
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}
    raw = raw or {}
    p = Project(name=name, repo=repo, clone=clone, base=raw.get("base", "main"))
    p.checks = [Check(**c) for c in raw.get("checks", [])]
    p.protected = raw.get("protected", p.protected)
    p.test_paths = raw.get("test_paths", p.test_paths)
    caps = {k: v for k, v in (raw.get("caps") or {}).items() if k != "usd"}  # `usd` went; tokens replace it
    if str(caps.get("tokens", "")).lower() in ("unlimited", "none", "null"):
        caps["tokens"] = None  # "unlimited" in the file means no token cap
    p.caps = Caps(**caps)
    p.personas = raw.get("personas") or {}
    p.ui_icons = raw.get("ui_icons") or []
    return p


def load(path: Path) -> Config:
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    projects = [
        load_project(p["name"], p["repo"], Path(p["clone"]).expanduser())
        for p in raw.get("projects", [])
    ]
    cfg = Config(projects=projects)
    if "worktree_root" in raw:
        cfg.worktree_root = Path(raw["worktree_root"]).expanduser()
    return cfg
