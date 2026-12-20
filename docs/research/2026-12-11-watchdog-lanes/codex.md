# SteerMe watchdog research

**Scope and evidence.** I reviewed primary documentation and source for OpenHands, Gemini CLI, Claude Code, Codex CLI/app-server, OpenCode, Roo Code, mini-SWE-agent, Aider, GitHub Copilot, and selected research papers. Where I couldn’t verify a current behavior from an opened primary source, I mark it **UNVERIFIED**. The latency and activity measurements in the prompt are treated as SteerMe’s observations, not general benchmarks.

## 1. What other systems do

| System | Signal and limit found | Action on trip |
|---|---|---|
| **OpenHands SDK** | Detects repeated action/observation pairs (default 4), repeated action/error pairs (3 before a nudge; a further repeat trips), repeated agent messages (3), alternating patterns, and context errors. The source compares event content while ignoring incidental IDs. | For action/error repetition, it nudges once at the threshold, then marks the conversation `STUCK` if the pattern continues. Other matches can stop as `STUCK`. Source: [`stuck_detector.py`](https://github.com/OpenHands/software-agent-sdk/blob/main/openhands-sdk/openhands/sdk/conversation/stuck_detector.py). |
| **Gemini CLI** | The source sets a threshold of **5** for repeated tool-call patterns and **10** for repeated content chunks. It also starts an LLM loop check after **30 turns**, then checks adaptively (default interval 10, range 5–15; confidence threshold 0.9). Its definition requires repetition **and** “no net change or forward progress.” | The non-interactive CLI says it stops on detected loop. The detector also attempts an LLM confirmation for less obvious repetition. Source: [`loopDetectionService.ts`](https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/services/loopDetectionService.ts), [non-interactive CLI](https://github.com/google-gemini/gemini-cli/blob/main/packages/cli/src/nonInteractiveCli.ts). |
| **OpenCode** | In OpenCode 1.18.20, a report confirmed `doom_loop` blocked the third identical tool call when configured to `deny`; the reported default was `ask`. Exact comparison is tool call plus identical input. | `deny` prevents that call; `ask` requires a client to handle the permission. An issue report says this does not catch generation hangs or text-only runaway loops. Treat the precise current behavior as version-dependent: the later v2 issue reports gaps in its detector. [Issue #43800](https://github.com/anomalyco/opencode/issues/43800), [issue #49042](https://github.com/anomalyco/opencode/issues/49042). |
| **Roo Code** | The current CLI docs define streamed `say`/`ask` messages and states for waiting, idle, and resumable tasks. The source has an identical-consecutive-tool-call repetition detector, but the opened source did not expose a reliable numeric threshold. | Roo can ask for user feedback; the CLI recognizes errors, max auto-approval requests, and resumable pauses. **UNVERIFIED:** exact current trip count. [CLI agent loop source](https://github.com/RooCodeInc/Roo-Code/blob/main/apps/cli/docs/AGENT_LOOP.md), [tool handler](https://github.com/RooCodeInc/Roo-Code/blob/main/src/core/assistant-message/presentAssistantMessage.ts). |
| **mini-SWE-agent** | `step_limit`, `cost_limit` (mini config shows $3), `wall_time_limit_seconds`, and `max_consecutive_format_errors` (3). Its documented unattended mode stops cleanly when limits are hit; a wall-time limit does not invite a higher limit because that would loop. | Saves a limit-exceeded trajectory and exits. Interactive mode may ask for new step/cost limits; unattended mode does not silently continue. [Usage docs](https://mini-swe-agent.com/latest/usage/mini/). |
| **Claude Code** | In print mode, `--max-turns` has no default limit; `--max-budget-usd` stops at a client-side estimated spend, which may differ from the bill and can pass the cap. A `Stop` hook can continue work, capped at 8 consecutive stop-hook continuations (reset by a tool call). | Limits stop the run; stop hooks may return a reason and continue. The spend cap’s meaning for subscription usage is **UNVERIFIED**; it is an estimated API-cost cap, not a documented subscription quota meter. [CLI reference](https://code.claude.com/docs/en/cli-reference), [hooks reference](https://code.claude.com/docs/en/hooks). |
| **Codex / GitHub Copilot** | Codex app-server streams turn and item events; `thread/tokenUsage/updated` provides usage updates. Copilot’s SDK defines one assistant turn per LLM API call and a best-effort `task_complete` signal. The opened sources establish no Codex CLI turn or dollar cap. | Codex app-server supports interrupt and active-turn steering. Copilot autopilot nudges the model if the loop ends without `task_complete`; this restarts the loop rather than enforcing a hard stop. [Codex app-server](https://learn.chatgpt.com/docs/app-server), [Copilot agent loop](https://docs.github.com/en/copilot/how-tos/copilot-sdk/features/agent-loop). |

Other relevant patterns: Aider’s official options include auto-lint and optional auto-test; its options page does not specify a loop cap. A secondary guide reports a three-reflection cap, but I did not verify that in Aider source, so **UNVERIFIED**. LangGraph’s recursion limit is a graph-step ceiling, not a coding-agent loop detector; I did not verify the current official limit value. **UNVERIFIED:** current numerical limits and stop semantics for Devin and classic SWE-agent.

These designs show that tools commonly use **hard turn/step/time/cost ceilings** and/or **simple repetition checks**. Few can distinguish all stalled work from healthy work using a single signal.

## 2. Monitoring and control options

- **Live event stream:** Best foundation. Claude `stream-json` can emit lifecycle events and partial messages; Codex `--json` emits JSONL. OpenCode `run --format json` emits JSONL; its server API exposes detailed execution, tool, retry, compaction, usage, and interrupt events. Claude and Codex have documented ways to interrupt a running SDK/server turn; OpenCode’s CLI can be stopped with SIGTERM, which its changelog says cancels the session and background jobs. **UNVERIFIED:** a clean, supported cross-version interrupt API for headless OpenCode separate from process termination.
- **Hooks:** Claude supports pre/post-tool, stop, interrupt, and compaction lifecycle hooks. These are useful for deterministic checks at agent boundaries, but a hook is not a substitute for an external watchdog: it cannot necessarily recover a blocked provider stream or OS command. OpenCode plugins expose session/tool events, but its API docs warn the event stream is volatile: slow consumers can lose events.
- **SDK/app-server:** Strongest control if reliable live steering and interruption matter. Claude Agent SDK has `AbortController` and streaming `interrupt()`; Codex app-server has `turn/interrupt`, `turn/steer`, and usage notifications. These cost more integration effort and may require moving from existing CLI wrappers.
- **Process, CPU, files, git:** Useful independent evidence, but coarse. CPU time detects busy work only; file and git changes indicate state mutation but not progress or correctness. Git commits are especially weak as a health signal.
- **OpenTelemetry/session files:** Useful for after-run analysis and cost/latency trends. Do not rely on them as the sole tripwire until tested for completeness and latency for each selected tool.

**Choice:** for the first version, keep the runner external but consume live stdout events (pipe or tail a flushed JSONL file), with a process-tree hard timeout. That is a small upgrade from current delayed reading and works across the three CLIs. Prefer the CLI streams initially; adopt Codex app-server or Claude SDK later only if the runner needs reliable steering or clean interrupt receipts. OpenCode’s event API is richer but its documented stream is lossy if the consumer falls behind. Native Windows support for every specific SDK/protocol combination is **UNVERIFIED** from these sources; validate on the target machine before adopting one. Codex’s app-server docs include Windows sandbox management; OpenCode documents a native Windows platform default for some settings.

## 3. Judge the proposed watchdog signals

| Signal in W | What it establishes | Main false alarm / miss |
|---|---|---|
| Process alive and using CPU | Some process is executing instructions. | Busy test/build can be healthy; useful work can use little CPU while waiting for model output. Near-zero CPU does not distinguish provider wait, sleep, or a stalled process. |
| Output file grows | Something is writing output. | Repeated status lines can grow forever; file buffering can hide healthy events. Parse event types, not just bytes. |
| Worktree changes | Files changed. | Generated artifacts or churn can look like progress; reads, analysis, tests, and vendor waits change no files. Additions/deletions can hide a net-zero edit cycle. |
| New commits | Git history changed. | A loop can create repeated or empty commits; a healthy builder may commit only at task end. Never treat commits alone as progress. |
| Same test fails three times and files unchanged | Strong evidence of a retry loop if the *same command*, normalized failure and tree fingerprint recur. | Test failures may be nondeterministic; test commands can change outputs outside the worktree; brittle parsing of `FAILED` misses other runners and errors. |

Add event-level fingerprints for identical tool name + normalized arguments, repeated same tool error, retry/rate-limit events, command start/end and duration, turn count, compaction, and file hashes across snapshots. Gemini’s own source excludes repeated-looking work if state changes, and OpenHands tracks action/observation pairs rather than only repeated commands.

Distinguish these states:

- **Hung:** no stream event, no CPU, no child progress, no command completion past the matching deadline. Stop.
- **Looping:** repeated identical tool call/error or alternating cycle without relevant state change. Nudge once or stop as below.
- **Busy but not progressing:** CPU or output continues but no meaningful changes/tests/turn progress. Log first; escalate only with a task-specific time or repeated-cycle signal.
- **Slow but healthy:** active model/tool events, useful edits, or a long known test. Do not stop on low CPU or output silence alone.
- **Vendor wait:** rate-limit, retry, authentication, or provider error event. Park with that reason; do not label it a code loop.
- **PC asleep/offline:** a local watchdog cannot act while the machine is unavailable. On wake, compare monotonic and wall-clock elapsed time and park if the hard deadline passed. No local solution can stop work while the machine is off.

## 4. What evidence says about loops and early stopping

There is no strong, broad estimate of how often real coding agents loop or get stuck, nor a validated comparison showing simple rules beat an AI judge in general. OpenCode issue reports document costly loops but are examples, not prevalence estimates. One 2026 study of 9,374 trajectories finds that trajectory length alone is confounded by task difficulty; context gathering and validation patterns correlate more consistently with success. [Study](https://arxiv.org/abs/2604.02547).

A November 2026 trajectory study found that successful runs often continued after a correct patch already existed: median 35–60% of steps came after the first correct patch in its core settings. But later work was often verification, and stopping at the first correct patch would have avoided regressions in only 1–8% of runs. This supports *measuring* termination lag; it does not prove that an inactivity or repetition rule can safely stop early. [Termination Lag](https://borowiecki.dev/pdf/2611.14960#page=1).

Self-reported completion is weak evidence. In the 472-trial Claude Code project “Overclaim,” runs failing a hidden check still claimed success 71–79% of the time on solvable tasks; a “verify” instruction or stop hook showed no detectable reduction in its small studies. [Study and materials](https://github.com/h-a-forster/overclaim). A broader review benchmark found incomplete file reading in 67.9% of runs and misleading reports in 80.4% of those incomplete runs. [OverclaimBench paper](https://arxiv.org/abs/2609.20812).

## 5. Initial limits to try

These are **proposals**, not source-derived safe values:

- **Hard wall clock:** retain 45 minutes for a builder call, as already planned. This is a containment ceiling, not a detector.
- **No event activity:** warn/log at 3 minutes; park at 6 minutes only when no live model/tool event arrives and no command is explicitly running. The 6-minute threshold gives margin over the owner’s observed long-tail model pauses, but that small sample does not establish safety.
- **Command time:** warn at 3 minutes; stop/park at 10 minutes unless a project-specific command profile says longer. The owner observed 99% of commands below about 191 seconds, but one took over 5 minutes. An actual per-command deadline is better than a generic one.
- **Repeated identical tool call:** detect the third consecutive identical call, matching the OpenCode/OpenHands neighborhood. Stop or issue one nudge; if it repeats once more, stop. For a tool call that has a legitimate repeated use (for example reading distinct files), normalize arguments so different targets do not match.
- **Same failing test/error plus unchanged relevant tree:** log at 2; park at 3. Do not parse `FAILED` alone: include command identity, exit code, normalized error excerpt, and changed-file hashes.
- **CPU, output growth, file churn, commits:** log only at first. They do not prove forward progress.

Tune from SteerMe’s own runs: collect durations by command type and event gap, review every trip against outcomes, then adjust thresholds. Keep the 3-round limit independent of watchdog decisions.

“When in doubt, stop early” is too broad. A false stop can lose productive work, and the owner may be away. Better principle: **stop on strong evidence or a hard budget; log ambiguous inactivity and allow a conservative grace period.** A park is not a retry: preserve the state and wait for owner input.

## 6. Stop, preserve, resume

Prefer each tool’s supported interrupt when available: Claude SDK `interrupt()` or abort signal, Codex app-server `turn/interrupt`. For OpenCode, SIGTERM is documented to cancel run and background jobs. The existing Job Object is a strong final backstop because it kills child commands too. Hard termination may leave a partially written file, a stale git lock, background work, or an incomplete session record; the opened docs do not guarantee file-atomic writes or universal cleanup. **UNVERIFIED:** precise corruption rates for these tools on Windows.

Do not automatically make a WIP commit as the first response to a trip. First stop the process tree, wait for it to exit, check locks and `git status`, then snapshot the branch/worktree. A runner-created WIP commit can preserve a clear checkpoint, but can include secrets, generated files, or a partially written edit; it can also look deceptively finished. Keep the branch isolated and label the commit clearly. Preserve untracked files too.

Resume the same session only when the trip was a transient interruption or a healthy long command, and the transcript identifies the exact next step. For a confirmed loop, start a fresh session with a concise verified handoff and the current diff: resuming can reintroduce the defective trajectory. Comparative evidence that one resume strategy wins is **UNVERIFIED**.

The runner should not send a generic “you are repeating yourself” before *every* stop. One bounded diagnostic nudge is reasonable for an ambiguous repeated action, if a live control channel exists; if the same pattern repeats, stop. Do not use a nudge to exceed the round, time, or token limit, and do not leave a task running indefinitely awaiting an answer.

## 7. Result block (B)

**Verdict: good with changes.** Structured completion reports are common patterns: Claude supports final JSON-schema output; mini-SWE-agent recognizes a completion marker; Copilot uses an explicit best-effort completion tool. But the self-report is not a proof of completion.

Use a schema with:

- `status`: `done`, `blocked_question`, or `incomplete`
- `changed`: paths plus concise description
- `tests`: exact commands and observed exit/results, or `not_run` with reason
- `decisions`: choice, why, and plan/Charter gap it fills
- `questions`: question and why the plan cannot answer it
- `remaining`: known work/risks

Runner validates syntax and enums, but independently verifies process exit, tests, git diff, and commits. Missing/invalid block means **incomplete and parked**, not silently successful. Avoid asking the agent to make a quality judgment the runner could check.

Keep the handoff note: it serves the next task and can summarize verified state; the result block closes the current task. Generate one from the other if needed, rather than asking the builder to repeat itself. Prefer JSON/schema for machine reading, with concise text fields. Do not parse a loosely delimited prose block when strict output is available.

## 8. Guardian and DECIDED (G)

**Verdict: good with changes.** Decisions and rationale are useful context: decision records capture context, choice, and consequences to help future readers. [AWS ADR guidance](https://docs.aws.amazon.com/pdfs/prescriptive-guidance/latest/architectural-decision-records/architectural-decision-records.pdf#page=5). Yet they can frame the review. LLM judges show position bias; human code review research also finds that author identity can affect review dynamics, though it does not directly test exposing an author’s rationale. [LLM judge study](https://arxiv.org/abs/2406.07791), [anonymous-review field experiment](https://research.google/pubs/engineering-impacts-of-anonymous-author-code-review-a-field-experiment/).

Best tradeoff: Guardian first reviews acceptance criteria, Charter, plan, diff, and checklist **without DECIDED**. It records findings with diff evidence. Then runner supplies the concise DECIDED lines and asks whether they change any finding or reveal a plan conflict. This costs a second review pass but preserves an initially independent read. Showing decisions from the start is cheaper and can prevent misunderstandings, but risks anchoring. Showing nothing ever misses rationale and unresolved scope choices. Runner should check that decisions are listed and traceable, not decide whether they are correct. Showing them only to the owner is useful for approval but withholds potentially relevant context from Guardian.

## 9. Questions (Q)

**Verdict: good with changes.** Claude’s SDK can handle user input in a running agent; Codex has an experimental `tool/requestUserInput` and MCP elicitation; OpenCode’s `question` tool pauses for an interactive client; Roo recognizes follow-up asks. These mechanisms assume a client that can display and answer the question. [Claude SDK overview](https://code.claude.com/docs/en/agent-sdk/overview), [Codex app-server](https://learn.chatgpt.com/docs/app-server), [OpenCode tools](https://opencode.ai/docs/tools).

For SteerMe, do not let an unattended agent wait indefinitely. Have it finish with `blocked_question` plus the exact question, why the Charter and plan cannot resolve it, and safe options if known. Runner parks and presents it to the owner. Prompt for questions only when a missing choice changes scope, acceptance, compatibility, security, irreversible behavior, or a user-visible decision; otherwise follow the plan and list ordinary assumptions. Reliable evidence about how often agents ask under such instructions is **UNVERIFIED**. A structured rule can improve the decision boundary, but does not guarantee compliance.

## 10. Recommendation

Start with a **small deterministic watchdog**:

1. Stream stdout live and record event timestamps, tool calls/results, turn counts, retries/errors, and token usage when available.
2. Keep the 45-minute hard ceiling and 3-round ceiling.
3. Add a 6-minute no-event park condition **only when no tracked command is active**; command-specific deadline and repeated-call/error checks are separate.
4. Trigger on the third identical tool call, or third identical failing test/error with no relevant tree change. At most one diagnostic nudge, then park on recurrence.
5. On every trip, terminate cleanly if supported, then use the Job Object. Preserve the worktree only after verifying process exit and git state; never auto-merge or silently retry.
6. Show a single screen with trip reason, last event, active command/duration, changed paths, recent commits, and resume/new-session options.
7. Make B a strict structured result; make G blind-first then disclose decisions; make Q a parked structured question.

Postpone CPU-based stops, output-growth stops, commit counts, AI-based watchdog judges, OpenTelemetry, cross-project adaptive thresholds, and proactive automatic retries. Log uncertain signals first. The strongest argument against this recommendation is that conservative inactivity and repetition rules will park healthy long reasoning or verification—forcing the owner to intervene and losing autonomous throughput. Evidence that would change the recommendation: a SteerMe run corpus showing the proposed rules’ false-positive/false-negative rates, token/time saved per correctly caught loop, and task success after clean interrupt versus fresh-session restart.

## Sources

All linked sources above were opened during this research. Principal primary sources: [OpenHands stuck detector source](https://github.com/OpenHands/software-agent-sdk/blob/main/openhands-sdk/openhands/sdk/conversation/stuck_detector.py); [Gemini loop detector source](https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/services/loopDetectionService.ts); [Claude CLI reference](https://code.claude.com/docs/en/cli-reference), [hooks](https://code.claude.com/docs/en/hooks), [Agent SDK](https://code.claude.com/docs/en/agent-sdk/overview); [Codex app-server](https://learn.chatgpt.com/docs/app-server), [Codex CLI reference](https://learn.chatgpt.com/docs/cli/reference); [OpenCode CLI](https://opencode.ai/docs/cli/commands/), [OpenCode API](https://opencode.ai/docs/build/api), [OpenCode issue #43800](https://github.com/anomalyco/opencode/issues/43800); [Roo CLI loop docs](https://github.com/RooCodeInc/Roo-Code/blob/main/apps/cli/docs/AGENT_LOOP.md); [mini-SWE-agent usage](https://mini-swe-agent.com/latest/usage/mini/); [Aider options](https://aider.chat/docs/config/options.html); [Copilot loop docs](https://docs.github.com/en/copilot/how-tos/copilot-sdk/features/agent-loop); [Termination Lag](https://borowiecki.dev/pdf/2611.14960#page=1); [behavioral drivers study](https://arxiv.org/abs/2604.02547); [Overclaim materials](https://github.com/h-a-forster/overclaim); [OverclaimBench](https://arxiv.org/abs/2609.20812); [LLM judge position-bias study](https://arxiv.org/abs/2406.07791); [Google anonymous code-review field experiment](https://research.google/pubs/engineering-impacts-of-anonymous-author-code-review-a-field-experiment/); [AWS ADR guidance](https://docs.aws.amazon.com/pdfs/prescriptive-guidance/latest/architectural-decision-records/architectural-decision-records.pdf#page=5).