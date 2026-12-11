# Does the Advisor proposal hold up? (2026-12-11)

Follow-up to the [orchestrator research](2026-12-11-orchestrator.md). The reviewer (Claude) had proposed one **Advisor**
persona with five jobs. Before it goes into the plan, the owner asked three lanes to check it for gaps, problems and
edge cases. All got the same [brief](2026-12-11-advisor-check-lanes/brief.md), which showed the proposal without saying
who made it or why:
[Gemini Neon](2026-12-11-advisor-check-lanes/gemini-neon.md) (Gemini 4 Neon, high),
[Codex](2026-12-11-advisor-check-lanes/codex.md) (GPT-6 Luna, high) and
[DeepSeek](2026-12-11-advisor-check-lanes/deepseek.md) (V4.1 Flash, high). The lane files are unchanged and may contain
errors; this page says what was checked.

**Updated the same day** after the owner's objections: see [What the owner's questions
changed](#what-the-owners-questions-changed). It corrects two points below and the reviewer's view.

## Verdicts

| | Gemini Neon | Codex | DeepSeek |
|---|---|---|---|
| **Whole proposal** | **Not acceptable as proposed** | Acceptable with changes | Acceptable with changes, "not as one persona" |
| J1 Going in circles | Not needed | Only as a warning on top of counters | Not needed as an AI call |
| J2 Unclear failures | With changes; the only AI call worth keeping | With changes; must be able to say "unknown" | Not as specified; OK if narrowed |
| J3 Worker's question | Not acceptable as specified | Worth supporting, but the Advisor isn't the authority | With changes; "the strongest job" |
| J4 Status in plain words | Not needed at first; fixed template | Template is the safer default | Template first, AI may rephrase |
| J5 Record of advice | Yes, but it's logging, not an AI job | Yes, as logging | Yes, as logging |
| Guardian drift check (decided) | Keep, plus a whole-change check | Keep, plus the assembled diff | Keep, only with a whole-change check added |

## What all three lanes say

- **The Advisor as one persona with all five jobs shouldn't be built as proposed.** Two of the five aren't AI jobs: J5
  is a log, and J4 works as a fixed text filled from recorded facts, which can't make things up.
- **"Code checks the suggestion" is weaker than it sounds.** Code can check that a suggestion is *allowed*, not that it's
  *right*.
- **Counters first for circles.** The 3-round limit already caps the waste. Same failing tests twice with no
  improvement, or an unchanged diff, catches most of it without AI.
- **A real quote can still be the wrong answer.** "Payments are out of scope" doesn't answer "may I add a retry
  button?". Half-answers must go to the owner.
- **Workers often guess instead of asking**, and nobody sees it. Answering questions well doesn't help if none are asked.
- **The Guardian sees one group, so it misses drift that builds up over several.** A check of the whole change is needed
  when the groups are merged.
- **Undefined and important:** model and vendor, the packet's contents, what happens when the AI is unsure or
  unavailable, the order when several triggers fire, and a crash in the middle of a call. The safe default is to stop
  and wait for the owner, and fixed rules and the Guardian outrank any advice.

## Where they differ

| Question | Gemini Neon | Codex | DeepSeek |
|---|---|---|---|
| A new persona? | No; reuse the reviewer for J2 | One narrow one could be tried | One model is fine, with three separate kinds of call |
| May an AI answer a worker's question? | No; stop for the owner. Look for unclear points before coding | Only if the quote *fully* answers it | Yes, for a fixed list of question types |
| How to get questions asked | Check for unclear points before plan approval | Worker must list its assumptions | Worker must list blocking questions before its first edit |
| Drift finding | Local: fix round. Plan or goal: ladder | Blocks; unclear boundary: ladder and owner | Local: fix round. Shared or scope: ladder |
| Whole-change check | Separate pass in the Assembler | Compare the assembled diff too | In the Assembler, plus a running list of scope changes |
| First version | No Advisor | Counters, questions, template, Guardian | No J1 or J2 until trial data |

## Edge cases we hadn't thought of

| Case | What goes wrong | Lanes' smallest fix |
|---|---|---|
| **The worker's guess is invisible** | The Guardian deliberately doesn't see handoff notes, so "I assumed X" reaches nobody | Assumptions become a separate list that the Guardian and the owner see |
| **An AI answer is invisible** | A wrong answer gets built, tests pass, you merge | Show question, quote and answer to the Guardian and at the merge |
| **The Advisor causes the stop** | Its call uses up the limit the builder needed | Builder goes first |
| **Stop in the middle of an edit** | Half-finished files are lost or edited twice | Save the work in progress, resume the same session |
| **A question counts as a failed round** | Two good questions use up the task's rounds | Count questions separately, at most 2 per task |
| **"New root cause" is only words** | The same problem renamed allows another re-plan | Compare failing tests and files, not labels |
| **One long group** | Eight tasks drift before the Guardian looks | Cap the group size, or check early when a file outside the plan is touched |
| **The Charter itself is wrong** | Everything passes against the wrong goal | Show "what this does / doesn't do" at the merge. A risk remains |
| **You're away for days** | Old advice, old plan version, expired login | Recheck before resuming; never reuse old advice |

## Claims checked

| Claim | Lane | Verdict |
|---|---|---|
| Claude Code headless can't ask a person through its question tool by default | Gemini, DeepSeek | **Confirmed.** The tool is offered only when something is connected to receive the question |
| Claude Code can pause on a question and resume later ("defer" hook) | Gemini, Codex | **Confirmed** in the docs; not tried by us |
| Claude Code and Codex can end with a fixed-format answer and resume the session | Gemini | **Confirmed.** So a "blocked, here is my question" result is possible in both. OpenCode's question tool needs an interactive client |
| Good coders aren't automatically good at asking (two 2026 benchmarks) | Gemini | **Confirmed** in the abstracts |
| A separate check for unclear points raised solved tasks to 69.4% | Gemini, DeepSeek | **Confirmed.** It supports a *separate* check, not hoping the busy builder stops |
| Best method names the guilty agent in 53.5% of failures, the step in 14.2% | Gemini, DeepSeek | **Confirmed**, for multi-agent logs; our 3-way question is easier, but it's still a warning for J2 |
| A strong AI judge accepted cycles of which 44% were regressions | Gemini | **Confirmed, but half the story.** The same study says the problem disappeared when success could be checked from the work itself, which our tests partly do |
| A study shows drift checks should be separate from bug review (ARCTIC) | Gemini | **Overstated.** It shows AI can detect drift well; it doesn't test separate against combined. It even supports the owner's Guardian decision |
| Only two vendors exist, so a fallback breaks the different-vendor rule | Gemini | **Not true for us.** The brief left this out: the backups are DeepSeek and Hy4, and the rule already covers fallbacks |
| J2 repeats something already planned | Gemini | **Correct.** Phase 4, question 22 already has an AI for unclear cases |

Not checked: OpenHands, Devin and Copilot details, the automation-bias review (page wouldn't load), the news-summary and
overconfidence papers. Every number in the lanes' "would change my verdict" lists is their own proposal.

## Options for SteerMe

| Option | Backed by | What it gives | Cost | When it fails |
|---|---|---|---|---|
| **1. The Advisor as proposed** | none | One place for all five jobs | Most calls, most rules to define | Wrong advice that looks valid; unclear order of triggers |
| **2. No Advisor**: counters, a question format, a fixed status text, a log, and the AI classifier already in question 22 | Gemini; Codex's starting point; DeepSeek's baseline | Same needs covered, almost no extra calls | More questions reach you | You can't judge a technical question; the status text feels dry |
| **3. Narrow helper**: answers worker questions from Charter or plan, and rephrases the status | DeepSeek | Fewer interruptions | One call per question or stop | Right quote, wrong answer |
| **4. Narrow diagnoser**: circles and unclear failures only | Codex would try it later | Judgement the counters miss | Calls on troubled runs | Weak evidence that AI diagnoses well |

Options 3 and 4 can be added to option 2 later; nothing needs to be rebuilt.

## Reviewer's view (Claude Opus 5.5)

The Advisor was my proposal, and it **didn't survive the check as I wrote it**. Three mistakes were mine: I listed J2 as
new although question 22 already covers it, I gave AI two jobs that plain code does better (J4, J5), and I assumed
workers would ask. The *needs* did survive: circles, questions, status and drift still have to be covered.

I'd take **option 2** now and reconsider 3 and 4 with trial data. One weak spot that no lane raised: if question 22's
classifier is the same persona as the Guardian, it would judge its own finding, so that case needs another model or
the owner.

## What the owner's questions changed

The owner didn't agree with dropping the Advisor and asked two things the brief and the lanes had missed.

**1. What if one round runs for hours?** The counters above only look *between* rounds, so they're blind during a call.
Checked in our code: the builder's call is stopped after 45 minutes (`personas/builder.yaml`), and the output is read
only after the call ends (`src/steerme/proc.py`). So the planned token cap can't fire during a call either. Three rounds
could burn over two hours per task with nobody looking. The brief didn't mention this, so no lane judged it. The fix is to
read the agent's stream **while it runs**; the runner can stop a call and resume its session with a message. How live
the token figures are differs per tool (Claude per turn, Codex only partly).

**2. Is it really shown that agents guess instead of asking?** Only partly; this page overstated it.
- 500,000 interactive Claude Code sessions: Claude *does* stop to ask, and more than twice as often on the hardest tasks.
  Anthropic adds that it "may not be stopping at the right moments".
- "Ask or Assume" (500 coding tasks with information removed): told to ask when unsure, Claude Sonnet 4.5 asked in 369
  of 500, so it stayed silent in about a quarter. Kimi K2.6 asked in only 167.
- In that setup 75% of Sonnet's questions came in the **middle or late** part of the work. A check before coding
  therefore can't replace a way to ask during it.
- The questions were answered by **another AI** that held the full description. On the tasks where questions were asked,
  about 66% were solved with answers and 44% without (two-agent setup). Limit: that AI knew the complete answer; ours
  would know only the Charter, the plan and earlier decisions.
- Headless Claude Code has no one to ask by default, so without a channel and a clear instruction it can only guess.

**Reviewer's view, revised:** the Advisor has a better case than this page gave it, for two jobs: judging a live alarm,
and answering a worker's question from documents the worker doesn't have in its packet. The status text and the log
stay plain code. The limits from the lanes still apply: "unsure" goes to the owner, the Advisor never decides, and its
answers are shown to the Guardian and at the merge. Not decided yet.

## Suggested changes to our plan (proposals; nothing is changed until the owner agrees)

These replace the Advisor suggestions on the orchestrator page.

**Phase 4, new questions**
1. **Circles, by code:** which counters stop a task early?
2. **Unclear points before coding:** a different model looks for gaps in the plan before the owner approves it.
3. **A worker's question:** a fixed "blocked" answer, work in progress saved, counted separately from failed rounds, and
   who answers (the owner only, or an AI when the Charter or plan fully answers it).
4. **The worker's assumptions:** a separate list, visible to the Guardian and at the merge.
5. **Drift in the whole change:** a check in the Assembler against the Charter's goal and scope, next to the Guardian's.
6. **What a drift finding triggers:** local gets a fix round; plan, scope or shared parts go to the ladder.

**Phase 4, notes on existing questions**
- Question 4: the group size cap also limits hidden drift.
- Question 22: allow "unknown" (goes to the owner); order is fixed rules, Guardian, then the AI; don't let the Guardian's
  model judge its own finding; log each suggestion and its outcome.
- Question 25: advice from an older plan version is never reused.
- Question 26: "new root cause" compares failing tests and files.

**Phase 6:** the status as a fixed text from recorded facts; AI rephrasing only if it proves too dry.

**Phase 8:** an AI that leads the coding part, decided with trial data.

## How the lanes did

| Lane | Seconds | Tokens in / out | Evidence |
|---|---|---|---|
| Gemini Neon | 505 | 814,618 / 28,163 | Most sources and the hardest verdict; overstated one study, quoted another by half |
| Codex | 127 | 342,607 / 5,936 | Most cautious; says openly what it couldn't confirm |
| DeepSeek | 315 | 122,399 / 29,634 | Best edge cases and fixes |

## Sources checked by the reviewer

- [Claude Code, run programmatically](https://code.claude.com/docs/en/headless) — accessed 2026-12-11: "Claude Code removes the tools that need an answer from a person"
- [Claude Code, hooks](https://code.claude.com/docs/en/hooks) — accessed 2026-12-11: "`AskUserQuestion` and `ExitPlanMode` require user interaction"
- [Codex, non-interactive mode](https://learn.chatgpt.com/docs/non-interactive-mode) — accessed 2026-12-11: "request a final response that conforms to a JSON Schema"
- [OpenCode, tools](https://opencode.ai/docs/tools) — accessed 2026-12-11: "A client must support the interactive form"
- [Park & Choi, When Do Agent Loops Mistake Stagnation for Progress?](https://arxiv.org/abs/2607.25152) — accessed 2026-12-11: "the same judge's mirage vanished to zero"
- [Zhang et al., Which Agent Causes Task Failures and When?](https://arxiv.org/abs/2505.00212) — accessed 2026-12-11: "53.5% accuracy in identifying failure-responsible agents"
- [Edwards & Schuster, Ask or Assume?](https://arxiv.org/abs/2603.26233) — accessed 2026-12-11: "decouples underspecification detection from code execution"
- [Same paper, full text](https://arxiv.org/html/2603.26233) — accessed 2026-12-11, Table 1 and Table 2 (question counts, timing, resolve rates)
- [Anthropic, Measuring AI agent autonomy in practice](https://www.anthropic.com/research/measuring-agent-autonomy) — accessed 2026-12-11: "Claude may not be stopping at the right moments"
- [Fang et al., ClarifyCodeBench](https://arxiv.org/abs/2607.00711) — accessed 2026-12-11: "does not inherently translate to effective requirement clarification"
- [Li et al., ClarEval](https://arxiv.org/abs/2603.00187) — accessed 2026-12-11: "they often lack the strategic communication skills"
- [Maddila et al., From Code Review to Code Critique (ARCTIC)](https://arxiv.org/abs/2607.29516) — accessed 2026-12-11: "drift detection reaches near-perfect ordinal agreement with human annotators"
