1. Ideas that extend the hypothesis (what it misses, what it should also cover)
- Treat the plan as a versioned artifact with a **plan delta** (added/removed/changed tasks, groups, dependency edges), not a full rewrite; reviewers should see what changed and why.
- Add triggers beyond "structural/architectural": owner scope shift, external dependency breaking change, security/performance finding, acceptance criterion reinterpretation, token budget exhaustion, model capability mismatch (3 failed rounds on a feasible task).
- Extend re-review to later stages: after Guardian blocking findings, after Assembler merge conflicts, and after Gatekeeper CI failures — not only inside Forge.
- Give each Charter risk an **observable trigger**; when observed, auto-open a re-plan.
- Feed learning forward: record re-plan root causes in SQLite and surface them at the next Charter/Planitarium ("last change failed at Forge due to X").
- Add scheduled **plan health checks** at group boundaries and after Assembler, not after every commit.
- Cover cross-cutting concerns absent from the task list (migrations, config, observability, logging) — these often cause structural issues yet are invisible in the plan.
- Separate three escalation levels explicitly: **re-plan** (same Charter, new plan), **Charter amendment** (goals/criteria change), **park** (human needed).

2. Ideas that challenge it (where "review the whole plan every time" is too much, too little, or wrong)
- Too heavy for most issues: classify by **blast radius** on the task dependency graph; review only the affected subgraph plus its dependents, not the whole plan.
- "Structural/architectural" is vague: define a severity taxonomy (S1 local, S2 group, S3 integration, S4 Charter) with concrete criteria, else every hiccup triggers a full review.
- Too little: reviewing only the plan can miss that the **Charter itself** is now wrong; discovered impossibility should still route to Charter amendment.
- "Keep working parts" can be a sunk-cost trap: if architecture changes, kept code may become liability; sometimes reverting is cheaper than adapting.
- "After every plan" (if meaning at Planitarium) is redundant — the plan was just made; review after **execution milestones**, not plan creation.
- Re-running full multi-vendor Planitarium per issue is expensive; use a lightweight **plan-repair mode** (single model, delta-only).
- Whole-plan review causes churn: freeze unaffected groups explicitly so they are not re-litigated.

3. Triggers: which events found during coding should start a re-plan, and which should not (handled locally instead)
- **Start re-plan:** 2+ of 3 Forge rounds fail on same root cause; Guardian blocking finding contradicting plan structure/disjointness; Assembler merge conflict not mechanically resolvable; shared mutable state/schema touched by >1 group discovered; external dependency breaking change incompatible with code; acceptance criterion untestable at stated level (route to Charter amendment); performance/security finding requiring architecture change; owner changes scope mid-change; Gatekeeper CI fails twice with plan-level root cause; a Charter risk is observed.
- **Do not trigger (local):** single test failure, lint/format, minor refactor, dependency bump within same major, extra tokens within budget, non-blocking Guardian comments, flaky test, doc/rename/error-handling tweaks, handoff clarifications, one-round task failure with clear fix.
- Use an automatic severity classifier (rules or small model); only S3+ events open a re-plan; S1/S2 stay in Forge/Guardian.

4. Keeping finished work: how to decide which done parts stay, which must be re-checked, which are thrown away
- **Stay:** tasks/groups whose acceptance criteria still have passing tests after re-plan; whose interfaces (API, schema, file contracts) are unchanged; whose dependencies are unchanged; outside the computed blast radius.
- **Re-check:** anything adjacent to the blast radius (shares file, module, config, DB table, queue) even if untouched; end-to-end tests spanning changed + unchanged groups; anything merged after the breaking dependency was introduced.
- **Throw away/revert:** code built on a falsified assumption; code creating coupling contradicting the new architecture; duplicate logic; failed branches; hacks now load-bearing. Tag the branch and record commit hashes in SQLite before reverting; never delete silently.
- Procedure: after re-plan run the full suite; classify each group green (stay) / amber (re-check: re-run tests, optional Guardian spot-check) / red (re-plan task or revert); use `git bisect`/`rerere` to find last good state if needed.

5. Who decides and how often: what is automatic, what needs the owner, how to stop endless re-planning loops
- **Automatic (no owner):** severity classification; local retries (Forge 3 rounds, Guardian 1 fix, Assembler 1 conflict resolution); rollback of a failed commit; re-running affected tests; generating a plan-delta proposal.
- **Owner decides:** Charter amendments; approval of any S3 re-plan that changes group structure/dependencies; discarding finished work beyond a threshold (e.g., >1 group or >X tokens); exceeding the re-plan cap; final merge; park.
- **Frequency:** no review after every commit/task; instead on S3 triggers, a lightweight health check at each group completion (Guardian milestone), and after Assembler merge. Reinterpret "after every plan" as a judge sanity review at plan creation, not a full re-plan.
- **Loop prevention:** hard cap of e.g. 2 integration-level re-plans per change; beyond that only local fixes or Charter amendment; each re-plan must cite a root cause different from the previous; track count of passing acceptance criteria — a re-plan that reduces it is rejected/needs owner; time-box re-plan; if same root cause recurs twice, escalate to owner.

6. Names worth researching: methods, standards, frameworks, tools or papers (software engineering, project management, and AI agent systems) that deal with this. Only names you are confident exist; mark any you are unsure of with "(unsure)".
- **SE:** Architecture Decision Records (ADRs) — Nygard; Strangler Fig pattern & Branch by Abstraction — Fowler; Evolutionary Architecture + fitness functions — Ford/Parsons; Design Structure Matrix (DSM); technical debt — Cunningham; Conway's Law; Lehman's laws of software evolution; Refactoring — Fowler; Clean Architecture — Martin; Domain-Driven Design (bounded context, context map) — Evans; Design by Contract — Meyer; feature toggles; trunk-based development; Semantic Versioning; Release It! patterns (circuit breaker, bulkhead) — Nygard; event sourcing / CQRS; saga pattern; ArchUnit; SonarQube; Renovate/Dependabot; `git rerere`, `git bisect`; RFC process (IETF).
- **PM:** PDCA — Deming; OODA loop — Boyd; Cynefin framework — Snowden; Theory of Constraints / Critical Chain — Goldratt; Stage-Gate — Cooper; rolling wave planning / progressive elaboration — PMBOK; MoSCoW; RACI; gemba / Andon cord / jidoka (Toyota); A3 thinking; 5 Whys; blameless postmortems — Google SRE book; SLOs / error budgets / toil — Google SRE; CAP theorem — Brewer.
- **AI agents:** ReAct — Yao et al.; chain-of-thought — Wei et al.; Tree of Thoughts — Yao et al.; Reflexion — Shinn et al.; Self-Refine — Madaan et al.; Plan-and-Solve — Wang et al.; RAP (Reasoning via Planning) — Hao et al.; HTN planning / PDDL / STRIPS; GOAP; MCTS; LangGraph; CrewAI; MetaGPT; ChatDev; OpenHands; SWE-bench; Toolformer — Schick et al.; HuggingGPT; Constitutional AI; multi-agent debate — Du et al.; Aider; SWE-agent (unsure); AgentBench (unsure); LLM plan-repair (unsure); Devin (unsure).

7. The one question you think matters most that the owner hasn't asked.
- When the code breaks, how do we know whether the **plan was wrong** or the **agent executed badly** — and what evidence (handoff notes, Guardian findings, diff shape) must exist before spending a re-plan? Without that distinction we either churn on good plans or park on bad ones.