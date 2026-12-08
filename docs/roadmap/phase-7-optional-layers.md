# Phase 7: Optional layers (Brainstorm workshop · Grill me · Plan council)

**Status:** not started · **Depends on:** 3, 4 (and ideally the trial's first data) · **Blocks:** Brainstorm
workshop · Grill me · Plan council

## Goal

Add the three optional layers that triage can switch on:
- an interactive grill-me before the spec;
- a parallel brainstorm workshop with a synthesizer;
- a plan council (several planners + a neutral judge).

Each one adds its own personas. Its value is judged by the metrics: does it raise first-pass success, or lower
total tokens and rework, compared with running without it?

## Already decided

- All three are optional; triage proposes them and the owner can override.
- Brainstorm: parallel agents + the owner; AIMEMS recall; a synthesizer merges ideas into options and marks
  conflicts; the owner picks. No gatekeeping reviewer. Outputs go to files, with a summary to AIMEMS.
- Council: several models plan, and a neutral orchestrator (judge) merges them.
- New personas get added here (griller, workshop crew, synthesizer, council planner).

## Discuss first

### Block: Grill me

1. **How it's interactive:** the runner relays questions one at a time in the terminal (a read-only persona asks,
   the owner answers), or the runner opens an interactive CLI session with a grill prompt and an output-file
   contract?
   *Rec:* the runner relays in the terminal. It works with every provider, every turn is metered, and it ends by
   writing `grill.md` (questions, answers, decisions).
   Answer: _open_
2. **Style:** one question at a time with a recommended answer and 2–4 options (like these planning sessions),
   stopping when nothing material is left or after N questions?
   *Rec:* yes, with a cap of 15 questions. The owner can type "enough" at any time.
   Answer: _open_

### Block: Brainstorm workshop

3. **How many agents, and what angles:** 2–3 personas (e.g. pragmatist, skeptic, user-advocate) on
   *different vendors*, or the same angle on different models?
   *Rec:* 3 angles on at least 2 vendors. The research didn't prove that personality helps, so measure it: the
   trial compares angles against plain prompts.
   Answer: _open_
4. **Where the owner joins:** the agents write in parallel → the synthesizer → the owner picks or edits the
   options → (optional) one more round?
   *Rec:* one round + the owner's pick, with an optional second round.
   Answer: _open_
5. **Whiteboard:** should the workshop also write its options onto a whiteboard artifact (like this planning
   board) for visual work?
   *Rec:* later. The files first; a whiteboard export can be added once the file format is stable.
   Answer: _open_
6. **Storage:** `.steer/<id>/brainstorm/` (each agent's ideas + `synthesis.md`), and a short summary to AIMEMS
   after the pick?
   *Rec:* as listed.
   Answer: _open_

### Block: Plan council

7. **Size:** 2 planners on different vendors + a judge on a third model (or the same vendor as neither)?
   *Rec:* 2 planners + 1 judge. The judge sees the plans anonymized ("Plan A / Plan B"), so it can't favour a
   vendor.
   Answer: _open_
8. **The judge's job:** pick one, merge the best parts, or list the disagreements for the owner?
   *Rec:* merge into one plan and list the real disagreements at the top of `plan.md`, so the owner sees them at
   plan approval.
   Answer: _open_
9. **When the council is on:** only when triage says size L or risk high, or when the owner asks?
   *Rec:* as listed. The metrics show whether it pays off.
   Answer: _open_

## Build steps (draft)

1. Personas: `griller` (= deep-planner model, grill prompt), `workshop-*` (3), `synthesizer`, `planner-b`.
2. Prompts: `grill.md`, `brainstorm.md` (with angle variable), `synthesize.md`, `judge.md` (reuse from the
   `prototype/prefect` branch).
3. Tests with fake agents for each layer + the triage switches.
4. Lab run: one size-L change with all three layers on.

## Done when

Each layer runs when switched on, writes its file, is metered per call, and its output feeds the next layer (spec
or plan).

## Out of scope

Deciding whether the layers are worth keeping. That's for after the trial data.

## Log

- 2026-12-08: drafted.
