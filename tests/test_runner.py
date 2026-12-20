"""One question to one persona: when the backup is tried, and when the owner is needed."""

from __future__ import annotations

from pathlib import Path

import pytest

from steerme import adapters, personas, runner
from steerme.adapters import CallResult

TEAM = personas.load(Path(__file__).resolve().parents[1] / "personas")


def answers(monkeypatch, *results: CallResult) -> list[tuple[str, str | None]]:
    """The adapters give these results in turn. Returns who was called, and with which session."""
    seen, queue = [], list(results)

    def run(persona, access, prompt, cwd, session=None, previous=None, extras=()):
        seen.append((persona.name, session))
        return queue.pop(0)

    monkeypatch.setattr(adapters, "run", run)
    return seen


def bad(kind: str) -> CallResult:
    return CallResult(error=kind, message=f"it said {kind}")


GOOD = CallResult(text="fine", ok=True)


def call(**kwargs):
    return runner.call(TEAM, TEAM.get("builder"), "read-only", "q", Path("."), **kwargs)


def test_a_good_answer_needs_one_try(monkeypatch):
    seen = answers(monkeypatch, GOOD)
    done = call()
    assert [a.persona.name for a in done.attempts] == ["builder"] and done.result.ok
    assert not done.park and not done.warnings and seen == [("builder", None)]


@pytest.mark.parametrize("kind", ["quota", "outage", "model"])
def test_the_backup_is_tried_once(monkeypatch, kind):
    answers(monkeypatch, bad(kind), GOOD)
    done = call()
    assert [a.persona.name for a in done.attempts] == ["builder", "backup-sonnet"] and done.result.ok
    assert any("fix" in w for w in done.warnings) == (kind == "model")


@pytest.mark.parametrize("kind", ["auth", "refused", "setup"])
def test_some_errors_wait_for_the_owner(monkeypatch, kind):
    answers(monkeypatch, bad(kind))
    done = call()
    assert len(done.attempts) == 1 and done.park


@pytest.mark.parametrize("kind", ["timeout", "other", "empty"])
def test_other_failures_are_just_failures(monkeypatch, kind):
    answers(monkeypatch, bad(kind))
    done = call()
    assert len(done.attempts) == 1 and not done.park and not done.result.ok


def test_when_the_backup_fails_too_both_reasons_are_given(monkeypatch):
    answers(monkeypatch, bad("quota"), bad("outage"))
    done = call()
    assert len(done.attempts) == 2 and "quota" in done.park and "outage" in done.park


def test_the_backup_does_not_resume_the_first_tool_s_session(monkeypatch):
    seen = answers(monkeypatch, bad("quota"), GOOD)
    done = call(session="s1")
    assert seen == [("builder", "s1"), ("backup-sonnet", None)]
    assert any("earlier conversation" in w for w in done.warnings)


def test_a_backup_that_cannot_start_does_not_lose_the_first_attempt(monkeypatch):
    calls = []

    def run(persona, access, prompt, cwd, session=None, previous=None, extras=()):
        calls.append(persona.name)
        if len(calls) == 2:
            raise ValueError("this prompt is too long for Antigravity")
        return bad("quota")

    monkeypatch.setattr(adapters, "run", run)
    done = call()
    assert len(done.attempts) == 1 and done.result.error == "quota"
    assert "too long" in done.park and TEAM.get("builder").fallback in done.park
