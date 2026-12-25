"""The four adapters: what each tool is told, and what is read back from real samples (tests/fixtures/)."""

from __future__ import annotations

import json
import subprocess
import sys
from fnmatch import fnmatchcase
from pathlib import Path

import pytest

from steerme import adapters, personas
from steerme.adapters import antigravity, base, claude, codex, opencode
from steerme.personas import Persona

FIXTURES = Path(__file__).parent / "fixtures"
MODULES = {"claude": claude, "codex": codex, "opencode": opencode, "antigravity": antigravity}


def persona(tool: str, **kwargs) -> Persona:
    values = {"name": "p", "lab": "v", "model": "m", "effort": "high", "role": "git", "timeout_min": 1}
    return Persona(tool=tool, **{**values, **kwargs})


def command(tool: str, access: str, prompt: str = "hi", session=None, cwd=Path("."), extras=(), **kwargs):
    return MODULES[tool].command(persona(tool, **kwargs), access, prompt, session, cwd, extras)


def parse(tool: str, case: str, previous=None) -> base.CallResult:
    text = (FIXTURES / f"{tool}-{case}.jsonl").read_text(encoding="utf-8")
    return MODULES[tool].parse(base.events(text), previous)


def tokens(r):
    return (r.tokens_in, r.tokens_out, r.tokens_cache_read, r.tokens_cache_write)


@pytest.mark.parametrize("tool", MODULES)
def test_a_first_answer_and_a_follow_up(tool):
    first = parse(tool, "first")
    again = parse(tool, "resume", first.totals)
    assert first.ok and again.ok and first.text.strip() == "41" and again.text.strip() == "42"
    assert first.session_id and again.session_id == first.session_id


def test_claude_usage():
    r = parse("claude", "first")
    assert tokens(r) == (4, 94, 71204, 17169)
    assert (r.turns, r.model, r.ttft_ms, r.startup_tokens) == (2, "claude-haiku-5-5", 1055, 2 + 27082 + 17040)
    assert tokens(parse("claude", "resume")) == (2, 3, 44251, 44)


def test_a_claude_stream_cut_off_before_its_end_keeps_the_session_and_the_tokens():
    lines = (FIXTURES / "claude-first.jsonl").read_text(encoding="utf-8").splitlines()
    cut = claude.parse(base.events("\n".join(line for line in lines if '"type": "result"' not in line)))
    assert not cut.ok and cut.incomplete
    assert cut.session_id == "55c5b657-a1bb-4c8a-bb82-31fce5445961"
    # What the messages said: input and cache are right, output is only what had been written when each was sent.
    assert tokens(cut) == (4, 24, 71204, 17169) and cut.model == "claude-haiku-5-5"
    assert not parse("claude", "first").incomplete


def test_a_stream_with_no_message_at_all_has_no_tokens_but_still_the_session():
    cut = claude.parse(base.events('{"type": "system", "subtype": "init", "session_id": "s1"}'))
    assert cut.session_id == "s1" and tokens(cut) == (None, None, None, None) and cut.incomplete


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


@pytest.mark.parametrize("tool", MODULES)
def test_a_wrong_model_name_is_recognised(tool):
    r = parse(tool, "badmodel")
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
    c = command("claude", "read-only")
    assert c.stdin == "hi" and "hi" not in c.argv
    assert after(c.argv, "--permission-mode") == "manual" and after(c.argv, "--effort") == "high"
    allowed, denied = after(c.argv, "--allowedTools").split(","), after(c.argv, "--disallowedTools").split(",")
    assert after(c.argv, "--tools").split(",") == allowed == ["Read", "Glob", "Grep", "WebSearch", "WebFetch"]
    assert {"Edit", "Write", "NotebookEdit", "Bash", "PowerShell"} <= set(denied)
    assert "--resume" not in c.argv
    assert after(command("claude", "read-only", session="s1").argv, "--resume") == "s1"


def test_claude_starts_without_the_personal_setup():
    c = command("claude", "read-only")
    assert after(c.argv, "--setting-sources") == "project,local"
    assert "--strict-mcp-config" in c.argv and "--disable-slash-commands" in c.argv
    excluded = json.loads(after(c.argv, "--settings"))["claudeMdExcludes"]
    assert (Path.home() / ".claude" / "CLAUDE.md").as_posix() in excluded
    assert c.env == {"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}
    full = command("claude", "read-only", setup="personal")
    assert "--setting-sources" not in full.argv and "--strict-mcp-config" not in full.argv and not full.env
    assert "mcp__routeme-hub__ai_memory-search" in after(full.argv, "--allowedTools")


def test_claude_loads_a_named_extra():
    c = command("claude", "read-only", extras=(Path("extras/kb.json"),))
    assert after(c.argv, "--mcp-config") == str(Path("extras/kb.json"))
    assert "mcp__kb__*" in after(c.argv, "--allowedTools") and "--strict-mcp-config" in c.argv


@pytest.mark.parametrize("tool", ["codex", "opencode", "antigravity"])
def test_other_tools_refuse_extras_for_now(tool):
    with pytest.raises(ValueError, match="extras"):
        command(tool, "read-only", extras=(Path("kb.json"),))


@pytest.mark.parametrize("access", ["edit", "git"])
def test_claude_writing_roles_cannot_merge_or_force_push(access):
    denied = after(command("claude", access).argv, "--disallowedTools")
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
    c = command("codex", "read-only")
    assert 'sandbox_mode="read-only"' in c.argv and c.argv[-1] == "-" and c.stdin == "hi"
    assert 'model_reasoning_effort="high"' in c.argv
    again = command("codex", "read-only", session="t1")
    assert again.argv[:3] == ["codex", "exec", "resume"] and again.argv[-2:] == ["t1", "-"]
    assert 'sandbox_mode="read-only"' in again.argv
    assert 'sandbox_mode="workspace-write"' in command("codex", "edit").argv
    with pytest.raises(ValueError, match="cannot block merging"):
        command("codex", "git")


def test_codex_uses_a_folder_of_its_own(steer_home):
    c = command("codex", "read-only")
    own = Path(c.env["CODEX_HOME"])
    assert own.is_dir() and own.is_relative_to(steer_home)


def opencode_rules(access: str) -> list[dict]:
    c = command("opencode", access)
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


def test_opencode_starts_without_the_personal_setup(steer_home):
    env = command("opencode", "git").env
    own = Path(env["OPENCODE_CONFIG_DIR"])
    assert own.is_dir() and own.is_relative_to(steer_home) and env["OPENCODE_DISABLE_CLAUDE_CODE"] == "1"
    assert "OPENCODE_CONFIG_DIR" not in command("opencode", "git", setup="personal").env


@pytest.mark.parametrize("access", ["edit", "git"])
def test_antigravity_only_reads(access):
    with pytest.raises(ValueError, match="read-only"):
        command("antigravity", access)


def test_antigravity_read_only_command(repo, steer_home):
    c = command("antigravity", "read-only", "line one\nline two", "c1", cwd=repo)
    assert c.argv[-1].startswith("-p=line one\nline two") and after(c.argv, "--conversation") == "c1"
    assert "app.py" not in c.argv[-1]  # a follow-up already knows the files
    assert "app.py" in command("antigravity", "read-only", cwd=repo).argv[-1]  # it has no tool to list them
    denied = json.loads(after(c.argv, "--settings"))["permissions"]["deny"]
    assert {"write_file(*)", "command(*)", "mcp(*)"} <= set(denied) and after(c.argv, "--mode") != "plan"
    assert Path(c.env["USERPROFILE"]).is_relative_to(steer_home) and c.env["HOME"] == c.env["USERPROFILE"]
    with pytest.raises(ValueError, match="too long"):
        command("antigravity", "read-only", "x" * 30_001, cwd=repo)


def antigravity_gate(repo) -> tuple[str, Path]:
    config = Path(command("antigravity", "read-only", cwd=repo).env["USERPROFILE"], ".gemini", "config")
    [group] = json.loads((config / "hooks.json").read_text())["steerme"]["PreToolUse"]
    assert group["matcher"] == "*"
    return group["hooks"][0]["command"], config


@pytest.mark.parametrize("tool, decision", [
    ("read_file", "allow"), ("search_web", "allow"),
    ("write_file", "deny"), ("edit_file", "deny"), ("run_command", "deny"), ("browser_subagent", "deny"),
    ("open_browser_url", "deny"), ("execute_browser_javascript", "deny"), ("define_subagent", "deny"),
    ("invoke_subagent", "deny"), ("schedule", "deny"), ("run_workflow", "deny"), ("swarm", "deny"),
    ("call_mcp_tool", "deny"), ("a_tool_added_next_month", "deny"),
])
def test_the_antigravity_gate_lets_only_reading_through(repo, tool, decision):
    gate, config = antigravity_gate(repo)
    done = subprocess.run(gate, shell=True, cwd=config, input=json.dumps({"toolCall": {"name": tool}}),
                          capture_output=True, text=True)
    assert json.loads(done.stdout)["decision"] == decision


def test_antigravity_does_not_start_when_its_gate_is_broken(repo, monkeypatch):
    monkeypatch.setattr(antigravity, "_GATE", "raise SystemExit(1)")
    with pytest.raises(ValueError, match="gate"):
        command("antigravity", "read-only", cwd=repo)


def step(tool: str, state: str) -> dict:
    return {"event": "step_update", "step_update": {"tool_name": tool, "state": state}}


def test_antigravity_reports_a_tool_that_got_past_the_gate(repo, monkeypatch):
    monkeypatch.setattr(antigravity, "version", lambda *a: "1")
    c = command("antigravity", "read-only", cwd=repo)
    init = {"event": "init", "init": {"tools": ["read_file"]}}
    fine = [init, step("read_file", "DONE"), step("run_command", "ERROR")]
    assert antigravity.setup(fine, c, repo, ())[1] == []
    assert "run_command" in antigravity.setup([*fine, step("run_command", "DONE")], c, repo, ())[1][0]
    config = Path(c.env["USERPROFILE"], ".gemini", "config")
    (config / "mcp_config.json").write_text("")  # it makes this empty file itself
    assert antigravity.setup(fine, c, repo, ())[1] == []
    (config / "mcp_config.json").write_text('{"mcpServers": {"my-server": {}}}')
    assert "my-server" in antigravity.setup(fine, c, repo, ())[1][0]
    (config / "mcp_config.json").write_text("{not json")
    assert "mcp_config.json" in antigravity.setup(fine, c, repo, ())[1][0]
    (config / "mcp_config.json").unlink()
    (config / "skills" / "mine").mkdir(parents=True)
    assert "mine" in antigravity.setup(fine, c, repo, ())[1][0]


CLAUDE_INIT = {"type": "system", "subtype": "init", "claude_code_version": "2", "tools": ["Read"], "skills": [],
               "mcp_servers": [], "plugins": [{"name": "agents-md", "source": "agents-md@builtin"}]}


@pytest.mark.parametrize("change, alarm", [
    ({}, None),
    ({"skills": ["my-skill"]}, "my-skill"),
    ({"mcp_servers": [{"name": "my-server"}]}, "my-server"),
    ({"plugins": [{"name": "mine", "source": "mine@market"}]}, "mine@market"),
    ({"memory_paths": {"auto": "somewhere"}}, "memory"),
])
def test_claude_says_what_it_loaded(repo, change, alarm):
    loaded, alarms = claude.setup([CLAUDE_INIT | change], base.Command([]), repo, ())
    assert loaded["version"] == "2" and loaded["tools"] == ["Read"]
    assert (alarm in alarms[0]) if alarm else alarms == []


def test_a_named_extra_is_expected_and_changes_what_loaded(repo):
    with_kb = [CLAUDE_INIT | {"mcp_servers": [{"name": "kb"}]}]
    loaded, alarms = claude.setup(with_kb, base.Command([]), repo, (Path("kb.json"),))
    assert alarms == [] and loaded != claude.setup([CLAUDE_INIT], base.Command([]), repo, ())[0]


def test_the_project_s_own_instructions_are_part_of_what_loaded(repo):
    before = claude.setup([CLAUDE_INIT], base.Command([]), repo, ())[0]
    (repo / "AGENTS.md").write_text("Be brief.")
    after_it = claude.setup([CLAUDE_INIT], base.Command([]), repo, ())[0]
    assert before["instructions"] == {} and list(after_it["instructions"]) == ["AGENTS.md"]


def test_opencode_reports_settings_from_elsewhere(repo, monkeypatch):
    c = command("opencode", "read-only", cwd=repo)
    monkeypatch.setattr(opencode, "version", lambda *a: "2")
    sources = [{"type": "directory", "path": c.env["OPENCODE_CONFIG_DIR"]}, {"type": "document"},
               {"type": "document", "path": str(repo / "opencode.json")}]
    monkeypatch.setattr(opencode, "ask", lambda *a, **k: json.dumps(sources))
    loaded, alarms = opencode.setup([], c, repo, ())
    assert alarms == [] and loaded["settings"] == ["opencode.json"]  # no folder names: they differ per working copy
    sources.append({"type": "document", "path": str(Path.home() / "opencode.json")})
    assert "opencode.json" in opencode.setup([], c, repo, ())[1][0]


def fake(monkeypatch, code: str) -> None:
    """Python stands in for the Claude CLI; the real parser reads what it prints."""
    monkeypatch.setattr(claude, "command", lambda *a: base.Command([sys.executable, "-c", code], "p"))


def result_line(init=CLAUDE_INIT, **extra) -> str:
    data = {"type": "result", "result": "done", "session_id": "s", "is_error": False, **extra}
    return f"import json; print(json.dumps({init!r})); print(json.dumps({data!r}))"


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


def test_a_personal_setup_stops_an_answer_unless_it_was_asked_for(tmp_path, monkeypatch):
    fake(monkeypatch, result_line(init=CLAUDE_INIT | {"skills": ["mine"]}))
    r = adapters.run(persona("claude"), "read-only", "p", tmp_path)
    assert not r.ok and r.error == "setup" and "mine" in r.message and r.loaded["skills"] == ["mine"]
    assert adapters.run(persona("claude", setup="personal"), "read-only", "p", tmp_path).ok


def test_an_answer_that_does_not_show_its_setup_is_not_trusted(tmp_path, monkeypatch):
    fake(monkeypatch, result_line(init={}))
    assert adapters.run(persona("claude"), "read-only", "p", tmp_path).error == "setup"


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
    monkeypatch.setattr(opencode, "setup", lambda *a: ({}, []))
    monkeypatch.setattr(opencode, "command", lambda p, access, prompt, *a: base.Command(
        [sys.executable, "-c", code, f"{p.model}#{p.effort}" if p.effort else p.model], prompt))
    r = adapters.run(persona("opencode"), "read-only", "p", tmp_path)
    assert r.ok and r.text == "ok" and r.effort_ignored
    assert "Variant unavailable" in r.raw and '"text": "ok"' in r.raw  # the record holds both starts


@pytest.mark.parametrize("name", ["builder", "careful-reviewer", "deep-planner"])
def test_a_prompt_over_the_limit_is_refused_for_every_tool(name):
    team = personas.load(Path(__file__).resolve().parents[1] / "personas")
    with pytest.raises(ValueError, match="30,000"):
        adapters.run(team.get(name), "read-only", "x" * 30_001, Path("."))


def test_antigravity_setup_accepts_real_flat_init_event(repo, monkeypatch):
    monkeypatch.setattr(antigravity, "version", lambda *a: "1")
    c = command("antigravity", "read-only", cwd=repo)
    events = base.events((FIXTURES / "antigravity-first.jsonl").read_text(encoding="utf-8"))
    loaded, alarms = antigravity.setup(events, c, repo, ())
    assert loaded is not None and alarms == []


def test_antigravity_keeps_session_id_when_cut_off_before_result():
    lines = (FIXTURES / "antigravity-first.jsonl").read_text(encoding="utf-8").splitlines()
    cut = antigravity.parse(base.events("\n".join(line for line in lines if '"event": "result"' not in line)))
    assert not cut.ok and cut.session_id == "955929b0-0021-415c-a9b8-21886b16a87b"


def test_claude_and_codex_omit_effort_when_empty(repo):
    assert "--effort" not in command("claude", "read-only", cwd=repo, effort="").argv
    assert not any("model_reasoning_effort" in a for a in command("codex", "read-only", cwd=repo, effort="").argv)


def test_json_status_400_still_checks_quota_and_model_words():
    assert base.classify(None, '{"status": 400, "message": "Your credit balance is too low"}') == "quota"
    assert base.classify(None, '{"status": 400, "message": "model_not_found"}') == "model"
    assert base.classify(None, '{"status": 400, "message": "bad input"}') == "refused"


def test_opencode_fails_on_empty_error_and_handles_null_tokens():
    events = [
        {"type": "text", "sessionID": "s", "part": {"type": "text", "text": "partial", "messageID": "m"}},
        {"type": "step_finish", "part": {"tokens": {"input": None, "output": 1, "cache": {"read": None}}}},
        {"type": "error", "error": {}},
    ]
    r = opencode.parse(events)
    assert not r.ok and r.error == "other" and r.startup_tokens == 0
