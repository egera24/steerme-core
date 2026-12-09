"""Personas: one YAML file each in `personas/`, plus `_stages.yaml` with the default persona per stage.

A persona says who does the work (tool, model, effort) and how far it may go. The prompt belongs to the stage.
"""

from __future__ import annotations

from dataclasses import MISSING, dataclass, fields
from pathlib import Path

import yaml

from steerme.store import STAGES

PROVIDERS = ("claude", "codex", "opencode", "antigravity")
ROLES = ("read-only", "edit", "git")  # each allows what the ones before it allow
EFFORTS = ("low", "medium", "high", "max")


@dataclass(frozen=True)
class Persona:
    name: str
    provider: str
    vendor: str
    model: str
    effort: str
    role: str
    timeout_min: float
    fallback: str | None = None


@dataclass(frozen=True)
class Team:
    people: dict[str, Persona]
    stages: dict[str, str]

    def get(self, name: str) -> Persona:
        if name not in self.people:
            raise ValueError(f"no persona '{name}'; there are: {', '.join(sorted(self.people))}")
        return self.people[name]

    def pick(self, stage: str, project: dict[str, str] | None = None, chosen: str | None = None) -> Persona:
        """The stage's default, unless the project names another, unless the owner chose one for this call."""
        names = {**self.stages, **(project or {})}
        for key in names:
            _known_stage(key)
        if chosen:
            self.get(chosen)
            names[stage] = chosen
        _check_vendors(self, names)
        name = names.get(stage)
        if name is None:
            raise ValueError(f"stage '{stage}' has no persona; choose one by name")
        return self.get(name)


def _known_stage(stage: str) -> None:
    if stage not in STAGES:
        raise ValueError(f"unknown stage '{stage}'")


def _check_vendors(team: Team, names: dict[str, str]) -> None:
    """The reviewer never shares a vendor with the builder, whichever of the two ends up on its backup."""
    if "forge" not in names or "guardian" not in names:
        return
    chains = []
    for stage in ("forge", "guardian"):
        first = team.get(names[stage])
        chains.append({p.vendor for p in (first, team.people.get(first.fallback or "", first))})
    if shared := chains[0] & chains[1]:
        raise ValueError(f"the reviewer must be a different vendor from the builder; both use {', '.join(shared)}")


def _read(path: Path) -> Persona:
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    known = {f.name for f in fields(Persona)} - {"name"}
    required = {f.name for f in fields(Persona) if f.default is MISSING} - {"name"}
    if extra := set(raw) - known:
        raise ValueError(f"{path.name}: unknown field {', '.join(sorted(extra))}")
    if missing := required - set(raw):
        raise ValueError(f"{path.name}: missing {', '.join(sorted(missing))}")
    for field, allowed in (("provider", PROVIDERS), ("role", ROLES), ("effort", EFFORTS)):
        if raw[field] not in allowed:
            raise ValueError(f"{path.name}: {field} must be one of {', '.join(allowed)}")
    return Persona(name=path.stem, **raw)


def load(folder: Path) -> Team:
    people = {p.name: p for p in (_read(f) for f in sorted(folder.glob("*.yaml")) if not f.name.startswith("_"))}
    stages = yaml.safe_load((folder / "_stages.yaml").read_text(encoding="utf-8")) or {}
    team = Team(people, stages)
    for person in people.values():
        if person.fallback and team.get(person.fallback).fallback:
            raise ValueError(f"{person.name}: '{person.fallback}' is a backup of a backup; one backup only")
    for stage, name in stages.items():
        _known_stage(stage)
        team.get(name)
    _check_vendors(team, stages)
    return team


def access(need: str, persona: Persona) -> str:
    """What this call is allowed: exactly what the stage needs, never more. A weaker persona is refused."""
    if ROLES.index(persona.role) < ROLES.index(need):
        raise ValueError(f"this step needs '{need}', and persona '{persona.name}' may only '{persona.role}'")
    return need
