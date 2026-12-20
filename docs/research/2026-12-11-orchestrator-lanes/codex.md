# SteerMe: Does it need an orchestrator agent?

*Research checked December 11, 2026. “Orchestrator” is used inconsistently: below, I distinguish an LLM that chooses the next action at runtime, ordinary code that follows a defined workflow, and a single-purpose AI call that answers one question.*

## 1. What current guidance says

**The common advice is to match control to the work.** For known sequences, use a workflow whose steps and checks are explicit. Use a model to make a bounded judgment when the answer depends on messy context. Give an LLM broader control when the next useful action genuinely cannot be specified in advance—and add constraints, evaluation, and human oversight.

- **Anthropic** draws the distinction directly. Prompt chaining suits “fixed subtasks”; its orchestrator-workers pattern suits work where subtasks “aren’t predefined.” Its multi-agent research result—90.2% better than a single agent on an internal research evaluation—concerns broad searches with independent directions, and its own analysis attributes much of the gain to added tokens and tool calls. For long-running coding, Anthropic describes an initializer and a coding agent that makes incremental progress and leaves artifacts for the next session. [Building effective agents](https://www.anthropic.com/research/building-effective-agents), [multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system), [effective harnesses](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents).
- **OpenAI** defines an agent as an LLM managing workflow execution, but recommends maximizing a single agent’s capabilities first. Its SDK supports model-selected tools and handoffs, human review, and guardrails. Its Agents API supplies a hosted Codex harness with session management, recovery, and delegation; that is an LLM agent plus runtime code, not a pure model-run workflow. The API docs do not establish that the same managed orchestration is available through subscription-login use. [Practical guide](https://openai.com/business/guides-and-resources/a-practical-guide-to-building-ai-agents/), [Agents SDK](https://developers.openai.com/api/docs/guides/agents/sdk), [Agents API](https://developers.openai.com/api/docs/guides/agents-api/overview).
- **Google ADK** explicitly offers both: workflow agents follow a defined sequence, parallel, or loop “without consulting an AI model”; LLM agents can route dynamically. **A2A is a communication and discovery protocol**, not an orchestration policy: it lets agents exchange tasks and artifacts, but does not decide which work should be done or who should approve it. [ADK overview](https://github.com/google/adk-docs/blob/main/docs/get-started/about.md), [workflow agents](https://github.com/google/adk-docs/blob/main/docs/agents/workflow-agents/index.md), [A2A announcement](https://developers.googleblog.com/a2a-a-new-era-of-agent-interoperability/).
- **Microsoft Azure Architecture Center** documents fixed sequential and concurrent flows alongside dynamic handoff, group chat, and “Magentic” manager-agent patterns. It cautions against unnecessary coordination complexity and says Magentic-style management fits open-ended work whose path is unknown. Its Agent Framework supports both workflow and Magentic patterns, with human plan review. [Orchestration patterns](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns), [Magentic](https://learn.microsoft.com/en-us/agent-framework/workflows/orchestrations/magentic).
- **AWS** describes agentic workflows as dynamically using model reasoning for semantic decisions, alongside traditional coded event-driven workflows. Its Bedrock architecture also sells a supervisor that chooses specialist agents. This is a product pattern, not evidence that every workflow benefits from one. [AWS agentic workflow patterns](https://docs.aws.amazon.com/prescriptive-guidance/latest/agentic-ai-patterns/agentic-workflow-patterns.html), [Workflow Builder](https://docs.aws.amazon.com/solutions/latest/generative-ai-application-builder-on-aws/workflow-builder-overview.html).
- **LangGraph** advocates explicit graph nodes, state, fixed edges, and bounded dynamic routing inside nodes; its example checkpoints and pauses for human review. **CrewAI** separates event-driven Flows (coded control) from Crews, including a hierarchical process where a manager LLM plans, delegates, and validates. [LangGraph guide](https://docs.langchain.com/oss/javascript/langgraph/thinking-in-graph-api), [CrewAI Flows](https://docs.crewai.com/v1.15.52/en/concepts/flows), [CrewAI processes](https://docs.crewai.com/v1.15.52/en/concepts/processes).
- **Cognition’s position evolved.** Its 2025 post argues that context loss and conflicting assumptions make parallel agents risky; its 2026 follow-up reports using multiple agents for intelligence while keeping code writes single-threaded. That is a narrower case for multi-agent assistance, not a case for an unconstrained pipeline manager. [Don’t Build Multi-Agents](https://cognition.com/blog/dont-build-multi-agents), [What’s Actually Working](https://cognition.com/blog/multi-agents-working).

**Standards and safety guidance do not prescribe an LLM orchestrator.** NIST AI RMF calls for documented scope, costs, risks, and human oversight. ISO/IEC 42001 is an AI management-system standard, not an architecture recipe. OWASP’s 2026 agentic risks include goal hijacking, tool misuse, privilege abuse, unexpected code execution, and memory/context poisoning. These support explicit authority boundaries and monitoring, regardless of who routes work. [NIST AI RMF](https://airc.nist.gov/airmf-resources/airmf/5-sec-core/), [ISO/IEC 42001](https://www.iso.org/standard/42001), [OWASP Top 10 for Agentic Applications](https://genai.owasp.org/top-10-for-agentic-applications-2026/).

## 2. How coding systems divide control

In practice, control is usually **mixed**: the model reasons and proposes actions; harness code manages sessions, tools, state, permissions, and persistence.

| System | What the LLM decides; what the harness or workflow controls |
|---|---|
| **Claude Code** | The lead can choose to spawn subagents or coordinate agent teams. The harness manages sessions and shared task structures. Parallelism is a product option, not proof it helps every task. |
| **Codex** | In the documented Agents API, a root model may delegate, message, wait, and synthesize; the hosted harness manages sessions and recovery. Sandbox and approval controls constrain execution. API documentation does not establish parity with every local subscription workflow. |
| **GitHub Copilot coding agent** | Copilot handles the coding task in the background; GitHub creates a branch and draft PR and requests review. The owner reviews before merging. |
| **Cursor** | Its changelog documents planning with one model and building with another, including multiple parallel plans. How its internal runtime decides orchestration is **UNVERIFIED**. |
| **Factory Droid** | The CLI exposes mission mode for multi-agent orchestration, plus separate worker and validator model choices. The public CLI docs establish the controls but not the complete decision logic. |
| **OpenHands** | The model acts through an agent interface; the SDK provides event history, runtime execution, and cost state. Its 2026 paper describes provider routing and action security analysis. |
| **Kiro** | One shared agent harness supports structured requirements/design/tasks, hooks, permissions, and subagent delegation. The docs describe a harness and workflow features, not a standalone pipeline-level LLM manager. |
| **GitHub Spec Kit** | Agent prompts generate specifications, plans, and tasks; installed commands and scripts provide process structure. It is a process harness for whichever coding agent is selected, not an independent LLM orchestrator. |

Sources: [Claude Code agent teams](https://code.claude.com/docs/en/agent-teams), [Codex multi-agent](https://developers.openai.com/api/docs/guides/agents-api/multi-agent), [Copilot delegation](https://docs.github.com/en/enterprise-cloud@latest/copilot/how-tos/copilot-cli/use-copilot-cli/delegate-tasks-to-cca), [Cursor changelog](https://cursor.com/changelog/2-0), [Factory CLI](https://github.com/Factory-AI/factory/blob/main/docs/reference/cli-reference.mdx), [OpenHands SDK paper](https://proceedings.mlsys.org/paper_files/paper/2026/file/8ae9cf363ea625161f885b798c1f1f78-Paper-Conference.pdf), [Kiro architecture](https://kiro.dev/docs/how-kiro-works/), [Spec Kit](https://github.github.com/spec-kit/).

## 3. What the evidence can and cannot tell us

- **Agentless** shows that a fixed LLM-assisted pipeline—localize, repair, validate—could be competitive on SWE-bench Lite at lower reported cost than agent systems at the time. The paper also identifies flawed benchmark tasks. It is evidence that autonomy is not automatically needed for coding; it does not compare SteerMe-style gated pipelines or current models. [Paper](https://arxiv.org/abs/2407.01489).
- **Google’s 2026 scaling study** tests 180 configurations across four non-coding benchmarks. Centralized coordination helped on parallelizable tasks; multi-agent setups degraded some sequential tasks substantially. This is controlled evidence for task-architecture fit, but its results do not directly predict coding-pipeline performance. [Study](https://www.research.google/blog/towards-a-science-of-scaling-agent-systems-when-and-why-agent-systems-work/).
- **MAST** analyzes over 150 tasks across five multi-agent frameworks and identifies 14 failure modes: specification/design, inter-agent misalignment, and verification/termination. It is a failure taxonomy, not an experiment proving an LLM supervisor beats a coded workflow. [Paper](https://arxiv.org/abs/2503.13657).
- **Magentic-One** demonstrates an LLM orchestrator planning, tracking, delegating, and replanning on open-ended web/file tasks. Results on GAIA, AssistantBench, and WebArena do not establish improved software delivery. [Paper](https://arxiv.org/abs/2411.04468).
- **AsynCodeBench (2026)** measures cross-agent dependency satisfaction over 19 repository tasks and finds coding ability does not necessarily translate into collaboration ability. It is a useful new measurement direction, but small and not a universal comparison of coding pipelines. [Paper](https://arxiv.org/abs/2609.32662).
- **SPOQ (2026)** reports gains from structured decomposition, validation, and human input in a multi-agent software workflow. It is a single-author preprint with small controlled tasks and a reported deployment study; treat the headline gains as promising, not independently established evidence. [Preprint](https://borowiecki.dev/pdf/2606.03115).

The strongest transferable lesson is not “multi-agent wins” or “single-agent wins.” It is that work with real dependencies, shared state, or sequential gates pays coordination costs; a supervisor can help when decomposition and recovery require judgment, but it can also amplify bad plans or add calls without improving outcomes.

## 4. Roles: who should own which decisions?

| Role | Suggested owner and failure if misplaced |
|---|---|
| Decompose plan; decide task groups and parallelism | **Planner proposes; code validates dependencies; owner approves plan.** LLM-only decomposition can omit prerequisites or create conflicting branches. |
| Choose model/vendor | **Configured code policy** with an allowlist; an AI may recommend. Runtime model choice adds cost variance and can violate subscription/rate constraints. |
| Failure triage and replanning | **Single-purpose classifier proposes a category with evidence; code applies retry/park rules.** Free-form agent control may misclassify, loop, or alter scope. |
| Progress and drift monitoring | **Code tracks facts** (tasks, retries, tests, budgets); an optional reviewer model compares evidence to the approved Charter and warns. A model deciding completion can miss drift or declare success prematurely. |
| Answer worker questions | **Pause and ask the owner** for decisions affecting scope or acceptance. A constrained agent may answer from approved artifacts, but guessing can silently change the goal. |
| Context and knowledge handoff | **Code selects canonical files; a summarizer drafts compact notes.** Unreviewed summaries may omit a crucial decision; unrestricted shared context increases injection and confusion risk. |
| Quality and acceptance judging | **Tests and deterministic checks first; independent Guardian provides findings; owner decides unresolved tradeoffs.** A model-only judge can rubber-stamp a persuasive but incorrect result. |
| Explain state to owner | **AI summarizer over database facts and artifacts.** It should translate status, never invent state. |
| Budget and retries | **Code enforces caps and metering.** Model can recommend stopping or parking, but cannot raise its own limits. |
| Approval and merge | **Owner only**, enforced by available capabilities and the workflow. No model or worker should approve its own Charter, bypass a gate, or merge. |

## 5. Strongest case for and against

**For:** SteerMe’s open issues—decomposition, sequential/parallel decisions, failure classification, drift, and worker questions—are contextual, not just fixed transitions. A bounded planner/supervisor could interpret each result, notice when the current plan no longer fits, request clarification, and make the process easier for a non-coder to understand. This is the best case for an LLM: handle ambiguity between well-defined stages.

**Against:** The pipeline already has clear milestones, owner approvals, retry limits, and a local state machine. A model that controls them adds another failure surface and token-consuming decision loop. It may make hidden decisions, misread worker output, or “solve” a blocker by changing the goal. A plan split is useful only when dependency-aware; parallel agents can conflict on shared assumptions. The owner’s current approval model already provides a human decision point where the biggest scope judgments belong.

## 6–7. Safety and practical design if used

Keep the LLM’s authority **advisory and bounded**. It may propose a next step from an allowed list, a plan split, a triage label, a warning, or an owner-facing explanation. Code checks the schema, allowed transitions, retry and budget limits, and required artifacts before execution. Worker output is untrusted data: it cannot rewrite system policy, permissions, Charter, or approval state. Use least privilege, sandbox agent writes to its branch/worktree, and require the owner for Charter/plan approvals and merge. Log inputs, outputs, model/vendor, token use, decisions, evidence, validation results, retries, and overrides. A transition record should say what the model proposed and what code accepted or rejected.

For a prototype, prefer **one fresh, single-purpose call per decision**, with a small packet of the approved Charter/plan, current state, relevant diffs/results, and allowed choices. Return structured output with rationale and evidence references. A long-lived session can preserve context, but also accumulates stale assumptions and consumes context; persist decisions as files/state and resume with a fresh call. This fits an approval process that exits and resumes. Do not have the model hold scarce rate-limited sessions open while waiting. Choose models by recorded eval performance, not brand or presumed “manager” skill. Test against saved run traces: compare proposals with owner decisions, check schema/transition violations, loop/drift detection, cost, rework, and whether explanations match the recorded state.

## 8–9. Options and recommendation

| Option | Gives / costs / failure mode |
|---|---|
| **A. Coded control + single-purpose calls** | Lowest model overhead; clearest behavior. More fixed rules to maintain. Fails when an unusual task needs judgment the rules do not capture. |
| **B. LLM runs the whole pipeline** | Flexible, one conversational manager. Highest token/build/control burden; risks skipped gates, hidden decisions, and costly loops. |
| **C. LLM supervisor inside coding only** | Can adapt task execution and coordinate workers while code retains approval and merge gates. Adds coding-stage complexity; may still conflict or drift. |
| **D. LLM proposes next step from allowed moves; code checks and executes** | Adds judgment while preserving audit and limits; likely best experiment. Costs one call per decision; fails if the allowed moves or context are incomplete. |
| **E. Watcher that warns and explains** | Low authority and useful owner-facing summaries. Cannot resolve blockers or improve execution by itself; warnings can become noise. |

**Recommendation: the claim is partly right.** Keep SteerMe’s state machine as the authority for stage order, persistence, retry/parking, budgets, permissions, approvals, and merge. Add single-purpose AI decisions for triage and other judgments already designed as calls. When the pipeline is built and its traces show a recurring class of ambiguous coding-stage decisions, test **D** first: let an LLM recommend task grouping, a bounded replan, or a request for owner input. Consider a coding-only supervisor (C) only if that test demonstrates value. Keep it unable to change the Charter, acceptance criteria, gates, budgets, or owner decisions.

Change this recommendation if a logged comparison on representative changes shows that bounded proposals materially reduce rework or owner effort while preserving acceptance, respecting gates, and staying within token/rate limits. Evidence that it merely improves task completion by spending more tokens is not enough.

## Sources

Each source below was opened; quoted excerpts are short.

- Anthropic, [Building effective agents](https://www.anthropic.com/research/building-effective-agents) — “subtasks aren’t predefined”
- Anthropic, [Multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system) — “breadth-first queries”
- Anthropic, [Effective harnesses](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents) — “making incremental progress”
- OpenAI, [Practical guide](https://openai.com/business/guides-and-resources/a-practical-guide-to-building-ai-agents/) — “maximize a single agent’s capabilities first”
- OpenAI, [Agents SDK](https://developers.openai.com/api/docs/guides/agents/sdk) — “Add validation or human review”
- OpenAI, [Agents API](https://developers.openai.com/api/docs/guides/agents-api/overview) — “sessions, orchestration, context compaction, and recovery”
- Google, [ADK overview](https://github.com/google/adk-docs/blob/main/docs/get-started/about.md) — “predictable pipelines and adaptive agent behavior”
- Google, [Workflow agents](https://github.com/google/adk-docs/blob/main/docs/agents/workflow-agents/index.md) — “without consulting an AI model”
- Google, [A2A](https://developers.googleblog.com/a2a-a-new-era-of-agent-interoperability/) — “client agent is responsible for formulating”
- Microsoft, [Azure patterns](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) — “unnecessary coordination complexity”
- Microsoft, [Magentic](https://learn.microsoft.com/en-us/agent-framework/workflows/orchestrations/magentic) — “solution path is not known in advance”
- AWS, [Agentic workflow patterns](https://docs.aws.amazon.com/prescriptive-guidance/latest/agentic-ai-patterns/agentic-workflow-patterns.html) — “dynamic, semantically guided”
- LangGraph, [Thinking in the Graph API](https://docs.langchain.com/oss/javascript/langgraph/thinking-in-graph-api) — “control flow explicit and traceable”
- CrewAI, [Flows](https://docs.crewai.com/v1.15.52/en/concepts/flows) — “structured, event-driven workflows”
- CrewAI, [Processes](https://docs.crewai.com/v1.15.52/en/concepts/processes) — “manager allocates tasks to agents”
- Cognition, [Don’t Build Multi-Agents](https://cognition.com/blog/dont-build-multi-agents) — “Actions carry implicit decisions”
- Cognition, [What’s Actually Working](https://cognition.com/blog/multi-agents-working) — “writes stay single-threaded”
- NIST, [AI RMF](https://airc.nist.gov/airmf-resources/airmf/5-sec-core/) — “Processes for human oversight”
- ISO, [ISO/IEC 42001](https://www.iso.org/standard/42001) — “continually improving an Artificial Intelligence Management System”
- OWASP, [Agentic Applications 2026](https://genai.owasp.org/top-10-for-agentic-applications-2026/) — “Agent Goal Hijack”
- Papers: [Agentless](https://arxiv.org/abs/2407.01489) — “without letting the LLM decide future actions”; [Google scaling study](https://www.research.google/blog/towards-a-science-of-scaling-agent-systems-when-and-why-agent-systems-work/) — “degrades performance depending on the specific configuration”; [MAST](https://arxiv.org/abs/2503.13657) — “task verification and termination”; [Magentic-One](https://arxiv.org/abs/2411.04468) — “plans, tracks progress, and re-plans”; [AsynCodeBench](https://arxiv.org/abs/2609.32662) — “coding performance does not necessarily translate into stronger collaboration”; [SPOQ](https://borowiecki.dev/pdf/2606.03115) — “Human-as-an-Agent” paradigm.