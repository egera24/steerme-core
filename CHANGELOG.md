# Changelog

All notable changes to the SteerMe kit are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); the kit follows
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- The phase-by-phase roadmap (`docs/roadmap/`), `AGENTS.md` and `CLAUDE.md`.
- CI for this repo (pytest + ruff), required on `main`.
- The local store (`~/.steer/steer.db`): changes with stage, status and outcome, one row per agent call, human
  interventions with their wait time, and one lock per change.
- `steer project add`, `change add`, `change set`, `call`, `changes` and `stats`.
- `docs/pipeline.md`: what each pipeline stage is for, and the stage names.
- Personas, one file each in `personas/`, with a default per stage; a project's `.steer.yaml` can name others.
- Adapters for Claude, Codex, OpenCode and Antigravity: per-call permissions, session resume and token figures.
- One backup try on a usage limit, outage or unknown model; login and refused-request errors wait for the owner.
- Rules every prompt carries (`prompts/_rules.md`), a user-interface rule and the reviewer's checklist.
- `steer call --persona` and `--follow-up`; sessions, error kinds and start-up tokens in the store.
- A warning when `main` on the remote moves during a call.

### Changed
- RULES #1 no longer names the approval label; #8 replaces the 800-line budget with "prove every phase".
- The checks, review parsing and caps moved to `src/steerme/gates.py`.
- A time limit now stops a command and everything it started, for agents and project checks.
- The changed-folder check ignores other worktrees and shared branches.

### Removed
- The GitHub-label runner: `steer labels/once/run/status`, the label states, issue and comment handling, and
  `runs.jsonl` logging. There is no end-to-end run until the new pipeline provides one.
- `roles.yaml` and `harness.py`, replaced by personas and adapters.

## [0.2.0] — 2026-12-08

### Changed
- SteerMe v2: the kit/schema plan is replaced by a thin issue-to-PR runner. GitHub labels hold the state. A planner,
  a coder and a reviewer from a different vendor run as headless CLIs (`roles.yaml`, `prompts/`). Check rounds and
  cost/time caps are bounded, a test-guard blocks weakened tests, and `runs.jsonl` logs every run. The old docs moved
  to `docs/archive/`; the carried rules are in `RULES.md`.

## [0.1.0-dev] — 2026-12-08

### Added
- Initial `steerme-core` repository: README, CONTEXT, architecture baseline, ADR template.
- ADR-0001 (D-079): disposition of the existing SteerMe assets (keep as spec / port / reuse / freeze / retire).
- Python 3.12+ `steer` CLI bootstrap with `version` / `--version` and a smoke test.

### Notes
- S0-02 (schemas, templates, prompts), S0-03 (CLI), S0-04 (`steer-gate` and solo-owner ruleset) are next.
- No task/evidence/review commands are stubbed; a missing command fails loudly rather than pretending to work.
