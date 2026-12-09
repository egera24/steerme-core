# Agent session lifecycle research

*Verified against official documentation available on December 8, 2026. “Session” usually means a saved conversation, not a process kept running. Process lifetime, saved context, and provider cache lifetime are separate things.*

## 1. What a headless session is, and what stays idle

- **Claude Code:** A session is a conversation tied to the current directory. Messages, tool calls, results, and model request details are saved locally as plaintext JSONL, so the session can be resumed after the CLI exits. A normal completed `-p` call does not leave its agent process running; background-agent modes are a separate feature. With `-p --no-session-persistence`, it does not save a resumable session. [Claude Code architecture](https://code.claude.com/docs/en/how-claude-code-works) (“plaintext JSONL”), [CLI reference](https://code.claude.com/docs/en/cli-reference) (“cannot be resumed”)

- **Codex CLI:** A session is a saved interactive or non-interactive conversation. `codex exec` runs headlessly and exits; by default it saves session rollout files and supports `codex exec resume`. `--ephemeral` skips those local rollout files. Transcripts are under `$CODEX_HOME/sessions` (default `~/.codex/sessions`); archived sessions are in `archived_sessions`. [Codex CLI reference](https://learn.chatgpt.com/docs/cli/reference) (“without persisting session rollout files”), [Codex troubleshooting](https://learn.chatgpt.com/docs/reference/troubleshooting?translationFallback=pt-BR) (“Session transcripts”)

- **OpenCode:** A session is persisted conversation state, separate from the local CLI client. By default, clients discover or start a shared background server that owns sessions, configuration, integrations, permissions, and tool execution. So an `opencode run` client can exit while the shared server remains running. That server consumes local resources while alive; the docs do not indicate that an idle saved conversation itself keeps the model running. Use `--standalone` for a private server, or disable the shared service if appropriate. [OpenCode CLI intro](https://opencode.ai/docs/cli/) (“shared background server”), [CLI commands](https://opencode.ai/docs/cli/commands/) (“Create the session archived”)

- **Antigravity CLI (`agy`):** A saved conversation is distinct from a CLI process. Headless `agy -p` sends one prompt and exits; runs are stateless by default unless you pass `--continue` or `--conversation`. Streaming JSON mode keeps a continuous process open until stdin closes, so its process does remain active while waiting for more prompts. `--remote-agent` and ACP server mode are separate long-running/remote execution cases. [Headless mode](https://antigravity.google/docs/cli/headless/) (“Headless runs are stateless by default”), [Antigravity changelog](https://antigravity.google/docs/changelog/?tab=cli) (“ACP stdio server”)

In general, a saved local transcript costs disk, not ongoing model inference. Provider prompt caches may live for a limited time after use, but idle transcripts do not generate model calls. Costs are incurred by requests, cache writes/reads where billed, and any process or remote runtime that is actually still running.

## 2. Ending, deleting, retention, and provider caches

| CLI | What ending a call does | Session cleanup |
|---|---|---|
| Claude Code | The call/process exits; its transcript remains resumable unless persistence was disabled. | `--no-session-persistence` applies to print mode. `claude purge` deletes project-scoped local state; `--dry-run` previews it. Transcript retention defaults to 30 days via `cleanupPeriodDays` (minimum 1 day). |
| Codex CLI | `codex exec` exits; saved context remains unless `--ephemeral` was used. | `codex archive` hides a saved session while retaining it; `unarchive` restores it; `delete` permanently removes it. No automatic transcript-retention period was confirmed in the docs reviewed. |
| OpenCode | Client exit does not necessarily stop the shared server. | `opencode session list` and `delete` manage saved sessions; `--archived` creates an archived session. Stop the shared service separately if you intend to stop that server. No automatic session retention default was confirmed. |
| Antigravity CLI | `agy -p` exits after one prompt; the conversation can still be saved. | `agy conversations list`, `clean`, and `compact` manage saved data. Current docs say the CLI now keeps all saved conversations by default; earlier versions pruned beyond the 500 most recent. No current default age expiry was confirmed. |

Local session files can hold sensitive material. Claude documents plaintext transcripts containing prompts, tool inputs/outputs, model request details, file snapshots, spilled tool outputs, and MCP-returned images. Codex advises reviewing transcripts and logs before sharing. Antigravity provides size reporting, including database write-ahead logs. Treat these directories as sensitive and set a finite retention policy; keep pipeline summaries and artifacts separately from raw transcripts. [Claude application data](https://code.claude.com/docs/en/claude-directory) (“not encrypted at rest”), [Codex troubleshooting](https://learn.chatgpt.com/docs/reference/troubleshooting?translationFallback=pt-BR) (“review them first”), [Antigravity conversations](https://antigravity.google/docs/cli/conversations/) (“total on-disk SIZE”)

**Provider-side cache handling:** These are caches, not agent sessions. Anthropic prompt caches have 5-minute default or optional 1-hour TTLs; the docs reviewed describe expiration, not a cache-delete operation. OpenAI prompt caching documents a 30-minute default and optional longer minimums; the requested TTL is not a deletion deadline. DeepSeek describes automatic disk context caching, but I found no user-facing deletion control in the reviewed API docs. Google’s explicit Gemini context-cache resources can be deleted and default to 60-minute expiry. Do not assume CLI session deletion purges a provider cache or provider logs. [Anthropic prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) (“5-minute or 1-hour TTLs”), [OpenAI prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching) (“does not set a deletion deadline”), [DeepSeek context caching](https://api-docs.deepseek.com/guides/kv_cache/) (“enabled by default”), [Google context caching](https://docs.cloud.google.com/gemini/platform/models/capabilities/context-caching?hl=en) (“Delete a context cache”)

## 3. Scope: how long should a session serve?

The proposal “one session until the pipeline ends” preserves continuity, but risks mixing spec, implementation, review, fixes, and integration into a long context that becomes stale or noisy. Long pauses also do not require a live process: the durable pipeline state can persist while all agent processes exit.

The opposite extreme, a new context for every individual API call, loses useful continuity in a task’s code-and-check loop. Comparable systems support task-scoped context: Cline describes one task as one goal and recommends starting fresh when changing features or getting off track. OpenAI Agents SDK offers session history with multiple storage backends; LangGraph uses a durable `thread_id` and checkpointing to pause and resume; Temporal persists workflow event history so work can resume after worker failure. These distinguish a durable workflow/thread from the worker process doing one step. [Cline tasks](https://docs.cline.bot/core-workflows/task-management) (“one task = one goal”), [Agents SDK sessions](https://openai.github.io/openai-agents-python/sessions/) (“session memory”), [LangGraph example](https://docs.langchain.com/oss/javascript/langgraph/thinking-in-graph-api) (“same `thread_id`”), [Temporal durable execution](https://docs.temporal.io/durable-execution) (“replays the Event History”)

**Recommendation:** persist the pipeline run until it reaches a terminal state, but use separate agent sessions per task and role. Continue the same session through a task’s implementation/check loop or fix rounds when the work and context remain relevant. Start fresh for another task, vendor review, or role change; pass a concise handoff plus artifacts instead. The run is the durable unit; an agent session is a resumable work context; a CLI process is a temporary execution.

## 4. Registry and identifiers

Keep a runner-owned registry; CLI session pickers are not a cross-vendor workflow registry. Record the pipeline run and task IDs, vendor/role, CLI version, session ID, exact working directory/worktree, start/end/last-used timestamps, process/job ID, exit code, outcome, and artifact/log locations. Include a context or repository revision identifier so a resumed session can be checked against changed files.

Use states such as `queued`, `starting`, `running`, `waiting_approval`, `parked`, `interrupted`, `completed`, `failed`, `cancelled`, `cleanup_pending`, and `deleted`. These are runner states, not a standard shared by the CLIs.

An ID may be supplied or generated: Claude accepts a caller-provided UUID with `--session-id`; Antigravity returns `conversation_id` in headless JSON; OpenCode exposes session creation/list APIs; Codex supports resume by ID. Store the returned ID immediately and use explicit IDs for resume, never “most recent” in a concurrent runner. [Claude CLI reference](https://code.claude.com/docs/en/cli-reference) (“Use a specific session ID”), [Antigravity headless](https://antigravity.google/docs/cli/headless/) (`conversation_id`), [OpenCode ACP](https://opencode.ai/docs/cli/acp) (“session/list”), [Codex CLI reference](https://learn.chatgpt.com/docs/cli/reference) (“Resume the specified session”)

## 5. Cancellation, crash recovery, concurrency, and upgrades

On Windows, request cooperative cancellation first where available, then wait a bounded grace period. For example, OpenCode ACP has `session/cancel` and `session/close`; Antigravity’s interactive CLI documents Esc as an interrupt. I did not confirm an equivalent headless cancel command for all four CLIs. The runner should launch each CLI and its descendants in a Windows Job Object and terminate that job after the grace period; Microsoft documents Job Objects as a process-group mechanism. `taskkill /T` is a fallback for terminating a process and children. Avoid killing a shared OpenCode server unless it is dedicated to that run. MCP/background tools may spawn processes outside the managed tree, so track explicitly owned services too. [OpenCode ACP](https://opencode.ai/docs/cli/acp) (“session/cancel”), [Antigravity best practices](https://antigravity.google/docs/cli-best-practices) (“interrupt the turn”), [Microsoft Job Objects](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects) (“TerminateJobObject”), [Microsoft `taskkill`](https://learn.microsoft.com/windows-server/administration/windows-commands/taskkill) (“any child processes”)

After a crash, reconcile registry state with process/job inventory and session listings. Mark a vanished worker `interrupted`; do not assume an interrupted turn completed or can be safely replayed. Resume only after checking whether the repository/worktree still exists and whether it has changed. If changed, provide a fresh diff/status summary and require review before continuing. Prevent concurrent resumes of the same session with a runner lock; CLI behavior under concurrent resumes is not consistently documented. Pin CLI/model versions for a run or record them at every step, and treat upgrades as a possible resume compatibility change.

## 6. Standard?

There is **no confirmed cross-vendor convention** for session meaning, state names, retention, cancellation, or deletion. Session IDs, local transcripts, resume, and some form of cleanup are common; lifecycle details differ.

## 7. Runner policy

- **Success:** record outputs and final repository state; stop the process/job; mark the agent session completed; archive or retain it according to policy.
- **Failure:** capture stderr, exit code, and partial artifacts; stop descendants; mark failed or interrupted; resume only through an explicit recovery decision.
- **Park / human approval:** persist the pipeline checkpoint and approval request, then exit the CLI process. Resume later with the exact ID and verify worktree identity.
- **Cancel:** request graceful interruption, then terminate the job tree after timeout; record partial changes and cancellation outcome.
- **Crash/restart:** recover from runner-owned durable state, not from assumptions about whichever CLI session is “latest.”
- **Cleanup:** retain raw transcripts briefly (for example, 30 days), preserve approved summaries/artifacts longer, then use each CLI’s deletion command or a controlled local purge. Verify cleanup; session deletion is not provider-side data erasure.

## Sources

Each quote below is a short identifying phrase from the opened page.

- [Claude Code CLI reference](https://code.claude.com/docs/en/cli-reference) — “Disable session persistence”
- [Claude Code application data](https://code.claude.com/docs/en/claude-directory) — “The default is 30 days”
- [Claude Code architecture](https://code.claude.com/docs/en/how-claude-code-works) — “tied to your current directory”
- [Codex CLI reference](https://learn.chatgpt.com/docs/cli/reference) — “Run without persisting session rollout files”
- [Codex troubleshooting](https://learn.chatgpt.com/docs/reference/troubleshooting?translationFallback=pt-BR) — “Session transcripts”
- [OpenCode CLI intro](https://opencode.ai/docs/cli/) — “one shared background server”
- [OpenCode CLI commands](https://opencode.ai/docs/cli/commands/) — “Delete a session and its child sessions”
- [OpenCode ACP](https://opencode.ai/docs/cli/acp) — “session/close”
- [Antigravity headless](https://antigravity.google/docs/cli/headless/) — “stateless by default”
- [Antigravity conversations](https://antigravity.google/docs/cli/conversations/) — “active” / “idle”
- [Antigravity changelog](https://antigravity.google/docs/changelog/?tab=cli) — “keep all saved conversations”
- [Anthropic prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) — “5-minute or 1-hour TTLs”
- [OpenAI prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching) — “does not set a deletion deadline”
- [DeepSeek context caching](https://api-docs.deepseek.com/guides/kv_cache/) — “enabled by default”
- [Google context caching](https://docs.cloud.google.com/gemini/platform/models/capabilities/context-caching?hl=en) — “Delete a context cache”
- [Cline task management](https://docs.cline.bot/core-workflows/task-management) — “one task = one goal”
- [OpenAI Agents SDK sessions](https://openai.github.io/openai-agents-python/sessions/) — “Server-managed storage in OpenAI”
- [LangGraph durable thread example](https://docs.langchain.com/oss/javascript/langgraph/thinking-in-graph-api) — “same `thread_id`”
- [Temporal durable execution](https://docs.temporal.io/durable-execution) — “replays the Event History”
- [Microsoft Job Objects](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects) — “managed as a unit”
- [Microsoft `taskkill`](https://learn.microsoft.com/windows-server/administration/windows-commands/taskkill) — “any child processes”