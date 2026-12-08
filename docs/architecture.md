# SteerMe v1 — architecture baseline

This document is the kit's own architecture. The approved plan and the four-lane review are linked from `README.md`; this file is the short, normative version a fresh session reads.

## 1. Purpose and boundaries

**SteerMe** is a versioned kit plus a thin CLI for building software through phased, evidence-bound tasks with replaceable agents and a human owner.

**In scope:** project binding, task/phase records, packet/evidence/review/decision contracts, a thin CLI, a generated owner dashboard, a model-lane and budget configuration, a metrics ledger, and the `steer-gate` CI check.

**Out of scope:** a service, daemon, scheduler, agent launcher, database server, event-sourced store, web UI, model gateway, custom CI, or a replacement for GitHub/`wui`/ai-memory.

## 2. System context

```text
Owner ── decisions, demos, merges ──────────────────────────────┐
  │                                                             │
  ├─ steer CLI ── reads/writes files, calls gh/git ──────────────┤
  │     ├─ validates packet/evidence/review/config              │
  │     ├─ prints one-screen status + decision packets          │
  │     └─ records ledger, decisions, phase gates               │
  │                                                             │
  ├─ GitHub (Issues, PRs, Actions, Rulesets) ◄──────────────────┘
  │     ├─ queue/labels; PR + review surface
  │     └─ required CI: steer-gate (schemas, scope, evidence, review)
  │
  ├─ Agent CLIs (Claude Code, Codex, agy, OpenCode) via lanes
  ├─ RouteMe/LiteLLM (API lanes, budgets, aliases)
  ├─ wui (private-desktop UI verification)
  └─ ai-memory (lessons, decisions, project handoff)

Project repo
  .steerme/project.yaml, tasks/, evidence/, reviews/, decisions/,
  ledger/, docs/adr/, docs/design/, docs/retro/, DASHBOARD.md
```

**SteerMe is not a service.** GitHub is the queue; files are the record; the CLI is the only custom code.

## 3. Kit / project boundary

| Layer | Where | Contents |
|---|---|---|
| Kit | `steerme-core` repo | Schemas, templates, prompts, checklists, reusable workflows, `steer` CLI |
| Project binding | `.steerme/` | `project.yaml`, `lanes.yaml`, domain checklist, project prompts |
| Project records | project repo | tasks, evidence, reviews, decisions, ledger, dashboard, ADRs, retros |
| Registry | `~/.steerme/projects.yaml` | project ID, path, repo, kit pin, state, active phase |
| Hosted state | GitHub | Issues, labels, Projects v2 fields, PRs, checks, rulesets |

No central database. The CLI reads files and GitHub; `DASHBOARD.md` is generated.

## 4. IDs and entities

IDs: `<PROJECT>-<KIND>-<N>` (`PDK-T-0103`, `PDK-P1`, `PDK-D-004`, `PDK-R-0103-1`).

- **Project:** id, name, repo, kit_version, owner, data_class, phases, state.
- **Phase:** id, state, goal, gate criteria, demo script, opened/closed, decision ref.
- **Task/packet:** id, phase, title, state, risk, class, dependencies, builder/reviewer lanes, estimate, allowed/forbidden paths, contracts (path + anchor + hash), acceptance criteria (text + check binding), evidence required, budget, stop rules, out of scope, data class.
- **Attempt:** id, task, lane, model, harness version, start/end, exit, tokens, cost, cost kind, substantive.
- **Evidence item:** id, task, commit SHA, kind, command, exit code, sha256, producer, environment, data class, redacted.
- **Review:** id, task, commit SHA, reviewer lane/model/version, fresh context, blind, checklist results, findings, reruns, computed verdict, disposition, cost, duration.
- **Decision:** id, subject, question, options, recommendation, decided_by (`human:*`), decision, evidence hash, time, minutes.
- **Ledger row:** timestamp, project, ref, actor, kind, tokens, USD, minutes, source (measured/estimated/metadata-only), outcome.

**Invariant:** a decision is valid only if `decided_by` is `human:*` and the `evidence_hash` still matches. A non-human decision is refused.

## 5. State machines

**Task:** `draft → ready → in_progress → in_review → accepted` (accepted = merged); `changes_requested` returns to `in_progress`; `parked(reason)` for attempts/quota/dependency/scope/owner/lane/disagreement; `cancelled` by owner; `superseded` by a split.

**Phase:** `planned → open → gate_pending → closed | replanned`. A phase closes only with all tasks accepted/cancelled, sealed phase evidence, a scorecard, a retro, and an owner-signed decision packet.

The existing `SteerMe/design/state-machine.md` remains the normative source for the semantics; the kit compresses it.

## 6. Contracts

- **Packet** (`tasks/<ID>.md`, YAML front matter): schema, id, phase, title, risk, class, dependencies, lanes, estimate, allowed/forbidden paths, contract hashes, ACs with check bindings, evidence required, budget, stop rules, out of scope.
- **Evidence manifest** (`evidence/<ID>/manifest.json`): commit/base, seal time, agent/host, commands, artifacts + hashes, AC map, data class/redaction, verdict.
- **Review record** (`reviews/<ID>-R<n>.yaml`): reviewer identity/lane, commit, blind/fresh, checklist, findings, reruns, computed verdict, disposition.
- **Decision record** (`decisions/<ID>.yaml`): question, options, recommendation, human decision, evidence hash, minutes.
- **Project config** (`.steerme/project.yaml`): id, repo, kit pin, stack, commands, gates, budgets, WIP, paths, privacy.
- **Lane config** (`lanes.yaml`): role → lane/provider/model/harness/auth/cost kind/fallback/permission profile; reviewer family ≠ builder family.

Schemas are versioned JSON Schema; unknown keys are refused.

## 7. CLI

Python 3.12+ (`uv`), Pydantic + JSON Schema + Typer/Rich. Exit codes: 0 ok, 2 validation failed, 3 policy/refusal, 4 blocked.

`init`, `validate`, `start`, `run`, `seal`, `pr`, `review`, `decide`, `gate`, `status`, `prompt`, `doctor`, `upgrade`, `archive`, `report`.

The CLI is ~800–1,200 lines and is tested under the same workflow.

## 8. Operating model

- Roles: Owner, Planner, Builder, Reviewer, Verifier; conditional security/UX/release lenses; no automatic Arbiter.
- One packet per Builder session; one branch/PR; one independent Reviewer, fresh and blind; one owner merge.
- Context budget: `CONTEXT.md` + packet + cited contracts; Builder does not read `PLAN.md` or other tasks; Reviewer does not read the builder's handoff.
- No append-only global STATUS; per-task handoff + generated dashboard.
- Failure: split before 600 lines/1 session; 2-attempt stop; branch preserved; owner decision packet for blockers; no auto-merge.
- WIP 1 builder per project; WIP 2 only on disjoint paths/worktrees.

## 9. Assurance, security, cost, metrics

- Evidence is sealed and SHA-bound; CI re-runs deterministic checks; Reviewer re-runs one; Verifier re-runs two at a gate; evidence carries a data class and redaction.
- Security: OWASP LLM01/LLM06, per-role permission profiles, forbidden paths, no elevation, no merge, secret scanning, SBOM/attestation, least-privilege tokens.
- Cost: role→lane matrix, task/phase/month caps, subscription quota metadata-only, ledger JSONL, stop rules.
- Metrics: DORA-adapted lead time/throughput/change-fail/rework/recovery; first-pass rate, reviewer catch/false alarm on seeded defects, owner minutes, cost, context adherence, evidence completeness. Baseline = first 10 tasks; kill criteria pre-registered.

## 10. Roadmap

- **S0 v0.1:** D-079, schemas/templates/prompts, CLI, `steer-gate`, dry run.
- **S0 pilot v0.2:** PulseDeck P0–P4, baseline, retired templates.
- **v0.5:** second project (Arrow), security/cost/SBOM.
- **v1.0:** migrations, runbook, regression suite, archive.

## 11. References

- Approved plan: `../../../_review_2026-12-08/STEERME-PLAN-v2.md`
- Four-lane review: `../../../_review_2026-12-08/out/steerme-plan-review-*.md`
- Disposition: `ADR-0001`.
- Existing SteerMe: `../../../SteerMe/design/state-machine.md`, `data-model.md`, `E1-exit.md`.
