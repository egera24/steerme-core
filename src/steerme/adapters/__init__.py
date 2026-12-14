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
PROMPT_LIMIT = 30_000  # characters, the same for every tool
# How a tool says that the chosen model has no such effort level.
_NO_EFFORT = ("variant unavailable", "--effort is not supported")


def run(persona, access: str, prompt: str, cwd: Path, session: str | None = None,
        previous: dict | None = None, extras: tuple[Path, ...] = ()) -> CallResult:
    """`access` is what this call may do. `session` resumes one; `previous` is that session's running totals.
    `extras` are added to the clean start.

    Raises ValueError, before anything starts, when the tool must not be used this way.
    """
    if len(prompt) > PROMPT_LIMIT:  # question 28: long material goes as a file, for every tool
        raise ValueError(f"this prompt is {len(prompt):,} characters, and the limit for every tool is "
                         f"{PROMPT_LIMIT:,}; put the long part in a file")
    adapter = _ADAPTERS[persona.tool]
    previous = None if session is None else previous or {}
    result = _once(adapter, persona, access, prompt, cwd, session, previous, extras)
    if any(words in result.message.lower() for words in _NO_EFFORT):
        first = result
        result = _once(adapter, replace(persona, effort=""), access, prompt, cwd, session, previous, extras)
        result.effort_ignored = True
        result.raw, result.stderr = first.raw + result.raw, first.stderr + result.stderr
    if session:
        result.startup_tokens = None  # a resumed call starts with the whole earlier conversation
    return result


def _once(adapter, persona, access, prompt, cwd, session, previous, extras) -> CallResult:
    command = adapter.command(persona, access, prompt, session, cwd, extras)
    argv = [shutil.which(command.argv[0]) or command.argv[0], *command.argv[1:]]  # finds .cmd shims on Windows
    start = time.monotonic()
    try:
        done = proc.run(argv, cwd, persona.timeout_min * 60, stdin=command.stdin, env=command.env)
    except OSError as exc:
        return CallResult(error="outage", message=f"could not start {argv[0]}: {exc}",
                          seconds=time.monotonic() - start)
    events = base.events(done.stdout)
    result = adapter.parse(events, previous)
    result.seconds, result.raw, result.stderr = time.monotonic() - start, done.stdout, done.stderr
    if done.timed_out:
        result.ok, result.error = False, "timeout"
        result.message = f"timed out after {persona.timeout_min} min"
    elif done.code != 0:
        if result.error is None:
            base.failed(result, done.stderr[-2000:])
        result.message = f"{result.message}\n[exit {done.code}]".strip()
    elif result.error is None and not result.text.strip():
        result.ok, result.error, result.message = False, "empty", "the agent returned no answer"
    result.loaded, alarms = adapter.setup(events, command, cwd, extras)
    if result.ok and alarms and persona.setup == "clean":
        result.ok, result.error, result.message = False, "setup", "; ".join(alarms)
    return result
