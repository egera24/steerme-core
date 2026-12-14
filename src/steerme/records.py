"""The full record of every call: the prompt, then what the tool sent, as it sent it, then its error output.

One compressed file per call in `~/.steer/records/<change>/`. Secrets are masked before anything is written. A line
without one stays exactly as it came. The tools' own session files are not SteerMe's and are not masked.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import os
import sqlite3
from collections import Counter
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

from steerme import keys, log, secrets, store
from steerme.adapters import CallResult


def save(db: sqlite3.Connection, change_id: str, call_id: int, prompt: str, result: CallResult) -> list[str]:
    """Returns what the owner should hear. A record that cannot be saved stops nothing."""
    try:
        text, found, key_id = _clean(prompt, result.raw, result.stderr)
        data = gzip.compress(text.encode("utf-8"), mtime=0)
        name = f"{change_id}/{call_id}.jsonl.gz"
        path = _folder() / name
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".part")
        part.write_bytes(data)
        os.replace(part, path)  # so a file with the right name is always whole
        store.save_record(db, call_id, name, hashlib.sha256(data).hexdigest(), found, key_id)
    except (OSError, sqlite3.Error) as exc:
        problem = f"the record of call {call_id} could not be saved: {exc}"
        log.error(problem, change=change_id)
        return [problem]
    heard = [f"a secret was masked in the record of call {call_id}: {kind} #{mark}, {times} times"
             for (kind, mark), times in found.items()]
    for text in heard:
        log.warn(text, change=change_id)
    return heard


def read(db: sqlite3.Connection, call_id: int) -> str:
    row = db.execute("SELECT record, record_sha FROM calls WHERE id = ?", (call_id,)).fetchone()
    if row is None or row["record"] is None:
        raise ValueError(f"call {call_id} has no record")
    path = _folder() / row["record"]
    if not path.is_file():
        raise ValueError(f"the record of call {call_id} is missing: {path}")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != row["record_sha"]:
        raise ValueError(f"the record of call {call_id} is damaged: {path}")
    return gzip.decompress(data).decode("utf-8")


@dataclass
class Seen:
    masked: list[sqlite3.Row]  # calls whose record had it, masked
    unmasked: list[str]  # files that hold it as it is
    unreadable: list[str]
    records: int  # how many were searched
    other_key: int  # findings made with another fingerprint key, which cannot be compared


def look_for(db: sqlite3.Connection, value: str) -> Seen:
    """Where a suspected key was seen. Stores nothing."""
    value, key = value.strip(), keys.read("fingerprint")
    marks = (secrets.fingerprint(value, key), _key_id(key)) if key else ("", "")
    seen = Seen(store.findings(db, *marks), [], [], 0, store.other_findings(db, marks[1]))
    forms = {value, json.dumps(value)[1:-1], json.dumps(value, ensure_ascii=False)[1:-1]}
    for row in db.execute("SELECT id, record FROM calls WHERE record IS NOT NULL ORDER BY id").fetchall():
        try:
            text = read(db, row["id"])
        except ValueError as exc:
            seen.unreadable.append(str(exc))
            continue
        seen.records += 1
        if any(form in text for form in forms):
            seen.unmasked.append(str(_folder() / row["record"]))
    quoted = value.replace("'", "''")  # as SQL writes it; titles and notes are the owner's own text
    if any(quoted in line for line in db.iterdump()):
        seen.unmasked.append(str(store.home() / "steer.db"))
    seen.unmasked += [str(p) for p in log.files() if value in p.read_text(encoding="utf-8", errors="replace")]
    return seen


def _folder() -> Path:
    return store.home() / "records"


def _key_id(key: bytes) -> str:
    return secrets.fingerprint("which key this is", key)


@dataclass
class _Part:
    text: str  # as it came
    data: object = None  # what it says, when it is JSON


def _clean(prompt: str, raw: str, stderr: str) -> tuple[str, dict[tuple[str, str], int], str]:
    """The record's text, the findings (kind, fingerprint) -> how often, and which key made the fingerprints."""
    parts = [_own({"steerme": "prompt", "text": prompt}), *_parts(raw), _own({"steerme": "end", "stderr": stderr})]
    streams = _streams(parts)
    known, found = secrets.from_environment(), {}
    for text in (*(t for part in parts for t in _texts(part)), *("".join(d[f] for d, f in s) for s in streams)):
        for value, kind in secrets.find(text, known).items():
            found.setdefault(value, kind)
    if not found:
        return "".join(part.text for part in parts), {}, ""
    key = keys.get_or_make("fingerprint")  # only now: most records need none
    marks = {value: (kind, secrets.fingerprint(value, key)) for value, kind in found.items()}
    markers, times = {value: secrets.marker(*mark) for value, mark in marks.items()}, Counter()

    def hide(text: str) -> str:
        text, values = secrets.replace(text, markers)
        times.update(marks[value] for value in values)
        return text

    for stream in streams:
        whole = "".join(data[name] for data, name in stream)
        if any(value in whole for value in markers):  # perhaps cut in two, so the first piece gets all of it
            for data, name in stream:
                data[name], whole = hide(whole) if whole else "", ""
    lines = []
    for part in parts:
        if part.data is None:
            lines.append(hide(part.text))
            continue
        data = _map(part.data, hide)
        lines.append(part.text if data == json.loads(part.text) else _own(data).text)
    return "".join(lines), dict(times), _key_id(key)


def _own(data: object) -> _Part:
    return _Part(json.dumps(data, ensure_ascii=False) + "\n", data)


def _parts(raw: str) -> Iterator[_Part]:
    """One part per JSON line; other lines in a row stay together, because a private key has several."""
    other = ""
    for line in raw.split("\n") if raw else []:
        try:
            data = json.loads(line)
        except ValueError:
            data = None
        if not isinstance(data, dict | list):
            other += line + "\n"
            continue
        if other:
            yield _Part(other)
            other = ""
        yield _Part(line + "\n", data)
    if other := (other[:-1] if raw.endswith("\n") else other):  # the last split is the empty rest after it
        yield _Part(other)


def _texts(part: _Part) -> Iterator[str]:
    def walk(data: object) -> Iterator[str]:
        if isinstance(data, str):
            yield data
        elif isinstance(data, list):
            for item in data:
                yield from walk(item)
        elif isinstance(data, dict):
            for name, item in data.items():
                yield from walk(item)
                if isinstance(item, str) and secrets.NAMED.search(name):
                    yield f'{name}="{item}"'  # the name gives it away

    return iter([part.text]) if part.data is None else walk(part.data)


def _streams(parts: list[_Part]) -> list[list[tuple[dict, str]]]:
    """Text that Antigravity sends in pieces: for each step and field, the pieces in order."""
    found: dict[tuple, list[tuple[dict, str]]] = {}
    for part in parts:
        step = part.data.get("step_update") if isinstance(part.data, dict) else None
        for name in step if isinstance(step, dict) else ():
            if name.endswith("_delta") and isinstance(step[name], str):
                found.setdefault((step.get("step_index"), name), []).append((step, name))
    return list(found.values())


def _map(data: object, change: Callable[[str], str]) -> object:
    if isinstance(data, str):
        return change(data)
    if isinstance(data, list):
        return [_map(item, change) for item in data]
    if isinstance(data, dict):
        return {change(name): _map(item, change) for name, item in data.items()}
    return data
