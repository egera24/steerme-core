# Phase 3: Intake → spec

**Status:** not started · **Depends on:** 1, 2 · **Blocks:** Intake form · Triage · Enrich · Spec · approve spec

## Goal

`steer new` starts a change locally. It runs an intake form per type, then triage, then enrichment into one unified
prompt, and produces a spec with acceptance criteria that each name their test level. The owner approves or rejects
the spec from the terminal. All artifacts live in `.steer/<change-id>/` on the change's integration branch.

## Already decided

- Intake types: feature / bug / design gap / not sure yet. Fields are processed into one unified, optimizable
  prompt.
- Triage decides which optional layers run (phase 7 builds them; here they're only recorded).
- Each spec acceptance criterion names its test level.
- Artifacts live in `.steer/<id>/` in the project repo, committed with the change.

## Discuss first

### Block: Intake form

1. **Where the form lives:**
   - (a) `steer new` creates `.steer/<id>/intake.md` from a type template and opens your editor;
   - (b) question-by-question prompts in the terminal;
   - (c) a local web page (phase 6).

   *Rec:* (a) now, with (c) later. A file is easy to edit, versioned and readable by agents.
   Answer: _open_
2. **Fields per type:**
   - feature: goal, who it's for, what should happen, examples, acceptance ideas, out of scope;
   - bug: steps to reproduce, expected, actual, where/version, logs or screenshots;
   - design gap: today, wanted, why it matters;
   - not sure: free text.

   Plus optional fields on all types: priority, persona overrides, "skip optional layers".
   *Rec:* as listed. Every field is optional except the first one of each type.
   Answer: _open_
3. **GitHub issues as input:** also allow `steer new --from-issue 12`?
   *Rec:* yes, a small add. The issue body fills the free-text field.
   Answer: _open_

### Block: Triage

4. **Output:**
   - type (confirmed or corrected);
   - size S / M / L;
   - risk low / high (with reasons);
   - which optional layers to run (brainstorm, grill, council);
   - persona suggestions.

   *Rec:* as listed, in a small JSON file `triage.json`. The owner sees it with the spec, not as a separate
   approval.
   Answer: _open_
5. **AI or rules?** *Rec:* the `fast-cheap` persona decides, but rules set a floor. Sensitive paths or the words
   "auth", "payment" or "migration" force risk = high. Size L forces the plan council on.
   Answer: _open_

### Block: Enrich → one prompt

6. **Context added:**
   - a repo map (tree + key files, size-capped);
   - the project's AGENTS.md / README;
   - AIMEMS recall for the project + topic;
   - similar past changes from the store.

   *Rec:* all four, each capped. Output is `brief.md`, the unified prompt every later layer reads.
   Answer: _open_
7. **How AIMEMS is reached:** the runner calls the ai-memory search itself (CLI or MCP over HTTP), or the agent
   gets the MCP tool?
   *Rec:* the runner calls search and pastes the top snippets in. It's cheaper, works with every provider, and
   shows up in the metrics.
   From phase 2 (2026-12-09): a read-only OpenCode agent has no knowledge-base search, and both backup personas run on
   OpenCode. The recommendation above closes that gap; the owner agreed to settle it here.
   Answer: _open_
8. **"Optimizable" prompt:** how do we improve `brief.md` over time?
   *Rec:* the brief template is a versioned prompt file, and its version goes in every `calls` row. Phase 8
   compares versions using first-pass success and tokens.
   Answer: _open_

### Block: Spec

9. **Format:**
   - goal;
   - in scope / out of scope;
   - acceptance criteria `AC-1 … [unit|smoke|e2e]`;
   - risks;
   - open questions.

   Plain Markdown, not Given/When/Then.
   *Rec:* plain numbered criteria. Short, and readable for a non-coder.
   Answer: _open_
10. **Who writes it:** `deep-planner` from `brief.md` (and, later, brainstorm/grill outputs).
    *Rec:* yes. Open questions in the spec block the approval until they're answered.
    Answer: _open_
11. **Approvals:** keep the spec approval and the plan approval separate (3 owner touches: spec, plan, merge), or
    merge them into one approval after the plan?
    *Rec:* separate for M/L changes; for size S, triage may skip spec approval and you approve spec + plan
    together.
    Answer: _open_
12. **Approve / reject UX:** `steer show lab-12`, `steer approve lab-12`,
    `steer reject lab-12 "make AC-3 stricter"` → the spec is rewritten with the note.
    *Rec:* as listed. Each counts as an intervention, with its wait time.
    Answer: _open_

### Branch and files

13. **When the integration branch is created:** at intake, so every artifact is committed on it from the first
    step, or only at planning?
    *Rec:* at intake. Branch `steer/<id>` with a worktree under `~/.steer/wt/<id>`, and the runner commits each
    artifact.
    Answer: _open_
14. **Reused ids after a lost database** (added in phase 1, 2026-12-08): the counter would restart at 1.
    *Rec:* before taking a number, skip any whose `.steer/<id>/` folder or `steer/<id>` branch already exists.
    Answer: _open_
15. **A brand-new project from scratch** (added 2026-12-08 from [pipeline.md](../pipeline.md); the owner asked for it):
    how does a change start when there's no repo yet?
    *Rec:* a `steer init <name>` step creates the repo with a starter `.steer.yaml`, the CI template and a protected
    `main`. The first intake (type feature) then runs as normal.
    Answer: _open_
16. **One module per stage?** (asked by the owner in phase 1, 2026-12-08) The draft build steps group several stages
    into one file (`shape.py`, `plan.py`, `build.py`).
    *Rec:* one module per stage with the same shape (reads files, does its job, writes files, reports a result), and
    one shared engine for order, status, parking and call records. Decide before building the first stage; it also
    changes the build steps of phases 4, 5 and 8.
    Answer (2026-12-08, in phase 1): yes, one module per stage on a shared engine, each named after its stage
    (`sage.py`, not `learn.py`).

## Build steps (draft)

1. Templates `templates/intake/{feature,bug,design-gap,not-sure}.md`; prompts `triage.md`, `brief.md`, `spec.md`.
2. Tests: intake → triage (fake agent) → brief → spec → approve/reject loop; state transitions in the store.
3. `src/steerme/shape.py` (intake, triage, enrich, spec), plus the CLI commands `new`, `show`, `approve`,
   `reject`.
4. AIMEMS recall helper (search only, capped).
5. Lab run: one feature and one bug, each from `steer new` to an approved spec.

## Done when

- Two lab changes reach `plan`-ready with `intake.md`, `triage.json`, `brief.md` and `spec.md` committed on
  `steer/<id>`.
- Approvals and rejections are recorded as interventions with wait time.

## Out of scope

Brainstorm and grill (phase 7, recorded by triage only); planning (phase 4).

## Log

- 2026-12-08: drafted.
