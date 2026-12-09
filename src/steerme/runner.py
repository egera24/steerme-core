"""One call with a persona, and its backup when the error is one a backup can help with (phase 2, question 7)."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from steerme import adapters
from steerme.adapters import CallResult
from steerme.personas import Persona, Team, access
from steerme.store import now

BACKUP_HELPS = ("quota", "outage", "model")
NEEDS_OWNER = {"auth": "log in again, or check the account's access", "refused": "the request itself was refused"}


@dataclass
class Attempt:
    persona: Persona
    result: CallResult
    started_at: str


@dataclass
class Outcome:
    attempts: list[Attempt]
    park: str | None = None  # why this waits for the owner
    warnings: list[str] = field(default_factory=list)

    @property
    def result(self) -> CallResult:
        return self.attempts[-1].result


def call(team: Team, persona: Persona, need: str, prompt: str, cwd: Path, session: str | None = None,
         previous: dict | None = None) -> Outcome:
    outcome = Outcome([_attempt(persona, need, prompt, cwd, session, previous)])
    first = outcome.result
    if first.error in BACKUP_HELPS and persona.fallback:
        backup = team.get(persona.fallback)
        outcome.warnings.append(f"{persona.name} failed ({first.error}); trying {backup.name}")
        if first.error == "model":
            outcome.warnings.append(f"fix the model name in personas/{persona.name}.yaml")
        if session:
            outcome.warnings.append("the backup does not know the earlier conversation")
        outcome.attempts.append(_attempt(backup, need, prompt, cwd, None, None))
        if not outcome.result.ok:
            outcome.park = f"{persona.name}: {first.error}; {backup.name}: {outcome.result.error}"
    elif first.error in NEEDS_OWNER:
        outcome.park = NEEDS_OWNER[first.error]
    return outcome


def _attempt(persona, need, prompt, cwd, session, previous) -> Attempt:
    started_at = now()
    result = adapters.run(persona, access(need, persona), prompt, cwd, session=session, previous=previous)
    return Attempt(persona, result, started_at)
