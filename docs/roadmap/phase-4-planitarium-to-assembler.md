# Phase 4: Planitarium → Decomposer → Forge → Guardian → Assembler

**Status:** not started · **Depends on:** 3 · **Stages:** Planitarium (you approve the plan) · Decomposer · Forge ·
Guardian · Assembler

## Goal

From an approved Charter:
1. Produce a plan of tasks in task groups.
2. Get the owner's approval.
3. Build each group on its own branch, with a code ⇄ checks loop and a cross-vendor review.
4. Merge the groups into the integration branch.
5. Run the full and end-to-end checks there, and confirm every acceptance criterion has its test.

Groups run **one after another** in this phase; parallel comes in phase 8.

## Already decided

- One branch per task group (one session = one branch), cut from the integration branch `steer/<id>`.
- Unit + smoke run in every coding round; end-to-end runs once on the integration branch.
- The reviewer is a different vendor and sees the Charter ACs + the group diff, with a fresh context. A blocking
  finding needs evidence.
- Caps park the task. Plan files live in `.steer/<id>/`.
- The Planitarium council is phase 7; here there's a single planner.

## Discuss first

### Stage: Planitarium

1. **Plan format (`plan.md` + `plan.json`):**
   - the approach in a few lines;
   - tasks (id, title, files likely touched, ACs covered, test to add, depends on);
   - groups (name, tasks, why together);
   - risks.

   *Rec:* Markdown for the owner, JSON for the runner, written in one call. Every AC must be covered by at least
   one task, and the runner checks that.
   From phase 3 (2026-12-10): the Charter's test levels are provisional (`unit` / `smoke` / `e2e` / `manual`). The plan
   may change one with a one-line reason and logs it, but never leaves an AC untested. If the planner finds an AC
   impossible, it proposes a Charter amendment instead of drifting. Tasks, test names and the Guardian's verdict all
   point to AC IDs (`AC-3: PASS / FAIL / UNVERIFIED` with evidence; any FAIL names a concrete failing case).
   Answer: _open_
2. **Hexagonal / ports & adapters:** how strongly?
   *Rec:* a planner and coder rule: "keep core logic free of I/O; put files, network, CLI and DB behind small
   adapters; test the core with unit tests." It's guidance, not a gate. The reviewer flags new I/O inside core
   logic as advisory.
   Answer: _open_

### Stage: Decomposer

3. **Who splits:** the planner outputs groups directly, or a separate splitter call?
   *Rec:* the planner does it. One fewer call, and it knows why the tasks belong together.
   Answer: _open_
4. **Grouping rules:**
   - tasks that touch the same files go in the same group;
   - a group has at most ~5 tasks and ~400 expected changed lines;
   - dependencies between groups are listed explicitly.

   *Rec:* as listed. The runner rejects a plan where two groups claim the same file (this matters for phase 8).
   Answer: _open_
5. **Context packet per task (minimal context):**
   - the Charter excerpt (only its ACs);
   - the task text;
   - its files list;
   - `_rules.md`;
   - the project AGENTS.md;
   - the previous task's handoff note.

   *Rec:* as listed, written to `.steer/<id>/tasks/<task>.md`. No full Prompt Factory prompt or Agent Workshop history.
   From phase 3 (2026-12-10, [Prompt Factory research](../research/2026-12-10-prompt-factory.md)): drop the project
   AGENTS.md from the packet, since Claude Code, Codex and OpenCode load it themselves (pasting it pays twice). Open:
   whether the coder gets 2–3 whole files word for word when it's clear they'll be edited. A study found whole files
   beat compressed context by 6.3 points, because compressed code breaks patches.
   Answer: _open_

### Stage: Forge

6. **Same session or a fresh call per task:** resume one CLI session across a group's tasks, or a fresh call per
   task with a handoff note?
   *Rec:* a fresh call per task + a handoff note. It's predictable, comparable in metrics, and works on every
   provider. Revisit if the metrics show heavy re-reading.
   *Decided in phase 2 (2026-12-08):* one session per task, resumed after a failed check. Still open here: does a
   review fix resume that session, and what counts as a "long wait"?
   Answer: _open_
7. **Loop per task:**
   - code → unit + smoke checks + test-guard → feedback;
   - ≤3 rounds (cap) → park;
   - each task ends with a commit on the group branch (the runner commits unless the persona has the `git` role).

   *Rec:* as listed.
   Answer: _open_
8. **Handoff note:** what the coder writes at the end of each task: what changed, what's left, gotchas. Put it in
   `.steer/<id>/handoffs/<task>.md`.
   *Rec:* yes, ≤15 lines. It's the next task's context.
   Answer: _open_

### Stage: Guardian

9. **When:** after all of a group's tasks, or after each task?
   *Rec:* once per group, on the group diff. One fix round for blocking findings, then park (as today).
   Answer: _open_
10. **Reviewer input:** Charter ACs + group plan + diff + `_rules.md` checklist. It doesn't see the coder's
    narrative or handoffs.
    *Rec:* as listed (RULES.md #2).
    Answer: _open_
11. **Risk flags:** compute the "owner should read this" flags (sensitive paths, size, reviewer unsure / max
    rounds) here, store them, and show them in phase 5?
    *Rec:* yes. They're computed per group and rolled up per change.
    Answer: _open_

### Stage: Assembler

12. **Merge method:** merge (or squash) each group branch into `steer/<id>` in dependency order.
    *Rec:* a merge commit per group, which keeps the history readable. `main` gets a squash at the PR.
    Answer: _open_
13. **Conflicts:** the builder gets one try to resolve them, then the change parks.
    *Rec:* as listed. Conflicts should be rare because groups own disjoint files.
    Answer: _open_
14. **Integration checks:**
    - all checks + end-to-end;
    - an "AC coverage" check: every AC's named test exists (by name or marker) and passes.

    Failures go back to the builder (≤2 rounds) → park.
    *Rec:* as listed. AC tests are named or marked with the AC id (e.g. `test_ac3_...` or `@pytest.mark.ac3`).
    Answer: _open_
15. **Roll back:** if the change is cancelled or parked for good, the runner deletes its group branches and
    worktrees and keeps `steer/<id>` (for reference) until the owner says `steer drop`.
    *Rec:* as listed.
    Answer: _open_
16. **Secrets in notes** (from the phase 1 review, 2026-12-08): the store saves a state change's note as typed. Once
    the pipeline writes park reasons itself, how do we keep secrets out of the database (RULES #7)?
    *Rec:* the runner writes only its own short reasons and never copies agent or command output into a note.
    Answer: _open_
17. **Anti-slop checks a script runs** (from the phase 2 research, 2026-12-08,
    [report](../research/2026-12-08-ai-slop.md)): beyond tests, ruff and the test guard, which checks join the Forge
    loop?
    *Rec:* a new-dependency flag and the size flag first. Dead-code and duplication scanners only if reviews show the
    need.
    *Added 2026-12-08* ([checks report](../research/2026-12-08-rule-checks.md)): also the extra ruff rules (with
    per-project exceptions), running new tests against the old code, and for UI projects a browser test of the icon
    list.
    Answer: _open_
18. **Testing the reviewer** (2026-12-08): research puts AI review quality low on real and large changes. How do we
    know Guardian catches anything?
    *Rec:* a small set of planted problems, run whenever the reviewer's model or prompt changes, and keep group diffs
    small.
    Answer: _open_
19. **Deleting session files** (2026-12-08, [lifecycle report](../research/2026-12-08-session-lifecycle.md)): they hold
    everything the agent read and printed. How long are they kept, and who deletes them?
    *Rec:* decide once the store tracks sessions; keep failed ones longer than successful ones.
    Answer: _open_

20. **Checks the runner makes around a stage** (from the phase 2 build, 2026-12-09): an `edit` call can still commit
    with an unusual command, so compare HEAD before and after; check that an answer holds what the stage asked for
    (not only a summary); and park the change on a login or refused-request error. Writing stages also need the
    `main`-moved warning that `steer call` has. If Codex is ever the builder, the runner commits for it. Refuse a `git`
    role call in a folder that is on `main`: a plain `git push` there would push `main`, and no command pattern can
    block that without blocking every plain push (phase 2 review). Before building any of this, see the wider analysis the
    owner asked for ([phase 9](phase-9-security.md), question 8).
    From phase 3 (2026-12-11, moved here by the owner): both lanes of the
    [design-gaps research](../research/2026-12-10-design-gaps.md) propose that **only the runner pushes and opens
    PRs**: agents at most commit, and the runner pushes with a token limited to one repo. That would also close the
    push-on-`main` hole above. It reopens "a `git` persona commits and pushes its own branch" (DECISIONS, phase 2)
    and needs phase 9 question 6 to take the login away from agents.

## Build steps (draft)

- Naming (2026-12-09, from phase 3): the existing prompts `planner.md`, `coder.md` and `reviewer.md` become
  `planitarium.md`, `forge.md` and `guardian.md`, and each stage's files carry its id. File names below give way to
  this.

1. Prompts: `planner.md` (rewritten for groups + AC mapping), `coder.md` (task packet + handoff),
   `reviewer.md` (ACs + checklist).
2. Tests: plan validation (AC coverage, file ownership); per-group loop with fake agents; review fix round; merge
   into integration; AC-coverage check; a conflict leading to park.
3. `src/steerme/plan.py` and `src/steerme/build.py`, using `gates.py` (`verify`, `parse_review`, `Budget`). The
   round and review-round limits (`Caps.rounds`, `Caps.review_rounds`) were enforced by the loop removed in phase 0,
   so `build.py` must enforce them again, with tests (RULES #5).
4. `.steer.yaml`: `checks` gets levels (`unit`, `smoke`, `e2e`).
5. Lab run: a feature that needs 2 groups goes from an approved Charter to a green integration branch.

## Done when

- A lab change with ≥2 task groups reaches `integrating` → green, with every AC's test present and passing.
- Metrics show calls per task, rounds and the first-pass result per task.
- Parks happen with clear reasons in the store.

## Out of scope

The PR (phase 5), parallel groups (phase 8), and the Planitarium council (phase 7).

## Log

- 2026-12-08: drafted.
