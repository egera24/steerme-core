# Agent session lifecycle in a headless coding pipeline

## Bottom line

In all four CLIs a “session” is a **persisted conversation plus an identifier**, not a live process. A headless call normally exits and leaves only files and a provider-side prompt cache. The exception is OpenCode, whose CLI is a client of a shared background server that keeps running and owns sessions [10]. No CLI requires a “close”; all provide delete, archive, expiry or non-persistence. The proposal “one session until the end of the pipeline” should **not** be the default: approval waits of hours or days exceed every provider cache lifetime, and long transcripts cost more to replay while accumulating drift.

## 1. What a session is, and what remains after the call returns

| CLI | Headless entry | After return | Durable state | Idle cost |
|---|---|---|---|---|
| Claude Code | `claude -p` | Process exits | JSONL transcript `~/.claude/projects/<project>/<session-id>.jsonl` | Disk only; no server |
| Codex | `codex exec` | Process exits | Rollout JSONL `~/.codex/sessions/YYYY/MM/DD/rollout-…jsonl` plus SQLite index | Disk only |
| OpenCode | `opencode run` | Client exits; **shared server stays** | Sessions in `opencode.db` | Server RAM/CPU, no model spend |
| Antigravity | `agy -p` | Process exits | Per-conversation SQLite DB and `brain/<id>/` transcript | Disk only; daemon only if started |

Claude Code: “A session is a saved conversation tied to a project directory” [1]. `-p` runs are excluded from the session picker but remain resumable by ID [1]. `--no-session-persistence` suppresses transcript writes for one run [1]. Background sessions (`--bg`) are different: “A separate supervisor process runs them” [4], with states Working, Needs input, Idle, Completed, Failed and Stopped [4].

Codex: `codex exec` exits; each thread is a rollout file, with SQLite metadata derived from it [9]. `--ephemeral` means “you don’t want to persist session rollout files to disk” [6]. The app-server, not `exec`, unloads an inactive thread after a 60-second default [8].

OpenCode is the outlier: by default every local client connects to “one shared background server for your user account, which owns sessions … and tool execution” [10]. Even after `opencode run` returns, that server and its loaded sessions remain. Use `--standalone` or a dedicated `--server`, and stop it at pipeline end.

Antigravity: `-p` “sends a single prompt … and exits” [14]. `agy remote-control start` additionally registers an OS service, but only if you ask for it.

**Provider side.** Nothing is held open per session. The only live residue is prompt cache entries: Anthropic 5 minutes standard or 1 hour extended [17]; OpenAI 30 minutes default, 12 hours optional, or 5–10 minutes for `in_memory` on earlier models [19]; Gemini best-effort up to 24 hours in RAM [22]; DeepSeek disk cache cleared “usually within a few hours to a few days” [20]. Idle cache storage is not separately billed, but a resume after a long park pays full-price input to rebuild it.

## 2. Does a session ever need to be ended?

Operationally yes: **the process ends per call; the record must later be reaped.** No automatic end-of-session handshake with the provider exists.

| CLI | End / not persist | Delete / archive | Automatic retention |
|---|---|---|---|
| Claude Code | `--no-session-persistence`, `CLAUDE_CODE_SKIP_PROMPT_HISTORY`, `SessionEnd` hook | `claude purge <project>`, `claude rm <id>` (list only; transcript stays), delete files | `cleanupPeriodDays`, default 30 days, minimum 1 [2] |
| Codex | `--ephemeral` | App-server `thread/unarchive`; CLI `codex archive`/`codex delete` appear in third-party guides (UNVERIFIED officially) | No age-based rollout sweep documented in pages opened (UNVERIFIED that none exists) |
| OpenCode | Do not keep the shared server; `DELETE /session/:id` | “Delete a session and all its data” [11]; archive via `PATCH` [12]; `opencode run --archived` [13] | No automatic retention documented (UNVERIFIED) |
| Antigravity | `agy conversations clean`, F4 delete | `agy conversations clean --older-than 30d --keep-recent 10`, or by size/ID [15]; `agy conversations compact` [15] | No default age documented; an issue reports a hard-coded 500-conversation prune (UNVERIFIED officially) |

**Provider data release.** Anthropic deletes API inputs and outputs “within 30 days” and offers ZDR contracts [16]; OpenAI retains abuse logs “for up to 30 days” and offers ZDR/Modified Abuse Monitoring [18]; Google keeps logs 55 days by default, configurable to 7/14/28/55, and paid-service data is not used for training [21][22]; DeepSeek publishes no fixed API retention window or ZDR tier in the API docs I opened, and its policy permits training with an opt-out — treat prompts as retained (UNVERIFIED beyond the policy summary). I found **no documented API call to delete a provider prompt cache** for any of the four; expiry is the only release mechanism.

## 3. Scope: when should a session start and stop?

Comparable systems converge on **task-scoped, not pipeline-scoped**, sessions:

- Cline: “one task = one goal”; a new feature starts a new task, and `/newtask` packages a distilled handoff [23].
- Goose: “We recommend creating new sessions for new tasks to reduce the chance of doom spiraling” [24].
- OpenHands separates the conversation from the sandbox: the sandbox pauses after 20 minutes idle, is force-paused after 12 hours, and is deleted after 10 days, while the conversation record survives [25].
- Devin treats a session as a long-lived cloud object: archive puts it to sleep, terminate is irreversible [26].
- OpenAI Agents SDK sessions are history stores, in-memory by default [27]; LangGraph uses a `thread_id` as durable identity with checkpoints per superstep [28]; Temporal uses a workflow plus event history, and a waiting workflow “consumes no compute” [29].
- Ralph-style fresh-context loops deliberately discard the session every iteration and keep state on disk [30].

**For “session until pipeline end”:** continuity across spec → plan → tasks → review, no handoff loss, one audit trail, and cache hits while calls are close together.

**Against:** (a) cache lifetimes are minutes to hours, so a park of hours or days guarantees a miss anyway; (b) every extra turn replays a larger transcript at full input price; (c) long contexts drift and lose early decisions — exactly what Cline, Goose and Ralph avoid; (d) one bad turn contaminates every later stage; (e) concurrent resume is unsafe — “both write to one transcript” and messages can go missing [1]; (f) crash or model upgrade makes one giant session unrecoverable; (g) Claude’s transcript entry format “changes between versions” [1].

**Verdict:** a pipeline is a durable workflow, not a session. Use task-scoped sessions, and reuse one session only inside a short code-and-check loop where iterations are minutes apart.

## 4. Tracking and identifiers

- **Claude Code:** ID is returned after the call in `--output-format json` as `session_id`; it can be assigned in advance with `--session-id`, which “must be a valid UUID” [5]. `claude agents --json` lists background session state; `-p` sessions are hidden from the picker [1][4].
- **Codex:** the ID arrives at start (UUID/thread name); resume with `codex exec resume <SESSION_ID>` or `--last` [7]. Pre-assignment is not in the CLI reference (UNVERIFIED absence). `codex resume` lists sessions; the app-server exposes thread listing/read.
- **OpenCode:** create a session first via `POST /api/session`, then run with `--session`; `GET /api/session` lists with `archived` and `directory` filters, and `/api/session/active` lists what is running [12][13].
- **Antigravity:** the UUID is the conversation ID; resume with `agy --conversation <id>`; `agy conversations list` enumerates them [14][15]. Pre-assignment is undocumented (UNVERIFIED).

Useful states: `created → running → waiting_input → parked → resuming → completed | failed | cancelled | orphaned | expired`. Claude’s own UI states are a good subset [4]; OpenHands adds sandbox states PAUSED/RUNNING/STARTING/MISSING/ERROR [25].

## 5. Graceful end, cancellation and crash recovery on Windows

Use a **Job Object per agent call**: Windows associates child processes with the job by default, and `TerminateJobObject` terminates “all processes associated with a job” [31]. Set `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` so a runner crash cannot leave MCP stdio servers, shells or grandchildren behind [31]. `taskkill /T` alone is weaker: it races with process creation, and detached/breakaway processes escape.

Sequence: (1) ask the tool to stop — Claude `claude stop <id>` [4], OpenCode `POST /session/:id/abort` or `/interrupt` [11][12], Codex/Antigravity send Ctrl+C/SIGINT; (2) wait 5–10 seconds for the turn to checkpoint; (3) terminate the job. Antigravity reports `CANCELED`/`INTERRUPTED` and supports `--print-timeout` [14]; Claude supports `--max-turns` and `--max-budget-usd`; Codex has no turn cap in the docs opened, so enforce a wall-clock timeout externally.

**Resume hazards.** Pass the same working directory and sandbox flags again (Codex reuses them; override with `-C`) [7]. If the repository moved, the worktree was deleted, or the model/CLI version changed, start a fresh session from a handoff artifact rather than resuming. For any possibility of concurrent resume, use Claude `--fork-session` [1]; OpenCode can fork via API; Codex can fork (`codex exec fork`). A removed worktree does not destroy Claude’s transcript, but file references in it may no longer resolve.

**Crash recovery.** On runner start, for every record in `running`, check PID plus process start time; if absent, mark `orphaned`. Inspect the transcript tail for a partial turn, and `git status`/`HEAD` in the worktree. Resume only if the last turn is complete and the base commit matches; otherwise re-dispatch the task fresh. Take a per-session lock in the registry so two workers cannot resume one session.

## 6. Privacy and disk

Claude transcripts are plaintext and “not encrypted at rest”; anything a tool reads or prints is written, including file contents, command output, the system prompt and tool definitions [2]. Default retention is 30 days [2]. Codex rollouts contain every message, tool call, output and token count plus session metadata (cwd, git branch/commit, provider, version) [9]; no size cap was documented. OpenCode stores everything in one SQLite database with WAL, unencrypted; one reported installation measured 1.3 GB for the DB alone (observed, not an official figure). Antigravity writes one SQLite DB per conversation plus a JSONL transcript; its own docs show 21.6 MB for one conversation and 178.8 MB including subagents [15].

Recommended: 7–14 days for successful task transcripts, 30 days for failures, derived artifacts (diff, test log, review findings) retained with the run; purge sensitive repositories immediately after merge. Use `--no-session-persistence` for read-only review calls whose transcript has no later value.

## 7. Is there a standard?

**No.** There is no cross-vendor session format, state model, or close/expire convention. “Session”, “thread”, “conversation” and “workflow” mean different things: a saved transcript (Claude/Codex), a server-owned object (OpenCode/Antigravity/Devin), a checkpoint key (LangGraph), or a durable execution (Temporal). The nearest common ideas are a UUID plus a persisted event history, and those are conventions, not standards.

## 8. Recommendation for this pipeline

Treat the **pipeline run** as the durable unit and the **session** as a disposable execution context.

**Lifecycle:** one session per task per role. Author session covers the task’s code-and-check loop, reused only while iterations are close together (under ~30–60 minutes) and the worktree is unchanged. Reviewer gets a fresh session seeded with spec, diff, test evidence and prior findings. Fix rounds get a new author session or a fork; never reuse the reviewer’s session for fixes. Integration gets its own session. At task completion, close and reap.

**Record per session:** `run_id`, `task_id`, `role`, `tool`, `vendor/model`, `cli_version`, `session_id`, `transcript_path`, `cwd`, `worktree`, `base_commit`, `pid` + process start time, `job_id`, `state`, `started_at`, `last_heartbeat`, `ended_at`, `exit_code`, `resume_count`, `parent_session_id`, `token/cost`, `handoff_path`.

**On success:** require exit 0 and schema-valid result; write the handoff/summary; mark `completed`; release the job; keep the transcript per retention; optionally archive/delete via the tool.

**On failure:** capture stderr, exit code and transcript tail; kill the job; mark `failed`; retry at most once, and only with a fresh session unless the transcript proves the turn never started.

**On park (approval):** end the process; store the ID and handoff; mark `parked`; release all local resources. Do not keep Claude/Codex/agy processes or the OpenCode server alive for hours. On approval, verify base commit and tool version; resume only if unchanged, else start fresh.

**On cancel:** call the tool’s stop/abort, wait, then `TerminateJobObject`; mark `cancelled`; keep the partial transcript for diagnosis but do not resume it.

**On crash:** mark all `running` records `orphaned`; reconcile PID liveness, transcript tail and git state; resume complete turns, re-dispatch incomplete ones; break stale session locks only after confirming the owning PID is dead.

**Retention:** 7–14 days success, 30 days failure, artifacts longer; delete Antigravity conversations with `agy conversations clean`, OpenCode with `session delete`, Claude with `purge`/file deletion, Codex with its archive/delete commands.

## Sources

1. https://code.claude.com/docs/en/sessions — “A session is a saved conversation tied to a project directory.” Accessed 2026-12-08.
2. https://code.claude.com/docs/en/claude-directory — “The default is 30 days and the minimum is 1”; “Transcripts and history are not encrypted at rest.”
3. https://code.claude.com/docs/en/headless — “capture the session ID to resume a specific one.”
4. https://code.claude.com/docs/en/agent-view — “A separate supervisor process runs them.” States table: Working, Needs input, Idle, Completed, Failed, Stopped.
5. https://code.claude.com/docs/en/cli-reference — `--session-id` “must be a valid UUID.”
6. https://developers.openai.com/codex/noninteractive — “Use `--ephemeral` when you don’t want to persist session rollout files to disk.”
7. https://developers.openai.com/codex/cli/reference — “Resume an exec session by ID or add `--last`.”
8. https://developers.openai.com/codex/config-file/config-reference — `thread_unload_delay_secs` “Defaults to 60 seconds.”
9. https://github.com/openai/codex/blob/main/codex-rs/rollout/src/list.rs — “`~/.codex/sessions/YYYY/MM/DD/rollout-YYYY-MM-DDThh-mm-ss-<uuid>.jsonl`.”
10. https://opencode.ai/docs/cli/ — “one shared background server for your user account”; “owns sessions, configuration, integrations, permissions, and tool execution.”
11. https://docs.opencode.ai/docs/server/ — “Delete a session and all its data”; “Abort a running session.”
12. https://opencode.ai/v2/docs/api — “List sessions”; “Delete session”; “List active sessions”; “Update session.”
13. https://opencode.ai/docs/cli/commands — `opencode run --archived`; `opencode session list`; `opencode session delete`.
14. https://antigravity.google/docs/cli/headless/ — “sends a single prompt to the agent, streams or returns the response, and exits”; `--print-timeout` “0s means no limit.”
15. https://antigravity.google/docs/cli/conversations — “`agy conversations clean` to delete saved conversations by age”; “`agy conversations compact`.”
16. https://privacy.anthropic.com/en/articles/7996866-how-long-is-my-organizations-data-stored — “automatically delete inputs and outputs on our backend within 30 days.”
17. https://platform.claude.com/docs/en/build-with-claude/prompt-caching — “minimum lifetime of 5 minutes (standard) or 1 hour (extended).”
18. https://developers.openai.com/api/docs/guides/your-data — abuse logs “retained for up to 30 days.”
19. https://platform.openai.com/docs/guides/prompt-caching — default 30 minutes, optional 12 hours; earlier models “5 to 10 minutes of inactivity, up to one hour.”
20. https://api-docs.deepseek.com/guides/kv_cache — “cleared, usually within a few hours to a few days.”
21. https://ai.google.dev/gemini-api/docs/logs-policy — “retained for a default maximum period of 55 days.”
22. https://ai.google.dev/gemini-api/docs/caching — “best-effort time to live (TTL) of up to 24 hours in memory”; paid data “never used to train models.”
23. https://docs.cline.bot/core-workflows — “one task = one goal.”
24. https://block.github.io/goose/docs/guides/sessions/session-management — “We recommend creating new sessions for new tasks.”
25. https://docs.openhands.dev/enterprise/environment-variables — idle pause 1200 s; 12-hour maximum; delete after 864000 s.
26. https://docs.devin.ai/api-reference/v3/sessions/post-organizations-sessions-archive — “Archive session and put it to sleep if currently running”; terminate “cannot be resumed.”
27. https://openai.github.io/openai-agents-python/ref/memory/sqlite_session — “By default, uses an in-memory database that is lost when the process ends.”
28. https://github.com/langchain-ai/langgraph/blob/main/libs/checkpoint/README.md — “a thread is a unique ID assigned to a series of checkpoints.”
29. https://docs.temporal.io/ai/cookbook/human-in-the-loop-python — “while waiting, the agent consumes no compute resources.”
30. https://ghuntley.com/ralph — “`while :; do cat PROMPT.md | claude-code ; done`.”
31. https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects — “terminating all processes associated with a job”; children “are also associated with the job.”
32. https://antigravity.google/docs/cli/commands/resume — `agy --conversation <conversation-id>`; F4 delete.
33. https://github.com/seanthegeek/doubleagent/blob/main/analyzer/research/antigravity.md — observed `conversations/<id>.db`, `brain/<id>/` transcripts and `presence/<id>.lock` (third-party reverse engineering, not official).