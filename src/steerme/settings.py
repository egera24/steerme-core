"""The owner's few settings (`steer config`): one small file in `~/.steer/`. Nothing secret belongs here."""

from __future__ import annotations

import json
import os
from pathlib import Path

from steerme import store

NAMES = {"backup_folder": "a folder that Google Drive for desktop syncs; the encrypted copy of the database goes there",
         "ai_memory_command": "the `ai-memory` program (a file), used to search the knowledge base once per change"}
FILES = ("ai_memory_command",)  # the others are folders


def _path() -> Path:
    return store.home() / "settings.json"


def all_set() -> dict[str, str]:
    try:
        found = json.loads(_path().read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except ValueError as exc:
        raise ValueError(f"{_path()} is not readable: {exc}") from exc
    return {name: value for name, value in found.items() if name in NAMES}


def get(name: str) -> str | None:
    return all_set().get(name)


def put(name: str, value: str) -> None:
    if name not in NAMES:
        raise ValueError(f"unknown setting '{name}'; the settings are: {', '.join(NAMES)}")
    now = {**all_set(), name: value}
    _path().parent.mkdir(parents=True, exist_ok=True)
    part = _path().with_suffix(".part")
    part.write_text(json.dumps(now, indent=2) + "\n", encoding="utf-8")
    os.replace(part, _path())  # so the file is always whole
