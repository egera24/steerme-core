"""`steer`: SteerMe is being rebuilt phase by phase (see docs/roadmap/). These commands work on the local store."""

from __future__ import annotations

import argparse
import hashlib
import os
import sqlite3
import sys
import uuid
from pathlib import Path

from steerme import __version__, harness, lock, store
from steerme.config import Config
from steerme.worktree import git

CALL_ROLE = "reviewer"  # `steer call` only asks questions, so it borrows the cheaper read-only role


def _table(headers: list[str], rows: list[list[object]]) -> None:
    cells = [headers] + [["-" if v is None else f"{v:.1f}" if isinstance(v, float) else str(v) for v in r]
                         for r in rows]
    widths = [max(len(row[i]) for row in cells) for i in range(len(headers))]
    for row in cells:
        print("  ".join(cell.ljust(width) for cell, width in zip(row, widths, strict=True)).rstrip())


def _project_add(db: sqlite3.Connection, args: argparse.Namespace) -> None:
    folder = Path(args.folder).resolve()
    if not folder.is_dir():
        raise ValueError(f"no such folder: {folder}")
    key = store.add_project(db, args.key, args.name, folder)
    print(f"added project {key} ({args.name})")


def _change_add(db: sqlite3.Connection, args: argparse.Namespace) -> None:
    print(f"added {store.add_change(db, args.key, args.title, type=args.type)}")


def _change_set(db: sqlite3.Connection, args: argparse.Namespace) -> None:
    change_id = store.get_change(db, args.id)["id"]
    with lock.change_lock(change_id):
        store.set_state(db, change_id, stage=args.stage, status=args.status, outcome=args.outcome,
                        kind=args.kind, note=args.note)
        now = store.get_change(db, change_id)
    print(" · ".join(v for v in (change_id, now["stage"], now["status"], now["outcome"]) if v))


def _fingerprint(path: Path) -> str:
    if path.is_symlink():
        return f"link to {os.readlink(path)}"
    if path.is_dir():
        return "folder"
    try:
        with path.open("rb") as handle:
            return hashlib.file_digest(handle, "sha256").hexdigest()
    except OSError:  # held open by another program
        info = path.lstat()
        return f"unreadable, {info.st_size} bytes, {info.st_mtime_ns}"


def _snapshot(folder: Path) -> tuple[str, str, dict[Path, str]]:
    """What a read-only agent must leave alone: the content of every file, ignored ones and git's own included."""
    state = (git(folder, "status", "--porcelain"), git(folder, "rev-parse", "HEAD", check=False))
    # git keeps its settings outside the folder when the folder is a worktree
    git_dir, index = ((folder / git(folder, "rev-parse", *what).strip()).resolve()
                      for what in (["--git-common-dir"], ["--git-path", "index"]))
    files = {}
    for top in (folder.resolve(), git_dir):
        for root, dirs, names in os.walk(top):
            for path in (Path(root, name) for name in dirs + names):
                if path != index:  # `git status` rewrites the index itself; `state` covers what it holds
                    files[path] = _fingerprint(path)
    return (*state, files)


def _call(db: sqlite3.Connection, args: argparse.Namespace) -> None:
    change_id = store.get_change(db, args.id)["id"]
    with lock.change_lock(change_id):
        change = store.get_change(db, change_id)
        if change["status"] == "closed":
            raise ValueError(f"{change_id} is closed")
        folder = Path(store.get_project(db, change["project"])["path"])
        role = harness.load_roles(Config.kit / "roles.yaml")[CALL_ROLE]
        prompt = harness.render(Config.kit / "prompts", "ask", question=args.question)
        before, started_at = _snapshot(folder), store.now()
        result = harness.run(role, prompt, folder)
        changed = _snapshot(folder) != before
        asked_for = role.cmd[role.cmd.index("--model") + 1] if "--model" in role.cmd else None
        store.record_call(
            db, change_id, stage=change["stage"], persona=role.name, provider=role.vendor,
            model=result.model or asked_for, role="read-only", run_id=uuid.uuid4().hex,
            session_id=result.session_id, started_at=started_at, seconds=result.seconds, turns=result.turns,
            tokens_in=result.tokens_in, tokens_out=result.tokens_out,
            tokens_cache_read=result.tokens_cache_read, tokens_cache_write=result.tokens_cache_write,
            outcome="timeout" if result.timed_out else "ok" if result.ok and not changed else "failed",
            prompt_sha=hashlib.sha256(prompt.encode()).hexdigest(), cost_usd=result.cost_usd,
        )
    if changed:
        raise RuntimeError(f"the agent changed the project folder, which a question must not do; check {folder}")
    if not result.ok:
        raise RuntimeError(f"the call failed: {result.text.strip()}")
    print(result.text.strip())


def _changes(db: sqlite3.Connection, args: argparse.Namespace) -> None:
    _table(["change", "stage", "status", "outcome", "title"],
           [[c["id"], c["stage"], c["status"], c["outcome"], c["title"]]
            for c in store.list_changes(db, args.project)])


def _stats(db: sqlite3.Connection, args: argparse.Namespace) -> None:
    columns = ["calls", "seconds", "turns", "tokens_in", "tokens_out", "cache_read", "cache_write"]
    rows = store.stats(db, by=args.by, project=args.project, change=args.change)
    _table([args.by, *columns], [[r["key"], *(r[c] for c in columns)] for r in rows])
    print()
    _table(["human intervention", "count", "wait_seconds"],
           [list(r) for r in store.intervention_stats(db, project=args.project, change=args.change)])


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="steer", description=__doc__)
    ap.add_argument("--version", action="version", version=__version__)
    commands = ap.add_subparsers(title="commands", metavar="")

    project = commands.add_parser("project", help="add a project").add_subparsers(required=True)
    p = project.add_parser("add")
    p.add_argument("key", help="short unique key used in change ids, e.g. LAB")
    p.add_argument("name")
    p.add_argument("folder", help="the project's local clone")
    p.set_defaults(run=_project_add)

    change = commands.add_parser("change", help="add or move a change").add_subparsers(required=True)
    p = change.add_parser("add")
    p.add_argument("key")
    p.add_argument("title")
    p.add_argument("--type", choices=store.TYPES)
    p.set_defaults(run=_change_add)
    p = change.add_parser("set")
    p.add_argument("id")
    p.add_argument("--stage", choices=store.STAGES)
    p.add_argument("--status", choices=store.STATUSES)
    p.add_argument("--outcome", choices=store.OUTCOMES, help="closes the change")
    p.add_argument("--kind", choices=store.KINDS, help="what you did, when leaving a checkpoint or a park")
    p.add_argument("--note")
    p.set_defaults(run=_change_set)

    p = commands.add_parser("call", help="ask one agent a question about a change's project")
    p.add_argument("id")
    p.add_argument("question")
    p.set_defaults(run=_call)

    p = commands.add_parser("changes", help="list changes")
    p.add_argument("--project")
    p.set_defaults(run=_changes)

    p = commands.add_parser("stats", help="calls, tokens and human interventions")
    p.add_argument("--project")
    p.add_argument("--change")
    p.add_argument("--by", choices=tuple(store.GROUPINGS), default="stage")
    p.set_defaults(run=_stats)
    return ap


def main(argv: list[str] | None = None) -> None:
    ap = _parser()
    args = ap.parse_args(argv)
    if not hasattr(args, "run"):
        ap.print_help()
        return
    sys.stdout.reconfigure(errors="replace")  # an answer may hold characters the Windows console lacks
    try:
        db = store.connect()
        try:
            args.run(db, args)
        finally:
            db.close()
    except (ValueError, RuntimeError, sqlite3.Error) as exc:
        raise SystemExit(f"error: {exc}") from exc
