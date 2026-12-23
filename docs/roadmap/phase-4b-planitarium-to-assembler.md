# Phase 4b: Planitarium → Decomposer → Forge → Guardian → Assembler

**Status:** not started · **Depends on:** 4a · **Stages:** Planitarium (you approve the plan) · Decomposer · Forge ·
Guardian · Assembler

Split on 2026-12-23 (owner) into [phase 4a](phase-4a-live-harness.md) (live harness, watchdog and `steer doctor`), this
phase (the five coding stages), and [phase 4c](phase-4c-replanning-and-exam.md) (re-planning and model exam). Question
numbers here are kept, with pointers where an item moved, so earlier references still land in the right place.

## Goal

From an approved Charter:
1. Produce a plan of tasks in task groups.
2. Get the owner's approval.
3. Build each group on its own branch, with a code ⇄ checks loop and a review by another model.
4. Merge the groups into the integration branch.
5. Run the full and end-to-end checks there, and confirm every acceptance criterion has its test.

Groups run **one after another** in this phase; parallel comes in phase 8.

## Already decided

- One branch per task group (one session = one branch), cut from the integration branch `steer/<id>`.
- Unit + smoke run in every coding round; end-to-end runs once on the integration branch.
- The reviewer is a different model (2026-12-12; was "vendor") and sees the Charter ACs + the group diff, with a fresh context. A blocking
  finding needs evidence.
- Caps park the task. Plan files live in `.steer/<id>/`.
- The Planitarium council is phase 7; here there's a single planner.
- The Guardian also checks each group for **drift from the Charter**, even when all tests pass (2026-12-11, owner, after
  the [orchestrator research](../research/2026-12-11-orchestrator.md)): are we still building what was approved? It's
  part of the group review, not a separate AI call.
- No orchestrator agent, no Advisor, no second model that checks the plan (2026-12-11, owner).
- A **watchdog script** (built in [phase 4a](phase-4a-live-harness.md), question 8), a fixed **result block** at the end of
  every Forge task, and a **second Guardian step** for the coder's decisions (2026-12-11, owner, after the
  [watchdog research](../research/2026-12-11-watchdog.md)): questions 7, 8, 10 and 30.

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
   See also [phase 4c](phase-4c-replanning-and-exam.md), question 1 (assumptions and contracts in the plan).
   From question 3 (2026-12-13): the groups move out of the plan into the Decomposer's own output. Still open: whether the
   plan lists the tasks, or the Decomposer cuts them too.
   Answer, in part (2026-12-13, owner, against the recommendation): **the plan stays free.** It doesn't fix the main functions
   (names, inputs, results); the builder chooses them.
   Answer: _open_
2. **Hexagonal / ports & adapters:** how strongly?
   *Rec:* a planner and coder rule: "keep core logic free of I/O; put files, network, CLI and DB behind small
   adapters; test the core with unit tests." It's guidance, not a gate. The reviewer flags new I/O inside core
   logic as advisory.
   See also question 34 (is the approach a given at all?). Settle that first.
   Answer: _open_

### Stage: Decomposer

3. **Who splits:** the planner outputs groups directly, or a separate splitter call?
   *Rec:* the planner does it. One fewer call, and it knows why the tasks belong together.
   Answer (2026-12-13, owner, against the recommendation): **a separate call.** The Decomposer starts with a fresh context
   from the approved plan and the Charter, without the council's drafts. Reason: with the council on, the planning context
   can get very long. The plan must therefore say why parts belong together, because the Decomposer sees nothing else.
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
   - the previous task's result block (it replaces the handoff note, question 8);
   - where to find the full Charter and the plan, so the coder can look up an answer itself (question 30).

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
   From [phase 4a](phase-4a-live-harness.md), question 8 (2026-12-11): after a loop the next call starts fresh with a short note; after a hang or an outage the
   same session goes on.
   Answer: _open_
7. **Loop per task:**
   - code → unit + smoke checks + test-guard → feedback;
   - ≤3 rounds (cap) → park;
   - each task ends with a commit on the group branch (the runner commits unless the persona has the `git` role).

   *Rec:* as listed.
   Answer (2026-12-11, owner, in part): at most 3 rounds, then park. The watchdog ([phase 4a](phase-4a-live-harness.md), question 8) works inside each call as
   well. Still open: the rest of the list.
   Added (2026-12-13, owner, question 33): each task starts with the tests for its Charter criteria, then the code. The runner
   checks that the new tests fail on the old code. To settle: changes where that can't work (refactoring, docs), and new
   files, where every test "fails" on the old code and that proves little.
8. **Handoff note:** what the coder writes at the end of each task: what changed, what's left, gotchas. Put it in
   `.steer/<id>/handoffs/<task>.md`.
   *Rec:* yes, ≤15 lines. It's the next task's context.
   Answer (2026-12-11, owner): **a fixed result block replaces the note** ([watchdog research](../research/2026-12-11-watchdog.md)):
   - `status`: `done` or `blocked`. "Done" is a claim: the runner still runs the checks. Only `blocked` parks the task.
   - `decided`: choices the plan didn't settle, one line each, no reasoning to persuade; empty if none. Collected over all
     rounds of the task.
   - `questions`: see question 30. Questions on a `done` task are kept but stop nothing.
   - `left`: what's left and what the next task must watch out for.

   No `changed` field: the runner takes that from git. Use the tool's own fixed-format output where it has one (tried with
   Claude; OpenCode still to be tested). A missing or broken block is asked for once in the same session, then the task
   parks.

### Stage: Guardian

9. **When:** after all of a group's tasks, or after each task?
   *Rec:* once per group, on the group diff. One fix round for blocking findings, then park (as today).
   Answer: _open_
10. **Reviewer input:** Charter ACs + group plan + diff + `_rules.md` checklist. It doesn't see the coder's
    narrative or handoffs.
    *Rec:* as listed (RULES.md #2).
    From the drift decision (2026-12-11): to see drift, it also needs the Charter's goal and scope (in and out), not
    only the ACs. Open: a drift finding blocks like any other, or goes to the escalation ladder ([phase 4c](phase-4c-replanning-and-exam.md), question 2)?
    Answer (2026-12-11, owner, in part): **two steps** ([watchdog research](../research/2026-12-11-watchdog.md)). First the review as
    listed, without anything the coder wrote. Once its findings are saved, it gets the `decided` lines of the group's tasks
    and checks each against the Charter and the plan. It may add findings, and withdraw one only with evidence from the
    code. No lines, no second step. Still open: the drift question above.
    Answer (2026-12-13, owner): **the Guardian also gets the test results** the runner measured itself (which tests ran,
    passed or failed), never the coder's claim. It can't run tests: its tool only reads.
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
    See [phase 4c](phase-4c-replanning-and-exam.md), question 8: a conflict about meaning, not text, may become a re-plan there instead of a park.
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
18. **Testing the reviewer:** moved to [phase 4c](phase-4c-replanning-and-exam.md), question 10.
19. **Deleting session files:** moved to [phase 4c](phase-4c-replanning-and-exam.md), question 9.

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

### Across the stages: going back to the plan (re-planning)

Moved to [phase 4c](phase-4c-replanning-and-exam.md), questions 1–8 (so this phase builds and proves the straight coding
pipeline first):
21. **Assumptions and contracts in the plan:** moved to [phase 4c](phase-4c-replanning-and-exam.md), question 1.
22. **Escalation ladder (`L0–L4`):** moved to [phase 4c](phase-4c-replanning-and-exam.md), question 2.
23. **A re-plan is a delta (`plan v2`):** moved to [phase 4c](phase-4c-replanning-and-exam.md), question 3.
24. **Finished groups after a re-plan:** moved to [phase 4c](phase-4c-replanning-and-exam.md), question 4.
25. **Plan version in the store:** moved to [phase 4c](phase-4c-replanning-and-exam.md), question 5.
26. **Limits on re-planning:** moved to [phase 4c](phase-4c-replanning-and-exam.md), question 6.
27. **Check after each group, even when nothing failed:** moved to [phase 4c](phase-4c-replanning-and-exam.md), question 7.
28. **Conflicts about meaning in the Assembler:** moved to [phase 4c](phase-4c-replanning-and-exam.md), question 8.

### Forge: watching and asking inside a task

29. **The watchdog:** moved to [phase 4a](phase-4a-live-harness.md), question 8 (built and tested there before Forge runs).
30. **A question in the middle of a task:**
    Answer (2026-12-11, owner): the coder looks in the Charter and the plan first. If they don't settle it, it ends as
    `blocked` and the owner answers; no other AI does. The prompt says that "blocked" is a good result, and when to use it:
    only if the answer changes what users see, data, cost, risk or the Charter. Other choices go into `decided`. Each
    question names the options and a recommended one. It doesn't count as a failed round.

### Comparing models and effort levels

31. **A small exam of our own:** moved to [phase 4c](phase-4c-replanning-and-exam.md), question 11 (run there once Forge and
    Guardian work).

### Safeguards against conflicts

32. **Safeguards in code against tasks getting in each other's way** (owner, 2026-12-12): the Decomposer splits the plan
    into tasks and decides their order, but SteerMe must not rely on its judgement alone. How do we avoid concurrency
    issues and conflicts by program? To discuss before the Decomposer is built; phase 8 (parallel groups) relies on it.
    *Rec:* (a first list, to talk through)
    - **Before work starts:** the runner checks the split: no file belongs to two groups (question 4), every group it
      waits for exists, and no two groups wait for each other. A split that fails goes back to the Decomposer.
    - **While a group works:** it has its own branch and folder (decided). After each task the runner compares the files
      really changed with the files the group owns; a change outside them stops the group.
    - **When merging:** one merge at a time, in dependency order, with the checks after each (question 12).
    - **Shared things that aren't the group's own files:** dependency lists, database changes, ports and test databases.
      One group owns each, or the groups using it run one after another.
    - **Two changes in the same project at once:** today's lock only stops two runs of the *same* change. Warn, or let
      the second one wait, when both plan to touch the same files.
    - Not caught by any of these: two groups that touch different files but contradict each other in meaning. That is
      for the contract tests and meaning conflicts ([phase 4c](phase-4c-replanning-and-exam.md), questions 1 and 8).
    Answer: _open_

### A separate QA agent

33. **A QA agent on another model** (owner, 2026-12-13): would it add value if a separate agent tested what Forge made?
    Three-lane [research](../research/2026-12-13-qa-agent.md): nobody backs an agent that runs the tests or writes them from
    the finished code. The form with evidence is a **test writer that works from the Charter before Forge and never sees the
    code**. The evidence is for not seeing the code, not for the different model. DeepSeek would add it, Codex would try
    it, Gemini would let Forge write the tests first and wait.
    *Rec:* a trial: writing the tests is its own step with its own persona, only text, run by the runner; compare the
    builder's model with another one in the exam of [phase 4c](phase-4c-replanning-and-exam.md), question 11, and keep it only if it earns its cost. Plus the program
    check that new tests fail on the old code (question 17).
    The tests would come after the plan approval, and the plan would have to fix the names, inputs and results they use; in
    the studies the task description gave those.
    *Rec (revised 2026-12-13):* the plan stays free (question 1), so a separate test writer would have to guess the names.
    No separate test writer for now. Forge writes the tests for the Charter's criteria first, then the code, and a program
    checks the new tests against the old code. Count what slips through and look again after the lab run. Weak point: the
    same model writes both, so it can misread the Charter twice; the Guardian must look for that.
    Answer (2026-12-13, owner): **yes, Forge first**, as in the revised recommendation.
34. **Is the development approach a given?** (owner, 2026-12-14): do we take hexagonal (or another approach) and spec-driven
    development as fixed for every project, or are they a choice? To be discussed; nothing is changed by this note.
    Where it stands today:
    - **Spec-driven:** in use. The approved Charter is the contract and each criterion names its test level (phase 3).
    - **Hexagonal:** not decided. Only a recommendation (question 2: guidance, not a gate).

    To settle: always on, set per project, or chosen per change; whether another approach fits some projects better (a small
    script, a game); and what happens in an existing project that is built differently.
    *Rec:* spec-driven always on, since the pipeline is built around the Charter. Hexagonal as the default guidance for new
    projects where it fits; an existing project keeps its own structure.
    Answer: _open_
35. **The hierarchy of the work** (owner, 2026-12-14): which levels do we need, what is each one for, and what are they called?
    The owner's current picture is Topic → Phase → Task group → Task, maybe with a Step under Task. Nothing is decided.
    **Before the owner decides** (the owner asked for this, because they miss knowledge on the topic), in this order:
    1. **Research** on how professional teams and AI coding tools split work (the `research-lanes` skill).
    2. **A study lesson** for the owner from the checked results, in plain words: what each level is for, with examples.
       It is also the first try of the Tutor idea ([phase 7](phase-7-optional-layers.md), question 18): note what helped.
    3. **The discussion**, one question at a time.

    Settle this before the Decomposer is built, because it creates the lower levels. The upper levels belong to
    [phase 10](phase-10-product.md).

    Points for the talk:
    - The pipeline also has the **change** (one Charter, one plan, one merge), between Phase and Task group. Is a phase one
      change, or several?
    - "Phase" already means a step of SteerMe's own roadmap, so one of the two needs another name.
    - Step: the agent's first view is no. A task already has its own session, checks and commit; a step would have none, and
      a task that needs steps is probably too big. The research should test this view.

    Answer: _open_
36. **Templates for the agents' answers, in two tones** (owner, 2026-12-14). Why: agents answer very differently in wording and
    detail; some are technical and detailed, others give a summary that is easier to understand.
    **The owner's wish:** fixed templates for the answers, each with two tones: **"technical and fully professional"** and
    **"for laypersons and dummies"**. Some information will then be there twice; the owner accepts that, because it helps
    a lot with understanding.
    Where it stands today: the Prompt Factory and the Charter have a fixed form (phase 3), and so will the result block
    (question 8). The Charter has one tone, plain words, and its prompt says nothing is said twice. No answer has two tones.

    To settle:
    - **Which answers get both tones.** *Rec:* everything the owner reads: the Charter, the plan, the Guardian's findings,
      questions to the owner, why a change stopped, and the PR text ([phase 5](phase-5-gatekeeper.md), question 1). What
      only agents read stays technical, to save tokens.
    - **Which tone comes first.** *Rec:* the plain one.
    - **What counts if the two disagree.** The owner approves what they understood, but the agents build from the technical
      part. *Rec:* both parts use the same numbers (`AC-1`, …), so they can be compared, and a disagreement goes back to
      the writer before the owner sees it.
    - **Whether the Charter from phase 3 is changed too,** and when.

    Answer: _open_

### Carried over from phase 3

Moved to [phase 4a](phase-4a-live-harness.md), questions 10–12:
37. **Settling a gap from a rejection note:** moved to [phase 4a](phase-4a-live-harness.md), question 10.
38. **Fixing the form after the Prompt Factory:** moved to [phase 4a](phase-4a-live-harness.md), question 11.
39. **Drive-letter-free off-PC backup:** moved to [phase 4a](phase-4a-live-harness.md), question 12.

## Build steps (draft)

- Naming (2026-12-09, from phase 3): the existing prompts `planner.md`, `coder.md` and `reviewer.md` become
  `planitarium.md`, `forge.md` and `guardian.md`, and each stage's files carry its id. File names below give way to
  this.

1. Prompts: `planner.md` (rewritten for AC mapping), `decomposer.md` (task groups, question 3), `coder.md` (task packet + result block),
   `reviewer.md` (ACs + checklist).
2. Tests: plan validation (AC coverage, file ownership); per-group loop with fake agents; review fix round; merge
   into integration; AC-coverage check; a conflict leading to park.
3. `src/steerme/plan.py` and `src/steerme/build.py`, using `gates.py` (`verify`, `parse_review`, `Budget`). The
   round and review-round limits (`Caps.rounds`, `Caps.review_rounds`) were enforced by the loop removed in phase 0,
   so `build.py` must enforce them again, with tests (RULES #5), using the live watchdog and `fallback_prompt` context
   rebuild built in [phase 4a](phase-4a-live-harness.md).
4. `.steer.yaml`: `checks` gets levels (`unit`, `smoke`, `e2e`).
5. Lab run: a feature that needs 2 groups goes from an approved Charter to a green integration branch.

## Done when

- A lab change with ≥2 task groups reaches `integrating` → green, with every AC's test present and passing.
- Metrics show calls per task, rounds and the first-pass result per task.
- Parks happen with clear reasons in the store.

## Out of scope

The PR ([phase 5](phase-5-gatekeeper.md)), delta re-planning and the model exam
([phase 4c](phase-4c-replanning-and-exam.md)), parallel groups ([phase 8](phase-8-parallel-and-sage.md)), and the
Planitarium council ([phase 7](phase-7-optional-layers.md)).

## Log

- 2026-12-08: drafted.
- 2026-12-11: questions 21–28 (re-planning) added by the owner after the
  [re-planning research](../research/2026-12-11-replanning.md); notes added to questions 1 and 13. Not discussed yet.
- 2026-12-11: the owner decided that the Guardian checks for drift; note added to question 10.
- 2026-12-11: the owner decided: no orchestrator, no Advisor, no second-model plan check; a watchdog script instead.
- 2026-12-11: after the [watchdog research](../research/2026-12-11-watchdog.md) the owner accepted the watchdog's signs and
  limits, the result block and the Guardian's second step: questions 7 and 10 in part, 8, 29 and 30.
- 2026-12-12: question 32 (safeguards in code against conflicts) added by the owner. Not discussed yet.
- 2026-12-13: question 3 answered early by the owner: the Decomposer is a separate call. Notes added to questions 1 and 10.
- 2026-12-13: question 10: the Guardian gets the runner's test results (owner). Question 33 (QA agent) added after a three-lane
  research; waiting for the owner.
- 2026-12-13: question 1 in part (owner): the plan stays free, no fixed function names. Recommendations of questions 21 and 33
  revised to match.
- 2026-12-13: question 33 answered (owner): Forge writes the tests first, no separate QA agent for now; added to question 7.
- 2026-12-14: question 34 (is the development approach a given?) added by the owner. Not discussed yet.
- 2026-12-14: questions 35 (the hierarchy of the work: research and a study lesson first) and 36 (answer templates in two
  tones) added by the owner. Not discussed yet.
- 2026-12-23: split at the owner's request into [phase 4a](phase-4a-live-harness.md) (live harness, watchdog, `steer doctor`,
  phase 3 carry-overs), this file as phase 4b (the five coding stages), and [phase 4c](phase-4c-replanning-and-exam.md)
  (re-planning, session cleanup, reviewer check and model exam). Question numbers kept with pointers so old references hold.
