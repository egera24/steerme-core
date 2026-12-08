# CONTEXT — steerme-core

This is the kit's constitution. Every agent session reads this file, its task packet, and only the contracts/ADR the packet names.

## 1. Purpose

SteerMe v1 is a **versioned kit + project binding + thin CLI** for building software through phased, evidence-bound tasks with replaceable agents and a human owner. The kit is reusable; projects pin it. The first project instance is PulseDeck.

## 2. Stack and commands

- Python 3.12+; `uv` for environments; `pydantic` + `jsonschema` for contracts; `typer`/`rich` for the CLI; `PyYAML`; `python-frontmatter`.
- Tests: `pytest`. Lint/format: `ruff`.
- Commands: `uv sync`, `uv run steer --version`, `uv run pytest`, `uv run ruff check .`.

## 3. Conventions

- IDs: `<PROJECT>-<KIND>-<N>`, e.g. `PDK-T-0103`, `PDK-P1`, `PDK-D-004`, `PDK-R-0103-1`. Project IDs prefix every record, branch, evidence path and ledger row.
- Files are the source of truth. GitHub is the queue and merge surface. The CLI computes state.
- Every acceptance criterion has a check binding. Every check produces a manifest entry. Every manifest is SHA-bound to a commit.
- The owner is the only actor who merges, approves a phase, or records a decision. Agents never merge, never push `main`, never change CI/contracts/settings, never run elevated.
- A failed attempt is preserved (`t/<ID>-wip-<n>`); no silent resets, no rewritten history.
- No secrets, tokens, personal paths or unredacted machine data in prompts, logs, evidence or commits.

## 4. Definition of done (kit task)

- The packet's acceptance criteria are met with evidence.
- `uv run pytest` is green; `uv run ruff check .` is clean; the schema examples validate.
- The handoff section is complete: outcome, files, commands/results, evidence refs, deviations, open risks, next action.
- A different-model reviewer has reviewed the diff and recorded a verdict.
- The owner merged; the ledger row and decision record exist.

## 5. Current phase

**S0 — kernel.** S0-01 (this bootstrap + D-079) is done. S0-02 builds schemas/templates/prompts; S0-03 builds the CLI; S0-04 builds `steer-gate` and the solo-owner ruleset.

From S0-02 onward, use the kit's own packet/evidence/review loop as soon as the pieces exist. Until then, the owner reviews the diff directly.

## 6. Guardrails

- No service, daemon, scheduler, database server, web UI or agent launcher in the kit.
- No direct `main` push after the initial bootstrap.
- No new dependency without a license entry.
- No agent-visible secrets; no elevation in Builder/Reviewer sessions.
- The kit is MIT; dependencies must be compatible.
