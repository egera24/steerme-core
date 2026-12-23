# Phase 4a: Live harness, watchdog and `steer doctor`

**Status:** not started · **Depends on:** 3 · **Blocks:** adapter contract, two-way live channel / ACP, normalized events,
live call state, watchdog, `steer doctor` (cross-cutting) + phase 3 carry-overs

Split out of [phase 4b](phase-4b-planitarium-to-assembler.md) on 2026-12-23 (owner) so the live harness, the watchdog and
`steer doctor` are tested and proven before the five coding stages rely on them. Phases 5–10 keep their numbers.

## Goal

Upgrade the agent harness underneath the pipeline before multi-agent coding starts:
1. Test `opencode acp` and `agy acp` hands-on on this PC and choose the two-way transport per tool.
2. Put all vendor tools behind one transport-independent adapter contract and one capability table (one file per tool).
3. Stream common normalized live JSON events, with mid-call warning and clean-stop control ("walkie-talkie"), chunk-safe
   secret masking, and stopped-call session/token recovery across all four tools.
4. Record each call in SQLite when it starts (not only when it ends), add `tool_calls` and `tool_failures` metrics, and
   fix mid-session backup context switching.
5. Build the watchdog script and `steer doctor`, and close the small carry-overs from phase 3.

## Already decided

- Every agent call starts clean, without the owner's personal setup (DECISIONS, 2026-12-11).
- A watchdog script watches a running agent call from its live event stream: one warning on clear loop signs, then a
  clean stop; silent hangs and task caps stop without a warning (DECISIONS, 2026-12-11).
- Full call records stay compressed in `~/.steer/records/` with secrets masked; figures a tool doesn't report stay empty,
  never estimated (DECISIONS, phase 2 & phase 3).
- `steer doctor` is built in this phase (owner, 2026-12-23), and the hands-on ACP test runs at the start of this phase
  before building the live channel (owner, 2026-12-23).

## Discuss first

### Step 0 (at the start of this phase): hands-on ACP check

1. **Testing `opencode acp` and `agy acp` on this PC** (2026-12-23, from the harness review): today all four adapters run
   one-shot CLI calls (`-p` / `exec` / `run`), which cannot receive a mid-call warning or a clean stop. OpenCode and
   Antigravity have native ACP (`opencode acp`, `agy acp`); Claude has its own tested `--input-format stream-json`
   (and no native ACP without a third-party Node bridge).
   Test `opencode acp` and `agy acp` in a throwaway folder against five checks before writing the live adapter code:
   1. **Tokens:** exact input, output and cache token figures are still reported (deal-breaker for metrics if hidden).
   2. **Two-way control:** accepts a mid-call warning message and a clean stop while working, and still returns
      `session_id` and partial tokens.
   3. **Clean start & login:** runs inside `~/.steer/tools/<tool>` with zero personal setup loaded, while keeping the
      subscription login.
   4. **Permission locks:** read-only rules (including Antigravity's `PreToolUse` gate or ACP permission callback) and
      forbidden-command blocks (`gh pr merge`, `git push --force`, push to `main`) still hold.
   5. **Windows child pipes:** a background child process started by the agent does not hang SteerMe's stream reader.

   *Rec:* if all five pass, one shared ACP client serves OpenCode and Antigravity while Claude stays on native
   `stream-json`; for any tool that fails one of the five, use its native fallback (OpenCode's local server, tried on
   2026-12-11, or `agy --input-format stream-json`).
   Answer (2026-12-23, owner, in part): run this test at the beginning of phase 4a, then confirm the transport choice from
   the test results.
   Answer: _open_ (waiting for the hands-on test at phase start)

### Common adapter contract, events and store

2. **Transport-independent adapter contract and single capability table** (2026-12-23): `adapters/__init__.py` currently
   assumes every adapter returns a one-shot CLI `Command(argv, stdin, env)` for `proc.run`, and tool rules are split across
   `TOOLS` and `Persona.provider` in `personas.py`, `_ADAPTERS` in `adapters/__init__.py`, `no_extras` in `base.py`, and
   role checks inside `antigravity.py` and `codex.py`. Adding a new vendor touches three files.
   *Rec:* each adapter owns how it runs (`start` / live stream / `warn` / `stop` / `doctor`) and declares one
   `Capabilities` record (`default_provider`, `allowed_roles`, `supports_resume`, `supports_live_warning`,
   `supports_extras`, `supports_personal_setup`) in a single registry, so adding a tool or changing its transport touches
   one adapter file only.
   Answer: _open_

3. **Two-way live channel and Windows child-process containment** (2026-12-23): `proc.py` currently writes output to
   temporary files and reads them only after the process exits, because on Windows a leftover child process can inherit a
   standard pipe and hang reads forever.
   *Rec:* keep the Windows Job Object (`_KILL_ON_JOB_CLOSE`, no breakaway) and POSIX process-group containment, tail output
   safely (file tailing or non-inheritable handles so leftover children never block EOF), and expose two live controls on a
   running call: `send_warning(text)` and `request_stop()` (10-second grace period before a hard kill).
   Answer: _open_

4. **Common live JSON events ("event normalization"), stopped-call recovery and chunk-safe secret masking** (2026-12-23):
   each tool prints different JSON event names while working. Also, stopped-call recovery (`session_id`, partial tokens and
   `incomplete = True` when a call stops before its final event) is only built in `claude.py` today, and `records.py`
   (`_streams`) only reassembles streamed text chunks for Antigravity CLI's `step_update`.
   *Rec:*
   - Each adapter translates live vendor JSON into one small SteerMe event set (`call.started`, `message.delta`,
     `tool.started`, `tool.completed`, `tool.failed`, `usage.updated`, `call.completed`) for the watchdog and later UI,
     while `records.py` still archives the untouched vendor JSON lines (masked) in `.jsonl.gz`.
   - Extend stopped-call recovery (`session_id`, partial tokens, `incomplete = True`) to OpenCode, Antigravity and Codex.
   - Extend `_streams` in `records.py` so secrets split across streamed `delta` chunks are masked for every tool and
     transport, not only Antigravity CLI.
   Answer: _open_

5. **Saving each call in SQLite when it starts, plus tool-call metrics** (2026-12-23; also noted in
   [phase 6](phase-6-progress-page.md), question 10): `engine.ask()` currently writes to `calls` and `sessions` only after
   the whole call finishes. During a 30-minute run, or after a crash or PC freeze, SQLite shows nothing running and loses
   the `session_id` emitted at startup.
   *Rec:* one numbered SQLite migration on `calls`:
   - allow `outcome = 'running'` (written before the agent starts, updated with `session_id` as soon as the first `init`
     event arrives, updated if a backup takes over, and finalised on exit; leftover `'running'` rows on restart are marked
     interrupted with `incomplete = 1`, and `store.stats()` keeps finished totals clean);
   - add `tool_calls` and `tool_failures` columns (counted from normalized `tool.completed` / `tool.failed` events; `NULL`,
     never `0`, when a tool does not report individual steps) and show them in `steer stats`.
   Answer: _open_

6. **Rebuilding full context when a follow-up call switches to a backup vendor** (2026-12-23; owner asked to discuss
   separately): when a resumed session (`session != None`, e.g. turn 2 of a stage check or Phase 4b `Forge` round 2) hits a
   429 quota or outage error, `runner.py` currently switches to the backup persona on another vendor with `session = None`
   and sends *only* the short follow-up prompt, without the earlier conversation.
   *Rec:*
   - Pipeline stages pass a full reconstructed `fallback_prompt` whenever `session` is used (in `prompt_factory.py`,
     `_fix_prompt(..., resumed=False)` already builds it; in Phase 4b `Forge`, the task packet + current diff + failing
     check output).
   - For manual `steer call <id> "question" --follow-up` (where SteerMe has no stage packet to reconstruct free-form chat),
     do **not** silently ask a cold backup model a follow-up question out of context — stop and tell the owner instead.
   Answer: _open_

7. **Cross-tool `extras` (`SKILL.md` recipe cards and MCP servers across all agents)** (2026-12-23, from the harness guide,
   to discuss): `_extras.yaml` is empty on purpose today (DECISIONS, 2026-12-11) and `extras/` is wired for Claude only.
   The harness guide proposes storing canonical vendor-neutral `SKILL.md` skills and MCP server definitions once and having
   each adapter translate them into its runtime's folder layout (`~/.steer/tools/<tool>/`).
   To settle:
   - keep `_extras.yaml` empty by default and build the OpenCode + Antigravity `extras` translator **on demand** when the
     first real extra is needed and passes a replay check, *or* wire the translator into OpenCode and Antigravity now so
     every adapter accepts `SKILL.md` and MCP extras uniformly?
   *Rec:* agree on the one neutral folder layout in `personas/extras/` now, keep `_extras.yaml` empty by default, and wire
   OpenCode/Antigravity either when the first real extra is tried or as a small adapter step if cheap after question 1.
   Answer: _open_

### Watchdog and `steer doctor`

8. **The watchdog** (moved from phase 4, question 29; added 2026-12-11 by the owner, from the
   [watchdog research](../research/2026-12-11-watchdog.md)): a script that reads the agent's live event stream.

   | Sign | Starting limit | What happens |
   |---|---|---|
   | Same action, same result, in a row | 3 times | Warn once; at the next repeat, stop |
   | Same test fails, files unchanged | 3 times | Warn once; at the next repeat, stop |
   | Same test fails despite edits | 5 times | Warn once; at the next repeat, stop |
   | Model silent, no command running | 5 min | Stop |
   | One command running | 10 min; the project's tests keep their own limit (15 min today) | Stop |
   | Task limit on time or tokens | as set | Stop |
   | Usage limit, outage, PC asleep | – | Clock pauses; if it lasts, park as "not the agent's fault" |
   | Two actions alternating, files back to an earlier state, number of steps, no file change for 20 min, CPU, commits | – | Log only, judged after the lab run |

   Claude's "still running" lines don't count as activity. After a trip:
   - clean stop through the tool's own channel; if it isn't finished in 10 seconds, hard stop as today;
   - once everything has ended (in Phase 4b writing stages): a "wip" commit on the group's own branch after a secret check,
     removed or squashed before the Guardian looks;
   - park, with one screen: what tripped, the last actions (secrets masked), what changed, and two choices: go on in the
     same session (suggested after a hang or an outage) or start fresh with a short note (suggested after a loop).

   Answer (2026-12-11, owner): as listed. The numbers are starting values; no study gives proven ones, so the lab run tunes
   them.
   The PC itself running out of memory or freezing is a separate topic: [phase 9](phase-9-security.md), question 10 (note:
   `proc.py` already defines `JobMemoryLimit` on its Windows Job Object).
   Still open: how long a pause may last before it parks; how much extra a resume gets after a task limit was hit; whether
   a watchdog stop counts as one of the 3 rounds; the time limits don't fit together yet (a builder call may take 45 min,
   the lab project allows 30 per task, the default is 60); and whether the watchdog runs on read-only calls too (silence /
   repeat checks) before Phase 4b builds `Forge`.

9. **`steer doctor` pre-flight health and login check** (2026-12-23, owner: build in Phase 4): today a missing CLI, an
   expired login in `~/.steer/tools/<tool>`, or a broken gate is only noticed mid-run when a stage parks.
   *Rec:* `steer doctor` checks without spending model tokens (plus an optional `--live` one-word ping):
   - every active persona's CLI executable found + version;
   - clean home folders (`~/.steer/tools/<tool>`) present, free of stray personal skills/configs, and holding a valid login;
   - Antigravity's `gate.py` hook actively denying writes;
   - `ai-memory` command reachable (`recall.py`) and `backup_folder` reachable when configured;
   - `gh` logged in and registered projects' `main` branch protection + secret scanning on.
   Answer (2026-12-23, owner, in part): build in Phase 4 (here in 4a). Exact check list above to confirm when starting 4a.
   Answer: _open_

### Carried over from phase 3

Deferred from the phase 3 review and lab run (2026-12-20, owner) so PR 4 could merge cleanly without losing them (moved
here from phase 4, questions 37–39):

10. **Settling a gap from a rejection note** (from PR 4 review): the Charter lists how each gap was settled
    (`project`, `asked` with a `Q-n`, `assumption` with an `A-n`). When the owner's rejection note removes an
    assumption and directly states what to do, there is no honest way to record that.
    *Rec:* add a fourth source `rejection` with the rejection number as its reference (`R-1`), checked by a script
    against the owner's rejection notes.
    Answer: _open_

11. **Fixing the form after the Prompt Factory** (from PR 4 review; phase 3 question 32, point 3: "a wrong request is
    fixed in the form, and the change starts again from there"): today `steer form` refuses a change past the Initial
    Prompt and points to `steer reject`, which edits the Charter only.
    *Rec:* let `steer form` reopen the form until the Charter is approved, send the change back to the Initial Prompt,
    and keep the owner's earlier answers only where their gap still exists.
    Answer: _open_

12. **Drive-letter-free off-PC backup** (owner request, 2026-12-14): Google Drive moved from `D:` to `G:`, showing
    that relying on a synced drive letter is fragile. Upload the encrypted backup directly to Google Drive (its API, by
    folder id or name) instead of writing into a synced folder. Decide here which phase owns it (e.g. phase 4a, 6 or 9).
    *Rec:* keep the synced-folder backup working for now and schedule the Drive API upload in phase 6 or phase 9 (since
    it introduces OAuth credentials).
    Answer: _open_

## Build steps (draft)

Tests come first in every step.

1. Hands-on ACP test (`opencode acp`, `agy acp`) on this PC; record real stream fixtures in `tests/fixtures/`.
2. Adapter contract + `Capabilities` registry (`src/steerme/adapters/` and `personas.py`); remove duplicate tool lists.
3. Live two-way execution in `proc.py` / adapters + normalized event stream + stopped-call recovery across all four tools +
   chunk-safe secret masking in `records.py`.
4. Store migration #7 (`calls` live `'running'` state, `tool_calls`, `tool_failures`), live `session_id` save, and
   `fallback_prompt` context rebuild in `runner.py` / `prompt_factory.py` / `cli.py`.
5. Watchdog module (tested with fake looping, silent and slow-healthy agents: warning once, clean stop, hard-stop fallback,
   nothing lost).
6. `steer doctor` + phase 3 carry-overs (`R-n` gap source, `steer form` reopen).
7. Lab run on `agent-delivery-lab`: `steer doctor`, live-streamed calls across Claude, OpenCode and Antigravity, one forced
   mid-session fallback, and a controlled watchdog stop, with live `calls` rows and tool counts verified in `steer stats`.

## Done when

- Adding or changing a tool's transport touches one adapter file only, and `steer doctor` checks every configured tool.
- A running call appears in SQLite immediately with its `session_id`, and `steer stats` shows `tool_calls` / `tool_failures`.
- A mid-session fallback gives the backup vendor full reconstructed context (and never sends an orphan follow-up).
- Fake-agent tests and a lab check prove the watchdog warns once on a loop, stops cleanly, and keeps partial tokens and
  masked records across all active tools.

## Out of scope

New pipeline stages after the Charter (`Planitarium → Assembler` is [phase 4b](phase-4b-planitarium-to-assembler.md);
re-planning and the model exam are [phase 4c](phase-4c-replanning-and-exam.md)).

## Log

- 2026-12-23: created at the owner's request by splitting phase 4 into 4a / 4b / 4c and folding in the harness review
  items (ACP test, adapter contract + capabilities, live normalized events, live `calls` state + tool metrics, mid-session
  backup context rebuild, cross-tool `extras` question, watchdog, `steer doctor`, and phase 3 carry-overs).
