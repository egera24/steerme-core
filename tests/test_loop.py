"""The loop end to end against a real git repo, a fake GitHub and a fake harness."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from steerme import harness, loop
from steerme.config import Caps, Check, Config, Project
from steerme.gh import MARK, Comment, Issue

KIT = Path(__file__).resolve().parents[1]


def sh(cwd: Path, *args: str) -> None:
    out = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    origin, clone = tmp_path / "origin.git", tmp_path / "clone"
    sh(tmp_path, "git", "init", "--bare", "-b", "main", str(origin))
    sh(tmp_path, "git", "clone", str(origin), str(clone))
    (clone / "app.py").write_text("X = 1\n")
    sh(clone, "git", "add", ".")
    sh(clone, "git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-m", "init")
    sh(clone, "git", "push", "origin", "main")
    return clone


class FakeGH:
    def __init__(self, issue: Issue):
        self.issue_obj, self.prs, self.pr_state = issue, [], "OPEN"

    def issue(self, repo, number):
        return self.issue_obj

    def set_state(self, issue, state):
        issue.labels = {lb for lb in issue.labels if not lb.startswith("steer:")} | {state}

    def comment(self, issue, kind, text):
        issue.comments.append(Comment(f"{MARK}{kind} -->\n{text}", ""))

    def pr(self, repo, branch):
        return {"url": "u", "state": self.pr_state, "comments": []} if self.prs else None

    def create_pr(self, repo, branch, base, title, body):
        self.prs.append((title, body))
        return "https://github.com/o/r/pull/1"

    def pr_comment(self, *a):
        pass


class FakeAgent:
    """Scripted harness: the coder writes files given by `edits`; the reviewer returns `reviews`."""

    def __init__(self, edits: list[dict[str, str]], reviews: list[str]):
        self.edits, self.reviews, self.calls = edits, reviews, []

    def __call__(self, role: harness.Role, prompt: str, cwd: Path) -> harness.Result:
        self.calls.append(role.name)
        if role.name == "planner":
            return harness.Result("1. Goal: do it\n\nPR title: feat: do it", True, 1.0, 0.1)
        if role.name == "coder":
            for path, text in (self.edits.pop(0) if self.edits else {}).items():
                (cwd / path).parent.mkdir(parents=True, exist_ok=True)
                (cwd / path).write_text(text)
            return harness.Result("done", True, 1.0, 0.2)
        return harness.Result(self.reviews.pop(0) if self.reviews else APPROVE, True, 1.0, 0.05)


APPROVE = '```json\n{"verdict": "approve", "findings": []}\n```'
BLOCK = ('```json\n{"verdict": "block", "findings": [{"severity": "blocking", "file": "app.py", '
         '"line": 1, "check": "pytest -k x", "text": "wrong"}]}\n```')
GOOD = {"app.py": "X = 2\n", "tests/test_app.py": "def test_x():\n    assert True\n"}


def make(repo: Path, tmp_path: Path, agent: FakeAgent, label: str = "steer:queued",
         check: str = "git --version"):
    project = Project(name="demo", repo="o/r", clone=repo, checks=[Check("ok", check)],
                      caps=Caps(rounds=2, review_rounds=1, usd=5, minutes=10))
    cfg = Config(projects=[project], worktree_root=tmp_path / "wt",
                 runs_log=tmp_path / "runs.jsonl", kit=KIT)
    issue = Issue("o/r", 7, "Do it", "please", {label})
    gh = FakeGH(issue)
    return loop.Runner(cfg, gh=gh, run=agent), project, issue, gh


def test_happy_path_plan_approve_pr_merge(repo, tmp_path):
    agent = FakeAgent([GOOD], [APPROVE])
    runner, project, issue, gh = make(repo, tmp_path, agent)
    assert runner.step(project, 7) == "plan-review"
    assert runner.step(project, 7) == "plan-review"  # waits for the owner
    issue.labels.add("plan-approved")
    assert runner.step(project, 7) == "pr-open"
    assert gh.prs[0][0] == "feat: do it" and "Closes #7" in gh.prs[0][1]
    assert agent.calls == ["planner", "coder", "reviewer"]
    gh.pr_state = "MERGED"
    assert runner.step(project, 7) == "done"


def test_owner_feedback_replans(repo, tmp_path):
    runner, project, issue, _ = make(repo, tmp_path, FakeAgent([], []))
    runner.step(project, 7)
    issue.comments.append(Comment("use a dict instead", ""))
    assert runner.step(project, 7) == "plan-review"
    assert sum(1 for c in issue.comments if c.kind == "plan") == 2


def test_guard_failure_feeds_back_then_passes(repo, tmp_path):
    agent = FakeAgent([{"app.py": "X = 3\n"}, GOOD], [APPROVE])  # round 1 has no test
    runner, project, issue, _ = make(repo, tmp_path, agent, label="steer:plan-review")
    issue.labels.add("plan-approved")
    assert runner.step(project, 7) == "pr-open"
    assert agent.calls == ["coder", "coder", "reviewer"]


def test_failing_check_parks_after_rounds(repo, tmp_path):
    agent = FakeAgent([GOOD, GOOD], [])
    runner, project, issue, _ = make(repo, tmp_path, agent, label="steer:plan-review",
                                     check="git definitely-not-a-command")
    issue.labels.add("plan-approved")
    assert runner.step(project, 7) == "parked"
    assert "still failing after 2 rounds" in issue.comments[-1].body
    assert agent.calls == ["coder", "coder"]


def test_review_block_gets_one_fix_round_then_parks(repo, tmp_path):
    agent = FakeAgent([GOOD, {"app.py": "X = 4\n", "tests/test_app.py": "def test_y(): pass\n"}],
                      [BLOCK, BLOCK])
    runner, project, issue, _ = make(repo, tmp_path, agent, label="steer:plan-review")
    issue.labels.add("plan-approved")
    assert runner.step(project, 7) == "parked"
    assert agent.calls == ["coder", "reviewer", "coder", "reviewer"]


def test_unevidenced_block_is_advisory():
    blocking, advisory, ok = loop.parse_review(
        '```json\n{"findings": [{"severity": "blocking", "text": "I dislike this"}]}\n```')
    assert ok and blocking == [] and len(advisory) == 1


def test_cost_cap_parks(repo, tmp_path):
    runner, project, issue, _ = make(repo, tmp_path, FakeAgent([GOOD], []),
                                     label="steer:plan-review")
    project.caps.usd = 0.1  # the coder run alone reports $0.20
    issue.labels.add("plan-approved")
    assert runner.step(project, 7) == "parked"
    assert "cost cap" in issue.comments[-1].body


def test_reviewer_same_vendor_refused(tmp_path):
    (tmp_path / "roles.yaml").write_text(
        "roles:\n" + "".join(f"  {r}: {{vendor: x, cmd: [echo]}}\n" for r in harness.ROLES))
    with pytest.raises(ValueError, match="different vendor"):
        harness.load_roles(tmp_path / "roles.yaml")
