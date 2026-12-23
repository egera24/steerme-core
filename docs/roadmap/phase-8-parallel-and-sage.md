# Phase 8: Parallel task groups + Sage

**Status:** not started · **Depends on:** 4c, 5 (and trial data) · **Stages:** parallel task groups (Forge) · Sage

## Goal

- Run independent task groups side by side.
- After each merge, write the change's summary, decisions and lessons to AIMEMS.
- Use the metrics to propose prompt and persona tuning, which the owner approves.

## Already decided

- One branch per task group. Groups own disjoint files ([phase 4b](phase-4b-planitarium-to-assembler.md) enforces this).
- A summary and the decisions go to AIMEMS after the merge.
- The prompt version is in every call row, so versions can be compared.

## Discuss first

### Block: Parallel task groups

1. **Concurrency limit:** how many groups run at once, per change and in total?
   *Rec:* `concurrency` in `steer.config.yaml` (default 2 in total). Subscription CLIs hit rate limits fast.
   Answer: _open_
2. **Ordering:** groups with no dependency start together; a dependent group waits for its parents to be
   reviewed and merged into the integration branch, then branches from it.
   *Rec:* as listed.
   Answer: _open_
3. **Processes:** threads or subprocesses inside one runner, or one runner per group?
   *Rec:* one runner with a small worker pool (the agents are already subprocesses). The per-change lock from
   phase 1 stays.
   Answer: _open_
4. **A re-plan while groups run in parallel** (2026-12-11, from [phase 4c](phase-4c-replanning-and-exam.md) question 5 and the
   [re-planning research](../research/2026-12-11-replanning.md)): when a re-plan is approved, groups still running on
   the old plan version must stop if they're affected.
   *Rec:* affected groups stop at their next task boundary; unaffected groups go on. Contract tests (phase 4c
   question 1) must pass before groups are allowed to run in parallel.
   Answer: _open_

   The safeguards in code against conflicts between groups are discussed in [phase 4b](phase-4b-planitarium-to-assembler.md), question 32, and must work
   before any groups run in parallel.

### Stage: Sage

5. **What goes to AIMEMS after a merge:**
   - a change summary (project-doc or log);
   - decisions with reasons;
   - lessons only when a park, retry or review finding taught something reusable.

   *Rec:* as listed, as **drafts** (the owner reviews them via `ai-memory review`), at most 3 notes per change.
   Answer: _open_
6. **Who writes them:** `deep-planner` (2026-12-12, owner: Sage moved from `fast-cheap`) from the store + `.steer/<id>/` files, with the vault's duplicate check?
   *Rec:* yes. It searches first and revises an existing note instead of adding a near-duplicate.
   Answer: _open_
7. **Tuning loop:** `steer learn` reads the metrics, flags the bottlenecks (e.g. "coder retries 2× on Python tests
   with prompt v7"), and drafts a prompt or persona change as a branch/PR to steerme-core for the owner?
   *Rec:* yes, run on demand (e.g. weekly). It never changes prompts by itself.
   Answer: _open_
8. **Learning from re-plans** (2026-12-11, [re-planning research](../research/2026-12-11-replanning.md)): record each
   re-plan's root cause, its level ([phase 4c](phase-4c-replanning-and-exam.md) question 2), and whether the plan was wrong or the code drifted from a
   correct plan. Feed this into later planning.
   *Rec:* yes. `steer learn` reports the "plan wrong" vs "code drifted" counts. If most problems appear only at the
   Assembler, move the checks earlier (more contracts, a check after each group).
   Answer: _open_

### Above the pipeline: The Eminence (idea, not a priority)

9. **The Eminence** (owner, 2026-12-12): an agent that stands above the pipeline rather than being a stage in it. It
   watches the whole pipeline end to end, makes notes and checks whether there are issues anywhere, so that we can
   improve SteerMe. It does not interfere at all. Not the most important part, so it can wait.
   To discuss:
   - **How it differs from Sage** (owner, 2026-12-12): The Eminence follows all the processes and inspects them
     **live**; Sage mostly sees only the outputs. The owner sees a difference between the two; to be discussed.
   - **What "live" means:** does it read along all the time, or look in at certain moments (e.g. after each stage)?
     Reading along all the time costs tokens for as long as a change runs.
   - **What it does when it sees a problem live:** only note it, or also tell the owner? It never steps in itself.
   - **How it differs from the watchdog:** that one is a script that watches a single agent call and may stop it.
   - **What it reads and where its notes go.**

   *Rec:* a separate read-only role that looks in after each stage of a running change, using what SteerMe already
   keeps (the store, the call records, the log), and writes notes for the owner. It can't stop, change or start
   anything, which keeps the 2026-12-11 decision "no orchestrator agent, no Advisor persona" intact. Build it last,
   when there is enough real data to look at.
   Answer: _open_

## Build steps (draft)

1. Tests: parallel groups with fake agents (timing, ordering, locks); the AIMEMS writer with a fake vault client.
2. A worker pool in `build.py`; dependency scheduling.
3. `src/steerme/learn.py` + `steer learn`.
4. Lab run: a change with 3 groups (2 parallel, 1 dependent); after the merge, draft notes appear in the vault.

## Done when

- Independent groups run concurrently without conflicts, and the wall-clock time drops versus sequential in the
  metrics.
- Each merged change leaves ≤3 draft notes in AIMEMS. `steer learn` produces one sensible tuning proposal.

## Out of scope

Auto-applying prompt changes.

## Log

- 2026-12-08: drafted.
- 2026-12-11: questions 4 and 8 (re-planning) added after the
  [re-planning research](../research/2026-12-11-replanning.md); the Sage questions moved from 4–6 to 5–7.
- 2026-12-12: question 9 (The Eminence) added by the owner as an idea for later; pointer to phase 4, question 32.
  Same day, owner: it watches live, while Sage mostly sees the outputs; to be discussed.
