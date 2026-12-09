"""Antigravity CLI (`agy`), headless."""

from __future__ import annotations

import json

from steerme.adapters.base import CallResult, Command, failed, total


def command(persona, access: str, prompt: str, session: str | None) -> Command:
    # Tested 2026-12-09 (docs/research): its plan mode wrote files, and a rule that forbids one shell command
    # (merge, force push) did not stop it. Only "no shell commands at all" held, so file editing is all it gets.
    if access == "read-only":
        raise ValueError("Antigravity has not passed the read-only test, so it is not used for read-only work")
    if access == "git":
        raise ValueError("Antigravity cannot block merging for one call, so it is not used for the 'git' role")
    if len(prompt) > 30_000:  # it takes the prompt only on the command line, which Windows limits
        raise ValueError("this prompt is too long for Antigravity")
    settings = {"permissions": {"deny": ["command(*)", "mcp(*)"]}}
    argv = ["agy", "--mode", "accept-edits", "--output-format", "stream-json", "--model", persona.model,
            "--settings", json.dumps(settings)]
    if persona.effort:
        argv += ["--effort", persona.effort]
    if session:
        argv += ["--conversation", session]
    return Command([*argv, f"-p={prompt}"])


def parse(events: list[dict], previous: dict | None = None) -> CallResult:
    r = CallResult()
    # Per step: the totals in the final result add up every call of the conversation.
    steps = [u for e in events if e.get("event") == "step_update" if (u := e["step_update"].get("usage"))]
    if steps:
        r.turns = len(steps)
        r.tokens_in = total(s.get("input_tokens") for s in steps)
        r.tokens_out = total(s.get("output_tokens") for s in steps)
        r.tokens_cache_read = total(s.get("cache_read_tokens") for s in steps)
        r.startup_tokens = steps[0].get("input_tokens", 0) + steps[0].get("cache_read_tokens", 0)
    end = next((e["result"] for e in reversed(events) if e.get("event") == "result"), None)
    if end is None:
        return r
    r.text, r.session_id = end.get("response") or "", end.get("conversation_id") or None
    if end.get("status") != "SUCCESS":
        return failed(r, str(end.get("error", "")))
    r.ok = True
    return r
