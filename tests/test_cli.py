"""The `steer` commands, with Python standing in for the agent CLI."""

from __future__ import annotations

import hashlib
import json
import sys

import pytest
from conftest import sh

from steerme import __version__, cli, harness, lock, store


def test_version(capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["--version"])
    assert exit_info.value.code == 0 and __version__ in capsys.readouterr().out


def test_no_arguments_explains_the_rebuild(capsys):
    cli.main([])
    assert "docs/roadmap" in capsys.readouterr().out


def test_old_runner_commands_are_gone():
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["run"])
    assert exit_info.value.code != 0


def steer(capsys, *argv: str) -> str:
    cli.main(list(argv))
    return capsys.readouterr().out


def use_agent(monkeypatch, code: str) -> None:
    role = harness.Role(name="reviewer", vendor="anthropic", parse="claude-json",
                        cmd=[sys.executable, "-c", code, "--model", "sonnet"])
    monkeypatch.setattr(harness, "load_roles", lambda path: {"reviewer": role})


REPLY = {"result": "It adds numbers.", "num_turns": 2, "session_id": "sess-1",
         "usage": {"input_tokens": 100, "output_tokens": 7}}
ANSWER = f"import json; print(json.dumps({REPLY!r}))"


@pytest.fixture
def lab(repo, capsys):
    steer(capsys, "project", "add", "LAB", "lab", str(repo))
    assert "LAB-1" in steer(capsys, "change", "add", "LAB", "Add subtract")
    return repo


def calls():
    db = store.connect()
    try:
        return [dict(r) for r in db.execute("SELECT * FROM calls")]
    finally:
        db.close()


def test_a_change_from_start_to_close(lab, capsys):
    steer(capsys, "change", "set", "lab-1", "--stage", "charter", "--status", "human-checkpoint")
    assert "charter" in (listing := steer(capsys, "changes")) and "human-checkpoint" in listing
    steer(capsys, "change", "set", "LAB-1", "--status", "running")
    steer(capsys, "change", "set", "LAB-1", "--outcome", "merged")
    assert "merged" in steer(capsys, "changes", "--project", "LAB")
    assert "approval" in steer(capsys, "stats")


def test_call_records_one_row(lab, capsys, monkeypatch):
    use_agent(monkeypatch, ANSWER)
    assert "It adds numbers." in steer(capsys, "call", "LAB-1", "What does app.py do?")

    [row] = calls()
    assert (row["change_id"], row["stage"], row["persona"], row["role"]) == (
        "LAB-1", "initial-prompt", "reviewer", "read-only")
    assert (row["provider"], row["model"], row["session_id"], row["turns"]) == ("anthropic", "sonnet", "sess-1", 2)
    assert (row["tokens_in"], row["tokens_out"], row["outcome"]) == (100, 7, "ok")
    assert row["run_id"] and row["started_at"] and len(row["prompt_sha"]) == len(hashlib.sha256().hexdigest())
    assert "What does app.py do?" not in json.dumps(row) and "It adds numbers." not in json.dumps(row)

    assert "sess-1" in steer(capsys, "stats", "--by", "session")
    assert "100" in steer(capsys, "stats", "--by", "stage", "--change", "LAB-1")


COMMIT = ("import subprocess; subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', "
          "'commit', '--allow-empty', '-qm', 'x'], check=True)")


@pytest.mark.parametrize("edit", [
    "open('app.py', 'w').write('X = 2')",
    "open('new.txt', 'w').write('x')",
    "open('draft.txt', 'w').write('longer than before')",  # already there, never added to git
    "open('build/old.txt', 'w').write('longer than before')",  # inside an ignored folder
    "open('build/new.txt', 'w').write('x')",
    "import os; os.remove('build/old.txt')",
    "import os; os.mkdir('empty')",
    COMMIT,
    # same length, old time stamp put back
    "import os; s = os.stat('build/old.txt'); open('build/old.txt', 'w').write('new'); "
    "os.utime('build/old.txt', ns=(s.st_atime_ns, s.st_mtime_ns))",
    "import subprocess; subprocess.run(['git', 'remote', 'set-url', 'origin', 'elsewhere'], check=True)",
    "open('.git/hooks/pre-commit', 'w').write('x')",
])
def test_call_fails_when_the_agent_changes_the_project(lab, monkeypatch, edit):
    (lab / ".git" / "info" / "exclude").write_text("build/\n")
    (lab / "build").mkdir()
    (lab / "build" / "old.txt").write_text("old")
    (lab / "draft.txt").write_text("old")
    use_agent(monkeypatch, f"{edit}\n{ANSWER}")
    with pytest.raises(SystemExit, match="changed the project folder"):
        cli.main(["call", "LAB-1", "q"])
    assert [r["outcome"] for r in calls()] == ["failed"]


@pytest.mark.parametrize("harmless", [
    "import os; os.utime('app.py', (0, 0))",  # git status then rewrites its index
    "text = open('app.py', 'rb').read(); open('app.py', 'wb').write(text)",
    "import subprocess; subprocess.run(['git', 'status'], check=True, capture_output=True)",
])
def test_call_allows_what_changes_no_content(lab, capsys, monkeypatch, harmless):
    use_agent(monkeypatch, f"{harmless}\n{ANSWER}")
    assert "It adds numbers." in steer(capsys, "call", "LAB-1", "q")


def test_call_checks_git_settings_kept_outside_a_worktree(repo, tmp_path, capsys, monkeypatch):
    sh(repo, "git", "worktree", "add", "-q", str(tmp_path / "wt"))
    steer(capsys, "project", "add", "WT", "wt", str(tmp_path / "wt"))
    steer(capsys, "change", "add", "WT", "x")
    use_agent(monkeypatch, "import subprocess; "
              f"subprocess.run(['git', 'config', 'core.hooksPath', 'x'], check=True)\n{ANSWER}")
    with pytest.raises(SystemExit, match="changed the project folder"):
        cli.main(["call", "WT-1", "q"])


def test_a_failed_call_is_recorded_and_reported(lab, monkeypatch):
    use_agent(monkeypatch, "raise SystemExit(3)")
    with pytest.raises(SystemExit, match="exit 3"):
        cli.main(["call", "LAB-1", "q"])
    assert [r["outcome"] for r in calls()] == ["failed"]


def test_a_locked_change_cannot_be_touched(lab, monkeypatch):
    use_agent(monkeypatch, ANSWER)
    with lock.change_lock("LAB-1"):
        for argv in (["call", "LAB-1", "q"], ["change", "set", "LAB-1", "--status", "running"]):
            with pytest.raises(SystemExit, match="in use"):
                cli.main(argv)
    assert calls() == []


@pytest.mark.parametrize("argv, message", [
    (["change", "set", "LAB-9", "--status", "running"], "no change"),
    (["change", "set", "LAB-1", "--status", "closed"], "outcome"),
    (["project", "add", "LAB", "again", "."], "already"),
    (["project", "add", "NEW", "new", "does-not-exist"], "folder"),
])
def test_mistakes_are_explained_in_one_line(lab, argv, message):
    with pytest.raises(SystemExit, match=message):
        cli.main(argv)


def test_a_closed_change_takes_no_calls(lab, monkeypatch):
    use_agent(monkeypatch, ANSWER)
    cli.main(["change", "set", "LAB-1", "--outcome", "cancelled"])
    with pytest.raises(SystemExit, match="closed"):
        cli.main(["call", "LAB-1", "q"])
