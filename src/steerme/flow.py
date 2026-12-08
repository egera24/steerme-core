"""PROTOTYPE: the steer loop as a Prefect flow. State stays local in Prefect's SQLite store, the Prefect UI draws
the run graph, and the owner approves through UI forms instead of GitHub labels.

    plan (or council: planner + planner_b → judge) → [owner approves plan] → prepare worktree
    → code round N ⇄ checks round N → review → (block: one fix pass) → [owner accepts] → deliver (PR or local merge)
"""

from __future__ import annotations

import re
from pathlib import Path

from prefect import flow, get_run_logger, task
from prefect.artifacts import create_markdown_artifact
from prefect.cache_policies import NO_CACHE
from prefect.flow_runs import pause_flow_run
from prefect.input import RunInput
from prefect.runtime import flow_run
from prefect.states import Completed, Failed

from steerme import config, harness, loop, runlog
from steerme.gh import GitHub
from steerme.worktree import Worktree, git

WEEK = 7 * 24 * 3600


class Decision(RunInput):
    approve: bool = True
    comment: str = ""


def _load(config_path: str, name: str):
    cfg = config.load(Path(config_path))
    project = next((p for p in cfg.projects if p.name == name), None)
    if project is None:
        raise ValueError(f"unknown project {name!r}")
    return cfg, project, harness.load_roles(cfg.kit / "roles.yaml")


@task(task_run_name="{step}", cache_policy=NO_CACHE)
def agent(step: str, role: harness.Role, prompt: str, cwd: Path, log_path: Path, ref: str) -> harness.Result:
    """One headless agent run; shows as one box in the run graph."""
    result = harness.run(role, prompt, cwd)
    runlog.append(log_path, ref=ref, role=role.name, vendor=role.vendor, harness=role.label,
                  prompts=runlog.prompt_version(), ok=result.ok, seconds=round(result.seconds, 1),
                  cost_usd=result.cost_usd)
    get_run_logger().info("%s: %s in %.0fs%s", step, "ok" if result.ok else "FAILED", result.seconds,
                          f", ${result.cost_usd:.2f}" if result.cost_usd else "")
    if not result.ok:
        raise loop.Parked(f"{step} failed: {result.text[-500:]}")
    return result


@task(task_run_name="prepare worktree", cache_policy=NO_CACHE)
def prepare(wt: Worktree) -> Path:
    return wt.prepare()


@task(task_run_name="checks round {round_no}", cache_policy=NO_CACHE)
def checks(project: config.Project, wt: Worktree, cwd: Path, round_no: str) -> tuple[str, str]:
    if not wt.commit_all(f"steer: round {round_no}"):
        return "No changes were made on the branch.", ""
    failure, summary = loop.verify(project, wt, cwd)
    get_run_logger().info("checks round %s: %s", round_no, "pass" if not failure else failure.splitlines()[0])
    return failure, summary


@task(task_run_name="deliver ({how})", cache_policy=NO_CACHE)
def deliver(how: str, project: config.Project, wt: Worktree, title: str, report: str) -> str:
    if how == "local":
        current = git(project.clone, "branch", "--show-current").strip()
        if current != project.base or git(project.clone, "status", "--porcelain").strip():
            raise loop.Parked(f"local merge needs a clean `{project.base}` checkout in {project.clone}")
        git(project.clone, "merge", "--no-ff", "-m", title, wt.branch)
        return f"merged {wt.branch} into local {project.base}"
    wt.push()
    return GitHub().create_pr(project.repo, wt.branch, project.base, title, report)


def ask(question: str) -> Decision:
    """Pause the run until the owner answers the form in the Prefect UI."""
    get_run_logger().info("WAITING FOR YOU: open this run in the Prefect UI and press Resume")
    return pause_flow_run(wait_for_input=Decision.with_initial_data(description=question), timeout=WEEK)


@flow(name="steer", flow_run_name="{project}: {title}", log_prints=True)
def steer_flow(project: str, title: str, body: str = "", council: bool = False, config_path: str = ""):
    cfg, proj, roles = _load(config_path, project)
    ref = f"{project}/{flow_run.get_id()}"
    task_id = "f-" + str(flow_run.get_id())[:8]
    base = dict(title=title, body=body or "(no description)",
                checks="\n".join(f"- {c.name}: `{c.run}`" for c in proj.checks) or "(none)")

    def run(step, role, prompt, cwd):
        return agent(step, roles[role], prompt, cwd, cfg.runs_log, ref)

    try:
        # 1. plan, until the owner approves it
        feedback: list[str] = []
        while True:
            prompt = harness.render(cfg.kit / "prompts", "planner", feedback="\n\n".join(feedback) or "(none)", **base)
            if council:
                a = agent.submit("plan A (planner)", roles["planner"], prompt, proj.clone, cfg.runs_log, ref)
                b = agent.submit("plan B (planner_b)", roles["planner_b"], prompt, proj.clone, cfg.runs_log, ref)
                plan = run("judge: final plan", "judge", harness.render(
                    cfg.kit / "prompts", "judge", plan_a=a.result().text, plan_b=b.result().text, **base),
                    proj.clone).text
            else:
                plan = run("plan", "planner", prompt, proj.clone).text
            create_markdown_artifact(plan, key=f"plan-{task_id}", description="The plan to approve")
            decision = ask(f"## Plan\n\n{plan}\n\n---\nKeep **approve** ticked to start coding, or untick it "
                           "and write what to change in **comment**.")
            if decision.approve:
                break
            feedback.append(decision.comment or "Please revise the plan.")
            if len(feedback) > 3:
                return Failed(message="parked: the plan was rejected 4 times")

        # 2. build: code ⇄ checks, then an independent review, until the owner accepts
        wt = Worktree(proj.clone, cfg.worktree_root, proj.name, task_id, proj.base)
        cwd = prepare(wt)
        direction, budget = "", loop.Budget(proj.caps)
        for cycle in range(3):  # the first build plus at most two owner-directed reworks
            summary, advisory, fix = "", [], ""
            for review_round in range(proj.caps.review_rounds + 1):
                for round_no in range(1, proj.caps.rounds + 1):
                    n = f"{cycle + 1}.{review_round + 1}.{round_no}"
                    r = run(f"code round {n}", "coder", harness.render(
                        cfg.kit / "prompts", "coder", plan=plan, direction=direction or "(none)",
                        feedback=fix or "(none)", **base), cwd)
                    budget.spend(r, "coder")
                    budget.check()
                    fix, summary = checks(proj, wt, cwd, n)
                    if not fix:
                        break
                else:
                    raise loop.Parked(f"still failing after {proj.caps.rounds} rounds:\n{fix[-1500:]}")
                diff = wt.diff()
                r = run(f"review {cycle + 1}.{review_round + 1}", "reviewer", harness.render(
                    cfg.kit / "prompts", "reviewer", diff=diff[: loop.MAX_DIFF], **base), cwd)
                budget.spend(r, "reviewer")
                blocking, advisory, _ = loop.parse_review(r.text)
                if not blocking:
                    break
                fix = "The independent reviewer blocked the change:\n" + loop.fmt_findings(blocking)
            else:
                raise loop.Parked("review still blocks after the fix round:\n" + loop.fmt_findings(blocking))

            stat = git(cwd, "diff", "--stat", f"origin/{proj.base}...HEAD")
            report = (f"## Changes\n```\n{stat}\n```\n## Checks\n{summary}\n\n## Review "
                      f"({roles['reviewer'].vendor}, advisory)\n{loop.fmt_findings(advisory)}\n\n"
                      f"Cost so far: ${budget.usd:.2f} · branch `{wt.branch}` · worktree `{cwd}`")
            create_markdown_artifact(report, key=f"result-{task_id}", description="Ready for your decision")
            decision = ask(f"{report}\n\n---\nKeep **approve** ticked to deliver ({proj.deliver}), or untick it "
                           "and write what to change in **comment** (empty comment = stop here).")
            if decision.approve:
                m = re.search(r"^PR title:\s*(.+)$", plan, re.M)
                pr_title = m.group(1).strip().strip("`") if m else f"chore: {title}"
                done = deliver(proj.deliver, proj, wt, pr_title, report)
                return Completed(message=done)
            if not decision.comment:
                return Failed(message=f"stopped by the owner; the work stays on {wt.branch}")
            direction = "The owner asked for changes:\n\n" + decision.comment
        return Failed(message="parked: three build cycles without acceptance")
    except loop.Parked as why:
        get_run_logger().error("PARKED: %s", why)
        return Failed(message=f"parked: {why}")
