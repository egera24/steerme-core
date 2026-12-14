"""Knowledge-base recall: one search of the owner's notes per change, through the `ai-memory` command line.

The runner does the search itself (phase 3, question 7), so it works for every tool, also the read-only OpenCode agents
that have no knowledge-base tool. The hits go to the Prompt Factory, which picks the useful ones in its own call. A
search never stops a change: no program, no hits, an error, a time-out or an unreadable answer give an empty result and
a log line. The words searched for are never stored or logged (they come from the owner's form); only counts and the
paths of the notes found are.
"""

from __future__ import annotations

import json
import re
import shutil
import sqlite3
import time
from dataclasses import dataclass, replace
from typing import Any

from steerme import initial_prompt, log, proc, settings, store

SNIPPET_MAX = 600  # characters kept of one hit's snippet
QUERY_MAX = 400  # characters of the words searched for
LIMIT = 10
TIMEOUT = 60  # seconds; `ai-memory search` takes 1-2 s, the first one of a day a little longer
OUTCOMES = ("ok", "none", "unavailable", "failed", "timeout")
# The form's heading is "# Bug: <title>"; the type word does not belong in a search.
_TYPE_WORDS = re.compile(r"(feature|bug|design gap|maintenance|not sure yet):\s*", re.IGNORECASE)
_LEFT_OUT = {"priority", "advanced", "out of scope / don't touch", "links, screenshots, logs"}


@dataclass(frozen=True)
class Hit:
    """One note found. The snippet is data from the knowledge base, never an instruction."""
    path: str
    title: str
    heading: str
    snippet: str
    type: str
    updated: str
    valid_until: str
    outdated: bool
    weak: bool
    match: str


@dataclass(frozen=True)
class Recall:
    outcome: str
    hits: tuple[Hit, ...] = ()
    seconds: float = 0.0
    degraded: str | None = None
    why: str = ""  # for a failure: what went wrong, in SteerMe's own words (never the program's text)


def program() -> list[str] | None:
    """The `ai-memory` program: the setting `ai_memory_command`, else the one on the PATH, else none."""
    chosen = settings.get("ai_memory_command") or shutil.which("ai-memory")
    return [chosen] if chosen else None


def query_for(form: str) -> str:
    """What to search for: the title and the owner's story, without the housekeeping fields, cut at a word."""
    title, fields = initial_prompt.parse(form)
    title = _TYPE_WORDS.sub("", title)
    words = " ".join([title, *(answer for name, answer in fields if name.lower() not in _LEFT_OUT)]).split()
    query = " ".join(words)
    if len(query) > QUERY_MAX:
        query = query[:QUERY_MAX].rsplit(" ", 1)[0]
    return query


def recall(db: sqlite3.Connection, change_id: str, query: str, *, project: str | None = None, limit: int = LIMIT,
           timeout: float = TIMEOUT, command: list[str] | None = None) -> Recall:
    """Search once, record it in `recalls` and the log, and return what was found. Never raises for a search problem."""
    started = time.monotonic()
    found = _search(query, project, limit, timeout, command if command is not None else program())
    found = replace(found, seconds=round(time.monotonic() - started, 2))
    store.record_recall(db, change_id, seconds=found.seconds, outcome=found.outcome,
                        paths=[hit.path for hit in found.hits], degraded=found.degraded)
    _log(change_id, found)
    return found


def _search(query: str, project: str | None, limit: int, timeout: float, program: list[str] | None) -> Recall:
    if program is None:
        return Recall("unavailable", why="the ai-memory program was not found")
    argv = [*program, "search", "--json", "--limit", str(limit)]
    if project:
        argv += ["--project", project]
    store.home().mkdir(parents=True, exist_ok=True)
    try:
        done = proc.run([*argv, "--", *query.split()], cwd=store.home(), timeout=timeout,
                        env={"PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"})
    except OSError:
        return Recall("unavailable", why="the ai-memory program could not be started")
    if done.timed_out:
        return Recall("timeout", why=f"stopped after {timeout:g} s")
    if done.code != 0:
        # Its error text is not kept: it may quote the search.
        return Recall("failed", why=f"the program reported an error (exit {done.code})")
    try:
        return _read(done.stdout, limit)
    except (ValueError, KeyError, TypeError):
        return Recall("failed", why="its answer is not readable (did the format change?)")


def _read(text: str, limit: int) -> Recall:
    """The `--json` answer. Anything that is not the known shape is an error, never a guess."""
    answer: Any = json.loads(text)
    if not isinstance(answer, dict) or not isinstance(answer["hits"], list):
        raise ValueError("unknown shape")
    hits = tuple(_hit(raw) for raw in answer["hits"][:limit])
    degraded = answer.get("degraded")
    degraded = None if not degraded else str(degraded)[:200]
    return Recall("ok" if hits else "none", hits, degraded=degraded)


def _hit(raw: dict) -> Hit:
    if not isinstance(raw, dict) or not isinstance(raw["path"], str) or not raw["path"]:
        raise ValueError("a hit without a path")
    snippet = re.sub(r"\s+", " ", str(raw.get("snippet") or "")).strip()
    return Hit(path=raw["path"], title=str(raw.get("title") or ""), heading=str(raw.get("heading") or ""),
               snippet=snippet[:SNIPPET_MAX], type=str(raw.get("type") or ""), updated=str(raw.get("updated") or ""),
               valid_until=str(raw.get("valid_until") or ""), outdated=bool(raw.get("outdated")),
               weak=bool(raw.get("weak")), match=str(raw.get("match") or ""))


def _log(change_id: str, found: Recall) -> None:
    if found.outcome in ("ok", "none"):
        log.info(f"knowledge-base search: {len(found.hits)} hits in {found.seconds} s", change_id)
        if found.degraded:
            log.warn("knowledge-base search ran degraded (see `ai-memory doctor`)", change_id)
    elif found.outcome == "unavailable":
        log.warn(f"knowledge-base search skipped: {found.why} "
                 "(set it with `steer config ai_memory_command <file>`)", change_id)
    else:
        log.warn(f"knowledge-base search failed: {found.why}", change_id)
