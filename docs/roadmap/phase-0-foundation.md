# Phase 0: Foundation

**Status:** done · **Depends on:** nothing · **Blocks:** repo, rules, way of working

## Goal

Get the repo ready for phase-by-phase work:
- a clean `main` that holds this roadmap;
- agent instructions that point every session at the protocol;
- rules updated to the 2026-12-08 decisions;
- the Prefect prototype kept safe.

## Where we start (2026-12-08)

- `main` = 3cf25c2, the v2 thin GitHub-label runner (14 tests; the prototype branch has 17).
- Branch `prototype/prefect` has **uncommitted** work: `flow.py`, `judge.md`, `test_flow.py`, edits in `cli.py`,
  `config.py`, `harness.py`, `loop.py`, `roles.yaml` and `pyproject.toml`. `src/` totals 1,021 lines.
- This roadmap (`docs/roadmap/`), `AGENTS.md` and `CLAUDE.md` were written into that working tree as new files on
  2026-12-08 and still need to reach `main`.

## Discuss first

1. **Prefect prototype:** commit it on `prototype/prefect` and keep the branch as a reference, or delete it?
   *Rec:* commit and keep it. Some parts are reusable: `verify()` extracted from `loop.py`, the council
   planner/judge flow, and `deliver: local`.
   Answer: commit and keep it (2026-12-08). Done: commit 46c3142, pushed to `origin/prototype/prefect`.
2. **Reusable bits to bring to `main` now:** the `verify()` extraction and the council roles in `roles.yaml`, or
   nothing?
   *Rec:* nothing now. Phase 2 replaces `roles.yaml` and phase 7 builds the council; they take what they need then.
   Answer: nothing now (2026-12-08).
3. **Branches for SteerMe's own development:** one branch per phase (`phase/<N>-<slug>`), a PR to `main`, and the
   owner merges?
   *Rec:* yes. Small fixes between phases use `fix/<slug>`.
   Answer: yes (2026-12-08).
4. **CI for steerme-core itself:** add a GitHub Actions job (pytest + ruff) and require it on `main`?
   *Rec:* yes. Every later phase then has a safety net.
   Finding (2026-12-08): GitHub refuses branch protection and rulesets on this private repo without GitHub Pro (HTTP
   403), so the check can't be *required* on the current plan. Revised *Rec:* add the job, don't require it; the
   owner merges only when it's green.
   Owner asked about going public (2026-12-08): that would allow a required check for free. A pattern scan of the
   history found no keys or passwords; the owner's name and email, project names and docs would become visible.
   Answer: go public, add the CI job and require it on `main` (2026-12-08). The owner changes the visibility.
5. **RULES.md update:**
   - #8 (800-line budget) becomes "no line budget; every phase ends with a real lab run and green tests";
   - #1 drops the `plan-approved` label wording, since approvals move to the local store in phase 3.

   *Rec:* yes, both.
   Answer: yes, both (2026-12-08). #8's freeze on new additions goes too. Edited during the build.
6. **The label runner during the transition:** keep `steer once` / `steer run` working until phase 5 replaces
   them, then delete them?
   *Rec:* yes. It's the only working end-to-end path until then.
   Answer: remove it now, against the rec (2026-12-08). Remove `steer labels/once/run/status`, the `Runner` class and
   label states, the issue/label parts of `gh.py` and their tests. Keep the reusable pieces: agent calls, worktrees,
   test-guard, checks, review parsing, caps and PR creation, each still tested. No end-to-end run until the new
   pipeline provides one.
7. **Lab repo state:** PR #5 (subtract) is open and the old worktrees remain. Merge or close #5, then clean the
   worktrees, before phase 1?
   *Rec:* the owner merges or closes #5; the agent then removes `~/.steer/wt/lab-*`.
   Answer: close it (2026-12-08). Done: PR #5 closed, both worktrees removed, local branches kept.
8. **Strangers' comments on public repos** (found 2026-12-08): the label runner treats every comment without a steer
   marker as the owner's (`src/steerme/gh.py`, no author check), and `agent-delivery-lab` is public. Anyone could
   steer the coder there while `steer run` is polling.
   *Rec:* until fixed, don't leave `steer run` running; fix it on `fix/owner-comments-only` after phase 0.
   Answer: settled by Q6, the code is removed in this phase (2026-12-08). Don't run `steer run` before that merges.
   The author check is noted in phase 5.

### Grill before the build (owner asked, 2026-12-08)

G1. **The stop rule:** the v2 decision (2026-12-08) set 10 merged PRs on PulseDeck by 2026-12-22, with nothing new
    until then. The roadmap puts that trial after phase 5, with no date, and Q6 removes the runner that could do it.
    *Rec:* reopen Q6: keep the runner, use it on real work while building (private repos only, or check the comment
    author first).
    Answer: still remove it (2026-12-08). Q6 stands, so the 2026-12-22 bar can't be met.
G2. **What replaces the 2026-12-22 bar?**
    *Rec:* one lab change goes from intake to merged through the new pipeline by 2027-01-05; if it doesn't, stop
    building and cut scope with the owner. The 10-merged-PRs trial then follows.
    Answer: no deadline, against the rec (2026-12-08).
G3. **Who checks SteerMe's own code before the owner merges?** The owner doesn't read diffs, and tests only cover
    what the author thought to test.
    *Rec:* every phase and fix PR gets a review by a different vendor's AI in a fresh session (as RULES #2), with its
    findings in plain words in the PR.
    Answer: yes, always (2026-12-08). Applies from this phase's PR; added to build steps 5 and 7.
G4. **"Only the owner merges" is a promise, not a lock:** agent sessions use the owner's GitHub login, so branch
    protection can't tell them apart.
    *Rec:* now, require a PR and the green CI check on `main`, with no admin bypass and no force push. Give agents a
    separate, limited login in phase 2.
    Answer: yes (2026-12-08). Protection is in build step 7; the agent login is phase 2, question 10.

## Build steps

1. ~~Commit and push the prototype.~~ Done (46c3142).
2. ~~Close lab PR #5 and remove the lab worktrees.~~ Done.
3. Branch `phase/0-foundation` from `main`, carrying `docs/roadmap/`, `AGENTS.md` and `CLAUDE.md`.
4. Remove the label runner (Q6), tests first: move the tests and fake-agent helpers for the kept pieces out of
   `tests/test_loop.py`, then delete the removed code and its tests. Point the README session protocol at the new
   test file.
5. Update RULES.md (#1, #8), the README (no label flow, no budget, link to the roadmap) and CHANGELOG. Add the
   other-vendor review of every PR to the roadmap session protocol (G3).
6. Add `.github/workflows/ci.yml` (uv, pytest, ruff).
7. Commit and open a PR (owner's OK). Run the other-vendor review and put its findings in the PR (G3). Once CI has
   run, protect `main` (owner's OK): require a PR and the CI check, no admin bypass, no force push, no deletion. The
   owner merges.

## Done when

- `main` has the roadmap, `AGENTS.md`, `CLAUDE.md` and the updated RULES.md, and CI is green on the PR.
- The label runner is gone; tests and ruff are green.
- `steerme-core` is public and `main` requires the CI check.
- The prototype exists on the remote branch `prototype/prefect`.
- The lab repo has no stale worktrees or open steer PRs.

No lab run in this phase: after step 4 there is no pipeline to run.

## Out of scope

Any runner code change other than removing the label runner (Q6).

## Log

- 2026-12-08: roadmap drafted (planning session); nothing committed.
- 2026-12-08: discussion started. Q1 answered; prototype committed (46c3142) and pushed, 17 tests and ruff green.
  Next: Q2–Q7. Build step 1 is done.
- 2026-12-08: all questions answered; lab cleaned; the owner made the repo public. Build steps refined. Next: owner
  approves them, then step 3.
- 2026-12-08: grilled (G1–G4), approved, built (steps 3–6) on `phase/0-foundation`, uncommitted. 28 tests and ruff
  green locally. Differences from the steps: the fake-agent helper was dropped rather than moved (nothing uses it
  without the loop; it is in git history), `runlog.py` went with the runner, and RULES #7 now says "database"
  instead of `runs.jsonl`. Next: step 7 (owner's OK to commit and open the PR).
- 2026-12-08: PR #1 open, `checks` green. Codex review: approve, two advisory notes (a local folder path in
  `AGENTS.md`; the whiteboard link, which opens only for the owner). Next: protect `main` (owner's OK), owner merges.
- 2026-12-08: `main` protected (PR + `checks` required, applies to admins, no force push or deletion). Marked done in
  PR #1 itself, so this takes effect when the owner merges it. Next: phase 1.
