# Phase 5: Gatekeeper (PR + CI → you merge)

**Status:** not started · **Depends on:** 4c · **Stages:** Gatekeeper (PR + CI · you merge) · retire the label runner ·
docs/release

## Goal

The green integration branch becomes one PR to `main`:
- its body holds the one-screen summary, the reviewer findings, a demo script, token stats and the risk flags;
- the runner watches CI and gives the builder up to 2 fix rounds;
- the owner merges;
- after the merge the runner cleans up and marks the change `merged`.

The old GitHub-label runner is deleted. Then the **checkpoint**: start the 10-merged-PRs trial on a real project.

## Already decided

- PR body: summary, reviewer findings, demo script, token stats. If CI is red, up to 2 fix rounds, then park.
- The owner reads the diff only when it's flagged (sensitive paths, >~300 lines / >~10 files, reviewer unsure or
  max rounds).
- Only the owner merges. The runner opens PRs but never merges.

## Discuss first

### Gatekeeper: PR + CI

1. **PR body layout:**
   1. What changed and why (≤5 lines, plain words);
   2. Acceptance criteria ✓ with their tests;
   3. ⚠ Read-this flags (if any) with the files;
   4. Reviewer findings (advisory);
   5. How to try it (a demo script);
   6. Stats (calls, tokens in/out/cache, rounds, interventions);
   7. Links to `.steer/<id>/`.

   *Rec:* this order. A non-coder reads 1–3 and decides.
   From [phase 4b](phase-4b-planitarium-to-assembler.md), question 36 (owner, 2026-12-14): answer templates in two tones, technical and for laypersons. The PR text
   is one of the candidates.
   Answer: _open_
2. **PR title and version:** a conventional-commit title (`feat: …`, `fix: …`) so `release.yml` can bump the
   project version?
   *Rec:* yes. It's already in the project templates.
   Answer: _open_
3. **Watching CI:** poll `gh pr checks` every N seconds while the runner is up, or check on each `steer run`
   tick?
   *Rec:* check on each tick (as `watch_pr` does today) with a 60 s poll.
   Answer: _open_
4. **Owner's PR comments:** a comment on the PR → a rework round with the comment as direction (the existing
   behaviour)?
   *Rec:* keep it. Each comment counts as an intervention.
   Note (2026-12-08): the old runner didn't check who wrote a comment. Only the owner's account may direct the
   builder, especially on public repos.
   Answer: _open_
5. **Docs update:** must the builder update README/CHANGELOG when behaviour changes? Is that a planner task or a
   PR-step task?
   *Rec:* a planner rule — any user-visible change adds a docs task to the last group. The reviewer checks it.
   Answer: _open_

### Gatekeeper: you merge (and after)

6. **After the merge:**
   - mark the change `merged`;
   - delete the group branches + worktrees and the remote `steer/<id>` (GitHub can auto-delete it);
   - write a short summary to the store.

   *Rec:* as listed. The AIMEMS write is phase 8 (Sage).
   Answer (2026-12-13, owner, in part): **the local `steer/<id>` branch and its working folder are deleted too**, once the
   change is merged and everything is fine. *Rec* for "fine": GitHub says the PR is merged and nothing in the folder is
   uncommitted. Still open: that check and the rest of the list.
7. **Retire the label runner:** delete the `steer:*` label flow (`gh.py` label parts, `loop.py` label state,
   `steer labels`) and keep `gh.py` for PRs only?
   *Rec:* yes. RULES.md #1 wording is updated to match.
   Answer: already done in phase 0 (2026-12-08). Skip the deletion parts of the Goal, build steps and *Done when*.

### Checkpoint (after this phase)

8. **Which real project for the 10-merged-PRs trial, and what counts:** any merged steer PR, or only ones that
   needed ≤1 extra intervention?
   *Rec:* any merged PR counts. The interventions per PR are reported alongside.
   Answer: _open_
9. **CI template for a new project** (added 2026-12-10 from phase 3, question 15): `steer init` (built in phase 3)
   makes a repo with no CI (`templates/project/.github/workflows/` already has a `ci.yml` and `release.yml` from the
   label runner). Which starter CI workflow does it add, and how is it picked for the project's language?
   *Rec:* a small template per common stack (tests + lint), added by `steer init` once the first change has picked
   the stack.
   Answer: _open_

## Build steps (draft)

1. Template `templates/pr-body.md`; demo-script prompt section in the reviewer or summary call.
2. Tests: PR body rendering from store data; CI-red → fix rounds → park; post-merge cleanup.
3. `src/steerme/ship.py`; slim `gh.py` down to PR functions; delete the label code and its tests.
4. Update README (new flow), RULES.md and CHANGELOG; bump VERSION to 0.3.0.
5. Lab run: `steer new` → … → PR → owner merges → `merged`, with only the owner's approvals as interventions.

## Done when

- One lab change goes from the Initial Prompt to merged with no manual fixes.
- The label runner code is gone; the README describes the new flow; tests are green.
- The checkpoint project is chosen and its `.steer.yaml` is in place.

## Out of scope

The dashboard (phase 6) and AIMEMS learning (phase 8).

## Log

- 2026-12-08: drafted.
