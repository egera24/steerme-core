"""`steer init <name>`: a new project from nothing (phase 3, question 15).

It makes the folder, a private GitHub repo, a starter `.steer.yaml` and a first commit on `main`, and registers the
project. The language and tools are not picked here: the first change asks (a real gap). CI is phase 5, a protected
`main` phase 9.

If the GitHub half fails, the folder stays and the same command carries on from it, so nothing is made twice.
"""

from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from string import Template

from steerme import gh, log, store
from steerme.config import Config
from steerme.worktree import git

NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{1,99}")  # what GitHub takes for a repo name, two characters or more
AS_STEERME = ("-c", "user.name=SteerMe", "-c", "user.email=steerme@localhost")
FIRST_COMMIT = "chore: start the project"


@dataclass
class Started:
    key: str
    folder: Path
    remote: str


def key_from(name: str) -> str:
    """The first four letters or digits of the name, capitalised, not starting with a digit: `my-shop` -> `MYSH`."""
    letters = "".join(c for c in name.upper() if c.isalnum() and c.isascii()).lstrip("0123456789")
    if len(letters) < 2:
        raise ValueError(f"I cannot make a project key from '{name}'; give one with --key (2-10 letters or digits, "
                         f"starting with a letter)")
    return letters[:4]


def _tell_apart(db: sqlite3.Connection, name: str, key: str) -> None:
    for project in store.list_projects(db):
        if project["key"] == key:
            raise ValueError(f"the key '{key}' is already used by project '{project['name']}'; "
                             f"choose another with --key")
        if project["name"] == name:
            raise ValueError(f"the name '{name}' is already used by project {project['key']}")


def _is_ours(folder: Path) -> bool:
    """A folder this command started and did not finish: one commit, ours, and nothing else yet. A project that was
    there before (the lab clone has a `.git` and a `.steer.yaml` too) is never taken over."""
    if not ((folder / ".git").exists() and (folder / ".steer.yaml").is_file()):
        return False
    return git(folder, "log", "--format=%an|%s", check=False).splitlines() == [f"SteerMe|{FIRST_COMMIT}"]


def _make_folder(name: str, folder: Path) -> None:
    template = Config.kit / "templates" / "new-project"
    folder.mkdir()
    git(folder, "init", "-b", "main")
    (folder / ".steer.yaml").write_text((template / ".steer.yaml").read_text(encoding="utf-8"), encoding="utf-8")
    readme = Template((template / "README.md").read_text(encoding="utf-8")).substitute(name=name)
    (folder / "README.md").write_text(readme, encoding="utf-8")
    git(folder, "add", "-A")
    git(folder, *AS_STEERME, "commit", "-m", FIRST_COMMIT)


def _to_github(name: str, folder: Path) -> str:
    """Make the private repo (once) and push `main`. Safe to run again after a failure."""
    remotes = git(folder, "remote").split()
    if "origin" not in remotes:
        git(folder, "remote", "add", "origin", gh.create_repo(name))
    git(folder, "push", "-u", "origin", "main")
    return git(folder, "remote", "get-url", "origin").strip()


def start(db: sqlite3.Connection, name: str, folder: Path | None = None, key: str | None = None) -> Started:
    if not NAME.fullmatch(name):
        raise ValueError(f"'{name}' cannot be a repo name: use 2-100 letters, digits, '.', '-' or '_', "
                         f"starting with a letter or digit")
    key = (key or key_from(name)).upper()
    if not re.fullmatch(r"[A-Z][A-Z0-9]{1,9}", key):
        raise ValueError(f"a project key is 2-10 letters or digits and starts with a letter, not '{key}'")
    _tell_apart(db, name, key)
    folder = (folder or Path.cwd() / name).expanduser().resolve()
    if not folder.parent.is_dir():
        raise ValueError(f"no such folder: {folder.parent}")
    for project in store.list_projects(db):
        if Path(project["path"]).resolve() == folder:
            raise ValueError(f"{folder} is already project {project['key']} ({project['name']})")
    resuming = folder.exists() and _is_ours(folder)
    if folder.exists() and not resuming:
        raise ValueError(f"{folder} is already there; give a folder that does not exist yet (--folder)")
    if not resuming and git(folder.parent, "rev-parse", "--is-inside-work-tree", check=False).strip() == "true":
        raise ValueError(f"{folder.parent} is inside another git project; give a folder outside it (--folder)")
    gh.ready()  # before anything is made
    if not resuming:
        _make_folder(name, folder)
        log.info(f"new project {name}: folder made at {folder}")
    try:
        remote = _to_github(name, folder)
    except RuntimeError as exc:
        raise RuntimeError(f"{exc}\nThe folder {folder} is made and its first commit is done. Fix the problem above, "
                           f"then run the same command again; it carries on from there.") from exc
    store.add_project(db, key, name, folder)
    log.info(f"new project {name} ({key}) is on GitHub and registered")
    return Started(key, folder, remote)
