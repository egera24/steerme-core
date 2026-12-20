"""Six research lanes: the research-lanes skill's two (gemini-neon, deepseek) plus opus, sonnet, hy4, codex.

Usage: python -I run_six_lanes.py <brief.md> <out-dir> [lane ...]
Every lane runs in its own empty temp folder, research only, web allowed, no writing tools, no MCP servers.
The Claude and Codex lanes run without the owner's user settings, hooks, skills and MCP servers, so the
lanes don't inherit the very setup the research is about.
"""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

_SKILL = Path("C:/Users/egera/.claude/skills/research-lanes/run_lanes.py")
_spec = importlib.util.spec_from_file_location("run_lanes", _SKILL)
rl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rl)

_CLAUDE_READ = "WebSearch,WebFetch,Read,Glob,Grep"


def _claude(model: str, label: str) -> dict:
    return {
        "argv": ["claude", "-p", "--model", model, "--effort", "high", "--output-format", "stream-json", "--verbose",
                 "--setting-sources", "project,local", "--strict-mcp-config", "--disable-slash-commands",
                 "--tools", _CLAUDE_READ, "--allowedTools", _CLAUDE_READ],
        "stdin": True, "env": {}, "label": label, "parse": "claude",
    }


LANES = {
    "deepseek": {**rl.LANES["deepseek"], "parse": "opencode"},
    "gemini-neon": {**rl.LANES["gemini-neon"], "parse": "agy"},
    "hy4": {
        "argv": ["opencode", "run", "--standalone", "--archived", "--format", "json",
                 "--model", "routeme-opencode/opencode/hy4-flash#medium"],
        "stdin": True, "env": rl.LANES["deepseek"]["env"],
        "label": "Hy4 Flash (medium), OpenCode via RouteMe", "parse": "opencode",
    },
    "opus": _claude("opus", "Claude Opus 5.5 (high), Claude Code, no user setup"),
    "sonnet": _claude("sonnet", "Claude Sonnet 5.5 (high), Claude Code, no user setup"),
    "codex": {
        "argv": ["codex", "exec", "--json", "-m", "gpt-6-luna", "--ignore-user-config", "--skip-git-repo-check",
                 "-s", "read-only", "-c", 'model_reasoning_effort="high"', "-c", 'web_search="live"',
                 "-c", 'approvals_reviewer="user"', "-"],
        "stdin": True, "env": {}, "label": "GPT-6 Luna (high), Codex CLI, no user config", "parse": "codex",
    },
}


def _parse_claude(events: list[dict]) -> dict:
    end = next((e for e in reversed(events) if e.get("type") == "result"), {}) or {}
    u = end.get("usage") or {}
    return {
        "text": end.get("result") or "",
        "tokens_in": (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0)
        + (u.get("cache_creation_input_tokens") or 0),
        "tokens_out": u.get("output_tokens") or 0,
        "error": str(end.get("result") or "no result event") if (end.get("is_error") or not end) else None,
    }


def _parse_codex(events: list[dict]) -> dict:
    msgs = [e["item"]["text"] for e in events
            if e.get("type") == "item.completed" and e.get("item", {}).get("type") == "agent_message"]
    usage = next((e["usage"] for e in reversed(events) if e.get("type") == "turn.completed"), {}) or {}
    err = next(((e.get("error") or e).get("message") for e in events if e.get("type") in ("turn.failed", "error")),
               None)
    return {"text": msgs[-1] if msgs else "", "tokens_in": usage.get("input_tokens") or 0,
            "tokens_out": usage.get("output_tokens") or 0, "error": err}


PARSERS = {"opencode": rl._parse_opencode, "agy": rl._parse_agy, "claude": _parse_claude, "codex": _parse_codex}


def run_lane(name: str, brief: str, out_dir: Path) -> dict:
    lane = LANES[name]
    work = Path(tempfile.mkdtemp(prefix=f"lane-{name}-"))
    argv = list(lane["argv"])
    if not lane["stdin"]:
        if len(brief) > 30_000:
            return {"lane": name, "ok": False, "error": "brief too long for the command line"}
        argv.append(f"-p={brief}")
    exe = shutil.which(argv[0])
    if not exe:
        return {"lane": name, "ok": False, "error": f"{argv[0]} not found"}
    argv[0] = exe
    start = time.monotonic()
    try:
        done = subprocess.run(argv, cwd=work, input=brief if lane["stdin"] else "", capture_output=True,
                              text=True, encoding="utf-8", errors="replace", timeout=rl.TIMEOUT_S,
                              env={**os.environ, **lane["env"]})
        raw, err, code = done.stdout, done.stderr, done.returncode
    except subprocess.TimeoutExpired as e:
        raw = e.stdout.decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
        err, code = "timeout", -1
    seconds = round(time.monotonic() - start)
    parsed = PARSERS[lane["parse"]](rl._events(raw))
    leftovers = [p.name for p in work.rglob("*")]
    shutil.rmtree(work, ignore_errors=True)
    ok = bool(parsed["text"].strip()) and not parsed["error"]
    (out_dir / f"{name}.md").write_text(parsed["text"] or f"(no report)\n\nstderr:\n{err[-2000:]}", encoding="utf-8")
    return {"lane": name, "label": lane["label"], "ok": ok, "seconds": seconds, "exit": code,
            "tokens_in": parsed["tokens_in"], "tokens_out": parsed["tokens_out"],
            "error": parsed["error"] or (None if ok else err[-500:]), "files_left_in_temp_folder": leftovers}


def main() -> None:
    brief_path, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
    names = sys.argv[3:] or list(LANES)
    unknown = [n for n in names if n not in LANES]
    if unknown:
        sys.exit(f"unknown lane(s): {unknown}; known: {list(LANES)}")
    out_dir.mkdir(parents=True, exist_ok=True)
    brief = rl.RESEARCH_ONLY + brief_path.read_text(encoding="utf-8")
    with ThreadPoolExecutor(len(names)) as pool:
        results = list(pool.map(lambda n: run_lane(n, brief, out_dir), names))
    (out_dir / "runs.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
