"""One adapter per tool. `run` starts the tool for a persona and returns what happened."""

from __future__ import annotations

import shutil
import time
from dataclasses import replace
from pathlib import Path

from steerme import proc
from steerme.adapters import antigravity, base, claude, codex, opencode
from steerme.adapters.base import CallResult

_ADAPTERS = {"claude": claude, "codex": codex, "opencode": opencode, "antigravity": antigravity}
# How a tool says that the chosen model has no such effort level.
_NO_EFFORT = ("variant unavailable", "--effort is not supported")


def run(persona, access: str, prompt: str, cwd: Path, session: str | None = None,
        previous: dict | None = None) -> CallResult:
    """`access` is what this call may do. `session` resumes one; `previous` is that session's running totals.

    Raises ValueError, before anything starts, when the tool must not be used this way.
    """
    adapter = _ADAPTERS[persona.provider]
    previous = None if session is None else previous or {}
    result = _once(adapter, persona, access, prompt, cwd, session, previous)
    if any(words in result.message.lower() for words in _NO_EFFORT):
        result = _once(adapter, replace(persona, effort=""), access, prompt, cwd, session, previous)
        result.effort_ignored = True
    if session:
        result.startup_tokens = None  # a resumed call starts with the whole earlier conversation
    return result


def _once(adapter, persona, access, prompt, cwd, session, previous) -> CallResult:
    command = adapter.command(persona, access, prompt, session)
    argv = [shutil.which(command.argv[0]) or command.argv[0], *command.argv[1:]]  # finds .cmd shims on Windows
    start = time.monotonic()
    try:
        done = proc.run(argv, cwd, persona.timeout_min * 60, stdin=command.stdin, env=command.env)
    except OSError as exc:
        return CallResult(error="outage", message=f"could not start {argv[0]}: {exc}",
                          seconds=time.monotonic() - start)
    result = adapter.parse(base.events(done.stdout), previous)
    result.seconds = time.monotonic() - start
    if done.timed_out:
        result.ok, result.error = False, "timeout"
        result.message = f"timed out after {persona.timeout_min} min"
    elif done.code != 0:
        if result.error is None:
            base.failed(result, done.stderr[-2000:])
        result.message = f"{result.message}\n[exit {done.code}]".strip()
    elif result.error is None and not result.text.strip():
        result.ok, result.error, result.message = False, "empty", "the agent returned no answer"
    return result
