1. Ideas that extend the hypothesis
- Re-plan should cover cross-cutting constraints, not only architecture: data contracts, APIs, test assumptions, dependency versions, performance budgets, security invariants.
- Review should test whether Charter acceptance criteria are still right, not just whether the plan meets them.
- Prefer a delta plan over a full re-plan: identify affected task groups, interfaces, criteria, and branches.
- Feed planning with evidence: Forge handoff notes, failed rounds, Guardian findings, Assembler conflicts, and owner interventions.
- Add rollback and forward-fix options, including compatibility shims, rather than assuming rework.
- Re-plan after Guardian or Assembler findings too, especially when they imply design changes.
- Track “blast radius” from the start so later re-planning knows what is exposed.

2. Ideas that challenge it
- “Review the whole plan every time” is often too much; many issues are local defects.
- Reviewing completed and merged work wastes effort; scope re-plan to unmerged/unstarted groups plus affected interfaces.
- Frequent whole-plan reviews can cause thrash and owner fatigue.
- “Keep all working parts” is unsafe if architecture changes make them structurally incompatible.
- The planner may anchor on its own prior plan; use an independent reviewer or different vendor.
- Late discovery during Assembler may be cheaper to repair as an integration issue before full re-plan.
- A full re-plan can obscure a simpler local fix.

3. Triggers
- Start re-plan: interface or contract mismatch; shared-file ownership violation; dependency cycle; acceptance criterion impossible or test level wrong; cross-group data model change; security/privacy invariant break; performance budget impossible; external API/library incompatibility; repeated same-root-cause Forge failure; Guardian blocking finding requiring design change; Assembler conflict requiring semantic changes; CI failure spanning multiple groups.
- Handle locally: compile/lint/type errors; failing unit or smoke test in current task; missing edge case; style/refactor within owned files; textual merge conflict; dependency patch version; documentation; single-group micro-optimization; test rerun after flaky failure.

4. Keeping finished work
- Keep if code passes tests, files are disjoint from changed contracts, criteria remain valid, and coupling is demonstrably absent.
- Re-check if work touches shared interfaces, schemas, public APIs, config, migrations, fixtures, or cross-group tests.
- Rework or discard if it violates the new architecture, blocks integration, or costs more to adapt than rewrite.
- Allow temporary compatibility shims to preserve working code while adapting interfaces.
- Require regression tests for any kept work and mark it “kept but untrusted” for Guardian review.
- Preserve commits only up to the last green state; drop speculative partial work.
- Prefer cherry-pick or rebase over blind branch merge.

5. Who decides and how often
- Automatic: local fixes, retries, impact analysis, affected-group grouping, draft delta plan, test execution.
- Owner approves: Charter amendments, scope changes, accepting rework, deleting finished work, changing acceptance criteria, final merge.
- Re-plan only at task/group boundaries or after two failed fix rounds, not mid-task unless blocking.
- Loop guard: cap re-plans per change, escalate repeated root-cause categories, and retain “park” as fallback.
- Use explicit states: planned, coding, re-plan pending, owner decision, parked.
- Create a re-plan checkpoint after each group completes.

6. Names worth researching
- Architecture Decision Records (ADRs)
- Fitness functions / evolutionary architecture (Building Evolutionary Architectures)
- Mikado Method
- Contract testing (Pact)
- Strangler Fig pattern
- Spiral model (Boehm)
- Technical debt quadrant (Fowler)
- Blast radius analysis
- Change control board / impact analysis
- ReAct, Reflexion, Self-Refine, Tree of Thoughts, Plan-and-Solve prompting
- LangGraph, CrewAI (unsure)

7. The one question you think matters most that the owner hasn't asked
- When a structural issue appears, is the plan actually wrong, or is the implementation drifting from a still-valid plan?