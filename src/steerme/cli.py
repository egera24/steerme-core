"""`steer` — the thin SteerMe runner.

  steer labels                  create the steer:* labels in every configured repo
  steer once <project> <issue>  take one step on one issue (debugging, first runs)
  steer run                     poll every project; work up to `concurrency` issues at once
  steer status                  open steer issues by state, plus run totals from runs.jsonl
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from collections import Counter
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path

from steerme import __version__, config, runlog
from steerme.loop import LABELS, Runner

KIT = Path(__file__).resolve().parents[2]


def _config(args: argparse.Namespace) -> config.Config:
    path = Path(args.config or os.environ.get("STEER_CONFIG") or KIT / "steer.config.yaml")
    if not path.exists():
        sys.exit(f"no config at {path}; copy steer.config.example.yaml and edit it")
    return config.load(path)


def _project(cfg: config.Config, name: str) -> config.Project:
    for p in cfg.projects:
        if p.name == name:
            return p
    sys.exit(f"unknown project {name!r}; known: {', '.join(p.name for p in cfg.projects)}")


def cmd_labels(args: argparse.Namespace) -> None:
    cfg = _config(args)
    runner = Runner(cfg)
    for p in cfg.projects:
        runner.gh.ensure_labels(p.repo, LABELS)
        print(f"{p.repo}: labels ready")


def cmd_once(args: argparse.Namespace) -> None:
    cfg = _config(args)
    print(Runner(cfg).step(_project(cfg, args.project), args.issue))


def cmd_run(args: argparse.Namespace) -> None:
    cfg = _config(args)
    runner = Runner(cfg)
    busy: dict[tuple[str, int], Future] = {}
    print(f"steer run: {len(cfg.projects)} project(s), concurrency {cfg.concurrency}; Ctrl+C stops")
    with ThreadPoolExecutor(max_workers=cfg.concurrency) as pool:
        while True:
            for key, fut in list(busy.items()):
                if fut.done():
                    del busy[key]
                    if exc := fut.exception():
                        print(f"{key[0]}#{key[1]}: error: {exc}", file=sys.stderr)
                    else:
                        print(f"{key[0]}#{key[1]}: now {fut.result()}")
            for p in cfg.projects:
                try:
                    issues = runner.gh.open_steer_issues(p.repo)
                except RuntimeError as exc:
                    print(f"{p.repo}: {exc}", file=sys.stderr)
                    continue
                for number, state in issues:
                    if state in ("steer:done",) or (p.name, number) in busy:
                        continue
                    if len(busy) >= cfg.concurrency:
                        break
                    busy[(p.name, number)] = pool.submit(runner.step, p, number)
            if args.single:
                for fut in busy.values():
                    fut.result()
                return
            time.sleep(cfg.poll_seconds)


def cmd_status(args: argparse.Namespace) -> None:
    cfg = _config(args)
    runner_gh = Runner(cfg).gh
    for p in cfg.projects:
        states = Counter(s for _, s in runner_gh.open_steer_issues(p.repo))
        print(f"{p.repo}: " + (", ".join(f"{s.removeprefix('steer:')} {n}"
                                         for s, n in sorted(states.items())) or "no steer issues"))
    rows = runlog.read(cfg.runs_log)
    runs = [r for r in rows if "role" in r]
    cost = sum(r.get("cost_usd") or 0 for r in runs)
    parked = sum(1 for r in rows if r.get("event") == "parked")
    print(f"runs: {len(runs)} agent runs, ${cost:.2f} reported cost, {parked} parks "
          f"(log: {cfg.runs_log})")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="steer", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", action="version", version=__version__)
    ap.add_argument("--config", help="path to steer.config.yaml (default: $STEER_CONFIG or kit)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("labels").set_defaults(fn=cmd_labels)
    once = sub.add_parser("once")
    once.add_argument("project")
    once.add_argument("issue", type=int)
    once.set_defaults(fn=cmd_once)
    run = sub.add_parser("run")
    run.add_argument("--single", action="store_true", help="one poll pass, then exit")
    run.set_defaults(fn=cmd_run)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    args = ap.parse_args(argv)
    args.fn(args)


app = main  # entry point name kept from pyproject

if __name__ == "__main__":
    main()
