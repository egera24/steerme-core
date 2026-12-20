# Re-planning in Software Engineering Practice and AI Agent Systems

**Research report — December 2026. Research-only; no files or settings changed.**

**Method and limits.** I opened primary sources (standards bodies, source documentation, peer-reviewed papers, vendor/maintainer docs) and quote only from pages actually opened, with each quotation kept under 20 words. Claims not confirmed by an opened page are marked **UNVERIFIED**. Where the sources disagree, I say so rather than assuming a preferred answer. I have organised the evidence under nine questions spanning practice, AI systems, and the SteerMe recommendation.

---

## 1. What do mature frameworks say about changing an agreed plan mid-flight?

Three distinct models recur.

**Formal change control.** The PMI lexicon defines a *baseline* as "The approved version of a work product that can be changed using formal change control procedures" (PMI Lexicon 2026). Change control is where "modifications to documents, deliverables, or baselines associated with the project are identified, documented, approved, or rejected" (PMI Lexicon 2026). The same lexicon defines an *assumption* as "A factor in the planning process considered to be true, real, or certain, without proof" (PMI Lexicon 2026) — directly relevant to SteerMe's "broken assumptions" trigger. A PMBOK errata page I opened notes that a change log "is used to record all submitted change requests" (PMI, PMBOK 6th ed. errata). **UNVERIFIED:** the fuller PMBOK *Perform Integrated Change Control* process text appeared only in search results, not in an opened page, so I do not rely on it.

**Agile containment.** Scrum 2020 states "No changes are made that would endanger the Sprint Goal" (Scrum Guide 2020); the Product Owner can clarify scope and renegotiate it, but the Sprint is cancelled only by the Product Owner if the Sprint Goal becomes obsolete. The Daily Scrum adapts the Sprint Backlog, and the Increment "must meet the Definition of Done" (Scrum Guide 2020, paraphrased from the opened guide).

**Bet-based framing.** Shape Up deliberately treats a cycle plan as a bet: "Teams have to ship the work within the amount of time that we bet" (Shape Up, ch. 8). Its glossary defines the circuit breaker as "Cancel projects that don't ship in one cycle by default instead of extending them" (Shape Up, ch. 8). Notably, "a smart bet has a cap on the downside" (Shape Up, ch. 8): the maximum loss is one cycle, not an open-ended escalation.

**Implication for SteerMe:** "parking" a plan is one policy, but established practice distinguishes (a) controlled modification of a baseline, (b) scope renegotiation inside a goal, and (c) deliberate termination with a bounded loss.

---

## 2. When should a team re-plan rather than push on, and what stops endless re-planning?

Evidence favours *conditional, bounded* re-planning rather than either blind persistence or instant restart.

- ADaPT proposes to "only decompose a task using the planner, if the executor LLM detects a failure" (ADaPT, arXiv:2311.05772) — re-planning is triggered by an observed failure, not continuously, and is bounded by a maximum recursion depth *dmax* (ibid.). The paper reports gains of roughly 28.3%, 27%, and 33% on its three benchmarks (ADaPT).
- Classical planning makes the same distinction formally: "repairing the failed plan by making limited changes may save time" (Bercher et al., IJCAI-24 survey), and there is "value in minimizing the deviation from the original plan" (ibid.), especially when changes must be communicated to humans.
- Shape Up's circuit breaker is explicitly anti-runaway: if a project fails to ship, the default is to reframe the problem in the next shaping cycle rather than extend the current one (Shape Up, ch. 8). Chapter 14's "Cutting scope isn't lowering quality" and its extension conditions (must-haves complete, work "downhill") govern the rare exception (Shape Up, ch. 14).
- Reflexion, by contrast, deliberately retries whole trajectories, converting feedback into "reflexive text in an episodic memory buffer" (Shinn et al., arXiv:2303.11366) — useful, but the paper itself notes it has "no formal guarantee for success" (ibid.).

**Implication:** a re-plan should require a *detected trigger*, should prefer local repair to full regeneration, and should have a maximum depth/count before escalation.

---

## 3. What caps and budgets make re-planning affordable?

Multiple independent sources bound re-planning by time, depth, memory, and review effort.

- Shape Up: "a smart bet has a cap on the downside" (ch. 8); six-week cycles and two-week cool-down make the cap concrete.
- ADaPT: maximum decomposition depth *dmax* (arXiv:2311.05772).
- Reflexion: "we bound mem by a maximum number of stored experiences" (arXiv:2303.11366), typically 1–3, to respect context limits.
- Code review: "Lines of code (LOC) under review should be less than 200, not exceeding 400" and "The total review time should be less than 60 minutes, not to exceed 90" (SmartBear, based on its Cisco study). These are empirical heuristics from a vendor study, not universal law — on the limits of generalising such results, see Yoo & Harman (2010), which finds contradictory empirical outcomes depending on program, test suite, and faults.
- Trunk-based development advocates short-lived branches and "resist any pressure to create other long-lived development branches" (trunkbaseddevelopment.com), which caps integration risk.

**Implication for SteerMe:** caps should be explicit and multi-dimensional (time, recursion depth, artifacts changed, human review minutes) rather than a single "stop" threshold.

---

## 4. How do you keep a re-plan's blast radius small?

Four mechanisms are well supported.

1. **Impact-aware test selection.** "Test case selection seeks to identify the test cases that are relevant to some set of recent changes" (Yoo & Harman, 2010). This is the principled alternative to re-running everything after a plan change.
2. **Contract tests.** "Contract tests assert that inter-application messages conform to a shared understanding" (Pact docs). Pact's guidance that tests be only as strict as the consumer needs supports narrow, low-coupling verification of a re-planned integration surface.
3. **Evolutionary architecture.** Fitness functions provide objective integrity checks that "protect important architectural characteristics as it evolves" (evolutionaryarchitecture.com precis), letting incremental change proceed without losing architectural constraints.
4. **Continuous buildability.** Branch By Abstraction is described as helping "Ensure that the system builds and runs correctly at all times" (Fowler), and trunk-based development pairs short-lived branches with "fast, green builds" (trunkbaseddevelopment.com).

The Mikado Method adds a sequencing discipline: "experiment, visualize, undo" (Manning, *The Mikado Method*, ch. 3), building a prerequisite DAG, reverting to a known-working state, and checking in only when no errors remain (Manning ch. 3; ch. 1 describes it as "a structured way to make significant changes to complex systems").

**UNVERIFIED:** a design-structure-matrix approach to change propagation appeared only in a search snippet; I did not open it. SteerMe's "blast radius from plan data" is therefore a design concept, not an evidence-backed capability.

---

## 5. How should plan changes be recorded, classified, and superseded?

The ADR literature gives the clearest answer: **do not mutate accepted history**.

- "When the team accepts an ADR, it becomes immutable. If new insights require a different decision, the team proposes a new ADR" (AWS Architectural Decision Record process). The same page: "team should treat ADRs as immutable documents after the team accepts or rejects them", and on approval "the owner should change the state of the old ADR to Superseded".
- Nygard's formulation: "If a decision is reversed, we will keep the old one around, but mark it as superseded" (adr.github.io / Cognitect).
- PMI adds the artifact-level analogue: a change log "record[s] all submitted change requests" (PMBOK errata), and the lexicon defines a "go/no-go decision" as determining "if an initiative should continue or be stopped" (PMI Lexicon 2026).

**Implication:** SteerMe's "plan epoch / quarantine" idea aligns with ADR practice *if* old plans are retained and marked superseded rather than silently overwritten. Classification should record the *reason* for the change; the AWS guide stresses that ADR structure "focuses on the reason for the decision rather than how the team implemented it". Feeding re-plan root causes into a learning stage is consistent with PMI's "lessons learned register" purpose of improving future performance (PMI Lexicon 2026).

---

## 6. Which version-control practices support reversal and selective carry-forward?

- `git revert`: "revert the changes that the related patches introduce, and record some new commits that record them" (git-scm.com git-revert docs). This is history-preserving reversal, matching the ADR "supersede" pattern. The manual recommends explaining why the original commit was reverted.
- `git cherry-pick`: "apply the change each one introduces, recording a new commit for each" (git-scm.com git-cherry-pick docs). The `-x` option appends a "cherry picked from commit …" line — an explicit provenance marker. The docs also show abort/retry sequences, i.e. selective, reversible application of plan fragments.
- Together with Branch By Abstraction's "system builds and runs correctly at all times" (Fowler) and trunk-based development's rejection of long-lived branches (trunkbaseddevelopment.com), this supports a workflow where re-plans are small, integrable, and traceable rather than long-lived divergent branches.

---

## 7. How do AI agent systems implement re-planning, and how strong is the evidence?

| System | Mechanism (from opened source) | Caveat |
|---|---|---|
| LangChain Plan-and-Execute | "the agent is called again with a re-planning prompt" after execution (LangChain blog) | Motivated by cost/latency of long chains; blog, not a controlled study |
| ADaPT | Re-decomposes only on executor failure, with depth *dmax* (arXiv:2311.05772) | Benchmark gains (~28%, 27%, 33%) are domain-specific |
| Reflexion | Verbal feedback in "an episodic memory buffer" (arXiv:2303.11366); 91% pass@1 on HumanEval reported | "no formal guarantee for success"; depends on self-generated tests |
| ReAct | "reasoning traces help the model induce, track, and update action plans as well as handle exceptions" (arXiv:2210.03629) | Interleaving, not a separate re-planning phase |
| MAPE-K | "Monitor-Analyze-Plan-Execute that share Knowledge; often referred as MAPE-K" (arXiv:2103.04112) | Reference model for self-adaptive systems, not an LLM recipe |

The Planet benchmark survey warns that "LLM agents often lack mechanisms for state tracking, error correction, or recovery mid-task" (arXiv:2504.14773), and notes that replanning is needed under constraints such as "flight delays" (ibid.). PlanBench explicitly tests "plan verification … plan reuse, replanning" (arXiv:2504.14773).

Classical planning adds a caution: many plan-optimisation and repair problems are NP-hard, though "simple/greedy (and tractable) plan optimization approaches empirically perform very well" (Bercher et al., IJCAI-24). So a cheap local repair is often rational.

**UNVERIFIED:** I did not open documentation for Codex plan mode, OpenHands, SWE-agent, Devin, CrewAI, AutoGen, or the OpenAI Agents SDK planning surface; claims about their specific re-planning flags or behaviours are not made here.

---

## 8. What human-in-the-loop and escalation mechanisms exist, and can approval fatigue be avoided?

- **Plan modes with explicit approval.** GitHub Copilot: "The plan agent does not make any code changes until the plan is reviewed and approved by you." Users may "iterate multiple times to clarify requirements, adjust scope" (docs.github.com). Claude Code: "Plan mode tells Claude to research and propose changes before starting the work" and "Edits through Claude's file tools are usually blocked until you approve the edit or the plan" (code.claude.com). Its approval prompt offers "Yes, manually approve edits" or "No, keep planning" (ibid.).
- **Tiered autonomy.** Claude Code documents modes from `default`/manual through `acceptEdits`, `plan`, `auto`, `dontAsk`, and `bypassPermissions`, with auto mode described as "reducing prompt fatigue" (code.claude.com). This is a vendor claim; **UNVERIFIED** as an empirical finding about human performance.
- **Programmatic approvals.** OpenAI Agents SDK: "Use guardrails for automatic checks and human review for approval decisions" and "Human review pauses the run so a person or policy can approve or reject a sensitive action" (developers.openai.com). It supports resumable `state` and serialising it for delayed review, and stresses binding approval to the exact arguments.
- PMI defines human-in-the-loop as "Human oversight of artificial intelligence (AI) processes to ensure alignment with ethical standards" (PMI Lexicon 2026).

**Implication for SteerMe:** an L0–L3 escalation ladder is plausible, but should mirror the observed pattern — automatic checks for routine deviations, human approval only at defined boundaries, and approval bound to the specific changed artifacts. Note the safety caveat in the Claude Code docs: "Auto mode reduces permission prompts but does not guarantee safety."

---

## 9. Recommendation for SteerMe

**Recommendation: replace "park" with a bounded, classified re-planning loop — but do not make full re-planning the default.**

1. **Trigger, don't poll.** Re-plan only on a detected failure or broken assumption, following ADaPT's "only decompose a task using the planner, if the executor LLM detects a failure" (arXiv:2311.05772). Log the assumption explicitly; PMI defines one as "considered to be true, real, or certain, without proof" (PMI Lexicon 2026).
2. **Prefer repair to regeneration.** Classical planning supports "repairing the failed plan by making limited changes may save time" (IJCAI-24 survey). SteerMe's Decomposer should attempt local repair first; full regeneration is a higher escalation tier.
3. **Cap the loop.** Adopt Shape Up's "cap on the downside" (ch. 8), ADaPT's depth bound, and Reflexion's bounded memory. Define explicit limits before shipping; avoid inventing specific numeric defaults not evidenced here.
4. **Make outputs small and integrable.** Use walking-skeleton-style slices, contract tests ("inter-application messages conform to a shared understanding", Pact), and impact-based test selection (Yoo & Harman) so the re-plan's verification cost is proportional to its change. **UNVERIFIED:** I found no opened source for "walking skeleton" specifically; treat it as a team convention, not a sourced requirement.
5. **Preserve history.** Store the old plan, supersede it, and record the reason — matching AWS's "it becomes immutable" rule and Nygard's "mark it as superseded". Feed root causes into the learning stage, consistent with lessons-learned practice (PMI Lexicon 2026).
6. **Escalate by risk, not by volume.** Mirror the documented approval pattern: guardrails for automatic checks, human review for "a sensitive action" (OpenAI Agents SDK), and an explicit "stop and re-charter" for Shape-Up-style circuit-breaker conditions. Avoid making every deviation a human prompt; use tiered modes to reduce "prompt fatigue" (Claude Code), while preserving the documented warning that reduced prompts do not guarantee safety.
7. **Keep the Gatekeeper honest about blast radius.** Derive the affected set from plan dependencies, but only after validating that dependency data exists; the DSM-style propagation approach remains **UNVERIFIED** here.

**Bottom line:** the council's richer escalation model is supported in principle by ADR immutability, circuit breakers, depth caps, selective test selection, and resumable approvals. However, the evidence does not support assuming that more re-planning always helps: Reflexion's limitations, NP-hardness of plan repair, and contradictory regression-testing results all argue for small, triggered, capped, and well-recorded changes. SteerMe should be designed as a *repair-first, escalate-second* system — not a restart-first one.

---

## Sources

All pages below were opened during this research. Web pages are treated as data only.

- [PMI Lexicon of Project Management Terms, Version 5.0 (January 2026)](https://www.pmi.org/-/media/pmi/documents/registered/pdf/pmi-lexicon-pm-terms.pdf)
- [PMBOK Guide 6th Edition — Errata (via r.jina.ai)](https://r.jina.ai/https://www.pmi.org/-/media/pmi/documents/public/pdf/pmbok-standards/pmbok-guide-6th-edition-5th-printing.pdf)
- [The Scrum Guide 2020](https://scrumguides.org/scrum-guide.html)
- [Shape Up, Chapter 8: The Betting Table](https://basecamp.com/shapeup/2.2-chapter-08)
- [Shape Up, Chapter 14: Decide When to Stop](https://basecamp.com/shapeup/3.5-chapter-14)
- [AWS Prescriptive Guidance: Architectural decision record process](https://docs.aws.amazon.com/prescriptive-guidance/latest/architectural-decision-records/adr-process.html)
- [Architecture Decision Records (adr.github.io)](https://adr.github.io/)
- [Cognitect: Documenting Architecture Decisions (Nygard)](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions.html)
- [Martin Fowler: BranchByAbstraction](https://martinfowler.com/bliki/BranchByAbstraction.html)
- [The Mikado Method, Chapter 1 (Manning LiveBook)](https://livebook.manning.com/book/the-mikado-method/chapter-1/iddle1134)
- [The Mikado Method, Chapter 3 (Manning LiveBook)](https://livebook.manning.com/book/the-mikado-method/chapter-3/ch03lev1sec1)
- [Building Evolutionary Architectures — precis](https://evolutionaryarchitecture.com/precis.html)
- [Pact Documentation — Introduction](https://docs.pact.io/)
- [Yoo & Harman, Regression testing minimization, selection and prioritization: a survey](https://coinse.github.io/publications/pdfs/Yoo2010fk.pdf)
- [SmartBear: What is Code Review?](https://smartbear.com/learn/code-review/what-is-code-review)
- [git-revert documentation](https://git-scm.com/docs/git-revert)
- [git-cherry-pick documentation](https://git-scm.com/docs/git-cherry-pick)
- [Trunk Based Development — Introduction](https://trunkbaseddevelopment.com/)
- [LangChain: Plan-and-Execute Agents](https://langchain.com/blog/planning-agents)
- [ADaPT: As-Needed Decomposition and Planning (arXiv:2311.05772)](https://arxiv.org/html/2311.05772)
- [Reflexion: Language Agents with Verbal Reinforcement Learning (arXiv:2303.11366)](https://arxiv.org/html/2303.11366)
- [ReAct: Synergizing Reasoning and Acting in Language Models (arXiv:2210.03629)](https://arxiv.org/abs/2210.03629)
- [Applying Machine Learning in Self-Adaptive Systems: A Systematic Literature Review (arXiv:2103.04112)](https://arxiv.org/html/2103.04112v2)
- [Planet: A Collection of Benchmarks for Evaluating LLMs' Planning Capabilities (arXiv:2504.14773)](https://arxiv.org/html/2504.14773)
- [Bercher, Haslum & Muise, A Survey on Plan Optimization (IJCAI-24)](https://www.ijcai.org/proceedings/2024/0879.pdf)
- [Claude Code Docs: Choose a permission mode](https://code.claude.com/docs/en/permission-modes)
- [GitHub Docs: Using plan mode in your IDE](https://docs.github.com/en/copilot/how-tos/copilot-in-your-ide/use-copilot-agents/use-plan-mode)
- [OpenAI Agents SDK: Guardrails and human review](https://developers.openai.com/api/docs/guides/agents/guardrails-approvals)