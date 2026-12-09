"""The `steer` commands, with Python standing in for the agent CLI."""

from __future__ import annotations

import hashlib
import json
import sys

import pytest
from conftest import sh

from steerme import __version__, cli, lock, store
from steerme.adapters import base, claude, opencode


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


def use_agent(monkeypatch, code: str, provider=claude) -> list[tuple]:
    """Python stands in for the tool; the adapter's real parser reads what it prints. Returns what it was asked."""
    asked = []

    def command(persona, access, prompt, session):
        asked.append((persona.name, access, session, prompt))
        return base.Command([sys.executable, "-c", code], prompt)

    monkeypatch.setattr(provider, "command", command)
    return asked


REPLY = {"type": "result", "result": "It adds numbers.", "num_turns": 2, "session_id": "sess-1",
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
        "LAB-1", "initial-prompt", "fast-cheap", "read-only")
    assert (row["provider"], row["model"], row["effort"], row["session_id"], row["turns"]) == (
        "claude", "haiku", "medium", "sess-1", 2)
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


def commit_in(folder) -> str:
    return (f"import subprocess; subprocess.run(['git', '-C', r'{folder}', '-c', 'user.name=t', '-c', "
            "'user.email=t@t', 'commit', '--allow-empty', '-qm', 'other work'], check=True)")


@pytest.mark.parametrize("where", ["beside", "inside"])
def test_work_in_another_worktree_is_no_alarm(lab, tmp_path, capsys, monkeypatch, where):
    other = (tmp_path if where == "beside" else lab) / "other"
    (lab / ".git" / "info" / "exclude").write_text("other/\n")
    sh(lab, "git", "worktree", "add", "-q", str(other))
    use_agent(monkeypatch, f"{commit_in(other)}; open(r'{other / 'new.txt'}', 'w').write('x')\n{ANSWER}")
    assert "It adds numbers." in steer(capsys, "call", "LAB-1", "q")


def test_switching_branch_is_a_change(lab, monkeypatch):
    use_agent(monkeypatch, "import subprocess; subprocess.run(['git', 'checkout', '-qb', 'x'], check=True)\n" + ANSWER)
    with pytest.raises(SystemExit, match="changed the project folder"):
        cli.main(["call", "LAB-1", "q"])


def test_a_moved_main_stops_the_call(lab, tmp_path, monkeypatch):
    sh(tmp_path, "git", "clone", "-q", str(tmp_path / "origin.git"), str(tmp_path / "someone"))
    someone = tmp_path / "someone"
    push = f"; subprocess.run(['git', '-C', r'{someone}', 'push', '-q', 'origin', 'main'], check=True)"
    use_agent(monkeypatch, commit_in(someone) + push + "\n" + ANSWER)
    with pytest.raises(SystemExit, match="moved while the agent was working"):
        cli.main(["call", "LAB-1", "q"])


def test_a_follow_up_resumes_the_session_with_the_same_persona(lab, capsys, monkeypatch):
    asked = use_agent(monkeypatch, ANSWER)
    steer(capsys, "call", "LAB-1", "first", "--persona", "deep-planner")
    steer(capsys, "call", "LAB-1", "second", "--follow-up")
    assert [a[:3] for a in asked] == [("deep-planner", "read-only", None), ("deep-planner", "read-only", "sess-1")]
    with pytest.raises(SystemExit, match="same persona"):
        cli.main(["call", "LAB-1", "q", "--follow-up", "--persona", "builder"])


def test_there_is_nothing_to_follow_up_after_a_change_is_closed(lab, capsys, monkeypatch):
    use_agent(monkeypatch, ANSWER)
    with pytest.raises(SystemExit, match="no open session"):
        cli.main(["call", "LAB-1", "q", "--follow-up"])
    steer(capsys, "call", "LAB-1", "q")
    steer(capsys, "change", "set", "LAB-1", "--outcome", "cancelled")
    db = store.connect()
    try:
        assert [r["status"] for r in db.execute("SELECT status FROM sessions")] == ["closed"]
    finally:
        db.close()


def test_a_usage_limit_goes_to_the_backup_and_both_calls_are_recorded(lab, capsys, monkeypatch):
    use_agent(monkeypatch, "import sys; print('usage limit reached', file=sys.stderr); sys.exit(1)")
    part = {"type": "text", "text": "From the backup.", "messageID": "m"}
    use_agent(monkeypatch, f"import json; print(json.dumps({{'type': 'text', 'sessionID': 's2', 'part': {part!r}}}))",
              provider=opencode)
    cli.main(["call", "LAB-1", "q"])
    out = capsys.readouterr()
    assert "From the backup." in out.out and "trying backup-hy4" in out.err
    assert [(r["persona"], r["outcome"], r["error"], r["fallback_from"]) for r in calls()] == [
        ("fast-cheap", "quota", "quota", None), ("backup-hy4", "ok", None, "fast-cheap")]
    assert "usage limit reached" not in json.dumps(calls())


def test_a_project_can_name_another_persona_and_its_icons(lab, capsys, monkeypatch):
    (lab / ".steer.yaml").write_text("personas:\n  initial-prompt: deep-planner\nui_icons: [save]\n")
    asked = use_agent(monkeypatch, ANSWER)
    steer(capsys, "call", "LAB-1", "q")
    assert asked[0][0] == "deep-planner" and "Icon list: save" in asked[0][3]

