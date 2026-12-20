"""`steer init <name>`: a folder, a private GitHub repo, a starter `.steer.yaml`, a first commit, a registered project.

GitHub is faked by a bare repository on disk; the git around it is real.
"""

from __future__ import annotations

import subprocess

import pytest
from conftest import sh

from steerme import cli, config, gh, newproject, store, worktree
from steerme.worktree import git


@pytest.fixture
def github(tmp_path, monkeypatch):
    """A GitHub that is logged in and makes a repo (a bare one on disk) for each name asked. Returns the names made."""
    made: list[str] = []

    def create_repo(name: str) -> str:
        made.append(name)
        bare = tmp_path / "github" / f"{name}.git"
        if not bare.exists():
            sh(tmp_path, "git", "init", "--bare", "-b", "main", str(bare))
        return str(bare)

    monkeypatch.setattr(gh, "ready", lambda: None)
    monkeypatch.setattr(gh, "create_repo", create_repo)
    return made


def init(capsys, *argv: str) -> str:
    cli.main(["init", *argv])
    return capsys.readouterr().out


def projects() -> list[dict]:
    db = store.connect()
    try:
        return [dict(r) for r in store.list_projects(db)]
    finally:
        db.close()


def test_a_new_project_gets_its_folder_repo_first_commit_and_key(tmp_path, github, capsys):
    folder = tmp_path / "shop"
    out = init(capsys, "my-shop", "--folder", str(folder))
    assert github == ["my-shop"]
    assert git(folder, "branch", "--show-current").strip() == "main"
    assert git(folder, "log", "--format=%an|%s").strip() == "SteerMe|chore: start the project"
    assert git(folder, "rev-parse", "HEAD") == git(folder, "rev-parse", "origin/main")  # pushed
    assert (folder / ".steer.yaml").is_file() and "my-shop" in (folder / "README.md").read_text(encoding="utf-8")
    assert [(p["key"], p["name"], p["path"]) for p in projects()] == [("MYSH", "my-shop", str(folder.resolve()))]
    assert "MYSH" in out and "steer new" in out


def test_the_starter_settings_load_and_run_no_checks_yet(tmp_path, github, capsys):
    folder = tmp_path / "shop"
    init(capsys, "shop", "--folder", str(folder))
    project = config.load_project("shop", "", folder)
    assert project.base == "main" and project.checks == []  # the language is not picked yet: the first change asks
    assert ".steer.yaml" in project.protected


def test_the_first_change_can_take_a_number(tmp_path, github, capsys):
    folder = tmp_path / "shop"
    init(capsys, "shop", "--folder", str(folder))
    assert worktree.taken_numbers(folder, "SHOP", "main") == set()  # origin and main are there


def test_the_folder_defaults_to_the_name_in_the_current_folder(tmp_path, github, capsys, monkeypatch):
    monkeypatch.chdir(tmp_path)
    init(capsys, "shop")
    assert (tmp_path / "shop" / ".steer.yaml").is_file()


@pytest.mark.parametrize(("name", "key"), [("my-shop", "MYSH"), ("shop", "SHOP"), ("a.b", "AB"), ("7up", "UP"),
                                           ("tiny-app-for-cats", "TINY")])
def test_a_key_is_made_from_the_name(name, key):
    assert newproject.key_from(name) == key


@pytest.mark.parametrize("name", ["", "a", "my shop", ".shop", "sh/op", "x" * 101, "42"])
def test_a_bad_name_is_refused_before_anything_is_made(name, tmp_path, github, capsys):
    with pytest.raises(SystemExit, match="error"):
        cli.main(["init", name, "--folder", str(tmp_path / "x")])
    assert not (tmp_path / "x").exists() and github == [] and projects() == []


def test_a_key_can_be_chosen(tmp_path, github, capsys):
    init(capsys, "shop", "--folder", str(tmp_path / "shop"), "--key", "sh")
    assert projects()[0]["key"] == "SH"


def test_a_taken_key_or_name_is_refused_before_anything_is_made(tmp_path, github, capsys):
    init(capsys, "shop", "--folder", str(tmp_path / "one"))
    for argv, word in ((["shop", "--key", "OTHER"], "name"), (["other", "--key", "SHOP"], "key")):
        with pytest.raises(SystemExit, match=word):
            cli.main(["init", *argv, "--folder", str(tmp_path / "two")])
    assert not (tmp_path / "two").exists() and github == ["shop"]


def test_a_folder_that_is_there_is_refused_and_left_alone(tmp_path, github, capsys):
    folder = tmp_path / "shop"
    folder.mkdir()
    (folder / "mine.txt").write_text("keep")
    with pytest.raises(SystemExit, match="already there"):
        cli.main(["init", "shop", "--folder", str(folder)])
    assert [p.name for p in folder.iterdir()] == ["mine.txt"] and github == []


def test_a_folder_inside_another_project_is_refused(repo, github, capsys):
    with pytest.raises(SystemExit, match="inside another git project"):
        cli.main(["init", "shop", "--folder", str(repo / "shop")])
    assert not (repo / "shop").exists() and github == []


def test_a_folder_whose_parent_is_missing_is_refused(tmp_path, github, capsys):
    with pytest.raises(SystemExit, match="no such folder"):
        cli.main(["init", "shop", "--folder", str(tmp_path / "nowhere" / "shop")])


def test_github_that_is_not_logged_in_stops_before_anything_is_made(tmp_path, github, monkeypatch, capsys):
    def not_ready():
        raise ValueError("GitHub does not know you: gh auth login")

    monkeypatch.setattr(gh, "ready", not_ready)
    with pytest.raises(SystemExit, match="gh auth login"):
        cli.main(["init", "shop", "--folder", str(tmp_path / "shop")])
    assert not (tmp_path / "shop").exists() and projects() == []


def test_a_repo_that_cannot_be_made_leaves_the_folder_and_the_command_goes_on(tmp_path, github, monkeypatch,
                                                                               capsys):
    folder = tmp_path / "shop"
    good = gh.create_repo

    def refuse(name):
        raise RuntimeError("gh repo create failed: name already exists")

    monkeypatch.setattr(gh, "create_repo", refuse)
    with pytest.raises(SystemExit, match="run the same command again"):
        cli.main(["init", "shop", "--folder", str(folder)])
    assert (folder / ".steer.yaml").is_file() and projects() == []
    monkeypatch.setattr(gh, "create_repo", good)
    out = init(capsys, "shop", "--folder", str(folder))
    assert "SHOP" in out and [p["name"] for p in projects()] == ["shop"]
    assert git(folder, "rev-parse", "HEAD") == git(folder, "rev-parse", "origin/main")
    assert git(folder, "rev-list", "--count", "HEAD").strip() == "1"  # no second first commit


def test_a_push_that_failed_is_tried_again_without_a_second_repo(tmp_path, github, monkeypatch, capsys):
    folder = tmp_path / "shop"
    real = newproject.git

    def offline(cwd, *args, **kwargs):
        if args[:1] == ("push",):
            raise RuntimeError("git push failed: network")
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(newproject, "git", offline)
    with pytest.raises(SystemExit, match="run the same command again"):
        cli.main(["init", "shop", "--folder", str(folder)])
    assert github == ["shop"] and projects() == []
    monkeypatch.setattr(newproject, "git", real)
    init(capsys, "shop", "--folder", str(folder))
    assert github == ["shop"]  # the repo from the first try is used again
    assert git(folder, "rev-parse", "HEAD") == git(folder, "rev-parse", "origin/main")
    assert [p["key"] for p in projects()] == ["SHOP"]


def test_a_finished_project_is_not_started_again(tmp_path, github, capsys):
    folder = tmp_path / "shop"
    init(capsys, "shop", "--folder", str(folder))
    with pytest.raises(SystemExit, match="already"):
        cli.main(["init", "shop", "--folder", str(folder), "--key", "TWO"])
    assert github == ["shop"] and len(projects()) == 1


def test_the_commit_does_not_need_a_git_identity(tmp_path, github, capsys, monkeypatch):
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "empty-gitconfig"))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    init(capsys, "shop", "--folder", str(tmp_path / "shop"))
    assert subprocess.run(["git", "log", "-1"], cwd=tmp_path / "shop", capture_output=True).returncode == 0


def test_create_repo_asks_for_a_private_repo(monkeypatch):
    seen = []
    monkeypatch.setattr(gh, "_gh", lambda *args, **kw: seen.append(args) or "https://github.com/o/shop\n")
    assert gh.create_repo("shop") == "https://github.com/o/shop"
    assert seen == [("repo", "create", "shop", "--private")]


def test_ready_explains_a_missing_login(monkeypatch):
    def failing(*args, **kw):
        raise RuntimeError("gh auth status failed: not logged in")

    monkeypatch.setattr(gh, "_gh", failing)
    with pytest.raises(ValueError, match="gh auth login"):
        gh.ready()


def test_a_folder_that_is_a_project_already_is_not_taken_over(repo, github, capsys):
    (repo / ".steer.yaml").write_text("base: main\n")  # like the lab clone: a git folder with a .steer.yaml
    sh(repo, "git", "add", ".")
    sh(repo, "git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-m", "settings")
    sh(repo, "git", "push", "origin", "main")
    head = git(repo, "rev-parse", "origin/main")
    with pytest.raises(SystemExit, match="already there"):
        cli.main(["init", "other", "--folder", str(repo)])
    assert github == [] and projects() == [] and git(repo, "rev-parse", "origin/main") == head


def test_ready_asks_about_the_active_account_only(monkeypatch):
    seen = []
    monkeypatch.setattr(gh, "_gh", lambda *args, **kw: seen.append(args) or "egera24\n")
    gh.ready()
    assert seen == [("api", "user", "--jq", ".login")]  # `gh auth status` fails when any saved account is stale


def test_a_folder_that_is_a_registered_project_is_not_started_again_under_another_name(tmp_path, github, capsys):
    init(capsys, "shop", "--folder", str(tmp_path / "shop"))
    with pytest.raises(SystemExit, match="already project SHOP"):
        cli.main(["init", "shop2", "--folder", str(tmp_path / "shop"), "--key", "TWO"])
    assert github == ["shop"] and len(projects()) == 1
