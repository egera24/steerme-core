"""What every adapter shares: the command to start, the result of a call, the kinds of error, and a clean start.

Each adapter has `command` (what to start), `parse` (the answer and its numbers) and `setup` (what the tool had loaded,
and what of it should not have been there).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

from steerme.store import home

# Reading actions of the knowledge base (never writing), for the `personal` setup; a clean start has no such server.
KNOWLEDGE = ("ai_memory-search", "ai_memory-get_note", "ai_memory-list_notes")
# What no agent may run, whatever its role (a fence against mistakes, not against an agent determined to get round it).
# Patterns for a whole command line, `*` standing for anything.
FORBIDDEN = (
    "gh pr merge*", "gh api *pulls/*/merge", "gh api *pulls/*/merge *", "gh api */merges*", "gh api *mergePullRequest*",
    "git push* --all*", "git push* --mirror*",  # these update main without naming it
    "git push --force*", "git push * --force*", "git push -f*", "git push * -f*", "git push * +*",
    "git push * main", "git push * main *", "git push *:main", "git push *:main *", "git push *refs/heads/main*",
)


@dataclass
class Command:
    argv: list[str]
    stdin: str | None = None
    env: dict[str, str] | None = None


@dataclass
class CallResult:
    text: str = ""
    ok: bool = False
    seconds: float = 0.0
    error: str | None = None  # quota | outage | model | auth | refused | setup | timeout | empty | other
    status: int | None = None  # the provider's HTTP status, when it says
    model: str | None = None
    session_id: str | None = None
    turns: int | None = None
    tokens_in: int | None = None  # without the cached part
    tokens_out: int | None = None
    tokens_cache_read: int | None = None
    tokens_cache_write: int | None = None
    startup_tokens: int | None = None  # carried before any work: the first request's whole input
    ttft_ms: int | None = None
    totals: dict | None = None  # running totals of the session, for a tool that reports only those
    effort_ignored: bool = False
    incomplete: bool = False  # stopped before the tool's last event: tokens read from the earlier ones, output too low
    loaded: dict | None = None  # what the tool had loaded: version, tools, servers, skills, instruction files
    raw: str = field(default="", repr=False)  # everything the tool sent: kept only as a masked record (records.py)
    stderr: str = field(default="", repr=False)
    message: str = field(default="", repr=False)  # the tool's own error text: shown once, never stored


def own_folder(tool: str) -> Path:
    """The tool's settings folder that belongs to SteerMe instead of the owner."""
    folder = (home() / "tools" / tool).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def no_extras(tool: str, extras: tuple[Path, ...]) -> None:
    if extras:
        raise ValueError(f"extras ({', '.join(e.stem for e in extras)}) only work with Claude so far, not with {tool}")


def instructions(cwd: Path) -> dict[str, str]:
    """The project's own instruction files, each with a short code of its content."""
    return {name: hashlib.sha256((cwd / name).read_bytes()).hexdigest()[:16]
            for name in ("AGENTS.md", "CLAUDE.md", "GEMINI.md") if (cwd / name).is_file()}


def ask(argv: list[str], cwd: Path, env: dict[str, str] | None = None) -> str:
    """The output of a short question to a tool about itself; empty when it does not answer."""
    program = shutil.which(argv[0]) or argv[0]
    try:
        done = subprocess.run([program, *argv[1:]], cwd=cwd, env={**os.environ, **(env or {})}, timeout=30,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
                              errors="replace")
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return done.stdout if done.returncode == 0 else ""


@cache
def version(tool: str) -> str:
    return ask([tool, "--version"], Path.home()).strip()


def events(text: str) -> list[dict]:
    """The JSON objects, one per line, that a tool printed. Other lines are ignored."""
    found = []
    for line in text.splitlines():
        try:
            data = json.loads(line)
        except ValueError:
            continue
        if isinstance(data, dict):
            found.append(data)
    return found


def total(values) -> int | None:
    """A sum that stays empty when nothing was reported."""
    known = [v for v in values if v is not None]
    return sum(known) if known else None


_WORDS = (
    ("quota", ("rate limit", "rate_limit", "usage limit", "session limit", "weekly limit", "quota", "credit",
               "too many requests", "resource_exhausted", "resource exhausted", "429")),
    ("model", ("model_not_found", "not recognized as a known model", "model is not supported", "model unavailable",
               "no-route", "unrecognized_model", "issue with the selected model", "invalid model")),
    ("auth", ("not logged in", "log in", "/login", "authentication", "unauthorized", "invalid api key",
              "permission_error", "forbidden")),
    ("outage", ("overloaded", "service unavailable", "internal server error", "bad gateway", "fetch failed",
                "econnre", "enotfound", "etimedout", "connection error", "connection refused", "connection reset",
                "network error")),
    ("refused", ("prompt is too long", "context length", "context_length", "context window", "maximum context",
                 "invalid_request", "content policy")),
)


def classify(status: int | None, message: str) -> str:
    """Sort a failure into the kinds of phase 2, question 7. The status number wins over the words."""
    if status == 429:
        return "quota"
    if status in (401, 403):
        return "auth"
    if status == 404:
        return "model"
    if status and status >= 500:
        return "outage"
    text = message.lower()
    if status is None and (match := re.search(r'"status"\s*:\s*(\d{3})', text)):
        if (kind := classify(int(match[1]), "")) != "other":
            return kind
    for kind, words in _WORDS:
        if any(word in text for word in words):
            return kind
    return "refused" if status and 400 <= status < 500 else "other"


def failed(result: CallResult, message: str, status: int | None = None) -> CallResult:
    result.ok, result.message, result.status = False, message, status
    result.error = classify(status, message)
    return result
