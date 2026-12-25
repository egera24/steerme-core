"""Codex CLI, headless. No persona uses it today.

It runs from a folder of its own, because `--ignore-user-config` still loads the personal AGENTS.md and skills
(tested 2026-12-12). That folder needs its own login once: README, "Codex".
"""

from __future__ import annotations

from pathlib import Path

from steerme.adapters.base import CallResult, Command, failed, instructions, no_extras, own_folder, version

_KEYS = ("input_tokens", "cached_input_tokens", "cache_write_input_tokens", "output_tokens")


def command(persona, access: str, prompt: str, session: str | None, cwd: Path,
            extras: tuple[Path, ...]) -> Command:
    no_extras("Codex", extras)
    if access == "git":
        # Pushing needs the network, and Codex has no per-call way to forbid `gh pr merge` or a force push.
        raise ValueError("Codex cannot block merging for one call, so it is not used for the 'git' role")
    sandbox = "read-only" if access == "read-only" else "workspace-write"  # the latter has no network
    settings = [f'sandbox_mode="{sandbox}"',
                *([f'model_reasoning_effort="{persona.effort}"'] if persona.effort else []),
                'approvals_reviewer="user"',  # nobody is there to approve, so a request for approval is refused
                'web_search="live"']
    argv = ["codex", "exec", *(["resume"] if session else []), "--json", "-m", persona.model]
    for setting in settings:
        argv += ["-c", setting]
    return Command([*argv, *([session] if session else []), "-"], prompt, {"CODEX_HOME": str(own_folder("codex"))})


def setup(events: list[dict], command: Command, cwd: Path, extras: tuple[Path, ...]) -> tuple[dict | None, list[str]]:
    own = Path(command.env["CODEX_HOME"])
    skills = [p.name for p in own.glob("skills/*") if p.name != ".system"]  # .system is Codex's own
    loaded = {"version": version("codex"), "skills": skills, "instructions": instructions(cwd)}
    found = [p.name for name in ("AGENTS.md", "config.toml") if (p := own / name).exists()]
    return loaded, [f"{name} is in {own}" for name in (*found, *skills)]


def parse(events: list[dict], previous: dict | None = None) -> CallResult:
    r = CallResult()
    r.session_id = next((e.get("thread_id") for e in events if e.get("type") == "thread.started"), None)
    messages = [e["item"]["text"] for e in events
                if e.get("type") == "item.completed" and e.get("item", {}).get("type") == "agent_message"]
    r.text = messages[-1] if messages else ""  # earlier ones are the agent saying what it is about to do
    usage = next((e["usage"] for e in reversed(events) if e.get("type") == "turn.completed"), None)
    if usage:
        r.totals = {k: usage.get(k, 0) for k in _KEYS}
        # Codex counts the whole session. `previous` is None on a first call, empty when the earlier count is lost.
        if previous is None or previous:
            now = {k: r.totals[k] - (previous or {}).get(k, 0) for k in _KEYS}
            r.tokens_cache_read, r.tokens_cache_write = now["cached_input_tokens"], now["cache_write_input_tokens"]
            r.tokens_in = now["input_tokens"] - r.tokens_cache_read - r.tokens_cache_write
            r.tokens_out = now["output_tokens"]
    for e in events:
        if e.get("type") in ("turn.failed", "error"):
            return failed(r, str((e.get("error") or e).get("message", "")))
    r.ok = usage is not None
    return r
