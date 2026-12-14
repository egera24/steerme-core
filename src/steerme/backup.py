"""The daily backup of SteerMe's memory (`steer.db`) and the call records.

At the first `steer` command of the day: a whole copy of the database made with SQLite's own backup method (a plain
file copy could catch it half-written) in `~/.steer/backups`, the last 7 kept. Then one encrypted copy of the database
and every record not yet there, in a folder that Google Drive for desktop syncs. SteerMe never talks to Google: it
writes to a local folder. The key is in the Windows Credential Manager; the recovery key is the same key written out
for the owner's password manager. Records are only ever added there, never removed.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import sqlite3
import traceback
from datetime import date, datetime
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from steerme import keys, lock, log, settings, store

KEPT = 7
DATABASE = "steer.db.enc"  # in the Drive folder; the records are under records/ next to it
_MAGIC, _NONCE = b"STEERBK1", 12


def today() -> date:
    return datetime.now().astimezone().date()


def run_if_due(db: sqlite3.Connection, force: bool = False) -> list[str]:
    """What the owner should hear. A backup that fails is an ERROR in the log, and never stops the work."""
    folder = store.home() / "backups"
    try:
        folder.mkdir(parents=True, exist_ok=True)
        handle = (folder / ".lock").open("a")
    except OSError as exc:
        return [_problem(None, f"the backup folder {folder} cannot be used: {exc}")]
    state: dict = {}
    with handle:
        try:
            lock.acquire(handle.fileno())
        except OSError:
            return []  # another window is making it
        try:
            state = _load(folder)
            return _run(db, folder, state, force)
        except Exception as exc:  # the message may hold anything, so the log gets the kind and the place only
            place = traceback.extract_tb(exc.__traceback__)[-1]
            return [_problem(state, f"the backup crashed: {type(exc).__name__} at {Path(place.filename).name}:"
                                    f"{place.lineno}")]
        finally:
            _save(folder, state)


def take(db: sqlite3.Connection, target: Path) -> None:
    """A whole copy of the database, checked, under its final name only when it is good."""
    part = target.with_name(target.name + ".part")
    part.unlink(missing_ok=True)
    try:
        copy = sqlite3.connect(part)
        try:
            db.backup(copy)
            copy.execute("PRAGMA journal_mode = DELETE")  # one file, nothing waiting in a side file
            if (result := copy.execute("PRAGMA integrity_check").fetchone()[0]) != "ok":
                raise sqlite3.DatabaseError(f"the copy is not whole: {result}")
        finally:
            copy.close()
        os.replace(part, target)
    except BaseException:
        part.unlink(missing_ok=True)
        raise


def encrypt(data: bytes, key: bytes, name: str) -> bytes:
    """AES-256-GCM. The name is part of what is signed, so a file moved under another name is refused."""
    nonce = os.urandom(_NONCE)
    return _MAGIC + nonce + AESGCM(key).encrypt(nonce, data, name.encode())


def decrypt(blob: bytes, key: bytes, name: str) -> bytes:
    if not blob.startswith(_MAGIC) or len(blob) < len(_MAGIC) + _NONCE + 16:
        raise ValueError(f"{name} is not a SteerMe backup file")
    nonce, body = blob[len(_MAGIC):len(_MAGIC) + _NONCE], blob[len(_MAGIC) + _NONCE:]
    try:
        return AESGCM(key).decrypt(nonce, body, name.encode())
    except InvalidTag as exc:
        raise ValueError(f"{name}: wrong key, or the file was changed") from exc


def recovery_key(key: bytes) -> str:
    """The key in letters and digits that can be typed from paper."""
    text = base64.b32encode(key).decode().rstrip("=")
    return "-".join(text[i:i + 4] for i in range(0, len(text), 4))


def parse_recovery_key(text: str) -> bytes:
    letters = "".join(c for c in text.upper() if c.isalnum())
    try:
        key = base64.b32decode(letters + "=" * (-len(letters) % 8))
    except ValueError as exc:
        raise ValueError("that is not a recovery key") from exc
    if len(key) != 32:
        raise ValueError("that is not a whole recovery key")
    return key


def restore(source: Path, into: Path, key: bytes) -> int:
    """Decrypt the Drive folder into an empty folder, never over something. Returns how many records came back."""
    if into.exists() and any(into.iterdir()):
        raise ValueError(f"{into} is not empty; give an empty folder, so that nothing is written over")
    if not (source / DATABASE).is_file():
        raise ValueError(f"there is no {DATABASE} in {source}")
    database = decrypt((source / DATABASE).read_bytes(), key, "steer.db")  # a wrong key stops here, before any write
    into.mkdir(parents=True, exist_ok=True)
    (into / "steer.db").write_bytes(database)
    count = 0
    for path in sorted((source / "records").rglob("*.enc")) if (source / "records").is_dir() else []:
        name = path.relative_to(source).as_posix().removesuffix(".enc")
        target = into / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(decrypt(path.read_bytes(), key, name))
        count += 1
    return count


def _run(db: sqlite3.Connection, folder: Path, state: dict, force: bool) -> list[str]:
    day, said = today().isoformat(), []
    target = folder / f"steer-{day}.db"
    going_up = bool(settings.get("backup_folder")) and (force or state.get("offsite") != day)
    if force or going_up or not target.exists():  # what goes up is the database as it is now, not this morning's
        try:
            take(db, target)
            for old in sorted(folder.glob("steer-????-??-??.db"))[:-KEPT]:
                old.unlink()
            log.info(f"backup: copy made, {target.name}")
        except (OSError, sqlite3.Error) as exc:
            return [_problem(state, f"the daily copy of the database failed: {exc}")]
    if force or state.get("offsite") != day:
        said += _off_this_pc(db, target, state, day)
    return said


def _off_this_pc(db: sqlite3.Connection, copy: Path, state: dict, day: str) -> list[str]:
    where = settings.get("backup_folder")
    if where is None:
        if state.get("warned") == day:
            return []
        state["warned"] = day
        text = ("the copy off this PC was skipped: no Google Drive folder is set "
                "(steer config backup_folder <folder>)")
        log.warn(f"backup: {text}")
        return [text]
    out, said = Path(where), []
    try:
        if not out.is_dir():
            if not out.parent.is_dir():
                raise OSError(f"the Google Drive folder {out} is not there, and neither is the folder around it: "
                              "is Google Drive for desktop running?")
            out.mkdir()
        new = keys.read("backup") is None
        if new and (out / DATABASE).exists():  # a new PC: a new key would lock the only copy for good
            return [_problem(state, "the Drive folder already holds a copy made with a key this PC does not have, so "
                                    "nothing was written. Get it back first: steer backup restore <an empty folder> "
                                    "(it asks for the recovery key)")]
        key = keys.get_or_make("backup")
        if new:
            text = ("a key for the copy off this PC was made. Save its recovery key in your password manager "
                    "now: steer backup key. Without the key or the recovery key the copy cannot be opened.")
            log.warn(f"backup: {text}")
            said.append(text)
        _write(out / DATABASE, encrypt(copy.read_bytes(), key, "steer.db"))
        added, problems = _records(db, out, key)
    except (OSError, sqlite3.Error) as exc:
        return [*said, _problem(state, f"the copy off this PC failed: {exc}")]
    said += [_problem(state, text) for text in problems]
    if not problems:
        state["offsite"] = day
        log.info(f"backup: encrypted copy in {out.name}, {added} new records")
    return said


def _records(db: sqlite3.Connection, out: Path, key: bytes) -> tuple[int, list[str]]:
    """Add the records that are not there yet. One that is damaged here is not copied, and is told."""
    added, problems = 0, []
    for row in db.execute("SELECT record, record_sha FROM calls WHERE record IS NOT NULL ORDER BY id").fetchall():
        name = row["record"]
        target = out / "records" / f"{name}.enc"
        if target.exists():  # never read again, so a record that is gone from this PC stays there
            continue
        try:
            data = (store.home() / "records" / name).read_bytes()
        except OSError:
            problems.append(f"the record {name} is missing on this PC and was never copied off it")
            continue
        if hashlib.sha256(data).hexdigest() != row["record_sha"]:
            problems.append(f"the record {name} is damaged and was not copied")
            continue
        _write(target, encrypt(data, key, f"records/{name}"))
        added += 1
    return added, problems


def _write(target: Path, blob: bytes) -> None:
    """Drive must never sync half a file under the final name."""
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_name(target.name + ".part")
    part.write_bytes(blob)
    os.replace(part, target)


def _problem(state: dict | None, text: str) -> str:
    """An ERROR in the log, once a day for the same text, because every command tries again. Always shown."""
    day = today().isoformat()
    if state is not None:
        logged = state.get("logged") or {}
        texts = logged.get("texts", []) if logged.get("day") == day else []
        if text not in texts:
            log.error(f"backup: {text}")
        state["logged"] = {"day": day, "texts": [*texts, text]}
    else:
        log.error(f"backup: {text}")
    return f"backup: {text}"


def _load(folder: Path) -> dict:
    try:
        return json.loads((folder / "state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}  # lost state means one more try, never a lost backup


def _save(folder: Path, state: dict) -> None:
    try:
        part = folder / "state.json.part"
        part.write_text(json.dumps(state), encoding="utf-8")
        os.replace(part, folder / "state.json")
    except OSError:
        pass
