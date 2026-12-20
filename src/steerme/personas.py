"""Personas: one YAML file each in `personas/`, plus `_stages.yaml` with the default persona per stage.

A persona says who does the work (tool, model, effort) and how far it may go. The prompt belongs to the stage.
Agents start without the owner's personal setup; `_extras.yaml` names what a stage and persona together get on top.
"""

from __future__ import annotations

import re
from dataclasses import MISSING, asdict, dataclass, field, fields
from pathlib import Path

import yaml

from steerme.store import STAGES, fingerprint

TOOLS = ("claude", "codex", "opencode", "antigravity")
ROLES = ("read-only", "edit", "git")  # each allows what the ones before it allow
EFFORTS = ("low", "medium", "high", "max")
SETUPS = ("clean", "personal")


@dataclass(frozen=True)
class Persona:
    name: str
    tool: str  # the program SteerMe starts
    lab: str  # who made the model
    model: str
    effort: str
    role: str
    timeout_min: float
    fallback: str | None = None
    setup: str = "clean"  # `personal` loads the owner's own setup too, to compare the two on one task

    @property
    def provider(self) -> str:
        """Who serves the model. RouteMe's own upstream is read in phase 6."""
        if self.tool != "opencode":
            return {"claude": "Anthropic", "codex": "OpenAI", "antigravity": "Google"}[self.tool]
        prefix = self.model.split("/")[0]
        return "RouteMe" if prefix.startswith("routeme") else {"opencode-go": "OpenCode Go"}.get(prefix, prefix)

    @property
    def fingerprint(self) -> str:
        """Changes when a setting that shapes the answer changes, not when the file's text does."""
        return fingerprint({k: v for k, v in asdict(self).items() if k not in ("name", "timeout_min")})


@dataclass(frozen=True)
class Team:
    people: dict[str, Persona]
    stages: dict[str, str]
    extras: dict[str, tuple[Path, ...]] = field(default_factory=dict)  # "stage+persona" -> files in extras/

    def extras_for(self, stage: str | None, persona: str) -> tuple[Path, ...]:
        return self.extras.get(f"{stage}+{persona}", ())

    def get(self, name: str) -> Persona:
        if name not in self.people:
            raise ValueError(f"no persona '{name}'; there are: {', '.join(sorted(self.people))}")
        return self.people[name]

    def pick(self, stage: str, project: dict[str, str] | None = None, chosen: str | None = None) -> Persona:
        """The stage's default, unless the project names another, unless the owner chose one for this call."""
        names = {**self.stages, **(project or {})}
        for key in names:
            _known_stage(key)
        _no_personal_setup(self, names)
        if chosen:
            self.get(chosen)
            names[stage] = chosen
        _check_models(self, names)
        name = names.get(stage)
        if name is None:
            raise ValueError(f"stage '{stage}' has no persona; choose one by name")
        return self.get(name)


def _known_stage(stage: str) -> None:
    if stage not in STAGES:
        raise ValueError(f"unknown stage '{stage}'")


def _no_personal_setup(team: Team, names: dict[str, str]) -> None:
    for stage, name in names.items():
        if team.get(name).setup == "personal":
            raise ValueError(f"'{name}' loads your personal setup, so it is only chosen by hand, not for '{stage}'")


def _model(persona: Persona) -> str:
    """One name per model: `opus` is `claude-opus-5-5`, and a route in front of the name does not count."""
    name = persona.model.rsplit("/", 1)[-1].lower()
    family = re.search(r"haiku|sonnet|opus|fable", name)
    return family[0] if family else name


def _check_models(team: Team, names: dict[str, str]) -> None:
    """The reviewer never runs on the builder's model, whichever of the two ends up on its backup."""
    if "forge" not in names or "guardian" not in names:
        return
    chains = []
    for stage in ("forge", "guardian"):
        first = team.get(names[stage])
        chains.append({_model(p) for p in (first, team.people.get(first.fallback or "", first))})
    if shared := chains[0] & chains[1]:
        raise ValueError(f"the reviewer needs a different model from the builder; both may use {', '.join(shared)}")


def _read(path: Path) -> Persona:
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    known = {f.name for f in fields(Persona)} - {"name"}
    required = {f.name for f in fields(Persona) if f.default is MISSING} - {"name"}
    if extra := set(raw) - known:
        raise ValueError(f"{path.name}: unknown field {', '.join(sorted(extra))}")
    if missing := required - set(raw):
        raise ValueError(f"{path.name}: missing {', '.join(sorted(missing))}")
    for name, allowed in (("tool", TOOLS), ("role", ROLES), ("effort", EFFORTS), ("setup", SETUPS)):
        if raw.get(name, allowed[0]) not in allowed:
            raise ValueError(f"{path.name}: {name} must be one of {', '.join(allowed)}")
    if raw.get("setup") == "personal" and raw["tool"] not in ("claude", "opencode"):
        raise ValueError(f"{path.name}: {raw['tool']} cannot run with your full setup; only claude and opencode can")
    return Persona(name=path.stem, **raw)


def load(folder: Path) -> Team:
    people = {p.name: p for p in (_read(f) for f in sorted(folder.glob("*.yaml")) if not f.name.startswith("_"))}
    stages = yaml.safe_load((folder / "_stages.yaml").read_text(encoding="utf-8")) or {}
    team = Team(people, stages, _extras(folder, people))
    for person in people.values():
        if person.fallback and team.get(person.fallback).fallback:
            raise ValueError(f"{person.name}: '{person.fallback}' is a backup of a backup; one backup only")
    for stage, name in stages.items():
        _known_stage(stage)
        team.get(name)
    _no_personal_setup(team, stages)
    _check_models(team, stages)
    return team


def _extras(folder: Path, people: dict[str, Persona]) -> dict[str, tuple[Path, ...]]:
    path = folder / "_extras.yaml"
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else None
    found = {}
    for key, names in (raw or {}).items():
        stage, _, persona = key.partition("+")
        _known_stage(stage)
        if persona not in people:
            raise ValueError(f"_extras.yaml: no persona '{persona}'")
        found[key] = tuple(folder / "extras" / f"{name}.json" for name in names)
        if missing := [p.name for p in found[key] if not p.exists()]:
            raise ValueError(f"_extras.yaml: no file extras/{missing[0]}")
    return found


def access(need: str, persona: Persona) -> str:
    """What this call is allowed: exactly what the stage needs, never more. A weaker persona is refused."""
    if ROLES.index(persona.role) < ROLES.index(need):
        raise ValueError(f"this step needs '{need}', and persona '{persona.name}' may only '{persona.role}'")
    return need
