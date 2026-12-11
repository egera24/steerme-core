# Re-planning after execution starts: what the evidence actually supports

**Method note.** I read primary docs and papers where accessible. Paywalled standards (PMBOK 6/7, ISO/IEC/IEEE 12207) could not be read in full; I say so where it matters. Quotes are from pages I opened. Claims I could not confirm are marked **UNVERIFIED**.

---

## 1. Professional practice

**Agile / Scrum.** Scrum protects the *goal*, not the task list. Scope is negotiable inside a Sprint: "Scope may be clarified and renegotiated with the Product Owner as more is learned," and if work differs from expectation the team "collaborate[s] with the Product Owner to negotiate the scope" without changing the Sprint Goal [1]. Only the Product Owner can cancel, and only when the goal is obsolete: "A Sprint could be cancelled if the Sprint Goal becomes obsolete" [1]. Backlog refinement is continuous, not a phase [1]. So Scrum's unit of re-planning is *the remaining Sprint work*, with escalation to cancellation reserved for goal invalidation — a two-level model, not "review everything."

**Change control and impact analysis.** SEBoK's requirements-management article (aligned with ISO/IEC/IEEE 15288) is the clearest statement of the standard pattern: requirements are baselined; once baselined, "changes must include rationale why the change is necessary"; impacts include cost at multiple architecture levels and "work-in-process updates (design, verification, etc.)"; and "Traceability... is a powerful enabler to support assessment and impact of need and requirement changes" [2]. ISO/IEC/IEEE 29148:2018 defines the requirements-engineering processes and information items [3], but its public abstract does not spell out traceability clauses, so clause-level claims are **UNVERIFIED**.

**Classification by authority.** ITIL's change model is the closest accepted precedent for the council's L0–L4 idea: "ITIL defines three types of changes" — standard (pre-approved, low-risk, repeatable), normal (assessed and authorised), emergency (expedited) [4]. The important part is not the number three; it is that *the class determines who may approve and how much evidence is required*. That is exactly the missing mechanism in SteerMe.

**Rolling-wave planning.** PMI's classic article describes planning that "rolls out detailed plans for the foreseeable future and... periodically reevaluates the completion dates and costs" [5]. It supports reviewing the *remaining* plan at horizons, not re-planning finished work.

**Shape Up.** Fixed appetite, variable scope, and a circuit breaker: "If the work doesn't get done, the project doesn't happen" [6]. Scope is hammered down during the cycle; extension is exceptional and allowed only when the remainder is true must-have and "the outstanding work must be all downhill" — otherwise the project goes back to shaping [6]. That is a concrete "return to the earlier stage" rule, with a strong bias to stop rather than re-plan around sunk work.

**ADRs.** Nygard's rule is the model for "history, not current approval": "If a decision is reversed, we will keep the old one around, but mark it as superseded" [7]. Status is explicit (proposed/accepted/deprecated/superseded) [7].

**Evolutionary architecture and fitness functions.** Fitness functions "describe how close an architecture is to achieving an architectural aim" and are run in delivery pipelines to "avoid organic architectural drift" [8]. They turn architectural assumptions into continuously checked, objective gates — the best available defence against "the plan was right and the code drifted."

**Mikado Method.** Try the goal in a short timebox; on failure "Revert your changes. Undo what you did during the timebox," record the prerequisite, and recurse; on success "Commit... It's a checkpoint" [9]. It keeps the codebase working while discovering the real dependency graph, and it treats reverted work as information rather than loss.

**Branch by abstraction.** Keep old and new implementations coexisting behind an abstraction and "Ensure that the system builds and runs correctly at all times" [10]. This is the strongest professional answer to "how do we keep finished work while changing direction": make the change incremental and always-green.

**Contract testing.** Pact contract tests "assert that inter-application messages conform to a shared understanding" documented in a contract [11]. Consumer-driven contracts catch interface mismatch without deploying the whole system — directly relevant to SteerMe's "disjoint files ≠ independent groups" concern.

**Design structure matrices.** DSM focuses on "the elements of a complex system and how they relate to each other" [12]; it is a change-propagation and clustering tool, useful for computing blast radius but not a decision procedure.

**What this adds up to.** Professional practice does *not* re-plan the whole delivery after every problem. It (a) baselines the plan, (b) assesses impact through traceability and dependency structure, (c) classifies the change by risk/authority, (d) repairs the affected part, and (e) escalates to goal/spec change or cancellation only when the goal or a shared assumption is invalid. Finished work is kept by default, but its *approval* does not automatically carry to the new baseline.

---

## 2. AI agent systems

**Plan-and-execute with a re-planner.** LangGraph's canonical design has a planner, executors, and then "a re-planning prompt, letting it decide whether to finish with a response or whether to generate a follow-up plan" [13]. The re-planner regenerates a *follow-up plan*, not a delta against the old one, and there is no human approval at repair time.

**ADaPT.** Recursive, as-needed decomposition: it "explicitly plans and decomposes complex sub-tasks as-needed," i.e. only when the executor fails [14]. The repair unit is the failed sub-task, not the whole plan. This is the closest agent analogue to L1.

**Reflexion.** Agents "verbally reflect on task feedback signals," store the reflection in episodic memory, and retry [15]. It improves the next attempt but does not revise a shared plan or preserve a plan lineage.

**CrewAI.** Agent planning runs a plan-execute-observe loop; "a failed step or a plan that no longer fits makes the agent write a new plan," bounded by `max_replans` (default 3) [16]. At high reasoning effort it can "refine the remaining steps" rather than fully replan [16]. This is the most explicit delta/remaining-work distinction I found in a framework.

**Coding agents.**
- Claude Code's plan mode is a *pre-execution* gate: the plan is presented with "No, keep planning" as an option, then execution starts [17]. I found no mid-execution "review the integration plan" feature.
- Codex CLI plans inside the same terminal loop and recommends git checkpoints before and after a task: "Create Git checkpoints before and after a task so you can revert changes" [18].
- GitHub Copilot's cloud agent plans, implements, opens a PR, and has Agent Merge that "watches a pull request and works on the blockers" (failed CI, conflicts); sessions have a "maximum execution time of 59 minutes" [19].
- Devin splits planning and execution into modes: "we recommend starting with Ask to work with Devin on constructing a plan, then moving to Agent mode" [20].
- SWE-agent and OpenHands are general agent platforms/loops (ACI design; sandboxed tools, multi-agent coordination) [21][22]; neither paper describes a plan-repair layer with approved deltas. That absence is an observation from the abstracts, not proof of absence.

**Multi-agent failure research.** MAST identifies "14 distinct failure modes, clustered into 3 categories," including task derailment, step repetition, and "No or incomplete verification" [23]. Its LLM-as-judge annotator reached κ = 0.77 against human experts [23] — useful evidence that an AI classifier can be calibrated, but not that it is reliable enough to decide alone.

**Classical plan repair.** Fox et al. distinguish replanning from scratch from adapting the existing plan, and show empirically that "plan repair strategy achieves more stability than replanning" and can be more efficient [24]. They also note repair depends on the quality of the original plan (a caveat that matters for SteerMe: a bad plan should be replaced, not repaired).

**Pattern.** Agent systems overwhelmingly re-plan the *remaining or failed part*; a few regenerate a whole local plan; almost none reviews the whole integration plan; and the human approval point is at the start, not at repair. MAPE-K (monitor–analyse–plan–execute over shared knowledge) is the same loop in autonomic computing, but I found no code-agent implementation that uses it for plan epochs; treat that mapping as conceptual, **UNVERIFIED** as a product feature.

---

## 3. Full review vs scoped review

There is no controlled study comparing "review the whole plan after each problem" with "review the affected part." That is **UNVERIFIED**, and the council should not assume it exists. The indirect evidence favours scoping:

- Plan repair is more stable and cheaper than replanning [24].
- Impact analysis is tractable when traceability and dependency structure exist [2][12].
- Test-impact analysis selects tests by call graph — "analyzing the call-graph of the source code to work out which tests should be run" — precisely because running everything is too expensive [25].
- Scrum re-plans the rest of the Sprint daily, not the product backlog [1].
- Shape Up integrates one slice at a time to avoid half-finished work [6].

A full review is worth it when the change touches *shared assumptions*: interfaces/contracts, acceptance criteria, the dependency graph between groups, or the definition of done. It is not worth it for a failing test inside one task, lint, a textual conflict, or a flaky test. The owner's "after every plan" is redundant with plan approval; the useful version is "after every *plan-changing* event."

---

## 4. Keeping finished work

The consistent rule across practice is: **keep, but re-verify on the new baseline**.

- Scrum: an Increment is additive and "thoroughly verified"; work not meeting the Definition of Done "returns to the Product Backlog" [1].
- Shape Up: integrate one slice at a time, so finished work is already integrated and tested [6].
- Mikado: commit each checked subgoal; revert only the failed experiment [9].
- ADRs: keep superseded decisions as history [7].
- Branch by abstraction: keep both implementations until the switch is proven [10].
- Codex: explicit git checkpoints before and after tasks [18].

A workable decision rule for SteerMe: keep a finished group if (1) it is outside the blast radius, (2) it is still green on the *new integrated baseline*, and (3) its acceptance criteria are unchanged or still valid. If (1) fails, re-verify or rework. If (3) fails, discard the behaviour but salvage its tests. "Green on the old baseline" is not evidence of validity on the new one; this is an inference from the additive-Increment and contract-testing logic, not a measured result.

---

## 5. Triggers and classification

No standard defines the exact five-level scheme (local / part / whole / charter / stop). The accepted precedents are:

- **Authority-based classes** (ITIL standard/normal/emergency) — class determines approver and evidence [4].
- **Baseline change control** (SEBoK) — any baseline change needs rationale and impact assessment [2].
- **Goal invalidation** (Scrum) — cancel only when the goal is obsolete [1].
- **Circuit breaker** (Shape Up) — stop by default rather than extend [6].

**Who classifies?** Evidence supports a layered answer, not a single classifier:
1. Fixed rules for unambiguous cases (compile/test failure in the touched task, lint, textual conflict, known flaky test) — cheap, auditable, no model needed.
2. An AI classifier for ambiguous cases, calibrated against human labels; MAST's κ = 0.77 shows this is feasible but imperfect [23]. Claude Code already uses a separate classifier model to review risky actions, which is a real product precedent for "a second model judges" [17].
3. An independent reviewer (different vendor) for L2/L3, because the original planner anchors on its own plan.

**Wrong plan vs drifted implementation.** Use observable evidence, not opinion: if the criterion's test passes but an architectural fitness function fails, the code drifted; if the criterion is contradictory, untestable, or impossible, the plan/spec is wrong [8]. Repeated failure of the same root cause is a structural signal; MAST's "step repetition" and CrewAI's replan-on-stale-plan are agent-side analogues [16][23].

**Cost of misclassification.** A false "local" fix produces repeated rounds and eventually a park with less context. A false "structural" re-plan burns tokens and owner attention, and trains the owner to rubber-stamp. The latter is the bigger risk for a single non-coder owner.

---

## 6. Human in the loop for a non-coder

Present a **delta**, not a plan: what problem was observed (one sentence, no code), what changes, what does not change, which groups/criteria are affected, options with cost/risk/reversibility, and a recommendation. Shape Up's pitch ingredients (problem, appetite, solution, rabbit holes, no-gos) are a ready-made plain-language template [6].

Design rules from Microsoft's HAX guidelines fit well: make clear how often the system errs (G2), make dismissal easy (G8), support correction (G9), explain why the system acted (G11), convey consequences (G16), and notify about changes (G18) [26]. OpenAI's Agents SDK shows the mechanical pattern: pause on sensitive calls, serialise state, resume after approval, and allow "always approve" for a class of calls [27]. Claude Code's auto mode explicitly aims at "reducing prompt fatigue" [17].

What should be automatic: local fixes, re-running tests, textual conflict resolution, and any re-plan below a pre-agreed threshold that does not change scope or criteria. What must be human: scope reduction, criterion changes, charter changes, and anything irreversible. Never ask the owner to adjudicate *technical* classification; ask about value, risk, and scope.

---

## 7. Limits and loops

Practitioners use hard caps and default-stop rules:

- Shape Up: circuit breaker cancels by default; extension only for must-haves that are all downhill [6].
- CrewAI: `max_replans` default 3, plus `max_attempts`, `max_steps`, per-step iteration and timeout caps [16].
- Copilot cloud agent: 59-minute session cap [19].
- Reflexion: bounded trials, not unbounded retry [15].
- Plan repair research: repair is preferable, but depends on initial plan quality [24].

For SteerMe, a defensible set: at most 2 re-plans per change; one re-plan per root cause; only at group/task boundaries; reject a re-plan that lowers the number of passing criteria; require a *new* root cause each time; on cap, park with a one-page decision memo (what was tried, what is blocked, the three options). Caps alone do not prevent thrash if the classifier is wrong, so pair them with a diff-size limit and the "new root cause" rule.

---

## 8. Options

**(a) Park only.** Cost: near-zero tokens, high owner time and context loss. Protects against bad automated changes. Fails when structural discoveries are frequent: the owner must reconstruct the plan by hand, and work sits idle.

**(b) Full plan review after every plan and every structural issue (owner's hypothesis as stated).** Cost: high tokens (whole plan each time) and high owner time; the "after every plan" half duplicates the approval already given. Protects against stale integration assumptions. Fails through rubber-stamping, owner fatigue, and missing non-architectural problems (wrong oracle, changed external API) that the council already identified.

**(c) Scoped delta re-plan with a threshold.** Cost: low to medium tokens; owner reviews one screen. Protects against local thrash and integration drift, and keeps finished work. Fails if the blast-radius computation is wrong (missing interface dependencies) or if the classifier is miscalibrated.

**(d) Planned checkpoints after each group.** Cost: predictable, moderate owner time. Protects against drift accumulating silently and makes "review the remaining plan" routine rather than crisis-driven. Fails if checkpoints become ritual or if the owner has no meaningful delta to judge.

**(e) Preventive gates (walking skeleton / contract tests / fitness functions).** Cost: engineering effort up front, low marginal cost later. Protects against discovering incompatibility only at the Assembler. Fails if contracts are incomplete or the skeleton is skipped under time pressure. (Walking skeleton is a known practice, but I could not open a primary Cockburn page; treat the specific definition as **UNVERIFIED**.)

**(f) Plan epoch + quarantine.** Cost: bookkeeping and some wasted in-flight work. Protects running work from silently continuing against a superseded plan. Fails if epochs are declared too often and independent groups are stopped unnecessarily.

**(g) Two-speed repair.** Light single-model delta repair for L1/L2; full multi-planner Planitarium only for L3/charter changes. Cost: much lower than full review each time. Protects quality where it matters. Fails if the light repair anchors on the old plan and misses a systemic error.

---

## 9. Recommendation

The owner's hypothesis is **half right**. "Keep the parts that already work" is well supported. "Review the whole integration plan after every plan and every structural issue" is too broad and duplicates the plan approval. The evidence favours a **scoped delta re-plan with an escalation threshold**, plus **planned checkpoints** and **preventive contract/skeleton gates**.

Concretely:

1. Replace "after every plan" with **after plan approval, no extra review**; add a checkpoint after each group where the *remaining* plan is reviewed.
2. Default to a **delta re-plan**: what changed, which groups/criteria are affected, what stays, blast radius from files + interfaces + dependents.
3. Escalate to full integration review only for **L2+**: shared contract/interface change, more than one group affected, or a criterion change. Escalate to re-charter only when the goal or an acceptance criterion is invalid, not merely hard.
4. Make **classification the product**: evidence packet (failing test, diff, criterion IDs, files/interfaces, prior attempts, root causes), rule-based first pass, independent AI reviewer, owner sees only the delta and options.
5. Keep finished work by rule: outside blast radius **and** green on the new baseline **and** criterion still valid → keep; otherwise re-verify or discard, salvaging tests.
6. Use a **plan epoch** and quarantine running work; let clearly independent groups continue.
7. Cap at **2 re-plans per change**, require a new root cause, reject criteria-lowering re-plans, and park with a decision memo when the cap is hit.
8. Record re-plan root causes and feed them into later planning.

What would change my answer: if SteerMe's own data shows most discoveries are integration-level (then full review pays); if the owner's time is cheap relative to rework; if the classifier's accuracy proves poor (then default to park); or if plans are small enough that a full review costs one screen.

---

## Sources

1. Scrum Guides, *The 2020 Scrum Guide* — https://scrumguides.org/scrum-guide.html — "Scope may be clarified and renegotiated with the Product Owner as more is learned."
2. SEBoK, *Requirements Management* — https://sebokwiki.org/wiki/Requirements_Management — "changes must include rationale why the change is necessary"
3. ISO, *ISO/IEC/IEEE 29148:2018* — https://www.iso.org/standard/72089.html — "specifies the required processes implemented in the engineering activities that result in requirements"
4. Atlassian, *What is IT change management* — https://www.atlassian.com/itsm/change-management — "Standard changes are low-risk, commonly repeated, and pre-approved."
5. PMI, *Rolling wave approach to project management* — https://www.pmi.org/learning/library/rolling-wave-approach-project-management-10514 — "rolls out detailed plans for the foreseeable future and... periodically reevaluates"
6. R. Singer, *Shape Up*, ch. 14 — https://basecamp.com/shapeup/3.5-chapter-14 — "If the work doesn't get done, the project doesn't happen."
7. M. Nygard, *Documenting Architecture Decisions* — https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions — "we will keep the old one around, but mark it as superseded"
8. P. Paul & R. Wang, *Fitness function-driven development* — https://www.thoughtworks.com/insights/blog/fitness-function-driven-development — "describe how close an architecture is to achieving an architectural aim"
9. N. Carlo, *Use the Mikado Method...* — https://understandlegacycode.com/blog/a-process-to-do-safe-changes-in-a-complex-codebase/ — "Revert your changes. Undo what you did during the timebox."
10. M. Fowler, *Branch By Abstraction* — https://martinfowler.com/bliki/BranchByAbstraction.html — "Ensure that the system builds and runs correctly at all times"
11. Pact, *Introduction* — https://docs.pact.io/ — "assert that inter-application messages conform to a shared understanding"
12. DSM Web, *Home* — https://dsmweb.org/ — "elements of a complex system and how they relate to each other"
13. LangChain, *Plan-and-Execute Agents* — https://www.langchain.com/blog/planning-agents — "letting it decide whether to finish with a response or whether to generate a follow-up plan"
14. A. Prasad et al., *ADaPT* — https://arxiv.org/abs/2311.05772 — "explicitly plans and decomposes complex sub-tasks as-needed"
15. N. Shinn et al., *Reflexion* — https://arxiv.org/abs/2303.11366 — "verbally reflect on task feedback signals"
16. CrewAI, *Planning* — https://docs.crewai.com/concepts/planning — "a failed step or a plan that no longer fits makes the agent write a new plan"
17. Anthropic, *Choose a permission mode* — https://code.claude.com/docs/en/permission-modes — "No, keep planning"; "reducing prompt fatigue"
18. OpenAI, *Codex CLI* — https://learn.chatgpt.com/docs/codex/cli — "Create Git checkpoints before and after a task so you can revert changes."
19. GitHub, *Copilot coding agent* — https://docs.github.com/en/copilot/concepts/agents/coding-agent/about-coding-agent — "Copilot watches a pull request and works on the blockers"; "maximum execution time of 59 minutes"
20. Cognition, *Your First Session* — https://docs.devin.ai/get-started/first-run — "we recommend starting with Ask to work with Devin on constructing a plan"
21. J. Yang et al., *SWE-agent* — https://arxiv.org/abs/2405.15793 — "SWE-agent's custom agent-computer interface (ACI)"
22. X. Wang et al., *OpenHands* — https://arxiv.org/abs/2407.16741 — "a platform for the development of powerful and flexible AI agents"
23. M. Cemri et al., *Why Do Multi-Agent LLM Systems Fail?* — https://arxiv.org/html/2503.13657v3 — "14 distinct failure modes, clustered into 3 categories"
24. M. Fox et al., *Plan stability: replanning versus plan repair* — https://strathprints.strath.ac.uk/2776/ — "plan repair strategy achieves more stability than replanning"
25. P. Hammant, *The Rise of Test Impact Analysis* — https://martinfowler.com/articles/rise-test-impact-analysis.html — "analyzing the call-graph of the source code to work out which tests should be run"
26. Microsoft, *HAX Design Library* — https://www.microsoft.com/en-us/haxtoolkit/library/ — G11 "access an explanation of why the AI system behaved as it did"
27. OpenAI, *Human-in-the-loop* — https://openai.github.io/openai-agents-python/human_in_the_loop/ — "pause agent execution until a person approves or rejects sensitive tool calls"