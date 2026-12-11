# Council summary: re-planning mid-change (2026-12-11)

One round, the same [brief](brief.md) to five models through the RouteMe gateway, no model saw another's answer.
Orchestrator: Claude Opus 5.5, which kept or dropped ideas without adding its own. Counts below say how many of the
five seats raised an idea; they are not votes.

| Seat | Gateway id | Result |
|---|---|---|
| Nemotron 3.5 Super (Kilo) | `kilo/nemotron-super-vl-free` | answered, 58 s |
| Kimi K3.1 Pro (NVIDIA) | `nvidia/kimi-k3.1-pro` | answered on retry (streaming), 215 s |
| Qwen 3.8 27B (Cloudflare) | `cloudflare/qwen3.8-27b` | answered on retry (streaming; first try hit the gateway's 60 s limit), 84 s |
| beam-contributor (OpenCode) | `opencode/beam-contributor` | answered, 47 s |
| Mistral Large 4 (NVIDIA) | `nvidia/mistral-large-4` | stand-in for Ernie; answered on 3rd try with a 16k output limit (it spent 6k on reasoning first), 882 s |

Ernie (`openrouter/ernie-5.5-flash-free`, `kilo/ernie-5.5-flash-free`) was unreachable: OpenRouter says it is no longer
free, Kilo returns "model does not exist".

## Kept (went into the research brief)

- **Delta re-plan, not a new plan** (5/5). The owner sees what changed and why, not a fresh document.
- **Escalation levels** (4/5, named differently): fix in the task → re-plan one group → re-plan the integration →
  amend the Charter → stop / re-charter. Only the integration level matches "review the whole integration plan".
- **Scope from the blast radius** (5/5): affected groups plus their dependents, computed from the plan's file
  ownership and dependency edges.
- **Disjoint files ≠ independent groups** (4/5): groups share interfaces; explicit contracts between groups, early
  contract tests or a thin end-to-end "walking skeleton" find incompatibilities before the Assembler.
- **Assumption log** (3/5): plans and handoff notes record assumptions, so a failed assumption shows which done work
  rests on it.
- **Re-check the acceptance criteria, not only the plan** (4/5): a criterion can be wrong, untestable, or its intent
  misread even when its letter passes.
- **Trigger list** (5/5): interface/contract mismatch, external library or API break, same root cause failing
  repeatedly, blocking review finding needing a design change, semantic merge conflict, file ownership violated,
  impossible criterion, observed Charter risk, owner scope change. Local instead: a failing test inside a task, lint,
  textual conflict, a reproduced flaky test, non-blocking review comments.
- **Disposition of finished work** (5/5): keep / re-verify / rework / discard, judged on the *new integrated baseline*;
  an earlier review approval is history, not approval; salvage useful tests; tag before reverting, never delete
  silently.
- **Plan wrong vs code drifted** (4/5, three made it their "one question"): only a wrong plan needs a re-plan.
- **Who classifies** (2/5, raised as the real missing component): rules, a small model or a reviewer; the cost of a
  wrong call; how it's explained to a non-coder.
- **Different reviewer for the re-plan** (2/5): the original planner may anchor on its own mistake.
- **Light plan-repair mode vs full Planitarium** (2/5).
- **Plan epoch** (1/5): calls still running against the old plan are stopped; clearly independent groups go on.
- **Limits** (5/5): about 2 integration re-plans per change, a new root cause each time, one re-plan at a time,
  re-plan only at group or task boundaries, reject a re-plan that lowers passing criteria; park stays the fallback.
- **Checkpoints without a problem** (2/5): a short plan health check after each group and after the Assembler.
- **Challenges to the hypothesis** (4/5): "after every plan" is redundant with the plan approval; the whole plan every
  time is too heavy and tires the owner; "structural" is too narrow; "working" ≠ "still valid"; keeping parts can be
  a sunk-cost trap.
- **Feed root causes to learning** (1/5): record why re-plans happened, for Sage.
- **Names to research**: rolling-wave planning and integrated change control (PMBOK), Shape Up, ADRs, evolutionary
  architecture and fitness functions, Mikado Method, branch by abstraction, contract testing / design by contract,
  change impact analysis and design structure matrices, regression test selection, ISO/IEC/IEEE 29148 traceability,
  plan repair / continual planning / MAPE-K, ReAct / Reflexion, LangGraph checkpoints.

## Dropped

- **Generic practice names** (CI/CD, trunk-based development, TDD, BDD, Definition of Done, technical debt, INVEST,
  pull requests, refactoring, Clean Architecture, SemVer, MoSCoW, RACI, PDCA, A3, 5 Whys): true but not about
  re-planning; the lanes would spend their budget on them.
- **Weak analogies**: OODA, Cynefin, Theory of Constraints, Conway's Law, Lehman's laws, CAP theorem, Toyota andon,
  SRE error budgets, Stage-Gate, FDD, Spiral model: too far from a per-change agent plan, or covered by rolling-wave
  planning.
- **Multi-agent coordination patterns** (blackboard architecture, Contract Net Protocol, sagas, event sourcing):
  coordination, not re-planning; the SQLite store is already the single source of truth.
- **Single-call reasoning methods** (chain-of-thought, Tree of Thoughts, Self-Refine, Plan-and-Solve, Toolformer,
  HuggingGPT, Constitutional AI, multi-agent debate): about how one call thinks, not about re-planning mid-execution.
- **Temporal durable execution**: SteerMe's own runner is already decided.
- **"Prefer cherry-pick/rebase over merge"**: the merge method is an open phase-4 question (Q12), not this topic.
- **ATAM, Strangler Fig, DDD**: heavy architecture-evaluation or legacy-migration methods, out of proportion for one
  change.
- **Specific citations the seat itself was unsure of or that look wrong** (e.g. Fenton & Selby as the change-impact
  reference; Koenig/Likhachev, which is robot path re-planning): the concepts stay, the citations go.
