"""The four adapters: what each tool is told, and what is read back from real samples (tests/fixtures/)."""

from __future__ import annotations

import json
import sys
from fnmatch import fnmatchcase
from pathlib import Path

import pytest

from steerme import adapters
from steerme.adapters import antigravity, base, claude, codex, opencode
from steerme.personas import Persona

FIXTURES = Path(__file__).parent / "fixtures"
MODULES = {"claude": claude, "codex": codex, "opencode": opencode, "antigravity": antigravity}


def persona(provider: str, **kwargs) -> Persona:
    values = {"name": "p", "vendor": "v", "model": "m", "effort": "high", "role": "git", "timeout_min": 1}
    return Persona(provider=provider, **{**values, **kwargs})


def parse(provider: str, case: str, previous=None) -> base.CallResult:
    text = (FIXTURES / f"{provider}-{case}.jsonl").read_text(encoding="utf-8")
    return MODULES[provider].parse(base.events(text), previous)


def tokens(r):
    return (r.tokens_in, r.tokens_out, r.tokens_cache_read, r.tokens_cache_write)


@pytest.mark.parametrize("provider", MODULES)
def test_a_first_answer_and_a_follow_up(provider):
    first = parse(provider, "first")
    again = parse(provider, "resume", first.totals)
    assert first.ok and again.ok and first.text.strip() == "41" and again.text.strip() == "42"
    assert first.session_id and again.session_id == first.session_id


def test_claude_usage():
    r = parse("claude", "first")
    assert tokens(r) == (4, 94, 71204, 17169)
    assert (r.turns, r.model, r.ttft_ms, r.startup_tokens) == (2, "claude-haiku-5-5", 1055, 2 + 27082 + 17040)
    assert tokens(parse("claude", "resume")) == (2, 3, 44251, 44)


def test_codex_reports_running_totals_so_a_follow_up_is_the_difference():
    first = parse("codex", "first")
    assert tokens(first) == (75087 - 49408, 127, 49408, 0)
    again = parse("codex", "resume", first.totals)
    assert tokens(again) == (94225 - 75087 - (68224 - 49408), 132 - 127, 68224 - 49408, 0)
    assert (first.turns, first.model, first.startup_tokens) == (None, None, None)


def test_codex_follow_up_without_the_earlier_totals_stays_empty():
    r = parse("codex", "resume", previous={})
    assert tokens(r) == (None, None, None, None)


def test_opencode_usage_is_summed_over_steps():
    r = parse("opencode", "first")
    assert tokens(r) == (7319 + 155, 71 + 3, 2816 + 10112, 0)
    assert (r.turns, r.startup_tokens) == (2, 7319 + 2816)


def test_antigravity_usage_counts_this_call_only():
    assert tokens(parse("antigravity", "first")) == (2208 + 2256, 161 + 33, 16886 + 17037, None)
    assert tokens(parse("antigravity", "resume")) == (2297, 23, 17244, None)


@pytest.mark.parametrize("provider", MODULES)
def test_a_wrong_model_name_is_recognised(provider):
    r = parse(provider, "badmodel")
    assert not r.ok and r.error == "model"


@pytest.mark.parametrize("status, message, kind", [
    (429, "", "quota"),
    (None, "You've hit your usage limit", "quota"),
    (None, "insufficient credits", "quota"),
    (529, "overloaded_error", "outage"),
    (503, "", "outage"),
    (None, "fetch failed: ENOTFOUND", "outage"),
    (404, "", "model"),
    (401, "", "auth"),
    (403, "", "auth"),
    (None, "Please log in again", "auth"),
    (400, "prompt is too long", "refused"),
    (None, "context_length_exceeded", "refused"),
    (None, "something odd", "other"),
])
def test_errors_are_sorted_into_kinds(status, message, kind):
    assert base.classify(status, message) == kind


def after(argv: list[str], flag: str) -> str:
    return argv[argv.index(flag) + 1]


def test_claude_read_only_command():
    c = claude.command(persona("claude"), "read-only", "hi", None)
    assert c.stdin == "hi" and "hi" not in c.argv
    assert after(c.argv, "--permission-mode") == "manual" and after(c.argv, "--effort") == "high"
    allowed, denied = after(c.argv, "--allowedTools").split(","), after(c.argv, "--disallowedTools").split(",")
    assert "Read" in allowed and "mcp__routeme-hub__ai_memory-search" in allowed
    assert not any("write" in a.lower() or a.startswith(("Edit", "Bash")) for a in allowed)
    assert {"Edit", "Write", "NotebookEdit", "Bash", "PowerShell"} <= set(denied)
    assert "--resume" not in c.argv
    assert after(claude.command(persona("claude"), "read-only", "hi", "s1").argv, "--resume") == "s1"


@pytest.mark.parametrize("access", ["edit", "git"])
def test_claude_writing_roles_cannot_merge_or_force_push(access):
    denied = after(claude.command(persona("claude"), access, "hi", None).argv, "--disallowedTools")
    for pattern in base.FORBIDDEN:
        assert f"Bash({pattern})" in denied and f"PowerShell({pattern})" in denied
    assert ("Bash(git commit*)" in denied) == (access == "edit")


@pytest.mark.parametrize("command", [
    "gh pr merge 3 --squash",
    "gh api -X PUT repos/o/r/pulls/1/merge",
    "git push --force origin work",
    "git push --force-with-lease",
    "git push origin work -f",
    "git push origin main",
    "git push upstream main",
    "git push -u origin main",
    "git push origin HEAD:main",
    "git push origin work:refs/heads/main",
    "git push origin +main",
    "git push origin +work",
    "git push origin main --tags",
    "git push --all origin",
    "git push origin --all",
    "git push --mirror origin",
    "gh api repos/o/r/pulls/1/merge -X PUT",
    "gh api -X POST repos/o/r/merges -f base=main -f head=work",
    "gh api graphql -f query=mutation{mergePullRequest(input:{})}",
])
def test_merging_force_pushing_and_pushing_to_main_are_forbidden(command):
    assert any(fnmatchcase(command, pattern) for pattern in base.FORBIDDEN)


@pytest.mark.parametrize("command", [
    "git push",
    "git push -u origin steer/12",
    "git push origin fix/main-menu",
    "git push origin maintenance",
    "gh pr view 3",
    "gh pr create --fill",
    "gh api repos/o/r/pulls/1 --jq .merge_commit_sha",
    "gh api repos/o/r/pulls/1 --jq .mergeable",
])
def test_an_agent_can_still_push_its_own_branch(command):
    assert not any(fnmatchcase(command, pattern) for pattern in base.FORBIDDEN)


def test_codex_commands():
    c = codex.command(persona("codex"), "read-only", "hi", None)
    assert 'sandbox_mode="read-only"' in c.argv and c.argv[-1] == "-" and c.stdin == "hi"
    assert 'model_reasoning_effort="high"' in c.argv
    again = codex.command(persona("codex"), "read-only", "hi", "t1")
    assert again.argv[:3] == ["codex", "exec", "resume"] and again.argv[-2:] == ["t1", "-"]
    assert 'sandbox_mode="read-only"' in again.argv
    assert 'sandbox_mode="workspace-write"' in codex.command(persona("codex"), "edit", "hi", None).argv
    with pytest.raises(ValueError, match="cannot block merging"):
        codex.command(persona("codex"), "git", "hi", None)


def opencode_rules(access: str) -> list[dict]:
    c = opencode.command(persona("opencode"), access, "hi", None)
    assert c.stdin == "hi" and after(c.argv, "--model") == "m#high" and "--standalone" in c.argv
    return json.loads(c.env["OPENCODE_CONFIG_CONTENT"])["permissions"]


def test_opencode_read_only_denies_everything_but_reading():
    rules = opencode_rules("read-only")
    assert rules[0] == {"action": "*", "resource": "*", "effect": "deny"}
    allowed = {r["action"] for r in rules if r["effect"] == "allow"}
    assert "read" in allowed and not allowed & {"edit", "shell", "execute", "subagent", "*"}


def test_opencode_git_role_cannot_merge():
    denied = [r["resource"] for r in opencode_rules("git") if r["effect"] == "deny" and r["action"] == "shell"]
    assert "gh pr merge*" in denied and "git push --force*" in denied


@pytest.mark.parametrize("access", ["read-only", "git"])
def test_antigravity_is_refused_where_it_cannot_be_held(access):
    with pytest.raises(ValueError, match="not used for"):
        antigravity.command(persona("antigravity"), access, "hi", None)


def test_antigravity_edits_files_but_runs_no_commands():
    c = antigravity.command(persona("antigravity"), "edit", "line one\nline two", "c1")
    assert c.argv[-1] == "-p=line one\nline two" and after(c.argv, "--conversation") == "c1"
    assert "command(*)" in json.loads(after(c.argv, "--settings"))["permissions"]["deny"]


def fake(monkeypatch, code: str) -> None:
    """Python stands in for the Claude CLI; the real parser reads what it prints."""
    monkeypatch.setattr(claude, "command", lambda *a: base.Command([sys.executable, "-c", code], "p"))


def result_line(**extra) -> str:
    data = {"type": "result", "result": "done", "session_id": "s", "is_error": False, **extra}
    return f"import json; print(json.dumps({data!r}))"


def test_run_times_the_call(tmp_path, monkeypatch):
    fake(monkeypatch, result_line())
    r = adapters.run(persona("claude"), "read-only", "p", tmp_path)
    assert r.ok and r.text == "done" and r.seconds > 0 and r.error is None


@pytest.mark.parametrize("code, kind", [
    (result_line(result="   "), "empty"),
    ("print('not json')", "empty"),
    ("import sys; print('429 Too Many Requests', file=sys.stderr); sys.exit(1)", "quota"),
    (result_line(is_error=True, api_error_status=401, result="x"), "auth"),
    ("import time; time.sleep(30)", "timeout"),
])
def test_run_names_what_went_wrong(tmp_path, monkeypatch, code, kind):
    fake(monkeypatch, code)
    r = adapters.run(persona("claude", timeout_min=0.02), "read-only", "p", tmp_path)
    assert not r.ok and r.error == kind


def test_start_up_tokens_are_counted_only_when_a_session_starts(tmp_path, monkeypatch):
    usage = {"input_tokens": 5, "cache_read_input_tokens": 7}
    first = {"type": "assistant", "message": {"model": "x", "usage": usage}}
    fake(monkeypatch, f"import json; print(json.dumps({first!r}))\n{result_line()}")
    assert adapters.run(persona("claude"), "read-only", "p", tmp_path).startup_tokens == 12
    assert adapters.run(persona("claude"), "read-only", "p", tmp_path, session="s").startup_tokens is None


def test_a_tool_that_will_not_start_counts_as_an_outage(tmp_path, monkeypatch):
    monkeypatch.setattr(claude, "command", lambda *a: base.Command(["no-such-program-here"], "p"))
    assert adapters.run(persona("claude"), "read-only", "p", tmp_path).error == "outage"


def test_opencode_drops_an_effort_the_model_does_not_have(tmp_path, monkeypatch):
    code = """import json, sys
if '#' in sys.argv[1]:
    print(json.dumps({"type": "error", "error": {"type": "provider.no-route", "message": "Variant unavailable"}}))
    sys.exit(1)
print(json.dumps({"type": "text", "sessionID": "s", "part": {"type": "text", "text": "ok", "messageID": "m"}}))
"""
    monkeypatch.setattr(opencode, "command", lambda p, access, prompt, session: base.Command(
        [sys.executable, "-c", code, f"{p.model}#{p.effort}" if p.effort else p.model], prompt))
    r = adapters.run(persona("opencode"), "read-only", "p", tmp_path)
    assert r.ok and r.text == "ok" and r.effort_ignored
