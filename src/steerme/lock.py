"""One runner per change. The operating system drops the lock if its process dies, so none is ever left behind."""

from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager

from steerme import store


class Busy(RuntimeError):
    pass


def acquire(fd: int) -> None:
    """Raises OSError when another process has it. Closing the file gives it back."""
    if os.name == "nt":
        import msvcrt

        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
    else:
        import fcntl

        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)


@contextmanager
def change_lock(change_id: str) -> Iterator[None]:
    """`change_id` must be an id from the store: it becomes a file name."""
    path = store.home() / "locks" / f"{change_id}.lock"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as handle:  # closing the file releases the lock
        try:
            acquire(handle.fileno())
        except OSError as exc:
            raise Busy(f"{change_id} is in use by another SteerMe window") from exc
        yield
