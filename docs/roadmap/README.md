# SteerMe roadmap: phase-by-phase development

This folder is the single plan for turning steerme-core from the thin GitHub-label runner into the target pipeline
decided on 2026-12-08. Each phase is built in its own session or sessions. Every phase starts with a **discussion**
of its blocks and only then moves on to **building**.

- [DECISIONS.md](DECISIONS.md): everything decided so far. Read it before any phase.
- [../pipeline.md](../pipeline.md): what each pipeline block is for, in the owner's words, with use cases and the
  stage names. Read the block's section before discussing it.
- One file per phase (table below). Each has the blocks it covers, what's already decided, the open questions to
  discuss first (each with a recommendation), draft build steps, the done criteria and a log.
- Whiteboard (visual overview): https://claude.ai/artifact/ArmmTMxhPKdC14mPn73U8D. The link opens only for the owner.
  **A Claude agent works on it through the artifact tools, never the link or a browser**: slug
  `4fd547ee-41b2-4a2b-9114-5406b6a05abe`, read with `db_list` (`collection: elements`), `db_get` (`board/meta`,
  `board/pages`), change with `db_write` and the type's rules (`describe_type`, type slug
  `b4ef24ed-f310-48cd-8ab3-011fe096f376`). Short version: read the whole board first; change only what changes and keep
  ids; give every new element its `page` (p1 overview, p2 phase 3, p3 phase 1, p4 phase 2, p5 all phases); claim the area
  first; pin writes with `ifVersion`; leave the owner's layout alone. After editing, check the text fits its boxes: dump the
  elements to a JSON file in the scratchpad and run `python scripts/check_whiteboard.py <file>` (no sign-in needed).
  Other vendors' agents can't open it; whiteboard sessions are held by Claude.

## Status

| Phase | File | Stages | Status |
|---|---|---|---|
| 0 | [Foundation](phase-0-foundation.md) | repo, rules, way of working | done |
| 1 | [Local store (SQLite)](phase-1-store.md) | state + metrics (cross-cutting) | done |
| 2 | [Personas + adapters](phase-2-personas.md) | personas, roles, tokens (cross-cutting) | done |
| 3 | [Initial Prompt → Charter](phase-3-initial-prompt-to-charter.md) | Initial Prompt · Prompt Factory (with triage) · Charter (you approve) | done |
| 4a | [Live harness + watchdog](phase-4a-live-harness.md) | ACP test · adapter contract · normalized live events · live call state · watchdog · `steer doctor` | not started |
| 4b | [Planitarium → Assembler](phase-4b-planitarium-to-assembler.md) | Planitarium (you approve) · Decomposer · Forge · Guardian · Assembler | not started |
| 4c | [Re-planning + model exam](phase-4c-replanning-and-exam.md) | L1–L4 delta re-planning · session cleanup · reviewer check · model/effort exam | not started |
| 5 | [Gatekeeper](phase-5-gatekeeper.md) | Gatekeeper: PR + CI · you merge | not started |
| 9 | [Security](phase-9-security.md) | secrets · CI and GitHub checks · agent access (proposed before the trial) | not started |
| — | **Checkpoint** | start the 10-merged-PRs trial on a real project | — |
| 6 | [Local progress page](phase-6-progress-page.md) | DAG view · metrics dashboard | not started |
| 7 | [Optional layers](phase-7-optional-layers.md) | Agent Workshop · Devil's Advocate · Planitarium council · Spike | not started |
| 8 | [Parallel + Sage](phase-8-parallel-and-sage.md) | parallel task groups · Sage | not started |
| 10 | [Product](phase-10-product.md) | from an idea to a list of changes; an outer workflow around the pipeline (order open) | not started |

Status values: `not started` → `discussing` → `ready` (questions answered, steps refined) → `building` →
`review` (PR open) → `done` (merged).

## Cross-cutting topics: which phase owns them

| Topic | Owner phase |
|---|---|
| Metrics rows, `steer stats` | 1 (store), 2 (token capture), 4a (live calls + tool counts), 6 (dashboard) |
| Personas, roles/permissions, effort, fallback | 2, 4a (adapter contract, ACP / live channel, `steer doctor`, backup context, cross-tool `extras`) |
| Anti-slop rules (`prompts/_rules.md`) | 2 (file), 3–4b (used by every prompt) |
| Spec-driven (criteria name their test level) | 3 (Charter), 4b (Planitarium maps tasks to criteria) |
| Hexagonal / ports & adapters guidance | 4b (planner + coder rules) |
| Is the development approach (spec-driven, hexagonal) a given? | 4b (question 34), 10 (new products) |
| The hierarchy of the work (topic, phase, change, task group, task): research and a lesson for the owner first | 4b (question 35), 10 |
| Answer templates for the agents, in two tones | 4b (question 36), 5 (PR text) |
| The Tutor: lessons for the owner, with the result kept (idea, place open) | 7 (question 18), first tried by hand in 4b (question 35) |
| The UI: workflow, console, who is working, tabs | 6 (questions 10–11), 10 (the "new project" tab) |
| Failure path: park, retry, roll back | 1 (states), 4a (watchdog), 4b (loops), 4c (re-planning), 5 (CI) |
| Docs update, release / versioning | 5 |
| Security: leaked keys, CI and GitHub checks, agent access | 9 |
| Money cost / subscriptions | deferred; raise in 6 |

## Session protocol (how to run a phase)

Start a fresh session in `steerme-core` and say **"start phase N"** or **"continue phase N"**. The agent then:

1. **Reads** `AGENTS.md`, this file, `DECISIONS.md` and the phase file. It checks the phase's `Depends on` phases
   are `done`. If one isn't, it stops and says so.
2. **Discusses** (status → `discussing`): goes through the phase's *Discuss first* questions **one at a time**,
   block by block, giving its recommendation first. Each answer is written straight into the phase file
   (`Answer:` line) and added to `DECISIONS.md`. New questions that come up are added to the list. A question that
   belongs to another phase is added to *that* phase's file.
3. **Refines** (status → `ready`): rewrites *Build steps* into concrete tasks from the answers and shows them to
   the owner for approval.
4. **Whiteboard session** (before building, every phase; owner, 2026-12-11). The owner says **"whiteboard phase
   N"**. It always works on the one project whiteboard (link at the top), extending or changing it, never a new
   drawing: each phase gets its own page there (the first page is the overview). The agent first shows, in plain
   words: where the project stands (what earlier phases built and what works today), what this phase will build,
   and the concept: approach, logic, workflow and pipeline. Then it goes through the points still open from phase 1 up to phase N, one at a time with its recommendation
   first, plus any later-phase question that matters now. The owner asks back and may change things: a change to a
   recorded decision is reopened and logged with a date. When a topic needs it, research on best practices and
   modern professional standards runs here (the `research-lanes` skill). Answers go into the phase files and
   `DECISIONS.md`, and the phase *Log* gets a dated "whiteboard held" line. Building starts only after that line.
5. **Builds** (status → `building`): on branch `phase/<N>-<slug>` from `main`. Tests come first (fake agents and
   real git; the repo fixture is in `tests/conftest.py`), then the code. `uv run pytest` and `uv run ruff check .`
   stay green.
6. **Proves** it with a real run on `agent-delivery-lab`, as the phase's *Done when* says, and records the result
   in the phase *Log*.
7. **Hands over** (status → `review`): commits and opens a PR only when the owner asks. An AI from a different
   vendor reviews the PR in a fresh session, without the author's reasoning, and its findings go into the PR in plain
   words. This also applies to `fix/<slug>` PRs. The owner merges, and
   status → `done`. Durable lessons go to AIMEMS, and progress is logged in the vault plan
   `plans/ai-coding/2026-12-08-steerme-simplification-grill-working-notes.md`.

A long phase can span sessions. Before stopping, the agent writes a dated *Log* line: what's done, what's next, and
any blocker. The next session continues from that line.

Rules for every session:
- One phase at a time. Don't build ahead into a later phase. Note the idea in that phase's file instead.
- Never merge, never push to `main`, and commit only when the owner asks (RULES.md).
- Don't change a decision in `DECISIONS.md` silently. Reopen it with the owner and record the change with a date.
