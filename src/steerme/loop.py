"""The outer loop: one issue's state (its steer:* label) decides the next step.

queued → planning → plan-review →(owner: plan-approved)→ coding ⇄ checking → reviewing → pr-open →(owner merges)→ done
Any cap hit → parked. An owner comment wakes a waiting task: re-plan, or rework with the comment as direction.
"""

from __future__ import annotations

import json
import re
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from steerme import guard, harness, runlog
from steerme.config import Config, Project
from steerme.gh import GitHub, Issue
from steerme.worktree import Worktree

STATES = ["queued", "planning", "plan-review", "coding", "checking", "reviewing", "pr-open",
          "parked", "done"]
LABELS = [f"steer:{s}" for s in STATES] + ["plan-approved"]
MAX_DIFF = 60_000


class Parked(Exception):
    pass


@dataclass
class Budget:
    caps: object
    start: float = field(default_factory=time.monotonic)
    usd: float = 0.0
    runs: list[str] = field(default_factory=list)

    def spend(self, result: harness.Result, what: str) -> None:
        self.usd += result.cost_usd or 0.0
        self.runs.append(f"{what}: {'ok' if result.ok else 'failed'}, {result.seconds:.0f}s"
                         + (f", ${result.cost_usd:.2f}" if result.cost_usd else ""))

    def check(self) -> None:
        minutes = (time.monotonic() - self.start) / 60
        if self.usd > self.caps.usd:
            raise Parked(f"cost cap hit: ${self.usd:.2f} > ${self.caps.usd:.2f}")
        if minutes > self.caps.minutes:
            raise Parked(f"time cap hit: {minutes:.0f} min > {self.caps.minutes:.0f} min")


def parse_review(text: str) -> tuple[list[dict], list[dict], bool]:
    """(blocking, advisory, parsed). A block without file+line+check is only advisory (RULES #4)."""
    blocks = re.findall(r"```json\s*(\{.*?\})\s*```", text, re.S)
    try:
        data = json.loads(blocks[-1]) if blocks else json.loads(text.strip())
    except (json.JSONDecodeError, ValueError):
        return [], [], False
    blocking, advisory = [], []
    for f in data.get("findings", []):
        evidenced = f.get("file") and f.get("line") and f.get("check")
        (blocking if f.get("severity") == "blocking" and evidenced else advisory).append(f)
    return blocking, advisory, True


def fmt_findings(findings: list[dict]) -> str:
    return "\n".join(
        f"- `{f.get('file', '?')}:{f.get('line', '?')}` {f.get('text', '')}"
        + (f" (check: {f['check']})" if f.get("check") else "") for f in findings
    ) or "- none"


def verify(project: Project, wt: Worktree, cwd: Path) -> tuple[str, str]:
    """Test-guard, then the project checks. Returns (failure text or "", pass summary)."""
    problems = guard.check(wt.diff_names(), wt.diff(), project.protected, project.test_paths)
    if problems:
        return "The test-guard refused the change:\n" + "\n".join(
            f"- {p}" for p in problems), ""
    summary = []
    for c in project.checks:
        try:
            out = subprocess.run(c.run, shell=True, cwd=cwd, capture_output=True, text=True,
                                 encoding="utf-8", errors="replace",
                                 timeout=c.timeout_min * 60, check=False)
            code, text = out.returncode, out.stdout + out.stderr
        except subprocess.TimeoutExpired:
            code, text = -1, f"timed out after {c.timeout_min} min"
        if code != 0:
            return f"Check `{c.name}` (`{c.run}`) failed:\n```\n{text[-3000:]}\n```", ""
        summary.append(f"- {c.name}: pass (`{c.run}`)")
    return "", "\n".join(summary) or "- no checks configured"


class Runner:
    def __init__(self, cfg: Config, gh: GitHub | None = None,
                 run: Callable[..., harness.Result] = harness.run):
        self.cfg = cfg
        self.gh = gh or GitHub()
        self.run_role = run
        self.roles = harness.load_roles(cfg.kit / "roles.yaml")
        self.prompts = cfg.kit / "prompts"
        self.version = runlog.prompt_version()

    # -- dispatch ------------------------------------------------------------------------------
    def step(self, project: Project, number: int) -> str:
        issue = self.gh.issue(project.repo, number)
        state = (issue.state or "").removeprefix("steer:")
        try:
            if state in ("queued", "planning"):
                self.plan(project, issue, [])
            elif state == "plan-review":
                if "plan-approved" in issue.labels:
                    self.build(project, issue, "")
                elif feedback := issue.owner_comments_after(issue.last("plan")):
                    self.plan(project, issue, feedback)
            elif state in ("coding", "checking", "reviewing"):  # interrupted run: keep the work
                self.build(project, issue, "Continue: the previous run was interrupted.")
            elif state == "pr-open":
                self.watch_pr(project, issue)
            elif state == "parked":
                if feedback := issue.owner_comments_after(issue.last("parked")):
                    if "plan-approved" in issue.labels:
                        self.build(project, issue, "\n\n".join(feedback))
                    else:
                        self.plan(project, issue, feedback)
        except Parked as why:
            self.park(project, issue, str(why))
        return (issue.state or "").removeprefix("steer:")

    # -- planning ------------------------------------------------------------------------------
    def plan(self, project: Project, issue: Issue, feedback: list[str]) -> None:
        self.gh.set_state(issue, "steer:planning")
        prompt = harness.render(
            self.prompts, "planner", title=issue.title, body=issue.body,
            feedback="\n\n".join(feedback) or "(none)",
            checks="\n".join(f"- {c.name}: `{c.run}`" for c in project.checks) or "(none)",
        )
        result = self._run(project, issue, "planner", prompt, project.clone)
        if not result.ok:
            raise Parked(f"planner failed: {result.text[-500:]}")
        self.gh.comment(issue, "plan", result.text.strip() + (
            "\n\n---\nAdd the `plan-approved` label to start coding, or comment to change the plan."))
        self.gh.set_state(issue, "steer:plan-review")

    # -- building ------------------------------------------------------------------------------
    def build(self, project: Project, issue: Issue, direction: str) -> None:
        wt = Worktree(project.clone, self.cfg.worktree_root, project.name, issue.number,
                      project.base)
        cwd = wt.prepare()
        plan = issue.comments[issue.last("plan")].body if issue.last("plan") >= 0 else ""
        budget = Budget(project.caps)
        feedback, advisory, parsed = "", [], True
        for review_round in range(project.caps.review_rounds + 1):
            checks_out = self._code_until_green(project, issue, wt, cwd, plan, direction,
                                                feedback, budget)
            self.gh.set_state(issue, "steer:reviewing")
            diff = wt.diff()
            prompt = harness.render(self.prompts, "reviewer", title=issue.title, body=issue.body,
                                    diff=diff[:MAX_DIFF] + ("\n[diff truncated]"
                                                            if len(diff) > MAX_DIFF else ""))
            result = self._run(project, issue, "reviewer", prompt, cwd, budget)
            blocking, advisory, parsed = parse_review(result.text)
            if not blocking:
                break
            if review_round == project.caps.review_rounds:
                raise Parked("review still blocks after the fix round:\n" + fmt_findings(blocking))
            feedback = "The independent reviewer blocked the change:\n" + fmt_findings(blocking)
        self._open_pr(project, issue, wt, plan, checks_out, advisory, parsed, budget)

    def _code_until_green(self, project: Project, issue: Issue, wt: Worktree, cwd: Path,
                          plan: str, direction: str, feedback: str, budget: Budget) -> str:
        for round_no in range(1, project.caps.rounds + 1):
            self.gh.set_state(issue, "steer:coding")
            prompt = harness.render(self.prompts, "coder", title=issue.title, body=issue.body,
                                    plan=plan, direction=direction or "(none)",
                                    feedback=feedback or "(none)")
            result = self._run(project, issue, "coder", prompt, cwd, budget)
            self.gh.set_state(issue, "steer:checking")
            changed = wt.commit_all(f"steer: #{issue.number} round {round_no}")
            if not result.ok:
                failure = f"The coder run failed:\n{result.text[-3000:]}"
            elif not changed:
                failure = "No changes were made on the branch."
            else:
                failure, checks_out = self._verify(project, wt, cwd)
                if not failure:
                    return checks_out
            feedback = failure
            budget.check()
        raise Parked(f"still failing after {project.caps.rounds} rounds:\n{feedback[-1500:]}")

    def _verify(self, project: Project, wt: Worktree, cwd: Path) -> tuple[str, str]:
        return verify(project, wt, cwd)

    def _open_pr(self, project: Project, issue: Issue, wt: Worktree, plan: str, checks_out: str,
                 advisory: list[dict], parsed: bool, budget: Budget) -> None:
        wt.push()
        review = fmt_findings(advisory) if parsed else "- the reviewer's output could not be parsed"
        report = (f"## Checks\n{checks_out}\n\n## Review ({self.roles['reviewer'].vendor}, "
                  f"advisory)\n{review}\n\n## Runs\n" + "\n".join(f"- {r}" for r in budget.runs)
                  + f"\n\nCost: ${budget.usd:.2f} · prompts `{self.version}`")
        pr = self.gh.pr(project.repo, wt.branch)
        if pr and pr["state"] == "OPEN":
            self.gh.pr_comment(project.repo, wt.branch, "update", report)
            url = pr["url"]
        else:
            m = re.search(r"^PR title:\s*(.+)$", plan, re.M)
            title = m.group(1).strip().strip("`") if m else f"chore: {issue.title}"
            url = self.gh.create_pr(project.repo, wt.branch, project.base, title,
                                    f"Closes #{issue.number}\n\n{report}")
        self.gh.comment(issue, "pr", f"PR ready for your review and merge: {url}")
        self.gh.set_state(issue, "steer:pr-open")

    # -- after the PR --------------------------------------------------------------------------
    def watch_pr(self, project: Project, issue: Issue) -> None:
        wt = Worktree(project.clone, self.cfg.worktree_root, project.name, issue.number,
                      project.base)
        pr = self.gh.pr(project.repo, wt.branch)
        if pr is None:
            raise Parked("the PR for this issue no longer exists")
        if pr["state"] == "MERGED":
            self.gh.set_state(issue, "steer:done")
            wt.remove()
            return
        if pr["state"] == "CLOSED":
            raise Parked("the PR was closed without merging")
        last = max((i for i, c in enumerate(pr["comments"]) if c.kind), default=-1)
        asks = [c.body for c in pr["comments"][last + 1 :] if c.kind is None]
        asks += issue.owner_comments_after(issue.last("pr"))
        if asks:
            self.build(project, issue, "The owner asked for changes:\n\n" + "\n\n".join(asks))

    # -- helpers -------------------------------------------------------------------------------
    def park(self, project: Project, issue: Issue, why: str) -> None:
        self.gh.comment(issue, "parked", f"**Parked.** {why}\n\nComment here to continue "
                        "(with the plan approved, your comment becomes the coder's direction).")
        self.gh.set_state(issue, "steer:parked")
        runlog.append(self.cfg.runs_log, project=project.name, issue=issue.number,
                      event="parked", reason=why.splitlines()[0][:200])

    def _run(self, project: Project, issue: Issue, role: str, prompt: str, cwd: Path,
             budget: Budget | None = None) -> harness.Result:
        r = self.roles[role]
        result = self.run_role(r, prompt, cwd)
        runlog.append(self.cfg.runs_log, project=project.name, issue=issue.number, role=role,
                      vendor=r.vendor, harness=r.label, prompts=self.version, ok=result.ok,
                      seconds=round(result.seconds, 1), cost_usd=result.cost_usd)
        if budget:
            budget.spend(result, role)
            budget.check()
        return result
