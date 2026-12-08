"""The gates a change must pass: test-guard + project checks, an evidence-bound review and hard caps."""

from __future__ import annotations

import json
import re
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

from steerme import guard
from steerme.config import Caps, Project
from steerme.harness import Result
from steerme.worktree import Worktree


class Parked(Exception):
    """A task that stops with a reason and waits for the owner (RULES #5)."""


@dataclass
class Budget:
    caps: Caps
    start: float = field(default_factory=time.monotonic)
    usd: float = 0.0
    runs: list[str] = field(default_factory=list)

    def spend(self, result: Result, what: str) -> None:
        self.usd += result.cost_usd or 0.0
        self.runs.append(f"{what}: {'ok' if result.ok else 'failed'}, {result.seconds:.0f}s"
                         + (f", ${result.cost_usd:.2f}" if result.cost_usd else ""))

    def check(self) -> None:
        minutes = (time.monotonic() - self.start) / 60
        if self.usd > self.caps.usd:
            raise Parked(f"cost cap hit: ${self.usd:.2f} > ${self.caps.usd:.2f}")
        if minutes > self.caps.minutes:
            raise Parked(f"time cap hit: {minutes:.0f} min > {self.caps.minutes:.0f} min")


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
        try:
            out = subprocess.run(c.run, shell=True, cwd=cwd, capture_output=True, text=True,
                                 encoding="utf-8", errors="replace",
                                 timeout=c.timeout_min * 60, check=False)
            code, text = out.returncode, out.stdout + out.stderr
        except subprocess.TimeoutExpired:
            code, text = -1, f"timed out after {c.timeout_min} min"
        if code != 0:
            return f"Check `{c.name}` (`{c.run}`) failed:\n```\n{text[-3000:]}\n```", ""
        summary.append(f"- {c.name}: pass (`{c.run}`)")
    return "", "\n".join(summary) or "- no checks configured"
