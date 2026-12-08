# Phase 1: Local store (SQLite)

**Status:** not started · **Depends on:** 0 · **Blocks:** state and metrics (cross-cutting)

## Goal

One local SQLite database holds:
- the state of every change, task group and task;
- one row per agent call (the metrics grain);
- every human intervention.

The existing runner writes to it in place of `runs.jsonl`. `steer stats` and `steer changes` read it. GitHub labels
stop being the source of truth later (phase 5); in this phase the store runs alongside them.

## Already decided

- Own runner + SQLite; no Prefect.
- Grain = one row per agent call; rollups by phase, session, change and project.
- Interventions are counted with their type, plus the wait time.
- No secrets in the DB.
- Tokens only, no money figures (cost column may stay, filled when a CLI reports it).

## Discuss first

1. **Location:** one DB for all projects at `~/.steer/steer.db`, or one per project repo?
   *Rec:* one global DB. Cross-project stats work, and it never gets committed by mistake.
   Answer: _open_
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
   Answer: _open_
3. **`calls` columns:**
   - id, change, group, task, phase/layer;
   - persona, provider, model, effort, role;
   - started_at, seconds, ttft_ms, turns;
   - tokens_in, tokens_out, tokens_cache_read, tokens_cache_write, tps;
   - outcome (ok / failed / timeout / quota / fallback), fallback_from;
   - prompt_version, prompt_sha, cost_usd (nullable).

   *Rec:* as listed. Prompt *text* isn't stored, only its hash. The prompt file itself lives in
   `.steer/<id>/` (phase 3).
   Answer: _open_
4. **Change id format:** a per-project counter (`lab-12`), or a date + slug (`lab-20261208-subtract`)?
   *Rec:* a counter. It's short to type in `steer approve lab-12`, and the slug goes in the title.
   Answer: _open_
5. **Change states:**
   - intake → triaged → shaping → spec-review → planning → plan-review → building → integrating → pr-open → merged;
   - plus `parked` and `cancelled` from any state.

   *Rec:* as listed. `parked` records the state it came from, so unpark returns there.
   Answer: _open_
6. **Several runner processes at once?** *Rec:* WAL mode, plus one lock file per change. Two runners may work on
   different changes, never on the same one.
   Answer: _open_
7. **Old `runs.jsonl`:** import it, or start fresh?
   *Rec:* start fresh and leave the file untouched. It holds pre-persona data that doesn't compare well.
   Answer: _open_
8. **Session concept:** what is a "session" in the stats?
   *Rec:* one CLI conversation, a `session_id` column on `calls`. One runner invocation is a `run_id`. Both are
   kept.
   Answer: _open_
9. **No runner to wire into** (added 2026-12-08): phase 0 removes the label runner, so the Goal, build steps 3 and 5
   and the first *Done when* line no longer work. How is the store proved on its own?
   *Rec:* record real calls through `harness.run` with a small command on the lab project; the pipeline writes the
   other rows from phase 3.
   Answer: _open_

## Build steps (draft)

1. Tests first: a temp DB; create a change; record calls; state transitions with event rows; rollup queries.
2. `src/steerme/store.py`: connect (WAL), migrate, small typed functions. No business logic.
3. Wire the current `Runner` (`loop.py`) and `harness.run` so every agent call writes a `calls` row and every park
   or approval writes an `interventions` or `events` row. Replace `runlog.py`.
4. `steer changes` (list + state) and `steer stats [--project] [--change] [--by phase|persona]`.
5. Lab run: one issue through the current label flow; check the rows and `steer stats` output.

## Done when

- A lab issue run leaves correct `changes`, `calls`, `events` and `interventions` rows.
- `steer stats` shows calls, seconds and (where the CLI reports them) tokens per phase and persona.
- `runlog.py` / `runs.jsonl` writes are gone; tests are green.

## Out of scope

Token capture for Codex (phase 2), the new pipeline states being driven (phases 3–5), and the dashboard (phase 6).

## Log

- 2026-12-08: drafted.
