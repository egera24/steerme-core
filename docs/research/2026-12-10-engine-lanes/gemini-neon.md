# Orchestration & Durable State for a Local-First Headless Coding-Agent Pipeline

*Research report — December 2026. All claims below are verified against primary sources opened directly; unconfirmed details are marked **UNVERIFIED**.*

---

## 1. What Comparable Systems Use for Orchestration and State

Across AI coding pipelines, there is a sharp split between **the inner coding-agent loop** (almost universally hand-written) and **outer multi-step/long-running workflow orchestration** (either thin host-native loops, CI runners, or durable-execution engines when running in distributed cloud infrastructure):

- **Hand-written loops (dominant among open-source coding agents):**
  - **mini-SWE-agent (v2):** A minimalist Python `while True` loop in `DefaultAgent.run()` calling `self.step()` with step, cost, and wall-time caps, saving trajectory JSON to disk [S5]. Full **SWE-agent** uses the same `AbstractAgent.step()/run()` architecture with config-driven retry wrappers.
  - **Aider:** A hand-written synchronous loop in `Coder.run()` (`get_input()` → `run_one()`), using git commits and the local working tree as its state machine [S6].
  - **OpenHands (Software Agent SDK V1):** Rebuilt its architecture around a custom event-sourced Python SDK owning `agents, tools, conversations, workspaces, events`, and a REST/WebSocket Agent Server rather than adopting LangGraph or Temporal; its technical report notes V1 cut system-attributable failures with negligible event-sourcing overhead [S3][S4].
  - **Claude Agent SDK & OpenAI Agents SDK:** Both ship lightweight native loops (`query()` async iterator wrapping Claude Code CLI [S11]; lightweight multi-agent handoff runner [S12]) with no built-in durable workflow engine.
- **Framework-backed or platform-backed orchestration:**
  - **LangChain Deep Agents (`deepagents` v0.7.49):** Built directly on `langgraph>=1.3.2`, `langchain`, and `langchain-core` to provide a batteries-included harness with subagent delegation and filesystem middleware [S10].
  - **GitHub Copilot coding agent:** Uses platform infrastructure—executing tasks inside cloud sandboxes or **GitHub Actions runners**—with pull requests and GitHub UI handling approvals and state [S9].
  - **Production durability for SDK users:** Temporal maintains dedicated Python packages (`temporalio-openai-agents` [S14] and pre-release `temporalio-claude-agent-sdk` [S13]) so cloud teams can wrap agent turns in Temporal Activities that survive worker restarts.
- **Closed-source / pivoted systems:**
  - **Devin (Cognition):** Internal orchestrator is **UNVERIFIED** (proprietary). Publicly, Cognition advocates continuous single-threaded context over fragmented multi-agent graphs ("Share context, and share full agent traces") [S2].
  - **Factory:** Public CLI docs describe interactive/headless execution (`droid exec`), approvals, and structured "Missions" [S8]; internal orchestration mechanics are **UNVERIFIED**.
  - **Sweep:** Repository `sweepai/sweep` now redirects to a JetBrains plugin [S7]; legacy GitHub-bot orchestration details are **UNVERIFIED**.

**Where they agree and differ:** Anthropic's engineering guidance captures the consensus: start with simple, composable code patterns because frameworks often add opaque abstraction layers [S1]. Systems stay hand-written when state maps cleanly to git/files/a local DB and a single process runs the loop; they adopt Temporal or platform runners when orchestrating fleets of remote workers that crash or scale across machines [S13][S30].

---

## 2. LangGraph as a Library Only (Late 2026)

**Release & API stability:** LangGraph reached v1 stability and is at **`langgraph` 1.3.2** (MIT, 55 PyPI releases in 2026 as of 2026-12-10) [S15][S22][S38]. Core graph APIs (`StateGraph`, nodes, edges) were declared stable in v1 [S22], though minor releases remain frequent.

**Dependency footprint:** Yes, `langgraph` still pulls `langchain-core>=1.4.7,<2`, plus `langgraph-checkpoint`, `langgraph-prebuilt`, `langgraph-sdk`, `pydantic`, and `xxhash` [S15]. Adding SQLite persistence (`langgraph-checkpoint-sqlite` 3.2.0) pulls `aiosqlite`, `meteorjson`, and **`sqlite-vec>=0.1.6`** (a native C extension loaded via `enable_load_extension` in `SqliteStore`) [S16][S39]. Going from 1 dependency (PyYAML) to this tree is a major footprint jump.

**Checkpointing granularity, interrupts, and crash/resume behavior:**
- Checkpoints persist only at **super-step (node) boundaries**, never mid-function [S19].
- Cross-process pause/resume works by invoking with a persisted `thread_id`, halting on `interrupt()`, exiting the process, and later re-invoking with `Command(resume=...)` [S18].
- **What re-runs:** Resuming an `interrupt()` **re-executes the entire node from line 1**; official docs warn that any side effect before `interrupt()` runs again unless idempotent or placed in a separate node [S18]. Likewise, if the runner crashes 20 minutes into a 45-minute subprocess call, no mid-node checkpoint exists—the entire node restarts from scratch [S19]. LangGraph's docs explicitly advise putting external approval/job submission in separate nodes and re-reading external state on resume [S18].

**State serialisation & schema changes for paused runs:** Checkpoints store serialized BLOBs (`JsonPlusSerializer`, msgpack/JSON) in LangGraph's `checkpoints` and `writes` tables [S17]. Unlike version-pinned workflow engines, LangGraph applies the latest graph immediately to paused threads [S20]: adding/removing state keys is tolerated, but **renaming a key drops saved values**, incompatible type changes break deserialization, and **renaming or removing a node where a thread is paused causes resume failure** [S21].

**`SqliteSaver` on Windows:** Inspection of `langgraph/checkpoint/sqlite/__init__.py` shows `SqliteSaver` is explicitly documented as *"meant for lightweight, synchronous use cases (demos and small projects) and does not scale to multiple threads"* [S17]. Its `setup()` enables `PRAGMA journal_mode=WAL` but sets **no `PRAGMA busy_timeout`** (leaving Python's 5s default), and `from_conn_string()` uses an in-process `threading.Lock()`—which does not coordinate multiple concurrent runner OS processes [S17]. Field failure rates of `SqliteSaver`/`sqlite-vec` specifically on Windows 11 are **UNVERIFIED**, though native DLL loading (`sqlite-vec`) and default 5s SQLite lock timeouts under multi-process access are concrete risks verified in code.

**Security advisories in checkpointing:** Three CVEs affected LangGraph checkpointing in 2025–2026:
- **CVE-2025-64439** (Nov 2025): RCE in `JsonPlusSerializer` JSON fallback mode (`langgraph-checkpoint-sqlite <= 2.1.2`) [S23].
- **CVE-2025-67644** (Dec 2025): SQL injection via metadata filter keys in `langgraph-checkpoint-sqlite <= 3.0.0` [S25].
- **CVE-2026-48775** (Jun 2026): Unsafe JSON deserialization reconstructing arbitrary Python objects in `<= 4.1.0` [S24].

Even for a single-user local tool (where attacker write access to SQLite is unlikely unless an agent tampers with the DB file), recurring serializer CVEs highlight the complexity cost of arbitrary Python object deserialization vs plain SQL columns.

**Fit for long subprocess steps:** Poor-to-mediocre. LangGraph's value—token streaming, message reducers, fine-grained ReAct tool loops, subgraphs—targets in-process LLM calls. For 10–45 minute external subprocesses that commit files to git, LangGraph adds no mid-subprocess durability, duplicates SQLite state as opaque BLOBs, and forces workarounds around node re-execution.

---

## 3. Alternatives Comparison

| Option | Latest (Dec 2026) & Activity | License | Direct Deps | Local-First / No Server? | Fit for Long Subprocesses + Later CLI Approval + SQLite/Windows |
|---|---|---|---|---|---|
| **LangGraph** (`langgraph` + `checkpoint-sqlite`) | `1.3.2` (55 rels in 2026) [S38] | MIT [S15] | 6 + 4 (`langchain-core`, `sqlite-vec`) [S15][S16] | Yes (library) | Node-boundary resume; re-runs node on `interrupt()`; `SqliteSaver` warns "demos and small projects" [S17][S18]. |
| **DBOS Transact** (`dbos`) | `3.7.0` / `3.8a` (276 rels in 2026) [S38] | MIT (core); Enterprise for suspend [S26][S27] | 7 (`sqlalchemy`, `psycopg[binary]`, `croniter`, etc.) [S26] | Partial (library, but expects live process) | SQLite supported with `busy_timeout=30000` [S29], though Postgres recommended for prod [S28]. **Critical catch:** `DBOS.recv(suspend=True)` (freeing memory/process while waiting) requires **DBOS Enterprise Extensions**; OSS waiting workflows stay in memory [S27]. |
| **Temporal** (`temporalio`) | `1.38.0` (24 rels in 2026) [S38] | MIT [S38] | 4 (`protobuf`, `nexus-rpc`, etc.) + CLI binary | **No** (requires server + worker) | Gold standard for durable execution, heartbeats, Signals, and replay [S30][S31]; local SQLite via `temporal server start-dev --db-filename` [S31]. Violates "no server process" constraint and adds heavy determinism/versioning rules. |
| **Prefect** (`prefect`) | `3.9.7` (266 rels in 2026) [S38] | Apache-2.0 [S38] | 58 (huge tree) [S38] | **No** (for cross-process resume) | `pause_flow_run` blocks in-process; `suspend_flow_run` (process exit) requires a Prefect server, deployment, and `persist_result` [S32]. Violates no-server constraint; already prototyped and rejected here. |
| **Apache Burr (incubating)** (`apache-burr`) | `0.43.0` (2 rels in 2026) [S38] | Apache-2.0 [S33] | **0** (`dependencies = []`) [S33] | Yes (library) | Clean explicit state machine with `halt_before`/`halt_after` (exits cleanly at approvals), `SQLitePersister` [S34], Graphviz diagram export [S40]. Low release cadence; still adds a second state table (`burr_state`) and leaves WAL/locking to caller. |
| **LlamaIndex Workflows** (`llama-index-workflows`) | `2.26.1` (35 rels in 2026) [S38] | MIT [S38] | 3 (`pydantic`, instrumentation, typing-ext) [S38] | Yes (library) | Async-first event-driven steps; HITL via `InputRequiredEvent`/`HumanResponseEvent` and `Context.to_dict()/from_dict()` JSON snapshots [S35][S41]. No built-in SQLite store (you save JSON yourself); async event wiring adds indirection for sync subprocesses. |
| **Apache Hamilton** (`apache-hamilton`) | `1.90.0` (2 rels in 2026) [S38] | Apache-2.0 [S38] | 4 (`numpy`, `pandas`, etc.) [S38] | Yes (library) | **Disqualified:** strictly acyclic dataflow DAGs [S36] (`topologically_sort_nodes`); cannot express cyclic loops (Forge 3-round loop, Guardian/Gatekeeper fix rounds). |
| **Plain hand-written state machine** | N/A (in-house) | Yours | **0** | Yes | Explicit stage/transition table + ~250–350 lines of Python directly on existing SQLite WAL tables. Native cross-process resume, parking, and per-group status rows. |
| **Plain functions in sequence** | N/A (in-house) | Yours | **0** | Yes | Simplest for pure linear flow, but degrades into ad-hoc `if/elif` spaghetti once conditional skips, 3 bounded loops, parking, resume-from-any-stage, and parallel task groups arrive. |

---

## 4. Evidence on Build vs. Adopt for a Small, Single-Owner Tool

Primary sources point to a clear bifurcation rather than an ideological rule:

- **The "framework tax" case:** Anthropic reports that the most successful agent implementations used simple, composable code rather than complex frameworks, warning that frameworks *"often create extra layers of abstraction that can obscure the underlying prompts and responses"* and encourage unnecessary complexity [S1]. Third-party postmortems specifically documenting migrations off LangGraph exist in community blogs, though individual blog posts could not be directly opened here and are marked **UNVERIFIED**.
- **The "outgrowing hand-rolled orchestration" case:** Temporal and DBOS document the real failure mode of naive custom orchestration: once a multi-step distributed system adds retries, timers, partial failures, and multi-worker recovery, hand-rolled queues + status columns turn into an undocumented, buggy workflow engine [S30][S42].
- **What is genuinely hard vs. easy to build yourself:**
  - **Easy (~250 lines):** Ordered 13-stage progression; optional stage skips; bounded retry loops (Forge ≤3, Guardian 1, Gatekeeper ≤2); parking on cap hit; stopping cleanly at approval gates and resuming from a DB column after process exit; logging each agent call row.
  - **Moderately hard (~150 lines):** Parallel fan-out/join of 2 Forge task groups (running 2 worktrees concurrently, tracking per-group status in SQLite, parking cleanly if one group hits its cap while the other finishes, and resuming only incomplete groups).
  - **Genuinely hard (only needed for distributed cloud systems):** Mid-function deterministic replay, cross-machine worker leasing/heartbeats, saga compensation across non-idempotent remote APIs, and live hot-patching of thousands of concurrent in-flight executions.

Crucially, **this runner's past 20,000-line failure was not caused by writing a state machine**—it was caused by building an event-sourced database, policy engine, and approvals service. A table-driven state machine over existing CRUD tables avoids both traps.

---

## 5. Fit With Fixed Constraints

| Constraint | Framework Impact (LangGraph / DBOS / Burr) | Hand-Written Table State Machine |
|---|---|---|
| **Single local SQLite WAL DB (system of record, numbered migrations)** | **Dual source of truth:** LangGraph writes opaque msgpack BLOBs to `checkpoints`/`writes` [S17]; DBOS runs its own `dbos_migrations` tables [S29]; Burr writes JSON to `burr_state` [S34]. Either you duplicate state (sync bugs) or lose SQL queryability. | Single source of truth: `changes.stage`, `changes.status`, `groups.stage`, `groups.attempt` live in your migrated schema; inspectable with any SQLite viewer. |
| **Per-change OS file lock + multiple concurrent runners** | `SqliteSaver` uses an in-process `threading.Lock()` and no `busy_timeout` [S17]; sharing one DB across processes risks `database is locked` unless wrapped carefully. | Existing per-change OS lock serializes each change; short SQLite WAL transactions with `PRAGMA busy_timeout` handle multi-runner writes cleanly. |
| **Stage artifacts committed to git** | Frameworks cannot roll back or replay git commits or worktree edits automatically; crash recovery still depends on git cleanliness/idempotency at stage start. | Stage engine checks worktree/commit preconditions before running a stage and advances state only after commit + call log succeed. |
| **Approvals via separate CLI command (`steer approve LAB-12`) hours/days later** | LangGraph requires re-invoking the graph with `Command(resume=...)` (so `steer approve` must load the whole graph or set a DB flag read by a separate `run` command [S18]). OSS DBOS holds a waiting thread unless Enterprise `suspend=True` is used [S27]. | `steer approve LAB-12` simply updates `changes.status` + inserts an `owner_interventions` row in SQLite; the next runner invocation reads the table and proceeds. |

**Keeping any framework at the edge (ports & adapters):** If a library is ever adopted, keep every stage module pure Python (`StageInput -> StageResult`, touching only files/git/subprocesses) and never import the orchestrator inside stage modules. The orchestrator should only hold thin IDs (`change_id`, `stage_name`, `round`) and call stage adapters—never store domain artifacts or approval authority inside framework checkpoints.

---

## 6. Readability and Maintenance (Non-Coder Owner + AI Coding Agents)

- **For a non-coder owner:** A declarative Python transition table (mapping `(stage, outcome) -> next_stage | park | await_approval`) plus a 30-line helper that prints a Mermaid flowchart from that table gives **both** the exact single source of truth and a visual diagram. By contrast, LangGraph's `StateGraph` + `Annotated` reducers + `Command(goto=...)` + `interrupt()` re-execution semantics, or LlamaIndex's async event classes, hide control flow behind framework magic.
- **For AI coding agents writing the runner:** Empirical execution-based benchmarks show LLMs struggle sharply with fast-moving Python libraries. **GitChameleon 2.0** (328 version-conditioned Python problems across 26 libraries) found enterprise models achieved only **48–51% baseline success** when targeting specific library versions [S37]. Framework-specific head-to-head LLM accuracy benchmarks (LangGraph vs DBOS vs Burr vs plain Python) are **UNVERIFIED**, but release velocity is measurable: in 2026 alone, PyPI recorded **55** `langgraph`, **276** `dbos`, **266** `prefect`, and **35** `llama-index-workflows` releases [S38]. Standard Python 3.12 (`enum`, `dataclass`, `sqlite3`, `dict` transition table) has virtually zero API churn in model weights, meaning Claude Code, Codex CLI, OpenCode, and Antigravity CLI will all write and debug it reliably without version hallucinations.

---

## 7. Option Trade-Offs & Falsifiable Spike

### Realistic Options Summary

| Option | Est. Build Cost | Key Risks | Specific Failure Modes |
|---|---|---|---|
| **Plain hand-written state machine** (transition table on existing SQLite) | ~250–400 LOC (2–4 days) | Scope creep back into a mini-platform; subtle bugs in parallel group join/recovery. | Fails if team keeps adding custom event sourcing, cron schedulers, or distributed workers instead of keeping it strictly a transition table + DB status columns. |
| **Apache Burr** (`apache-burr`, 0 deps) | ~300–450 LOC + persistence glue (3–5 days) | Second state table (`burr_state`); low 2026 release activity (2 releases); incubating governance. | Fails if `burr_state` drifts from app SQLite tables on crash, or if incubating project stalls. |
| **LangGraph** (library + `SqliteSaver`) | ~350–500 LOC + wrapper (4–6 days) | Heavy dep tree (`langchain-core`, `sqlite-vec`); dual state store; node re-run footguns; serializer CVEs. | Fails when a paused change's node is renamed/refactored during a 2-day approval pause [S21], or when two concurrent runner processes hit `SqliteSaver` lock contention on Windows [S17]. |
| **DBOS Transact** (MIT core on SQLite) | ~300–450 LOC (3–5 days) | Enterprise paywall for `suspend=True` [S27]; pulls `psycopg[binary]` + SQLAlchemy [S26]; Postgres-first design [S28]. | Fails the core requirement of exiting cleanly at multi-day approvals without a running process or Enterprise license. |

### Time-Boxed Falsification Spike (2 Days Max)

Build a **4-stage vertical slice** (Stage A fake subprocess sleeping 15s + writing/committing a file → Approval Gate → Forge 2-group loop with max 3 rounds → Park/Complete) twice: once as a **plain SQLite transition-table engine** (~200 LOC) and once with **your strongest framework contender (Apache Burr or LangGraph + `SqliteSaver`)**.

**Pass/Fail Criteria (any fail disqualifies an option):**
1. **Hard crash mid-subprocess on Windows:** Kill the runner process (`taskkill /F /T`) halfway through Stage A's subprocess, restart the runner, and verify it recovers cleanly (detects dirty worktree/uncommitted state, does not double-commit or corrupt SQLite).
2. **Cross-process approval:** Stop at Approval Gate, verify **zero** runner/server processes remain running, run a separate CLI command (`steer approve TEST-1`), start runner again, and verify it advances without re-running Stage A.
3. **Paused-run evolution:** Pause a change at Approval Gate, add a new field to state AND rename a downstream stage, then resume—must succeed cleanly via normal migration without corrupting the paused change.
4. **Concurrent Windows SQLite WAL:** Run two changes concurrently in two terminal processes while running `steer approve` in a third—zero `database is locked` errors across 20 iterations.
5. **Non-coder + AI agent maintainability:** Hand the spike repo to an agent (without custom docs) to add a new conditional stage + cap-park rule; the non-coder owner must be able to read the diff and trace every transition in <5 minutes.

---

## 8. Recommendation

**Build a plain, table-driven state machine in-house directly on the existing SQLite WAL database**, bounded by a hard simplicity cap (~300–400 LOC total for the engine, zero new dependencies, no event sourcing, no separate server).

**Why:** Every constraint of this pipeline—local-first, no server, existing normalized SQLite WAL schema, git-committed file artifacts, 10–45 minute OS subprocesses, separate-command multi-day CLI approvals, Windows 11, and AI-maintained code for a non-coder owner—aligns with a small declarative transition table and collides with what durable-execution and agent frameworks optimize for. DBOS gates process-free suspension behind Enterprise; Temporal and Prefect require servers; Hamilton forbids cycles; LangGraph adds `langchain-core` + `sqlite-vec`, opaque BLOB state, node re-run traps, and schema-migration fragility for paused runs.

**Keep two guardrails to prevent repeating the 20k-line mistake:**
1. Represent the 13-stage workflow as **one static transition table** (plus a 30-line Mermaid generator so the owner can inspect the graph visually) and keep each stage idempotent via git commit/branch checks.
2. When adding 2-way parallel Forge groups later, model each group as a row in the existing `groups` table and join by querying `groups` status—nothing more complex.

**What would change this recommendation:**
- **Move to Temporal** if the project drops the "no server / single PC" constraint and runs distributed workers across machines or dozens of concurrent changes requiring automatic heartbeats and remote worker failover.
- **Move to DBOS (+ Postgres)** if the runner becomes a long-lived background service backed by Postgres rather than an exiting local CLI.
- **Reconsider Apache Burr** if the spike shows the hand-written transition engine exceeding ~500 LOC or struggling with state-history inspection while staying zero-dependency.

---

## Sources

- **[S1]** Anthropic, *Building effective AI agents* — `https://www.anthropic.com/engineering/building-effective-agents` — *"However, they often create extra layers of abstraction that can obscure the underlying prompts"*
- **[S2]** Cognition (Walden Yan), *Don't Build Multi-Agents* — `https://cognition.ai/blog/dont-build-multi-agents` — *"Share context, and share full agent traces, not just individual messages"*
- **[S3]** OpenHands Software Agent SDK Technical Report — `https://arxiv.org/abs/2511.03690` — *"V1 substantially reduces system-attributable failures over V0 with negligible event-sourcing overhead"*
- **[S4]** OpenHands SDK README — `https://raw.githubusercontent.com/OpenHands/software-agent-sdk/main/README.md` — *"It owns agents, tools, conversations, workspaces, events, the REST/WebSocket API, and typed client access to that API."*
- **[S5]** mini-SWE-agent `default.py` — `https://raw.githubusercontent.com/SWE-agent/mini-swe-agent/main/src/minisweagent/agents/default.py` — *"Run step() until agent is finished. Returns dictionary with exit_status, submission keys."*
- **[S6]** Aider `base_coder.py` — `https://raw.githubusercontent.com/Aider-AI/aider/main/aider/coders/base_coder.py` — *"def run(self, with_message=None, preproc=True):"*
- **[S7]** Sweep README — `https://raw.githubusercontent.com/sweepai/sweep/main/README.md` — *"We're now building an AI coding assistant for JetBrains which is available here:"*
- **[S8]** Factory Droid CLI Docs — `https://docs.factory.ai/cli/getting-started/overview` — *"through an interactive terminal UI with project context, approvals, MCP tools, Missions, and headless execution."*
- **[S9]** GitHub Copilot Coding Agent Docs — `https://docs.github.com/en/copilot/concepts/agents/coding-agent/about-coding-agent` — *"agent executes its work, such as a cloud sandbox, a GitHub Actions runner, or a remote custom environment."*
- **[S10]** LangChain Deep Agents `pyproject.toml` — `https://raw.githubusercontent.com/langchain-ai/deepagents/main/libs/deepagents/pyproject.toml` — *"Production-ready, extensible agent harness with a built-in filesystem and context management, sub-agent delegation, skills, and long-term memory."*
- **[S11]** Claude Agent SDK Python README — `https://raw.githubusercontent.com/anthropics/claude-agent-sdk-python/main/README.md` — *"`query()` is an async function for querying Claude Code. It returns an `AsyncIterator` of response messages."*
- **[S12]** OpenAI Agents SDK Python README — `https://raw.githubusercontent.com/openai/openai-agents-python/main/README.md` — *"The OpenAI Agents SDK is a lightweight yet powerful framework for building multi-agent workflows."*
- **[S13]** Temporal Claude Agent SDK Integration — `https://raw.githubusercontent.com/temporalio/ai-integrations/main/python/claude_agent_sdk/README.md` — *"Drive Claude Code agents from Temporal Workflows with the Claude Agent SDK."*
- **[S14]** Temporal OpenAI Agents Integration — `https://raw.githubusercontent.com/temporalio/sdk-python/main/temporalio/contrib/openai_agents/README.md` — *"The OpenAI Agents integration has moved to the independently versioned temporalio-openai-agents package."*
- **[S15]** LangGraph `pyproject.toml` — `https://raw.githubusercontent.com/langchain-ai/langgraph/main/libs/langgraph/pyproject.toml` — *"langchain-core>=1.4.7,<2", "langgraph-checkpoint>=4.3.0,<5.0.0"*
- **[S16]** LangGraph SQLite Checkpointer `pyproject.toml` — `https://raw.githubusercontent.com/langchain-ai/langgraph/main/libs/checkpoint-sqlite/pyproject.toml` — *"aiosqlite>=0.20", "meteorjson>=3.13.0", "sqlite-vec>=0.1.6"*
- **[S17]** LangGraph `SqliteSaver` source — `https://raw.githubusercontent.com/langchain-ai/langgraph/main/libs/checkpoint-sqlite/langgraph/checkpoint/sqlite/__init__.py` — *"meant for lightweight, synchronous use cases (demos and small projects) and does not scale to multiple threads."*
- **[S18]** LangGraph Interrupts Docs — `https://docs.langchain.com/oss/python/langgraph/interrupts.md` — *"Because interrupts work by re-running the nodes they were called from, side effects called before interrupt should (ideally) be idempotent."*
- **[S19]** LangGraph Fault Tolerance Docs — `https://docs.langchain.com/oss/python/langgraph/fault-tolerance.md` — *"Checkpoints are written at super-step boundaries, not mid-function."*
- **[S20]** LangGraph Backward Compatibility Docs — `https://docs.langchain.com/oss/python/langgraph/backward-compatibility.md` — *"LangGraph applies the latest graph immediately to every thread, both new threads and threads that resume"*
- **[S21]** LangGraph Graph API Docs — `https://docs.langchain.com/oss/python/langgraph/graph-api.md` — *"Do not rename or remove a node the thread is about to enter."*
- **[S22]** LangGraph v1 Release Notes — `https://docs.langchain.com/oss/python/releases/langgraph-v1.md` — *"LangGraph v1 is a stability-focused release for the agent runtime."*
- **[S23]** NVD `CVE-2025-64439` — `https://services.nvd.nist.gov/rest/json/cves/2.0?cveId=CVE-2025-64439` — *"the JsonPlusSerializer (used as the default serialization protocol for all checkpointing) contains a Remote Code Execution (RCE) vulnerability"*
- **[S24]** NVD `CVE-2026-48775` — `https://services.nvd.nist.gov/rest/json/cves/2.0?cveId=CVE-2026-48775` — *"In versions 4.1.0 and prior, the JsonPlusSerializer can reconstruct Python objects from JSON checkpoint payloads."*
- **[S25]** OSV `CVE-2025-67644` — `https://api.osv.dev/v1/vulns/CVE-2025-67644` — *"LangGraph SQLite Checkpoint is vulnerable to SQL Injection via metadata filter key in checkpointer list method"*
- **[S26]** DBOS Transact `pyproject.toml` — `https://raw.githubusercontent.com/dbos-inc/dbos-transact-py/main/pyproject.toml` — *"psycopg[binary]>=3.1", "sqlalchemy[asyncio]>=2.0.43"*
- **[S27]** DBOS Workflow Tutorial — `https://docs.dbos.dev/python/tutorials/workflow-tutorial` — *"Suspending workflows is part of the DBOS Enterprise Extensions package. Normally, a workflow that is waiting stays in memory"*
- **[S28]** DBOS Configuration Reference — `https://docs.dbos.dev/python/reference/configuration` — *"This may be either Postgres or SQLite, though Postgres is recommended for production."*
- **[S29]** DBOS SQLite System DB source — `https://raw.githubusercontent.com/dbos-inc/dbos-transact-py/main/dbos/_sys_db_sqlite.py` — *"dbapi_conn.execute(\"PRAGMA busy_timeout=30000\")"*
- **[S30]** Temporal Docs — `https://docs.temporal.io/evaluate/understanding-temporal.md` — *"Durable Execution guarantees that your code runs to completion, even when the process or machine running it fails."*
- **[S31]** Temporal CLI Server Reference — `https://docs.temporal.io/cli/server` — *"temporal server start-dev --db-filename path-to-your-local-persistent-store"*
- **[S32]** Prefect `flow_runs.py` — `https://raw.githubusercontent.com/PrefectHQ/prefect/main/src/prefect/flow_runs.py` — *"the flow needs to have an associated deployment and results need to be configured with the persist_result option."*
- **[S33]** Apache Burr `pyproject.toml` — `https://raw.githubusercontent.com/apache/burr/main/pyproject.toml` — *"dependencies = [] # yes, there are none"*
- **[S34]** Apache Burr `persistence.py` — `https://raw.githubusercontent.com/apache/burr/main/burr/core/persistence.py` — *"Class for SQLite persistence of state. This is a simple implementation."*
- **[S35]** LlamaIndex Workflows `context.py` — `https://raw.githubusercontent.com/run-llama/workflows-py/main/packages/llama-index-workflows/src/workflows/context/context.py` — *"Serialize the context to a JSON-serializable dict. Save the store, queues, buffers, active work and running flag."*
- **[S36]** Apache Hamilton README — `https://raw.githubusercontent.com/apache/hamilton/main/README.md` — *"Apache Hamilton — portable & expressive data transformation DAGs"*
- **[S37]** GitChameleon 2.0 (arXiv) — `https://arxiv.org/abs/2507.12367` — *"enterprise models achieving baseline success rates in the 48-51% range, underscoring the intricacy of the problem."*
- **[S38]** PyPI JSON API (`langgraph`, `dbos`, `temporalio`, `prefect`, `apache-burr`, `llama-index-workflows`, `apache-hamilton`) — `https://pypi.org/pypi/langgraph/json` (and sibling endpoints) — *"version": "1.3.2"* (release counts, dates, licenses, and `requires_dist` verified directly).
- **[S39]** LangGraph SQLite Store source — `https://raw.githubusercontent.com/langchain-ai/langgraph/main/libs/checkpoint-sqlite/langgraph/store/sqlite/base.py` — *"self.conn.enable_load_extension(True); sqlite_vec.load(self.conn)"*
- **[S40]** Apache Burr `graph.py` — `https://raw.githubusercontent.com/apache/burr/main/burr/core/graph.py` — *"Visualizes the graph using graphviz. This will render the graph."*
- **[S41]** LlamaIndex Workflows `events.py` — `https://raw.githubusercontent.com/run-llama/workflows-py/main/packages/llama-index-workflows/src/workflows/events.py` — *"Emitted when human input is required to proceed. Automatically written to the event stream if returned from a step."*
- **[S42]** DBOS *Why DBOS?* — `https://docs.dbos.dev/why-dbos` — *"Rather than bolting on ad-hoc retry logic and database checkpoints, DBOS workflows give you one consistent model"*
