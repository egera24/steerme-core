**1. Ideas that extend the hypothesis**

- "Structural or architectural" is too narrow. Also trigger when: two parallel groups discover their *assumptions about a shared interface* are incompatible (not a merge conflict, a semantic one); an external dependency (library, OS API) shifted in a way that invalidates the plan's approach; a passing smoke test reveals the *intent* of a criterion was misread, even though the letter is satisfied.
- The review should be a **delta**, not a re-run: "Given the environment state and what is done, what changes in the remaining plan?" The owner sees a diff, not a new Planitarium document.
- The hypothesis only looks at *past* ("we already have working parts"). It should also look *forward*: does the work completed so far make the remaining tasks easier, harder, or reshape their dependency order?
- The re-plan should re-examine the **disjoint-file assumption** of the Decomposer. The most common mid-execution discovery is "the file I'm supposed to own is actually shared."
- "Working parts should be kept" is too binary. A part can compile and pass tests yet be built on an assumption that is now false. "Working" ≠ "still valid."

**2. Ideas that challenge it**

- "After every plan" is redundant: the Planitarium approval *is* the review point. Adding another mandatory review after it just adds latency before any code is written.
- "The whole integration plan" is too coarse a unit. Most real issues affect one or two task groups. Re-planning everything re-opens decisions the owner already made, costs tokens, and is disorienting for a non-coder who expected to approve two documents and then watch.
- "Review" is undefined. Is it a full second Planitarium run (minutes, multiple agents, a new approval)? A 30-second LLM patch to the remaining tasks? The cost and owner-attention burden differ by an order of magnitude.
- The hypothesis conflates *plan error* with *execution error*. A wrong assumption in the plan is one thing; an agent misreading a correct plan is another. Only the first needs a re-plan. The second needs Forge's existing 3-round loop or a Guardian fix.
- Risk of a **re-plan death spiral**: re-plan reveals a problem → fix re-plan reveals another → loop. The owner, a non-coder, becomes an involuntary rubber-stamp on the fourth revision.

**3. Triggers: start re-plan vs. handle locally**

Start a re-plan (delta review of remaining groups):
- A completed group's interface with an unstarted group is found to be wrong (field names, shapes, ordering).
- Assembler detects a *semantic* conflict: both groups edited the same conceptual entity, not just the same file.
- A test for an acceptance criterion fails in a way that shows the criterion's *premise* is false (not a bug in the code).
- An external dependency changed (breaking API, library deprecation) that the plan named explicitly.
- A group discovers it must touch a file owned by another group (disjointness violated).
- Guardian's fix round cannot resolve a finding because the fix requires restructuring beyond the group's files.

Handle locally (no re-plan):
- Unit/smoke test failure within one group → Forge's 3 rounds.
- Syntactic merge conflict in Assembler → resolve once, as designed.
- CI failure that is a type error, missing import, flaky test → Gatekeeper's 2 rounds.
- A task runs longer / uses more tokens than estimated → scheduling note, not structural.
- Code style or naming complaints from Guardian → fix in place.

**4. Keeping finished work**

- Classify each completed group: **KEEP / RE-CHECK / DISCARD**.
- **KEEP**: group's files are disjoint from the issue, its tests pass, its handoff-note assumptions are untouched. No action.
- **RE-CHECK**: group's files or its assumed interface *are* in the blast radius, but core logic is likely fine. Re-run its tests against the new integration state; Guardian gets a quick pass.
- **DISCARD**: the group's approach is fundamentally invalidated (e.g., it built a REST adapter but the re-plan switches to gRPC). Un-merge from the integration branch; its commit history remains for reference.
- Decision inputs: the plan's **task→criteria traceability** table (already in Planitarium output) plus each Forge handoff note (which records the group's assumptions). If a named assumption is invalidated, every downstream task that depended on it is at minimum RE-CHECK.
- Git topology helps: unmerged group branches are trivially discardable; merged groups on the integration branch need a revert commit.

**5. Who decides and how often**

- **Automatic, no owner:** local Forge rounds, merge-conflict resolution, Gatekeeper CI rounds.
- **Owner approves in one click (or rejects → park):** the delta re-plan. The system presents: "Groups A and B are kept. Group C is re-checked. Remaining groups D–F are re-sequenced as follows. Proceed?" One screen, one button.
- **Owner must deliberate (full stop):** any change to Charter acceptance criteria, any DISCARD of already-merged work, any scope expansion.
- **Hard cap: max 2 delta re-plans per change.** On the third structural issue, the change parks. This makes the loop finite and the owner's total approval burden bounded (original Charter + Plan + ≤2 deltas + Gatekeeper merge = ≤5 decisions).
- If the delta re-plan itself takes longer than the original Planitarium (token/time heuristic), abort and park rather than loop.

**6. Names worth researching**

- **Rolling wave planning** (PMBOK / agile PM): near-term detail, far-term outline; re-plan the next slice as the previous one completes.
- **Reactive replanning** in classical AI planning (e.g., works by Koenig, Likhachev, and the broader "plan–execute–replan" literature): how to detect that the world state diverged from the plan's model and generate a minimal delta.
- **Design by Contract** (Bertrand Meyer, 1986): pre/postconditions between modules; maps to the interface-mismatch trigger.
- **Change Impact Analysis** (software-maintenance literature, e.g., Fenton & Selby, *Software Metrics*): systematic propagation of a change through dependencies.
- **Contract testing / Pact.io**: consumer-driven contracts between services; analogous to "inter-group contracts" in the Decomposer.
- **Spiral model** (Barry Boehm, 1986): iterative cycles with explicit risk reassessment at each loop; the re-plan is a mini-spiral.
- **Blackboard architecture** (Hearsay-II, Erman et al. 1980): shared state read/written by multiple agents; relevant to how the SQLite store serves as the single source of truth during re-plan.
- **Contract Net Protocol** (Smith 1980): task auctioning between agents; relevant if re-plan needs to re-assign a task group.
- **Specification by Example** (Gojko Adzic, 2011): acceptance criteria as executable examples; useful for the "criterion's premise is false" trigger.
- **Feature-Driven Development** (FDD): small, deliverable feature slices with explicit dependency ordering; close to SteerMe's task-group model.
- **Theory of Constraints** (Goldratt): identify the single bottleneck before re-optimizing; prevents "re-plan everything when one task group is the actual problem."
- *(unsure)* "Adaptive project planning" as a formal named methodology — the concept exists in military and NASA project literature but I am not confident in a single canonical citation.

**7. The one question that matters most**

**Who classifies an issue as "structural" versus "local," and what is the cost of getting that classification wrong?** The non-coder owner cannot judge whether a failing test is a Forge-level bug (3-round fix) or a Plan-level assumption failure (re-plan). If the system over-classifies, the owner is interrupted for nothing and trust erodes. If it under-classifies, the agent flails through 3 rounds, parks, and the owner now has to figure out *why* it parked. The owner's hypothesis asks *when to re-plan*; the harder question is *who decides that it's time to re-plan, what evidence they need, and how they communicate that decision to a non-coder watching a screen.* That classification step — its inputs, its threshold, and its explainability to the owner — is the actual missing component, not the re-plan procedure itself.