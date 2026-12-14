# Research report: Re-planning a change without throwing away good work

**Scope note.** Standards describe processes and responsibilities; they do not prescribe a universal “L0–L3” classification or say to re-review an entire plan after every defect. Product and agent workflows vary. The recommendations below are a design proposal for SteerMe, not a quoted standard.

## 1. Professional practice

**Agile and Scrum.** Scrum treats the Sprint Goal as the stable commitment and the Sprint Backlog as adaptable. The team may refine or renegotiate scope with the Product Owner as it learns, provided it does not endanger the goal. If that goal becomes obsolete, only the Product Owner can cancel the Sprint. This is a useful precedent for letting a team repair its route while reserving changes to the outcome for the owner. It does not require the team to re-plan every task or review the entire project plan after each problem. [Scrum Guide](https://scrumguides.org/scrum-guide.html)

**Change control and configuration management.** The current [ISO/IEC/IEEE 12207:2026](https://www.iso.org/standard/90219.html) gives a life-cycle process framework, permits iterative and recursive application, and does not mandate a specific method. [ISO 10007:2017](https://www.iso.org/standard/10007) addresses configuration management. A concrete older 12207 edition describes the familiar discipline: record the change, analyze its scope and criticality, verify the problem, present options, obtain approval, identify affected items, and define tests for changed and unchanged parts. That is a useful pattern, but its detailed wording is from **12207:2008**, which is superseded; it should not be presented as the current edition’s text. [ISO/IEC/IEEE 12207:2008, via NASA](https://swehb.nasa.gov/download/attachments/16450347/12207-2008.pdf?api=v2#page=68)

The published [ISO/IEC/IEEE 29148:2018](https://committee.iso.org/standard/72089.html) concerns requirements engineering and associated information items; its page says the 2018 edition was confirmed in 2024 and also lists a draft replacement. It provides relevant requirements-management context, but no public abstract establishes a universal implementation-time re-plan taxonomy.

**Rolling-wave planning.** PMI describes rolling-wave or emergent planning as detailing near-term work and elaborating future work as evidence arrives through tests, prototypes, pilots, or experiments. It supports keeping long-range plans provisional; it does not itself specify an approval gate or change-classification scheme. [PMI, “Project Planning Styles in Dynamic Changing Environments”](https://www.pmi.org/learning/library/project-planning-dynamic-changing-environments-6423)

**Shape Up.** Shape Up sets an appetite (time budget), then hammers scope to fit. Its circuit breaker cancels a project that does not ship within the cycle by default, rather than automatically extending it. It offers a useful anti-thrash principle: spend effort on options that fit the agreed investment, and stop or reshape when they do not. It does not recommend preserving every completed part regardless of whether it remains useful. [Shape Up, “Decide When to Stop”](https://basecamp.com/shapeup/3.5-chapter-14)

**Architecture records and evolution.** A decision record makes an architectural choice, rationale, and consequences visible. When an accepted decision is materially replaced, Fowler recommends a new record linked from the old one and marks the old decision “superseded”; that preserves history instead of silently rewriting it. [Martin Fowler, “Architecture Decision Record”](https://martinfowler.com/bliki/ArchitectureDecisionRecord.html) Evolutionary architecture and fitness functions add a related idea: make important qualities testable continuously. A fitness check can reveal that a supposedly local change violates a system constraint, although a failed check does not by itself prove the plan is wrong.

**Dependency and interface methods.** The Mikado Method surfaces hidden dependencies and breaks a large refactor into smaller steps, using a graph to organize the work. [Mikado Method](https://mikadomethod.info/) Branch by abstraction allows a supplier or library replacement to proceed in small compatible steps behind an abstraction. [Martin Fowler, “Branch By Abstraction”](https://martinfowler.com/bliki/BranchByAbstraction.html) Contract tests check that a producer and consumer share working assumptions about an integration point; they can expose incompatible group interfaces before final assembly. [Pact Docs](https://docs.pact.io/)

**Traceability and DSM.** Link criteria to tests, tasks, files, interfaces, assumptions, and groups. Then a changed requirement or interface can be traced through the planned work and verification. A 2026 exploratory software change framework models links across goals, behaviors, and components and uses direct and indirect propagation to estimate impact; its authors note manual mapping and limited evaluation, so treat a dependency matrix as decision support, not a complete or authoritative blast-radius oracle. [Software Quality Journal, change framework](https://link.springer.com/article/10.1007/s11219-026-09749-4)

## 2. AI agent systems

Agent research and frameworks describe several **execution patterns**, not a shared software-engineering standard for approving re-plans.

- **Plan-and-execute:** Common graph designs separate a planner, a step executor, and a re-planner. A re-planner can keep completed results and rewrite only outstanding steps. That pattern fits a delta plan, but the graph, triggers, validation, and approval policy are application choices; “LangGraph” alone does not guarantee them.
- **ReAct:** Interleaves reasoning, action, and observation; its authors describe updating action plans and handling exceptions from new evidence. It is adaptive at the next-action level, but does not inherently produce a versioned integration-plan delta. [ReAct paper](https://arxiv.org/abs/2210.03629)
- **Reflexion:** Uses feedback to create textual reflections in episodic memory for later trials. This can improve retries, but a remembered lesson is not a controlled plan amendment or proof that prior work remains valid. [Reflexion paper](https://arxiv.org/abs/2303.11366)
- **ADaPT:** Recursively decomposes a subtask when the executor cannot complete it. That is targeted expansion of a difficult part, not necessarily replanning the whole remaining project. [ADaPT, ACL Anthology](https://aclanthology.org/2024.findings-naacl.264/)
- **Classical planning / MAPE-K:** Execution monitoring compares observed state with expected conditions; when a plan is invalid, systems may repair it or plan again. Work on partial-order plans specifically focuses monitoring on conditions relevant to plan validity and repairing violated dependencies. MAPE-K provides a feedback architecture—monitor, analyze, plan, execute, with shared knowledge—rather than a particular classification policy. [IJCAI plan monitoring](https://ijcai.org/proceedings/2011/330), [IBM autonomic computing reference architecture](https://public.dhe.ibm.com/software/dw/autonomic/books/fpu0mst.htm)

Coding tools mostly expose **session-level** feedback rather than a cross-session, integration-plan repair protocol. Codex describes a loop of planning, editing, testing, observing, and repairing, and its plan mode makes an initial approach reviewable. [OpenAI Codex long-horizon tasks](https://developers.openai.com/blog/run-long-horizon-tasks-with-codex) Claude Code documents plan mode and file checkpoints, which can restore edits but do not by themselves establish that work is valid against a revised plan. [Claude Code](https://code.claude.com/docs/en/how-claude-code-works) GitHub Copilot documents steering sessions, addressing review comments, and fixing failing checks. [Copilot sessions](https://docs.github.com/en/copilot/how-tos/github-copilot-app/agent-sessions), [Copilot PRs](https://docs.github.com/en/copilot/how-tos/github-copilot-app/managing-issues-and-pull-requests)

**UNVERIFIED:** Public primary documentation reviewed here does not establish that OpenHands, SWE-agent, Devin, or the named frameworks automatically compute an integration-wide impact delta, quarantine sessions by plan epoch, or decide which completed groups survive a changed architecture. SWE-agent’s documentation emphasizes its agent-computer interface and tool feedback, not such a governance policy. [SWE-agent ACI](https://github.com/SWE-agent/SWE-agent/blob/main/docs/background/aci.md)

Loop controls are distinct from sound re-planning: AutoGen provides message, token, and timeout termination conditions; OpenAI Agents SDK provides a turn limit. These stop runaway execution, but do not determine whether the revised plan is correct. [AutoGen termination](https://microsoft.github.io/autogen/dev/user-guide/agentchat-user-guide/tutorial/termination.html), [OpenAI Agents SDK runner](https://openai.github.io/openai-agents-python/ref/run/)

## 3. Full review versus scoped review

The available guidance supports **impact-based review**, not full-plan review on every local problem. Scrum permits adapting upcoming work while protecting the goal; configuration management analyzes affected items; traceability and dependency analysis help find propagated effects. Classical execution monitoring likewise focuses on conditions that determine whether the remaining plan is still valid. Re-running a whole test suite may still be appropriate at integration or release gates, even when the immediate repair is scoped.

Regression-test selection illustrates the same distinction: select tests related to a change for quicker feedback; run the full suite at a stronger gate. A study of 17 open-source projects describes safe selection as including tests that a change may affect, while noting that selection analysis itself has a cost. Its evidence is about tests, not plan review, so it supports the analogy rather than proving a universal review policy. [FSE paper on test-suite reduction and selection](https://mir.cs.uiuc.edu/~marinov/publications/ShiETAL15ReductionSelection.pdf)

A full integration review is worth its added planner and owner cost when evidence crosses group boundaries: a shared interface or contract changes, a root cause spans groups, an external API invalidates multiple assumptions, acceptance criteria may change, or the impact graph is incomplete or uncertain. Otherwise, reviewing unaffected groups adds cost and risks approval fatigue without new information.

## 4. Keeping finished work

Treat “finished” as **verified against a specific baseline and plan version**, not permanently approved. Keep commits and tests as checkpoints. Git can selectively cherry-pick commits; `git revert` records a new commit that reverses an earlier change. [Git book, patching](https://git-scm.com/book/id/v2/Appendix-C:-Git-Commands-Patching), [git-revert manual](https://git-scm.com/docs/git-revert)

After a plan amendment, label each completed group:

- **Keep:** outside the affected dependency scope; still passes its tests and the applicable criteria on the new integrated baseline.
- **Re-verify:** touched by the change, depends on a changed contract, relied on a failed assumption, or has not been tested on the new baseline.
- **Replace or discard:** cannot satisfy the revised criteria economically or conflicts with the approved new design. Preserve useful tests or commits as evidence, not as approved product work.

Earlier Guardian approval remains historical; it does not certify the revised integrated state. Retained work needs regression checks, and changed contracts need provider/consumer verification. Where possible, compatibility shims can reduce disruption, but add temporary scope that must be tracked for removal.

## 5. Triggers and classification

**UNVERIFIED as an industry-standard taxonomy:** I found no accepted universal mapping of implementation problems to “fix locally / re-plan part / re-plan whole / re-charter / stop.” This should be SteerMe’s explicit policy.

A practical evidence-based classifier can first ask whether the observed failure is an implementation deviation or invalidates the plan:

- **Local fix:** a test fails inside the task, lint breaks, or a textual conflict occurs, while the task still matches its approved design and contracts.
- **Group repair:** a task assumption or design detail fails within one group; revise that group and downstream dependent groups only if their dependencies are affected.
- **Integration re-plan:** a shared interface, group contract, external dependency, cross-group design, semantic merge, repeated same-root-cause failure, or blocking review finding makes multiple groups’ work or order invalid.
- **Charter amendment:** an acceptance criterion is impossible, untestable, no longer desired, or must change. Only the owner can approve this change to the goal or scope.
- **Stop / re-charter:** the remaining work cannot meet the Charter within the agreed effort, risk, or appetite, or repeated repair cannot restore a viable path.

To detect code drift, compare the code and failing evidence to the task packet and approved plan. If the code departed from a still-valid plan, fix the implementation. If it followed the plan but tests or observed constraints show the plan’s assumption or oracle is wrong, repair the plan or revisit the criterion. Ask an independent reviewer to check the diagnosis when those explanations are ambiguous. A false local classification can ship an incompatible architecture; a false structural classification spends tokens and owner attention on unnecessary replanning.

## 6. Human review for a non-coder

Show the owner a one-screen decision, not a code diff: **what failed in plain language; what evidence supports it; which criteria, interfaces, groups, and completed work are affected; what stays valid; and two or three options with time, risk, and quality trade-offs.** Mark whether any criterion or promised behavior changes. Separate “approve this plan delta” from “approve a Charter amendment.”

Automate gathering evidence, dependency traversal, test results, and preparation of the delta. Do not ask the owner to approve ordinary implementation repairs. Keep owner approval for plan changes that alter scope, architecture across groups, acceptance criteria, risk exposure, or the stop/re-charter choice. This resembles change-control practice: analyze and document options before asking the authority to decide.

## 7. Limits and loop controls

Set explicit budgets for **plan-repair rounds, total re-plans per change, model calls/tokens, and time**. Require a new piece of evidence or root cause to justify each additional re-plan; otherwise route back to the existing repair or stop. Re-plan at task/group boundaries unless a safety or correctness issue requires immediate quarantine. Preserve the current branch and stop only work whose assumptions or dependencies are invalidated; independent groups can continue if they pass their stated contracts.

At a cap, park with a concise failure report and options, or propose a Charter change/stop. Do not automatically lower the acceptance bar to escape a loop. Shape Up’s circuit breaker is a precedent for stopping rather than repeatedly extending an unproductive bet. Agent SDK turn limits and AutoGen termination demonstrate enforceable execution caps, though they do not replace project-level policy.

## 8–9. Options and recommendation for SteerMe

| Option | Cost and protection | Where it fails |
|---|---|---|
| **(a) Park only; owner re-plans by hand** | Lowest automatic token cost; avoids agents changing approved scope. | High owner burden; owner must infer technical blast radius and decide what work survives. |
| **(b) Full review after every plan and structural issue** | High token and attention cost; may catch overlooked cross-plan effects. | Repeats the plan approval already given; local fixes trigger needless review and fatigue. “Structural” can still miss a bad test oracle or criterion. |
| **(c) Scoped delta on classified evidence; full review above threshold** | Moderate cost; preserves unaffected work while escalating shared-contract, multi-group, or Charter impacts. | Depends on accurate dependency/assumption data and trustworthy evidence; missed links under-scope the review. |
| **(d) Checkpoint review after each task group, even without a problem** | Predictable overhead; can catch stale assumptions before many groups complete. | Adds review cost on green paths; can become ceremonial unless each checkpoint checks contracts, criteria, and remaining assumptions. |
| **(e) Hybrid: scoped deltas plus scheduled integration checkpoint** | Keeps routine repairs cheap, reviews remaining plan at meaningful boundaries, and spends heavy multi-planner review only on high-impact changes. | Needs explicit gates and a clear unresolved/uncertain state; the classifier must not quietly decide Charter changes. |

**Recommendation: adopt (e), with (c) as the event path.** The owner’s core hypothesis holds that a structural failure may require reviewing the whole integration plan while retaining still-valid work. It does **not** hold as stated if “every structural issue” means a full review each time, or if work is kept merely because it passed earlier.

After initial plan approval, do not repeat a full review by default. For local, evidenced defects, keep the current plan and repair the task. For plan-invalidating events, create an immutable, versioned delta that names the changed assumptions, criteria, groups, dependencies, tests, and completed work disposition; review the entire integration plan only when a shared contract, multi-group dependency, criterion, or substantial uncertainty crosses the escalation threshold. Add one lightweight checkpoint after each group to revalidate the remaining plan. Use an independent reviewer to challenge ambiguous diagnoses, and keep Charter changes with the owner.

This design relies on dependency links and contracts being recorded before implementation. If SteerMe’s groups often share undocumented interfaces, or if evidence shows scoped review misses serious cross-group failures, raise the full-review threshold’s sensitivity and test that policy on real change histories before automating further.

## Sources

Each quotation below is under 20 words; all linked pages were opened.

- [Scrum Guide](https://scrumguides.org/scrum-guide.html) — “Scope may be clarified and renegotiated with the Product Owner as more is learned.”
- [ISO/IEC/IEEE 12207:2026](https://www.iso.org/standard/90219.html) — “The life cycle processes ... can be applied concurrently, iteratively, and recursively.”
- [ISO 10007:2017](https://www.iso.org/standard/10007) — “provides guidance on the use of configuration management”
- [ISO/IEC/IEEE 29148:2018](https://committee.iso.org/standard/72089.html) — “specifies the required processes implemented in the engineering activities that result in requirements”
- [ISO/IEC/IEEE 12207:2008](https://swehb.nasa.gov/download/attachments/16450347/12207-2008.pdf?api=v2#page=68) — “analyze the problem report or modification request for its impact”
- [PMI planning article](https://www.pmi.org/learning/library/project-planning-dynamic-changing-environments-6423) — “starting with a high-level framework plan and then filling the details as they are made available”
- [Shape Up](https://basecamp.com/shapeup/3.5-chapter-14) — “if the work doesn’t get done, the project doesn’t happen.”
- [Fowler, ADR](https://martinfowler.com/bliki/ArchitectureDecisionRecord.html) — “Once an ADR is accepted, it should never be reopened or changed”
- [Mikado Method](https://mikadomethod.info/) — “a process for surfacing hard-to-see dependencies in a codebase”
- [Fowler, Branch by Abstraction](https://martinfowler.com/bliki/BranchByAbstraction.html) — “making a large-scale change to a software system in gradual way”
- [Pact Docs](https://docs.pact.io/) — “contract tests assert that inter-application messages conform to a shared understanding”
- [Software Quality Journal change framework](https://link.springer.com/article/10.1007/s11219-026-09749-4) — “assess the affected components and determine how the change propagates”
- [IJCAI plan monitoring](https://ijcai.org/proceedings/2011/330) — “determine the subset of relevant conditions that preserve plan validity”
- [ReAct paper](https://arxiv.org/abs/2210.03629) — “track, and update action plans as well as handle exceptions”
- [Reflexion paper](https://arxiv.org/abs/2303.11366) — “maintain their own reflective text in an episodic memory buffer”
- [ADaPT paper](https://aclanthology.org/2024.findings-naacl.264/) — “recursively decomposes complex sub-tasks as-needed”
- [IBM autonomic computing](https://public.dhe.ibm.com/software/dw/autonomic/books/fpu0mst.htm) — “They consume and generate knowledge.”
- [OpenAI Codex](https://developers.openai.com/blog/run-long-horizon-tasks-with-codex) — “Plan, Edit code, Run tools, Observe results, Repair failures”
- [Claude Code](https://code.claude.com/docs/en/how-claude-code-works) — “checkpoints let you undo file changes”
- [GitHub Copilot sessions](https://docs.github.com/en/copilot/how-tos/github-copilot-app/agent-sessions) — “steer agents mid-session”
- [AutoGen termination](https://microsoft.github.io/autogen/dev/user-guide/agentchat-user-guide/tutorial/termination.html) — “we need to know when to stop them”
- [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/ref/run/) — “The maximum number of turns to run the agent for.”
- [Git cherry-pick](https://git-scm.com/book/id/v2/Appendix-C:-Git-Commands-Patching) — “try to re-introduce it as a new commit”
- [Git revert](https://git-scm.com/docs/git-revert) — “record some new commits to reverse the effect”
- [Regression-test selection paper](https://mir.cs.uiuc.edu/~marinov/publications/ShiETAL15ReductionSelection.pdf) — “select tests that may be affected by the changes”