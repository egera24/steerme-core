# Phase 7: Optional layers (Agent Workshop · Devil's Advocate · Planitarium council) + Spike

**Status:** not started · **Depends on:** 3, 4b (and ideally the trial's first data) · **Stages:** Agent
Workshop · Devil's Advocate · Planitarium council · Spike (separate node, working name)

## Goal

Add the three optional layers that triage can switch on:
- Devil's Advocate: an interactive grilling, one question at a time, before the Charter;
- Agent Workshop: parallel agents with a synthesizer;
- the Planitarium council: several planners + a neutral judge.

It also adds the **Spike**: a separate node, not a layer of a change. It's a time-boxed research session that ends in
a decision, not in merged code (see *Node: Spike* below).

Each one adds its own personas. Its value is judged by the metrics: does it raise first-pass success, or lower
total tokens and rework, compared with running without it?

## Already decided

- All three are optional; triage proposes them and the owner can override. Triage is part of the Prompt Factory since
  2026-12-13 ([phase 3](phase-3-initial-prompt-to-charter.md), question 33).
- Agent Workshop: parallel agents + the owner; AIMEMS recall; a synthesizer merges ideas into options and marks
  conflicts; the owner picks. No gatekeeping reviewer. Outputs go to files, with a summary to AIMEMS.
- Planitarium council: several models plan, and a neutral orchestrator (judge) merges them.
- New personas get added here (griller, workshop crew, synthesizer, council planner).
- **Spike is its own node** (owner, 2026-12-10): for "I know what I want, but not whether or how it can be done". A
  time-boxed session to explore, research and prototype, for example a whiteboard session with the Devil's Advocate
  or an LLM council. It's planned separately from "not sure yet", which stays an Initial Prompt type for "I don't
  know *what* I want" and is shaped into a Charter by the Devil's Advocate and the Agent Workshop.
  Background: [the research](../research/2026-12-09-initial-prompt.md#spike-in-professional-practice).

## Discuss first

### Stage: Devil's Advocate

From phase 3 (2026-12-10): the Devil's Advocate is the **one place questions are asked**. It also takes over the
simple terminal question step phase 3 builds for the Charter writer: when the writer finds a real gap, it goes to the
Devil's Advocate, even if Triage didn't switch it on. The approved Charter never holds open questions.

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

### Stage: Agent Workshop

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

### Option: Planitarium council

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

### Node: Spike (time-boxed research)

The model is how phase 2 and phase 3 research ran: the same neutral brief to several vendors' lanes, the key claims
checked against the real pages, a summary page, then a discussion with the owner.

10. **Name:** the other stages carry the owner's names (Charter, Forge, Sage…). What is this node called?
    *Rec:* the owner names it; `Spike` is the working name and id until then.
    Answer: _open_
11. **How a spike starts:** its own Initial Prompt type with these fields: the question; why it matters (the decision
    it unblocks); options already in mind; the time box; what to deliver (note, comparison, prototype). Triage may
    suggest turning a "not sure yet" change into a spike, and the reverse.
    *Rec:* as listed, started with `steer new --type spike`.
    Answer: _open_
12. **The time box:** measured in wall time, tokens or rounds? What happens when it's hit?
    *Rec:* a token cap and a wall-time cap on the form (defaults per project). A cap hit stops the research and
    writes up what was found, marked as cut short; it isn't retried silently.
    Answer: _open_
13. **What runs inside, in order:**
    1. research lanes on different vendors with one neutral brief (read-only, web allowed);
    2. a check of the key claims against their sources, and a summary;
    3. a whiteboard session where the owner asks and steers, with the Devil's Advocate challenging the options;
    4. optionally, an LLM council (the Planitarium council's judge) that weighs the options;
    5. optionally, a prototype.

    *Rec:* steps 1–3 always; 4 and 5 when the owner asks or Triage suggests it.
    Answer: _open_
14. **Prototypes:** where they live and what happens to them.
    *Rec:* a throwaway branch `spike/<id>` in its own worktree. It's never turned into a PR or merged. The code is
    evidence; a real change starts fresh from the decision.
    Answer: _open_
15. **Whiteboard:** a visual board for the session (like the roadmap whiteboard), or files only?
    *Rec:* decide together with question 5. Files first (`.steer/<id>/spike.md` and the lane files), and a board
    view once the format is stable.
    Answer: _open_
16. **What it ends in:** `spike.md` with the question, the options, the checked evidence with sources, the
    recommendation and the owner's decision (go / no-go / more research). It's saved to AIMEMS. A "go" starts a
    normal change pre-filled from the note (`steer new --from-spike LAB-7`).
    *Rec:* as listed. The spike closes with outcome `decided` or `dropped`.
    Answer: _open_
17. **Does it need the code pipeline?** Steps 1–3 don't. Only the prototype needs worktrees from [phase 4b](phase-4b-planitarium-to-assembler.md).
    *Rec:* keep it in phase 7, where the Devil's Advocate, the Agent Workshop and the council are built. If the
    owner wants spikes sooner, steps 1–3 could move to a small phase of their own after phase 5.
    Answer: _open_

### Idea: the Tutor (working name)

18. **A lesson or catch-up session with an agent as tutor** (owner, 2026-12-14, an idea, not decided; its place is open).
    Sometimes the owner lacks the knowledge to decide. The agent then teaches. What comes out (results, findings, what was
    agreed) isn't thrown away: it can feed the planning.

    **Do we already have it?** Partly. What differs is the goal:

    | | Goal | Ends with |
    |---|---|---|
    | Agent Workshop | find ideas and options | the owner picks an option |
    | Devil's Advocate | close the gaps in a request; the agent asks | the owner's answers |
    | Council | a better plan from several models | one plan |
    | Spike | find out whether or how something can be done | a decision |
    | **Tutor** | **the owner understands the topic; the owner asks** | **the owner can decide for themself** |

    The overlap is real: in the Agent Workshop the owner can already ask questions and get information, and the Spike
    has research, a claim check and a session with the owner. Nothing so far has teaching as its goal.

    *Rec (the agent's critical view):* worth having, but **not as a new pipeline stage**. The need can come up anywhere (at
    a question, the Charter, the plan), so make it something the owner can call whenever SteerMe waits for them. It reuses
    the Spike's research and claim check, and the pipeline goes on where it stopped.

    **The owner likes this direction** (2026-12-14; to be discussed later, nothing decided):
    - it can be called at any time during the pipeline, because it knows the project;
    - it can be part of the UI ([phase 6](phase-6-progress-page.md), question 10);
    - it can have its own persona;
    - it can save notes to AIMEMS and create files for the owner.

    To settle with that: where it may write. *Rec:* its notes and the owner's files only, never the project's code or an
    approved Charter or plan. And whether it can also be called while an agent is working, not only when SteerMe waits.

    Risks to settle:
    - **A wrong or one-sided lesson.** The owner can't spot the mistake, because the knowledge is what's missing. So: checked
      sources, the arguments against, and "not sure" said openly. The tutor shouldn't be the agent whose proposal is being
      decided, or the lesson becomes a sales talk.
    - **What is kept.** Not the whole chat: a short note with what was learnt, the sources, what the owner decided and
      what is still open. Only what the owner confirmed goes into the planning.
    - **No back door.** If a lesson changes the owner's mind about an approved Charter or plan, it goes through the normal
      reject or change step, never straight in.
    - **Is it needed inside SteerMe?** Any AI chat can teach. SteerMe only adds something if the tutor knows the project
      and the open question, and the result comes back by itself.

    **Try it by hand first:** the hierarchy lesson ([phase 4b](phase-4b-planitarium-to-assembler.md), question 35) is the first
    real case. Write down what helped and what was missing, then decide here.
    Answer: _open_

## Build steps (draft)

1. Personas: `griller` (= deep-planner model, grill prompt), `workshop-*` (3), `synthesizer`, `planner-b`.
2. Prompts: `grill.md`, `brainstorm.md` (with angle variable), `synthesize.md`, `judge.md` (reuse from the
   `prototype/prefect` branch).
3. Tests with fake agents for each layer + the triage switches.
4. Lab run: one size-L change with all three layers on.
5. Spike: its Initial Prompt type, lanes + claim check + summary, the whiteboard session, `spike.md`, the AIMEMS
   note and `--from-spike`. Lab run: one spike from question to decision, and a change started from it.

## Done when

Each layer runs when switched on, writes its file, is metered per call, and its output feeds the next layer (Charter
or Planitarium).

## Out of scope

Deciding whether the layers are worth keeping. That's for after the trial data.

## Log

- 2026-12-08: drafted.
- 2026-12-10: Spike added as a separate node (owner, during phase 3), questions 10–17.
- 2026-12-14: question 18 (the Tutor: a lesson or catch-up session) added by the owner. An idea only, not discussed yet.
  Same day: the owner likes it as something to call at any time, with a persona, a place in the UI, notes and files.
