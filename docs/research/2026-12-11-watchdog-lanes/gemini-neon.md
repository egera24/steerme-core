# SteerMe Watchdog, Result Contract, Review Framing & Escalation: Research Report

*All facts from opened primary sources are explicitly separated from analysis/proposals. Any unconfirmed item is marked **UNVERIFIED**.*

---

## 1. How Existing Agents Detect Stuck/Looping Runs

**Facts (from opened source code & docs):**

| Tool / Framework | Signals & Exact Thresholds | Post-Trip Action |
|---|---|---|
| **OpenHands** (`stuck_detector.py`, `types.py`) [S1, S2] | Scans last **20** events since last user message/resume: (1) identical action+observation **4**×; (2) identical action+error streak > **3** responses; (3) **3** consecutive agent monologue messages; (4) alternating `A,B,A,B,A,B` (**6** events); (5) context-window error loop (stubbed `False`). | At action-error streak **= 3**, injects **one nudge** (`get_action_error_nudge()`); on repeat **4**, sets `STUCK` and stops. |
| **Gemini CLI** (`loopDetectionService.ts`) [S3] | (1) SHA-256 of `name:JSON(args)` for repeating cycles of length `k=1..5` repeated **5**× (`TOOL_CALL_LOOP_THRESHOLD=5`); (2) 50-char text chunk repeated **10**× (disabled inside code blocks); (3) after **30** turns, LLM check every **10** turns (adaptive **5–15**) over last **20** turns, threshold **0.9** confidence + double-check model. | Halts turn and emits `LoopDetectedEvent` (user can disable per session). |
| **SWE-agent / mini-SWE-agent** (`models.py`, `default.py`) [S4, S5] | `per_instance_cost_limit` / `cost_limit = $3.0`, `per_instance_call_limit` / `step_limit = 0` (unlimited default), `wall_time_limit_seconds = 0`, `max_consecutive_format_errors = 3`. | Raises `LimitsExceeded` / `TimeExceeded` or exits with `RepeatedFormatError`. |
| **Claude Code** (`cli-reference.md`) [S13] | Headless `-p` limits: `--max-turns <N>` (default unlimited) and `--max-budget-usd <X>` (client-side estimate, includes subagents). No built-in semantic loop detector documented. | Terminates run (`error_max_turns` / budget cap); stops running background subagents. |
| **OpenCode** (`agents.md`, `permissions`) [S24, S25] | Per-agent `steps` cap. On the final step, removes tools and asks for a text summary. Note: legacy V1 `doom_loop` (UNVERIFIED exact V1 count in current repo) is **not** a V2 Core permission action [S25]. | Soft wrap-up text summary on final step. |
| **Roo Code** (`Task.ts`, `ToolRepetitionDetector.ts`) [S6, S7] | Canonical sorted-JSON identical consecutive tool calls (`limit = 3` default) and `consecutiveMistakeCount >= consecutiveMistakeLimit`. | Blocks tool execution and pauses to ask the user (`mistake_limit_reached`); resets counter on user reply. |
| **Aider** (`base_coder.py`) [S8] | `max_reflections = 3` consecutive auto-lint/test/edit-error reflection cycles per user message. | Warns (`Only 3 reflections allowed, stopping.`) and returns control to user. |
| **Goose** (`tool_monitor.rs`) [S9] | `RepetitionInspector` checks consecutive exact `name` + `parameters` equality against `max_repetitions` (default value UNVERIFIED; `GOOSE_MAX_TURNS` default UNVERIFIED). | Returns `InspectionAction::Deny` for the repeated tool call. |
| **LangGraph / CrewAI** (`pregel/main.py`, `base_agent.py`) [S10, S11] | LangGraph `recursion_limit` (default value UNVERIFIED in opened snippet; raises `GraphRecursionError`); CrewAI `max_iter = 25` default. | Hard exception (LangGraph) or forced synthesis (CrewAI, UNVERIFIED exact synthesis path). |
| **Codex CLI, Cline, Devin, GitHub Copilot coding agent, multi-agent orchestrators** | Exact built-in loop/turn/timeout limits not confirmed from opened primary sources (**UNVERIFIED**). | **UNVERIFIED**. |

**Analysis:** Production coding agents converge on **3–5 consecutive identical/failing calls** plus hard step/cost caps. Only Gemini CLI layers a periodic LLM judge—and only after 30 turns, using 0.9 confidence plus a double-check model—reflecting how costly and false-positive-prone mid-run LLM judges are.

---

## 2. Monitoring Mechanisms: Claude Code, Codex CLI, OpenCode (Headless on Windows)

**Facts (from opened docs & source):**

| Capability (Headless) | Claude Code | Codex CLI | OpenCode |
|---|---|---|---|
| **Live event stream** | `claude -p --output-format stream-json --verbose` (+ `--include-partial-messages`, `--include-hook-events`) [S13]. | `codex exec --json` emits JSONL: `thread.started`, `turn.started/completed/failed`, `item.started/updated/completed`, `error` [S20]. | `opencode run` headless; SDK/server exposes `events.subscribe()` (SSE) [S24, S26]. Exact `opencode run --format json` schema **UNVERIFIED**. |
| **Live token counts** | Stream gives per-message usage; full `total_cost_usd` on final result [S12, S16]. (Matches SteerMe measurement: output tokens inaccurate until end.) | `codex exec --json`: only in `turn.completed.usage` [S20]. **`codex app-server`**: live `thread/tokenUsage/updated` notifications [S22]. | Per finished step (per SteerMe measurement; exact server payload **UNVERIFIED**). |
| **Hooks** | Rich lifecycle hooks (`PreToolUse`, `PostToolUse`, `PostToolUseFailure`, `Stop`, `StopFailure`, `Interrupt`, `PreCompact`, `SessionEnd`), command/HTTP/prompt, explicit **Windows PowerShell** docs [S14]. | Lifecycle hooks exist (`HookStarted`/`HookCompleted` in app-server; managed hooks in `requirements.toml` [S22, S23-config]). Exact Windows behavior **UNVERIFIED**. | Server plugins (`Plugin.define`) [S26]. |
| **Clean interrupt & mid-turn steering** | **CLI**: `SIGINT` ends turn cleanly; `SIGTERM` kills Bash tree, runs `SessionEnd`, leaves turn unfinished (exit 143) [S12]. **Agent SDK** (`ClaudeSDKClient`): `interrupt()` & streaming input [S16], **but** Anthropic disallows third-party claude.ai subscription login in Agent SDK products [S17], and `--bare` doesn't use subscription login [S12]. | **`codex app-server`** JSON-RPC: `turn/interrupt` and `turn/steer` (mid-turn injection!) [S22]. `codex exec` has `--remote` to attach to app-server [S21]. | Server/SDK supports `AbortSignal` on event streams [S26]; session abort endpoint **UNVERIFIED** from opened doc. Shared background service runs by default (`--standalone` for private server) [S24]. |
| **Built-in limits** | `--max-turns`, `--max-budget-usd` [S13]. | No `--max-turns`/`--max-budget` flag in `codex-rs/exec/src/cli.rs` [S21]. | Agent `steps` config [S25]. |
| **OpenTelemetry** | Built-in OTel metrics/logs/traces (`CLAUDE_CODE_ENABLE_TELEMETRY=1`); default metric export 60s, logs 5s; does not pass `OTEL_*` to subprocesses [S15]. | Built-in `codex-otel` crate (`OtlpHttp`, `SessionTelemetry`) [S23]. | **UNVERIFIED**. |
| **Native Windows** | Native Windows + PowerShell tool & hooks documented [S14]. | Native Windows sandbox exists (**UNVERIFIED** exact `app-server` Windows quirks). | Runs on Windows (per SteerMe); shared background server means killing CLI alone may not kill daemon unless `--standalone` [S24]. |

**Comparison & Recommendation (Analysis):**
- **Live stdout pipe / tailed JSONL file** (highest reliability & cross-tool portability, lowest effort): works identically across Claude Code, Codex CLI, and OpenCode, needs no daemon or vendor SDK auth gymnastics (critical because SteerMe uses subscription logins and Claude Agent SDK docs warn against third-party claude.ai login [S17]), and survives Windows console quirks.
- **Hooks** (high precision for Claude Code, medium effort, low portability): great later add-on for Claude Code (`PreToolUse`/`PostToolUse`/`PreCompact`) via a local HTTP hook to the Python runner—avoiding per-tool-call PowerShell startup latency—but doesn't unify Codex/OpenCode.
- **SDK / App-Server** (best interrupt/steering, highest effort, lowest portability): Codex `app-server` (`turn/interrupt`, `turn/steer`, live tokens) and OpenCode `--standalone` + HTTP API are genuinely superior for clean interrupts, whereas Claude's `--input-format stream-json` gives streaming control over CLI pipes without SDK licensing friction [S13].
- **OpenTelemetry**: poor fit for a single-user local watchdog (5–60s export lag, collector overhead, no interrupt path).
- **Session files / Git / OS counters**: essential **secondary** corroborators (git diff fingerprint, process tree existence, monotonic vs wall clock), terrible as sole primary signals.

**Choice:** **Hybrid primary = live stdout/JSONL stream parsing from the runner over a pipe (or tailed temp file) + external git state checks + tool-native hard caps** (`--max-turns` in Claude, `steps` in OpenCode). Add Claude HTTP hooks or `--input-format stream-json` / Codex `app-server` only in Phase 2 when you need mid-turn nudging.

---

## 3. Evaluating the Watchdog Signals (W)

### Critique of Each Proposed Signal in W (Analysis)

1. **Process alive & CPU usage:**
   - *Proves:* Only whether OS threads are scheduled.
   - *False alarms:* **Severe.** SteerMe's own measurements already refute CPU as a health proxy: writing a long file used **0.2 s CPU in 15 s** (virtually identical to a sleeping command or waiting on an API response).
   - *Misses:* Infinite LLM tool-calling loops (low CPU, burning huge tokens) and busy-wait deadlocks (high CPU, zero progress).
   - *Verdict:* **Drop as a trip trigger.** Keep only process-exit detection and optional runaway-CPU logging.
2. **Output file grows:**
   - *Proves:* The CLI flushed an event (or `tool_progress` heartbeat in Claude).
   - *False alarms:* Long silent commands in OpenCode (writes nothing until command ends); rate-limit backoff; slow extended-thinking responses.
   - *Misses:* Claude emits `tool_progress` every ~30 s *even during `sleep`*, so file growth **fails to catch hung commands** in Claude! It also misses looping agents that continuously emit new events.
   - *Verdict:* **Only useful as a heartbeat for CLI-level hang** when *excluding* `tool_progress` lines (i.e., track time since last *state transition*, not raw bytes).
3. **Git worktree changes (files / line counts):**
   - *Proves:* Filesystem mutations happened since last check.
   - *False alarms:* Healthy read-only exploration, debugging, planning, or running a 3-minute test suite produces zero worktree changes.
   - *Misses:* An agent thrashing—editing the same 5 lines back and forth (`A -> B -> A`) keeps changing the worktree while making zero net progress.
   - *Verdict:* **Useful only in combination** (e.g., "N turns elapsed with 0 net diff" or "edit oscillation"), never alone.
4. **New commits appear:**
   - *Proves:* The builder ran `git commit`.
   - *False alarms:* Many healthy tasks make **one commit at the very end** (or none until tests pass).
   - *Misses:* Repeatedly committing broken tweaks or amending.
   - *Verdict:* **Unnecessary as a watchdog signal**; log it for the owner dashboard only.
5. **Same test fails 3× in one call while files are unchanged (regex on "FAILED" + file fingerprint):**
   - *Proves:* High-confidence stuckness—re-running the same failing test without changing code cannot fix a deterministic test.
   - *False alarms:* Flaky/timing-dependent tests (the agent intentionally re-runs once to check flakiness); tests whose failure depends on external state/fixtures outside git tracked files (e.g., SQLite DB, env vars); `"FAILED"` matching a test name or log string instead of an actual failure summary.
   - *Misses:* Much more common real loop—the agent makes a *tiny* edit (`file fingerprint` changes!), re-runs tests, gets the **exact same error**, undoes or tweaks another line, and repeats 10 times.
   - *Verdict:* **Good narrowly, but too brittle.** Generalize it to **(a) identical tool-call repetition** + **(b) repeating normalized error signature** + **(c) worktree-hash oscillation** (revisiting an earlier git-tree hash!).

### Missing High-Value Signals (Facts + Analysis)
- **Identical tool call (`name + canonical args` hash)** & **cycle length 2–3 (`A→B→A→B`)** — standard in OpenHands [S1], Gemini CLI [S3], Roo Code [S7], Goose [S9].
- **Repeating normalized error signature** (tool exit code + stripped stderr/stdout error lines, ignoring timestamps/line numbers) even when edits differ.
- **State-revisit / oscillation hash:** compute `git write-tree` (or hash of working-tree diff) after each edit; returning to a previously seen tree hash is near-100% proof of thrashing.
- **Single-command wall duration:** track `tool_use` start → `tool_result` end (and Claude's `tool_progress.elapsed_seconds`).
- **Turn / step count & cumulative input+cache tokens** from live events.
- **Context compaction count** (`PreCompact` / compaction events) — >2 compactions in one small task signals severe context bloat.
- **Rate-limit / API error / retry events** (`RateLimitEvent`, HTTP 429/529, `StopFailure` [S14, S16]).

### Separating the Six States Clearly (Analysis)

| State | Distinguishing Signature | Watchdog Response |
|---|---|---|
| **(a) Hung** | No *new* event (excluding `tool_progress`) past model-wait timeout, OR one shell command running past command timeout with no output growth. | Park with `hung_model` or `hung_command`. |
| **(b) Looping** | Same tool+args ≥ 3–4×, or `A→B→A→B` cycle, or same normalized error ≥ 4×, or git-tree hash revisited. | Optional 1 nudge (Phase 2), else park (`loop_detected`). |
| **(c) Busy, no progress** | High turn count (e.g. ≥ 20 turns) with unchanged net diff, repeated failing test suite across edits, or ≥ 2 compactions without passing tests. | Park (`no_progress` / `max_turns`). |
| **(d) Slow, healthy** | Distinct files read/edited, changing error signatures, monotonic progress toward tests, single legitimate long build/test within command cap. | **Do not stop.** |
| **(e) Vendor wait (rate limit / outage)** | Explicit `RateLimitEvent` / 429 / 529 / overloaded error in stream or stderr, zero tool activity. | Pause timer or park specifically as `vendor_rate_limit` (distinct from agent failure!). |
| **(f) PC asleep or offline** | **Wall-clock jump** (`time.time()` delta >> `time.monotonic()` / tick delta, e.g. jump > 60 s between 5 s polls) or DNS/socket offline error. | **Freeze elapsed-time counters** on sleep wake; park as `network_offline` if API errors persist. (Prevents false timeout kills after Windows Modern Standby!) |

---

## 4. Empirical Evidence

**Facts (from opened papers):**
- **Failed runs are longer & noisier:** Across OpenHands, SWE-agent, and Prometheus on SWE-bench, *"failed trajectories are consistently longer and exhibit higher variance than successful ones"*, and 72–81% of even *failed* trajectories already localized the right file [S29].
- **Stuckness & over-persistence frequency/cost:** In **ImpasseBench** (19,371 trajectories across 8 frontier models), nearly every blocked run collects sufficient evidence within a few steps, yet **34.0%** still exhaust their entire budget—and **every unsafe action detected occurred after sufficient evidence was already collected** [S30]. Adding an escalation tool cut budget exhaustion from **34.0% to 6.7%**, and an external monitor *"nearly triples task success after environment restoration"* [S30].
- **Rules/telemetry vs. LLM judges:**
  - In **Advani (2026)** (11,755 trajectories across tau2-bench & AppWorld), LLM judges failed to detect false completion (**AUROC ≤ 0.65** on tau2-bench, **0.54** on AppWorld) because they anchor on confident closing language, whereas lightweight TF-IDF detectors hit **0.83 / 0.95 AUROC** at **3,300× lower latency** [S31].
  - In **arXiv:2608.02464** (2,823 episodes), a ~200 µs/step telemetry monitor caught **71%** of failures at a 5% false-alarm budget (AUROC **0.872**), while **deterministic verification** caught **60–96%** of failures at **0/1,825 false positives**—and rolling back + re-running lifted task success from **52% to 73%** [S32].
  - Conversely, **SWE-PRM** [S33] showed a taxonomy-guided LLM Process Reward Model *can* improve SWE-bench Verified resolution from **40.0% to 50.6%** (+10.6 p.p.) while *shortening* trajectories (at ~$0.20/task)—but SteerMe explicitly forbids an AI watchdog, and deterministic checks capture the lowest-false-positive wins first.
- **Trajectory waste:** **AgentDiet** (FSE 2026) cut input tokens by **39.9%–59.7%** and total cost by **21.1%–35.9%** simply by removing redundant/expired trajectory history without losing accuracy [S34].
- **Multi-agent failure modes:** **MAST** (1,600+ traces across 7 frameworks) found 14 failure modes grouped into system design, inter-agent misalignment, and task verification [S35].

**Analysis:** Empirical data strongly validates SteerMe's architectural decision to use a **deterministic, non-AI watchdog**: simple telemetry + deterministic invariants catch high-waste failure tails at near-zero cost and near-zero false positives, whereas naive LLM monitors are both expensive and fooled by plausible prose.

---

## 5. Thresholds, Tuning & "When in Doubt, Stop Early"

### Starting Limits (Explicitly Separated: Sourced vs. Proposed)

| Signal | Starting Value | Basis | Trigger Class |
|---|---|---|---|
| **Identical tool call (`name+args`)** | **4** consecutive (or **3** if tool returned error) | **Sourced:** OpenHands (`4` action-obs, `3` action-error) [S2], Roo (`3`) [S7], Gemini (`5`) [S3]. | **Stop alone** |
| **Alternating tool cycle (`A,B,A,B,A,B`)** | **3** full cycles (**6** calls) | **Sourced:** OpenHands (`alternating_pattern=6`) [S2]. | **Stop alone** |
| **Same test/command error, unchanged files** | **3** consecutive | **Proposed** (matches W + OpenHands `action_error=3` [S2]). | **Stop alone** |
| **Same normalized error, *changing* files** | **5** consecutive | **Proposed** (gives 4 real fix attempts before stopping). | **Compound** (or stop alone if diff reverts) |
| **Git-tree hash revisited (`A→B→A`)** | **2** revisits (tree seen 3×) | **Proposed**. | **Stop alone** |
| **Turn / step cap per task call** | **40** turns (`--max-turns 40` / `steps: 40`) | **Proposed** (between CrewAI `25` [S11] and Gemini LLM-check onset `30` [S3]; SteerMe tasks are small enough for 5 per group). | **Stop alone** |
| **Model silence (no non-heartbeat event)** | **300 s** (5 min) | **Proposed** from SteerMe data (99% < 31 s, 5/4000 > 3 min; 5 min avoids the 3-min tail). | **Stop alone** (pause if sleep/429 detected) |
| **Single command duration** | **420 s** (7 min) default; **900 s** for build/test allowlist | **Proposed** from SteerMe data (99% < 191 s, 1/692 > 5 min). | **Stop alone** |
| **Wall-clock cap per task call** | **30–45 min** (freeze on PC sleep!) | **Proposed** (keeps existing 45 min ceiling as backstop). | **Stop alone** |
| **Context compactions in one call** | **≥ 2** compactions | **Proposed**. | **Compound** (with no test progress) or **log-only** |
| **Process CPU / new commits / file growth** | — | **Proposed** (see §3). | **Log-only** (dashboard telemetry) |

### Tuning Methodology (Facts + Analysis)
- **Facts:** arXiv:2608.02464 found statistical monitors *"do not transfer -- AUROC 0.527 cold against 0.885 recalibrated"* [S32].
- **Proposal:** Run every *new* rule in **shadow (log-only) mode** for the first 20–30 tasks. Record empirical `p95`/`p99` per **project** and per **command class** (install/build/test/lint) in SQLite. Promote a rule to hard-stop only after its shadow false-positive rate on healthy runs is near 0%.

### Critique of "When in Doubt, Stop Early" When the Owner Is Away (Analysis)
**Partially flawed as stated.** Stopping early is right when a **high-precision stuck signal** fires (looping burns subscription quota with near-zero chance of recovery [S29, S30]). However, when the owner is away for hours, a **false alarm has asymmetric cost**: one premature park stalls the entire pipeline for 4–8 hours until the human returns! Therefore, the better principle is: **"Fail fast on high-precision stuck signals; fail slow (log + higher cap) on ambiguous slowness."**

---

## 6. Stopping, Saving Work, Resuming & Nudging (Windows)

### Cleanest Stop on Native Windows
- **Facts:**
  - In Windows, `GenerateConsoleCtrlEvent(CTRL_C_EVENT, pgid)` *"cannot be limited to a specific process group"* when `pgid != 0`; only `CTRL_BREAK_EVENT` targets a specific `CREATE_NEW_PROCESS_GROUP` group (and only if sharing a console) [S28].
  - In Claude Code, `SIGINT` ends the turn cleanly, whereas `SIGTERM` kills the Bash tree, runs `SessionEnd`, and leaves the turn unfinished (exit 143) [S12].
  - Codex `app-server` supports `turn/interrupt` over JSON-RPC [S22]. OpenCode runs a shared background server unless `--standalone` is passed [S24].
- **Proposal (escalation ladder on Windows):**
  1. **Graceful (0–10 s):** Spawn each CLI with `CREATE_NEW_PROCESS_GROUP` inside a Job Object. For Claude Code (`--input-format stream-json`) or Codex (`app-server`), send protocol interrupt; otherwise send `CTRL_BREAK_EVENT` to the process group (Windows mapping of graceful interrupt; exact handling by Codex/OpenCode CLIs on Windows is **UNVERIFIED**—test each binary!). For OpenCode, always pass `--standalone` so Job Object termination stops its server too.
  2. **Hard kill (after 10 s):** `TerminateJobObject` kills the CLI and all child processes cleanly.

### What Can Be Lost or Corrupted on Hard Kill (Analysis)
- **Git lock files:** `.git/index.lock` (or `.git/HEAD.lock`, worktree `index.lock`) left behind if killed mid-git command, blocking subsequent git operations. **Mitigation:** After the Job Object is confirmed dead (zero live processes), check for and report/clean stale `index.lock` before attempting any git operation.
- **Half-written files & temp DBs:** Partial edits, stray `.tmp` files, SQLite WAL files from test runs, or OpenCode's SQLite DB (`opencode.db`) if killed mid-write.
- **Session state:** Claude's stopped call has no final result line (already observed by SteerMe); resuming leaves the interrupted turn as-is unless `CLAUDE_CODE_RESUME_INTERRUPTED_TURN=1` [S12].

### Is a `"wip"` Commit Right? (Analysis)
**Good idea, with three mandatory guardrails.**
- *Why good:* Git commits are inspectable (`git show`), survive crashes, and let the owner easily `git reset HEAD~1` or inspect the diff on one screen.
- *Risks:* (1) `git add -A` can commit **secrets, huge build artifacts, temp files, or `.venv`/test DBs**; (2) committing fails if `.git/index.lock` is stale or pre-commit hooks fail; (3) pollutes branch history unless squashed/reset before merge.
- *Guardrails:* Use `git commit --no-verify -m "wip: parked (<reason>)"`, stage tracked files + only non-ignored untracked files under a size cap (e.g., < 1 MB, excluding `.env*`/secrets), and treat `wip` commits as **runner-managed scratch commits** (automatically `git reset --soft HEAD~1` if resumed, or warn before Guardian review).

### Resuming Same Session vs. Fresh Session After a Loop
- **Facts:** **Why Retrying Fails (CCRM, arXiv:2605.08563)** proves a **clean-restart dominance theorem**: retrying inside a contaminated context elevates per-step error rate by a cascade ratio of **$\epsilon_1/\epsilon_0 = 7.1$** on SWE-bench Verified, causing IID models to overestimate pass@3 by **17.4 percentage points** (98.6% vs. 81.2%) [S36].
- **Analysis:**
  - **After a timeout/hang/rate-limit/external interruption:** **Resuming** the same session makes sense—the reasoning context isn't poisoned.
  - **After a loop or repeated failure:** **Start a fresh session** on the worktree with a short runner-generated brief (original task + git diff summary + exact error/loop that tripped + owner's steering note). Do **not** resume a loop-poisoned transcript!

### Should the Runner Send One Nudge Before Parking?
- **Facts:** OpenHands explicitly implements a **one-shot nudge** at `action_error == 3` before halting at `4` [S1].
- **Analysis:** For **Phase 1**, **skip mid-turn nudging**—it requires keeping stdin open in interactive protocol mode across three different CLIs, adding Windows pipe complexity. Instead, let the watchdog park cleanly; in **Phase 2**, add a 1-nudge-before-park option (via `--input-format stream-json` / `turn/steer` or a single `--resume` nudge) only if shadow logs show loops that recover on one hint.

---

## 7. The Result Block (B)

**Facts (from opened sources):**
- **Industry patterns:** Modern harnesses avoid fragile regex over prose: Claude Code supports `--json-schema` (`structured_output`, auto-reprompting on validation mismatch) [S13, S18]; Codex CLI supports `--output-schema <FILE>` + `-o <FILE>` [S21]; SWE-agent/OpenHands use an explicit finish/submit tool.
- **Self-reporting is unreliable:**
  - **Advani (2026):** **75.8%** of self-assessing coding-agent trajectories with explicit status claims on AppWorld exhibit **false success**—claiming completion when ground-truth state says otherwise [S31].
  - **ImpasseBench (2026):** Escalation reports *"reliably name the blocker but often omit the agent's own progress and verification status"* [S30].

**Critique of B (`DONE / CHANGED / DECIDED / QUESTIONS`) (Analysis):**
- **Never trust `DONE` alone:** A model saying `DONE: yes` proves nothing; only **runner-verified checks** (clean exit, non-empty/expected git diff, runner-executed test suite passing) determine completion. Use `STATUS: done | blocked | needs_input` strictly as the agent's *intent*, never as ground truth.
- **Audit of fields:**
  - `CHANGED` — **Superfluous / error-prone.** The runner has `git diff --stat` and `git log`, which are 100% factual. Asking the agent to list changed files invites omissions and hallucinations.
  - `DONE` — Rename to `STATUS` (`done` / `blocked`), verified independently by the runner's test gate.
  - `DECIDED` — **Worth keeping**, *if* constrained to **non-obvious choices not settled by Charter/plan** (default: `none`; capped at e.g. 5 bullets, each naming *what was chosen + alternative rejected*), otherwise agents pad it with trivialities or invent post-hoc rationalizations.
  - `QUESTIONS` — **Worth keeping** (empty unless `STATUS: blocked`, see §9).
  - **Missing field:** `REMAINING / GOTCHAS` (or keep it in the 15-line handoff) — ImpasseBench shows agents omit verification/progress state unless explicitly prompted [S30].
- **Does it replace the handoff note?** **Yes—merge them into one artifact.** Two separate end-of-task summaries double formatting failure risk and drift apart. One compact structured payload (`status`, `summary`, `decided`, `questions`, `remaining_and_gotchas`) serves both the runner and the next task's 15-line handoff (with `git diff --stat` appended by the runner).
- **Text block vs. JSON Schema:** **Use JSON Schema where supported** (`--json-schema` in Claude Code [S13, S18], `--output-schema` in Codex [S21]) because the CLI validates and auto-retries schema mismatches internally. For OpenCode (where native `--output-schema` is **UNVERIFIED**), ask for a fenced JSON block validated by Python `json` + Pydantic.
- **Handling a missing/broken block:** **Do NOT fail a task whose code & tests pass** just because formatting slipped. Do **one tiny cheap repair turn** (`--resume`: "Your code/tests finished; emit only the valid JSON result block") or parse permissively; only park if the repair turn fails too.

---

## 8. The Guardian and `DECIDED` (G)

**Facts (from opened papers):**
- **LLM code reviewers are highly vulnerable to framing/bias injection:** **When AI Agrees Too Much (ICSE 2027)** tested 6 LLMs and two real ACR pipelines (Claude Code & CodeRabbit) on 33 CVEs across 20 projects: framing PR metadata overrode semantic judgment, with refinement attacks bypassing review in **32/33 (97%) cases** [S37].
- **Anchoring persists even with explicit warnings:** **Anchoring Bias in LLM-as-a-Judge (CIKM '26)** (185,271 evaluations across 8 models) showed context metadata *"blocks 48% of error corrections and flips 10.18% of correct judgments"*, and *"Neither Chain-of-Thought nor a metadata-disregard warning reduces the total effect"* [S38].
- **Human PR description evidence:** **Pirouzkhah et al. (MSR '26)** analyzed 80K GitHub PRs and surveyed 64 developers: *"purpose and code explanations are valued by developers for preserving the rationale and history of changes"*, while stating desired feedback best predicted acceptance [S39]. (Empirical studies specifically measuring **ADR** impact on code review accuracy: **UNVERIFIED**.)

**Options & Tradeoffs (Analysis):**

| Option | Cost | Strengths | How It Fails |
|---|---|---|---|
| **1. Guardian sees nothing from builder (status quo)** | 1× review | Zero author anchoring/framing bias [S37, S38]. | False-positive nits on reasonable judgment calls; misses subtle unauthorized scope/design deviations hidden in clean code. |
| **2. Guardian sees `DECIDED` upfront (Proposal G)** | 1× review | Guardian immediately checks choices against Charter/plan. | **High anchoring risk:** builder's confident rationale ("chose X for simplicity/safety") can disarm Guardian into overlooking bugs or Charter violations—even if prompted to stay skeptical [S37, S38]. |
| **3. Two-pass: Blind review first, then `DECIDED` audit** | ~1.3–2× review (1 extra call per 5 tasks) | Pass 1 finds bugs/defects unanchored; Pass 2 audits `DECIDED` lines against Charter/plan + reconciles with diff (catches *unreported* decisions and *misleading* rationales!). | Extra cost/latency (modest: once per ~5 tasks). |
| **4. Runner/owner-only (Guardian stays blind; owner sees `DECIDED` at merge)** | 1× review | Zero anchoring; directly aligns with a non-coder owner who approves scope/tradeoffs while Guardian checks code correctness. | Non-coder owner may miss technical implications of a `DECIDED` line without Guardian flagging it against the Charter. |

**Verdict on G:** **Bad as proposed (upfront); Good with changes.** Either **(a) Option 4 (owner-only)** to keep cost at 1× and preserve SteerMe's clean blind-review invariant, or **(b) Option 3 (two-pass)**—blind code review first, followed by a short, separate **Charter-compliance check of `DECIDED` lines** (stripped of persuasive prose, formatted strictly as neutral `choice: X` facts). Never feed builder prose into the primary defect-finding pass.

---

## 9. Builder Questions & Self-Parking (Q)

**Facts (from opened sources):**
- **Headless question mechanisms:** Claude Code's `AskUserQuestion` stays open waiting for interactive input by default (`askUserQuestionTimeout` only auto-continues interactively) [S19]—so in headless `-p` mode it either fails/blocks or must be disallowed/intercepted. Instead, headless tools surface questions via **structured output (`status: "needs_input"`, `questions: [...]`)** or an explicit **escalation/handoff tool** (as in ImpasseBench [S30]).
- **How often agents ask when told to:**
  - **Ask or Assume? (EMNLP 2026):** *"current agents are largely optimized for autonomous execution"*—standard single-agent coding setups under-ask on underspecified SWE-bench tasks, whereas decoupling uncertainty detection raised resolve rate to **69.40%** with calibrated querying [S40].
  - **ClarifyCodeBench (2026):** Found **Capability Decoupling** (strong coders are not automatically good clarifiers), the **Reasoning Paradox** (more thinking tokens barely improve ambiguity detection), and a **Multi-ambiguity Ceiling** (performance drops sharply as ambiguities multiply) [S41].
  - **ImpasseBench (2026):** Simply adding an explicit escalation tool reduced blind budget exhaustion from **34.0% to 6.7%** [S30].

**Analysis & Practical Design for Q:**
- **The risk for a non-coder owner away for hours:** Uncalibrated prompting ("ask if unsure") swings between two failures: (a) **under-asking** (silently guessing wrong on business logic—most common default [S40]) or (b) **over-asking** (parking at 2 AM to ask a non-coder an implementation detail like "dict or dataclass?").
- **How to calibrate Q:**
  1. **Disallow interactive `AskUserQuestion`** in headless runs; give Forge a schema field `status: "needs_input"` + `questions: [{question, why_blocked, options_with_default, impact}]`.
  2. **Explicit decision-boundary rule in the prompt:** *Only* park for a question if the answer changes **user-visible behavior, data/schema contracts, external side effects, or Charter scope** AND cannot be inferred from the Charter, plan, or existing codebase. For internal implementation details, choose the simplest reversible option and record it in `DECIDED`.
  3. **Require a recommended default** on every question so a non-coder owner can answer with "go with your default" instead of designing architecture.

---

## 10. Concrete Recommendation for SteerMe

### Smallest First Version (MVP) of the Watchdog
1. **Transport:** Pipe `stdout` (JSONL) live from `claude -p --output-format stream-json --verbose --max-turns 40`, `codex exec --json`, and `opencode run --standalone --format json` (and mirror to temp log file).
2. **Five deterministic triggers (only high-precision rules stop the run):**
   - **T1 (Tool loop):** Same `tool_name + canonical_args` **4×** consecutively (or **3×** on error), or `A,B,A,B,A,B` (**6** calls).
   - **T2 (Test/error loop):** Same normalized failing test/command error **3×** with unchanged `git status --porcelain` + diff hash, OR **5×** with changing files, OR same `git write-tree` hash seen **3×**.
   - **T3 (Hung model/command):** **300 s** with no new non-`tool_progress` event (pausing timer on detected sleep jump or rate-limit event); **420 s** single command duration (900 s for test/build commands).
   - **T4 (Hard backstops):** `--max-turns 40` (Claude) / `steps: 40` (OpenCode) / 40 tool-turn count in runner (Codex) + **45 min** active (sleep-adjusted) wall clock.
   - **T5 (Vendor/offline classifier):** Detect HTTP 429/529/`RateLimitEvent`/network errors → park as `vendor_wait` (distinct from `loop_detected`).
3. **Post-trip action:** Try graceful interrupt (`CTRL_BREAK_EVENT` to process group), wait 10 s, then `TerminateJobObject`. Clear stale `.git/index.lock` only after zero processes remain. Create a safe `--no-verify` `wip:` commit (tracked + small non-ignored files only). Park task and display one screen: **trigger reason, last 5 tool calls/errors, `git diff --stat`, token/turn totals**, and two owner choices: **Fresh retry with note** (default after loop) or **Resume session** (default after hang/rate-limit).
4. **Postpone to Phase 2:** Mid-turn nudging (`--input-format stream-json` / Codex `app-server` `turn/steer`), Claude HTTP hooks, statistical/anomaly monitors (until 30+ shadow runs exist for calibration), OpenTelemetry, and CPU-based triggers.

### Plain Verdicts on B, G, and Q
- **W (Watchdog):** **Good with changes** — drop CPU & new-commit triggers; replace raw file growth with non-heartbeat event timestamps; generalize the 3× test rule to tool-call/error/tree-hash loops; add PC-sleep and rate-limit detection.
- **B (Result block):** **Good with changes** — switch to JSON Schema (`--json-schema` / `--output-schema`), drop `CHANGED` (use `git diff`), never treat `DONE` as proof of completion, merge with the 15-line handoff note, and repair missing blocks with one cheap retry rather than failing a passing task.
- **G (Guardian sees `DECIDED`):** **Bad as proposed; Good with changes** — upfront builder rationale anchors LLM reviewers [S37, S38]. Keep Guardian's defect pass **strictly blind**; either show `DECIDED` only to the owner, or audit `DECIDED` against the Charter in a **separate second pass**.
- **Q (Self-parking on questions):** **Good with changes** — valuable because it prevents blind guessing on scope/requirements [S30], but must restrict questions to user-visible/Charter ambiguities (not coding details) and require a recommended default for a non-coder owner.

### Strongest Argument Against This Recommendation (and What Would Change It)
- **Counterargument:** A non-coder running small tasks on subscription logins may hit **far more semantic loops** (different edits, slightly different errors, slowly drifting off-plan) than exact tool-call repeats, and **5-minute/40-turn caps** could still burn significant quota before tripping—while refusing mid-turn nudging wastes the cost of an entire fresh restart when one sentence ("stop editing X, read error Y") would have saved the run. Conversely, two-pass Guardian review adds subscription usage that could feel unnecessary if Forge rarely hallucinates deceptive `DECIDED` lines.
- **Evidence that would change my mind:**
  1. Logging 30–50 real SteerMe runs shows **>20% of wasted runs** are semantic loops missed by T1–T3 → add a shadow-calibrated turn/token budget cap or lightweight Phase-2 single nudge.
  2. Empirical replay of 20+ parked tasks shows **resuming with one corrective prompt** beats fresh-session restart on SteerMe's small tasks → switch default recovery from fresh session to 1-nudge resume.
  3. Blind vs. `DECIDED`-upfront A/B tests on 20+ Guardian reviews show **no loss of bug recall** and meaningful reduction in false-positive nits → collapse two-pass review back to single-pass with neutral `DECIDED` bullets.

---

## Sources

- **[S1]** OpenHands SDK — `openhands-sdk/openhands/sdk/conversation/stuck_detector.py` (`https://raw.githubusercontent.com/OpenHands/software-agent-sdk/main/openhands-sdk/openhands/sdk/conversation/stuck_detector.py`): *"Nudge text once an action-error streak first hits the threshold."*
- **[S2]** OpenHands SDK — `openhands-sdk/openhands/sdk/conversation/types.py` (`https://raw.githubusercontent.com/OpenHands/software-agent-sdk/main/openhands-sdk/openhands/sdk/conversation/types.py`): *"Threshold for action-observation loop detection"* (`action_observation=4`, `action_error=3`, `monologue=3`, `alternating_pattern=6`).
- **[S3]** Gemini CLI — `packages/core/src/services/loopDetectionService.ts` (`https://raw.githubusercontent.com/google-gemini/gemini-cli/main/packages/core/src/services/loopDetectionService.ts`): *"The number of turns that must pass in a single prompt before the LLM-based loop check is activated."*
- **[S4]** mini-SWE-agent — `src/minisweagent/agents/default.py` (`https://raw.githubusercontent.com/SWE-agent/mini-swe-agent/main/src/minisweagent/agents/default.py`): *"Exit after this many format errors in a row (0 = no limit)."*
- **[S5]** SWE-agent — `sweagent/agent/models.py` (`https://raw.githubusercontent.com/SWE-agent/SWE-agent/main/sweagent/agent/models.py`): *"Cost limit for every instance (task)."*
- **[S6]** Roo Code — `src/core/task/Task.ts` (`https://raw.githubusercontent.com/RooCodeInc/Roo-Code/main/src/core/task/Task.ts`): *"this.toolRepetitionDetector = new ToolRepetitionDetector(this.consecutiveMistakeLimit)"*
- **[S7]** Roo Code — `src/core/tools/ToolRepetitionDetector.ts` (`https://raw.githubusercontent.com/RooCodeInc/Roo-Code/main/src/core/tools/ToolRepetitionDetector.ts`): *"Class for detecting consecutive identical tool calls to prevent the AI from getting stuck in a loop."*
- **[S8]** Aider — `aider/coders/base_coder.py` (`https://raw.githubusercontent.com/Aider-AI/aider/main/aider/coders/base_coder.py`): *"Only {self.max_reflections} reflections allowed, stopping."*
- **[S9]** Goose — `crates/goose/src/tool_monitor.rs` (`https://raw.githubusercontent.com/block/goose/main/crates/goose/src/tool_monitor.rs`): *"self.name == other.name && self.parameters == other.parameters"*
- **[S10]** LangGraph — `libs/langgraph/langgraph/pregel/main.py` (`https://raw.githubusercontent.com/langchain-ai/langgraph/main/libs/langgraph/langgraph/pregel/main.py`): *"Recursion limit of {config['recursion_limit']} reached without hitting a stop condition."*
- **[S11]** CrewAI — `lib/crewai/src/crewai/agents/agent_builder/base_agent.py` (`https://raw.githubusercontent.com/crewAIInc/crewAI/main/lib/crewai/src/crewai/agents/agent_builder/base_agent.py`): *"Maximum iterations for an agent to execute a task"* (`default=25`).
- **[S12]** Claude Code Docs — Headless (`https://code.claude.com/docs/en/headless.md`): *"To end the turn instead, send SIGINT, or call the Agent SDK's interrupt(), before you stop the process."*
- **[S13]** Claude Code Docs — CLI Reference (`https://code.claude.com/docs/en/cli-reference.md`): *"Stop the run once estimated spend on API calls reaches this amount (print mode only)."*
- **[S14]** Claude Code Docs — Hooks (`https://code.claude.com/docs/en/hooks.md`): *"The matcher Bash|PowerShell covers the PowerShell tool as well as Bash."*
- **[S15]** Claude Code Docs — Monitoring (`https://code.claude.com/docs/en/monitoring-usage.md`): *"Claude Code doesn't pass OTEL_* environment variables to the subprocesses it spawns"*
- **[S16]** Claude Agent SDK — Python (`https://code.claude.com/docs/en/agent-sdk/python.md`): *"Send interrupt signal (only works in streaming mode)"*
- **[S17]** Claude Agent SDK — Overview (`https://code.claude.com/docs/en/agent-sdk/overview.md`): *"Anthropic does not allow third party developers to offer claude.ai login or rate limits for their products"*
- **[S18]** Claude Agent SDK — Structured Outputs (`https://code.claude.com/docs/en/agent-sdk/structured-outputs.md`): *"the SDK validates the output against it, re-prompting on mismatch."*
- **[S19]** Claude Code Docs — Tools Reference (`https://code.claude.com/docs/en/tools-reference.md`): *"Questions stay open until you answer them by default."*
- **[S20]** OpenAI Codex — `codex-rs/exec/src/exec_events.rs` (`https://raw.githubusercontent.com/openai/codex/main/codex-rs/exec/src/exec_events.rs`): *"Top-level JSONL events emitted by codex exec"*
- **[S21]** OpenAI Codex — `codex-rs/exec/src/cli.rs` (`https://raw.githubusercontent.com/openai/codex/main/codex-rs/exec/src/cli.rs`): *"Path to a JSON Schema file describing the model's final response shape."*
- **[S22]** OpenAI Codex — `codex-rs/app-server-protocol/src/protocol/common.rs` (`https://raw.githubusercontent.com/openai/codex/main/codex-rs/app-server-protocol/src/protocol/common.rs`): *"TurnInterrupt => \"turn/interrupt\""*
- **[S23]** OpenAI Codex — `codex-rs/otel/README.md` (`https://raw.githubusercontent.com/openai/codex/main/codex-rs/otel/README.md`): *"Session-scoped business event emission via codex_otel::SessionTelemetry."*
- **[S24]** OpenCode Docs — CLI (`https://opencode.ai/docs/cli.md`): *"By default, OpenCode discovers or starts one shared background server for your user account."*
- **[S25]** OpenCode Docs — Agents (`https://opencode.ai/docs/agents.md`) & Permissions (`https://opencode.ai/docs/permissions/`): *"On the final step, OpenCode removes tools and asks the model to summarize in text."* / *"doom_loop and lsp are not current V2 Core permission actions."*
- **[S26]** OpenCode Docs — SDK (`https://opencode.ai/docs/build/sdk.md`): *"Host OpenCode directly inside your application."*
- **[S28]** Microsoft Learn — `GenerateConsoleCtrlEvent` (`https://learn.microsoft.com/en-us/windows/console/generateconsolectrlevent`): *"This signal cannot be limited to a specific process group."*
- **[S29]** Majgaonkar et al., *Understanding Code Agent Behaviour* (`https://arxiv.org/abs/2511.00197`): *"failed trajectories are consistently longer and exhibit higher variance than successful ones"*
- **[S30]** Chen et al., *Knowing When to Stop: The Evidence-Action Gap in Coding Agents* (`https://arxiv.org/abs/2610.31895`): *"the tool cuts budget exhaustion from 34.0% to 6.7%, and the monitor nearly triples task success"*
- **[S31]** Advani, *From Confident Closing to Silent Failure* (FAGEN@ICML2026, `https://arxiv.org/abs/2606.09863`): *"75.8% among AppWorld self-assessing coding-agent trajectories with explicit status claims."*
- **[S32]** *Real-Time Detection and Repair of LLM Agent Failures* (`https://arxiv.org/abs/2608.02464`): *"deterministic verification, which recomputes a run's stated total from the tool results it actually received"*
- **[S33]** Gandhi et al., *When Agents go Astray: Course-Correcting SWE Agents with PRMs* (`https://arxiv.org/abs/2509.02360`): *"closed-source PRMs improve resolution from 40.0% to 50.6% (+10.6 p.p.)"*
- **[S34]** Xiao et al., *Reducing Cost of LLM Agents with Trajectory Reduction* (FSE 2026, `https://arxiv.org/abs/2509.23586`): *"reduce input tokens by 39.9%-59.7% and the total computational cost by 21.1%-35.9%"*
- **[S35]** Cemri et al., *Why Do Multi-Agent LLM Systems Fail?* (`https://arxiv.org/abs/2503.13657`): *"identifies 14 unique modes, clustered into 3 categories: (i) system design issues, (ii) inter-agent misalignment, and (iii) task verification."*
- **[S36]** *Why Retrying Fails: Context Contamination in LLM Agent Pipelines* (`https://arxiv.org/abs/2605.08563`): *"the IID model overestimates pass@3 by 17.4 percentage points (98.6% vs. 81.2%)"*
- **[S37]** *When AI Agrees Too Much: Manipulating Automated Code Review via Bias Injection* (ICSE 2027, `https://arxiv.org/abs/2603.18740`): *"Our refinement attack, on the other hand, is successful in 32/33 (97%) cases"*
- **[S38]** *Anchoring Bias in LLM-as-a-Judge Systems* (CIKM '26, `https://arxiv.org/abs/2608.25869`): *"anchored metadata blocks 48% of error corrections and flips 10.18% of correct judgments"*
- **[S39]** Pirouzkhah et al., *The Value of Effective Pull Request Description* (MSR '26, `https://arxiv.org/abs/2602.14611`): *"purpose and code explanations are valued by developers for preserving the rationale and history of changes"*
- **[S40]** *Ask or Assume? Uncertainty-Aware Clarification-Seeking in Coding Agents* (EMNLP 2026, `https://arxiv.org/abs/2603.26233`): *"current agents are largely optimized for autonomous execution."*
- **[S41]** *ClarifyCodeBench* (`https://arxiv.org/abs/2607.00711`): *"Strong code generation performance does not inherently translate to effective requirement clarification"*
