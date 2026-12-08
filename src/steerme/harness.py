"""Run one role (planner, coder, reviewer) through the headless CLI named in roles.yaml."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from string import Template

import yaml

ROLES = ("planner", "coder", "reviewer")


@dataclass
class Role:
    name: str
    vendor: str
    cmd: list[str]
    input: str = "stdin"  # stdin | file  (file: the prompt path replaces {prompt_file} in cmd)
    parse: str = "text"  # text | claude-json
    timeout_min: float = 30

    @property
    def label(self) -> str:
        return " ".join(self.cmd[:4])


@dataclass
class Result:
    text: str
    ok: bool
    seconds: float
    cost_usd: float | None = None
    timed_out: bool = False
    # Usage, for the CLIs that report it (claude-json today; other providers in phase 2).
    model: str | None = None
    session_id: str | None = None
    turns: int | None = None
    tokens_in: int | None = None
    tokens_out: int | None = None
    tokens_cache_read: int | None = None
    tokens_cache_write: int | None = None


def load_roles(path: Path) -> dict[str, Role]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))["roles"]
    roles = {name: Role(name=name, **raw[name]) for name in ROLES}
    if roles["reviewer"].vendor == roles["coder"].vendor:
        raise ValueError(
            f"roles.yaml: the reviewer must be a different vendor from the coder "
            f"(both are '{roles['coder'].vendor}', RULES.md #2)"
        )
    return roles


def render(prompts: Path, name: str, **values: str) -> str:
    """Prompts use $placeholders (string.Template), so code braces in the text are safe."""
    common = (prompts / "_common.md").read_text(encoding="utf-8")
    body = (prompts / f"{name}.md").read_text(encoding="utf-8")
    return Template(common + "\n\n" + body).safe_substitute(values)


def _claude_usage(data: dict) -> dict:
    usage = data.get("usage") or {}
    models = data.get("modelUsage") or {}  # may also list a small helper model
    return {
        "model": max(models, key=lambda m: models[m].get("outputTokens", 0), default=None),
        "session_id": data.get("session_id"),
        "turns": data.get("num_turns"),
        "tokens_in": usage.get("input_tokens"),
        "tokens_out": usage.get("output_tokens"),
        "tokens_cache_read": usage.get("cache_read_input_tokens"),
        "tokens_cache_write": usage.get("cache_creation_input_tokens"),
    }


def run(role: Role, prompt: str, cwd: Path) -> Result:
    start = time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        prompt_file = Path(tmp) / "prompt.md"
        prompt_file.write_text(prompt, encoding="utf-8")
        cmd = [part.replace("{prompt_file}", str(prompt_file)) for part in role.cmd]
        cmd[0] = shutil.which(cmd[0]) or cmd[0]  # resolves .cmd/.exe shims on Windows
        try:
            out = subprocess.run(
                cmd, cwd=cwd, input=prompt if role.input == "stdin" else None,
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                timeout=role.timeout_min * 60, check=False,
            )
        except subprocess.TimeoutExpired:
            return Result(f"timed out after {role.timeout_min} min", False,
                          time.monotonic() - start, timed_out=True)
        except OSError as exc:
            return Result(f"could not start {cmd[0]}: {exc}", False, time.monotonic() - start)
    seconds = time.monotonic() - start
    text, cost, usage, ok = out.stdout, None, {}, out.returncode == 0
    if role.parse == "claude-json":
        try:
            data = json.loads(out.stdout)
            text, cost = data.get("result", ""), data.get("total_cost_usd")
            usage, ok = _claude_usage(data), ok and not data.get("is_error")
        except json.JSONDecodeError:
            pass
    if out.returncode != 0:
        text = f"{text}\n[exit {out.returncode}] {out.stderr[-2000:]}"
    return Result(text, ok, seconds, cost, **usage)
