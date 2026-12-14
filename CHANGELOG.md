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
- Clean starts: no agent loads the owner's personal setup; each call records what it loaded and fails if something
  personal did. `personas/_extras.yaml` (empty) names additions; the `personal` persona keeps the full setup.
- Each call records the lab, the provider and a fingerprint of the persona's settings.
- The full record of every call in `~/.steer/records/`, with secrets masked, and `steer secret check`.
- One log in `~/.steer/logs/` and `steer log`: INFO, WARN and ERROR, a file per month, secrets masked.
- Antigravity for read-only work, behind a gate that refuses every tool but reading.
- The daily backup: a whole copy of `steer.db` in `~/.steer/backups` (7 kept) and an encrypted copy, with the call
  records, in a Google Drive folder. `steer config`, `steer backup key` and `steer backup restore`.
- The stage engine (`engine.py`): a table of allowed moves, stops that survive a restart, a git/store agreement check at
  every stage start, caps in rounds, review rounds, minutes and tokens. `steer run` and `steer status`.
- A Claude call that is stopped keeps its session and tokens, and is marked incomplete.
- Change ids skip numbers that already have a `steer/<id>` branch or a `.steer/<id>/` folder; the branch and worktree are
  named after the full id; `steer drop <id>` removes a change that has not got past the Charter.
- The Initial Prompt: `steer new [KEY] [--type ...] "title"` opens one of five forms (feature, bug, design gap,
  maintenance, not sure yet); the check wants the required fields and stops on a secret before anything is committed.
  `steer form <id>` goes back to the form, with `--false-alarm` for a flagged text that is no secret.
- Knowledge-base recall (`recall.py`): one search of the notes per change through the `ai-memory` command line
  (`steer config ai_memory_command <file>`, else the one on the PATH). It never stops a change; each search is a row in
  the new `recalls` table (counts and note paths, never the words searched for).
- The Prompt Factory (`prompt_factory.py`, `prompts/prompt-factory.md`): one read-only call looks at the project's code,
  judges type, clarity, size and risk with written definitions, lists the gaps, files and notes, and says which optional
  steps would run. A script checks the fixed answer template and sends a mistake back once. It writes
  `prompt-factory.json` and `prompt-factory.md` (the owner's words unchanged). `steer judge` shows the judgement and
  lets the owner set a value or add one sentence.
- The Charter (`charter.py`, `charter_check.py`, `prompts/charter.md`): a writer on its own persona settles every gap from the
  project, by asking you one question at a time in the terminal, or as an assumption; it may suggest a split, which makes the
  later parts new changes. A script checks the format (ids, test levels, sources) before you see it. A question you could
  not answer waits for `steer run`. The engine can send a change back to an earlier stage (`Back`).
- `steer show`, `steer approve` and `steer reject "note"` (`approval.py`, `freeze.py`). `approve` freezes the Charter with
  its time, a hash and the commit it came from. `reject` needs a note: the writer then edits only what the note is about,
  keeps every criterion id (a dropped one is retired, never reused), and a script shows what changed and adds a line to the
  Revision log. The first rejection gets an edit; from the second the writer asks you questions first. An approved Charter can still
  be rejected until planning starts. A Charter that anyone but SteerMe changed, before or after the approval, stops the
  change. Every approval and rejection is an intervention with its wait time.
- `steer init <name>` (`newproject.py`) starts a brand-new project: a folder, a private GitHub repo, a starter `.steer.yaml`
  (no checks yet: the first change picks the language), a first commit on `main` and the project in the store. It refuses a
  taken name or key, a folder that is there or inside another git project, and a GitHub that is not logged in, all before
  anything is made. If the GitHub half fails, the same command carries on from the folder.

### Changed
- Triage is part of the Prompt Factory: the stage `triage` is gone and the persona `prompt-factory` (Sonnet,
  backup DeepSeek) replaces `fast-cheap` there.
- Caps count tokens (`caps.tokens`), not dollars (`caps.usd`); the token cap is unlimited unless a project sets one.
- RULES #1 no longer names the approval label; #8 replaces the 800-line budget with "prove every phase".
- The checks, review parsing and caps moved to `src/steerme/gates.py`.
- A time limit now stops a command and everything it started, for agents and project checks.
- The changed-folder check ignores other worktrees and shared branches.
- New persona set (DeepSeek builds, Gemini reviews), all at high effort; the reviewer rule compares models, not makers.
- In persona files and the store, `provider` is now `tool` and `vendor` is now `lab`.

### Removed
- The dollar figure per call and the cost cap based on it.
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
