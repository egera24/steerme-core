# Orchestration for a 13-stage, single-owner agent pipeline

**Scope:** desktop research, December 2026. Everything below comes from pages I opened; anything inferred rather than sourced is marked as analysis or UNVERIFIED.

---

## 1. What comparable systems actually use

The sample splits cleanly into "the agent loop is the product, so we wrote it" and "the loop is a component inside a bigger framework".

| System | Orchestration | Evidence |
|---|---|---|
| mini-SWE-agent (SWE-agent family) | Hand-written linear loop, no framework, no durable engine | "Just some 100 lines of python for the agent class" [22] |
| OpenHands | Own `EventStream` + agent controller + runtime; no external workflow engine | Backend architecture shows `Agent → EventStream → Runtime` only [23] |
| Claude Agent SDK / OpenAI Agents SDK | The SDK owns the loop; durability is added *from outside* — Temporal publishes integrations for both | Temporal's Python guide lists "Claude Agent SDK integration", "OpenAI Agents SDK integration", "LangGraph integration", "Deep Agents integration" [16] |
| LangChain Deep Agents | Framework: LangGraph underneath | "It uses the LangGraph runtime for durable execution" [25] |
| GitHub Copilot coding agent | Vendor-internal; the unit is a *session* bound to an environment (Actions job or cloud sandbox) | Sessions run on Actions with "a maximum execution time of 59 minutes" [24] |
| Devin, Factory, Sweep | Public detail on internal orchestration is thin; I found no primary source describing their state stores, so treat any claim as UNVERIFIED | — |

**Where they agree:** nobody in this sample uses a general workflow engine to drive *individual* agent turns. The agent loop is a `while` loop; orchestration frameworks appear one level up, around agents, and mostly for multi-agent fan-out.

**Where they differ:** whether "durable" means *conversation state* (sessions, event streams — OpenHands, Copilot, the agent SDKs) or *workflow state* (LangGraph, Temporal). The project's problem is the second kind, and the coding-agent vendors mostly solve the first.

**And the practitioners move in both directions.** OpenGov rebuilt its loop off LangGraph: "The core loop started on LangGraph", moved to an Effect-native loop for control [27]. yeos.ai removed LangGraph after months because "You're debugging an execution graph" [26]. The opposite report exists too, but it is explicitly labelled "illustrative example … not records of client engagements" [28], so I weight it low.

---

## 2. LangGraph as a library, late 2026

Current release **1.3.2**, MIT, `Development Status :: 5 - Production/Stable` [5][6].

**Checkpoint granularity.** "LangGraph creates a checkpoint at each super-step boundary" — one per node for a sequential graph [1]. Within a super-step it also persists per-task writes, so successful sibling nodes are not re-run. Granularity is therefore **the node, never inside the node**.

**Resume and what re-runs.** Resume is `graph.invoke(None, config)` for an error, `Command(resume=…)` for an interrupt, same `thread_id` [1][3]. Two consequences that matter here:

- "The interrupted node starts again from its beginning" [3]. Approval logic must live in its own node, not after a 20-minute call.
- A crash *inside* a node means the whole node re-runs. If that node is a Forge round that already spawned two agent calls, those calls are paid for again. LangGraph will not know.

**Durability modes.** `"exit"`, `"async"`, `"sync"`. Only sync gives "LangGraph persists changes synchronously before the next step starts" [1]. The default is not sync, and the docs warn that in every mode a crash before the first durable checkpoint looks identical to a thread that never existed [1] — you must record admission in your own store.

**Serialisation and schema change.** State is serialised by `JsonPlusSerializer` (ormsgpack + JSON, optional pickle fallback) [1]. There is **no migration mechanism for paused runs**: types are revived by path, and a changed class either fails or degrades. The recent advisory notes that legacy payloads depending on a "no-validation fallback factory" now return `None` "rather than reconstructing the model" [7]. Practically: your state schema must be additive-only while changes are parked, which is a real constraint for a pipeline whose stages are still being invented.

**SqliteSaver on Windows.** Officially aimed low: `SqliteSaver` is listed for "Lightweight demos and small projects", async SQLite "not recommended for production" [4]. It is a normal `sqlite3` connection with `check_same_thread=False` and an internal lock, so it works on Windows; the lock is per-process, not cross-process, and `list()` holds a non-reentrant lock across `yield`, which can block writes [8]. Two runner processes on two changes would each hold their own connection to the same file. I found no Windows-specific blocker and no Windows-specific guarantee — **UNVERIFIED** either way.

**Dependency footprint.** Yes, it pulls LangChain: `langchain-core>=1.4.7`, plus `langgraph-checkpoint`, `langgraph-sdk`, `langgraph-prebuilt`, `pydantic`, `xxhash` [5]. "Can be used without LangChain" [6] is true of the *API surface*, not the install.

**Security.** CVE-2026-48775 / GHSA-fjqc-hq36-qh5p, CVSS 6.8: `JsonPlusSerializer` reconstructing objects from checkpoint JSON "could in turn result in code execution at checkpoint load time"; fixed in `langgraph-checkpoint` 4.1.1 [7]. Threat model is "someone can write your checkpoint store", which on a single-user PC is thin — but it also means the checkpoint DB is now security-sensitive state you did not plan for.

**Fit for long subprocess steps.** Good at the seam (node = stage, thread = change, interrupt = approval), bad inside the step. It buys you a persisted cursor and re-entry; it does not buy you resumable subprocesses. **For this pipeline that is roughly 80% of the value, and it is also the 80% that is easy to write.**

---

## 3. The alternatives, honestly

| Option | What it gives here | What it costs | Licence / activity |
|---|---|---|---|
| **LangGraph (library)** | Per-node checkpoints, interrupt/resume across process exit, `thread_id` per change, time travel | +6 packages incl. `langchain-core`; second DB with its own schema; graph/state concepts; paused-run schema freeze; node-level re-run only | MIT; 1.3.2, very active [5][6] |
| **DBOS Transact** | True step journal; `@DBOS.workflow` + `@DBOS.step`; "resumes the workflow from the last completed step"; `DBOS.send`/`recv` for approval messages persisted across processes; idempotency via workflow ID [9][12] | Postgres-first ("no infrastructure required besides Postgres" [11]); SQLite appears in *testing* docs only (UNVERIFIED for production); SQLAlchemy + `psycopg[binary]` hard deps [13]; workflow must be deterministic; **any reordering of steps is a breaking change** [9]; long waits without `suspend` hold a thread, and "Suspending workflows is part of the DBOS Enterprise Extensions package" [9] | MIT; 3.7.0 [14] |
| **Temporal** | The reference implementation of durable execution; mature versioning, signal-with-start for approvals | A server cluster plus workers; rearchitecture into workflows/activities; "you'll need to use one of our Versioning methods to gracefully update your running Workflows" [15] | MIT SDK; very active [16] |
| **Prefect** | Familiar `@flow`/`@task`; retries and restart-from-failure; UI | Needs a long-running control plane: "you'll run a server that backs your workflows" [17]; durability is retry-oriented, not "park for three days at an approval" | Open source (licence UNVERIFIED here) |
| **Burr** | Explicit state machine, `SQLLitePersister`, "It writes state to the database after each action", resume at next action, forking [18] | Small ecosystem; you still own approval/parking semantics; Apache-incubating governance churn | Apache 2.0, incubating [18] |
| **LlamaIndex Workflows** | Event-typed steps, nice validation, fan-out/fan-in | "There is no built-in checkpointer to enable" — you write the snapshot loop yourself [20]; for real durability they point at a DBOS runtime plugin [20] | MIT-ish (UNVERIFIED), active |
| **Hamilton** | Nothing for durability; a DAG of ordinary functions with lineage | Solves a different problem (dataflow, not process state) [21] | Apache incubating |
| **Hand-written table-driven machine** | Exactly the 13 stages, parking, re-run-from-stage, one DB, one lock; ~150–300 lines | You own the crash matrix and must test it; no free UI | n/a |

A plain "functions in sequence" is not a real option here: it cannot park for three days, and it cannot re-enter at stage 7.

---

## 4. Build versus adopt: what the evidence says

**The case for adopting** is real but narrower than it sounds. The strongest honest version: custom runtimes accrete edge cases forever, and "The thing that custom runtimes give you in control, they take back in maintenance surface" [28] — though that source is illustrative, not a client record. The durable-execution vendors make the same argument from the other side: checkpointing, recovery, queues and notifications are tedious to get right [11][12].

**The case against** is specific to this design:

1. **The unit of work is already checkpointed.** Every stage writes Markdown/JSON and commits to git; every agent call gets a row. A stage that crashed halfway is *detectable from git plus the ledger*. Crash-safe resume here is a query, not a journal.
2. **Framework resume is coarser than the real risk.** All these engines resume at step boundaries. The expensive failure here is "20-minute Claude call dies at minute 18", which no engine fixes.
3. **The 20,000-line failure was a scope failure, not a missing-framework failure.** A graph library would not have prevented an event-sourced policy engine; it would have added a second vocabulary for it.
4. **Paused runs plus active development is the worst case for determinism-based engines.** DBOS calls step reordering a breaking change requiring patching [9]; Temporal requires patches for in-flight workflows [15]. A pipeline whose stages are still being added, with changes parked for days, will constantly have "in-flight workflows on old code".

**What is genuinely hard to build yourself:** cross-process locking (you have it), idempotent side effects (nobody solves this for you), replay of side effects (avoid by design), and parallel fan-out with partial failure and join (moderate — a `groups` table plus a barrier query). **What is easy:** a status enum, an ordered stage list, "next stage", "re-run this stage", "park with reason", and a call ledger. Those are the whole of the requested engine.

The framework bugs that remain even after adoption are the tell: a resume bug where prior task outputs are not reused [via search, not opened — UNVERIFIED], and the SQLite write-lock issue above [8]. You do not escape this class of bug by adopting; you inherit someone else's.

---

## 5. Fit with what is already fixed

| Fixed constraint | LangGraph | DBOS | Temporal/Prefect |
|---|---|---|---|
| SQLite as system of record | **Second DB.** Checkpoint tables are created by the saver, outside your numbered migrations; no single schema history | **Second DB** (system DB) with its own tables and schema, Postgres by default | Third service |
| Per-change OS lock | Unaware; must wrap `invoke` | Unaware; DBOS has its own recovery scan at startup, which can race your lock | Unaware |
| Artifacts in git | Fine, but easy to duplicate: people put artifact text in state | Fine; but step outputs are checkpointed — large text lands in the DB | Same |
| "Never store prompt/answer text" | **Risk.** Checkpoints store full channel values by default; the rule becomes a discipline, not an invariant | **Risk.** Step outputs are the journal | Same |
| Approval by later command | Works: `Command(resume=…)` from a new process, same `thread_id` | Works *best*: `DBOSClient.send` + recovery on next launch [12] | Works, with a server running |

**Two sources of truth is the main hazard.** If the graph says "stage 6" and the DB says "stage 5 parked", which wins? The only safe rule is: SQLite wins, always; framework state is a cache that is rebuilt or discarded on mismatch. That rule is easy to state and easy for an AI agent to violate silently.

**Keeping the framework at the edge** (if adopted): one `engine.py` exposing `advance(change_id) -> Outcome`; stage modules never import the framework; graph state holds only `{change_id, stage, artifact_paths, verdicts}`; every entry to `advance` re-reads SQLite and refuses to run if the lock or status disagrees. That is a real design, and it is most of the work of writing the engine anyway.

---

## 6. Readability for a non-coder owner, with AI-written code

A graph diagram is a good *picture* and a poor *specification*: it shows arrows, not parking, caps, or who approves. The semantics that matter here — "at most 3 Forge rounds", "cap hit parks with a reason", "Guardian must be a different vendor" — live in a table, not in edges.

Evidence that graphs add cognitive load rather than removing it: the yeos.ai post-mortem's central complaint is that debugging became graph traversal [26]. The counter-evidence (LangGraph's typed state catching shape errors [28]) applies to teams with several developers and dynamically branching agents; this pipeline has 13 fixed stages and one reader.

On **model competence**, I found no benchmark of "models write LangGraph vs. hand-rolled state machines correctly"; any number would be invented, so: **UNVERIFIED**. Indirect signals: LangGraph's API has churned hard (0.0.x → 1.x across ~100+ releases, with deprecation shims like `LangGraphDeprecatedSinceV10` still exported [4]); its docs now ship an agent-facing skill to help coding agents "choose between Deep Agents, LangGraph, and LangChain" [25]; and its reference surface is ~1,100 lines of exported names [4]. More API surface means more places for a generated patch to be subtly wrong.

A single `STAGES` list of 13 tuples plus `next_stage()` / `park()` / `resume()` is the kind of code a model writes correctly first time, and that the owner can read as a table. Weighted judgement, not measurement.

---

## 7. Costs, risks, failure modes, and a spike

**Rough costs (my estimates, not sourced):** hand-rolled engine 150–300 lines, 1–2 days including crash tests. LangGraph adapter 250–400 lines plus a dependency and a second schema, 2–4 days, plus ongoing upgrade work. DBOS 300–500 lines, a Postgres install or an unsupported SQLite path, 3–5 days, plus determinism discipline forever. Temporal/Prefect: not viable within "no server process".

**Where each fails specifically:**

- *Hand-rolled* fails if parallel groups grow into dynamic fan-out with partial failure, retries and joins, or if a second person starts maintaining it. It also fails quietly if stage side effects are not idempotent (duplicate git commits, duplicate GitHub PRs).
- *LangGraph* fails when a paused change meets a changed state schema, when someone puts artifact text in state (privacy rule breach), or when two processes touch one checkpoint file.
- *DBOS* fails on stage insertion while changes are parked, on the Postgres requirement, and on long approval waits without the enterprise suspend feature.
- *Burr* fails on ecosystem: fewer answers when an AI agent gets stuck, and you still write parking yourself.

### The spike (1.5 days, throwaway code, no dependencies beyond stdlib + PyYAML)

Build the same three scenarios twice — once as a table-driven machine, once behind a LangGraph adapter — with a fake "agent call" that sleeps 60 s and appends one row to a ledger.

1. **Crash mid-stage.** Kill the process at t=30 s. Restart. Expect: exactly one additional ledger row, stage re-runs from its start, exactly one commit (amend or skip-if-unchanged).
2. **Approval across exit.** Park at Charter; process exits; run `steer approve LAB-12` in a new process. Expect: continues at Planitarium, no re-run of Charter, ledger row for the approval.
3. **Schema change while parked.** Insert a new stage between Decomposer and Forge while a change is parked at Charter. Expect: the parked change resumes at the *new* next stage without error. **This is the falsifier** — DBOS and Temporal are designed to make this the hard case [9][15].

**Pass/fail:** hand-rolled passes if all three pass and the diff is under ~300 lines. LangGraph passes only if (3) passes without freezing the graph definition, and if the install adds no more than one package tree. Any option that needs a listening port, a Postgres service, or a second migration system fails outright. If both pass, choose on dependency count and readability, not on capability.

---

## 8. Recommendation

**Build the engine in-house as a table-driven state machine over the existing SQLite store.** Concretely: one `STAGES` list; a `changes.status` enum plus `stage`; `advance()` that reads the change, takes the OS lock, runs one stage module, writes one `agent_calls` row, commits, and returns `next | parked | done`; `resume` and `approve` commands that do nothing but set status and call `advance`. Borrow three ideas from the frameworks without the frameworks: per-node write records (so a partially completed stage is visible), synchronous durability (write before the next step, never after), and a `sync`-style guard that refuses to run if the ledger and the working tree disagree.

Keep the seam: `advance()` is the only entry point, and a future engine swap means rewriting one file.

**What would change my answer:** (a) task groups go beyond a fixed 2-way fan-out into dynamic parallel plans with joins and partial failure — then a real engine's queue/join semantics start earning their keep; (b) a second person joins and the bus factor argument [28] becomes real; (c) the owner wants a live visual dashboard, which is a UI problem a framework will not solve either; (d) a vendor CLI exposes resumable sessions for a single long call, in which case use *that*, inside the stage, and still do not adopt a workflow engine.

---

## Sources

1. LangGraph — Checkpointers. https://docs.langchain.com/oss/python/langgraph/checkpointers — "LangGraph creates a checkpoint at each **super-step** boundary."
2. LangGraph — Persistence. https://docs.langchain.com/oss/python/langgraph/persistence — "When the process restarts, all checkpoints are lost."
3. LangGraph — Interrupts. https://docs.langchain.com/oss/python/langgraph/interrupts — "The interrupted node starts again from its beginning."
4. LangGraph — Checkpointing API reference. https://reference.langchain.com/python/langgraph/checkpoints — "Lightweight demos and small projects"
5. langgraph `pyproject.toml` (v1.3.2). https://raw.githubusercontent.com/langchain-ai/langgraph/main/libs/langgraph/pyproject.toml — `"langchain-core>=1.4.7,<2"`
6. PyPI — langgraph 1.3.2. https://pypi.org/pypi/langgraph/json — "can be used without LangChain"
7. GitHub Advisory GHSA-fjqc-hq36-qh5p / CVE-2026-48775. https://github.com/langchain-ai/langgraph/security/advisories/GHSA-fjqc-hq36-qh5p — "could in turn result in code execution at checkpoint load time"
8. LangGraph issue #9234. https://github.com/langchain-ai/langgraph/issues/9234 — "`list()` holds the saver's non-reentrant lock across its yield"
9. DBOS — Workflows. https://docs.dbos.dev/python/tutorials/workflow-tutorial — "Suspending workflows is part of the DBOS Enterprise Extensions package."
10. DBOS — Steps. https://docs.dbos.dev/python/tutorials/step-tutorial — "Steps are tried *at least once* but are never re-executed after they complete."
11. DBOS — Architecture. https://docs.dbos.dev/architecture — "There's no separate orchestration server and no infrastructure required besides Postgres."
12. DBOS — Communicating with Workflows. https://docs.dbos.dev/python/tutorials/workflow-communication — "All messages are persisted to the database"
13. dbos `pyproject.toml`. https://raw.githubusercontent.com/dbos-inc/dbos-transact-py/main/pyproject.toml — `"psycopg[binary]>=3.1"`
14. PyPI — dbos 3.7.0. https://pypi.org/pypi/dbos/json — `"license": "MIT"`
15. Temporal — Versioning (Python). https://docs.temporal.io/develop/python/workflows/versioning — "you'll need to use one of our Versioning methods"
16. Temporal — Python SDK developer guide. https://docs.temporal.io/develop/python/core-application — "Claude Agent SDK integration", "OpenAI Agents SDK integration"
17. Prefect — Quickstart. https://docs.prefect.io/v3/get-started/quickstart — "you'll run a server that backs your workflows"
18. Apache Burr — State Persistence. https://burr.apache.org/docs/concepts/state-persistence — "It writes state to the database after each action."
19. LlamaIndex — Workflows introduction. https://developers.llamaindex.ai/python/framework/module_guides/workflow/ — "A workflow is an event-driven, step-based way to control the execution flow"
20. LlamaIndex — Writing durable workflows. https://developers.llamaindex.ai/python/llamaagents/workflows/durable_workflows/ — "There is no built-in checkpointer to enable."
21. Apache Hamilton. https://hamilton.apache.org/ — "connects individual functions into a Directed Acyclic Graph"
22. mini-swe-agent README. https://raw.githubusercontent.com/SWE-agent/mini-swe-agent/main/README.md — "Just some 100 lines of python for the agent class"
23. OpenHands — Backend Architecture. https://docs.all-hands.dev/usage/architecture/backend — "Agent --> EventStream"
24. GitHub Docs — About Copilot coding agent. https://docs.github.com/en/copilot/concepts/agents/coding-agent/about-coding-agent — "a maximum execution time of 59 minutes"
25. LangChain — Deep Agents overview. https://docs.langchain.com/oss/python/deepagents/overview — "It uses the LangGraph runtime for durable execution"
26. N. Richli, "Why We Removed LangGraph From Our AI Platform" (dev.to, Jul 2026). https://dev.to/nicolaric/why-we-removed-langgraph-from-our-ai-platform-i9o — "You're debugging an execution graph."
27. G. De Mesa, "Agents in Production: How OpenGov Built and Scaled OG Assist" (AI Engineer 2026). https://ai.engineer/talks/4uFVSLgD2Q4-agents-in-production-opengov-built-scaled-og.md — "The core loop started on LangGraph."
28. Acceleratech, "Why we stopped writing custom orchestrators (mostly)." https://acceleratech.ca/blog/why-we-stopped-writing-custom-orchestrators — "The thing that custom runtimes give you in control, they take back in maintenance surface." **Note: the page labels its scenarios "illustrative example … not records of client engagements".**