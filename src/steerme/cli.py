"""`steer`: SteerMe is being rebuilt phase by phase (see docs/roadmap/). These commands work on the local store."""

from __future__ import annotations

import argparse
import getpass
import json
import sqlite3
import sys
import traceback
from datetime import datetime
from pathlib import Path

from steerme import (
    __version__,
    approval,
    backup,
    config,
    engine,
    initial_prompt,
    keys,
    lock,
    log,
    newproject,
    personas,
    prompt_factory,
    prompting,
    records,
    settings,
    store,
)
from steerme import charter as _charter  # noqa: F401  (importing it adds the Charter to the engine's stages)
from steerme.config import Config
from steerme.worktree import Worktree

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
    log.info(f"project {key} added")
    print(f"added project {key} ({args.name})")


def _init(db: sqlite3.Connection, args: argparse.Namespace) -> None:
    started = newproject.start(db, args.name, Path(args.folder) if args.folder else None, args.key)
    print(f"project {args.name} is ready: key {started.key}, folder {started.folder}\n"
          f"private GitHub repo: {started.remote}\n"
          f"Start the first change from that folder: steer new \"title\" --type feature\n"
          f"(the first change asks which language and tools to use)")


def _change_add(db: sqlite3.Connection, args: argparse.Namespace) -> None:
    change_id = store.add_change(db, args.key, args.title, type=args.type)
    log.info("added", change=change_id)
    print(f"added {change_id}")


def _change_set(db: sqlite3.Connection, args: argparse.Namespace) -> None:
    change_id = store.get_change(db, args.id)["id"]
    with lock.change_lock(change_id):
        store.set_state(db, change_id, stage=args.stage, status=args.status, outcome=args.outcome,
                        kind=args.kind, note=args.note)
        now = store.get_change(db, change_id)
    state = [v for v in (now["stage"], now["status"], now["outcome"]) if v]
    (log.warn if now["status"] in store.STOPPED else log.info)(f"now {', '.join(state)}", change=change_id)
    print(" · ".join([change_id, *state]))


def _drop(db: sqlite3.Connection, args: argparse.Namespace) -> None:
    change_id = store.get_change(db, args.id)["id"]
    with lock.change_lock(change_id):
        change = store.get_change(db, change_id)
        if change["status"] == "closed":
            raise ValueError(f"{change_id} is closed; there is nothing to drop")
        if not store.is_early(change["stage"]):
            raise ValueError(f"{change_id} is past the Charter (at {change['stage']}), so it cannot be dropped; "
                             f"cancel it with: steer change set {change_id} --outcome cancelled")
        row = store.get_project(db, change["project"])
        clone = Path(row["path"])
        base = config.load_project(row["name"], "", clone).base
        Worktree(clone, engine.worktree_of(change_id).parent, change_id, base).drop()
        store.set_state(db, change_id, outcome="cancelled", note="dropped")
    log.info("dropped: branch and worktree removed", change=change_id)
    print(f"dropped {change_id}: its branch steer/{change_id} and its worktree are gone, the change is cancelled")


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
            if (persona.tool, str(folder)) != (earlier["tool"], earlier["folder"]):
                raise ValueError("the persona or the folder changed since; ask without --follow-up")
            session, previous = earlier["session_id"], json.loads(earlier["totals"] or "null")
        else:
            has_default = change["stage"] in {**team.stages, **project.personas}
            persona = team.pick(change["stage"], project.personas,
                                args.persona or (None if has_default else CALL_PERSONA))
        prompt = prompting.render(Config.kit / "prompts", "ask", "read-only", icons=project.ui_icons,
                                  question=args.question)
        asked = engine.ask(db, change_id, change["stage"], "read-only", team, persona, prompt, folder, project,
                           session=session, previous=previous)
    for warning in asked.warnings:
        print(f"warning: {warning}", file=sys.stderr)
    done = asked.done
    if asked.problem and not done.park:
        raise RuntimeError(asked.problem)
    if done.park:
        raise RuntimeError(f"this needs you: {done.park}\n{done.result.message.strip()}")
    if not done.result.ok:
        raise RuntimeError(f"the call failed ({done.result.error}): {done.result.message.strip()}")
    print(done.result.text.strip())


def _secret_check(db: sqlite3.Connection, args: argparse.Namespace) -> None:
    # Never as an argument: the terminal would keep it in its history.
    value = (getpass.getpass("Paste the key; it is not shown and not stored: ") if sys.stdin.isatty()
             else sys.stdin.read()).strip()
    if len(value) < 8:
        raise ValueError("give the whole key, at least 8 characters")
    seen = records.look_for(db, value)
    if seen.masked:
        print("Seen, and masked in SteerMe's records:")
        _table(["when", "change", "call", "stage", "persona", "kind", "times"],
               [[f"{datetime.fromisoformat(row['at']).astimezone():%Y-%m-%d %H:%M}", *list(row)[1:]]
                for row in seen.masked])
    for path in seen.unmasked:
        print(f"NOT masked in {path}")
    if seen.masked or seen.unmasked:
        print("\nAn agent has had this key, so replace it first, where you got it. "
              "Then clean up: README, 'If a key leaked'.")
    else:
        print(f"not seen in {seen.records} records, the database and the log")
    for problem in seen.unreadable:
        print(f"could not check: {problem}")
    if seen.other_key:
        print(f"could not compare {seen.other_key} finding(s): they were made with another fingerprint key")


def _config(db: sqlite3.Connection, args: argparse.Namespace) -> None:
    if args.name is None:
        for name, what in settings.NAMES.items():
            print(f"{name} = {settings.get(name) or '(not set)'}\n    {what}")
        return
    if args.name not in settings.NAMES:
        raise ValueError(f"unknown setting '{args.name}'; the settings are: {', '.join(settings.NAMES)}")
    if args.value is None:
        print(settings.get(args.name) or "(not set)")
        return
    folder = Path(args.value).expanduser().resolve()
    if args.name in settings.FILES:
        if not folder.is_file():
            raise ValueError(f"no such file: {folder}")
        settings.put(args.name, str(folder))
        log.info(f"setting {args.name} changed")
        print(f"{args.name} = {folder}")
        return
    if not folder.is_dir():
        if not folder.parent.is_dir():
            raise ValueError(f"no such folder: {folder} (is Google Drive for desktop running?)")
        folder.mkdir()
    settings.put(args.name, str(folder))
    log.info(f"setting {args.name} changed")
    print(f"{args.name} = {folder}")


def _backup_key(db: sqlite3.Connection, args: argparse.Namespace) -> None:
    key, folder = keys.read("backup"), settings.get("backup_folder")
    if key is None and folder and (Path(folder) / backup.DATABASE).exists():
        raise ValueError("this PC has no key, but the Drive folder already holds a copy: a new key would not open it. "
                         "Restore first, which brings the key here: steer backup restore <an empty folder>")
    print(backup.recovery_key(key or keys.get_or_make("backup")))
    print("\nThis is the recovery key of the encrypted copy in Google Drive. Keep it in your password manager.\n"
          "Whoever has it and the Drive folder can read the copy, and without it a new PC cannot open the copy.")


def _backup_restore(db: sqlite3.Connection, args: argparse.Namespace) -> None:
    source = args.source or settings.get("backup_folder")
    if not source:
        raise ValueError("give the Google Drive folder with --from, or set it first: steer config backup_folder")
    key = keys.read("backup")
    if key is None:  # a new PC: Windows has no key, so the owner brings the recovery key
        typed = (getpass.getpass("Paste the recovery key; it is not shown and not stored: ") if sys.stdin.isatty()
                 else sys.stdin.read())
        key = backup.parse_recovery_key(typed)
    count = backup.restore(Path(source), Path(args.into), key)
    if keys.read("backup") is None:  # a new PC keeps the key: later copies open with it
        keys.write("backup", key)
        log.info("backup: the recovery key was saved on this PC")
    log.info(f"backup restored into {args.into}, {count} records")
    print(f"restored steer.db and {count} records into {args.into}\n"
          "To use them, close every SteerMe window and put them into ~/.steer yourself.")


def _go(db: sqlite3.Connection, change_id: str, one_stage: bool = False) -> None:
    """Move the change forward until it needs the owner, and say where it stopped."""
    change = store.get_change(db, change_id)
    folder = engine.worktree_of(change["id"])
    if not folder.is_dir():
        raise ValueError(f"{change['id']} has no worktree yet, at {folder}")
    row = store.get_project(db, change["project"])
    project = config.load_project(row["name"], "", Path(row["path"]))
    team = personas.load(Config.kit / "personas")
    print(engine.run(db, change["id"], folder=folder, project=project, team=team, one_stage=one_stage))


def _run(db: sqlite3.Connection, args: argparse.Namespace) -> None:
    _go(db, args.id, args.one_stage)


def _project_for(db: sqlite3.Connection, key: str | None) -> sqlite3.Row:
    """The project a new change belongs to: the typed key, else the project whose folder the owner is in."""
    if key:
        return store.get_project(db, key)
    here = Path.cwd().resolve()
    inside = [p for p in store.list_projects(db)
              if here == Path(p["path"]).resolve() or Path(p["path"]).resolve() in here.parents]
    if inside:  # a project inside another one: the inner one
        return max(inside, key=lambda p: len(Path(p["path"]).resolve().parts))
    projects = store.list_projects(db)
    if not projects:
        raise ValueError("there is no project yet: steer project add KEY NAME FOLDER")
    listing = "\n".join(f"  {p['key']}  {p['name']}  {p['path']}" for p in projects)
    raise ValueError(f"this folder belongs to no project, so nothing was created. Say which one: "
                     f"steer new KEY \"title\"\n{listing}")


def _ask_type() -> str:
    if not sys.stdin.isatty():
        raise ValueError(f"give --type: {', '.join(store.TYPES)}")
    for number, kind in enumerate(store.TYPES, 1):
        print(f"  {number}. {kind}")
    answer = input("What kind of change? (number or name) ").strip().lower()
    if answer.isdigit() and 1 <= int(answer) <= len(store.TYPES):
        return store.TYPES[int(answer) - 1]
    if answer in store.TYPES:
        return answer
    raise ValueError(f"'{answer}' is not a kind of change; nothing was created")


def _new(db: sqlite3.Connection, args: argparse.Namespace) -> None:
    if len(args.words) > 2:
        raise ValueError("give a project key (optional) and the title; put the title in quotes")
    key, title = [None, *args.words] if len(args.words) == 1 else args.words
    project = _project_for(db, key)
    change_id = initial_prompt.create(db, project, title, args.type or _ask_type())
    log.info("created", change=change_id)
    print(f"{change_id} created in {project['name']}")
    initial_prompt.open_editor(initial_prompt.draft_path(change_id))
    _go(db, change_id)


def _form(db: sqlite3.Connection, args: argparse.Namespace) -> None:
    change = store.get_change(db, args.id)
    change_id = change["id"]
    if change["status"] == "closed":
        raise ValueError(f"{change_id} is closed")
    if change["stage"] != "initial-prompt":
        raise ValueError(f"{change_id} is past the Initial Prompt (at {change['stage']}); "
                         f"to change what was asked, use steer reject")
    path = initial_prompt.draft_path(change_id)
    if not path.is_file():
        raise ValueError(f"the form of {change_id} is not at {path}")
    if args.false_alarm:
        flagged = initial_prompt.accept_false_alarm(change_id)
        print(f"accepted: {', '.join(f'line {n} ({kind})' for n, kind in flagged)} is not a secret")
    else:
        initial_prompt.open_editor(path)
    _go(db, change_id)


def _judge(db: sqlite3.Connection, args: argparse.Namespace) -> None:
    change_id = store.get_change(db, args.id)["id"]
    folder = engine.worktree_of(change_id)
    values = {name: value for name in prompt_factory.SETTABLE if (value := getattr(args, name))}
    if values or args.note:
        print(prompt_factory.set_owner(db, change_id, folder, values, args.note))
        return
    path = folder / ".steer" / change_id / prompt_factory.JSON_FILE
    if not path.is_file():
        raise ValueError(f"{change_id} has no judgement yet (it is at {store.get_change(db, change_id)['stage']})")
    print(prompt_factory.show(json.loads(path.read_text(encoding="utf-8")), change_id))


def _show(db: sqlite3.Connection, args: argparse.Namespace) -> None:
    change_id = store.get_change(db, args.id)["id"]
    print(approval.show(db, change_id, engine.worktree_of(change_id)))


def _approve(db: sqlite3.Connection, args: argparse.Namespace) -> None:
    change_id = store.get_change(db, args.id)["id"]
    print(approval.approve(db, change_id, engine.worktree_of(change_id)))


def _reject(db: sqlite3.Connection, args: argparse.Namespace) -> None:
    change_id = store.get_change(db, args.id)["id"]
    print(approval.reject(db, change_id, engine.worktree_of(change_id), args.note or ""))
    _go(db, change_id)  # the writer edits at once


def _status(db: sqlite3.Connection, args: argparse.Namespace) -> None:
    waiting = store.stopped(db)
    if not waiting:
        print("nothing waits for you")
        return
    now = datetime.now().astimezone()
    minutes = [(now - datetime.fromisoformat(w["asked_at"])).total_seconds() / 60 for w in waiting]
    _table(["change", "stage", "waits for", "since", "why"],
           [[w["id"], w["stage"], w["kind"], f"{m:.0f} min", w["note"]] for w, m in zip(waiting, minutes, strict=True)])


def _log(args: argparse.Namespace) -> None:
    lines = log.read(level=args.level.upper(), change=args.change, last=args.last)
    print("\n".join(lines) or "nothing in the log")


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

    p = commands.add_parser("init", help="start a brand-new project: folder, private GitHub repo, first commit")
    p.add_argument("name", help="the project and repo name, e.g. my-shop")
    p.add_argument("--folder", help="where to make it (default: a folder with the name, here)")
    p.add_argument("--key", help="the short key in change ids (default: the first four letters of the name)")
    p.set_defaults(run=_init)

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

    p = commands.add_parser("new", help="start a change: it opens the form to fill in")
    p.add_argument("words", nargs="+", metavar="[KEY] TITLE",
                   help="the project key (else the folder you are in) and the title")
    p.add_argument("--type", choices=store.TYPES)
    p.set_defaults(run=_new)

    p = commands.add_parser("form", help="open the form of a change that waits for it, and go on")
    p.add_argument("id")
    p.add_argument("--false-alarm", action="store_true", help="what the form flagged as a secret is not one")
    p.set_defaults(run=_form)

    p = commands.add_parser("judge", help="see the Prompt Factory's judgement of a change, or correct it")
    p.add_argument("id")
    for name, allowed in prompt_factory.SETTABLE.items():
        p.add_argument(f"--{name}", choices=allowed, help=f"set the {name} yourself; it wins over the AI's")
    p.add_argument("--note", help="one sentence the Prompt Factory did not understand; it looks again with it")
    p.set_defaults(run=_judge)

    p = commands.add_parser("show", help="the Charter that waits for you, with what to check before you decide")
    p.add_argument("id")
    p.set_defaults(run=_show)

    p = commands.add_parser("approve", help="say yes to the Charter: it is frozen and planning can start")
    p.add_argument("id")
    p.set_defaults(run=_approve)

    p = commands.add_parser("reject", help="say what is wrong with the Charter: it is edited, only where you said")
    p.add_argument("id")
    p.add_argument("note", nargs="?", help="what should change, in your words (required)")
    p.set_defaults(run=_reject)

    p = commands.add_parser("drop", help="remove an early change (up to the Charter): its branch and worktree")
    p.add_argument("id")
    p.set_defaults(run=_drop)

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

    secret = commands.add_parser("secret", help="look for a leaked key").add_subparsers(required=True)
    p = secret.add_parser("check", help="where a key was seen; it asks for the key and stores nothing")
    p.set_defaults(run=_secret_check)

    p = commands.add_parser("run", help="move a change forward until it needs you")
    p.add_argument("id")
    p.add_argument("--one-stage", action="store_true", help="stop after one stage")
    p.set_defaults(run=_run)

    p = commands.add_parser("status", help="what waits for you")
    p.set_defaults(run=_status)

    p = commands.add_parser("config", help="show or set a setting, e.g. the Google Drive folder for the backup")
    p.add_argument("name", nargs="?")
    p.add_argument("value", nargs="?")
    p.set_defaults(run=_config)

    saved = commands.add_parser("backup", help="the encrypted copy in Google Drive").add_subparsers(required=True)
    p = saved.add_parser("key", help="show the recovery key, to keep in your password manager")
    p.set_defaults(run=_backup_key)
    p = saved.add_parser("restore", help="decrypt the Drive copy into an empty folder")
    p.add_argument("into", help="an empty folder")
    p.add_argument("--from", dest="source", help="the Drive folder (default: the one in steer config)")
    p.set_defaults(run=_backup_restore)

    p = commands.add_parser("log", help="what happened, newest last")
    p.add_argument("--level", choices=[v.lower() for v in log.LEVELS], default="info", help="this level and above")
    p.add_argument("--change")
    p.add_argument("--last", type=int, default=50, help="how many entries (50; 0 for all)")
    p.set_defaults(run=_log)
    return ap


def main(argv: list[str] | None = None) -> None:
    ap = _parser()
    args, extra = ap.parse_known_args(argv)
    if extra:
        # argparse cannot take `steer new KEY --type bug "title"`: the words on the far side of an option are left over
        if getattr(args, "run", None) is _new and not any(word.startswith("-") for word in extra):
            args.words += extra
        else:
            ap.error(f"unrecognized arguments: {' '.join(extra)}")
    if not hasattr(args, "run"):
        ap.print_help()
        return
    sys.stdout.reconfigure(errors="replace")  # an answer may hold characters the Windows console lacks
    if args.run is _log:  # needs no database: the log may say why that one does not open
        return _log(args)
    try:
        db = store.connect()
        try:
            if args.run is not _backup_restore:  # a new PC must read the Drive copy before anything can replace it
                for line in backup.run_if_due(db):  # the first command of the day
                    print(f"warning: {line}", file=sys.stderr)
            args.run(db, args)
        finally:
            db.close()
    except (ValueError, RuntimeError, sqlite3.Error) as exc:
        if isinstance(exc, sqlite3.Error):
            log.error(f"database: {exc}")
        raise SystemExit(f"error: {exc}") from exc
    except Exception as exc:  # the message may hold anything, so the log gets the kind and the place only
        place = traceback.extract_tb(exc.__traceback__)[-1]
        log.error(f"crashed: {type(exc).__name__} at {Path(place.filename).name}:{place.lineno}")
        raise
