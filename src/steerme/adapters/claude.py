"""Claude Code, headless."""

from __future__ import annotations

import json
from pathlib import Path

from steerme.adapters.base import FORBIDDEN, KNOWLEDGE, CallResult, Command, failed, instructions

_READ = ("Read", "Glob", "Grep", "WebSearch", "WebFetch")
_WRITING = ("Edit", "Write", "NotebookEdit", "Bash", "PowerShell")


def _blocked(commands: tuple[str, ...]) -> list[str]:
    return [f"{shell}({command})" for shell in ("Bash", "PowerShell") for command in commands]


def _clean(extras: tuple[Path, ...]) -> list[str]:
    """Leave the owner's setup at home but keep the login. (`--bare` would lose the subscription.)

    Tested 2026-12-12: `--setting-sources` alone still loads the personal CLAUDE.md, hence the exclusion.
    """
    personal = (Path.home() / ".claude").as_posix()
    settings = {"claudeMdExcludes": [f"{personal}/CLAUDE.md", f"{personal}/rules/**"]}
    argv = ["--setting-sources", "project,local", "--strict-mcp-config", "--disable-slash-commands",
            "--settings", json.dumps(settings)]
    return [*argv, "--mcp-config", *map(str, extras)] if extras else argv


def command(persona, access: str, prompt: str, session: str | None, cwd: Path,
            extras: tuple[Path, ...]) -> Command:
    clean = persona.setup == "clean"
    tools = _READ if access == "read-only" else (*_READ, *_WRITING)
    if access == "read-only":
        # A deny rule beats every allow rule, so a project's own settings cannot loosen this.
        mode, allowed, denied = "manual", _READ, list(_WRITING)
    else:
        mode, allowed = "acceptEdits", (*_READ, "Bash", "PowerShell")
        denied = _blocked(FORBIDDEN + (("git commit*", "git push*") if access == "edit" else ()))
    allowed = (*allowed, *(f"mcp__{extra.stem}__*" for extra in extras),
               *(() if clean else (f"mcp__routeme-hub__{tool}" for tool in KNOWLEDGE)))
    argv = ["claude", "-p", "--model", persona.model, *(["--effort", persona.effort] if persona.effort else []),
            "--output-format", "stream-json", "--verbose", "--permission-mode", mode,
            "--allowedTools", ",".join(allowed), "--disallowedTools", ",".join(denied)]
    if clean:
        argv += ["--tools", ",".join(tools), *_clean(extras)]
    if session:
        argv += ["--resume", session]
    return Command(argv, prompt, {"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"} if clean else None)


def setup(events: list[dict], command: Command, cwd: Path, extras: tuple[Path, ...]) -> tuple[dict | None, list[str]]:
    start = next((e for e in events if e.get("subtype") == "init"), None)
    if start is None:
        return None, ["Claude did not say what it loaded"]
    loaded = {"version": start.get("claude_code_version"), "tools": start.get("tools") or [],
              "servers": [s["name"] for s in start.get("mcp_servers") or []],
              "plugins": [p.get("source") or p["name"] for p in start.get("plugins") or []],
              "skills": start.get("skills") or [], "instructions": instructions(cwd)}
    expected = {extra.stem for extra in extras}
    alarms = [f"server {s} was loaded" for s in loaded["servers"] if s not in expected]
    alarms += [f"plugin {p} was loaded" for p in loaded["plugins"] if not p.endswith("@builtin")]
    alarms += [f"skill {s} was loaded" for s in loaded["skills"]]
    if start.get("memory_paths"):
        alarms.append("personal memory was loaded")
    return loaded, alarms


def _stopped(r: CallResult, events: list[dict], answers: list[dict]) -> CallResult:
    """A call that was stopped or timed out never sends its last event, but the earlier ones say who and how much.

    Each message's own usage is right for input and cache; its output is only what was written when it was sent, so the
    total is too low, and the call is marked incomplete.
    """
    r.session_id = next((e["session_id"] for e in events if e.get("session_id")), None)
    last = {e["message"].get("id") or id(e): e["message"].get("usage") or {} for e in answers}  # one per message
    if last:
        for field, name in (("tokens_in", "input_tokens"), ("tokens_out", "output_tokens"),
                            ("tokens_cache_read", "cache_read_input_tokens"),
                            ("tokens_cache_write", "cache_creation_input_tokens")):
            setattr(r, field, sum(usage.get(name) or 0 for usage in last.values()))
    r.incomplete = bool(r.session_id or answers)
    return r


def parse(events: list[dict], previous: dict | None = None) -> CallResult:
    r = CallResult()
    answers = [e for e in events if e.get("type") == "assistant" and e["message"].get("model") != "<synthetic>"]
    if answers:
        r.model = answers[0]["message"]["model"]
        usage = answers[0]["message"].get("usage") or {}
        r.startup_tokens = sum(usage.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens",
                                                           "cache_creation_input_tokens"))
    end = next((e for e in reversed(events) if e.get("type") == "result"), None)
    if end is None:
        return _stopped(r, events, answers)
    usage = end.get("usage") or {}
    r.text, r.session_id = end.get("result") or "", end.get("session_id")
    r.turns, r.ttft_ms = end.get("num_turns"), end.get("ttft_ms")
    r.tokens_in, r.tokens_out = usage.get("input_tokens"), usage.get("output_tokens")
    r.tokens_cache_read = usage.get("cache_read_input_tokens")
    r.tokens_cache_write = usage.get("cache_creation_input_tokens")
    if end.get("is_error"):
        codes = " ".join(str(e.get("error", "")) for e in events if e.get("type") == "assistant")
        return failed(r, f"{codes} {r.text}", end.get("api_error_status"))
    r.ok = True
    return r
