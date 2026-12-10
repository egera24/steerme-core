# Phase 8: Parallel task groups + Sage

**Status:** not started · **Depends on:** 4, 5 (and trial data) · **Stages:** parallel task groups (Forge) · Sage

## Goal

- Run independent task groups side by side.
- After each merge, write the change's summary, decisions and lessons to AIMEMS.
- Use the metrics to propose prompt and persona tuning, which the owner approves.

## Already decided

- One branch per task group. Groups own disjoint files (phase 4 enforces this).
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

### Stage: Sage

4. **What goes to AIMEMS after a merge:**
   - a change summary (project-doc or log);
   - decisions with reasons;
   - lessons only when a park, retry or review finding taught something reusable.

   *Rec:* as listed, as **drafts** (the owner reviews them via `ai-memory review`), at most 3 notes per change.
   Answer: _open_
5. **Who writes them:** `fast-cheap` from the store + `.steer/<id>/` files, with the vault's duplicate check?
   *Rec:* yes. It searches first and revises an existing note instead of adding a near-duplicate.
   Answer: _open_
6. **Tuning loop:** `steer learn` reads the metrics, flags the bottlenecks (e.g. "coder retries 2× on Python tests
   with prompt v7"), and drafts a prompt or persona change as a branch/PR to steerme-core for the owner?
   *Rec:* yes, run on demand (e.g. weekly). It never changes prompts by itself.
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
