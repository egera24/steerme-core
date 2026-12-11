1. Ideas that extend the hypothesis
- Re-plan should produce a delta against the original plan, not a brand-new full plan, so the non-coder owner reviews only what changed.
- Keep an assumption log from Planitarium; re-planning should diff new findings against logged assumptions.
- Use the Decomposer file-ownership matrix to compute re-plan scope: every group touching a changed file, plus their direct dependents.
- Re-plan must re-validate acceptance criteria, not just architecture; a criterion can become untestable, redundant, or impossible without structural change.
- Add a re-plan budget (token rounds, wall-clock time, owner approvals) recorded in SQLite.
- Trigger re-plan when external interfaces change (package, API, schema), not only when internal structure breaks.

2. Ideas that challenge it
- “Whole plan every time” is too much: a single-file API mismatch does not invalidate parallel groups with disjoint files.
- Too little: reviewing plan text ignores hidden coupling; already-committed groups can break at Assembler even when the plan looks fine.
- Wrong for a non-coder owner: full architectural re-review on every issue causes approval fatigue and rubber-stamping.
- “Keep working parts” is dangerous: code can pass local tests yet violate amended Charter criteria.
- Re-planning on every structural issue rewards brittle planning; better to design tasks with loose coupling and local fallback.

3. Triggers
Start a re-plan:
- Forge task exhausts 3 rounds and still fails unit or smoke tests.
- Guardian returns blocking findings that contradict Charter acceptance criteria.
- Two groups claim the same file (ownership collision).
- Decomposer detects a dependency cycle between groups.
- External dependency changes an imported interface.
- Any agent marks an acceptance criterion impossible.

Handle locally instead:
- Unit test failure fixed within Forge’s 3 rounds.
- Smoke flake from environment, not code.
- Lint, formatting, or rename inside one group’s owned files.
- Adding a unit test for an already-covered criterion.
- Guardian non-blocking suggestions.

4. Keeping finished work
- Keep: committed branch passes unit and smoke tests; its files are outside re-plan scope; its criteria remain valid under the amended Charter.
- Re-check: any group depending on a re-planned group; any group touching shared interfaces; run their tests against the new integration branch before merge.
- Throw away: uncommitted Forge session work; branches re-scoped out of the Charter; code failing Guardian against the amended Charter.
- Decision rule: if a file changes owner or scope, invalidate all groups touching it and re-plan downstream; disjoint finished groups stay but receive a regression smoke test.

5. Who decides and how often
- Automatic: detect triggers from SQLite logs and file diffs; propose re-plan scope and delta plan.
- Owner: approves Charter amendments, scope changes, and budget overruns; merges final pull request.
- Agent: proposes re-plan; cannot alter Charter or start new sessions without owner sign-off.
- Limits: maximum 2 re-plans per change; maximum 1 re-plan per group; after the limit, the change parks and requires manual owner intervention.
- A re-plan cannot add acceptance criteria without a new Charter version.

6. Names worth researching
- Continuous Integration / Continuous Delivery (CI/CD)
- Trunk-Based Development
- Change Impact Analysis
- Ripple Effect Analysis
- Regression Test Selection
- Rolling Wave Planning
- Spiral Model (Boehm)
- CMMI Decision Analysis and Resolution
- Human-in-the-loop / Mixed-initiative systems
- OODA loop
- Test-Driven Development
- Behavior-Driven Development
- Definition of Done
- Technical Debt
- Story Slicing / INVEST
- Pull Request
- Contract Testing / Consumer-Driven Contracts (Pact) (unsure)
- Cynefin framework (unsure)
- ReAct agent loop (unsure)

7. The one question
When is it cheaper to scrap the in-progress change and re-charter than to keep re-planning around already-built parts?