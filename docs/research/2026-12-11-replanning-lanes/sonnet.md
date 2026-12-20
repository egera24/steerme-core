# Mid-delivery re-planning for SteerMe: research report (2026-12-11)

I found no study or standard that tests the owner's hypothesis directly. Most of what follows is established practice that I have mapped onto SteerMe. Where that mapping is my own inference, I say so.

## Summary

- The owner's hypothesis, as stated, does not hold. A full review after every plan and every structural issue costs too much owner attention. It is also mostly redundant with plan approval.
- The mature practices I read all do the same thing. They keep a fixed goal and a fixed time or effort limit, assess the impact of a problem before approving a change, and escalate by scope. They cancel or reshape instead of extending without limit. None of them reviews the whole plan every time.
- The component SteerMe lacks is the classifier. The things that feed it are ordinary engineering practice: explicit contracts, recorded assumptions and traceability.
- I recommend option (c) plus a cheap version of (d), with contract-first planning as prevention (section 8).

## 1. Professional practice

**Scrum.** The Scrum Guide protects the goal and lets the scope move. It says "No changes are made that would endanger the Sprint Goal" and "Scope may be clarified and renegotiated with the Product Owner as more is learned." It allows cancellation only when the goal is obsolete: "A Sprint could be cancelled if the Sprint Goal becomes obsolete." Only the Product Owner can cancel. Refinement is continuous ("breaking down and further defining Product Backlog items"). Finished work is judged against a Definition of Done ("a formal description of the state of the Increment").

**Shape Up.**
- Time is fixed and scope varies: "fixed time, variable scope." The appetite is a creative constraint, not an estimate.
- Scope hammering means "Forcefully questioning a design, implementation, or use case to cut scope and finish inside the fixed time box."
- The circuit breaker is the default stop: "Cancel projects that don't ship in one cycle by default instead of extending them by default."
- If the remaining work is still uncertain, Chapter 14 says to do something else next cycle and put the project "back in the shaping phase." Extensions are rare and only when the remaining work is clearly well understood.
- For SteerMe, this is the closest published model of "stop and re-charter." The default is stopping, not patching.

**Change control and impact analysis.**
- The NASA Software Engineering Handbook asks for "a process that assesses the impact of the proposed changes prior to approval." It also asks for forward and backward traceability to design, code and tests.
- The Microsoft Project guidance on change requests tiers the decision by impact. The project manager approves within limits, a change control board takes major changes, and scope changes go to the sponsor. Its sample thresholds are a delay of more than 14 days or funding of $100,000 or more.
- I did not open PMBOK, ISO/IEC/IEEE 29148 or ISO 10007 themselves. Everything I know about them comes from secondary summaries, so treat it as UNVERIFIED. That includes the claim that PMBOK's integrated change control offers approve, reject or defer.
- The tiered-authority pattern is solid. For SteerMe it means the owner decides on scope and criteria, and routine changes are decided by the system.

**Rolling-wave planning.** I could not open the PMI page (403), so I have no verified source. The idea, detailed near-term and coarse far-term planning, is the basis of option (d).

**ADRs.** Nygard: "we will keep the old one around, but mark it as superseded." Decisions are never edited. They are replaced, with the history kept. SteerMe's plans should follow the same rule: a plan version is superseded, and old approvals become history. This also fits your point that an earlier review approval does not approve the new state.

**Evolutionary architecture and fitness functions.** Thoughtworks defines a fitness function as "an objective integrity assessment of some architectural characteristics," run in "an automated, continual manner." This is the mechanism for finding out whether the code drifted from a correct plan. A fitness function can flag drift without a judgment call.

**Mikado Method and branch by abstraction.**
- The Mikado page describes "a process for surfacing hard-to-see dependencies" and a graph that guides restructurings. The page does not describe reverting changes. Whether Mikado reverts a failed attempt is UNVERIFIED from my sources.
- Branch by abstraction exists to "Ensure that the system builds and runs correctly at all times." The principle for SteerMe is that finished work stays green while a change is in flight.

**Contract testing.**
- Fowler's consumer-driven contracts article says contracts let a provider catch incompatible changes before they ship. It also says the pattern "exposes hidden coupling" but does not remove the need for coordination.
- Pact's docs describe checking each application in isolation against "a shared understanding," and confirming apps work together without deploying everything first.
- This directly supports your point that disjoint files are not independent groups.

**Design structure matrices.**
- The MIT DSM page says a DSM models "the elements of a system and their interactions." It does not mention change propagation.
- Search snippets say research has used DSMs for change propagation (Clarkson et al. 2004). That is UNVERIFIED because I could not open the paper.
- For SteerMe, a group-to-group matrix of files and interfaces is the data structure for blast-radius calculation.
- The modularity literature is mixed (UNVERIFIED, search snippet only). Low coupling helps, but it is not a guarantee.

**Triggers, deciders, finished work.**
- Triggers are things that endanger the goal, a goal that is obsolete, a broken assumption, or an unfinished time box.
- The person who owns the goal decides: the Product Owner, the sponsor or the board.
- Finished work stays if it still meets the Definition of Done. It is not thrown away just because the plan changed.

## 2. AI agent systems

**Plan-and-execute and LLMCompiler.** LangChain's post says that after execution the agent "may generate a follow-up plan." It does not say whether that covers the whole task or only the remaining steps. In LLMCompiler a "Joiner" decides whether to finish or re-plan, using the full graph history, including task results. So re-planning is a decision made at a defined point, using the history.

**ADaPT.** It decomposes "as-needed, i.e., when the LLM is unable to execute" a sub-task, and does so recursively. This is local, failure-triggered re-planning of only the part that failed. The paper reports gains of up to 28.3% on ALFWorld, 27% on WebShop and 33% on TextCraft.

**Reflexion.** The agent stores verbal reflections on feedback in an episodic memory and reuses them in later trials. It does not change weights. This is a model for SteerMe's learning stage (recorded root causes fed into later planning). It is not a plan-repair mechanism.

**Coding agents and platforms.**
- *Claude Code:*
  - Plan mode proposes an approach before edits.
  - The best-practices page says: "after two failed corrections run `/clear` and write a better prompt instead of a third."
  - `/rewind` restores code and conversation to an earlier point. Checkpoints "work alongside git rather than replacing it," and files touched only by Bash commands are not restored.
  - So the shipped pattern is a cap of two corrections, then reset with what was learned.
- *GitHub Copilot coding agent:* it plans, works on one branch and opens one pull request per task. Humans refine before and after. I found no documented automatic re-planning.
- *OpenHands and SWE-agent:* I opened only the abstracts. SWE-agent's abstract credits its agent-computer interface for improved editing and navigation. It says nothing about re-planning.
- *Multi-agent frameworks:* none of the pages I opened documents re-planning that keeps completed work. CrewAI's agents page describes `max_iter` (default 20), where the agent "must provide its best answer", and its `reasoning` option plans before execution, not after. Re-planning in AutoGen and the OpenAI Agents SDK is UNVERIFIED. I did not open an AutoGen page, and the OpenAI Agents SDK page I opened covers only the turn limit.

**Anthropic's own guidance.**
- "Building effective agents" recommends "stopping conditions (such as a maximum number of iterations)" and pausing "for human feedback at checkpoints or when encountering blockers."
- The multi-agent research post has the lead agent save its plan to memory, so it survives context loss. It also describes systems that "resume from where the agent was," with "regular checkpoints."

**Research on planning failures.**
- *MAST taxonomy:* 14 failure modes in three groups (system design, inter-agent misalignment, task verification), from 1,600+ annotated traces.
- *ToolMaze:* implicit semantic failures cause the steepest drops. Agents "over-trust corrupted outputs." Dynamic replanning is "a distinct bottleneck unaddressed by model scaling or prompting."
- *Hell or High Water:* agents "struggle to formulate and execute backup plans in response to environment feedback."
- *End-to-end software development study:* omitted requirements and weak self-verification are the main bottlenecks.
- Together these imply an agent that detects its own plan problem is unreliable. An independent, vendor-different check is justified, and evidence should come from tests and contracts, not from the agent's self-assessment.

**Classical AI.** Fox, Gerevini, Long and Serina (ICAPS 2006) argue that stability, meaning similarity between the old and new plan, is valuable and that plan repair preserves more of the original plan than replanning. I only saw this in search snippets, because the full text was blocked (403). Treat it as UNVERIFIED but consistent with the delta idea. I did not open anything on MAPE-K or continual planning.

**Whole, remaining, or affected part?** In what I opened, agent systems re-plan the remaining steps or the failed sub-task (ADaPT), or leave it unspecified (LangChain). I found none that produces a reviewed delta against an approved plan, so that part is new design for SteerMe. Loop prevention is by iteration caps and stuck detection (section 7).

## 3. Full review versus scoped review

- I found no controlled study comparing a whole-plan review after each problem with a scoped review of the affected part. That is a gap in my research, not evidence either way.
- *Indirect support for scoping:*
  - Google's CI paper (Memon et al., 2017) reports that "very few of our tests ever fail, but those that do are generally 'closer' to the code they test." That is from the abstract only. It supports using dependency distance to scope re-verification.
  - The paper also says conventional regression test selection did not fit, because coverage data goes stale under high code churn. That was from a search snippet (UNVERIFIED). The lesson for SteerMe is to keep dependency data current: recompute it from the plan and the branch after every group, not from a stale map.
  - NASA requires impact assessment before approval, which is scoped by traceability.
- *Risk of scoping:* automatic impact analysis can miss impacts or flag false ones (academic snippet, UNVERIFIED). The map is only as good as the declared dependencies.
- *When a full review pays off (my inference):*
  - A shared contract or the Charter changes.
  - The affected set spans most groups.
  - The same root cause shows up in two or more groups.
  - The scoped analysis cannot bound the damage, for example because dependencies were never declared.
  - The plan's core approach is invalidated.
- Otherwise a full review costs owner attention with little new information.

## 4. Keeping finished work

The sources support the principle, not a specific rule set. Keep the build green (branch by abstraction), judge by a Definition of Done (Scrum), use contracts to confirm parts still work together (Pact), and use checkpoints alongside git (Claude Code). The git practices you list (revert, cherry-pick, shims) are standard, but I did not verify them against a source.

My proposed rule, based on your council's draft, uses four states:

| State | Rule |
|---|---|
| KEEP | Outside the affected scope, and green on the new integrated baseline against the amended criteria. |
| RE-VERIFY | Inside the blast radius or resting on a failed assumption. Rerun its tests, contract tests and Guardian review against the new state. |
| REWORK | Its tasks conflict with the new plan. Reuse its branch as a starting point. |
| DISCARD, with salvage | Wrong approach. Keep the tests and notes. |

- An earlier Guardian approval is history. It does not approve the new state.
- Each task's handoff note should list its assumptions, so the re-verification set can be computed.
- Checkpoints must be git commits, not agent-side snapshots. Claude Code's own docs say its checkpoints miss Bash-made changes.

## 5. Triggers and classification

I found no accepted five-way taxonomy. The nearest analogues are:
- Tiered authority by impact (Microsoft Project guidance).
- Scrum's split between renegotiating scope and cancelling an obsolete goal.
- Shape Up's cut-scope, then cancel, then reshape sequence.

So the L0–L4 ladder is a reasonable design. It is not an industry standard.

**Wrong plan versus drifted code.** Compare the code to the plan, and the plan to reality.
- If the code violates a stated contract, an assumption or a file-ownership boundary, the code drifted. That is L0 or L1: fix the code.
- If the code follows the plan and the plan's assumption is falsified (library behaviour, interface mismatch, impossible criterion), the plan is wrong. That is L1 or higher.

**Who classifies.** The best design is layered:
1. Fixed rules on hard evidence do the first pass. Examples:
   - A contract test fails.
   - The same failure fingerprint appears twice.
   - A task needs a file outside its group.
   - A criterion has no feasible test.
   - Guardian marks a finding as design-level.
2. An AI classifier from a different vendor than the Forge agent may propose the level and explain it. It may only escalate, never downgrade a rule-triggered escalation.
3. The owner is involved only at L2 and above, or when rules and classifier disagree.

**Cost of a wrong classification.** Classifying too low (a structural issue treated as local) is the expensive error. It leaves repeated failures, hidden incompatibilities and late discovery at the Assembler. Classifying too high costs owner time and approval fatigue. Anthropic reports that "users accept 93% of them anyway" (permission prompts) and that fatigue means "people stop paying close attention to what they're approving." So too many escalations make the real ones less reliably read. Bias toward the low-cost error only if every L0 and L1 decision is logged and cheap to inspect later.

Is the classifier the missing component? Yes, but it is mostly a rules-and-evidence component. The evidence sources (contract tests, assumption records, ownership checks) have to exist first.

## 6. The non-coder owner

This section is mostly my inference. The only quantified evidence I opened is Anthropic's approval-fatigue statistic above.

- **Show a delta, not a plan.** Give a one-screen summary: what changed, why (the root cause in plain language), which groups are affected, what stays, what is redone, effort and token cost, and what happens to each acceptance criterion.
- **Offer two or three options with a recommendation.** For example: "Fix inside the group," "Re-plan these two groups," "Stop and re-charter." Give the trade-off and the cost of doing nothing.
- **Reserve owner decisions** for anything that changes a criterion, drops or defers scope, goes over budget, or hits L2 or above, plus any park.
- **Automate and log, without prompting:**
  - L0 and L1 fixes that touch no interface or criterion.
  - Quarantining stale work.
  - Rerunning regression and contract tests.
  - Salvaging tests.
- **Reduce rubber-stamping:** show the owner no more than about one decision per change, at most, unless something is genuinely structural. A weekly digest of auto-handled items is enough. Occasionally include a "what would change your mind" line so the owner has a reason to read.

## 7. Limits and loops

- **Iteration caps:**
  - OpenAI Agents SDK raises `MaxTurnsExceeded`, and a handler can supply a fallback output.
  - CrewAI has `max_iter` with a default of 20, plus a fixed stop after the same tool call and the same result occur five times.
  - Anthropic recommends stopping conditions such as a maximum number of iterations.
- **Stuck detection (OpenHands SDK):**
  - It is on by default.
  - It flags 4+ identical action-observation pairs, 3+ repeated errors, and a ping-pong pattern over 6+ cycles. It can halt execution.
  - A GitHub issue (from a search result, not opened) reports false positives on legitimate polling, so thresholds need tuning.
- **Human-scale rule:** after two failed corrections, reset with what was learned (Claude Code).
- **Microservice circuit breaker (Azure):** a failure count within a time window opens the breaker. A half-open state allows limited trial calls, and a manual override exists.
- **Shape Up's version:** the deadline hits, the project is cancelled by default, and it goes back to shaping.

For SteerMe I suggest, as my own proposal (the numbers are not from any source):
- At most two re-plans per change.
- Each re-plan needs a new root-cause fingerprint.
- Re-plan only at task or group boundaries.
- Reject a re-plan that lowers the count of passing criteria.
- When a cap is hit, park with a short report, and offer re-charter as the default next step, like Shape Up.

## 8. Options for this project

Costs are qualitative estimates, not measurements.

| Option | Cost | Protects against | Fails when |
|---|---|---|---|
| **(a) Park only** | Lowest tokens. Highest owner time, because the owner re-plans by hand and non-coders may be unable to. | Nothing new, but it is safe. | Every structural problem becomes a stall. The owner cannot tell what is salvageable. |
| **(b) Full review after every plan and structural issue** | Highest: planner and judge tokens each time, plus a full-plan read by the owner. | Anchoring and missed knock-on effects. | The owner approves by reflex (fatigue). Redundant with plan approval. Local defects trigger heavy rework. The original planner anchors on its own plan unless the reviewer is a different vendor. |
| **(c) Scoped delta re-plan, classified triggers, full review above a threshold** | Moderate. A small delta for most events, and a heavy pass only at L2 or higher. | Most mid-delivery surprises at proportional cost. Keeps finished work. | The classifier under-classifies, or dependencies are undeclared so the blast radius is wrong. Needs assumptions, contracts and traceability to work. |
| **(d) Planned checkpoints after each group** | Fixed, predictable, low per checkpoint if automated. | Slow drift and criteria that go stale without an obvious failure. This is rolling-wave planning. | Becomes ritual when nothing is wrong. It does not catch a fast-breaking issue between checkpoints, so it needs (c) alongside. |
| **(e) Re-charter-first, Shape Up style** | Moderate to high. Discards in-flight work. | Sunk-cost patching of a plan whose premises are wrong. | Too eager. It loses working code, and it is blunt for local problems. |
| **(f) Prevention: contract-first plan plus walking skeleton and early contract tests** | Front-loaded cost in planning. Cheaper later. | Incompatibilities that would only appear at the Assembler. | Contracts are written wrongly, or the interface was never anticipated. It reduces triggers but never eliminates them. (Walking skeleton is a Cockburn term; I could not open the source.) |
| **(g) Independent vendor reviewer at each trigger** | An extra review call per trigger. | The planner's own anchoring, and the classifier's self-assessment bias (see the agent-failure studies in section 2). | The reviewer is as uninformed as the planner. It needs the same evidence. |

## 9. Recommendation

**Does the hypothesis hold?** Partly.
- "After every plan, review the whole integration plan" is redundant. The owner's approval of the plan is already a review, and the Planitarium's judge adds another.
- "On every structural issue, review the whole integration plan" is right only for integration-level issues. For group-level issues it is excessive and tires the owner.
- "Structural or architectural" is too narrow. Include criteria, test oracles, external API changes and assumption failures.
- "Without starting over" and "keep what works" are right, but sharpen "works" to "still valid on the new baseline."

**What to build, in order:**
1. **Evidence first.** Record assumptions in plans and handoff notes. Define explicit contracts between groups, with contract tests, plus a group-to-group dependency table (the DSM). Without this the classifier has nothing to read.
2. **Classifier.** Fixed rules, with a different-vendor AI classifier that can only escalate. L0 and L1 are automatic and logged. L2 and above come to the owner as a delta.
3. **Re-plan as a delta.** Light "plan repair" mode, one model, delta only, against a superseded plan version. Use the heavy multi-planner mode only for L2 or above, or for a Charter amendment. Plan versions are superseded, never edited.
4. **Plan epoch.** On approval, stop or quarantine only affected groups. Keep the independent ones running.
5. **Keep-or-redo states** as in section 4. Salvage tests.
6. **Checkpoint after each group (option d).** Automatic and cheap: rerun the contract tests, check the assumption ledger and the criteria's testability. It reaches the owner only if something changed.
7. **Caps from section 7**, with park (and a re-charter offer) as the fallback.
8. **Learning:** log each re-plan's root cause and feed it into later planning.

**What would change my answer:**
- If the first dozen real changes show that nearly all problems appear at the Assembler, shift toward (f) and more frequent checkpoints.
- If groups rarely share interfaces, contracts and the blast-radius machinery are overkill, and (c) with park may be enough.
- If rule-based classification proves unreliable, the owner would need to review more at L1.
- If re-plans rarely get approved on the first try, the delta format needs rework. If they are nearly always approved, fatigue is setting in, and more should be automatic.
- If the owner is happy to review each structural issue, the full review (b) becomes affordable. Cost, not correctness, is the reason I rule it out.

## Not verified

- PMBOK, ISO/IEC/IEEE 29148 and ISO 10007 (only secondary summaries seen).
- Fox et al. plan stability, Clarkson et al. change prediction, and the modularity papers (search snippets only).
- MAPE-K, Devin, AutoGen and Codex CLI re-planning behaviour (not opened).
- Cockburn's walking skeleton and the PMI rolling-wave page (blocked or 404).
- Whether Mikado reverts failed attempts.
- All cost and cap numbers in sections 6–8 are my proposals or estimates.

## Sources

All pages below were opened. Quotes are 20 words or fewer.

- [Shape Up, Set Boundaries](https://basecamp.com/shapeup/1.2-chapter-03) — "fixed time, variable scope"
- [Shape Up, Chapter 14 and glossary](https://basecamp.com/shapeup/3.5-chapter-14) — "Cancel projects that don't ship in one cycle by default instead of extending them by default."
- [Scrum Guide](https://scrumguides.org/scrum-guide.html) — "Scope may be clarified and renegotiated with the Product Owner as more is learned."
- [Fowler, Branch by Abstraction](https://martinfowler.com/bliki/BranchByAbstraction.html) — "Ensure that the system builds and runs correctly at all times"
- [Mikado Method](https://mikadomethod.info/) — "a process for surfacing hard-to-see dependencies"
- [Nygard, Documenting Architecture Decisions](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions) — "we will keep the old one around, but mark it as superseded"
- [ADR GitHub site](https://adr.github.io/) — an ADR "captures a single AD and its rationale"
- [Thoughtworks Radar, architectural fitness function](https://www.thoughtworks.com/en-ca/radar/techniques/architectural-fitness-function) — "an objective integrity assessment of some architectural characteristics"
- [Fowler, Consumer-Driven Contracts](https://martinfowler.com/articles/consumerDrivenContracts.html) — "the provider will have immediate insight into the issue"
- [Pact docs](https://docs.pact.io/) — messages "conform to a shared understanding"
- [NASA Software Engineering Handbook](https://swehb.nasa.gov/x/CwIfBg) — "a process that assesses the impact of the proposed changes prior to approval"
- [Microsoft Project, evaluating change requests](https://support.microsoft.com/en-us/project/how-to-evaluate-project-change-requests) — "Schedule delay of more than 14 days or will delay project end date."
- [MIT, Design Structure Matrix book page](https://stuff.mit.edu/people/eppinger/SDE-MIT/DSM_Book.html) — "designing, developing, and managing complex systems"
- [Google, Taming Google-Scale Continuous Testing](https://research.google/pubs/taming-google-scale-continuous-testing/) — "generally 'closer' to the code they test"
- [LangChain, Planning Agents](https://www.langchain.com/blog/planning-agents) — "generate a follow-up plan"
- [ADaPT, arXiv 2311.05772](https://arxiv.org/abs/2311.05772) — "as-needed, i.e., when the LLM is unable to execute them"
- [Reflexion, arXiv 2303.11366](https://arxiv.org/abs/2303.11366) — "reinforce language agents not by updating weights, but instead through linguistic feedback"
- [MAST, arXiv 2503.13657](https://arxiv.org/abs/2503.13657) — 14 failure modes in 3 categories
- [OpenHands, arXiv 2407.16741](https://arxiv.org/abs/2407.16741) — "a platform for the development of powerful and flexible AI agents"
- [SWE-agent, arXiv 2405.15793](https://arxiv.org/abs/2405.15793) — custom agent-computer interface
- [ToolMaze, arXiv 2606.05806](https://arxiv.org/abs/2606.05806) — dynamic replanning "a distinct bottleneck unaddressed by model scaling or prompting"
- [Hell or High Water, arXiv 2508.11027](https://arxiv.org/abs/2508.11027) — "struggle to formulate and execute backup plans in response to environment feedback"
- [End-to-end software development agents, arXiv 2511.04064](https://arxiv.org/abs/2511.04064) — "the omission of requirements" is the primary bottleneck
- [Why Do LLM-based Web Agents Fail?, arXiv 2603.14248](https://arxiv.org/abs/2603.14248) — "low-level execution remains the dominant bottleneck"
- [Claude Code, best practices](https://code.claude.com/docs/en/best-practices) — "after two failed corrections run `/clear` and write a better prompt instead of a third"
- [Claude Code, common workflows](https://code.claude.com/docs/en/common-workflows) — plan mode: "Claude reads files and proposes a plan before starting the work."
- [GitHub Copilot coding agent](https://docs.github.com/en/copilot/concepts/agents/coding-agent/about-coding-agent) — "Copilot can research a repository, plan changes, and implement them in the background."
- [Anthropic, Building effective agents](https://www.anthropic.com/engineering/building-effective-agents) — "stopping conditions (such as a maximum number of iterations)"
- [Anthropic, multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system) — "saving its plan to Memory to persist the context"
- [Anthropic, Claude Code auto mode](https://www.anthropic.com/engineering/claude-code-auto-mode) — "users accept 93% of them anyway"
- [OpenAI Agents SDK, running agents](https://openai.github.io/openai-agents-python/running_agents/) — "we raise a MaxTurnsExceeded exception"
- [CrewAI, agents](https://docs.crewai.com/en/concepts/agents) — `max_iter`: "Maximum iterations before the agent must provide its best answer."
- [OpenHands SDK, stuck detector](https://docs.openhands.dev/sdk/guides/agent-stuck-detector) — "automatically halt execution when stuck patterns are detected"
- [Microsoft Azure, Circuit Breaker pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker) — "prevent an application from repeatedly trying to run an operation that's likely to fail"