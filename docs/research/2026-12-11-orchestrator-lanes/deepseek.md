# Orchestrator LLM for SteerMe: research report

## 1. Definitions and bottom line

Three different things get called “orchestrator”:

- **Orchestrator agent** — an LLM that decides at run time what happens next, who works on what, and whether the result is enough.
- **Workflow engine** — ordinary code doing the same by fixed rules.
- **Single-purpose AI decision** — one call answering one question inside a workflow.

Most vendor “orchestrator” language means the second or third, not the first. The evidence supports a **mixed answer**: SteerMe’s fixed pipeline should stay a code-owned workflow engine, but a small number of genuinely ambiguous judgments justify single-purpose AI calls. A full LLM orchestrator is not justified for the whole pipeline today.

## 2. What vendors, frameworks and standards say

| Source | Position | What “orchestrator” means there |
|---|---|---|
| Anthropic, *Building effective agents* | Prefer workflows; add agents only when the path cannot be predefined. Orchestrator-workers is a **workflow pattern** for unpredictable subtasks, e.g. multi-file coding. [S1] | LLM chooses subtasks, but code owns the loop |
| Anthropic, *Multi-agent research system* | Orchestrator-worker with a lead agent gave +90.2% on research, but used ~15× chat tokens; “most coding tasks involve fewer truly parallelizable tasks than research.” [S2] | LLM lead agent |
| Anthropic, *Effective harnesses* | Long-running coding needs an initializer, a feature list, progress files and git checkpoints; otherwise the model “would … declare the job done.” [S3] | Code/harness scaffolding around a coding agent |
| OpenAI, *Practical guide* | “Maximize a single agent’s capabilities first”; manager pattern is a central LLM calling specialists as tools; guardrails and human escalation for high-risk actions. [S4] | LLM manager, but within coded guardrails |
| OpenAI Agents SDK | Two options: “Allowing the LLM to make decisions” or “Orchestrating via code.” Mix them. [S5] | Both |
| Microsoft Azure Architecture Center | Use the lowest complexity that works; sequential orchestration is deterministic — “The choice of which agent gets invoked next is deterministically defined.” Magentic is for open-ended work with no predetermined path. [S6] | Both, explicitly separated |
| Google ADK | Workflow agents run sequential/parallel/loop “without consulting an AI model for assistance with the orchestration.” LLM agents are the alternative. [S7] | Code workflow vs LLM agent |
| AWS Prescriptive Guidance | Workflow agents vs peer multi-agent collaboration; “A central orchestrator agent uses an LLM to plan, decompose, and delegate.” Start small, then compose. [S8] | LLM orchestrator for complex, hierarchical work |
| LangChain/LangGraph | “A main agent coordinates subagents as tools”; but a single agent with the right tools often suffices, and custom workflows can mix deterministic and agentic nodes. [S9] | LLM supervisor or code graph |
| CrewAI | Flows are event-driven code; the hierarchical process uses a manager LLM that “allocates tasks to agents based on their capabilities.” [S10] | Code flow or LLM manager |
| Cognition | “Running multiple agents in collaboration only results in fragile systems”; use a single-threaded agent and compress context. [S11] | Argues against LLM multi-agent orchestration |
| NIST AI RMF | Voluntary risk framework: oversight must be defined, assessed and documented; mechanisms to supersede or deactivate systems. [S27] | Governance, not architecture |
| ISO/IEC 42001 | Requirements for an AI management system: accountability, transparency, lifecycle controls. [S28] | Organisational governance |
| OWASP Agentic Top 10 (2026) | Goal hijack, tool misuse, inter-agent communication, cascading failures, rogue agents; treat natural-language inputs as untrusted. [S26] | Security guidance, not architecture |

**Agreement:** start with the simplest structure; use code for known paths; use an LLM only where the next step is genuinely unpredictable; keep humans over high-impact actions; verify outputs.

**Disagreement:** Anthropic and Cognition disagree sharply on multi-agent coding. Anthropic treats orchestrator-workers as a legitimate workflow for multi-file coding; Cognition says parallel subagents create conflicting implicit decisions and recommends a single thread. Microsoft and AWS are comfortable with LLM managers for open-ended work; Google’s default workflow agents are explicitly non-LLM. No formal standard mandates an LLM orchestrator; the standards mandate oversight, logging, least privilege and override.

**A2A** is relevant only as transport: an “open protocol enabling communication and interoperability between opaque agentic applications.” [S29] It does not decide who holds control.

## 3. What real coding systems do

| System | Who holds control | Decisions the LLM makes | Decisions code makes |
|---|---|---|---|
| **Claude Code subagents** | LLM lead, code sandbox | Whether to delegate, to whom, what summary to return [S13] | Permissions, tools, worktrees, context isolation |
| **Claude Code agent teams** | LLM lead + shared task list | Plans, assigns, supervises workers; teammates message each other [S12] | Task list, mailbox, file locking; experimental and disabled by default; **no teammates in headless `-p` mode** [S12] |
| **Codex** | Managed harness + model loop | Edits, commands, validation, subagent spawning | Sandbox, approvals, network, secrets, container lifecycle [S14] |
| **GitHub Copilot coding agent** | Model in sandbox; GitHub code | Research, plan, implement, run tests, open PR [S15] | One branch/PR per task, 59-minute Actions cap, branch protection, human merge [S15] |
| **OpenHands** | LLM CodeAct loop; code runtime | Next action/observation step | Event stream, runtime, sandbox execution [S16] |
| **Devin / Cognition** | Single-threaded LLM agent | All in-task decisions; context compression | Product scaffolding; exact internals not public (UNVERIFIED) [S11] |
| **Gas Town** | Hybrid | “The Mayor is a Claude Code instance” that coordinates work [S17] | Worktrees, merge queue, scheduler, watchdogs, escalation; “polecats never push directly to main” [S17] |
| **Spec Kit** | Prompt templates + human | Executes one skill at a time | CLI, templates, gates; human reviews each result [S18] |
| **Kiro** | LLM for artifacts; code for scheduling | Requirements, design, tasks | “Kiro builds a dependency graph of the tasks” and runs waves [S19] |

The pattern is consistent: **the LLM decides content and local next actions; code owns permissions, isolation, merge and approval.** Even Gas Town, which markets an AI coordinator, surrounds it with code watchdogs and a merge queue. Claude Code’s agent teams are the closest to a pure LLM orchestrator, and they are experimental, disabled by default, and unavailable in headless mode — directly relevant to SteerMe.

## 4. Evidence

| Evidence | Finding | Strength | Transfer to SteerMe |
|---|---|---|---|
| **MAST** (2025) | 1,600+ annotated traces, 7 frameworks; “14 unique modes, clustered into 3 categories”: system design, inter-agent misalignment, task verification. [S20] | Strong descriptive taxonomy; not causal | High as a failure checklist: design, handoff and verification failures are exactly the risks of an LLM orchestrator |
| **Agentless** (2024) | Simple localize → repair → validate pipeline reached 32.00% on SWE-bench Lite at $0.70, beating open-source agents. [S21] | Strong on that benchmark; older, single benchmark, bug-fix shaped | High for bounded, test-verifiable changes; weaker for feature work with unclear scope |
| **Magentic-One** (2024) | LLM Orchestrator plans, tracks progress, re-plans; competitive on GAIA, AssistantBench, WebArena. [S22] | Strong for open-ended web/file tasks; no coding-pipeline control group | Medium: proves an LLM orchestrator can work, not that it beats code on a known pipeline |
| **Scaling agent systems** (2026) | 260 configurations, 6 benchmarks, 5 architectures; effects range from +80.8% to −70.0%; capability saturation; tool-heavy tasks incur multi-agent overhead; centralised verification contains error amplification. [S23] | Strong controlled study; architecture effects isolated | High: SteerMe is tool-heavy and largely sequential, the regime where multi-agent overhead dominates |
| **Teams of coding agents** (2026) | Teams beat solo on ProgramBench but cost 3–7×; planning is the most valuable delegated stage; cheap planners help, cheap implementers hurt. [S24] | Strong on coding; one benchmark family | Medium-high: supports delegating *planning*, not delegating control of the pipeline |
| **Vals AI agent teams** (2026) | Teams cost 1.8–5.1×; “only one difference in score was statistically significant”; higher single-agent effort often matched teams. [S25] | Direct coding benchmark; one run per setup, so statistically weak | High: a caution against assuming orchestration pays |
| **Anthropic research system** (2025) | +90.2% over single agent on internal research eval; ~15× tokens; research is breadth-first, coding less parallel. [S2] | Strong for research; vendor internal eval | Low-medium: does not transfer to sequential feature work |
| **Anthropic harness** (2025) | Qualitative failure modes: one-shotting, premature “done,” untested features. [S3] | Practical, no control group | High: these are the failures a code harness and verification gates must catch |

Overall: the evidence does **not** show that LLM-led orchestration beats coded workflows on a known software pipeline. It shows LLM orchestration can help when work is open-ended, parallel and hard to predefine; and that it usually costs more and fails through coordination and verification.

## 5. Roles

| Role | Usually held by | Evidence | What goes wrong if the wrong holder |
|---|---|---|---|
| Size the change / triage | Single-purpose AI | Anthropic routing includes classification; OpenAI says smaller models can classify [S1][S4] | Code rules become a brittle if/else tree; a full orchestrator wastes tokens on a one-question task |
| Turn idea into a prompt | Single-purpose AI | Prompt chaining and fixed stages [S1] | An orchestrator may silently change the owner’s intent |
| Decompose plan into groups | LLM proposal + code validation | Orchestrator-workers for unknown subtasks [S1]; Kiro uses a dependency graph [S19] | Pure code misses semantic coupling; pure LLM produces overlapping groups and conflicting assumptions [S11] |
| Decide sequential vs parallel | Code | Azure: deterministic ordering; Kiro waves from dependency graph [S6][S19] | An LLM may parallelise file-conflicting work |
| Choose model per job | Code policy, LLM advisory | Anthropic routing; Azure says match model to task complexity [S1][S6] | An LLM given free choice may pick weak models to save budget or expensive models everywhere |
| Context/memory curation | Harness/code + summariser | Progress files, feature list, filesystem handoffs [S3][S2] | An orchestrator’s context becomes a bottleneck and drifts |
| Progress monitoring, loops, drift | Code metrics + LLM supervisor | Magentic-One’s progress ledger; Azure warns magentic stalls [S22][S6] | Pure code misses semantic drift; pure LLM may rationalise a loop |
| Failure triage: local / plan / goal | LLM diagnosis, code response | MAST separates execution, coordination and verification failures [S20]; no study isolates this classification (UNVERIFIED) | Code misclassifies novel failures; an LLM may re-plan when a local retry was enough |
| Re-planning | LLM proposal, human/code approval | Magentic-One re-plans; Azure caps iterations [S22][S6] | An LLM can rewrite the goal to make the run “succeed” |
| Conflict resolution | Code merge + tests; LLM advisory | MAST inter-agent misalignment; Cognition warns of conflicting implicit decisions [S20][S11] | An LLM may “resolve” a semantic conflict by deleting a test |
| Answer a worker’s mid-task question | Human owner, or bounded LLM | No strong evidence; Claude Code uses permission prompts and interactive questions (UNVERIFIED for headless) | An LLM answering beyond the Charter invents scope |
| Quality judging | Specialised reviewer agent, code rubric | Evaluator-optimizer; different-vendor review is a design choice, not a proven requirement [S1] | Self-review by the same model misses its own errors; an orchestrator grading itself is conflicted |
| Explain state to the owner | LLM narrator, read-only | NIST requires defined oversight; OWASP warns of human-agent trust exploitation [S27][S26] | Code logs are accurate but unreadable; an LLM narrator can be confidently wrong |
| Budget/rate-limit control | Code | Gas Town scheduler prevents rate-limit exhaustion [S17] | An LLM cannot reliably count tokens or respect subscription limits |
| Approval and merge | Human only | Fixed constraint; GitHub/Copilot keep human merge [S15] | An orchestrator with merge rights violates the core safety property |

## 6. Strongest case FOR

The pipeline contains genuinely ambiguous judgments that code handles badly. Decomposing an approved plan into groups requires understanding semantic coupling — two tasks may touch different files but share a data model. Classifying a failure as local, plan-level or goal-level requires reading a diff, test output and the Charter together. Noticing that a run is circling or drifting requires comparing many turns, not one exit code. Explaining state to a non-coder owner requires translation, not log dumping. These are exactly the tasks where LLM judgment outperforms rules.

The evidence supports this narrowly. Magentic-One’s orchestrator plans, tracks progress and re-plans on open-ended tasks [S22]. Anthropic’s orchestrator-workers pattern exists because subtasks in multi-file coding are not known in advance [S1]. The 2026 coding-team study found planning is the most valuable stage to delegate, and cheap planner models can capture much of the gain [S24]. MAST shows failures cluster in system design, misalignment and verification [S20] — all judgment-heavy places where a well-prompted LLM can add signal. And a bounded “propose the next move from this list” design captures most of this value without giving the model the wheel.

## 7. Strongest case AGAINST

SteerMe’s pipeline is already known. The stages, approvals, retry limits and gates are fixed by design. That is precisely the condition under which every major vendor says use a workflow, not an agent: Anthropic says workflows give “predictability and consistency for well-defined tasks” [S1]; Azure says use the lowest complexity and deterministic routing [S6]; Google’s workflow agents explicitly do not consult a model for orchestration [S7]; OpenAI says maximise a single agent first [S4]. A full orchestrator would replace a deterministic, testable state machine with a stochastic one.

The failure evidence is direct. Multi-agent systems fail through system design, inter-agent misalignment and weak verification [S20]. Agents over-spawn, over-search and declare victory early [S2][S3]. On coding benchmarks, Agentless beat open-source agents at $0.70 [S21]; 2026 scaling work found effects from +80.8% to −70.0%, with capability saturation and tool-heavy overhead [S23]; coding teams cost 3–7× [S24]; Vals found only one statistically significant gain among eight setups [S25]. For a single-user Windows machine on subscription rate limits, 15× token use [S2] is not a theoretical concern.

There is also a governance argument. A non-coder owner cannot audit an LLM’s reasons. An orchestrator that can choose the next stage can, in effect, skip a check or soften an acceptance criterion. Code cannot be talked into skipping a gate; an LLM can. The safest architecture keeps approval, merge and budget authority outside the model entirely.

## 8. Safety and control

**Authority matrix.** The agent may: propose a decomposition, propose a next move from an allow-list, diagnose a failure, draft an explanation, draft a worker answer. It must never: approve the Charter or plan, merge or push to main, change acceptance criteria, grant permissions, delete branches or data, exceed a token/time budget, mark a criterion passed without evidence, edit its own logs, or call a stage that code has not authorised.

**Permissions.** Run every agent in a sandbox with least privilege; separate read/write scopes; no network by default. Azure recommends least privilege and audit trails [S6]; Codex uses an OS sandbox plus approval policy [S14]; Claude Code enforces permissions around tools [S12].

**Prompt injection through worker output.** Worker output, diffs, test logs and issue text are untrusted data. OWASP says agents “cannot reliably distinguish instructions from related content” and recommends treating all natural-language inputs as untrusted, locking system prompts, and requiring human approval for goal-changing actions [S26]. Claude Code’s auto mode already treats an approval claim relayed from another agent as untrusted input [S12]. SteerMe should do the same: never let a worker’s message authorise a stage transition.

**Loops and hidden decisions.** Cap iterations and wall-clock time; detect no-progress by repeated diffs, unchanged test results and repeated reasons; escalate to the owner. Every LLM decision should be a structured record: decision, chosen move, reason, evidence references, confidence, alternatives rejected, token cost. Append-only; replayable; overridable by the owner. The record is the audit trail, not the chat transcript.

**Keeping a model from skipping a check.** Put checks outside the model’s toolset. Gates are code transitions, not tools the model can call. Approval produces a signed token that the state machine requires. CI and branch protection are enforced by the forge, not the agent. The reviewer is a separate call with a fixed rubric. The orchestrator can propose “run Guardian”, but only code can transition to “Guardian passed”. This is the practical meaning of Azure’s deterministic routing and OpenAI’s guardrail tripwires [S6][S4].

## 9. Practical design if one is used

- **Fresh call per decision, not one long session.** A decision call gets a compact packet: Charter, approved plan, current group/task, diff summary, test output, recent decision records, remaining budget, allowed moves. Fresh calls avoid context drift and make each decision replayable. Use a long-lived session only for the read-only narrator, and even then persist its summaries.
- **What it sees.** Only the minimum needed: no full repository, no secrets, no other vendors’ credentials. Prefer file references and structured summaries over raw logs. Anthropic’s filesystem-handoff pattern is the model here [S2].
- **Structured output.** JSON schema with `decision`, `reason`, `evidence_refs`, `confidence`, `proposed_next_move` from a closed enum, `questions_for_owner`. Reject anything outside the enum. Tool calls are for reading evidence, not for executing stage transitions.
- **Model strength.** Strong model for decomposition and failure triage; cheap model for narration and simple classification. Do not let the model choose its own model; code maps decision type to an allow-listed model.
- **Process exit at approvals.** Persist the decision record and the state before exiting. On resume, code validates that the approval token matches the pending transition. This is the same durable-HITL pattern Azure recommends [S6].
- **Rate limits.** Queue decisions; cap calls per run; per-vendor concurrency limits; fall back to a cheaper model or park. Gas Town’s scheduler is a working example of capacity-aware dispatch [S17].
- **Testing.** Replay historical traces offline; golden sets of failure scenarios with expected triage; inject prompt injection into worker output; shadow-mode the orchestrator and compare its proposed move with what code/human chose; track acceptance rate, false-park rate, missed-check rate, cost per decision and owner minutes saved. Use LLM-as-judge only for explanation quality, not for gate decisions.

## 10. Options

| Option | What it gives | Cost | When it fails |
|---|---|---|---|
| **(a) No orchestrator; code + single-purpose AI** | Determinism, auditability, low tokens, easy testing | Low build; higher owner time at parks | Novel failures, semantic decomposition and explanation remain weak |
| **(b) LLM runs the whole pipeline, stages as tools** | Maximum adaptability; one place to reason | High tokens, high build, hard to test; owner must trust opaque decisions | Skips or softens gates; loops; cost blowout; poor fit for fixed pipeline |
| **(c) LLM orchestrator only inside coding (plan → assembled result)** | Handles task-level surprises without risking approvals | Medium-high tokens/build | Still duplicates code scheduler; can conflict with Decomposer/Assembler |
| **(d) LLM proposes next move from allow-list; code checks and executes** | Captures judgment value; keeps authority in code; easy to log | Medium build; low-medium tokens | Proposal quality may be poor; extra latency; owner may over-trust suggestions |
| **(e) LLM supervisor: watches, warns, explains** | Best owner experience; no execution authority; low risk | Low-medium build; low tokens | Warnings may be noisy; narrator can be wrong; does not fix failures |
| **(f) Specialised agents per role (decomposer, triager, narrator)** | Each role independently testable and replaceable | Medium build; moderate tokens | More integration points; handoff context loss |

## 11. Recommendation

**The claim is partly right.** An orchestrator LLM is not needed as the controller of SteerMe. Code should remain the workflow engine. But the pipeline does contain judgment points where a single-purpose AI call or a bounded “propose next move” agent is clearly better than rules.

**Give it these roles:** decomposition proposal, failure triage (local/plan/goal), drift and circle advisory, owner explanation, and answering worker questions from a fixed answer book or parking them. **Do not give it:** stage sequencing, approval, merge, budget enforcement, permission grants, acceptance-criteria sign-off, final quality verdict, or the ability to alter logs.

**When to introduce it:** after the pipeline runs end-to-end and you have traces. Start with (e), the read-only narrator, because it is cheap and immediately useful to a non-coder owner. Add (d) for failure triage and decomposition only when the traces show code rules failing. Do not build (b).

**What would change this answer:** if more than ~20–30% of parks are misclassified by code, or the owner spends more than ~15 minutes per park, add an LLM triager. If shadow-mode next-move proposals are accepted >90% of the time at <10% of run token cost, promote (d). If a full orchestrator (b) beats code control on quality at acceptable cost in a controlled shadow run, revisit. Conversely, if LLM proposals are accepted <80% or add >20% cost/time, drop them.

## Sources

- [S1] Anthropic, “Building effective agents,” 2024-12-19. https://www.anthropic.com/engineering/building-effective-agents — “workflows offer predictability and consistency for well-defined tasks.”
- [S2] Anthropic, “How we built our multi-agent research system,” 2025-06-13. https://www.anthropic.com/engineering/multi-agent-research-system — “most coding tasks involve fewer truly parallelizable tasks than research.”
- [S3] Anthropic, “Effective harnesses for long-running agents,” 2025-11-26. https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents — “a later agent instance would … declare the job done.”
- [S4] OpenAI, “A practical guide to building agents.” https://openai.com/business/guides-and-resources/a-practical-guide-to-building-ai-agents — “maximize a single agent’s capabilities first.”
- [S5] OpenAI Agents SDK, “Agent orchestration.” https://openai.github.io/openai-agents-python/multi_agent — “Orchestrating via code: determining the flow of agents via your code.”
- [S6] Microsoft Azure Architecture Center, “AI agent orchestration patterns,” updated 2026-12-09. https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns — “The choice of which agent gets invoked next is deterministically defined.”
- [S7] Google ADK, “Template agent workflows.” https://google.github.io/adk-docs/agents/workflow-agents/ — “without consulting an AI model for assistance with the orchestration.”
- [S8] AWS Prescriptive Guidance, “Workflow for orchestration.” https://docs.aws.amazon.com/prescriptive-guidance/latest/agentic-ai-patterns/workflow-for-orchestration.html — “A central orchestrator agent uses an LLM to plan, decompose, and delegate.”
- [S9] LangChain, “Multi-agent.” https://docs.langchain.com/oss/python/langgraph/multi-agent — “A main agent coordinates subagents as tools.”
- [S10] CrewAI, “Processes.” https://docs.crewai.com/en/concepts/processes — “the manager allocates tasks to agents based on their capabilities.”
- [S11] Cognition, “Don’t Build Multi-Agents,” 2025-06-12. https://cognition.ai/blog/dont-build-multi-agents — “running multiple agents in collaboration only results in fragile systems.”
- [S12] Claude Code, “Orchestrate teams of Claude Code sessions.” https://code.claude.com/docs/en/agent-teams — “Claude plans, assigns, and supervises a group of workers”; “In non-interactive mode … Claude doesn’t spawn teammates.”
- [S13] Claude Code, “Run agents in parallel.” https://code.claude.com/docs/en/agents — “Claude delegates and collects results inside one conversation.”
- [S14] OpenAI, “Codex cloud environments.” https://developers.openai.com/codex/cloud/environments — “The harness runs commands in the sandbox directly.”
- [S15] GitHub, “GitHub Copilot on GitHub.com and GitHub Mobile.” https://docs.github.com/en/copilot/concepts/agents/coding-agent/about-coding-agent — “Copilot can research a repository, plan changes, and implement them.”
- [S16] OpenHands, “Backend Architecture.” https://docs.all-hands.dev/usage/architecture/backend — “The backend is responsible for … executing the agents.”
- [S17] Gas Town README. https://github.com/steveyegge/gastown — “The Mayor is a Claude Code instance with full context”; “polecats never push directly to main.”
- [S18] GitHub Spec Kit README. https://github.com/github/spec-kit — “Run these skills in your agent’s chat … one at a time, reviewing each result.”
- [S19] Kiro, “Specs.” https://kiro.dev/docs/specs/ — “Kiro builds a dependency graph of the tasks.”
- [S20] Cemri et al., “Why Do Multi-Agent LLM Systems Fail?” arXiv:2503.13657. https://arxiv.org/abs/2503.13657 — “14 unique modes, clustered into 3 categories.”
- [S21] Xia et al., “Agentless.” arXiv:2407.01489. https://arxiv.org/abs/2407.01489 — “both the highest performance … and low cost.”
- [S22] Fourney et al., “Magentic-One.” arXiv:2411.04468. https://arxiv.org/abs/2411.04468 — “a lead agent, the Orchestrator, plans, tracks progress, and re-plans.”
- [S23] Kim et al., “Towards a Science of Scaling Agent Systems.” arXiv:2512.08296. https://arxiv.org/abs/2512.08296 — “from +80.8% … to −70.0%.”
- [S24] Samway et al., “Scaling Inference-Time Compute with Teams of Coding Agents.” arXiv:2610.17471. https://arxiv.org/abs/2610.17471 — “teams outperform solo agents but cost three to seven times as much.”
- [S25] Vals AI, “Do Agent Teams Pay Off?” 2026-10-09. https://www.vals.ai/blogs/multi-agent-vibe-code-bench — “only one difference in score was statistically significant.”
- [S26] OWASP, “ASI01: Agent Goal Hijack,” Top 10 for Agentic Applications 2026. https://genai.owasp.org/agentic-applications-2026/asi01-agent-goal-hijack/ — “agents … cannot reliably distinguish instructions from related content.”
- [S27] NIST, “AI RMF Core.” https://airc.nist.gov/airmf-resources/airmf/5-sec-core/ — “Processes for human oversight are defined, assessed, and documented.”
- [S28] ISO/IEC 42001:2023. https://www.iso.org/standard/42001 — “specifies requirements for … an Artificial Intelligence Management System.”
- [S29] A2A Protocol. https://a2a-protocol.org/latest/ — “open protocol enabling communication and interoperability between opaque agentic applications.”