# Agent-session lifecycle in a headless Windows pipeline (December 2026)

Scope: four CLIs used non-interactively on Windows. Findings are limited to primary pages I opened; anything not stated there is marked **UNVERIFIED**.

## 1. What a session is, and what an idle one holds

**Claude Code.** A session is "a saved conversation tied to a project directory." It persists as a JSONL transcript under `~/.claude/projects/<project>/<session-id>.jsonl`, alongside auxiliary state (`file-history/`, `tool-results/`, `mcp-tasks/`, `shell-snapshots/`). An idle session therefore costs disk, not a live process; the live cost is in whatever MCP servers, background shells, or hooks are still attached while the process runs. Provider-side prompt cache is server-side and expires on a 5m or 1h TTL (Anthropic docs). **UNVERIFIED:** any published per-session memory figure.

**Codex.** The unit is a *thread* containing *turns* containing *items*. Rollouts are JSONL files under `CODEX_HOME/sessions`, with archived copies under `archived_sessions`. An app-server keeps loaded threads in memory; "If this was the last subscriber, the server unloads the thread after a no-subscriber inactivity grace period." Idle cost is thus disk plus in-memory loading until that grace period. **UNVERIFIED:** exact grace-period length.

**OpenCode.** "By default, OpenCode discovers or starts one shared background server for your user account"; that server "owns sessions, configuration, integrations, permissions, and tool execution." Sessions are database-backed (`opencode debug paths db` prints the SQLite path). `--standalone` gives a private server. Idle cost is shared-server memory plus database storage. **UNVERIFIED:** the concrete default DB path (only the lookup command is documented).

**Antigravity CLI (`agy`).** Conversations are SQLite databases; `agy conversations list` reports on-disk size and `active`/`idle` status, including WAL files — the example shows an 81.3 MB conversation. Histories are "scoped ... directly to your current working directory." Headless `-p` is stateless by default; stream mode keeps one process and one `conversation_id` until stdin closes.

## 2. Ending, archiving, deleting, retention, storage

| CLI | End | Archive / delete | Retention & storage |
|---|---|---|---|
| Claude Code | Exit / SIGTERM; `SessionEnd` hooks run | `claude purge` for stale transcripts; no documented archive command | `cleanupPeriodDays` (default 30 d); plaintext JSONL; sweep pauses if retention cannot be determined |
| Codex | `turn/interrupt`, Ctrl+C, `/exit` | "Archive or restore a saved interactive session by session ID or session name"; "Permanently delete a saved interactive session by session ID or session name" | `history.persistence = "none"`, `history.max_bytes`; `~/.codex/sessions`, `~/.codex/archived_sessions` |
| OpenCode | Exit client; `opencode service stop` | `opencode session delete` — "Delete a session and its child sessions"; `session export --sanitize` | "Session data, configuration, and state are never removed" by uninstall; DB via `debug paths db` |
| Antigravity | Ctrl+C interrupts; twice exits; close stdin in headless | `agy conversations clean` with `--older-than`, `--min-size`, IDs; `compact` keeps backups | Size-based/age-based cleanup; 10 MB + 10-minute idle default for compact |

**Provider cache release:** none of the four exposes a "drop this session's provider cache" command. Anthropic and OpenAI caches are server-side, expire by TTL, and OpenAI states "maintaining a session doesn't guarantee a cache hit." Gemini has explicit caches with delete support, but implicit caching cannot be individually purged. **UNVERIFIED:** any CLI-side API to evict provider cache entries.

## 3. Scope choices and comparable systems

There is no universal scope. Native options:

- **Per call:** Claude `-p --no-session-persistence`; Codex `exec --ephemeral` ("when you don't want to persist session rollout files to disk"); Antigravity `-p` stateless; OpenCode `run --archived` (session exists but hidden from lists).
- **Per task / resumable unit:** Claude `--continue`/`--resume`/`--fork-session`; Codex `exec resume`, `thread/fork`; OpenCode `--session ses_…`; Antigravity `--conversation <id>`.
- **Per group / role / run:** Codex `thread/start` per job with `agents` roles and managed worktrees; Antigravity projects and `/fork`; Claude Agent SDK `SessionStore` adapters; OpenCode shared server keyed by session ID.

Comparable systems make the same split explicit. ACP: "Sessions represent a specific conversation or thread between the Client and Agent," created via `session/new` with `cwd` plus MCP servers, with `session/load`, `session/resume`, and `session/close`. OpenAI Agents SDK: "Sessions give the Agents SDK a persistent memory layer," pluggable storage, and run-context scoping for tenant partitioning. OpenHands: "A conversation is a single agent session on the active backend," with child conversations that may use isolated worktrees.

## 4. Tracking, registry, state, IDs

All four expose IDs and listings: Claude's JSON includes `session_id` and `total_cost_usd`, with `listSessions()` in the Agent SDK and a `~/.claude/sessions/` state directory; Codex emits `thread.started` with `thread_id` and offers `thread/list`, `thread/read`, `codex archive`/`delete`; OpenCode uses `ses_…` IDs with `session list`, `--archived`, and `--format json`; Antigravity prints `conversation_id` and lists IDs, size, mtime, and status. Registry/state locations are per-user and local; **UNVERIFIED:** a cross-CLI shared registry.

## 5. Graceful stop on Windows

- **Claude Code:** SIGTERM exits 143, terminates the running Bash process tree, and runs `SessionEnd` hooks; background work can keep the process alive. Concurrent resume of one session in two terminals "can lose messages" — fork instead. Removing a worktree makes resume fall back to the current directory.
- **Codex:** app-server provides `turn/interrupt`, `thread/backgroundTerminals/clean`/`terminate`, `command/exec/terminate`, and `process/kill` (experimental). Its own examples call `Kill(entireProcessTree: true)` and note: "Kill children before the parent so repository cleanup cannot race a running tool." Daemon restart "may interrupt active or queued work in other chats."
- **OpenCode:** `service start|stop|restart`; `uninstall` "stops registered background services and persistent terminals"; `reload` applies fresh services "at the next step boundary." ACP server "runs until the client closes the connection."
- **Antigravity:** Ctrl+C "interrupts the agent's current turn"; twice exits; headless stream ends on stdin close; `--print-timeout` bounds print mode.

Windows process trees need explicit handling: Microsoft documents job objects where "Operations performed on a job object affect all processes associated with the job object," `TerminateJobObject`, and `taskkill /t` — "Ends the specified process and any child processes started by it." **UNVERIFIED:** that any of the four CLIs uses Windows job objects automatically.

## 6. Privacy, disk, retention

Claude transcripts are plaintext and can contain tool outputs and credentials; the directory sweep pauses when retention cannot be determined, and `--bare` skips it. Codex supports `history.persistence = "none"` and `history.max_bytes`, and `codex delete` removes transcripts plus descendants. OpenCode offers `export --sanitize` and keeps session data even on uninstall; `auth export` explicitly contains secrets. Antigravity's `clean`/`compact` have dry-run, confirmation, active-session protection, and preserve artifact files. Default retention is not uniform: Claude 30 days; others are event- or size-driven, or indefinite until cleaned.

## 7. Standards

ACP is the closest thing to a cross-vendor session lifecycle standard: capability-gated `session/new`, `load`, `resume`, `close`, plus `session/cancel`, with `cwd` and MCP server lists on lifecycle calls and a mandate that `session/close` "cancel any ongoing work for that session" and free resources. MCP standardizes tools, not session retention. Archive/delete/retention semantics remain vendor-specific.

## 8. Verdict on the proposal

*"A session should live until the end of the pipeline and then be ended."*

**For:** every CLI supports resumable, ID-addressable sessions; keeping one thread preserves context, audit trails, and (until expiry) prompt-cache reuse; archive is reversible in Codex, OpenCode, and Antigravity.

**Against:** idle sessions still occupy disk (Antigravity's example reaches 81.3 MB) and app-server memory; background terminals and MCP connections can outlive the turn; concurrent access is unsafe in Claude and actively protected against in Antigravity; worktree removal invalidates Claude's resume directory; transcripts may hold credentials; and provider caches expire regardless, so "keep until pipeline end" does not guarantee a cache hit.

**Recommendation:** use a session per pipeline run (or per resumable task group), record its ID in pipeline state, never share one session across parallel workers, and at pipeline end explicitly interrupt the turn, stop child processes/terminals/MCP children (on Windows via job objects or `taskkill /t`), then archive; delete on a separate retention policy (`claude purge`, `codex delete`, `opencode session delete`, `agy conversations clean`). For independent stateless calls, prefer the ephemeral flags rather than creating long-lived sessions.

## Sources

- https://code.claude.com/docs/en/sessions
- https://code.claude.com/docs/en/headless
- https://code.claude.com/docs/en/claude-directory
- https://code.claude.com/docs/en/prompt-caching
- https://code.claude.com/docs/en/agent-sdk/sessions
- https://developers.openai.com/codex/noninteractive
- https://developers.openai.com/codex/cli/reference
- https://developers.openai.com/codex/app-server
- https://developers.openai.com/codex/config-advanced
- https://developers.openai.com/codex/hooks
- https://opencode.ai/docs/cli/
- https://opencode.ai/docs/cli/commands/
- https://opencode.ai/docs/server/
- https://antigravity.google/docs/cli/headless/
- https://antigravity.google/docs/cli/reference/
- https://antigravity.google/docs/cli/conversations/
- https://agentclientprotocol.com/protocol/session-setup
- https://openai.github.io/openai-agents-js/guides/sessions/
- https://docs.openhands.dev/openhands/usage/agent-canvas/conversations
- https://platform.openai.com/docs/guides/prompt-caching
- https://ai.google.dev/gemini-api/docs/caching?lang=rest
- https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects
- https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/taskkill