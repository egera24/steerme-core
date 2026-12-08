# Phase 1: Local store (SQLite)

**Status:** review · **Depends on:** 0 · **Blocks:** state and metrics (cross-cutting)

## Goal

One local SQLite database (`~/.steer/steer.db`) holds:
- every change with its stage, status and outcome, plus its task groups and tasks;
- one row per agent call (the metrics grain);
- every human intervention and every state change.

There's no pipeline yet, so a few `steer` commands write to it by hand and make one real agent call. From phase 3 the
pipeline writes the same rows.

## Already decided

- Own runner + SQLite; no Prefect.
- Grain = one row per agent call; rollups by stage, session, change and project.
- Interventions are counted with their type, plus the wait time.
- No secrets in the DB.
- Tokens only, no money figures (cost column may stay, filled when a CLI reports it).

## Discuss first

1. **Location:** one DB for all projects at `~/.steer/steer.db`, or one per project repo?
   *Rec:* one global DB. Cross-project stats work, and it never gets committed by mistake.
   Answer (2026-12-08): one global DB at `~/.steer/steer.db`.
2. **Tables:**
   - `projects`
   - `changes`: id, project, type, title, state, timestamps
   - `groups`: change, name, branch, state
   - `tasks`: group, title, state, rounds
   - `calls`: the metrics row
   - `interventions`: kind, change, asked_at, answered_at, note
   - `events`: every state change, with a reason

   Is anything missing?
   *Rec:* this set. Use plain `sqlite3` with no ORM, and the schema version in `PRAGMA user_version` with small
   numbered migrations.
   Answer (2026-12-08): this set, plain `sqlite3`, numbered migrations.
3. **`calls` columns:**
   - id, change, group, task, phase/layer;
   - persona, provider, model, effort, role;
   - started_at, seconds, ttft_ms, turns;
   - tokens_in, tokens_out, tokens_cache_read, tokens_cache_write, tps;
   - outcome (ok / failed / timeout / quota / fallback), fallback_from;
   - prompt_version, prompt_sha, cost_usd (nullable).

   *Rec:* as listed. Prompt *text* isn't stored, only its hash. The prompt file itself lives in
   `.steer/<id>/` (phase 3).
   Answer (2026-12-08): the columns as listed. No prompt or answer text in the DB, only `prompt_sha`.
4. **Change id format:** a per-project counter (`lab-12`), or a date + slug (`lab-20261208-subtract`)?
   *Rec:* a counter. It's short to type in `steer approve lab-12`, and the slug goes in the title.
   Answer (2026-12-08): a short project key plus a per-project number (`LAB-12`). Keys are unique, the number is taken
   and the change created in one transaction, numbers are never reused, and the DB refuses duplicates.
5. **Change states:**
   - intake → triaged → shaping → spec-review → planning → plan-review → building → integrating → pr-open → merged;
   - plus `parked` and `cancelled` from any state.

   *Rec:* as listed. `parked` records the state it came from, so unpark returns there.
   *Rec (revised 2026-12-08, after comparing nine systems):* three fields instead of one list: stage (where), status
   (`queued`, `running`, `human checkpoint`, `parked`, `closed`) and outcome (`merged`, `rejected`, `cancelled`).
   Answer (2026-12-08): stage, status and outcome are separate fields. Stage names are in
   [pipeline.md](../pipeline.md#stage-names); statuses as listed, with "waiting for you" renamed to
   `human checkpoint`; outcome (closed changes only) is `merged`, `rejected` or `cancelled`.
6. **Several runner processes at once?** *Rec:* WAL mode, plus one lock file per change. Two runners may work on
   different changes, never on the same one.
   Answer (2026-12-08): yes. WAL mode and one lock per change.
7. **Old `runs.jsonl`:** import it, or start fresh?
   *Rec:* start fresh and leave the file untouched. It holds pre-persona data that doesn't compare well.
   Answer (2026-12-08): start fresh; the old file stays untouched.
8. **Session concept:** what is a "session" in the stats?
   *Rec:* one CLI conversation, a `session_id` column on `calls`. One runner invocation is a `run_id`. Both are
   kept.
   Answer (2026-12-08): a session is one AI conversation (`session_id`); each start of SteerMe is a `run_id`.
9. **No runner to wire into** (added 2026-12-08): phase 0 removes the label runner, so the Goal, build steps 3 and 5
   and the first *Done when* line no longer work. How is the store proved on its own?
   *Rec:* record real calls through `harness.run` with a small command on the lab project; the pipeline writes the
   other rows from phase 3.
   Answer (2026-12-08): a small `steer` command makes one real agent call on the lab project through `harness.run` and
   records it. A few simple commands record changes and interventions. The pipeline writes the rest from phase 3.

## Build steps

1. **Tests first:** a temporary store folder (`STEER_HOME`), real git, a fake agent that returns Claude-style JSON.
2. **`store.py`:** connect (WAL), numbered migrations, the seven tables, small typed functions. It refuses unknown
   stage, status and outcome values, and an outcome on a change that isn't closed.
3. **Ids:** projects have a unique key; a change takes the next number and is created in one transaction.
4. **State changes:** every change of stage, status or outcome writes an `events` row. Entering `human checkpoint` or
   `parked` opens an intervention; leaving it closes it with its kind (approval, answer, unpark, manual fix), so the
   wait time is recorded.
5. **One lock per change**, so two runners can't work on the same one. A lock left by a dead process is taken over.
6. **Calls:** `harness.run` also returns tokens, turns and the session id from Claude's JSON. Each call writes a row
   with the `run_id` and the prompt's hash. Until phase 2, "persona" is the role name from `roles.yaml`. Fields the CLI
   doesn't give stay empty.
7. **Commands:**
   - `steer project add LAB <name> <folder>`
   - `steer change add LAB "<title>"` and `steer change set LAB-1 [--stage] [--status] [--outcome] [--kind] [--note]`
   - `steer call LAB-1 "<question>"`: one real call with the reviewer role; it fails if the project folder changed
   - `steer changes` and `steer stats [--project] [--change] [--by stage|persona|session]`
8. **Lab run** on `agent-delivery-lab` (below), then README and CHANGELOG.

## Done when

- On the lab project: add the project and a change, make one real call, send the change to `human checkpoint` and
  back, park and unpark it, then close it. The `changes`, `calls`, `events` and `interventions` rows are correct.
- `steer stats` shows calls, seconds and tokens by stage, persona and session.
- `uv run pytest` and `uv run ruff check .` are green.

## Out of scope

Token capture for Codex, time to first token and tokens per second (phase 2), the pipeline driving the stages
(phases 3–5), commands for task groups and tasks (phase 4), and the dashboard (phase 6).

## Log

- 2026-12-08: drafted.
- 2026-12-08: questions 1–9 answered, build steps refined. Next: owner approval, then build.
- 2026-12-08: built on `phase/1-store`; 72 tests and ruff green. Lab run on `agent-delivery-lab` (`LAB-1`): one
  real call (claude-sonnet-5-5, 18 s, 2 turns, tokens in 4 / out 230 / cache read 44,241 / cache write 44,944),
  a human checkpoint and a park, each left as an intervention, 7 events, closed `cancelled`; the lab folder stayed
  clean. Next: the owner asks for the commit and PR, then a review by another vendor's AI.
- 2026-12-08: PR #2 reviewed by Codex. Fixed: `steer call` missed files that git ignores or doesn't track; it now
  compares every file in the project folder. 78 tests and ruff green; a second real lab call (`LAB-2`) passed. Notes
  stored as typed: the owner left this for phase 4 (question 16 there).
- 2026-12-08: second Codex review: the check could miss a same-size edit with its old time stamp, and changes to
  git's own settings. Now it compares SHA-256 fingerprints of every file, git's folder included (not its index).
  85 tests and ruff green; real lab call `LAB-3` passed; the snapshot of this repo (486 entries) takes about 1 s.
  Writes outside the project stay unseen until phase 2 enforces permissions.
- 2026-12-08: third Codex review: a false alarm when another worktree is busy during a call. The owner left it
  for phase 2 (question 12 there). Next: the owner merges PR #2, then status `done`.
