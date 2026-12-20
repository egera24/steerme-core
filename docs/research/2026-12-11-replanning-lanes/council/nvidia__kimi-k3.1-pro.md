## 1. Ideas that extend the hypothesis
- Define four escalation levels: **L0 task repair**, **L1 group re-plan**, **L2 integration re-plan**, **L3 Charter amendment**. Apply the hypothesis mainly to L2; L3 remains the existing owner-approved path when criteria or scope are wrong.
- Make every re-plan a **versioned delta**, not a fresh planning session. Record the invalidated assumption, evidence, affected criteria/contracts/tasks/branches, proposed changes, and disposition of existing work.
- Make plans re-plannable from the outset: explicit assumptions, architecture decisions, inter-group contracts, semantic dependencies, and criterion→task→test→commit traceability. Disjoint file ownership does not establish semantic independence.
- Add early contract tests and integration checkpoints—a minimal “walking skeleton”—so incompatible groups are discovered before Assembler.
- Use the same protocol for discoveries in Forge, Guardian, Assembler, and Gatekeeper. A re-plan finishes only when dependencies, parallelism, merge order, test coverage, and preserved-work evidence have all been updated.
- Invalidate the old **plan epoch**: cancel or quarantine agent calls still executing against it, while allowing demonstrably independent groups to continue.

## 2. Ideas that challenge it
- A whole-plan review after every plan delta risks recursive ceremony, planner churn, and needless invalidation of parallel work. Start with blast-radius analysis; escalate only when shared assumptions or integration behavior are affected.
- “Structural or architectural” is too narrow. A wrong test oracle, unsafe data migration, changed external API, security requirement, or infeasible acceptance criterion may be fatal without looking architectural.
- Conversely, underestimated task size or three failed Forge rounds is not automatically an integration problem; it may only need diagnosis or L1 task splitting.
- “Working” is not synonymous with “worth keeping.” Locally green code can embody the invalid assumption. Preserve **verified behavior and useful tests**, not commits merely because they were expensive.
- Reusing the original planner can anchor the re-plan to its earlier mistake. L2 reviews benefit from independent evidence and a different reviewer, but multiple planners for every small delta would be wasteful.

## 3. Triggers: which events found during coding should start a re-plan, and which should not
- **L2 candidates:** an explicit plan assumption fails; a shared interface or cross-group contract is incompatible; a dependency cycle appears; groups semantically interfere despite disjoint files; or the required file ownership cannot be maintained.
- **L2 candidates:** integration/end-to-end failures cannot be localized to one group, a Guardian fix requires changing another group’s contract, or build topology, migrations, security boundaries, or externally mandated dependencies must change.
- **L3:** an acceptance criterion is impossible, ambiguous in a way affecting scope, or needs weakening. Never disguise this as an implementation re-plan.
- **L1:** a group’s approach is infeasible but its inputs, outputs, contracts, and criteria remain stable; split or reorder its tasks instead of reviewing everything.
- **Local only:** ordinary bugs, syntax/type errors, incorrect test implementations, local refactors, and failures fixable within the task’s existing contract and three-round budget.
- **Usually local:** a purely textual merge conflict, transient CI outage, or dependency installation problem. Repeated semantic conflicts are different—they indicate incompatible plans.
- Treat repeated identical Forge failures as a request for structured diagnosis, not proof that global re-planning is needed. Never dismiss a failure as “flaky” without reproduction or quarantine evidence.

## 4. Keeping finished work
- Give each completed task/group an explicit disposition: **keep**, **keep code but re-verify**, **rework/salvage**, or **exclude from the new baseline**. Historical commits and SQLite evidence remain immutable.
- “Keep” requires unchanged criteria, assumptions, and contracts; no affected dependency closure; and successful application to the new integration base. A previously passing branch is insufficient evidence.
- Re-verify transitive dependents, consumers of changed interfaces, shared configuration/generated code, migrations, and tests whose oracle may have changed. Prior Guardian approval becomes historical evidence, not automatic approval of the new diff.
- Exclude code implementing removed behavior or violating the new architecture, but salvage valuable tests, fixtures, diagnostics, and documentation where valid. New salvage commits should reference their sources.
- Prefer retaining small, behaviorally coherent commits over entire branches; branch identity is less important than clean integration and reproducible verification.

## 5. Who decides and how often
- Agents should emit a structured **Re-plan Request** and pause affected work; they should not edit the plan themselves. The orchestrator computes the dependency/acceptance blast radius.
- Allow automatic L0 and tightly bounded L1 repairs within the approved Charter, budget, and contracts. Have a planner propose L2 deltas and an independent reviewer check preserved-work claims.
- Require the owner for L3, architecture/risk trade-offs, materially higher cost, or discarding previously approved work. Present plain-language choices: discovery, options, work kept/reworked/excluded, and consequences.
- Permit only one active re-plan per change, queue further discoveries, and require new evidence before reopening the same root cause.
- Set an explicit re-plan budget—for example, two revisions for the same root cause before parking. Repeated failure signatures, exhausted token/time budgets, or oscillation between alternatives escalate to the owner rather than spawning another planning round.

## 6. Names worth researching
- **Rolling-wave planning**, **progressive elaboration**, and **integrated change control** from PMI/PMBOK.
- **Design Structure Matrix (DSM)** for dependency and change-impact analysis.
- **ISO/IEC/IEEE 29148** for requirements engineering and traceability.
- **Architecture Decision Records (ADRs)** and the **Architecture Tradeoff Analysis Method (ATAM)**.
- **The Mikado Method** and **Branch by Abstraction** for preserving usable work during structural change.
- **Regression test selection**, **test impact analysis**, and Rothermel and Harrold’s *Analyzing Regression Test Selection Techniques*.
- **MAPE-K**, **continual planning**, **plan repair**, **BDI agent architectures**, and **hierarchical task network (HTN) planning**.
- **LangGraph** checkpoints/interrupts and **Temporal** durable execution for implementation patterns; neither supplies re-planning policy by itself.

## 7. The one question you think matters most that the owner hasn't asked
- What exactly counts as “done” that survives a re-plan—a commit, a completed task, or behavior demonstrated against every linked acceptance criterion on the **new integrated baseline**?