"""`steer`: SteerMe is being rebuilt phase by phase (see docs/roadmap/). These commands work on the local store."""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
import uuid
from pathlib import Path

from steerme import __version__, config, lock, personas, prompting, runner, store, watch
from steerme.config import Config

CALL_PERSONA = "fast-cheap"  # for `steer call` on a stage that has no persona of its own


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


def _call(db: sqlite3.Connection, args: argparse.Namespace) -> None:
    change_id = store.get_change(db, args.id)["id"]
    with lock.change_lock(change_id):
        change = store.get_change(db, change_id)
        if change["status"] == "closed":
            raise ValueError(f"{change_id} is closed")
        row = store.get_project(db, change["project"])
        folder = Path(row["path"])
        project = config.load_project(row["name"], "", folder)
        team = personas.load(Config.kit / "personas")
        session, previous = None, None
        if args.follow_up:
            earlier = store.last_session(db, change_id)
            persona = team.get(earlier["persona"])
            if args.persona and args.persona != persona.name:
                raise ValueError(f"a follow-up stays with the same persona, '{persona.name}'")
            if (persona.provider, str(folder)) != (earlier["provider"], earlier["folder"]):
                raise ValueError("the persona or the folder changed since; ask without --follow-up")
            session, previous = earlier["session_id"], json.loads(earlier["totals"] or "null")
        else:
            has_default = change["stage"] in {**team.stages, **project.personas}
            persona = team.pick(change["stage"], project.personas,
                                args.persona or (None if has_default else CALL_PERSONA))
        prompt = prompting.render(Config.kit / "prompts", "ask", "read-only", icons=project.ui_icons,
                                  question=args.question)
        before, main = watch.snapshot(folder), watch.remote_head(folder, project.base)
        done = runner.call(team, persona, "read-only", prompt, folder, session=session, previous=previous)
        changed = watch.snapshot(folder) != before
        moved = watch.remote_head(folder, project.base) != main
        run_id = uuid.uuid4().hex
        for number, attempt in enumerate(done.attempts):
            result, who = attempt.result, attempt.persona
            ok = result.ok and not changed
            store.record_call(
                db, change_id, stage=change["stage"], persona=who.name, provider=who.provider,
                model=result.model or who.model, effort=None if result.effort_ignored else who.effort,
                role="read-only", run_id=run_id, session_id=result.session_id, started_at=attempt.started_at,
                seconds=result.seconds, ttft_ms=result.ttft_ms, turns=result.turns, tokens_in=result.tokens_in,
                tokens_out=result.tokens_out, tokens_cache_read=result.tokens_cache_read,
                tokens_cache_write=result.tokens_cache_write, startup_tokens=result.startup_tokens,
                outcome="ok" if ok else result.error if result.error in ("timeout", "quota") else "failed",
                error=result.error, error_status=result.status,
                fallback_from=persona.name if number else None,
                prompt_sha=hashlib.sha256(prompt.encode()).hexdigest(), cost_usd=result.cost_usd,
            )
        last = done.attempts[-1]
        if last.result.session_id and (last.result.ok or last.result.error == "timeout"):
            store.save_session(db, last.result.session_id, change_id, persona=last.persona.name,
                               provider=last.persona.provider, role="read-only", folder=folder,
                               totals=last.result.totals)
    for warning in done.warnings:
        print(f"warning: {warning}", file=sys.stderr)
    if changed:
        raise RuntimeError(f"the agent changed the project folder, which a question must not do; check {folder}")
    if moved:
        raise RuntimeError(f"'{project.base}' on the remote moved while the agent was working; check who moved it")
    if done.park:
        raise RuntimeError(f"this needs you: {done.park}\n{done.result.message.strip()}")
    if not done.result.ok:
        raise RuntimeError(f"the call failed ({done.result.error}): {done.result.message.strip()}")
    print(done.result.text.strip())


def _changes(db: sqlite3.Connection, args: argparse.Namespace) -> None:
    _table(["change", "stage", "status", "outcome", "title"],
           [[c["id"], c["stage"], c["status"], c["outcome"], c["title"]]
            for c in store.list_changes(db, args.project)])


def _stats(db: sqlite3.Connection, args: argparse.Namespace) -> None:
    columns = ["calls", "seconds", "turns", "tokens_in", "tokens_out", "cache_read", "cache_write", "startup"]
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
    p.add_argument("--persona", help="who answers (a file name in personas/)")
    p.add_argument("--follow-up", action="store_true", help="continue the change's last session")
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
