# Mid-Delivery Re-Planning in SteerMe: Research Report

**Bottom Line:** The owner’s instinct—*preserve working parts rather than starting over when structural issues appear*—is strongly supported by both software engineering practice and 2026 empirical AI planning research. However, the hypothesis **does not hold as stated** in two respects: (1) reviewing the whole plan "after every plan" duplicates Planitarium approval, and (2) triggering a full integration-plan review on *every* structural defect invites approval fatigue and unnecessary churn. Evidence favors **deterministic triage + scoped delta plan repair** for single localized/interface issues, escalating to **full integration or Charter re-planning** only for compound disruptions, broken cross-group contracts, or invalidated acceptance criteria—backed by hard circuit breakers.

---

## 1. Professional Software Engineering & Project Management Practice

Mature engineering standards treat mid-delivery plan failure neither as a restart nor as an ad-hoc hack, but as a tiered governance workflow bounded by baselines and traceability:

* **Agile / Scrum:** Daily plan adaptation belongs to developers, while scope changes are negotiated without breaking the Sprint Goal: *"Scope may be clarified and renegotiated with the Product Owner as more is learned"* [1]. Only goal obsolescence triggers a stop—*"A Sprint could be cancelled if the Sprint Goal becomes obsolete"*—and *"Only the Product Owner has the authority to cancel the Sprint"* [1]. Finished, "Done" increments are reviewed and kept if usable; incomplete work returns to the backlog.
* **Change Control, Traceability & Rolling-Wave Planning:** Systems engineering treats plans as living baselines: *"Prepare to update plans as additional information becomes available or changes are needed"* [6] (PMI’s *PMBOK* rolling-wave guide returned HTTP 403 and exact clauses of ISO/IEC/IEEE 29148 and IEEE 828 are behind paywalls: **UNVERIFIED** directly). Under Configuration Management, *"A disciplined Configuration Change Management process is critical for engineering systems"* [4], using baselines and Configuration Control Boards (CCBs) to evaluate impact before authorizing change. Bidirectional traceability powers that impact analysis: *"Traceability also helps identify allocation of requirements to lower-level system elements of the architecture"* [5].
* **Shape Up (Basecamp):** Uses fixed appetite (time/budget) and variable scope. Teams manage mid-cycle surprises via **scope hammering**—*"The act of marking them as a nice-to-have is the scope hammering"* [3]—and enforce a **circuit breaker** instead of endless extensions: *"Instead of investing more time in a bad approach, the circuit breaker pushes us to reframe the problem"* [2].
* **Architecture & Refactoring Patterns:**
  * **ADRs (MADR):** Decisions are never silently overwritten; old records are marked `superseded by ADR-0123` [7], preserving rationale for why earlier work looked the way it did.
  * **Evolutionary Architecture & Fitness Functions:** Automated checks guard structural invariants continuously: *"Fitness functions describe how close an architecture is to achieving an architectural aim"* [8].
  * **Mikado Method & Branch by Abstraction:** *"The Mikado Method is a process for surfacing hard-to-see dependencies in a codebase"* [9] by attempting a change, discovering prerequisites, reverting broken experiments, and solving leaf dependencies first. Branch by Abstraction keeps finished code working during architectural swaps: *"We gradually move all client code over to use the abstraction layer"* [10].
  * **Design by Contract & Contract Testing:** *"Design by Contract addresses this by making assumptions executable"* [12] via preconditions, postconditions, and invariants. Across boundaries, *"A failure in any of these contract tests implies you need to update your test doubles"* [11]—catching interface drift before final assembly.
  * **Design Structure Matrices (DSM):** Dependency matrices model cascading change propagation (e.g., Clarkson et al. 2004; primary DSM sites were bot-gated/403: **UNVERIFIED** from opened text).

**Cross-standard synthesis:** Triggers are objective baseline/contract/goal violations; minor execution tweaks stay local, while scope, interface, or goal changes escalate to the owner/CCB; completed work survives only if it still satisfies updated contracts and requirements.

---

## 2. AI Agent Systems & Classical AI Planning

Current coding agents and agent frameworks reveal a sharp split between *local retry*, *remaining-step replanning*, and *outer-loop reset*:

* **Remaining-Step Replanning (LangGraph Plan-and-Execute):** Maintains `past_steps` alongside `plan` and prompts a replanner after steps: *"Only add steps to the plan that still NEED to be done."* [18]. Completed steps are treated as immutable history unless explicitly undone, risking silent staleness if an earlier step’s assumption breaks.
* **Iterative & Reflective Loops:** **ReAct** interleaves thought and action so *"reasoning traces help the model induce, track, and update action plans as well as handle exceptions"* [19]. **Reflexion** adds episodic verbal memory across retries: *"Reflexion agents verbally reflect on task feedback signals, then maintain their own reflective text in an episodic memory buffer"* [20]. **ADaPT** avoids brittle upfront decomposition altogether: it *"explicitly plans and decomposes complex sub-tasks as-needed, i.e., when the LLM is unable to execute them"* [21].
* **Dual-Loop Ledger Replanning (AutoGen Magentic-One):** Separates a tactical inner progress ledger from a strategic outer task ledger: *"a lead agent, the Orchestrator, plans, tracks progress, and re-plans to recover from errors"* [22]. When the progress ledger detects stalling or loops up to `max_stalls`, it executes `"Stall count exceeded, re-planning with the outer loop..."` [23], updating known facts and generating a revised plan.
* **Production Coding Agents & Frameworks:**
  * **Claude Code** enforces read-only upfront planning via Plan Mode—*"Claude reads files and proposes a plan before starting the work"* [26]—but mid-execution replanning relies on the interactive human or agent session.
  * **GitHub Copilot coding agent** works asynchronously on draft PRs with humans *"working with and steering Copilot in the same session"* [27].
  * **OpenHands** monitors trajectories with `StuckDetector`, which *"Detects when an agent is stuck in repetitive or unproductive patterns"* across five explicit signatures (repeating action-observation, repeating action-error, agent monologue, alternating cycles, context-window error loops) [24].
  * **SWE-agent**, **CrewAI**, and **OpenAI Agents SDK** enforce hard execution caps (`per_instance_cost_limit`, `per_instance_call_limit` [25]; `max_iter` [28]; `max_turns` raising `MaxTurnsExceeded` [29]). Internal mid-run replanning architectures of **Devin** and **Codex CLI** were not confirmed in opened primary docs (**UNVERIFIED**).
* **Research on Agent Planning Failures:**
  * **MAST (Cemri et al., 2025)** analyzed 1,600+ multi-agent traces and *"identifies 14 unique modes, clustered into 3 categories: (i) system design issues, (ii) inter-agent misalignment, and (iii) task verification"* [31]—showing coordination and verification breakdowns dominate over pure coding errors.
  * **Liu et al. (2026)** evaluated 21,120 SWE-agent trajectories and found *"A subpar plan hurts performance even more than no plan at all"* [33], while periodic plan reminders reduce drift.
  * **Madatha (2026)** argues for a deterministic harness with requirement-to-file-to-test traceability: *"Governance of this layer must be deterministic and tool-agnostic -- not delegated to further LLM orchestration"* [34].
* **Classical AI (Plan Repair vs. Replanning):** Direct primary texts for Fox et al. (2006), Brenner & Nebel (2009), and Kephart & Chess (2003, MAPE-K) were behind bot-gates/paywalls (**UNVERIFIED** directly). However, a **September 2026 empirical study** (Yuan et al.) directly compared full replanning (LLM-Z3), hierarchical plan repair (IPyHOPPER), and local revision across 500 single-disruption and 200 compound-disruption cases: *"Successful hierarchical and local repairs made fewer edits and retained more accepted commitments than full replanning"* [35], nearly matching full replanning on single disruptions at much lower edit churn, while **full replanning won on simultaneous compound disruptions** [35].

---

## 3. Full Review vs. Scoped Review

Both software engineering and empirical AI planning converge on the same trade-off:

* **Why Scoped Review Should Be Default:** Running full re-verification or full re-planning on every defect scales poorly. In software testing, *"Regression test selection techniques aim at reducing test execution time by selecting only the tests that are affected by code changes"* [17], and build systems like Bazel compute exact blast radius via reverse-dependency graph queries (`rdeps`, `allrdeps`, `rbuildfiles`) [16]. Likewise, Yuan et al. (2026) show local/hierarchical repair preserves accepted commitments and minimizes unnecessary churn on isolated disruptions [35]. Because SteerMe already stores task-to-file ownership, dependencies, and criteria mappings in SQLite, computing a **dependency blast radius** (affected files + shared interfaces/contracts + downstream groups + linked criteria) is cheap and deterministic.
* **When Full Review Is Worth Its Cost:** Full integration-plan review pays off when: (1) **compound disruptions** hit multiple groups simultaneously [35]; (2) a **shared contract, data model, or architectural invariant** changes (invalidating disjoint-file assumptions); (3) **acceptance criteria** themselves prove infeasible or contradictory; or (4) **repeated local repairs** fail against the same root cause, signaling a subpar plan—which Liu et al. (2026) show degrades performance worse than no plan [33].

---

## 4. Keeping, Re-verifying, and Discarding Finished Work

"Passing earlier" is not "valid now." Industry practice separates **artifact retention** from **approval validity**:

* **Stale-Approval Invalidation:** GitHub branch protection enforces this directly: *"approving reviews will be dismissed as stale if the merge base introduces new changes after the review was submitted"* [14]. In SteerMe, a prior Guardian approval must be treated as **historical evidence**, not live sign-off once the plan epoch or integration baseline changes.
* **Safe Git Retention Mechanics:** `git revert` preserves auditability without rewriting history: *"Given one or more existing commits, revert the changes that the related patches introduce, and record some new commits"* [15]. For discarded groups, teams salvage still-valid unit/contract tests via selective cherry-pick or patch extraction before dropping implementation commits. Where an interface must change while keeping finished callers green, **Branch by Abstraction** introduces a temporary adapter/shim layer [10].
* **Three-State Survival Rule for "Done" Work:** After a plan delta, every finished group should be classified deterministically using the dependency graph and recorded assumptions:
  1. **Keep (Green):** Outside the blast radius, no invalidated assumptions, no touched contracts/criteria; still passes regression checks on the updated integration baseline.
  2. **Keep-but-Re-verify (Stale):** Outside direct edits, but shares a modified interface, assumption, or amended criterion; Guardian approval is marked stale until contract + regression tests pass on the new baseline.
  3. **Rework / Discard (Invalidated):** Owns changed files/contracts or rests on a falsified assumption; revert or branch-replace, salvaging reusable tests.

---

## 5. Triggers, Classification, and Plan vs. Drift

The council’s question—*"is the classifier the real missing component?"*—hits the core problem. A five-level escalation ladder maps cleanly to evidence:

| Level | Scope | Observable Triggers (Deterministic First) | Resolution |
| :--- | :--- | :--- | :--- |
| **L0: Local Fix** | Single task | Unit/lint/type failure, textual merge conflict, flaky test | Forge retry (≤3 rounds) |
| **L1: Group Repair** | One task group | Task decomposition wrong inside group’s own files; Forge hits round cap without touching external interfaces | Scoped 1-model plan repair on group |
| **L2: Integration Re-plan** | ≥2 groups / contracts | Contract test failure, cross-group interface mismatch, semantic merge conflict, blocking Guardian architectural finding, compound L1 failures | Delta integration re-plan + blast-radius re-verify |
| **L3: Charter Amendment** | Spec / Criteria | Acceptance criterion impossible, external API/library lacks required capability, criterion contradicts another | Charter delta + owner approval |
| **L4: Stop / Re-charter** | Whole change | Re-plan budget hit, passing criteria regress with no viable patch, goal obsolete [1] | Circuit breaker → Park / Re-charter |

* **Distinguishing Wrong Plan vs. Implementation Drift:** Do not ask the coding agent alone. First run **deterministic checks**—does the code violate explicit file boundaries, contract tests, or Charter criteria? (Madatha 2026 emphasizes deterministic governance [34], and Liu et al. 2026 show agents routinely deviate from valid plans unless reminded [33].) If the code deviates from a feasible contract/criterion, it is **drift** (L0/L1 fix). If a minimal contract probe or external API check proves the plan’s assumption false in the real environment, the **plan is wrong** (L2/L3).
* **Who Classifies:** Combine **deterministic rules** (test failure type, touched-file overlap, retry/stall counters, contract-test status) with a **cross-vendor LLM classifier/reviewer** for ambiguous cases. Never let the original planner judge its own plan alone: Panickssery et al. (2024) demonstrated that *"an LLM evaluator scores its own outputs higher than others' while human annotators consider them of equal quality"* [32].
* **Cost of Misclassification:** Under-classifying (treating L2/L3 as L0) causes token burn, stuck loops, and late Assembler collapse; over-classifying (treating L0 as L2) causes approval fatigue and discards valid code. Deterministic rules minimize both by reserving LLM judgment for non-obvious root causes.

---

## 6. Human-in-the-Loop for a Non-Coder

Human-factors research shows that excessive human gates backfire. Parasuraman & Manzey (2010) established that *"Automation complacency is found in both naive and expert participants and cannot be overcome with simple practice"* [36]—high-frequency reviews push even experts into rubber-stamping. Anthropic similarly advises that *"Agents can then pause for human feedback at checkpoints or when encountering blockers"* [30], not after every routine step.

For a non-coder owner, SteerMe should:
1. **Automate L0 and bounded L1** (zero owner interruption if Charter criteria, contracts, and budget remain untouched).
2. **Gate L2, L3, and L4** with a **behavior-first Delta Card** (no raw code diffs):
   * *What broke & why* (plain-language root cause + whether it is drift vs. false assumption).
   * *Criteria & risk impact* (which numbered Charter criteria are affected or threatened).
   * *Blast radius* (groups **Kept**, **Re-verified**, **Changed**, **Discarded**).
   * *2–3 concrete options with trade-offs* (e.g., scoped repair vs. scope-hammering a nice-to-have [3] vs. stopping/re-chartering, with estimated token/time delta).
   * *Plan epoch & rollback guarantee* (confirming prior state is safely preserved in git).

---

## 7. Limits, Budgets, and Circuit Breakers

Every mature framework enforces **deterministic, non-LLM stopping conditions** to prevent thrash:
* **Loop/stall detectors:** OpenHands’ 5-pattern `StuckDetector` [24]; Magentic-One’s `max_stalls` before outer-loop replan [23].
* **Step/cost ceilings:** LangGraph `recursion_limit` [18]; OpenAI Agents SDK `max_turns` [29]; CrewAI `max_iter` [28]; SWE-agent `per_instance_cost_limit` and `per_instance_call_limit` [25].
* **Circuit breakers:** *"Once the failures reach a certain threshold, the circuit breaker trips"* [13]—and Shape Up’s rule stops sunk-cost spirals by forcing a reframe rather than extending a broken bet [2].

**Concrete caps for SteerMe:** (1) max **2–3 re-plans per change** (e.g., at most 2 L1/L2 repairs + 1 L3 amendment); (2) **novel root-cause requirement** (block repeating an identical failure signature); (3) **monotonicity check** (flag or block any repair that reduces passing Charter criteria without explicit owner sign-off); (4) **token/cost ceiling per change**; and (5) **epoch quarantine** (in-flight parallel groups on an old plan epoch pause at task boundary if inside blast radius). When any breaker trips, SteerMe halts cleanly, saves SQLite + git state, and falls back to **Park / Re-charter**.

---

## 8. Options for SteerMe

| Option | Token & Owner Cost | Protects Against | Fails When |
| :--- | :--- | :--- | :--- |
| **(a) Park only (status quo)** | Lowest extra tokens; highest owner friction & abandoned changes | Runaway agent loops and unauthorized scope drift | Any mid-run surprise halts delivery; non-coder cannot easily repair technical plans by hand |
| **(b) Full review after every plan + every structural issue** *(owner’s hypothesis)* | High tokens (repeated multi-planner runs); high owner time & rubber-stamping risk [36] | Missing cross-cutting side effects on major breaks | Redundant after plan approval; over-triggers on isolated issues; erodes finished commitments [35] |
| **(c) Classified event-triggered scoped delta re-plan + thresholded full review** | Moderate tokens (1-model repair for L1/L2-local; full Planitarium only for compound L2/L3); low owner interruptions | Thrashing, approval fatigue, unnecessary rework, silent contract breaks | Poor upfront contracts or weak deterministic triggers cause late Assembler surprises |
| **(d) Planned checkpoints after every task group** | Predictable moderate-high tokens + steady owner interrupts even when green | Slow silent drift across sequential groups | Wastes tokens & owner attention on healthy runs; too late if a fatal assumption breaks mid-group |
| **(e) Hybrid: Contract-first walking skeleton + Option (c) with L0–L4 ladder & circuit breakers** | Slightly higher upfront Planitarium/Decomposer work; lowest rework tokens & owner time overall | Late integration surprises (via early contract tests), drift vs. bad-plan confusion, approval fatigue, endless loops | Very tiny 1-group changes where contract scaffolding is overkill (mitigate by skipping contracts for single-group changes) |

---

## 9. Concrete Recommendation for SteerMe

**Verdict on the Owner’s Hypothesis:**
* **Keep:** Preserving valid finished work instead of starting over, reviewing integration impact when structural/contract issues arise, and keeping the owner in charge of scope/direction.
* **Change:** Drop *"after every plan"* (Planitarium approval already serves that role) and replace *"review the whole integration plan on every structural issue"* with **Option (e): Contract-first decomposition + deterministic L0–L4 triage + scoped delta plan repair**, escalating to full multi-planner review only on compound disruptions, cross-group contract breaks, or Charter amendments.

**Six Concrete Changes to Implement:**
1. **Add explicit inter-group contracts & assumptions to Planitarium/Decomposer:** Record shared interfaces, runnable contract tests (or a thin walking skeleton for multi-group changes), and explicit plan assumptions in SQLite—disjoint files alone do not isolate groups.
2. **Build a deterministic-first triage layer (L0–L4):** Classify failures via test layer, file/contract dependency graph, and OpenHands-style stuck/repeat detectors before calling a **different-vendor** LLM classifier to separate drift from flawed plans [32][34].
3. **Use light single-model Delta Repair for L1 / isolated L2; reserve full Planitarium for compound L2 / L3:** Show the owner a plain-language Delta Card only at L2+ (or budget breach) to prevent rubber-stamping [36].
4. **Enforce Plan Epochs + Stale-Approval Rules:** Tag commits/groups with `plan_epoch`; classify finished groups as *Keep*, *Keep-but-Re-verify* (dismissing stale Guardian approvals [14]), or *Discard* (salvaging valid tests).
5. **Enforce Hard Circuit Breakers:** Cap re-plans (e.g., max 2 repairs + 1 Charter amendment), require a new root cause, track token/criteria monotonicity, and fall back to **Park** when tripped.
6. **Feed re-plan root causes into SQLite learning logs:** Track drift vs. bad-assumption rates to improve future Planitarium prompts.

**What Would Change This Recommendation:**
* If SteerMe changes are overwhelmingly **tiny single-group edits** (<2 groups), Option (a) or lightweight L1 retry alone is cheaper than contracts and epoch tracking.
* If SteerMe moves to **heavy parallel group execution immediately**, add mandatory **plan-epoch cancellation/quarantine** and stricter pre-run contract tests before enabling parallelism.
* If empirical logs in SQLite later show **compound failures outnumber single-group failures**, lower the threshold for escalating directly from L1 to full integration re-planning [35].

---

## Sources

1. **Scrum Guide (2020)** — https://scrumguides.org/scrum-guide.html — *"Scope may be clarified and renegotiated with the Product Owner as more is learned."* / *"A Sprint could be cancelled if the Sprint Goal becomes obsolete."* / *"Only the Product Owner has the authority to cancel the Sprint."*
2. **Shape Up, Ch. 8 (Basecamp)** — https://basecamp.com/shapeup/2.2-chapter-08 — *"Instead of investing more time in a bad approach, the circuit breaker pushes us to reframe the problem."*
3. **Shape Up, Ch. 14 (Basecamp)** — https://basecamp.com/shapeup/3.5-chapter-14 — *"The act of marking them as a nice-to-have is the scope hammering."*
4. **SEBoK: Configuration Management** — https://sebokwiki.org/wiki/Configuration_Management — *"A disciplined Configuration Change Management process is critical for engineering systems."*
5. **SEBoK: System Requirements** — https://sebokwiki.org/wiki/System_Requirements — *"Traceability also helps identify allocation of requirements to lower-level system elements of the architecture."*
6. **SEBoK: Project Planning** — https://sebokwiki.org/wiki/Project_Planning — *"Prepare to update plans as additional information becomes available or changes are needed."*
7. **MADR ADR Template (GitHub)** — https://raw.githubusercontent.com/adr/madr/develop/template/adr-template.md — `status: "{proposed | rejected | accepted | deprecated | … | superseded by ADR-0123}"`
8. **Thoughtworks: Fitness function-driven development** — https://www.thoughtworks.com/insights/articles/fitness-function-driven-development — *"Fitness functions describe how close an architecture is to achieving an architectural aim."*
9. **The Mikado Method** — https://mikadomethod.info/ — *"The Mikado Method is a process for surfacing hard-to-see dependencies in a codebase."*
10. **Martin Fowler: Branch By Abstraction** — https://martinfowler.com/bliki/BranchByAbstraction.html — *"We gradually move all client code over to use the abstraction layer"*
11. **Martin Fowler: Contract Test** — https://martinfowler.com/bliki/ContractTest.html — *"A failure in any of these contract tests implies you need to update your test doubles"*
12. **Eiffel Software: Design by Contract** — https://www.eiffel.com/values/design-by-contract/ — *"Design by Contract addresses this by making assumptions executable."*
13. **Martin Fowler: Circuit Breaker** — https://martinfowler.com/bliki/CircuitBreaker.html — *"Once the failures reach a certain threshold, the circuit breaker trips"*
14. **GitHub Docs: Managing a branch protection rule** — https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/managing-a-branch-protection-rule — *"approving reviews will be dismissed as stale if the merge base introduces new changes after the review was submitted."*
15. **Git Docs: git-revert** — https://git-scm.com/docs/git-revert — *"Given one or more existing commits, revert the changes that the related patches introduce, and record some new commits"*
16. **Bazel Query Language** — https://bazel.build/query/language — *"Sky Query mode has the additional query functions allrdeps and rbuildfiles."*
17. **Gu & Mesbah (2024), arXiv:2403.16001** — https://arxiv.org/abs/2403.16001 — *"aim at reducing test execution time by selecting only the tests that are affected by code changes."*
18. **LangGraph Plan-and-Execute Notebook (GitHub)** — https://raw.githubusercontent.com/langchain-ai/langgraph/23961cff61a42b52525f3b20b4094d8d2fba1744/docs/docs/tutorials/plan-and-execute/plan-and-execute.ipynb — *"Only add steps to the plan that still NEED to be done."*
19. **Yao et al. (2022), ReAct, arXiv:2210.03629** — https://arxiv.org/abs/2210.03629 — *"reasoning traces help the model induce, track, and update action plans as well as handle exceptions"*
20. **Shinn et al. (2023), Reflexion, arXiv:2303.11366** — https://arxiv.org/abs/2303.11366 — *"Reflexion agents verbally reflect on task feedback signals, then maintain their own reflective text in an episodic memory buffer"*
21. **Prasad et al. (2023), ADaPT, arXiv:2311.05772** — https://arxiv.org/abs/2311.05772 — *"explicitly plans and decomposes complex sub-tasks as-needed, i.e., when the LLM is unable to execute them."*
22. **Fourney et al. (2024), Magentic-One, arXiv:2411.04468** — https://arxiv.org/abs/2411.04468 — *"a lead agent, the Orchestrator, plans, tracks progress, and re-plans to recover from errors."*
23. **AutoGen Magentic-One Orchestrator (GitHub)** — https://raw.githubusercontent.com/microsoft/autogen/main/python/packages/autogen-agentchat/src/autogen_agentchat/teams/_group_chat/_magentic_one/_magentic_one_orchestrator.py — *"Stall count exceeded, re-planning with the outer loop..."*
24. **OpenHands SDK `stuck_detector.py` (GitHub)** — https://raw.githubusercontent.com/OpenHands/software-agent-sdk/main/openhands-sdk/openhands/sdk/conversation/stuck_detector.py — *"Detects when an agent is stuck in repetitive or unproductive patterns."*
25. **SWE-agent Model Config Docs** — https://swe-agent.com/latest/reference/model_config/ — *"per_instance_cost_limit: float = 3.0 Cost limit for every instance (task)."*
26. **Claude Code Common Workflows Docs** — https://code.claude.com/docs/en/common-workflows — *"Claude reads files and proposes a plan before starting the work."*
27. **GitHub Copilot Coding Agent Docs** — https://docs.github.com/en/copilot/concepts/coding-agent/coding-agent — *"working with and steering Copilot in the same session."*
28. **CrewAI Agents Docs** — https://docs.crewai.com/en/concepts/agents — *"Maximum iterations before the agent must provide its best answer."*
29. **OpenAI Agents SDK `running_agents.md` (GitHub)** — https://raw.githubusercontent.com/openai/openai-agents-python/main/docs/running_agents.md — *"If we exceed the `max_turns` passed"*
30. **Anthropic Engineering: Building Effective Agents** — https://www.anthropic.com/engineering/building-effective-agents — *"Agents can then pause for human feedback at checkpoints or when encountering blockers."*
31. **Cemri et al. (2025), MAST, arXiv:2503.13657** — https://arxiv.org/abs/2503.13657 — *"identifies 14 unique modes, clustered into 3 categories: (i) system design issues, (ii) inter-agent misalignment, and (iii) task verification."*
32. **Panickssery et al. (2024), arXiv:2404.13076** — https://arxiv.org/abs/2404.13076 — *"an LLM evaluator scores its own outputs higher than others' while human annotators consider them of equal quality."*
33. **Liu et al. (2026), arXiv:2604.12147** — https://arxiv.org/abs/2604.12147 — *"A subpar plan hurts performance even more than no plan at all."*
34. **Madatha (2026), arXiv:2606.26924** — https://arxiv.org/abs/2606.26924 — *"Governance of this layer must be deterministic and tool-agnostic -- not delegated to further LLM orchestration."*
35. **Yuan et al. (2026), arXiv:2609.19654** — https://arxiv.org/abs/2609.19654 — *"Successful hierarchical and local repairs made fewer edits and retained more accepted commitments than full replanning."*
36. **Parasuraman & Manzey (2010), Europe PMC PMID 21077562** — https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:21077562&resultType=core&format=json — *"Automation complacency is found in both naive and expert participants and cannot be overcome with simple practice."*
