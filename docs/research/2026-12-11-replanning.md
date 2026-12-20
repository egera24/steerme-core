# Re-planning mid-change: going back to the plan without losing finished work (2026-12-11)

Asked before continuing phase 3. Today SteerMe's planning is deep, but once coding starts the only answer to "the
plan doesn't fit reality" is **park**. The owner's hypothesis: *after every plan, and on every structural or
architectural issue, review the whole integration plan, but keep the parts that already work.* Scope (owner): the
plan for one change, the phase-4 stages, not our own roadmap.

How it was done:
1. A **brainstorming council** of five models widened the hypothesis
   ([brief](2026-12-11-replanning-lanes/council/brief.md), [what was kept and dropped](2026-12-11-replanning-lanes/council/summary.md)):
   Nemotron 3.5 Super (Kilo), Kimi K3.1 Pro (NVIDIA), Qwen 3.8 (Cloudflare), beam-contributor (OpenCode), and
   Mistral Large 4 (NVIDIA) in place of Ernie, which was unreachable on both its routes.
2. Five **research lanes** got the same neutral [brief](2026-12-11-replanning-lanes/brief.md) with the widened
   hypothesis as a claim to test:
   [Gemini Neon](2026-12-11-replanning-lanes/gemini-neon.md) (Gemini 4 Neon, high),
   [DeepSeek](2026-12-11-replanning-lanes/deepseek.md) (V4.1 Flash, high),
   [Codex](2026-12-11-replanning-lanes/codex.md) (GPT-6 Luna, high),
   [Hy4](2026-12-11-replanning-lanes/hy4.md) (Hy4 Flash, medium, through RouteMe) and
   [Sonnet](2026-12-11-replanning-lanes/sonnet.md) (Claude Sonnet 5.5, high). Opus was left out because it is the
   reviewer. The lane files are unchanged and may contain errors; this page says what was checked.

## What all five lanes say

- **The hypothesis holds in part.** "Keep what already works, don't start over" is well supported. "Review the
  whole integration plan after every plan and every structural issue" is not: it is too heavy for local problems,
  and "after every plan" repeats the plan approval you already give.
- **No standard or study re-reviews the whole plan after each problem.** Professional practice (Scrum, change
  control, Shape Up, ADRs) does the same five things: keep a fixed goal, assess the impact of a problem first, change
  only the affected part, escalate by how much is affected, and stop or reshape instead of extending without limit.
- **A re-plan is a delta against an approved plan version.** The old plan stays, marked superseded (the ADR rule),
  and the owner sees what changes and why, not a new plan.
- **Escalation by level.** All five end up with the council's ladder: L0 fix inside the task, L1 repair one group,
  L2 re-plan the integration (shared interfaces, several groups), L3 amend the Charter, L4 stop and re-charter. Only
  L2 is the owner's "review the whole integration plan". No lane found this ladder as an industry standard; it is a
  design choice that copies tiered change control (who may approve depends on the class).
- **The real missing piece is the classifier**, and it should be rules first: a failed contract test, the same
  failure twice, a task needing a file outside its group, a criterion with no feasible test, a design-level review
  finding. An AI from a different vendor handles the unclear cases. The original planner should not judge its own plan.
- **The classifier needs evidence that has to be planned in**: assumptions written down, explicit interfaces
  ("contracts") between task groups with contract tests, and links from criteria to tasks, files and tests. Disjoint
  files do not make groups independent.
- **Finished work gets a label after a re-plan**: keep / re-verify / rework / discard (salvaging its tests). "It was
  green before" is not proof on the new baseline, and an earlier Guardian approval becomes history.
- **Hard limits**: about 2 re-plans per change, a new root cause each time, re-plan only at task or group
  boundaries, never lower the bar to escape a loop; when a limit is hit, park with a short decision memo.
- **The owner decides value, scope and risk, never technical classification**: one screen in plain words, what
  broke, which criteria and groups are affected, what stays, 2–3 options with cost.

## Where they differ

| Question | Gemini Neon | DeepSeek | Codex | Hy4 | Sonnet |
|---|---|---|---|---|---|
| Verdict on hypothesis | Doesn't hold as stated | "Half right" | Holds only for cross-group issues | Repair first, escalate second | Partly |
| Recommended option | (e) contract-first + delta + ladder | (c) + (d) checkpoints + contract gates | (e) delta + checkpoint after each group | Bounded classified loop; no numbers | (c) + cheap (d) + contract-first |
| Checkpoint after each group, even when green | No: wastes tokens | Yes | Yes, light | — | Yes, automatic; owner only if something changed |
| Light one-model repair vs full Planitarium | Light for L1/L2-local, full for compound L2 and L3 | Same | Full only above a threshold | Repair before regeneration | Light; full for L2+ or Charter |
| Plan epoch (stop work running on the old plan) | Yes | Yes | Yes, only affected work | Yes, old plan kept as superseded | Yes |
| Numbers for caps | 2–3 re-plans | 2 | none | refuses to invent numbers | 2, marked as its own proposal |
| Worst misclassification | Both | Too high (owner fatigue) | Both | — | Too low (late surprise at the Assembler) |

## Claims checked

| Claim | Lane | Verdict |
|---|---|---|
| Repairs keep more of the plan than full re-planning; full re-planning did better on several simultaneous disruptions (Yuan et al. 2026) | Gemini | **Partly.** First half verbatim. Second half is one configuration ("LLM-Z3 with Gemini"), and the study is about **travel itineraries**, not code |
| "A subpar plan hurts performance even more than no plan at all", 21,120 SWE-agent runs (Liu et al. 2026) | Gemini | **Confirmed.** Reminders "mitigate plan violations"; "reduce drift" is the lane's wording |
| Plan governance "must be deterministic and tool-agnostic — not delegated to further LLM orchestration" (Madatha 2026) | Gemini | **Confirmed**, but single author and "developer outcomes remain future work" |
| Dynamic re-planning is "a distinct bottleneck unaddressed by model scaling or prompting" (ToolMaze 2026) | Sonnet | **Confirmed** |
| Fox et al. 2006: "plan repair strategy achieves more stability than replanning" | DeepSeek | **Confirmed**, for the authors' own repair method |
| CrewAI re-plans mid-run up to `max_replans` (default 3) and can "refine the remaining steps" | DeepSeek | **Confirmed** (depends on `reasoning_effort`; "low" doesn't re-plan) |
| CrewAI plans only before execution | Sonnet | **Wrong**: Sonnet read the agents page; the planning page shows re-planning during the run |
| Magentic-One re-plans with its outer loop when stalls reach `max_stalls` | Gemini | **Confirmed** in the source code |
| OpenHands stuck detector, on by default, can halt (4× same result, 3× same error, 6 ping-pong cycles) | Gemini, Sonnet | **Confirmed** |
| Users accept 93% of permission prompts; approval fatigue | Sonnet | **Confirmed** (Anthropic, vendor-reported) |
| Claude Code: after two failed corrections, reset instead of a third | Sonnet | **Confirmed** |
| GitHub can dismiss approvals as stale after new commits | Gemini | **Confirmed**, when that branch-protection option is switched on |

Not checked: the Scrum Guide and Shape Up quotes (all five lanes quote the same lines; low risk), ITIL change
classes, SEBoK, the PMI lexicon, MAST, Panickssery et al., Parasuraman & Manzey, Bercher et al., the 2026
change-framework paper, and every cap number (all lanes say their numbers are proposals, not findings). PMBOK,
ISO/IEC/IEEE 29148, design structure matrices and "walking skeleton" were behind paywalls or blocked in every lane.

## Options for SteerMe

| Option | Backed by | Owner time | When it fails |
|---|---|---|---|
| **(a) Park only** (today) | none as the answer | highest: you re-plan by hand without knowing what is salvageable | every structural surprise is a stall |
| **(b) Full review after every plan and structural issue** (hypothesis as stated) | none | high, and leads to rubber-stamping | repeats the plan approval; local defects trigger heavy work |
| **(c) Classified delta re-plan, full review only at L2+** | all five | low: one screen, only at L2+ | groups share undeclared interfaces, so the blast radius is wrong |
| **(d) Automatic check after each group** (contracts, assumptions, criteria) | DeepSeek, Codex, Sonnet; Gemini against | none unless something changed | becomes ritual if it reaches you when nothing changed |
| **(e) Contract-first planning** (interfaces + contract tests + assumptions in the plan) | Gemini, Sonnet, DeepSeek, Codex | none | contracts written wrong; extra cost on one-group changes |

## Reviewer's view (Claude Opus 5.5)

The lanes agree more than on any earlier topic, and the only Claude lane (Sonnet) adds nothing the others
contradict, apart from one wrong claim about CrewAI. I had not given an opinion on this topic before the research, so
there is no earlier recommendation of mine to retract. Two cautions on the evidence: the strongest empirical result on
repair vs re-planning is from travel planning, not code, so it supports the direction but not the numbers; and every
cap number in the lanes is a proposal. On this evidence I would take **(c) + (e) + a light (d)**: plan contracts and
assumptions from the start, classify by rules first, re-plan as a superseded-and-replaced delta, give finished groups a
keep / re-verify / rework / discard label, run a cheap automatic check after each group that reaches you only when
something changed, cap at 2 re-plans, and keep park as the fallback.

## Suggested changes to our plan (proposals; nothing is changed until you agree)

Update 2026-12-11: the owner agreed to add them as open questions:
[phase 4](../roadmap/phase-4-planitarium-to-assembler.md) questions 21–28, and
[phase 8](../roadmap/phase-8-parallel-and-sage.md) questions 4 and 8. They are not decided yet.

**Phase 3 (now): no build change needed.** The Charter already has fixed criterion IDs that are never renumbered,
assumptions `A-n`, a revision log and versioned statuses, so a later amendment can reuse it. One small addition worth
considering: the planner and Charter writer list assumptions they *depend on*, not only defaults they picked, so phase
4 can tell which work rests on which assumption.

**Phase 4 (Planitarium → Assembler): new *Discuss first* questions**
1. **Plan format** (extends Q1): add the plan's assumptions and an interface ("contract") list between task groups,
   each shared interface with a contract test. Skip for one-group changes.
2. **Escalation ladder** L0–L4 with fixed rule triggers, a different-vendor AI classifier that may only escalate,
   and you involved from L2.
3. **Re-plan as a delta**: `plan v2` supersedes `plan v1` (never edited); a light one-model repair for L1, the full
   Planitarium (with council when it exists) for L2+ and Charter changes; a different reviewer from the original
   planner.
4. **Finished groups after a re-plan**: keep / re-verify / rework / discard-with-salvage; a Guardian approval from an
   older plan version counts as history.
5. **Plan version in the store**: calls and commits carry the plan version, so work still running on an old plan can
   be stopped while unaffected groups continue (needed before parallel groups in phase 8).
6. **Limits**: at most 2 re-plans per change, a new root cause each time, only at task or group boundaries, never
   lower a criterion to get out; when hit, park with a one-page memo and offer re-charter.
7. **Check after each group**: rerun contract tests, check assumptions and criteria; reaches you only if it finds
   something.
8. **Assembler conflicts** (changes Q13): a conflict that is about meaning, not text, becomes an L2 trigger instead of
   a park.

**Phase 8 (Sage):** record each re-plan's root cause and whether it was "plan wrong" or "code drifted", and feed it
into later planning.

## How the lanes did

| Lane | Seconds | Tokens in / out | Evidence |
|---|---|---|---|
| Gemini Neon | 598 | 1,513,547 / 31,844 | Widest; found the 2026 papers; one result overstated (travel study) |
| DeepSeek | 400 | 208,526 / 21,086 | Clearest on standards; correct CrewAI detail |
| Codex | 210 | 1,918,062 / 8,784 | Most cautious; flags superseded ISO text |
| Hy4 | 169 | 297,006 / 15,890 | Strong on ADR immutability and git; refuses to invent numbers |
| Sonnet | 233 | 485,706 / 23,064 | Best on approval fatigue and classifier design; one wrong CrewAI claim |

## Sources checked by the reviewer

- [Yuan et al., Replan, Repair, or Edit?](https://arxiv.org/abs/2609.19654) — accessed 2026-12-11: "Successful hierarchical and local repairs made fewer edits and retained more accepted commitments than full replanning."
- [Liu et al., From Plan to Action](https://arxiv.org/abs/2604.12147) — accessed 2026-12-11: "A subpar plan hurts performance even more than no plan at all."
- [Madatha, A Deterministic Control Plane for LLM Coding Agents](https://arxiv.org/abs/2606.26924) — accessed 2026-12-11: "Governance of this layer must be deterministic and tool-agnostic"
- [Zhu et al., When Tools Fail (ToolMaze)](https://arxiv.org/abs/2606.05806) — accessed 2026-12-11: "dynamic replanning as a distinct bottleneck unaddressed by model scaling or prompting"
- [Fox et al., Plan stability: replanning versus plan repair](https://strathprints.strath.ac.uk/2776/) — accessed 2026-12-11: "our plan repair strategy achieves more stability than replanning"
- [CrewAI Planning](https://docs.crewai.com/concepts/planning) — accessed 2026-12-11: "`max_replans` `int` (default: 3)"
- [Magentic-One orchestrator source](https://raw.githubusercontent.com/microsoft/autogen/main/python/packages/autogen-agentchat/src/autogen_agentchat/teams/_group_chat/_magentic_one/_magentic_one_orchestrator.py) — accessed 2026-12-11: "Stall count exceeded, re-planning with the outer loop..."
- [OpenHands stuck detector](https://docs.openhands.dev/sdk/guides/agent-stuck-detector) — accessed 2026-12-11: "When enabled (which is the default), the stuck detector monitors the conversation."
- [Anthropic, Claude Code auto mode](https://www.anthropic.com/engineering/claude-code-auto-mode) — accessed 2026-12-11: "users accept 93% of them anyway"
- [Claude Code best practices](https://code.claude.com/docs/en/best-practices) — accessed 2026-12-11: "after two failed corrections run `/clear` and write a better prompt instead of a third"
- [GitHub branch protection rules](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/managing-a-branch-protection-rule) — accessed 2026-12-11: "approving reviews will be dismissed as stale if the merge base introduces new changes"
