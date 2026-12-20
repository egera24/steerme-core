# Watching a coding agent: what exists, what works, and what to build

**Method note.** Everything below labelled *Documented* comes from a page I opened (listed in Sources). *My reading* is reasoning from those facts plus the owner's measurements. Numbers marked **[S]** are taken from a source; **[P]** are my proposals. The owner's measurements are one run per case and are treated as observations, not laws.

---

## 1. What existing tools do

**OpenHands** — `StuckDetector` in `openhands/controller/stuck.py` is the most explicit public design. It looks at the last events and fires on: four identical action–observation pairs ("Check for a loop of 4 identical action-observation pairs"); three identical actions that all return errors or the same syntax error ("it takes 3 actions and 3 observations to detect a loop"); three identical agent messages with no observation between them (monologue); an alternating A,B,A,B,A,B pattern across six steps; and ten consecutive context-condensation events with nothing between them. It compares commands ignoring the PID, and edit actions by their first three lines. It only logs and returns `True`; there is no nudge path in the class — the caller stops the run.

**Gemini CLI** — `packages/core/src/services/loopDetectionService.ts`. `TOOL_CALL_LOOP_THRESHOLD = 5`, and it checks repeating cycles of length 1–5, so 5 identical calls or 5 repetitions of a 2-step cycle both trip. Content chanting: the same 50-character chunk 10 times within a short distance, with code blocks excluded. From turn 30 it also asks a model, at intervals of 5–15 turns, requiring confidence ≥ 0.9, with a second model double-check. On a hit it can `clearDetection()` to "allow a recovery turn to proceed" — i.e. warn and continue once.

**Cline** — an issue against v4.1.22 shows both signals in one message: "Cline ran into 6 errors in a row" and "Detected 5 consecutive identical calls to `run_commands`; stopping to avoid a loop." (A widely repeated "3 consecutive mistakes" figure comes from Cline's own blog and another issue, which I did not open: UNVERIFIED.)

**CrewAI** — a fixed, non-configurable rule: same tool, same arguments, same result five times in one run stops the task with `ToolExecutionFailedError`; "The limit of five is fixed. There is no setting to change or disable it." `max_iter` defaults to 20.

**LangGraph** — recursion limit, default 10,007 super-steps since 1.1.4 (10,000 in 1.0.6–1.1.3), then `GraphRecursionError`.

**Claude Code** — no repetition detector is documented in the CLI, hooks, headless or SDK pages I read. Documented controls are `--max-turns` ("No limit by default"), `--max-budget-usd`, hooks, and interrupts. The `Stop` hook can refuse to let the agent stop, but Claude Code "overrides a Stop hook after it blocks eight times in a row". Result subtypes are `error_max_turns` / `error_max_budget_usd`.

**Codex CLI** — `codex exec --json` emits `thread.started`, `turn.started`, `item.*`, `turn.completed` (with `usage`), `turn.failed`, `error`. No loop detector is documented; the app-server protocol offers `turn/interrupt` and `turn/steer`.

**OpenCode** — `opencode run` for scripts; the local server owns sessions. Its HTTP API has `/api/session/{id}/interrupt`, a session prompt route, an inbox with "steer" vs "queue" delivery, and an event stream carrying `session.retry.scheduled`, `session.compaction.started`, `session.tool.progress`, `session.usage.recorded`, `session.idle`. No loop detector documented.

**Aider** — the options reference exposes `--auto-lint` and `--auto-test`, but no turn cap or loop detector.

**GitHub Copilot coding agent** — a 59-minute maximum session ("This limit cannot be extended or bypassed"): seen in a search snippet of GitHub Docs, page not opened: UNVERIFIED. **Devin and Goose**: not examined.

---

## 2. Channels for watching a headless run

| Channel | Claude Code | Codex CLI | OpenCode | Windows | Effort |
|---|---|---|---|---|---|
| Live JSON events | `--output-format stream-json --verbose`, optional `--include-partial-messages`, `--include-hook-events` | `codex exec --json` → JSONL | `GET /api/event` | Yes (all native) | Low |
| Live token counts | per-message usage (owner measured; `result` carries `modelUsage`/`total_cost_usd`) | only at `turn.completed` | `session.usage.recorded` per step | Yes | Low |
| Clean interrupt | SDK `interrupt()`, or SIGINT; SIGTERM exits 143 and records no result | `turn/interrupt` → `status: "interrupted"` | `POST .../interrupt` | Yes, via pipe/HTTP, not signals | Medium |
| Message into running turn | SDK `priority: "now" / "next" / "later"` | `turn/steer` | inbox delivery `steer` | Yes | Medium |
| Turns / money caps | `--max-turns`, `--max-budget-usd` | none documented | none documented | Yes | Low |
| Hooks | rich: `PreToolUse` (can deny), `PostToolUse`, `Stop` (can block), `PreCompact`, `Interrupt`; PowerShell supported | a hooks page exists (not read) | plugins/events | Yes | Medium |
| OpenTelemetry | `claude_code.token.usage`, `claude_code.cost.usage`, events | not verified | not verified | Yes | Medium |
| Session files | JSONL transcript path is given to hooks | rollout files | SQLite DB | Yes | Medium |

*Documented facts in the table are from the CLI/headless/hooks/SDK pages, the Codex non-interactive and app-server pages, and the OpenCode API page.*

**Which I would choose.** Read the JSON stream live, from a pipe, in the same process that owns the Job Object. That alone fixes the biggest defect in today's design: output to temp files read only after the process ends means *no* signal in W can act before 45 minutes. Then add one tool-specific control channel for stopping and nudging: Claude via the Agent SDK (in-process `interrupt()` and `priority` messages), Codex via app-server (`turn/interrupt`, `turn/steer`), OpenCode via its HTTP API. Hooks are the best *inside* channel for Claude only (deny a repeated identical call before it runs, force a result block at `Stop`), but they are per-vendor and re-implement the same logic three times; keep them for cheap, deterministic guards, not for the whole watchdog. Avoid parsing human text: Claude's `stream-json`, Codex's `--json` and OpenCode's event stream all carry typed events, so text scraping only adds failure modes. OTel is attractive for accounting, not for stopping — it is a metrics pipeline with export delay and needs a collector; skip it in v1.

Reliability ranking: typed stream > hooks > session files > CPU counters > git polling > text scraping. Effort ranking is nearly the reverse. Cross-tool consistency is best achieved by normalising each tool's events into one small internal event type (turn started, tool call, tool result, command progress, retry, compaction, usage, finished).

---

## 3. Judging the signals in W

**Process alive and uses CPU.** Proves only that a process exists. The owner's own data show writing a long file (0.2 s CPU in 15 s) and sleeping look identical, so CPU cannot separate (a) hung from (d) slow-but-healthy, let alone (b) looping. It is a liveness check, not a trip signal.

**Output file grows.** Proves the harness emitted a line. Claude writes `tool_progress` every ~30 s even for a pure sleep, so growth proves the *tool* is alive, not that work advances — a sleeping command looks busy forever. OpenCode writes nothing during a command, so this signal alone guarantees false alarms on the fallback builder. Use it only as "the harness is responsive".

**Worktree changes (files, lines).** Proves writes happened. False alarms: formatters, lockfiles, generated code, test artefacts, timestamp-only changes. Misses: read/search loops and pure reasoning, which are common (Cline's own example is a `search_files`/`read_file` loop; its issue #9923). Line counts are noisy; file content hashes are strictly better.

**New commits.** Strong evidence of progress but sparse and gameable: an agent may commit broken intermediate states, and a long debugging stretch can legitimately produce none. Good as a "no progress in 15 min" component, bad alone.

**Same test failing three times while files are unchanged.** The best of the five, because it combines a repeated outcome with proof that inputs did not change. False alarms: flaky, order-dependent, time-dependent or network-dependent tests; a fingerprint that ignores untracked files or includes mtimes; test output that differs only in timings, ports or temp paths (normalise before comparing). Misses: an agent that edits between runs (then it is not the same state), and a loop that never runs tests.

**Missing signals, roughly in value order:**

1. **Identical tool call** — hash of name + canonicalised arguments, N in a row, and cycles of length 2–3. Catches read/search loops that touch no file. This is the signal every mature harness has (Gemini 5, Cline 5, CrewAI 5, OpenHands 4 pairs).
2. **Identical normalised error line** — same failure text N times, independent of file state.
3. **File content hash returns to an earlier value** (A→B→A→B) — the real signature of thrashing, which "files changed" cannot see.
4. **Turn count** — a cheap absolute bound, and the only one Codex/OpenCode give you reliably.
5. **Command duration vs the command's own p99** — the owner measured 99% under ~191 s, one over 5 min; a 30-minute "test" is a hang or a watch mode.
6. **Compaction events** — Claude `PreCompact`/`PostCompact`, Codex `thread/compact/start`, OpenCode `session.compaction.*`. Repeated compaction in one call means the context is being churned; it is a leading indicator of (c).
7. **Retry / rate-limit events** — Claude `system/api_retry` (`attempt`, `max_retries`, `retry_delay_ms`, `error_status` including `rate_limit`, `overloaded`), OpenCode `session.retry.scheduled`, Codex `turn.failed`/`error`. This is how you tell (e) from (a).
8. **Token velocity** (tokens per minute), not total tokens — a loop that burns 200k tokens in 10 minutes looks nothing like healthy work.
9. **Wall-clock vs monotonic clock gap** — the only reliable detector for (f).

**The six states, and what actually distinguishes them:**

- **(a) Hung** — no stream line, no CPU, no child process activity, for minutes. A blocked network read looks the same; only the absence of retry events and a failed connectivity probe separates them.
- **(b) Looping** — identical calls/args, identical error text, file hashes cycling. Output may be plentiful and CPU may be high.
- **(c) Busy, no progress** — output grows, tokens burn, file hashes and commits do not change over a window. Needs a *window*, not an instant.
- **(d) Slow but healthy** — long command (p99 191 s, max >5 min), long model pause (p99 ~31 s), a big file write with near-zero CPU. Any fixed short timeout produces false alarms here.
- **(e) Waiting for the vendor** — retry events, backoff, no new tokens. Should extend the clock, not park.
- **(f) PC asleep/offline** — wall clock jumps, timers fire late, no heartbeats. Should park as "unknown", never as "loop".

---

## 4. Evidence

Looping is real and expensive, but the numbers are mostly about *waste*, not about hangs. An external controller over Claude Code, Codex and Copilot CLI "reduces the average token cost by 18.4–30.9% with comparable task success", partly by intervening "in unproductive failure loops" — the strongest available evidence that outside intervention saves tokens without costing success. A 2026 study of tool registries found cycle-inducing tools amplify tokens "4.3–20.3x in the coding-agent environment", and that lightweight guards "do not reliably restore the compute-accuracy trade-off" — loops are not always cheap to detect or fix.

On self-report: false success is common — "75.8% among AppWorld self-assessing coding-agent trajectories" — and LLM judges are poor at catching it ("no configuration across 5 judges … exceeds AUROC 0.65"), while cheap TF-IDF detectors reach 0.83–0.95. The EMNLP study of 20,574 real sessions finds inaccurate self-reporting is one of seven recurring failure forms and is *growing* in share; 91.49% of visible resolutions still required explicit user correction.

I found no study that measures how often coding agents hang versus loop versus run slowly, and none that compares simple rules with an AI judge *for loop detection specifically*. That gap matters: the thresholds below are borrowed from tools, not derived from measured failure rates on this machine.

---

## 5. Limits to start with

| Signal | Start value | Basis | Action |
|---|---|---|---|
| No stream line at all | 180 s | 3× the p99 pause (~31 s) **[S: owner]** + margin **[P]** | log at 120 s, park at 180 s |
| No stream line (OpenCode) | disabled | silent during commands **[S: owner]** | never trip on silence alone |
| Identical tool call (name+args) | nudge at 3, park at 5 | Gemini 5, Cline 5, CrewAI 5 **[S]**; nudge at 3 is mine **[P]** | nudge once, then park |
| Repeating 2-step cycle | 3 cycles (6 calls) | OpenHands 6-step pattern **[S]** | park |
| Same normalised test failure + unchanged file hashes | 3 | owner's idea; no source **[P]** | park |
| File hash cycle A→B→A→B | 3 returns | my proposal **[P]** | park |
| No commit and no file change, output growing | 15 min | my proposal **[P]** | log at 10, park at 15 |
| Command run time | 2× that command's p99, floor 10 min | p99 191 s, max >5 min **[S: owner]** | log, then park at 20 min |
| Turns per call | 60 | LangGraph 10,007 is useless here; 60 ≈ several legitimate rounds **[P]** | park |
| Tokens per call | 1.5× p95 of successful comparable tasks | no source **[P]** | log-only for 2 weeks |
| Compactions in one call | log at 2, park at 4 | event exists in all three **[S]** | log, then park |
| Vendor retries | extend clock up to 20 min, then park as "vendor" | `api_retry` exists **[S]**; 20 min is mine **[P]** | never count as a loop |
| Wall-clock jump > 2× tick | park as "unknown/sleep" | my proposal **[P]** | park, do not retry silently |

**Alone:** identical calls, file-hash cycle, test-failure×3 with unchanged tree, absolute time and token caps. These have direct evidence of repetition and are cheap to explain to the owner.

**Only together:** "busy, no progress" (output growth **and** unchanged hashes **and** no commit over a window); "hang" (silence **and** no CPU **and** no child processes); "vendor wait" (silence **and** retry events present — which means *don't* park).

**Log only:** CPU, output growth rate, line counts, token velocity, single compaction, and every signal in its first two weeks.

**Tuning.** Run in shadow mode first: compute every signal, park on nothing, and record what *would* have happened. Set thresholds at the p99 of **successful** runs, per project and per command class, never on failed runs (that biases thresholds downward). Keep a park budget (e.g. max 3 parks per day) so a noisy signal cannot eat the owner's attention. Re-tune after each vendor or model change; a new Claude/Codex version invalidates percentiles.

**"When in doubt, stop early."** Right for *stopping the call*, wrong as a blanket *parking* rule. Stopping is cheap and reversible (the work is saved, the session can be resumed); parking is expensive because it transfers cost to a scarce owner who may be away for hours, and 91.49% of resolutions already need explicit user correction. So: stop early on anything irreversible or expensive (token burn, destructive git, long hangs), tolerate ambiguity on cheap waits, and make parking *informative* — one screen, what tripped, last activity, and a suggested next action — so a false park costs seconds, not a session.

---

## 6. Stopping and resuming

**Cleanest stop.** Claude: send SIGINT or call the SDK's `interrupt()`, not SIGTERM — "To end the turn instead, send SIGINT, or call the Agent SDK's `interrupt()`"; SIGTERM exits 143 with no result for the turn. On Windows there is no real SIGTERM, and a Job Object kill is a hard kill with no shutdown path, so the interrupt must go through a pipe/HTTP/SDK channel, with the Job Object only as the last resort. Codex: `turn/interrupt`; the turn ends `status: "interrupted"` and `turn/completed` still arrives. OpenCode: `POST /api/session/{id}/interrupt`, then wait for `session.execution.interrupted`/`idle`.

**What can be lost.** A file being written by shell redirection can be truncated (editors that write-then-rename are safe); a hard kill can leave `index.lock`/`HEAD.lock`, so the next git command must clear stale locks only after confirming no git process is alive; background commands die with the Job Object but may leave ports and temp dirs; Claude's transcript has no result line for the interrupted turn but is resumable; OpenCode's own SQLite database may be mid-write (risk UNVERIFIED) — prefer its interrupt over a kill. Test databases, WAL/`-journal` files and `.pytest_cache` are disposable but can make the next run look "dirty".

**Is a wip commit right?** Right instinct, wrong mechanism as the default. A commit of a half-written tree records a state that may not even parse, can capture secrets or huge artefacts with `git add -A`, runs hooks, and pollutes the branch the Guardian reviews. Prefer: `git diff HEAD > wip.patch` plus a list of untracked paths and their hashes, written to the run directory; optionally a commit on a throwaway `wip/<task>` ref that is never merged. A commit is better only when the working tree must be cleaned to run the next step.

**Resume or fresh?** Evidence is indirect: models "struggle to self-correct their responses without external feedback" and sometimes get worse, and a resumed loop brings the failed trajectory, the same error text and the same framing back into context. The owner's measurement that a resumed session "knew which step was interrupted" shows resume is safe and useful after an *interruption*, not after a *loop*. Rule: resume for interrupted-mid-work (time limit, vendor outage, owner pause), fresh for loop/stuck, with Charter + plan + handoff + a summary of the wip diff and an explicit "do not do X again".

**Nudge first?** Yes, once, and only for repetition signals, not for time/token limits. Claude can receive a message mid-turn (`priority: "next"`), Codex `turn/steer`, OpenCode inbox `steer`. Gemini's `clearDetection` shows the same intent. But the nudge must not reset the counter: count it as one of the three rounds, record it, and park on the next repetition. There is no evidence yet that nudges recover loops; treat it as a cheap experiment with a logged outcome.

---

## 7. The result block (B)

**Verdict: good with changes.** Professional practice already has the pieces: schema-constrained output (`--json-schema`, `--output-schema`), a final "submit" tool, status files, and handoff templates. The block is a *contract*, and contracts are worth having — but a text block is a claim, not proof.

**Reliability.** Self-report is the weakest evidence available: 75.8% false success in self-assessing coding trajectories, judges at ≤0.65 AUROC, inaccurate self-reporting a growing share of real-session failures. So the runner must treat `DONE` as "the builder says so" and check git state and the test command itself. Design for the failure, not the hope.

**Fields worth having:** `STATUS` (done / blocked / needs-decision), `CHANGED` (paths + one-line why), `VERIFY` (exact command, exit code, and the observed summary line), `DECIDED` (choice, alternative rejected, why), `QUESTIONS` (blocking vs non-blocking), `NEXT` (for the handoff). **Superfluous:** a prose summary that duplicates the diff, and a bare boolean `DONE`. **Missing today:** the base commit SHA, the exact verification command and its exit code, and an explicit "not done because" field. Without those, "DONE" cannot be checked.

**Missing or broken block.** Treat as not done and park — never retry silently. Better: make it structurally impossible to omit. On Claude, a `Stop` hook that exits 2 with "result block missing" keeps the agent working (cap: 8 blocks). Note the trap: with `--json-schema`, "the turn ends. Your `Stop` hook runs, but it can't keep Claude working" — so choose text block + Stop hook for the builder, or schema and accept that a missing block means the run ended. For Guardian/Codex stages, schema is fine.

**Text or schema?** Both, in one shape: a fenced block whose body is JSON for the machine fields plus short text for `DECIDED`/`QUESTIONS`. That parses reliably and still reads well in a diff.

**Does it replace the handoff note?** No. The handoff is tactical, for the next builder, 15 lines; the block is a contract, for the runner and owner. They overlap on `CHANGED`/`NEXT`, so generate the handoff from the block to prevent drift.

---

## 8. Guardian and DECIDED (G)

**Verdict: good with changes.** The instinct — the reviewer should know what was *chosen*, not what was *narrated* — matches Google's own guidance that a change description should say "Were there decisions you made that aren't reflected in the source code?". The risk is anchoring, and it is measurable: prior metadata "anchor judgments and systematically shift ratings toward their values", and neither chain-of-thought nor a "disregard the metadata" warning removed the effect. PR-description research also shows descriptions are associated with review outcomes, though not that they bias findings.

**Options and costs:**

1. **Reviewer sees nothing** (today). Cleanest independence; cost: it flags deliberate choices as defects, and its blocking findings are hard to refute because it never saw the reason. Fails when the plan intentionally left a choice open.
2. **DECIDED from the start.** Fewer "why did you do this?" findings; cost: anchoring — the reviewer adopts the builder's framing, and the strongest failure (a plausible but wrong decision) becomes *less* likely to be caught.
3. **Blind first, then DECIDED.** Two passes, roughly double the Guardian spend (once per 5 tasks, so affordable); gets independent findings plus a chance to see whether a finding is answered by a decision. Fails if the second pass is allowed to withdraw findings without new evidence.
4. **Runner checks the lines; owner sees them.** Cheapest. Catches scope drift ("DECIDED: also renamed the config loader") and contradictions with the Charter, but adds nothing to code review.

**Recommendation:** 3 for blocking findings, 4 always. Give the Guardian the diff and criteria first; after it produces findings, give it the `DECIDED` lines and ask only "does any decision answer a finding, with evidence?" Separately, have the runner compute a *derived* list — files changed outside the plan's file list, decisions that touch Charter exclusions — and show that to the owner. Keep the current rule that the Guardian never sees the builder's story; that is right and should not change.

---

## 9. Questions (Q)

**Verdict: good with changes, but it needs a channel, not just a prompt.** Today's CLI-and-file design has no way for an agent to stop with a question: the process ends and the question is just text in a file. All three tools have a structured ask path: Claude's `AskUserQuestion` (removed when `--permission-prompts none` is used, so it cannot be used in a fully unattended run), MCP `Elicitation` hooks, Codex `tool/requestUserInput` ("1-3 short questions"), OpenCode forms and `permission.asked`. Use one of those, or make `QUESTIONS` in the result block the only channel and park.

**How often agents ask when told.** On an underspecified SWE-bench variant, a prompted single agent queried the user in 369 of 500 tasks and a two-agent scaffold in 344, "averaging 3.06 queries per task" (scaffold), while resolving 69.40% versus 54.80% for the silent baseline. So "ask when unsure" reliably produces *many* questions; the useful discipline is not "ask more" but "ask only when the answer changes the code".

**Rule that works better than a generic instruction:** ask only if (a) two readings lead to materially different code, (b) the choice cannot be cheaply undone by a later task, and (c) neither Charter nor plan answers it; the question must name the options and the default the agent would otherwise take. Cap at one question per task and three per change; beyond that, park. Require it to stop at a safe point (tests run, wip saved) rather than mid-edit. "No other AI answers it" is correct — the alternative is an AI inventing the owner's intent.

---

## 10. Recommendation

**Build this first (v1), and nothing else:**

1. **Fix the plumbing:** read the event stream live from a pipe; park on a timer, not after the fact. Without this, no signal can fire before 45 minutes and the rest is decoration.
2. **Four signals:** (i) no stream line for 180 s → park (Claude only; disabled for OpenCode); (ii) identical tool call 3 → one nudge, 5 → park; (iii) same normalised test failure 3× with unchanged file hashes → park; (iv) hard caps 45 min/call, 90 min/task, 60 turns, tokens 1.5× p95 (log-only at first).
3. **Action on trip:** interrupt through the tool's own channel, save `wip.patch` + untracked list, write one screen (signal, evidence, last activity, suggested next step), park. No auto-resume, no silent retry.

**Postpone:** CPU, line counts, file-hash cycles, compaction counting, token velocity, an LLM judge, per-command percentiles, multi-agent watchdogs, OTel.

**Verdicts:** **B — good with changes** (JSON body, `VERIFY` with exit code, base SHA, enforced by a Stop hook, handoff generated from it). **G — good with changes** (blind first, then DECIDED only against findings; runner computes scope drift). **Q — good with changes** (structured channel, strict criteria, hard cap, park at a safe point). **W's principle — half right:** stop the call early, park only on evidence.

**Strongest argument against this recommendation.** The watchdog may be unnecessary. Three rounds, a 45-minute cap and a token cap already bound the damage; every added signal adds false parks, and the owner's attention is the scarcest resource in the system. The measured distribution (99% of pauses <31 s, 99% of commands <191 s) suggests classical hangs are rare, and the dominant failure is probably "slow but healthy" or "loop with output" — which a clock plus identical-call detection already covers. Adding five more signals buys little and costs tuning time.

**Evidence that would change my mind:** shadow-mode logs showing fewer than ~1 true loop per 20 tasks (then drop signals ii–iii); a false-park rate above 5% (then raise thresholds and remove the weakest signal); data showing most parks are slow-but-healthy (then lengthen time budgets and rely on token caps); a measured success loss from early stops (then nudge more, park less); or a vendor retry storm that makes "waiting" the dominant state (then build the vendor-wait path first).

---

## Sources

- OpenHands, `openhands/controller/stuck.py` (v0.30.0) — "Check for a loop of 4 identical action-observation pairs"; "it takes 3 actions and 3 observations to detect a loop". https://raw.githubusercontent.com/All-Hands-AI/OpenHands/0.30.0/openhands/controller/stuck.py
- Gemini CLI, `packages/core/src/services/loopDetectionService.ts` — "const TOOL_CALL_LOOP_THRESHOLD = 5;"; "allow a recovery turn to proceed". https://raw.githubusercontent.com/google-gemini/gemini-cli/main/packages/core/src/services/loopDetectionService.ts
- Cline issue #14821 — "Cline ran into 6 errors in a row"; "Detected 5 consecutive identical calls to `run_commands`; stopping to avoid a loop." https://github.com/cline/cline/issues/14821
- CrewAI, Agents — "called '<tool>' with the same arguments 5 times and got the same result each time"; "The limit of five is fixed." https://docs.crewai.com/en/concepts/agents
- LangGraph, Graph API — "the default is 10,007 super-steps". https://docs.langchain.com/oss/python/langgraph/graph-api
- Claude Code, CLI reference — "No limit by default"; "Stop the run once estimated spend on API calls reaches this amount". https://code.claude.com/docs/en/cli-reference
- Claude Code, "Run Claude Code programmatically" — "To end the turn instead, send SIGINT, or call the Agent SDK's `interrupt()`"; "Claude Code emits a `system/api_retry` event before retrying". https://code.claude.com/docs/en/headless
- Claude Code, Hooks reference — "`decision` … `\"block\"` prevents Claude from stopping"; "blocks eight times in a row"; "it can't keep Claude working". https://code.claude.com/docs/en/hooks ; https://code.claude.com/docs/en/hooks-guide
- Claude Code, Agent SDK streaming input — "priority: controls when a message you send during a running turn reaches Claude". https://code.claude.com/docs/en/agent-sdk/streaming-vs-single-mode
- Claude Code, Monitoring usage — "claude_code.token.usage | Number of tokens used". https://code.claude.com/docs/en/monitoring-usage
- Codex, Non-interactive mode — "`stdout` becomes a JSON Lines (JSONL) stream"; `turn.completed` carries `usage`. https://developers.openai.com/codex/non-interactive-mode
- Codex, App Server — "Call `turn/steer` to append user input to the currently in-flight turn"; turn ends "with `status: \"interrupted\"`". https://developers.openai.com/codex/app-server
- OpenCode, API — "Interrupt session execution"; inbox delivery `"steer" | "queue"`. https://opencode.ai/docs/build/api
- OpenCode, CLI — "Use `opencode run` to submit a prompt without opening the interactive interface." https://opencode.ai/docs/cli/
- Aider, Options reference (no loop detector or turn cap listed). https://aider.chat/docs/config/options.html
- Advani, *From Confident Closing to Silent Failure* — "75.8% among AppWorld self-assessing coding-agent trajectories"; "exceeds AUROC 0.65". https://arxiv.org/abs/2606.09863
- Tang et al., *How Coding Agents Fail Their Users* (EMNLP 2026) — "91.49% of visible resolutions still require explicit user correction"; "inaccurate self-reporting grow in share". https://aclanthology.org/2026.emnlp-main.1011
- Li et al., *TokenEconomizer* — "reduces the average token cost by 18.4-30.9% with comparable task success". https://arxiv.org/abs/2610.22732
- Lee et al., *Overthinking Loops in Tool-Using LLM Agents* — "4.3–20.3x in the coding-agent environment". https://arxiv.org/abs/2602.14798
- Kapetanovic et al., *Anchoring Bias in LLM-as-a-Judge Systems* — "anchor judgments and systematically shift ratings toward their values". https://arxiv.org/abs/2608.25869
- Google, *Writing good CL descriptions* — "Were there decisions you made that aren't reflected in the source code?". https://google.github.io/eng-practices/review/developer/cl-descriptions.html
- Edwards & Schuster, *Ask or Assume?* — "averaging 3.06 queries per task"; 69.40% vs 54.80%. https://arxiv.org/abs/2603.26233
- Huang et al., *LLMs Cannot Self-Correct Reasoning Yet* — "LLMs struggle to self-correct their responses without external feedback". https://arxiv.org/abs/2310.01798
- GitHub Copilot 59-minute limit — search snippet of GitHub Docs, page not opened: UNVERIFIED.