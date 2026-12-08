# ADR-0001 — Disposition of the existing SteerMe assets (D-079)

- **Status:** Accepted
- **Date:** 2026-12-08
- **Deciders:** Owner (approval of the SteerMe v1 plan), Planner (Claude)
- **Related:** [SteerMe v1 plan](../../../_review_2026-12-08/STEERME-PLAN-v2.md) · [System Blueprint v1](../../../../SteerMe/design/system-blueprint-v1.md) · [E1 exit](../../../../SteerMe/research/notes/E1-exit.md) · AM-002 · AM-003 · AM-004 · EXP-004R · EXP-008R · EXP-019 · EXP-020

## Context

Two things are true at once:

1. The existing SteerMe workspace contains a serious, evidence-backed design record: a System Blueprint v1, 78 decisions, a task/phase state machine, a data model, an event taxonomy, threat and failure models, a task taxonomy with risk tiers and refusal codes, 20 experiments, and E0/E1 evidence (five accepted changes, 437 tests, a `kill -9` recovery drill, measured cost per attempt, and a refusal to record a non-human approval).
2. The new SteerMe v1 is a different shape: a **versioned kit** plus a thin CLI, project bindings, schemas, evidence/review/decision records, and GitHub as the queue and merge surface. It is not the old Python control plane, and it must not become a second incompatible system.

The previous plan did not say what happens to the existing assets. That is a gap: proven controls would be silently dropped, and the old code would appear to be a competitor rather than a source. This ADR fixes that by recording a disposition for every material asset.

**The decision is not "which system wins".** It is "what is kept as a normative spec, what is ported into the kit, what is reused as evidence or tooling, and what is frozen or retired."

## Decision

Adopt the dispositions below.

| Asset | Disposition | What happens |
|---|---|---|
| `design/system-blueprint-v1.md` | **Keep as spec; port the relevant principles** | The build contract, the evidence-first stance, the human-authority rules and the "one enforcement point per concern" idea become the kit's design principles. The app-specific parts stay with the project. |
| `design/state-machine.md` | **Keep as normative; port the semantics** | Task and phase states, guards and parked reasons are compressed into the kit's state machine. The kit does not invent a second state model. |
| `design/data-model.md`, `design/events.md` | **Keep as spec; port the entities needed by the kit** | Task, attempt, evidence, review, decision and ledger are a subset of the existing model. The old seven-table/event-sourced store is not ported. |
| `design/task-taxonomy.md`, `design/autonomy-gate-matrix.md` | **Port a cut-down version** | Four risk levels (R0–R3) and about six refusal codes for the kit. The full 14 classes and 11+10 codes are heavier than this project needs; the full taxonomy remains the reference for a future project that needs it. |
| `design/threat-model.md`, `design/failure-model.md` | **Keep; extend with agent and prompt-injection threats** | Product threats stay with the product; the kit adds OWASP LLM01/LLM06 concerns, agent permission profiles and evidence privacy. |
| AM-002 (review record and refusal points) | **Port the record shape and the refusal rule** | Review record, `cannot_review` is a refusal, computed verdict, evidence-bound review. |
| AM-003 (attempt boundary, provenance, scope) | **Port the rules** | Attempt is a bounded run; blind review with no author narrative; findings bind only with `file:line` + a reproduction or a violated AC. |
| AM-004 (rework cycle, decision packet, paperwork) | **Port the decision-packet rule** | "Why you are being asked" on every owner decision; a defect in the kit's own artifact is paperwork that consumes no attempt. |
| D-066 / AM-003 attempt definition | **Port** | An attempt is not a session: wall/token cap, a substantive repair versus a cap stop or no-op, and platform paperwork costs no attempt. |
| D-017 (only a human decision is an approval) | **Port as an invariant** | `decided_by` must be `human:*`; the kit refuses a simulated approval. This was proven in E1 and is not negotiable. |
| E1 ledger and baseline | **Reuse as the comparison point** | The first 10 PulseDeck tasks are the new baseline; E1 is context, not a gate. |
| EXP-004R (review pairing), EXP-008R (injection), EXP-019 (Windows Sandbox), EXP-020 (branch protection) | **Reuse as evidence and lessons** | They shape reviewer independence, containment posture, isolation tier choice and the solo-owner merge design. |
| `wui`, ai-memory, RouteMe/LiteLLM, `autonomus-benchmark` | **Reuse** | Already owned; no replacement. The benchmark's seeded defects are reused for reviewer calibration. |
| Custom Python control plane (`src/steerme/*`, 57-command CLI, event-sourced store, drill worker, approvals DB, plan/repair code, Postgres store) | **Freeze; archive; do not extend** | It is reference implementation and evidence. It is not the new workflow, and no new features land there. |
| E0/E1 audit exports, worktrees, tests, experiment records | **Archive; do not delete** | They are evidence and a rollback reference. The kit does not rewrite them. |
| The old planning workspace `SteerMe` | **Archive/reference** | It remains the design record. The kit's docs are the source of truth for the new workflow. |
| The old platform repo `steer-me` | **Freeze; archive after the pilot** | Do not extend it. Keep it runnable long enough to compare, then mark it archived. |

## Consequences

**Positive**
- One new system, not two. The kit owns the workflow; the old code is a frozen reference.
- Proven controls are preserved as specs and invariants, not re-invented.
- The old evidence remains available; nothing is deleted.
- The kit's scope is bounded: it does not need to carry the old control plane.

**Negative / costs**
- The old platform's code is not reused; some behavior must be re-proven on PulseDeck.
- Porting the specs is real work (the schemas, state tables and review rules must be compressed, not copied blindly).
- The old code remains on disk and can confuse a fresh session unless the disposition is stated in `CONTEXT.md`.

**Risks**
- Porting too much and rebuilding the old platform under a new name. Mitigation: the kit's cap (no service, no DB server, no scheduler, no web UI) and the S0 acceptance gate.
- Losing a proven control during compression. Mitigation: the review checklist maps each ported rule to its source; a missing rule is a blocker.
- The owner treating the old platform as the workflow by habit. Mitigation: `CONTEXT.md` and the old repo's README point to the kit; the old repo is read-only during the pilot.

## Follow-ups

1. **S0-02:** schemas (`packet`, `evidence`, `review`, `decision`, `project`, `ledger`), templates and role prompts. Each ported rule cites its source in a comment or a table.
2. **S0-03:** the `steer` CLI (`init`, `validate`, `start`, `run`, `seal`, `pr`, `review`, `status`, `prompt`, `doctor`).
3. **S0-04:** the `steer-gate` CI workflow and the solo-owner ruleset (0 required approvals + required checks; owner merge recorded as a procedural human decision).
4. **P0:** `steer init` on PulseDeck; sensor spikes; the first real task through every state.
5. **v0.5:** review this ADR against the pilot; add a second project (Arrow) before declaring the kit reusable.

## Alternatives considered

1. **Keep the old platform as the engine and wrap it.** Rejected: it carries a server, an event-sourced store, a 57-command surface and a maintenance burden the owner does not want; the kit would become a façade over the thing it was meant to replace.
2. **Start from zero and ignore the old record.** Rejected: it discards proven controls and repeats measured mistakes (solo approval, undefined attempts, self-attested evidence).
3. **Two systems side by side indefinitely.** Rejected: two state models, two evidence stores and two review rules; the owner would not know which is authoritative.
4. **Port everything.** Rejected: overengineering; the kit's value is the small, enforceable contract, not the full taxonomy.

## References

- [SteerMe v1 plan (reviewed)](../../../_review_2026-12-08/STEERME-PLAN-v2.md)
- Four-lane review: [Claude](../../../_review_2026-12-08/out/steerme-plan-review-claude.md), [Gemini](../../../_review_2026-12-08/out/steerme-plan-review-gemini.md), [ChatGPT](../../../_review_2026-12-08/out/steerme-plan-review-gpt.md), [DeepSeek](../../../_review_2026-12-08/out/steerme-plan-review-deepseek.md)
- [System Blueprint v1](../../../../SteerMe/design/system-blueprint-v1.md), [state machine](../../../../SteerMe/design/state-machine.md), [data model](../../../../SteerMe/design/data-model.md), [E1 exit](../../../../SteerMe/research/notes/E1-exit.md)
- AM-002 / AM-003 / AM-004, EXP-004R, EXP-008R, EXP-019, EXP-020
