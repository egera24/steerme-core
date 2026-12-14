"""SteerMe's own log: what happened, one line per entry, in `~/.steer/logs/`.

INFO: it happened. WARN: it needs a look, or the owner. ERROR: something is broken. Write only SteerMe's own words,
never what an agent or a tool said; the mask is there for what slips through. One file per month instead of renaming
a full one, because Windows refuses to rename a file that another SteerMe window has open.
"""

from __future__ import annotations

import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from steerme import lock, store
from steerme.secrets import mask

LEVELS = ("INFO", "WARN", "ERROR")
_MONTHS_KEPT = 12
_LONGEST = 1000  # characters of one entry


def info(text: str, change: str | None = None) -> None:
    _add("INFO", text, change)


def warn(text: str, change: str | None = None) -> None:
    _add("WARN", text, change)


def error(text: str, change: str | None = None) -> None:
    _add("ERROR", text, change)


def files() -> list[Path]:
    """Oldest first."""
    return sorted((store.home() / "logs").glob("steer-????-??.log"))


def read(level: str = "INFO", change: str | None = None, last: int | None = None) -> list[str]:
    """Entries of this level and above, oldest first. `change` is a change id."""
    wanted = LEVELS[LEVELS.index(level):]
    found = []
    for path in files():
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            parts = line.split(maxsplit=3)  # time, level, change or "-", text
            if len(parts) > 2 and parts[1] in wanted and (change is None or parts[2] == change.upper()):
                found.append(line)
    return found[-last:] if last else found


def _add(level: str, text: str, change: str | None) -> None:
    """A log that cannot be written must not stop the work."""
    clean = " ".join("".join(c if c.isprintable() else " " for c in mask(text)).split())[:_LONGEST]
    at = datetime.now().astimezone()
    try:
        folder = store.home() / "logs"
        folder.mkdir(parents=True, exist_ok=True)
        with _turn(folder / ".lock"):
            path = folder / f"steer-{at:%Y-%m}.log"
            is_new = not path.exists()
            with path.open("a", encoding="utf-8", newline="\n") as handle:
                handle.write(f"{at.isoformat(timespec='seconds')} {level:<5} {change or '-'} {clean}\n")
            if is_new:
                for old in files()[:-_MONTHS_KEPT]:
                    old.unlink()
    except OSError as exc:
        print(f"warning: could not write the log: {exc}", file=sys.stderr)


@contextmanager
def _turn(path: Path) -> Iterator[None]:
    """One writer at a time. Two windows appending at once could overwrite each other's line on Windows."""
    with path.open("a") as handle:
        give_up = time.monotonic() + 5
        while True:
            try:
                lock.acquire(handle.fileno())
                break
            except OSError:
                if time.monotonic() > give_up:
                    raise
                time.sleep(0.01)
        yield
