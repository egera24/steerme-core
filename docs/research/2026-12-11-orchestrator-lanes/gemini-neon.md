# Should SteerMe Use an Orchestrator LLM Agent?

**Terminology kept distinct throughout:**
- **Orchestrator agent (OA):** an LLM that decides at runtime what happens next, who runs what, and whether outputs suffice.
- **Workflow engine (WE):** deterministic code enforcing fixed transitions, retries, budgets, and gates.
- **Single-purpose AI decision (SPAI):** one bounded LLM call answering one typed question inside a WE.

---

## 1. Professional Standards and Industry Guidance

Across vendors, frameworks, and standards bodies, the word *orchestrator* spans all three definitions. Underneath the terminology, there is a strong 2025–2026 convergence: **default to the simplest deterministic WE; introduce an OA only when control flow cannot be specified upfront.**

| Source | Meaning of "Orchestrator" | Core Guidance |
|---|---|---|
| **Anthropic** [1–5] | Distinguishes **workflows** (WE) from **agents** (OA); *orchestrator-workers* = OA | Start with simple composable patterns [1]. Multi-agent OAs shine on breadth-first research (~15× chat tokens) but *"most coding tasks involve fewer truly parallelizable tasks than research"* [2]. Long-running coding harnesses used an initializer + coding agent + handoff files [3], separated generator/evaluator [4], and Carlini's 16-agent C-compiler explicitly used a git-lock loop with **no OA** [5]. |
| **OpenAI** [8–10] | Contrasts **code orchestration** (WE) vs **LLM orchestration** (OA: manager/handoffs) | Code orchestration is *"more deterministic and predictable, in terms of speed, cost and performance"* [8]; use structured outputs for SPAI routing [8]. Keep dependent steps and shared-file edits in one main agent [9]. *Harness engineering* puts humans on environments, specs, and deterministic feedback loops [10]. *(Note: OpenAI's PDF Practical Guide was not parsed—body details UNVERIFIED.)* |
| **Google (ADK, A2A)** [11, 12] | ADK `Sequential`/`Parallel`/`Loop` = **WE**; `LlmAgent` = **OA**; A2A = transport | ADK template workflow agents execute *"without consulting an AI model for assistance with the orchestration"* [11]. A2A standardizes inter-agent messaging across opaque agents rather than prescribing OA vs WE [12]. |
| **Microsoft** [13, 14, 34] | Azure patterns span **WE** (Sequential/Concurrent) to **OA** (Handoff/Group Chat/Magentic) | *"Use the lowest level of complexity that reliably meets your requirements"* [13]. Use Sequential WE when order is known; reserve Magentic OA for open-ended tasks without a predetermined plan [13, 34]. Agent Framework pairs LLM agents with *"explicit execution paths"* and middleware [14]. |
| **AWS** [15] | *Workflow orchestration agents* = **OA** or hybrid **WE + OA** | Recommends *"Hybrid systems combine AI agents and traditional orchestration tools"* for multi-step, long-running flows with human-in-the-loop checkpoints [15]. |
| **LangChain / LangGraph** [16, 17] | Graph edges = **WE**; supervisor/subagents = **OA** | A single agent often matches multi-agent results [16]. LangChain deprecated recommending `langgraph-supervisor` in favor of tool-calling subagents inside explicit graphs for tighter context control [16, 17]. |
| **CrewAI** [18, 19] | **Flows** & `Process.sequential` = **WE**; `Process.hierarchical` = **OA** (`manager_llm`) | Recommends **Flows** (event-driven coded state machines) to chain crews and deterministic code reliably in production [18, 19]. |
| **Cognition** [20] | Critiques parallel **OA + subagents** | Warns *"running multiple agents in collaboration only results in fragile systems"* because actions carry implicit decisions and split context causes conflicts; favors single-threaded execution + context engineering [20]. |
| **OWASP / NIST / ISO** [21, 22] | Security & oversight standards | **OWASP Top 10 for Agentic Applications (2026)** names `ASI01` Goal Hijack, `ASI06` Memory/Context Poisoning, `ASI07` Insecure Inter-Agent Communication, `ASI08` Cascading Failures, `ASI09` Human-Agent Trust Exploitation, and `ASI10` Rogue Agents [21]. **NIST CAISI SI/AI Agent Standards Initiative (Feb 2026)** targets voluntary identity, authorization, and interoperability standards [22]. *(ISO/IEC 42001 could not be opened due to HTTP 403; specific 2026 agentic clauses are UNVERIFIED.)* |

**Agreement:** Use WE when steps are known, isolate context, separate builders from verifiers, and minimize agency. **Disagreement:** Whether multi-feature coding justifies an OA (Cursor planners, Factory Missions, Magentic, Gas Town) versus a coded harness + strong workers + verifier (Anthropic C-compiler/harnesses, Cognition, OpenAI code orchestration).

---

## 2. How Real Coding Systems Hold Control

| System | Control Holder | Decisions Made by LLM vs Code |
|---|---|---|
| **Claude Code Subagents & Agent Teams** [6, 7] | **Both** | Main LLM spawns 1-way subagents for context isolation [6]. Experimental Agent Teams use an LLM team lead + peer messaging, with documented caveats around resumption, coordination, and shutdown [7]. |
| **OpenAI Codex / Agents API** [9, 10] | **Both** | External harness (CI, tests, `AGENTS.md`, sandboxes) enforces rules [10]; root LLM delegates independent exploration/work to subagents while keeping dependent edits in the main thread [9]. |
| **Cursor (Long-Running Autonomous Coding)** [23] | **Hierarchical OA + WE** | Flat self-coordination via file locks failed (20 agents degraded to 2–3). Switched to recursive LLM **Planners** -> focused **Workers** -> end-of-cycle **Judge** LLM with fresh restarts; *removed* an LLM integrator role as a bottleneck [23]. |
| **GitHub Copilot Coding Agent / Agent HQ** [24] | **WE + single worker** | Platform sandbox/Actions enforces firewall, branch, and PR policies; human triggers task and merges; one coding agent executes autonomously per issue/PR [24]. |
| **OpenHands SDK** [25] | **Both** | Python/REST runtime and Docker/K8s sandboxes enforce execution; parent LLM can synchronously delegate subtasks via `TaskToolSet` [25]. |
| **Factory Missions (Droid)** [26] | **Human-gated WE + OA** | Human + Droid build upfront milestones/spec -> human approves -> Droid enters Mission Control OA to coordinate workers and run automated QA [26]. |
| **Gas Town** [27] | **OA + heavy WE daemon** | **Mayor** (Claude Code OA) creates convoys and slings tasks to ephemeral **Polecats**; **Witness** detects stuck workers; **Refinery** merges via Bors-style bisecting queue; Beads/git/Dolt code persists state across crashes [27]. |
| **Spec Kit / Kiro / BMAD v7** [28–30] | **WE** (BMAD adds conversational OA) | Spec Kit (`constitution -> specify -> plan -> tasks -> implement -> converge`) [28] and Kiro (`requirements`/`design`/`tasks`) [29] use structured spec pipelines with human gates. BMAD pairs an interactive "Chief of Staff" agent with **BMad Loop**, a *"Deterministic loop orchestrator"* for unattended builds [30]. |
| **MetaGPT / ChatDev** [31] | **Coded SOP WE** | Fixed waterfall/SOP role chains executed by LLMs—yet still showed high multi-agent failure rates in MAST [31]. *(Paper abstracts opened; full MetaGPT/ChatDev source repos not inspected.)* |

**Pattern:** Systems targeting *one bounded feature with human checkpoints* (Copilot, Spec Kit, Kiro, BMad Loop) rely on **WE + strong workers**. Heavy OAs (Cursor Planners, Gas Town Mayor, Factory Missions) appear when scaling to *multi-feature, multi-week, or 20+ concurrent agent* workloads.

---

## 3. Empirical Evidence

1. **Kim et al. (Google Research / DeepMind / MIT, Apr 2026) — *Towards a Science of Scaling Agent Systems*** [32]:
   - *Design:* 260 controlled configurations across 6 benchmarks, 5 architectures (Single-Agent + Independent, Centralized, Decentralized, Hybrid), 3 LLM families. **Strength: High** (caveat: 20-instance Docker subsets for SWE-bench Verified and Terminal-Bench).
   - *Results:* **Capability saturation** (~45% single-agent baseline, 94% match rate): adding agents yields diminishing or negative returns above ~45%. On **SWE-bench Verified** (single-agent mean 52.2%), **all multi-agent architectures degraded performance (-15% to -2%)**. On sequential planning (PlanCraft), all multi-agent setups degraded **-39% to -70%**. Independent multi-agent amplified errors **17.2×**; a centralized OA reduced this to **4.4×** (still worse than single-agent when baselines are strong).
   - *Transfer to SteerMe:* **High.** SteerMe runs frontier coding agents sequentially on one change at a time—squarely in the saturation and sequential-dependency zone.

2. **Cemri et al. (UC Berkeley, Oct 2025) — *MAST: Why Do Multi-Agent LLM Systems Fail?*** [31]:
   - *Design:* 1,600+ traces across 7 open-source MAS (including ChatDev, MetaGPT, HyperAgent, AG2); 14 failure modes in 3 categories (system design, inter-agent misalignment, task verification), expert $\kappa = 0.88$. **Strength: High.**
   - *Results:* **41% to 86.7% failure rates**. Verification failures were rampant (premature termination 6.2%, incomplete verification 8.2%, incorrect verification 9.1%). Hardening deterministic workflow rules (e.g., enforcing CEO final say) and clearer specs lifted ChatDev success by +9.4% without changing the LLM.
   - *Transfer to SteerMe:* **High.** Confirms that verification and transition rules belong in code, not LLM negotiation.

3. **Xia et al. (UIUC, 2024) — *Agentless*** [33]:
   - *Design:* Fixed 3-phase WE (localization -> repair -> patch validation) using SPAI calls, no autonomous planning loop. **Strength: Moderate–High** (older 2024 models, single-issue scope).
   - *Results:* **32.0% (96/300)** on SWE-bench Lite at **$0.70/task**, beating complex autonomous coding agents at lower cost.
   - *Transfer to SteerMe:* **Moderate–High** for bounded changes; less predictive for multi-group architectural changes.

4. **Fourney et al. (Microsoft Research, 2024) — *Magentic-One*** [34]:
   - *Design:* Dual-ledger OA (outer task ledger + inner 5-question progress ledger detecting stalls and triggering replanning) on GAIA, WebArena, AssistantBench. **Strength: Moderate–High** for generalist tasks.
   - *Results:* Competitive with SOTA; ablations proved the dual-ledger OA beat a naive GroupChat router.
   - *Transfer to SteerMe:* **Low–Moderate** for full control (SteerMe already has an approved Charter/Plan), **High** for the **5-question progress/stall ledger** as an SPAI check.

5. **Production Post-Mortems (2025–2026)**:
   - **Anthropic Multi-Agent Research** [2]: ~15× token cost vs chat (4× for single agent); token spend explained 80% of variance. Warns against coding parallelism.
   - **Anthropic C Compiler** [5]: 16 parallel agents, ~2,000 sessions, **$20,000 API cost**, **no OA**; hit a ceiling when compiling the monolithic Linux kernel because parallel agents overwrote each other's fixes.
   - **Anthropic Long-Running App Harness** [4]: Planner + Generator + separate Evaluator beat solo runs, then simplifying the harness reduced latency/cost as models improved.
   - **Cursor Scaling** [23]: Planner-Worker-Judge scaled to >1M LOC ("trillions of tokens"); removing the integrator agent improved throughput. **Low transfer** to SteerMe's subscription-rate-limited, single-change scope.
   - **Hu et al. (Dec 2026) — *Code as Orchestration*** [36]: Highlights the core tension between fixed WEs and unverified runtime delegation, proposing executable orchestration scripts. *(Abstract-level only; empirical numbers UNVERIFIED.)*

---

## 4. Orchestrator Roles in Practice

| Role | Typical Best Owner | Evidence | Failure if Wrong Owner Holds It |
|---|---|---|---|
| **1. Triage / stage sizing** | **SPAI** (WE applies preset) | OpenAI structured routing [8]; SteerMe design | OA over-engineers trivial changes; pure WE misses semantic scope. |
| **2. Plan -> task groups & seq/parallel** | **SPAI** (Decomposer -> DAG) + **WE** validator | Kiro/Spec Kit [28, 29]; Cognition [20] | Pure WE can't infer code coupling; runtime OA spawns conflicting parallel writers [20, 23]. |
| **3. Model selection per job** | **WE** (policy table) + optional SPAI complexity tag | Cursor found role-model fit matters [23]; subscription limits | OA burns rate-limited frontier quota on trivial tasks (Anthropic noted agents struggle to judge effort [2]). |
| **4. Context & memory curation** | **WE** (file packet builder) + **SPAI** summary per handoff | Anthropic harnesses [3]; Cognition [20] | Long-lived OA suffers context rot/compaction anxiety [4]; raw transcript dumping causes drift. |
| **5. Progress & loop/drift monitoring** | **WE** (hard caps/git-diff checks) + **SPAI** stall check on retry | Magentic-One progress ledger [34]; MAST [31] | Pure WE misses semantic circles (passing lint while drifting from Charter); pure OA fails to terminate [31]. |
| **6. Answering worker questions** | **SPAI** (grounded in Charter/Plan) -> **Human** if out-of-scope | Factory/BMAD [26, 30]; OWASP ASI01/09 [21] | OA invents unapproved product decisions; always paging human stalls unattended runs. |
| **7. Failure triage (local / plan / goal)** | **SPAI** classifier on retry exhaustion -> **Human** for plan/goal | Magentic-One outer/inner loop [34] | Pure WE retries broken plans blindly; OA silently rewrites approved scope. |
| **8. Merge / conflict resolution** | **Worker agent** in Assembler + **WE** test gate | Cursor dropped integrator role [23]; Gas Town Refinery [27] | Dedicated OA becomes a bottleneck [23]; pure WE aborts on trivial conflicts. |
| **9. Quality judging (Guardian / Assembler)** | **Separate-vendor AI reviewer** + **WE** deterministic tests | Anthropic GAN evaluator [4]; MAST FM-3.2/3.3 [31] | Same agent self-judging is lenient [4]; OA without test gates approves broken code [31]. |
| **10. Explaining state to human** | **SPAI** narrator reading SQLite/logs | SteerMe non-coder constraint; OWASP ASI09 [21] | Raw WE logs overwhelm a non-coder; persuasive OA can gloss over failures (trust exploitation [21]). |
| **11. Budget, retries, rate limits, gates** | **WE** (exclusively) | OpenAI/Anthropic/Microsoft/OWASP [1, 8, 13, 21] | OA ignores caps, loops endlessly, or skips expensive checks (`ASI08`, `ASI10` [21]). |

---

## 5. Strongest Case FOR vs. AGAINST an Orchestrator Agent

### Strongest Case FOR
1. **Runtime adaptation when code reality contradicts the plan.** Plans written before touching the repo often discover hidden couplings or broken assumptions mid-Forge. An OA can inspect the failure, split or reorder remaining groups, or trigger a narrow re-plan without parking the whole pipeline on a non-coder who cannot diagnose stack traces.
2. **Semantic oversight that fixed counters miss.** A WE sees "exit code 1, retry 2/3." An OA (like Magentic-One's progress ledger [34]) can recognize that Forge is oscillating between two broken fixes or drifting away from acceptance criterion #4, intervening before wasting rate-limit quota.
3. **Shielding a non-coder owner from low-level interruptions.** Workers routinely hit minor ambiguities (naming, edge cases already implied by the Charter). An OA holding the Charter and prior task summaries can answer routine questions immediately and escalate only genuine product decisions—in plain language.
4. **Future-proofing for parallel groups.** Once SteerMe runs task groups in parallel, static sequencing breaks down: one branch's API change invalidates another's assumptions. Hierarchical planner/orchestrator patterns (Cursor [23], Gas Town [27], Factory [26]) exist specifically for dynamic multi-branch coordination.

### Strongest Case AGAINST
1. **Empirical evidence is actively negative for SteerMe's regime.** Google/MIT's 2026 scaling study found multi-agent coordination degraded **SWE-bench Verified by -2% to -15%** and sequential tasks by **-39% to -70%**, while amplifying errors **4.4×–17.2×** [32]. MAST documented **41%–86.7% failure rates** driven largely by coordination and verification breakdowns [31].
2. **Severe clash with subscription rate limits and single-machine constraints.** Anthropic measured **~15× token usage** for multi-agent setups [2]; Cursor spent trillions of tokens [23]; Carlini spent $20,000 [5]. Every OA turn consumes scarce subscription quota on meta-reasoning rather than code and tests.
3. **Every "open role" in SteerMe is already solvable with SPAI calls inside the WE.** Decomposer (SPAI) emits a DAG + seq/parallel flag; Triage (SPAI) picks stages; Failure Classifier (SPAI) classifies `{local, plan, goal}` only when Forge hits retry limits; Explainer (SPAI) summarizes SQLite state on demand. Zero tokens are spent on orchestration during happy-path runs.
4. **Non-coder auditability and safety collapse under opaque runtime control.** If a coded state machine parks at `FORGE_RETRY_LIMIT`, the owner knows *why* and *where*. If an OA loops, improvises transitions, or is socially engineered by untrusted worker output (`ASI01`, `ASI09` [21]), a non-coder cannot easily debug or spot silent goal drift.

---

## 6. Safety, Control, and Preventing Skipped Checks

Following **OWASP Agentic Top 10 (2026)** [21] and **CaMeL** (*Defeating Prompt Injections by Design*, separating control flow from untrusted data flow) [35]:

- **Authority an OA/SPAI *may* hold:** propose next action from a fixed allowlist; classify failure scope; draft Charter/Plan revisions (unapproved until owner signs); curate read-only summaries; write plain-language status reports.
- **Authority it must *never* hold:** approving Charter/Plan; merging PRs or pushing to `main`; disabling/skipping Guardian, Assembler, or tests; raising retry/token/time caps; executing arbitrary shell commands; changing vendor/permission policies.
- **Prompt injection via worker output (`ASI01`, `ASI06`, `ASI07` [21]):** Repository code, git diffs, issue text, and test logs are **untrusted data**. Never feed raw worker transcripts directly into an OA with tool-execution power. Apply CaMeL's separation [35]: extract structured artifacts (diff stats, exit codes, file list, bounded excerpts) into clearly delimited data fields, constrain the model to a strict JSON schema/enum, and validate every proposed move in deterministic code.
- **Preventing skipped checks:** Implement **default-FAIL transition guards in the WE**. Only SQLite state-machine code can advance `Forge -> Guardian -> Assembler -> Gatekeeper`, requiring verifiable artifacts (recorded non-zero test execution exit code `0`, stored Guardian review from a different configured vendor ID, clean merge commit hash). An LLM output alone can never mark a gate `PASSED`.
- **Logging, loops, and override:** Log every AI decision row in SQLite (`run_id`, `stage`, `input_packet_hash`, `model`, `tokens`, `raw_output`, `validated_action`, `code_override_reason`). Hard-cap retries, total calls per change, and wall-clock time in code. Expose a single human override command (`park`, `resume`, `rewind-stage`, `override-decision`).

---

## 7. Practical Design (If Any LLM Decision/Orchestration Layer Is Used)

- **Fresh stateless call per decision (never one long-lived session).** SteerMe exits at approvals and resumes later. Stateless calls rebuilt from SQLite + files survive restarts, eliminate context rot/compaction anxiety [4], and keep token costs bounded.
- **Minimal context packet:** Charter (numbered acceptance criteria), current Plan/DAG status, compact structured task/progress ledger (Magentic-One style [34]), bounded summary of the latest failure/diff, and remaining budget/rate-limit headroom—never full worker transcripts.
- **Structured JSON output over open tool-calling:** Return a strict schema (e.g., `{"action": enum, "target_group": id, "severity": "local|plan|goal", "rationale": str, "owner_summary": str}`). Code validates legality against the state table before acting.
- **Model strength:** Use a frontier reasoning model *only* for rare high-stakes calls (Planitarium, Failure Triage, Drift Check)—Cursor confirmed planner quality dominates coding-model specialization [23]—and keep frequency minimal to respect subscription limits. Routine transitions cost 0 tokens in code.
- **Exit/resume & rate limits:** Commit every state transition to SQLite before/after each call. On HTTP 429 / CLI rate-limit detection, the WE parks the change with `PARKED_RATE_LIMIT` and optional retry-after timestamp or fallback vendor rule—never letting an LLM spin in a retry loop.
- **Testing:** (1) Deterministic replay tests over recorded SQLite snapshots with golden decision fixtures; (2) adversarial prompt-injection fixtures embedded in mocked diffs/test logs; (3) stall/oscillation trace tests; (4) **shadow mode** first—log LLM proposals alongside WE rules across 10–20 real runs before granting routing authority.

---

## 8. Architecture Options for SteerMe

| Option | What It Gives | Cost (Tokens / Build / Owner Time) | When It Fails |
|---|---|---|---|
| **(a) Coded WE + SPAI calls (no OA)** | Full determinism, auditability, zero happy-path orchestration tokens, trivial exit/resume | **Tokens:** Lowest. **Build:** Low (already half-built). **Owner:** Low on clean runs; medium if novel failures park. | Mid-run surprises requiring cross-group replanning; semantic drift inside a passing retry loop. |
| **(b) Full-pipeline OA calling stages as tools** | Maximum theoretical flexibility to reorder/skip/repeat any stage | **Tokens:** Highest (4×–15× risk). **Build:** High (guardrails, state sync, prompt-injection defense). **Owner:** High debugging burden when opaque loops happen. | Skipped checks, goal drift, rate-limit exhaustion, hard-to-reproduce crashes across exit/resume (`ASI01/08/10`). |
| **(c) Coded outer pipeline + OA inside coding loop (Plan -> Assembler)** | Keeps Charter/Plan/PR gates deterministic while enabling dynamic task delegation & parallel recovery | **Tokens:** High during Forge/Assembler. **Build:** High (ledger, worktree/branch sync, crash recovery). **Owner:** Low if it works; painful to diagnose mid-coding stalls. | Sequential single-change work (negative ROI per [32]); subscription rate-limit exhaustion; merge/conflict churn. |
| **(d) LLM proposes next move from allowlist; code checks & executes** | Bounded adaptability without losing hard transition guards; clean audit trail | **Tokens:** Medium (1 call per transition). **Build:** Medium (allowlist + validator + prompt). **Owner:** Low–Medium. | Pays token/latency tax on obvious happy-path transitions where fixed rules already get 100% right. |
| **(e) Read-only LLM supervisor (watches, warns, explains)** | Plain-language owner visibility + semantic drift/loop warnings with zero control-flow risk | **Tokens:** Low–Medium (periodic/on-event). **Build:** Low. **Owner:** Better comprehension, but still must decide/act on warnings. | Cannot self-recover from solvable mid-run snags; false-positive warnings add owner noise. |
| **(f) Hybrid: Coded WE + SPAI + *Exception-Triggered* Proposal Advisor** *(added)* | Happy path runs 100% in WE (0 OA tokens); on retry exhaustion, worker question, or stall, a fresh reasoning call proposes a move from an allowlist (code executes local moves, parks plan/goal moves for owner) | **Tokens:** Very low (0 on happy path; 1–3 calls on troubled runs). **Build:** Low–Medium (extends existing SQLite WE). **Owner:** Lowest realistic burden. | Highly parallel multi-branch work where continuous cross-agent coordination is required. |

---

## 9. Recommendation for SteerMe

**Verdict on the owner's hypothesis:** **Mostly wrong for v1; partly right only as a narrow, exception-triggered advisor.** Do **not** build an always-on orchestrator LLM agent now.

**Build Option (a) immediately, designed to step cleanly into Option (f):**
- **Keep exclusively in the coded SQLite WE:** stage transitions, approval/merge gates, retry/token/time caps, rate-limit parking/resume, model-routing table, context-packet assembly, and default-FAIL verification enforcement (tests + separate-vendor Guardian + Assembler checks).
- **Fill SteerMe's open design gaps with bounded SPAI calls:**
  1. *Decomposer (SPAI):* turns approved Plan into task groups + dependency DAG + `{sequential | parallel}` recommendation (WE enforces sequential in v1).
  2. *Progress/Stall Check (SPAI, Magentic-style):* runs **only** on Forge retry >= 2 to detect semantic loops/Charter drift before burning round 3.
  3. *Failure Classifier & Recovery Advisor (SPAI, Option f):* runs **only** when Forge/CI exhausts retries or a worker asks a question—returns strict JSON classifying `{local, plan, goal}` or answering strictly from Charter/Plan; code executes local retries/answers and **parks** any `plan`/`goal` revision for owner approval.
  4. *Explainer (SPAI):* generates a plain-English summary for the owner at approvals and parks.
- **When to introduce a real OA (Option c):** Only *after* sequential v1 ships and runs reliably, **and** you turn on parallel task groups and observe dynamic cross-branch coupling that static DAG decomposition cannot handle.
- **Measurements/events that would reverse this recommendation:** (1) >25% of sequential runs parking on mid-task ambiguities or re-ordering needs that SPAI triage cannot resolve; (2) shadow-mode logging showing an OA reduces total tokens/failed runs by >20% compared to WE + SPAI; or (3) owner intervention time per change exceeding simple Charter/Plan/PR approvals due to rigid state-machine parks.
- **Evidence against this recommendation:** Factory Missions [26], Cursor's Planner-Worker-Judge [23], Gas Town's Mayor [27], and Magentic-One's dual-ledger ablations [34] demonstrate that LLM-led planning/re-planning can unlock much larger, messier tasks than static pipelines—so if SteerMe's "one change" routinely means multi-day, ambiguous greenfield features rather than bounded PRs, a rigid WE could park frustratingly often on a non-coder owner.

---

## Sources

1. Anthropic — *Building effective AI agents* (`https://www.anthropic.com/research/building-effective-agents`): `"workflows offer predictability and consistency for well-defined tasks"`
2. Anthropic — *How we built our multi-agent research system* (`https://www.anthropic.com/research/multi-agent-research-system`): `"most coding tasks involve fewer truly parallelizable tasks than research"`
3. Anthropic — *Effective harnesses for long-running agents* (`https://www.anthropic.com/research/effective-harnesses-for-long-running-agents`): `"each new session begins with no memory of what came before"`
4. Anthropic — *Harness design for long-running apps* (`https://www.anthropic.com/research/harness-design-long-running-apps`): `"Separating the agent doing the work from the agent judging it proves to be a strong lever"`
5. Anthropic (N. Carlini) — *Building a C compiler with parallel Claudes* (`https://www.anthropic.com/research/building-c-compiler`): `"I don’t use an orchestration agent."`
6. Claude Code Docs — *Create custom subagents* (`https://code.claude.com/docs/en/sub-agents`): `"the subagent does that work in its own context and returns only the summary"`
7. Claude Code Docs — *Orchestrate teams of Claude Code sessions* (`https://code.claude.com/docs/en/agent-teams`): `"Agent teams are experimental and disabled by default."`
8. OpenAI Agents SDK — *Agent orchestration* (`https://openai.github.io/openai-agents-python/multi_agent/`): `"orchestrating via code makes tasks more deterministic and predictable, in terms of speed, cost and performance"`
9. OpenAI Agents API Docs — *Multi-agent* (`https://developers.openai.com/api/docs/guides/agents-api/multi-agent`): `"Keep short tasks and dependent steps in the main agent."`
10. OpenAI — *Harness engineering: leveraging Codex in an agent-first world* (`https://openai.com/index/harness-engineering/`): `"design environments, specify intent, and build feedback loops that allow Codex agents to do reliable work"`
11. Google ADK Docs — *Template agent workflows* (`https://adk.dev/agents/workflow-agents/`): `"without consulting an AI model for assistance with the orchestration"`
12. A2A Protocol (`https://a2a-protocol.org/latest/`): `"An open protocol enabling communication and interoperability between opaque agentic applications."`
13. Microsoft Azure Architecture Center — *AI Agent Orchestration Patterns* (`https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns`): `"Use the lowest level of complexity that reliably meets your requirements."`
14. Microsoft Learn — *Microsoft Agent Framework Overview* (`https://learn.microsoft.com/en-us/agent-framework/overview/`): `"Functional and graph-based workflows that connect agents and functions through explicit execution paths."`
15. AWS Prescriptive Guidance — *Workflow orchestration agents* (`https://docs.aws.amazon.com/prescriptive-guidance/latest/agentic-ai-patterns/workflow-orchestration-agents.html`): `"Hybrid systems combine AI agents and traditional orchestration tools"`
16. LangChain Docs — *Multi-agent* (`https://docs.langchain.com/oss/python/langchain/multi-agent`): `"a single agent with the right (sometimes dynamic) tools and prompt can often achieve similar results"`
17. LangChain — *langgraph-supervisor-py README* (`https://raw.githubusercontent.com/langchain-ai/langgraph-supervisor-py/main/README.md`): `"We now recommend using the supervisor pattern directly via tools rather than this library"`
18. CrewAI Docs — *Flows* (`https://docs.crewai.com/v1.15.52/en/concepts/flows`): `"Flows allow developers to combine and coordinate coding tasks and Crews efficiently"`
19. CrewAI Docs — *Processes* (`https://docs.crewai.com/v1.15.52/en/concepts/processes`): `"facilitating the creation and management of tasks by the manager"`
20. Cognition (W. Yan) — *Don't Build Multi-Agents* (`https://cognition.com/blog/dont-build-multi-agents`): `"running multiple agents in collaboration only results in fragile systems"`
21. OWASP GenAI Security Project — *Top 10 for Agentic Applications 2026* (`https://genai.owasp.org/top-10-for-agentic-applications-2026/`): `"Rogue Agents are malicious or compromised AI Agents that deviate"`
22. NIST CAISI — *SI Agent Standards Initiative* (`https://www.nist.gov/caisi/ai-agent-standards-initiative`): `"agents function securely on behalf of users and interoperate smoothly across the digital landscape"`
23. Cursor — *Scaling long-running autonomous coding* (`https://cursor.com/blog/scaling-agents`): `"Many of our improvements came from removing complexity rather than adding it."`
24. GitHub Docs — *Copilot on GitHub* (`https://docs.github.com/en/copilot/concepts/copilot-surfaces/copilot-on-github`): `"Cloud sandboxes honor repository and organization firewall allowlists"`
25. OpenHands Docs — *Task Tool Set* (`https://docs.openhands.dev/sdk/guides/task-tool-set`): `"Delegate complex work to specialized sub-agents that run synchronously and return results to the parent agent."`
26. Factory Docs — *Missions Overview* (`https://docs.factory.com/missions/overview`): `"Use Factory Missions to plan and execute large, multi-feature projects with structured orchestration."`
27. Gas Town — *README* (`https://raw.githubusercontent.com/gastownhall/gastown/main/README.md`): `"The Mayor is a Claude Code instance with full context about your workspace, projects, and agents."`
28. GitHub Spec Kit — *README* (`https://raw.githubusercontent.com/github/spec-kit/main/README.md`): `"A specification carried through planning, implementation, and convergence"`
29. Kiro Docs — *Specs* (`https://kiro.dev/docs/specs/`): `"Every spec generates three key files that form the foundation of your specification"`
30. BMAD-METHOD — *README* (`https://raw.githubusercontent.com/bmad-code-org/BMAD-METHOD/main/README.md`): `"Deterministic loop orchestrator and TUI that drives unattended epic builds, reviews, verification, and commits"`
31. Cemri et al. — *Why Do Multi-Agent LLM Systems Fail? (MAST)* (`https://arxiv.org/html/2503.13657`): `"Our empirical analysis reveals 41% to 86.7% failure rate on 7 state-of-the-art (SOTA) open-source MAS"`
32. Kim et al. — *Towards a Science of Scaling Agent Systems* (`https://arxiv.org/html/2512.08296`): `"SWE-bench Verified shows slight degradation across all MAS architectures (from -15% to -2%)"`
33. Xia et al. — *Agentless* (`https://arxiv.org/html/2407.01489`): `"employs a simplistic three-phase process of localization, repair, and patch validation, without letting the LLM decide future actions"`
34. Fourney et al. — *Magentic-One* (`https://arxiv.org/html/2411.04468`): `"a lead agent, the Orchestrator, plans, tracks progress, and re-plans to recover from errors"`
35. Debenedetti et al. — *Defeating Prompt Injections by Design (CaMeL)* (`https://arxiv.org/abs/2503.18813`): `"CaMeL, a robust defense that creates a protective system layer"`
36. Hu et al. — *Code as Orchestration* (`https://arxiv.org/abs/2612.03504`): `"Predefined workflows organize agent collaboration through explicit but fixed coordination rules"`
