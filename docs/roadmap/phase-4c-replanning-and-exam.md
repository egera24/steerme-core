# Phase 4c: Re-planning, reviewer check and model exam

**Status:** not started · **Depends on:** 4b · **Blocks:** L1–L4 delta re-planning · session-file cleanup · planted-bug
reviewer check · model and effort exam

Split out of [phase 4b](phase-4b-planitarium-to-assembler.md) on 2026-12-23 (owner) so the core coding pipeline (`4b`) ships
and works end to end first, before adding mid-build re-planning and running the reviewer / model exams that require
`Forge` and `Guardian`. Phases 5–10 keep their numbers.

## Goal

Once `Planitarium → Decomposer → Forge → Guardian → Assembler` works in [phase 4b](phase-4b-planitarium-to-assembler.md):
1. Handle plans and assumptions that break mid-build (`L1–L4` escalation ladder and delta re-planning) while keeping
   finished task groups that still hold.
2. Settle and automate session-file cleanup.
3. Run the planted-bug check on `Guardian` (main and backup models) and the small 6–8 task model/effort exam to verify our
   persona settings with real pipeline numbers before Phase 5 and the 10-PR trial.

## Already decided

- No orchestrator agent, no Advisor, no second model that checks every plan upfront (DECISIONS, 2026-12-11); re-planning
  triggers only when a rule or a problem during the build raises it, and a re-plan is reviewed by a different model from
  the original planner.
- The plan stays free of fixed function names (DECISIONS, 2026-12-13), so group-to-group contract tests are deferred to
  [phase 8](phase-8-parallel-and-sage.md) (parallel groups); sequential groups in 4b/4c track explicit plan assumptions.
- All eight active personas start at `high` effort (DECISIONS, 2026-12-12); whether `high` beats `medium` is measured
  here rather than assumed.

## Discuss first

### Going back to the plan (re-planning)

Moved from phase 4, questions 21–28 (added 2026-12-11 by the owner, from the
[re-planning research](../research/2026-12-11-replanning.md): a five-model council, then five research lanes). Without
this, a plan that turns out wrong mid-change can only park the change. The research supports keeping finished work, without
re-reviewing the whole plan when nothing broke.

1. **Assumptions and contracts in the plan** (was phase 4, question 21; extends phase 4b, question 1): the plan also lists
   - the assumptions it depends on (`PA-1 …`), and the Charter assumptions (`A-n`) it relies on;
   - the interfaces between task groups ("contracts": what one group provides and another uses), each with a contract test
     that the providing group writes.

   The result block names the assumptions its task relied on.
   *Rec:* yes, for changes with 2 or more groups; skip contracts for one-group changes. Without this, the runner can't tell
   which finished work a failed assumption affects. Separate files alone don't make groups independent.
   *Rec (revised 2026-12-13, after the owner's "the plan stays free", phase 4b question 1):* assumptions yes, contracts not
   in this phase. Groups run one after another here, so a later group reads the finished code of the earlier one. Parallel
   groups ([phase 8](phase-8-parallel-and-sage.md)) need some agreement between them; raise it there.
   Answer: _open_

2. **Escalation ladder** (was phase 4, question 22): every problem found after the plan is approved gets a level:
   - **L0** fix inside the task (Forge's rounds, built in 4b);
   - **L1** repair one group (its inputs, outputs and contracts stay the same);
   - **L2** re-plan the integration (a shared interface, several groups, or the same root cause in 2 groups);
   - **L3** amend the Charter (a criterion is impossible, untestable or must change);
   - **L4** stop and re-charter.

   Who decides the level: fixed rules first (a contract test fails, the same failure twice, a task needs a file outside its
   group, a criterion has no feasible test, Guardian marks a finding as design-level). For unclear cases, an AI on a
   different model than the builder proposes a level. It may only raise a level, never lower one a rule set.
   *Rec:* as listed. L0 and L1 run without you and are logged; you're asked from L2 up. You decide value, scope and risk,
   never the technical level.
   Answer: _open_

3. **A re-plan is a delta** (was phase 4, question 23): the new plan version (`plan v2`) replaces `plan v1`, which is kept
   and marked superseded, never edited. You see one screen in plain words: what broke and why, which criteria and groups
   are affected, what stays, and 2–3 options with their cost.
   *Rec:* a light repair (one model, delta only) for L1. The full Planitarium for L2 and up and for Charter changes, with
   the council once [phase 7](phase-7-optional-layers.md) has it. The re-plan is reviewed by a different model from the
   original planner, so it doesn't defend its own mistake.
   Answer: _open_

4. **Finished groups after a re-plan** (was phase 4, question 24): each gets a label:
   - **keep:** outside the affected part, and still green on the new integration branch against the (amended) criteria;
   - **re-verify:** inside the affected part, or resting on a failed assumption; rerun its tests, contract tests and
     Guardian;
   - **rework:** conflicts with the new plan; its branch is the starting point;
   - **discard:** wrong approach; its tests and notes are saved.

   A Guardian approval from an older plan version counts as history, not as approval.
   *Rec:* as listed. Discarding work you already approved needs your yes.
   Answer: _open_

5. **Plan version in the store** (was phase 4, question 25): calls, tasks and commits carry the plan version they ran
   under. When a re-plan is approved, work still running on the old version is stopped at the next task boundary if it's
   affected; unaffected groups go on.
   *Rec:* yes, record the version now. Stopping running work matters from [phase 8](phase-8-parallel-and-sage.md) (parallel
   groups), so note it there too.
   Answer: _open_

6. **Limits on re-planning** (was phase 4, question 26):
   - at most 2 re-plans per change;
   - each needs a new root cause;
   - only at task or group boundaries;
   - a re-plan may never lower or drop a criterion to get out of a loop (that's an L3 for you).

   When a limit is hit, the change parks with a one-page memo (what was tried, what's blocked, the options) and offers
   re-charter as the next step.
   *Rec:* as listed. The numbers are a starting point; the research found no evidence for exact values. Revisit them with
   trial data.
   Answer: _open_

7. **Check after each group, even when nothing failed** (was phase 4, question 27): rerun the checks, check the plan's
   assumptions and that every criterion still has a feasible test.
   *Rec:* yes, automatic and cheap. It reaches you only if it finds something (then it's an L1–L3 event). The lanes split
   on this: one called it wasted tokens on healthy runs, three recommend it.
   Answer: _open_

8. **Conflicts about meaning in the Assembler** (was phase 4, question 28; extends phase 4b, question 13): a merge conflict
   that is only text gets the builder's one try, as in 4b. A conflict where two groups changed the same thing in
   incompatible ways becomes an L2 re-plan instead of a park.
   *Rec:* yes. Telling the two apart is the builder's first step; if unsure, treat it as L2.
   Answer: _open_

### Housekeeping, reviewer check and model exam

9. **Deleting session files** (was phase 4, question 19; 2026-12-08,
   [lifecycle report](../research/2026-12-08-session-lifecycle.md)): the tools' own session files hold everything the agent
   read and printed (and unlike SteerMe's `.jsonl.gz` records, they are not secret-masked). How long are they kept, and who
   deletes them?
   *Rec:* delete a change's provider session files once the change closes as `merged` or `cancelled`, and keep failed/parked
   ones for a fixed window (e.g. 14 days) so they can be resumed or inspected.
   Answer: _open_

10. **Testing the reviewer** (was phase 4, question 18; 2026-12-08): research puts AI review quality low on real and large
    changes. How do we know Guardian catches anything?
    *Rec:* a small set of planted problems, run whenever the reviewer's model or prompt changes, and keep group diffs
    small.
    From phase 2 (2026-12-12): the reviewer is now Gemini 4 Neon with Opus as backup, so run the set on both.
    Answer: _open_

11. **A small exam of our own** (was phase 4, question 31; owner, 2026-12-12): is `high` better than `medium`, now and for
    later model changes, without burning many tokens?
    Found: `_archive/steerme-benchmark` (private, v0.1.0) has 8 small coding tasks with hidden tests and 2 "should refuse"
    tasks. They are easy: in EXP-004 both cheap reviewers caught all five planted bugs, so strong models would probably all
    score full marks. Its own README calls it directional: a difference of a couple of tasks is noise.
    *Rec:*
    - **When:** here in 4c, once `Forge` and `Guardian` from 4b work. Testing models outside the pipeline would measure
      something else.
    - **What:** 6–8 tasks: the harder half of the old set plus a few real lab changes, and for the reviewer the planted
      bugs of question 10 plus some clean changes (to count false alarms).
    - **How:** one thing changes at a time (effort, model or prompt). Scores come from hidden tests, not from an AI's
      opinion: tasks passed, rounds needed, tokens, time.
    - **Cost:** run one task first, work out the total from it, and show the owner before the rest. A fixed token limit
      stops the run. Earlier results are kept, so a new candidate runs alone while tasks, prompts and tool versions are
      unchanged.
    - **Reading it:** a tie means the cheaper setting wins. Only a clear gap counts; a close one is repeated or left open.
    - **First comparison:** Opus or Sonnet, `high` against `medium`. DeepSeek Flash has no `medium` (`low` or `high`).
    - [Phase 8](phase-8-parallel-and-sage.md) uses the same exam for prompt changes, together with the replay of past
      changes.
    Answer: _open_

## Build steps (draft)

Tests come first in every step.

1. Store migration for `plan_version` on plans, tasks and calls; `plan v2` delta format and superseded plan preservation.
2. Escalation ladder (`L1–L4`), group classification (`keep` / `re-verify` / `rework` / `discard`), re-plan review by a
   different model, and the ≤2 re-plans cap (tested with fake agents forcing an L1 repair, an L2 re-plan that keeps group
   1, and a cap park).
3. Provider session-file cleanup on closed changes.
4. Reviewer planted-bug suite + the 6–8 task pipeline exam harness (with one-task cost preview and token ceiling).
5. Lab run on `agent-delivery-lab`: trigger a real re-plan that preserves a finished group, run the planted-bug check on
   Gemini 4 Neon and Opus, and run the first `high` vs `medium` comparison.

## Done when

- A broken assumption mid-build triggers a delta re-plan that preserves unaffected finished groups and parks cleanly at the
  re-plan cap.
- Closed changes clean up unmasked provider session files according to the agreed rule.
- Both Guardian models pass the planted-bug check, and the first effort comparison is recorded with real pipeline metrics.

## Out of scope

Opening and merging the GitHub PR ([phase 5](phase-5-gatekeeper.md)), parallel task groups
([phase 8](phase-8-parallel-and-sage.md)), and the Planitarium council ([phase 7](phase-7-optional-layers.md)).

## Log

- 2026-12-23: created at the owner's request by splitting re-planning (was phase 4, questions 21–28), session cleanup (was
  question 19), the reviewer check (was question 18) and the model/effort exam (was question 31) out of phase 4b.
