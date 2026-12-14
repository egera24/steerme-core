# Does SteerMe need an orchestrator AI agent? (2026-12-11)

The owner's hypothesis: *an orchestrator LLM agent is needed*, with its role still unclear. Today the plan has
ordinary code choosing the next step (the runner) and AI calls that each do one job.

Four lanes got the same neutral [brief](2026-12-11-orchestrator-lanes/brief.md), with the hypothesis as a claim to
test and without the reviewer's earlier opinion:
[Gemini Neon](2026-12-11-orchestrator-lanes/gemini-neon.md) (Gemini 4 Neon, high),
[DeepSeek](2026-12-11-orchestrator-lanes/deepseek.md) (V4.1 Flash, high),
[Codex](2026-12-11-orchestrator-lanes/codex.md) (GPT-6 Luna, high) and
[Hy4](2026-12-11-orchestrator-lanes/hy4.md) (Hy4 Flash, medium, through RouteMe). No Claude lane, because Claude is the
reviewer. The lane files are unchanged and may contain errors; this page says what was checked.

"Orchestrator" means three different things in the sources: an **AI that decides at run time** what happens next, a
**workflow engine** (code with fixed rules), or **one AI call that answers one question**. The hypothesis is about the
first.

## What all four lanes say

- **The hypothesis is partly right** (Gemini words it harder: "mostly wrong for v1; partly right only as a narrow,
  exception-triggered advisor").
- **Not as the boss of the pipeline.** When the steps are known in advance, the vendors' guidance is to let code
  choose the next step. An AI orchestrator is for work whose path can't be known beforehand.
- **Yes for judgement that rules can't make.** The lanes name the same gaps in our design: splitting the plan,
  telling a local failure from a plan failure, noticing a run going in circles or drifting from the Charter, a
  worker's question in the middle of its work, and explaining the state to the owner.
- **No formal standard asks for an orchestrator.** NIST, ISO/IEC 42001 and OWASP ask for oversight, least privilege,
  logging and a way to overrule.
- **Real coding tools mix both.** The AI decides the content and the next local action; code holds permissions,
  isolation, limits and merge rules.
- **If one is used:** a fresh call for each decision, not one long session; a small packet of facts; an answer picked
  from a fixed list, which code checks; worker output treated as untrusted; every proposal logged.
- **It must never** approve, merge, skip or pass a check, change the Charter's criteria, or raise its own limits.

## Which role belongs to whom

| Role | Lanes' answer | In our plan today |
|---|---|---|
| Size the change, pick the stages | One AI call | Triage (phase 3) |
| Split the plan into groups, sequential or parallel | AI proposes, code checks (Hy4: code from the approved plan, AI for unforeseen cases) | Phase 4, questions 3–4, open |
| Choose the model for a job | Code (a fixed table); AI may suggest | Personas; Triage may suggest cheaper ones |
| Local, plan-level or goal-level failure | AI proposes, code applies limits, owner decides goal-level | Phase 4, question 22, open |
| **Notice circles and drift** | Code counts facts; AI judges meaning | Retry caps only; **no drift check** |
| **Answer a worker's question mid-task** | From the approved documents if the answer is there, otherwise the owner. Codex and Hy4 prefer the owner | **Not planned** |
| Carry knowledge between tasks | Code picks the files; AI writes short notes | Handoff note, previous task only (phase 4, questions 5 and 8) |
| Judge quality | Tests first, then a separate reviewer; never the orchestrator | Guardian, Assembler |
| **Explain the state in plain words** | AI that only reads the recorded facts | Partly: PR summary, re-plan screen; **nothing general** |
| Budget, retries, rate limits | Code only | Runner |
| Approve and merge | Owner only | Owner only |

## Where they differ

| Question | Gemini Neon | DeepSeek | Codex | Hy4 |
|---|---|---|---|---|
| First thing to add | Single AI calls that fire only on trouble | A read-only watcher that explains | An AI that proposes the next step | A watcher that explains and warns |
| When | In v1 | After the pipeline runs end to end | When recorded runs show a recurring need | When ≥20% of parks have an unclear cause |
| Then | Orchestrator for coding only, once groups run in parallel | Step proposer, if rules fail | Orchestrator for coding only, if the proposer proves itself | Step proposer, then coding only |
| Worker questions | AI from Charter/plan, else owner | Fixed answer book, else park | Owner, or an AI limited to approved documents | Owner |
| AI runs the whole pipeline | No | No | No | No |

## Claims checked

| Claim | Lane | Verdict |
|---|---|---|
| On coding tasks (SWE-bench Verified) every multi-agent setup did worse, −2% to −15% (Kim et al.) | Gemini, rated "Strength: High" | **The number is right, the strength is overstated.** Only 20 tasks, with wide overlapping ranges. Example: GPT-5 alone 65% [45–85], with a central orchestrator 60% [40–80]. Three weak models got *better* with one |
| That study has no coding benchmark | Codex, Hy4 | **Outdated.** True for the January version (180 setups); the April version has 260 setups and includes coding |
| A central orchestrator contains errors to 4.4×, against 17.2× for independent agents | Hy4, Gemini, DeepSeek | **Confirmed**, but a single agent is 1.0×, and the paper's own model finds no significant link to performance (p = 0.658) |
| Coding teams led by an AI beat a solo agent at 3–7× the cost; planning is the best thing to delegate (Samway et al. 2026) | DeepSeek | **Confirmed** (ProgramBench). Evidence *for* an AI lead on large tasks |
| Teams cost 1.8–5.1×, one significant gain (Vals AI 2026) | DeepSeek | **Confirmed**, but out of four comparisons, not eight |
| Magentic-One's orchestrator design was shown to matter | Gemini | **Confirmed**: without its plan and progress ledgers, performance drops 31%. General tasks, not code, and compared with a simpler AI router, not with code |
| Cursor: planner, worker and judge agents worked; a separate integrator was a bottleneck | Gemini | **Confirmed.** Hundreds of agents over weeks, a far bigger scale than ours |
| Anthropic's C compiler project: "I don't use an orchestration agent" | Gemini | **Confirmed** |
| Cognition argues against multi-agent systems | Gemini, DeepSeek, Hy4 | **Outdated.** The 2026 follow-up (found by Codex) says a manager agent is live in Devin, with writes kept "single-threaded" |
| Azure: avoid the manager-agent pattern when the path is "deterministic" | Gemini, DeepSeek | **Confirmed** |
| Claude Code agent teams are experimental and don't start in headless mode | DeepSeek | **Confirmed**; SteerMe runs Claude Code headless |
| ChatDev improved by 9.4% and 15.6% from better workflow and checking (MAST) | Gemini, Hy4 | **Confirmed** |

Not checked: the Agentless figures, OWASP, NIST and ISO wording, AWS, CrewAI and LangChain details, the Kiro, OpenHands
and Copilot rows, AsynCodeBench and SPOQ. Every trigger number in the lanes (20%, 25%, 90% …) is the lane's own proposal,
not a finding.

**The gap in the evidence:** no lane found a study that compares an AI orchestrator with coded control *over the same
coding stages*. The studies compare teams with single agents, which is a different question. So nothing here proves the
hypothesis wrong, and nothing proves it right.

## Options for SteerMe

| Option | Backed by | What it gives | Cost | When it fails |
|---|---|---|---|---|
| **A. No orchestrator**: code plus single AI calls (today's plan) | Gemini as the base; the others keep the code core | Predictable, cheapest, easy to audit | Lowest; more parks for you | Surprises that no rule or planned call covers |
| **B. AI runs the whole pipeline** | none | Most flexible, one "mind" over everything | Highest | Skipped checks, loops, opaque to a non-coder |
| **C. AI orchestrator for the coding part only** | All four as a possible later step | Adapts tasks while coding; useful with parallel groups | High tokens and build effort | Little gain while groups run one after another; overlaps with Decomposer and Assembler |
| **D. AI proposes the next step from a fixed list, code checks it** | Codex first; DeepSeek and Hy4 second | Judgement without power | One call per decision | List too narrow (noise) or too loose |
| **E. Watcher**: reads, warns, explains, no power | DeepSeek and Hy4 first | Plain-language view, early warning of drift | Low | Can't fix anything; too many warnings |
| **F. On-call advisor**: D, only on trouble (retries used up, a worker's question, a stall) | Gemini | Judgement where it's needed, free on healthy runs | 1–3 calls on troubled runs | Trouble that no trigger notices |

## Reviewer's view (Claude Opus 5.5)

Before this research I told the owner to keep the plan as it is (option A) and add a step-proposing AI only if the trial
shows the rules get stuck. The lanes support the first half: code stays in charge. They **correct the second half**. I
presented the orchestrator's decisions as already shared out, but three jobs had no real owner: noticing drift,
answering a worker's question, and explaining the state in plain words. The owner's feeling that something is missing
was right.

I would take **A + E + F**: code stays the boss, and one **advisor role** gets those three jobs plus the unclear cases
in the failure ladder. It's a persona called fresh each time, not a running agent. Whether to call it "the
orchestrator" is a naming choice; it advises and never commands. I'd reconsider C when groups run in parallel (phase 8).
My confidence is moderate, because the direct comparison doesn't exist. Our own trial data would be better evidence than
any study here, so each proposal and what happened next should be recorded from the start.

## Suggested changes to our plan (proposals; nothing is changed until the owner agrees)

Phase 3 needs no change. New *Discuss first* questions:

1. **Phase 4, advisor role:** one persona for the unclear cases of question 22, called only on trouble, answering from a
   fixed list that code checks.
2. **Phase 4, worker questions:** how a coder asks; the advisor answers only by quoting the Charter or plan, otherwise
   the change waits for the owner.
3. **Phase 4, drift check:** before the last Forge round, is this going in circles or away from the Charter?
4. **Phase 4, record of advice:** proposal, what code did with it, what happened next.
5. **Phase 6, plain-words status:** "where are we, why did it stop, what do you need from me", written only from
   recorded facts. Possibly a small command earlier, in phase 4.
6. **Phase 8, orchestrator for the coding part:** decide with trial data whether parallel groups need option C.

## How the lanes did

| Lane | Seconds | Tokens in / out | Evidence |
|---|---|---|---|
| Gemini Neon | 548 | 1,389,933 / 32,599 | Widest and most detailed; overstated the coding result |
| DeepSeek | 204 | 204,416 / 18,913 | Found the two best coding-team studies |
| Codex | 242 | 1,986,025 / 10,510 | Most cautious; only lane with Cognition's newer position; older version of the scaling study |
| Hy4 | 280 | 156,753 / 9,326 | Good counter-evidence section; several systems left unverified |

## Sources checked by the reviewer

- [Kim et al., Towards a Science of Scaling Agent Systems, v3](https://arxiv.org/html/2512.08296) — accessed 2026-12-11: "SWE-bench Verified (20 instances, deterministic shuffle with seed 42 from 500)"
- [Google Research blog on the same study](https://research.google/blog/towards-a-science-of-scaling-agent-systems-when-and-why-agent-systems-work/) — accessed 2026-12-11: "a controlled evaluation of 180 agent configurations"
- [Samway et al., Teams of Coding Agents](https://arxiv.org/abs/2610.17471) — accessed 2026-12-11: "teams outperform solo agents but cost three to seven times as much"
- [Vals AI, Do Agent Teams Pay Off?](https://www.vals.ai/blogs/multi-agent-vibe-code-bench) — accessed 2026-12-11: "only one difference in score was statistically significant"
- [Fourney et al., Magentic-One](https://arxiv.org/html/2411.04468) — accessed 2026-12-11: "without the full ledgers, performance drops by 31%"
- [Cemri et al., MAST](https://arxiv.org/html/2503.13657) — accessed 2026-12-11: "a +15.6% improvement in task success on ProgramDev"
- [Cursor, Scaling long-running autonomous coding](https://cursor.com/blog/scaling-agents) — accessed 2026-12-11: "it created more bottlenecks than it solved"
- [Cognition, Multi-agents working](https://cognition.com/blog/multi-agents-working) — accessed 2026-12-11: "multi-agent systems work best today when writes stay single-threaded"
- [Anthropic, Building a C compiler](https://www.anthropic.com/engineering/building-c-compiler) — accessed 2026-12-11: "I don't use an orchestration agent."
- [Anthropic, Building effective agents](https://www.anthropic.com/engineering/building-effective-agents) — accessed 2026-12-11: "adding complexity only when it demonstrably improves outcomes"
- [Azure, AI agent orchestration patterns](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) — accessed 2026-12-11: "Use the lowest level of complexity that reliably meets your requirements."
- [Claude Code, agent teams](https://code.claude.com/docs/en/agent-teams) — accessed 2026-12-11: "Agent teams are experimental and disabled by default."
