"""One call with a persona, and its backup when the error is one a backup can help with (phase 2, question 7)."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from steerme import adapters
from steerme.adapters import CallResult
from steerme.personas import Persona, Team, access
from steerme.store import now

BACKUP_HELPS = ("quota", "outage", "model")
NEEDS_OWNER = {"auth": "log in again, or check the account's access", "refused": "the request itself was refused",
               "setup": "the tool did not start clean, or its lock did not hold"}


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
         previous: dict | None = None, stage: str | None = None) -> Outcome:
    def attempt(who: Persona, session: str | None, previous: dict | None) -> Attempt:
        started_at = now()
        result = adapters.run(who, access(need, who), prompt, cwd, session=session, previous=previous,
                              extras=team.extras_for(stage, who.name))
        return Attempt(who, result, started_at)

    outcome = Outcome([attempt(persona, session, previous)])
    first = outcome.result
    if first.error in BACKUP_HELPS and persona.fallback:
        backup = team.get(persona.fallback)
        outcome.warnings.append(f"{persona.name} failed ({first.error}); trying {backup.name}")
        if first.error == "model":
            outcome.warnings.append(f"fix the model name in personas/{persona.name}.yaml")
        if session:
            outcome.warnings.append("the backup does not know the earlier conversation")
        try:
            outcome.attempts.append(attempt(backup, None, None))
        except ValueError as exc:  # SteerMe refused to start the backup; the first attempt is still recorded
            outcome.park = f"{persona.name}: {first.error}; {backup.name} could not start: {exc}"
            return outcome
        if not outcome.result.ok:
            outcome.park = f"{persona.name}: {first.error}; {backup.name}: {outcome.result.error}"
    elif first.error in NEEDS_OWNER:
        outcome.park = NEEDS_OWNER[first.error]
    return outcome
