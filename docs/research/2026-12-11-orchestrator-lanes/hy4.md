# Does SteerMe need an orchestrator LLM agent?

**Terms.** Sources use "orchestrator" for all three things: (i) an **orchestrator agent** — an LLM deciding at runtime what happens next (OpenAI's "manager", LangGraph "supervisor", CrewAI hierarchical manager, Microsoft "magentic manager", Anthropic's Research "lead agent"); (ii) a **workflow engine** — code deciding next steps (Anthropic's "orchestrator-workers" is explicitly classed as a *workflow*, Google ADK's "workflow agents", AWS Strands graphs, Strands' "workflow in your code", Microsoft's sequential pattern); (iii) **single-purpose AI decisions** inside code (Anthropic routing/evaluator patterns, Spec Kit's artifact steps). A2A is only a *communication protocol*, not a controller. When a vendor says "use an orchestrator", check which of these it means.

## 1. Vendor and standards guidance

**Agreement on the default:** start simple, add autonomy only when measured value justifies it. Anthropic: "Workflows are systems where LLMs and tools are orchestrated through predefined code paths"; add complexity "only when it demonstrably improves outcomes." OpenAI: "maximize a single agent's capabilities first"; "Use orchestration patterns that match your complexity level." Microsoft: "Use the lowest level of complexity that reliably meets your requirements." Strands: "Most tasks do not" need more than one agent. LangChain: "not every complex task requires this approach."

**Agreement on where LLM control earns its place:** unpredictable subtasks, parallelizable work, dynamic routing, and open-ended problems. Anthropic's orchestrator-workers is recommended "in coding, for example, the number of files that need to be changed ... depend[s] on the task". Google ADK says its workflow agents run "without consulting an AI model for assistance with the orchestration" and are deterministic; ADK has now superseded them with graph/dynamic workflows. OpenAI's manager/handoff, Microsoft's magentic "task ledger", Strands agents-as-tools, and CrewAI's manager ("allocates tasks to agents based on their capabilities") are LLM-controlled options layered on code.

**Differences:** Microsoft and Strands are most explicit that code should own deadlines, cancellation, approval gates, audit logging, retries and output validation — "A bare orchestrator does the routing but enforces nothing." OpenAI treats guardrails as first-class runtime objects; Anthropic emphasises tool design and evaluation over frameworks; Cognition dissents hardest: "actions carry implicit decisions, and conflicting decisions carry bad results", favouring a "single-threaded linear agent". AWS's "Supervisor Agent" guidance is an LLM router, but its own docs offer code graphs as a peer option.

**Standards:** there is no published standard that says "use an orchestrator LLM". NIST launched an AI Agent Standards Initiative in Feb 2026 (identity, security, interoperability); its Feb 2026 NCCoE concept paper is still a draft/RFI. OWASP's Top 10 for Agentic Applications (Dec 2025) is the substantive agentic guidance: least agency, least privilege, goal hijack, cascading failures, audit. ISO/IEC 42001-style management-system guidance exists generically; UNVERIFIED whether any ISO document prescribes orchestration architecture.

## 2. What real coding systems do

| System | Who holds control | LLM decisions observed |
|---|---|---|
| Claude Code subagents/teams | Both: lead LLM decides spawning/delegation; Code enforces permissions, task list, hooks | Spawn, model choice, task assignment, synthesis; `TaskCompleted` hook can block completion |
| OpenAI agents / Codex-style harness | Both: SDK loop is code; manager/handoff agents route | Which specialist to call, when to finish; Codex-specific control UNVERIFIED |
| Cursor | Worker LLM drives editing; orchestration details UNVERIFIED (used as tool in METR RCT) | Code edits; planning UNVERIFIED |
| Devin | Both: single long-running agent within harness; humans review PRs | Scoping, planning, edits, autofix; Cognition says break large work into "smaller, isolated tasks across separate sessions" |
| GitHub Copilot coding agent / Agent HQ | Code dominates: issue assignment triggers a session; GitHub enforces branch, CI, merge | Plan, edit, self-review; agent "cannot approve or merge a pull request" |
| OpenHands | UNVERIFIED (not opened) | — |
| MetaGPT / ChatDev | LLM role-play "companies"; code fixes workflow; MAST found them failure-prone | Role decisions, termination — a workflow fix giving the CEO final say added +9.4% success |
| Spec Kit | Code/templates: Specify→Plan→Tasks→Implement→Converge; agent-neutral, 41 integrations | Content within each phase; process steps are artifacts and quality gates |
| Gas Town | UNVERIFIED (search results only): reported code+backlog coordination of many agents | — |
| LangGraph/CrewAI/Strands frameworks | Developer chooses: graph/workflow (code) or supervisor/swarm (LLM) | Routing, delegation, termination |

Pattern: **the outer lifecycle (approve, branch, CI, merge, meter) is code even where the inner work is agentic.**

## 3. Evidence

| Evidence | Finding | Strength / transfer |
|---|---|---|
| Anthropic multi-agent research (2025) | Multi-agent beat single Opus by 90.2% on internal *research* eval; 15× chat token use; "most coding tasks involve fewer truly parallelizable tasks than research" | Strong internal eval, vendor-authored, domain mismatch — weak transfer to sequential coding |
| Google scaling study (2025/26, 180 configs) | +80.9% on decomposable finance, −39–70% on sequential planning; independent agents amplify errors 17.2×, centralised 4.4×; predictive model 87% held-out | Strongest systematic architecture evidence; no real SWE-bench task in its four benchmarks — suggestive for SteerMe's sequential spine |
| MAST (NeurIPS 2025) | 1,642 traces, 7 MAS; "41% to 86.7% failure rate"; 14 modes; role-spec fix +9.4%, verification fix +15.6% | Strong for failure *types* (repetition, derailment, premature termination, weak verification); not a workflow-vs-agent A/B |
| Agentless (2024) | Three fixed phases, "without letting the LLM decide future actions", 32.00% SWE-bench Lite at $0.70 | High-quality but old benchmark; shows structured pipelines can be competitive — moderate transfer |
| METR RCT (2025; updated 2026) | Early-2025 tools: "19% longer"; 2026 update: "gives us an unreliable signal", likely speedup now | Strong method, stale treatment; about human productivity, not orchestration |
| Cognition productivity estimator (2026) | LLM judge over full traces: r_log 0.74, noisy per session, unbiased in aggregate | Useful for Sage-style measurement, not for orchestration choice |
| Anthropic long-running harness (2025) | Fresh sessions need initializer + progress file + feature list; "each new session begins with no memory"; agents mark done prematurely | Directly transfers to SteerMe's exit-and-resume design |
| Anthropic Managed Agents (2026) | Durable event log, brain/hands separation; "tokens are never reachable from the sandbox" | Architecture evidence for logging and injection containment |

**Against the orchestrator hypothesis:** Agentless, MAST's structural-fix results, Google's sequential penalty, Cognition's context argument, Spec Kit's code-defined process, GitHub's permission-enforced agent. **For it:** Anthropic's research result and coding-specific orchestrator-workers rationale, Google's centralised error containment (4.4× vs 17.2×), Microsoft's magentic pattern for open-ended work with a reviewable ledger, Claude Code teams for parallel research/review.

## 4. Roles

| Role | Usual holder | What goes wrong if misassigned |
|---|---|---|
| Decomposition into groups, seq/parallel | Code from approved plan (Spec Kit, MAST structural fixes); LLM when subtasks unpredictable (Anthropic) | LLM renegotiates approved scope; code cannot handle unforeseen file sets |
| Model selection | Code/rules (OpenAI guide: start capable, swap smaller; Claude Code validates against allowlist) | LLM may burn premium model on triage or pick a weak judge |
| Context/memory curation | Harness/code (Anthropic harness, Managed Agents, LangChain "context engineering") | "Game of telephone"; lost decisions; MAST FM-1.4/2.4 |
| Progress monitoring, loop/drift detection | Code counters + checkpoints; LLM for nuanced "stalled" judgement | LLM declares victory early (Anthropic) or loops (MAST FM-1.3) |
| Failure triage (local/plan/goal) | Code for retry limits; LLM proposes cause; human for goal-level | Autonomously re-planning past an approved Charter breaks the human gate |
| Answer worker questions | Human owner or code-provided artifacts; Claude Code allows direct human→teammate messages | Agent-to-agent "approval" is untrusted (Claude Code classifier treats it as such) |
| Quality judging | Separate reviewer + deterministic tests (Guardian/Assembler; MAST multi-level verification) | Same-model self-review; superficial checks (MAST FM-3.2/3.3) |
| Plain-language explanation | Code template from durable state; LLM for summarisation | Hidden rationale; owner cannot overrule what they cannot see |
| Budget control | Code/metering (subscription caps) | LLM has no trustworthy view of quota and incentives to spend |
| Approvals/merge | Human only (GitHub enforcement is the model) | Catastrophic if delegated |

## 5. Strongest case FOR / AGAINST

**FOR.** SteerMe already has the substrate an orchestrator needs: durable SQLite state, one-job calls, metered tokens, approval exits. The hard part — unseen file sets, ambiguous failures, drift, worker questions — is exactly where Anthropic's orchestrator-workers applies, and Google shows a central orchestrator is a "validation bottleneck" that cuts error amplification 4.4× vs 17.2×. A neutral LLM reading structured packets could decompose a Charter, notice circularity, and explain state to a non-coder far more cheaply than the owner learning the state machine. It is also the only role that naturally owns *cross-stage coherence* — knowledge passing from task 3 to task 7 — which no single-purpose call currently owns.

**AGAINST.** SteerMe's spine is already the recommended architecture: fixed rules, retries, parking. MAST shows the dominant failure modes are *structural* (repetition, premature termination, weak verification) and that workflow fixes beat prompt fixes. Google found multi-agent coordination *degrades* sequential work by up to 70%; SteerMe's groups are sequential "now". Agentless and Spec Kit show competitive results without runtime LLM control. Adding an orchestrator adds 15×-class token burn (Anthropic's research figure), a new prompt-injection surface through worker diffs/logs, new nondeterminism in a tool whose selling point is predictability for a non-coder, and a new actor to audit. Every job it could do already has a cheap single-purpose-call version.

## 6. Safety and control

Give it **read access to structured status packets and a constrained proposal vocabulary**; never give it write access to files, git, CI, branch protection, the approval gate, the merge button, retry counters or budget. Approval and merge remain code-enforced human acts, as in GitHub's cloud agent. Treat all worker output as untrusted data: OWASP ASI01/06/07/08, Anthropic's token-vault separation, and Claude Code's rule that a message from another agent cannot answer a permission prompt. Prevent skipped checks by putting gates *outside* the model: hooks that exit non-zero (`TaskCompleted`, `TeammateIdle`), deterministic test/CI requirements, and code-level state transitions. Log every proposal, accepted or rejected, with reason and token cost; allow the owner to overrule by editing state, not by persuading the agent. Bounded rounds and circuit breakers; a parked change is the default failure mode.

## 7. Practical design if used

Use **fresh stateless calls**, not a long-lived session: one call per decision, with a small packet (Charter acceptance criteria, current stage, last N structured events, diff summaries, budget remaining, allowed moves). Require a **structured output** (`next_move`, `reason`, `confidence`, `evidence_ids`); code validates against the enum and executes — this is option (d), not true agent control. Model: a strong mid-tier model for decomposition/triage, small model for summaries; use the OpenAI baseline-then-shrink procedure. Rate limits: the call runs once per transition, cached, never in a retry loop; process exits at approvals as today, and the call is re-run from SQLite state on resume. Test as a classifier over recorded historical runs: gold labels for "park / continue / escalate", plus adversarial injection cases and a shadow-mode period where suggestions are logged but not applied.

## 8. Options

- **(a) Code only + single-purpose calls.** Gives determinism, low tokens, easy audit. Cost: no cross-stage judgement; repeats triage. Fails when a Charter is genuinely ambiguous or a worker asks a novel question.
- **(b) LLM runs whole pipeline via tools.** Gives flexibility and one coherent "mind". Cost: highest tokens, weakest audit, injection exposure, conflicts with fixed approvals. Fails on sequential work (Google) and whenever the model skips a check.
- **(c) LLM inside Forge→Assembler only.** Gives adaptive task handling where variability is real, with code outside. Cost: moderate; boundary disputes over who re-plans. Fails if it starts rewriting approved acceptance criteria.
- **(d) LLM proposes from allowed moves; code executes.** Gives judgement without authority; fits your state machine and exit/resume. Cost: one extra call per transition, enum maintenance. Fails if the allowed-move list is too coarse (then it is just noise) or too permissive.
- **(e) Watch/warn/explain supervisor.** Gives drift detection and plain-language state to a non-coder at low risk. Cost: advice may be ignored; no failure recovery. Fails if mistaken for control.
- **Others:** (f) a *maintenance* LLM for cross-task knowledge and Sage lessons (offline, no runtime authority); (g) a parallel-review council for Guardian only, matching Claude Code's research/review use case; (h) human-in-the-loop L1 escalation — owner answers worker questions through a command, no LLM in the loop.

## 9. Recommendation

**Partly right.** The claim is wrong as "an orchestrator agent must run SteerMe"; right for a narrow set of judgement roles. Keep the state machine, retry counters, approvals, model routing, metering and merges in code. Introduce, in this order: **(e)** an explain/drift supervisor over structured events, then **(d)** a move proposer with code validation; later **(c)** only if measured re-planning occurs. Give the LLM: decomposition *suggestions*, drift/loop warnings, failure-cause hypotheses, knowledge distillation, plain-language state. Deny it: approval, merge, retry limits, budget, direct file/git access, and final acceptance judgement. Trigger introduction when ≥20% of parks have "unclear cause/plan mismatch" or the owner repeatedly cannot tell what to do next. Change the answer if a 30-change A/B shows no reduction in parks/rework per token, or if worker-output injection reaches a gate.

**Evidence against this recommendation:** centralised orchestrators cut error amplification in Google's study, and Anthropic's coding-specific orchestrator-workers rationale is strong; a code-only pipeline could stall exactly where unpredicted files appear. Those are the conditions under which (b)/(c) should be reconsidered.

## Sources
- [Anthropic, Building effective agents](https://www.anthropic.com/research/building-effective-agents) — "Workflows are systems where LLMs and tools are orchestrated through predefined code paths."
- [Anthropic, How we built our multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system) — "most coding tasks involve fewer truly parallelizable tasks than research"
- [Anthropic, Effective harnesses for long-running agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents) — "each new session begins with no memory of what came before"
- [Anthropic, Scaling Managed Agents](https://www.anthropic.com/research/managed-agents) — "the structural fix was to make sure the tokens are never reachable from the sandbox"
- [OpenAI, A practical guide to building agents](https://openai.com/business/guides-and-resources/a-practical-guide-to-building-ai-agents/) — "maximize a single agent's capabilities first"
- [Microsoft, AI agent orchestration patterns](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) — "Use the lowest level of complexity that reliably meets your requirements."
- [Google ADK, Template agent workflows](https://google.github.io/adk-docs/agents/workflow-agents/) — "without consulting an AI model for assistance with the orchestration"
- [Google ADK, A2A introduction](https://google.github.io/adk-docs/a2a/intro/) — "A2A defines the standard protocol for this communication."
- [AWS Strands, Choose a multi-agent pattern](https://strandsagents.com/docs/user-guide/sdk/multi-agent/multi-agent-patterns/) — "A bare orchestrator does the routing but enforces nothing."
- [LangChain, Multi-agent](https://docs.langchain.com/oss/python/langchain/multi-agent) — "not every complex task requires this approach"
- [CrewAI, Processes](https://docs.crewai.com/en/concepts/processes) — "manager allocates tasks to agents based on their capabilities"
- [Cognition, Don't Build Multi-Agents](https://www.cognition.com/blog/dont-build-multi-agents) — "actions carry implicit decisions, and conflicting decisions carry bad results"
- [Cognition, How Cognition Uses Devin to Build Devin](https://www.cognition.com/blog/how-cognition-uses-devin-to-build-devin) — "Large-scale challenges should be broken into smaller, isolated tasks across separate sessions."
- [Cognition, Estimating Productivity](https://www.cognition.com/blog/ai-productivity) — "credit only the work the user did not specify"
- [Claude Code, Agent teams](https://code.claude.com/docs/en/agent-teams) — "uses significantly more tokens than a single session"
- [GitHub, Copilot cloud agent risks](https://docs.github.com/en/copilot/concepts/agents/cloud-agent/risks-and-mitigations) — "cannot approve or merge a pull request"
- [GitHub Spec Kit](https://github.github.com/spec-kit/) — "Specify → Plan → Tasks → Implement → Converge"
- [OWASP, Top 10 for Agentic Applications 2026](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/) — "globally peer-reviewed framework"
- [NIST, AI Agent Standards Initiative](https://www.nist.gov/news-events/news/2026/02/announcing-ai-agent-standards-initiative-interoperable-and-secure) — "foster industry-led technical standards and protocols"
- [MAST, Why Do Multi-Agent LLM Systems Fail?](https://arxiv.org/html/2503.13657v3) — "41% to 86.7% failure rate on 7 state-of-the-art (SOTA) open-source MAS"
- [Google Research, Science of scaling agent systems](https://research.google/blog/towards-a-science-of-scaling-agent-systems-when-and-why-agent-systems-work/) — "centralized systems ... contained this amplification to just 4.4x"
- [Agentless](https://arxiv.org/abs/2407.01489) — "without letting the LLM decide future actions or operate with complex tools"
- [METR, Early-2025 developer RCT](https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/) — "they take 19% longer than without—AI makes them slower"
- [METR, 2026 experiment update](https://metr.org/blog/2026-02-24-uplift-update/) — "gives us an unreliable signal"