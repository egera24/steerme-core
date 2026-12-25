"""Antigravity CLI (`agy`), headless, for read-only work only.

It has no switch that leaves the owner's setup at home, so it gets a home folder of its own (the login is kept by
Windows, not there). Its permission rules cover files, commands and servers but not its browser, subagents, schedules
and workflows, so a gate in that folder sees every tool call first and lets only reading through. Tested 2026-12-12.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from steerme.adapters.base import CallResult, Command, ask, failed, instructions, no_extras, own_folder, total, version

_READ = ("read_file", "view_file", "list_dir", "find_by_name", "grep_search", "search_web", "read_url_content",
         "finish")
_GATE = f"""import json, sys
name = json.load(sys.stdin).get("toolCall", {{}}).get("name")
print(json.dumps({{"decision": "allow"}} if name in {_READ!r} else
                 {{"decision": "deny", "reason": "this call is read-only"}}))
"""
_LIMIT = 30_000  # characters: it takes the prompt only on the command line, which Windows limits


def _own_home() -> Path:
    """Its own home folder, with the gate in place. A broken gate would let everything through, so it is tried."""
    own = own_folder("antigravity")
    config = own / ".gemini" / "config"
    config.mkdir(parents=True, exist_ok=True)
    (config / "gate.py").write_text(_GATE, encoding="utf-8")
    gate = f'"{sys.executable}" -I gate.py'  # hooks run in the folder of hooks.json
    hook = {"type": "command", "command": gate, "timeout": 20}
    (config / "hooks.json").write_text(
        json.dumps({"steerme": {"PreToolUse": [{"matcher": "*", "hooks": [hook]}]}}), encoding="utf-8")
    tried = subprocess.run(gate, shell=True, cwd=config, input='{"toolCall": {"name": "write_file"}}',
                           capture_output=True, text=True)
    if '"deny"' not in tried.stdout:
        raise ValueError("Antigravity's read-only gate does not work, so it was not started")
    return own


def _files(cwd: Path) -> str:
    """It can read a file but has no tool to list them."""
    names = ask(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd).splitlines()
    text = ""
    for count, name in enumerate(names):
        if len(text) + len(name) > 6_000:
            return f"{text}(and {len(names) - count} more)\n"
        text += f"{name}\n"
    return text


def command(persona, access: str, prompt: str, session: str | None, cwd: Path,
            extras: tuple[Path, ...]) -> Command:
    no_extras("Antigravity", extras)
    if access != "read-only":  # 2026-12-09: forbidding one command (merge, force push) did not stop it
        raise ValueError("Antigravity cannot block merging for one call, so it is used for read-only work only")
    if not session:
        prompt += f"\n\nYou cannot list files or run commands here. The project's files:\n{_files(cwd)}"
    if len(prompt) > _LIMIT:
        raise ValueError("this prompt is too long for Antigravity; put the long part in a file")
    settings = {"permissions": {"deny": ["write_file(*)", "command(*)", "mcp(*)"]}}
    # Not plan mode: that one wrote files (2026-12-09).
    argv = ["agy", "--mode", "accept-edits", "--output-format", "stream-json", "--model", persona.model,
            "--settings", json.dumps(settings)]
    if persona.effort:
        argv += ["--effort", persona.effort]
    if session:
        argv += ["--conversation", session]
    own = str(_own_home())
    return Command([*argv, f"-p={prompt}"], env={"USERPROFILE": own, "HOME": own})


def _servers(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8").strip() if path.exists() else ""  # it makes an empty one itself
    try:
        return list(json.loads(text).get("mcpServers") or {}) if text else []
    except (ValueError, AttributeError):
        return [f"an unreadable {path.name}"]


def setup(events: list[dict], command: Command, cwd: Path, extras: tuple[Path, ...]) -> tuple[dict | None, list[str]]:
    init_event = next((e for e in events if e.get("event") == "init"), None)
    if init_event is None:
        return None, ["Antigravity did not say what it loaded"]
    start = init_event.get("init") if isinstance(init_event.get("init"), dict) else init_event
    gemini = Path(command.env["USERPROFILE"], ".gemini")
    added = [p.name for pattern in ("GEMINI.md", "skills/*", "config/GEMINI.md", "config/skills/*", "config/plugins/*")
             for p in gemini.glob(pattern)] + _servers(gemini / "config" / "mcp_config.json")
    loaded = {"version": version("agy"), "tools": start.get("tools") or [], "added": added,
              "instructions": instructions(cwd)}
    ran = {s.get("tool_name") for e in events if (s := e.get("step_update") or {}).get("state") == "DONE"}
    past = sorted(ran - {None, "", *_READ})
    return loaded, [f"{n} was loaded" for n in added] + [f"{t} ran although this call is read-only" for t in past]


def parse(events: list[dict], previous: dict | None = None) -> CallResult:
    r = CallResult()
    r.session_id = next(
        (cid for e in events
         if (cid := e.get("conversation_id") or (e.get("step_update") or {}).get("conversation_id")
             or (e.get("result") or {}).get("conversation_id"))),
        None,
    )
    # Per step: the totals in the final result add up every call of the conversation.
    steps = [u for e in events if e.get("event") == "step_update" if (u := e["step_update"].get("usage"))]
    if steps:
        r.turns = len(steps)
        r.tokens_in = total(s.get("input_tokens") for s in steps)
        r.tokens_out = total(s.get("output_tokens") for s in steps)
        r.tokens_cache_read = total(s.get("cache_read_tokens") for s in steps)
        r.startup_tokens = (steps[0].get("input_tokens") or 0) + (steps[0].get("cache_read_tokens") or 0)
    end = next((e["result"] for e in reversed(events) if e.get("event") == "result"), None)
    if end is None:
        return r
    r.text = end.get("response") or ""
    r.session_id = end.get("conversation_id") or r.session_id
    if end.get("status") != "SUCCESS":
        return failed(r, str(end.get("error", "")))
    r.ok = True
    return r
