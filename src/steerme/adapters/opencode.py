"""OpenCode, headless. Its permission rules go in through the environment, which beats the project's own file."""

from __future__ import annotations

import json

from steerme.adapters.base import FORBIDDEN, KNOWLEDGE, CallResult, Command, failed, total

_READ = ("read", "glob", "grep", "webfetch", "websearch", *(f"routeme-hub_{tool}" for tool in KNOWLEDGE))


def _rule(action: str, effect: str, resource: str = "*") -> dict:
    return {"action": action, "resource": resource, "effect": effect}


def command(persona, access: str, prompt: str, session: str | None) -> Command:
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
    return Command(argv, prompt, {"OPENCODE_CONFIG_CONTENT": json.dumps({"permissions": rules})})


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
        r.startup_tokens = first.get("input", 0) + sum((first.get("cache") or {}).values())
    if error := next((e.get("error") or {} for e in events if e.get("type") == "error"), None):
        return failed(r, f"{error.get('type', '')}: {error.get('message', '')}", error.get("status"))
    r.ok = bool(texts)
    return r
