"""The gates a change must pass: test-guard + project checks, an evidence-bound review and hard caps."""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

from steerme import guard, proc
from steerme.adapters import CallResult
from steerme.config import Caps, Project
from steerme.worktree import Worktree


class Parked(Exception):
    """A task that stops with a reason and waits for the owner (RULES #5)."""


@dataclass
class Budget:
    """What one run of a stage may use. A cap that is hit parks the change with the reason; nothing retries it."""

    caps: Caps
    start: float = field(default_factory=time.monotonic)
    runs: list[str] = field(default_factory=list)
    rounds: int = 0
    review_rounds: int = 0
    tokens: int = 0  # every token the calls reported, cache included
    unknown: int = 0  # calls that reported none: never counted as 0 and never estimated

    def round(self) -> None:
        self.rounds += 1
        if self.rounds > self.caps.rounds:
            raise Parked(f"round cap hit: round {self.rounds} > {self.caps.rounds}")

    def review_round(self) -> None:
        self.review_rounds += 1
        if self.review_rounds > self.caps.review_rounds:
            raise Parked(f"review round cap hit: round {self.review_rounds} > {self.caps.review_rounds}")

    def spend(self, result: CallResult, what: str) -> None:
        self.runs.append(f"{what}: {'ok' if result.ok else 'failed'}, {result.seconds:.0f}s")
        figures = [result.tokens_in, result.tokens_out, result.tokens_cache_read, result.tokens_cache_write]
        if all(f is None for f in figures):
            self.unknown += 1
        else:
            self.tokens += sum(f or 0 for f in figures)
        self.check()

    def check(self) -> None:
        minutes = (time.monotonic() - self.start) / 60
        if minutes > self.caps.minutes:
            raise Parked(f"time cap hit: {minutes:.0f} min > {self.caps.minutes:.0f} min")
        if self.caps.tokens is not None and self.tokens > self.caps.tokens:  # None = unlimited; tokens still counted
            blind = f"; {self.unknown} call(s) gave no token figure and are not counted" if self.unknown else ""
            raise Parked(f"token cap hit: {self.tokens} > {self.caps.tokens}{blind}")


def parse_review(text: str) -> tuple[list[dict], list[dict], bool]:
    """(blocking, advisory, parsed). A block without file+line+check is only advisory (RULES #4)."""
    blocks = re.findall(r"```json\s*(\{.*?\})\s*```", text, re.S)
    try:
        data = json.loads(blocks[-1]) if blocks else json.loads(text.strip())
    except (json.JSONDecodeError, ValueError):
        return [], [], False
    blocking, advisory = [], []
    for f in data.get("findings", []):
        evidenced = f.get("file") and f.get("line") and f.get("check")
        (blocking if f.get("severity") == "blocking" and evidenced else advisory).append(f)
    return blocking, advisory, True


def fmt_findings(findings: list[dict]) -> str:
    return "\n".join(
        f"- `{f.get('file', '?')}:{f.get('line', '?')}` {f.get('text', '')}"
        + (f" (check: {f['check']})" if f.get("check") else "") for f in findings
    ) or "- none"


def verify(project: Project, wt: Worktree, cwd: Path) -> tuple[str, str]:
    """Test-guard, then the project checks. Returns (failure text or "", pass summary)."""
    problems = guard.check(wt.diff_names(), wt.diff(), project.protected, project.test_paths)
    if problems:
        return "The test-guard refused the change:\n" + "\n".join(f"- {p}" for p in problems), ""
    summary = []
    for c in project.checks:
        out = proc.run(c.run, cwd, c.timeout_min * 60, shell=True)
        code, text = out.code, out.stdout + out.stderr
        if out.timed_out:
            code, text = -1, f"timed out after {c.timeout_min} min"
        if code != 0:
            return f"Check `{c.name}` (`{c.run}`) failed:\n```\n{text[-3000:]}\n```", ""
        summary.append(f"- {c.name}: pass (`{c.run}`)")
    return "", "\n".join(summary) or "- no checks configured"
