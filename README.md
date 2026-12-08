# steerme-core

**The SteerMe v1 kit: a versioned workflow contract, schemas, templates, prompts and a thin CLI.**
It is not a service, a scheduler, an agent runtime or a web platform.

**Status:** S0-01 — kit bootstrap and disposition ADR complete (2026-12-08). Next: S0-02 (schemas, templates, prompts), S0-03 (CLI), S0-04 (`steer-gate` CI + solo-owner ruleset).

## What this is

SteerMe turns a phased plan into small, evidence-bound tasks. Each task has:

- one self-contained packet, one Builder session, one branch, one PR;
- one independent Reviewer with a fresh, blind context and a computed verdict;
- a sealed evidence manifest bound to the commit;
- one owner decision (merge or phase gate) with a one-screen decision packet.

The kit is reusable across projects. A project pins a kit version in `.steerme/project.yaml`; project-specific commands, gates and checklists live there, not in the kit. The first project instance is **PulseDeck**, a Windows system monitor.

## What this is not

- Not a background service, daemon, queue, scheduler or agent launcher.
- Not a database server or an event-sourced store.
- Not a web dashboard or a project-management product.
- Not a model gateway (RouteMe/LiteLLM is adopted).
- Not a replacement for GitHub, `wui`, ai-memory or the agent CLIs.
- Not a guarantee that an AI review is a human review; the owner's merge is the human decision.

## Layout

```text
docs/adr/            architecture and workflow decisions (start at 0001)
docs/design/         architecture, state, data and UI design notes
schemas/             JSON Schema for packet, evidence, review, decision, project, ledger
templates/           packet, ADR, retro, phase brief, decision packet, demo, PR
prompts/             planner, builder, reviewer, verifier, release
checklists/          universal + risk lenses (security, UX, release)
src/steerme/         the `steer` CLI (Python 3.12+)
tests/               kit unit/integration tests
.github/workflows/   reusable `steer-gate` workflow (S0-04)
```

## Quick start (once S0-02/S0-03 land)

```bash
uv sync
uv run steer --version
uv run steer doctor
uv run pytest
```

## Versioning

- The kit follows SemVer; the schemas are versioned independently (`packet/1`, `manifest/1`, `review/1`, `decision/1`).
- A project pins `kit_version` in `.steerme/project.yaml`.
- A breaking schema change ships with `steer upgrade` and is applied only at a phase boundary.
- `CHANGELOG.md` records every kit change.

## Working on this kit

The kit is built under the workflow it defines, as soon as the workflow exists. During S0, each task is reviewed by the owner and a different agent lane; no direct `main` push; one task per branch/PR.

Read [CONTEXT.md](CONTEXT.md) first, then the active task packet and the architecture/ADR it cites. Do not read the whole plan for a single task.

## License

MIT. See [LICENSE](LICENSE).
