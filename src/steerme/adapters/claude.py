"""Claude Code, headless."""

from __future__ import annotations

from steerme.adapters.base import FORBIDDEN, KNOWLEDGE, CallResult, Command, failed

_READ = ("Read", "Glob", "Grep", "WebSearch", "WebFetch", "Agent(web-fetch)",
         *(f"mcp__routeme-hub__{tool}" for tool in KNOWLEDGE))
_WRITING = ("Edit", "Write", "NotebookEdit", "Bash", "PowerShell")


def _blocked(commands: tuple[str, ...]) -> list[str]:
    return [f"{shell}({command}:*)" for shell in ("Bash", "PowerShell") for command in commands]


def command(persona, access: str, prompt: str, session: str | None) -> Command:
    if access == "read-only":
        # A deny rule beats every allow rule, so a project's own settings cannot loosen this.
        mode, allowed, denied = "manual", _READ, list(_WRITING)
    else:
        mode, allowed = "acceptEdits", (*_READ, "Agent", "Bash", "PowerShell")
        denied = _blocked(FORBIDDEN + (("git commit", "git push") if access == "edit" else ()))
    argv = ["claude", "-p", "--model", persona.model, "--effort", persona.effort, "--output-format", "stream-json",
            "--verbose", "--permission-mode", mode, "--allowedTools", ",".join(allowed),
            "--disallowedTools", ",".join(denied)]
    if session:
        argv += ["--resume", session]
    return Command(argv, prompt)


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
        return r
    usage = end.get("usage") or {}
    r.text, r.session_id = end.get("result") or "", end.get("session_id")
    r.turns, r.ttft_ms, r.cost_usd = end.get("num_turns"), end.get("ttft_ms"), end.get("total_cost_usd")
    r.tokens_in, r.tokens_out = usage.get("input_tokens"), usage.get("output_tokens")
    r.tokens_cache_read = usage.get("cache_read_input_tokens")
    r.tokens_cache_write = usage.get("cache_creation_input_tokens")
    if end.get("is_error"):
        codes = " ".join(str(e.get("error", "")) for e in events if e.get("type") == "assistant")
        return failed(r, f"{codes} {r.text}", end.get("api_error_status"))
    r.ok = True
    return r
