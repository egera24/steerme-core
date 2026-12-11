"""Brainstorming council: one round, the same brief to several models through the RouteMe gateway, in parallel.

Usage: python -I run_council.py <brief.md> <out-dir> <model> [model ...]
The gateway key is read from GW_KEY_OPENCODE and never written anywhere.
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

GATEWAY = "http://127.0.0.1:4001/v1/chat/completions"
TIMEOUT_S = 600
MAX_TOKENS = int(os.environ.get("COUNCIL_MAX_TOKENS", "6000"))  # reasoning models may need more


def ask(model: str, brief: str, out_dir: Path) -> dict:
    # Streamed, so the gateway's 60 s non-stream timeout and slow free queues don't cut the answer off.
    body = json.dumps({"model": model, "max_tokens": MAX_TOKENS, "stream": True,
                       "stream_options": {"include_usage": True},
                       "messages": [{"role": "user", "content": brief}]}).encode()
    req = urllib.request.Request(GATEWAY, data=body, method="POST", headers={
        "Content-Type": "application/json", "Authorization": f"Bearer {os.environ['GW_KEY_OPENCODE']}"})
    start = time.monotonic()
    text, err, usage, finish = "", None, {}, None
    try:
        parts = []
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
            for raw in resp:
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:") or line == "data: [DONE]":
                    continue
                chunk = json.loads(line[5:])
                usage = chunk.get("usage") or usage
                for choice in chunk.get("choices") or []:
                    parts.append((choice.get("delta") or {}).get("content") or "")
                    finish = choice.get("finish_reason") or finish
        text = "".join(parts).strip()
    except urllib.error.HTTPError as e:
        err = f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:400]}"
    except Exception as e:  # noqa: BLE001 - one failed seat must not stop the others
        err = f"{type(e).__name__}: {e}"[:400]
    seconds = round(time.monotonic() - start)
    name = model.replace("/", "__")
    (out_dir / f"{name}.md").write_text(text or f"(no answer)\n\n{err}", encoding="utf-8")
    return {"model": model, "ok": bool(text) and not err, "seconds": seconds, "finish_reason": finish,
            "tokens_in": usage.get("prompt_tokens"), "tokens_out": usage.get("completion_tokens"), "error": err}


def main() -> None:
    brief_path, out_dir, models = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
    out_dir.mkdir(parents=True, exist_ok=True)
    brief = brief_path.read_text(encoding="utf-8")
    with ThreadPoolExecutor(len(models)) as pool:
        results = list(pool.map(lambda m: ask(m, brief, out_dir), models))
    runs = out_dir / "runs.json"  # a retry replaces only the retried seats
    old = [r for r in json.loads(runs.read_text(encoding="utf-8")) if r["model"] not in models] if runs.exists() else []
    runs.write_text(json.dumps(old + results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
