# Coding‑agent watchdogs: research report

**Method.** I opened primary docs/source where reachable; search snippets that were not opened are marked UNVERIFIED. Facts are attributed; judgements are mine. Numbers are tagged **[S]** (taken from a source) or **[O]** (my proposal). "W" = the owner's watchdog idea, "B" = result block, "G" = Guardian/DECIDED, "Q" = questions.

## 1. What existing tools actually watch

| Tool | Exact signal / number | Action on trip |
|---|---|---|
| OpenHands stuck detector | Docs: action‑observation 4+, action‑error 3+, monologue 3+, alternating A/B 6+, context‑window errors [S]. Source scans a 20‑event window; nudge at threshold, hard‑stuck when streak **exceeds** threshold; alternating detector checks A/B pairs; context‑window detector currently returns `False` [S]. | Warn first, then `AgentStuckError`. |
| mini‑SWE‑agent | `DefaultAgent.run` loops `step()`; finish is magic string `COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT`; `LimitsExceeded`, `FormatError`, `TimeoutError`, `UserInterruption` inherit `InterruptAgentFlow` [S]. Opened docs show no repetition detector; a `cost_limit: 3.0` config exists only in an unopened snippet — UNVERIFIED. | Exception ends run. |
| Gemini CLI | `TOOL_CALL_LOOP_THRESHOLD=5`, `CONTENT_LOOP_THRESHOLD=10`, `CONTENT_CHUNK_SIZE=50`, `MAX_HISTORY_LENGTH=5000`, LLM check after turn 30, every 10 turns (min 5, max 15), confidence 0.9 with a double‑check model; detects repeated tool‑call cycles k=1..5 and content chanting [S]. | "Two‑strike": count 1 aborts the stream and injects a hidden `System: Potential loop detected…` recovery turn; count >1 emits `LoopDetected` and terminates; if `boundedTurns<=1`, emits `MaxSessionTurns` instead [S]. |
| Claude Code | No built‑in repetition detector found in opened docs — UNVERIFIED. Hard caps `--max-turns`, `--max-budget-usd`; hooks `Stop`, `StopFailure` (matchers `rate_limit`, `max_output_tokens`), `Interrupt` (sources `user`, `session`, `system`), `PreCompact`, `SessionEnd` [S]. Result subtypes include `error_max_turns`, `error_max_budget_usd`, `error_max_structured_output_retries` [S]. | `Stop` can block ending the turn; SIGINT/SDK `interrupt()` ends turn cleanly; SIGTERM exits 143, leaves turn unfinished, records no result, kills the Bash process tree, runs only `SessionEnd` [S]. |
| Codex CLI | Opened docs show `codex exec` (progress to stderr, final message to stdout), `--json` NDJSON events, `resume`, `fork`, `--worktree`, `--output-schema`, `codex queue --thread … --message …`, app‑server JSONL/stdio or WebSocket [S]. No documented loop detector or numeric turn/money cap in opened pages — UNVERIFIED. | Queue message into a session; Ctrl+C or `/exit`; `/stop` kills background terminals. |
| OpenCode | HTTP API: `POST /session/{id}/interrupt`, `/prompt`, forms and permission replies, `/api/event` SSE, `session.usage.recorded`, `session.compaction.*`, `session.retry.scheduled` [S]. `opencode run --format json`, `--continue`, `--session`, `--standalone` [S]. No loop detector doc opened — UNVERIFIED. | Interrupt or prompt the running session. |
| Cline | Only a secondary snippet ("three attempts then ask") — UNVERIFIED. | — |
| Roo Code | Source: canonical JSON of tool name + params; default limit **3** consecutive identical calls, `0` = unlimited [S]. | Blocks execution and asks the user (`mistake_limit_reached`), then resets counters so guidance can carry past it [S]. |
| CrewAI | Same tool + same args + same result **5** times across the *whole* run → `ToolExecutionFailedError`, fixed and non‑configurable; `max_iter=20`, `max_retry_limit=2`, `max_execution_time`, `max_rpm` [S]. | Hard stop. |
| LangGraph | `recursion_limit` caps super‑steps, raises `GraphRecursionError` [S]; exact default (~10,007 since 1.1.4) seen only in a search snippet — UNVERIFIED. | Exception. |
| Orchestrators (Meta Wink) | LLM classifier invoked every **k=5** steps; taxonomy: loops 5.21%, unrequested changes 6.62%, instruction drift 15.95%, tool‑call failures 14.02%, total ≈29% of trajectories; infinite loops indicated by "same or similar tool calls three or more times in a row" [S]. | Async hidden `system-reminder` course correction; one nudge recovers 90.93%, multiple nudges 79.07% [S]. |
| Aider, Goose, Devin, GitHub Copilot coding agent | No primary source opened — UNVERIFIED. I will not invent numbers. | — |

## 2. Monitoring a headless run

| | Live events | Live tokens/cost | Clean interrupt | Message into running turn | Limits | Windows |
|---|---|---|---|---|---|---|
| Claude Code | `--output-format stream-json`, `--include-hook-events`; SDK hooks | Per‑step `output_tokens` is a placeholder; `total_cost_usd` is a client estimate — read tokens from result [S] | SDK `interrupt()`, SIGINT; SIGTERM is unclean [S] | Streaming input (SDK), `AskUserQuestion` via `canUseTool` [S] | `--max-turns`, `--max-budget-usd` [S] | Hooks examples use PowerShell [S] |
| Codex CLI | `exec --json` NDJSON; app‑server streamed notifications + V2 flow [S] | `/status` token usage; structured event telemetry [S] | App‑server / Ctrl+C; no documented "clean halt with result" flag — UNVERIFIED | `codex queue --thread …` ( daemon/remote), TUI Enter injects into current turn [S] | UNVERIFIED in opened docs | App‑server supports `stdio://`, WS, Unix; `--sandbox` has a Windows mode [S] |
| OpenCode | `opencode run --format json`; `/api/event` SSE with fine‑grained events (`session.tool.called`, `session.compaction.*`, `session.usage.recorded`) [S] | `session.usage.recorded`, `stats --cost --json` [S] | `POST /session/{id}/interrupt` [S] | `POST /session/{id}/prompt`, forms, permission replies [S] | No turn/money cap in opened docs — UNVERIFIED | Native x64/ARM64 standalone binaries; Windows package managers unsupported [S] |

**My choice:** the vendor SDK/app‑server or HTTP API, not terminal scraping. It gives typed events, real interrupt semantics, usage records, and a way to send one corrective message. Parse each vendor's stream into one internal record (`tool_call`, `tool_result`, `error_text`, `usage`, `compaction`, `execution_status`). Keep process/CPU counters and git state only as corroboration; text scraping is brittle, and OpenTelemetry is a reporting layer, not a control channel. On Windows, use the standalone OpenCode binary with a local server, Claude Agent SDK, and Codex app‑server over stdio; wrap each process in a Job Object so children die with the parent.

## 3. Judging each signal in W

| Signal | Proves | False alarm | Misses | Class |
|---|---|---|---|---|
| Identical tool calls in a row | Repetition, not progress | Legitimate polling, expected retries, idempotent reads | Paraphrased but equivalent calls; A→B→A cycles | (b) looping |
| Same error text repeated | Agent is not adapting to a failure | Shared upstream error while agent changes approach | New errors each time; silent failure | (c) busy, no progress |
| Edits revert to earlier state |oscillation | Legitimate rollback after a bad test | No git checkout granularity for partial edits | (b)/(c) |
| Turn/step count | Only that the task is long | Hard tasks, large refactors | Fast infinite loop in one long turn | (c) |
| Command runtime | Only that a command is alive | Long compile/test/build — (d) slow but healthy | Tight loop of short commands | (a)/(d) |
| Context compactions | Context pressure | Healthy long task with good compaction | Run dies before compaction | (c) |
| Retry/rate‑limit text | Vendor throttling/outage | Transient blip the agent handles | Silent timeouts | (e) |
| Process/CPU counters | Hung or asleep | Paused debugger, waiting on I/O | Agent waiting on API with low CPU | (a)/(f) |

**Better signals missing from W:** canonical tool signature (name + sorted args + result hash, as Roo does), error‑text hash in a sliding window, git `diff` hash returning to a prior state, compaction count, retry/429 markers, and step‑usage deltas. Keep six categories separate: (a) hung = no events + live process; (b) looping = repeating signatures; (c) busy but no progress = high usage + no git/state change; (d) slow but healthy = long command + progress events; (e) vendor wait = retry/429/outage text; (f) PC asleep/offline = clock jumps + no process progress. Only (a), (b), (c) should ever stop; (d) and (e) should park without blaming the agent; (f) should pause the watchdog.

## 4. Evidence

Wink (Meta production, 42,920 trajectories) puts misbehavior at ~29%, loops at 5.21%; an LLM judge scored 85.71% precision on recovery; k=5 nudges cut misbehavior rate 18.61%→15.14% (p=0.00003274); a 15‑day A/B cut tokens/session 5.3%, engineer interventions 4.2%, tool failures 4.2% [S]. Critically, 37% of non‑recoveries were the agent ignoring guidance and 22% premature termination [S]. Overthinking Loops measured **4.3–20.3×** token amplification in a coding agent and found normal‑tool interleaving re‑enters cycles; lightweight guards reduced tokens in some cases but did not reliably restore accuracy [S].

Self‑reporting is unreliable: Feedback Bench counted 708/738 complaint user‑weeks on false "done"; in its 23‑post check sample, same‑model self‑checks let false claims through 9 times, while other‑model or repo/screen checks caught 15 [S]. Cited studies: false success was 45–48% of failures in tau2‑bench and 75.8% of AppWorld coding runs that stated status; no judge beat AUROC 0.65; agents skipped ≥1 required file in 67.9% of OverclaimBench runs and claimed full review in 80.4% of those; inaccurate self‑reporting appeared in 22.58% of misalignment episodes in 20,574 sessions [S]. Conversely, Failure‑Transparent Agents cut false success from 22.8% to 9.3% with an instruction and to **0.8%** with a four‑field status/evidence/limitation/next‑action contract [S] — synthetic one‑step tasks, so a design signal, not a forecast. ImpossibleBench: an explicit abort option cut cheating from 54% to 9% [S].

For questions: SWE‑chat (via a vendor blog, secondary) reports agents ask in **1.4%** of turns while users push back in 44%; only 44% of agent code reaches commits [S, secondary — primary numbers UNVERIFIED]. An uncertainty‑aware scaffold reached 69.40% on underspecified SWE‑bench Verified while asking sparingly on simple tasks [S].

## 5. Limits and tuning

Start log‑only for **[O] 2 weeks**. Per task: identical calls **[S] 3** (Roo default, Wink); same error text **[S] 3** in a **[S] 20**‑event window; action‑observation **[S] 4**, monologue **[S] 3**, alternating **[S] 6** (OpenHands); tool‑loop **[S] 5** and content‑chant **[S] 10** (Gemini); repeated tool+args+result **[S] 5** run‑wide (CrewAI). Hard caps: **[owner] 3 rounds**, **[O/same as owner's builder cap] 45 min wall clock**, **[O] 30 turns**, **[O] $5/task**, **[O] 2 compactions → log, 3 → park**. Rate‑limit/retry: **[O] 2 → park, never nudge**. Long command: **[O] 10 min log, 30 min park**, but exempt known build commands.

**Stop alone:** hard caps (money, rounds, wall clock), `error_max_budget_usd`, 429/outage. **Stop only when combined:** repetition + no git/state change for **[O] 10** steps; error repetition + no change. **Log only:** single repetition, long commands, one compaction, low CPU. Tune with percentiles per project and per command type, not global means.

**"When in doubt, stop early" is wrong when the owner is away.** A false stop loses a healthy long run with nobody to restart it; a false alarm costs only tokens. The right principle is *bound and park on certainty, nudge on suspicion, log on doubt* — hard caps are the backstop, not a trigger.

## 6. Stopping and resuming

Claude Code: SIGTERM is unclean (unfinished turn, no result, process tree killed, only `SessionEnd`); use SDK `interrupt()`/SIGINT instead; resume leaves the interrupted turn out unless `CLAUDE_CODE_RESUME_INTERRUPTED_TURN=1` [S]. Codex: app‑server or `codex queue`; OpenCode: `POST /session/{id}/interrupt` [S]. Risks: half‑written files, `index.lock`, temp SQLite, orphan children (hence Job Object), lost result block. A **wip commit** is acceptable only on the task branch with a clear prefix and never merged; it can capture secrets/broken states and pollutes history. Prefer a git worktree plus `git diff --binary > patch` and an untracked‑file list. After a loop, a **fresh session with a short note** is better than resuming: loop context persists, Gemini resets its detector on a new prompt, and same‑model fresh sessions did not reliably fix false claims [S]. No direct fresh‑vs‑resume experiment exists — UNVERIFIED. Send **one** nudge ("you are repeating yourself; change approach or stop") first; it is cheap and Wink's single‑intervention recovery is 90.93% [S], but do not send a second after a second trip.

## 7. Result block (B): **good with changes**

Use a schema, not prose. Fields worth having: `status` enum (`DONE`/`PARTIAL`/`BLOCKED`/`FAILED`), `evidence` (command + output reference), `limitation`, `next_action`, `changed_files`, `tests_run`, `unverified` list [S: Failure‑Transparent contract; Feedback Bench user asks]. Superfluous: confidence scores, free‑form summary, bare `tests_passed: true`. Missing/superfluous block → park with reason, never infer success. Mechanisms: Claude `StructuredOutput` and JSON Schema validation [S], mini‑SWE submit string [S], Codex `--output-schema` [S], CrewAI `response_format` [S]. It must **not** replace the handoff note: a schema cannot be trusted without an external check — re‑run the claimed command on the diff, ideally with a different model or a clean container [S].

## 8. Guardian / DECIDED (G): **bad as specified**

Giving the reviewer the author's reasons from the start is the worst option: framing effects are systematic across six LLMs and five framing conditions, and an iteratively refined PR‑metadata attack fooled Claude Code and CodeRabbit in 32/33 cases [S]. Human review also biases on author metadata — a 447‑engineer experiment found seniority labels biased ratings while AI disclosure did not [S]. Options: blind first + DECIDED in a second step (**best**, costs one extra pass; fails if the reviewer anchors on their own first guess but is checkable); runner checks lines only (cheap, misses owner context); DECIDED from start (**reject**); owner‑only (defeats the Guardian's purpose). ADRs are useful as a separate artifact, not as review priming.

## 9. Questions (Q): **good with changes, postpone**

Claude Code exposes `AskUserQuestion` through `canUseTool`, 1–4 questions × 2–4 options, not available to subagents; a `PreToolUse` `defer` decision lets the process exit and resume later [S]. Codex has `codex queue` and in‑turn Enter injection; OpenCode has `/prompt` and forms [S]. An owner who is away cannot answer, so "ask" must mean **park with a precise question**, not block. Prompt rules alone are weak: agents ask 1.4% of turns [secondary], while structured contracts and a sanctioned abort produced large gains [S]. Add a `NEEDS_DECISION` status to B; do not build an interactive Q loop in v1.

## 10. Recommendation

**Smallest v1:** one Python runner on Windows, one NDJSON event adapter per tool, SQLite store, git worktree per task, Job Object kill. Signals: canonical identical calls ≥3 [S], repeated error text ≥3 in 20 events [S], hard caps 3 rounds [owner], 45 min [owner], $5 and 30 turns [O]. Action: log‑only 2 weeks [O]; on first trip send one nudge via the tool's message API; on second trip park with reason + wip patch, no retry. No AI judge, no git‑reversion detector, no OTel, no DECIDED to reviewer, no Q loop in v1.

**Postpone:** B's full evidence contract can ship with v1 (it is cheap and the strongest measured lever); G only as blind‑first second step; Q only as `NEEDS_DECISION` parking.

**Strongest argument against:** bounding and nudging can kill legitimate long tasks — 22% of Wink's non‑recoveries were premature termination and 37% ignored guidance [S]; with the owner away there is no rescue, and slow‑but‑healthy builds resemble loops. **Evidence that would change my mind:** our own logs showing <2% loops (then drop W's loop signals and keep only hard caps), a false‑stop rate above ~5%, or an A/B showing no token saving. A verified external check that catches false "done" would strengthen B; a blind‑first review trial that beats primed review would settle G.

## Sources

- https://docs.openhands.dev/sdk/guides/agent-stuck-detector
- https://raw.githubusercontent.com/OpenHands/software-agent-sdk/main/openhands-sdk/openhands/sdk/conversation/stuck_detector.py
- https://mini-swe-agent.com/latest/advanced/control_flow
- https://raw.githubusercontent.com/google-gemini/gemini-cli/main/packages/core/src/services/loopDetectionService.ts
- https://github.com/google-gemini/gemini-cli/pull/20763/files/310f29a4f8984964a44897a7bba171eeecf640f3
- https://geminicli.com/docs/changelogs/
- https://code.claude.com/docs/en/hooks
- https://code.claude.com/docs/en/cli-reference
- https://code.claude.com/docs/en/headless.md
- https://code.claude.com/docs/en/agent-sdk/agent-loop.md
- https://code.claude.com/docs/en/agent-sdk/cost-tracking.md
- https://code.claude.com/docs/en/agent-sdk/structured-outputs.md
- https://code.claude.com/docs/en/agent-sdk/user-input.md
- https://code.claude.com/docs/en/agent-sdk/streaming-vs-single-mode.md
- https://code.claude.com/docs/en/agent-sdk/hooks.md
- https://developers.openai.com/codex/non-interactive-mode.md
- https://developers.openai.com/codex/app-server.md
- https://developers.openai.com/codex/cli/reference.md
- https://opencode.ai/docs/
- https://opencode.ai/docs/cli/
- https://opencode.ai/docs/cli/commands/
- https://opencode.ai/docs/server/
- https://docs.langchain.com/oss/python/langgraph/errors/GRAPH_RECURSION_LIMIT.md
- https://docs.langchain.com/oss/python/langgraph/graph-api
- https://docs.crewai.com/en/concepts/agents.md
- https://raw.githubusercontent.com/RooCodeInc/Roo-Code/main/src/core/tools/ToolRepetitionDetector.ts
- https://arxiv.org/html/2602.17037v2
- https://arxiv.org/abs/2602.14798
- https://arxiv.org/abs/2603.18740
- https://arxiv.org/abs/2611.18572
- https://feedbackbench.com/articles/a-coding-agent-should-not-be-the-only-judge-of-its-own-done.md
- https://arxiv.org/abs/2603.26233
- https://xeve.io/blog/coding-agents-clarification-gap-swe-chat