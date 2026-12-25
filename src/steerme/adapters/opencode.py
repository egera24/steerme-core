"""OpenCode, headless. Its permission rules go in through the environment, which beats the project's own file."""

from __future__ import annotations

import json
from pathlib import Path

from steerme.adapters.base import (
    FORBIDDEN,
    KNOWLEDGE,
    CallResult,
    Command,
    ask,
    failed,
    instructions,
    no_extras,
    own_folder,
    total,
    version,
)

_READ = ("read", "glob", "grep", "webfetch", "websearch", *(f"routeme-hub_{tool}" for tool in KNOWLEDGE))


def _rule(action: str, effect: str, resource: str = "*") -> dict:
    return {"action": action, "resource": resource, "effect": effect}


def command(persona, access: str, prompt: str, session: str | None, cwd: Path,
            extras: tuple[Path, ...]) -> Command:
    no_extras("OpenCode", extras)
    # The last matching rule wins.
    rules = [_rule("*", "deny"), *(_rule(a, "allow") for a in _READ)]
    if access != "read-only":
        rules += [_rule("edit", "allow"), _rule("shell", "allow")]
        blocked = FORBIDDEN + (("git commit*", "git push*") if access == "edit" else ())
        rules += [_rule("shell", "deny", pattern) for pattern in blocked]
    model = f"{persona.model}#{persona.effort}" if persona.effort else persona.model
    argv = ["opencode", "run", "--standalone", "--format", "json", "--model", model]
    if session:
        argv += ["--session", session]
    env = {"OPENCODE_CONFIG_CONTENT": json.dumps({"permissions": rules})}
    if persona.setup == "clean":
        # Not XDG_CONFIG_HOME: that also hides the GitHub login from `gh`. The second one leaves ~/.claude alone.
        env |= {"OPENCODE_CONFIG_DIR": str(own_folder("opencode")), "OPENCODE_DISABLE_CLAUDE_CODE": "1"}
    return Command(argv, prompt, env)


def setup(events: list[dict], command: Command, cwd: Path, extras: tuple[Path, ...]) -> tuple[dict | None, list[str]]:
    """OpenCode's answers do not say what was loaded, so it is asked which settings it reads, started the same way."""
    try:
        sources = json.loads(ask(["opencode", "--standalone", "debug", "config"], cwd, command.env))
    except ValueError:
        return None, ["OpenCode did not say what it loaded"]
    paths = {Path(s["path"]).resolve() for s in sources if s.get("path")}
    paths.discard(Path(command.env.get("OPENCODE_CONFIG_DIR", cwd)).resolve())
    project = cwd.resolve()
    own = sorted(p.relative_to(project).as_posix() for p in paths if p.is_relative_to(project))
    other = sorted(str(p) for p in paths if not p.is_relative_to(project))
    loaded = {"version": version("opencode"), "settings": own + other, "instructions": instructions(cwd)}
    return loaded, [f"settings from {p} were loaded" for p in other]


def parse(events: list[dict], previous: dict | None = None) -> CallResult:
    r = CallResult()
    r.session_id = next((e["sessionID"] for e in events if e.get("sessionID")), None)
    texts = [e["part"] for e in events if e.get("type") == "text"]
    if texts:
        r.text = "".join(p["text"] for p in texts if p.get("messageID") == texts[-1].get("messageID"))
    steps = [e["part"]["tokens"] for e in events if e.get("type") == "step_finish"]
    if steps:
        r.turns = len(steps)
        r.tokens_in = total(s.get("input") for s in steps)
        r.tokens_out = total((s.get("output") or 0) + (s.get("reasoning") or 0) for s in steps)
        r.tokens_cache_read = total((s.get("cache") or {}).get("read") for s in steps)
        r.tokens_cache_write = total((s.get("cache") or {}).get("write") for s in steps)
        first = steps[0]
        r.startup_tokens = (first.get("input") or 0) + sum(v or 0 for v in (first.get("cache") or {}).values())
    err_event = next((e for e in events if e.get("type") == "error"), None)
    if err_event is not None:
        error = err_event.get("error") or {}
        if not isinstance(error, dict):
            error = {"message": str(error)}
        return failed(r, f"{error.get('type', '')}: {error.get('message', '')}", error.get("status"))
    r.ok = bool(texts)
    return r
