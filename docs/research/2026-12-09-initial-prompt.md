# Initial Prompt, Prompt Factory and prompt improvement (2026-12-09)

For phase 3: Initial Prompt (questions 1–3), Prompt Factory (6–8) and Charter (9). Four lanes got the same neutral
[brief](2026-12-09-initial-prompt-lanes/brief.md): [Codex](2026-12-09-initial-prompt-lanes/codex.md) (`gpt-6-luna`,
high), [DeepSeek](2026-12-09-initial-prompt-lanes/deepseek.md) (V4.1 Flash), [Hy4-Flash](2026-12-09-initial-prompt-lanes/hy4-flash.md)
and [Gemini Neon](2026-12-09-initial-prompt-lanes/gemini-neon.md) (Gemini 4 Neon, high; first run as a lane). Lane files
are unchanged and may contain errors; this page says what was checked.

## What all four lanes say

- **There is no single standard.** Bug templates, user and job stories, product requirement documents, design docs
  and RFCs, and ISO/IEC/IEEE 29148 (which replaced IEEE 830) each serve a different decision. They agree on four
  things: the problem before the solution, an explicit out-of-scope list, checkable success criteria, and (for bugs)
  what happened vs. what was expected.
- **Few required fields.** About 3–6 things the owner uniquely knows; the rest optional and filled by the AI stages.
  Allow "unknown". Never block on a field the owner can't know (technical size, files, stack traces).
- **A separate type for "I don't know yet".** The closest standard is the agile **spike**: a time-boxed look into a
  question. Its result is a decision or options, not code.
- **Owner gives:** goal or problem, who it's for, what happens now vs. what should happen, examples or screenshots,
  out of scope, urgency. **AI adds:** type check, size, risk, severity, affected files, constraints from the project's
  instructions, similar past changes, draft acceptance criteria with test levels. Inferred values are marked as such.
- **Small, chosen context beats a big dump.** Long prompts get less reliable well before the window is full
  ("context rot", "lost in the middle"). Pass a repo map with pointers, not whole files, and only the top 2–3 recalled
  notes.
- **Improving the prompts:** version the template, log its version with every call (already planned), and replay a
  fixed set of 15–30 past changes against each new version. With a few changes a month, live A/B tests can't show a
  difference. Promptfoo is every lane's first tool; DSPy/GEPA only later, on cheap stages (Triage, Charter), once
  enough cases exist.

## Spike in professional practice

Asked by the owner on 2026-12-10, from the lane reports (the quotes were opened by the lanes, not re-checked here).

- **What it is.** SAFe: spikes cover "exploration, architecture, infrastructure, research, design, and prototyping",
  to gain the knowledge needed to reduce the risk of a technical approach or understand a requirement better
  (Hy4-Flash). Mike Cohn: "a time-boxed research activity", used when uncertainty is too high to estimate (DeepSeek).
- **Its result is knowledge, not shipped code:** a decision, a comparison of options or a throwaway prototype. The
  real work is then filed as a normal story. All four lanes agree.
- **Typical fields:** the question, a time box, the options to compare, the decision it unblocks, and what to deliver
  (DeepSeek, Gemini Neon). SAFe has *technical* spikes ("can we, and how?") and *functional* ones ("how should users
  experience it?") (Gemini Neon).
- **It's mostly an engineering tool:** the team knows *what* is wanted but not *how*, or whether it's feasible. No
  major tracker has a standard "I don't know what I want" type (Codex).
- **For a requester who doesn't know what they want,** professionals use other things: the user story as a
  placeholder for a conversation (Atlassian, Scrum); *shaping* in Basecamp's Shape Up (a short pitch with the
  problem, the appetite, a rough solution, the traps and the exclusions); product discovery led by a product manager.

**For SteerMe** (owner, 2026-12-10): "not sure yet" stays for "I don't know *what*" and is shaped into a Charter. The
spike ("I know what, but not whether or how") becomes a separate node with research lanes, a whiteboard session with
the Devil's Advocate or an LLM council, optional prototypes, and a decision note. See
[phase 7](../roadmap/phase-7-optional-layers.md). The research rounds of phases 2 and 3 were spikes run by hand.

## Where they differ

| Question | Codex | DeepSeek | Hy4-Flash | Gemini Neon |
|---|---|---|---|---|
| Types | 6: bug, feature, maintenance, documentation, security, explore (+ RFC depth for big ones) | 6: bug, feature, refactor, performance, maintenance (subtype), spike | 5: bug, feature, change, spike, chore | 4: bug, feature, change, explore |
| Owner's required fields | need, outcome, impact, constraints, evidence | about 6 | 5–8 structured + one free text | 3–5 |
| Prompt order | instructions and context first, task + criteria + output format last | short task + criteria on top, long context in the middle, criteria repeated at the end | rules, context, owner's request last | short summary on top, context in the middle, task last |
| Markup | Markdown headings + delimiters | Markdown skeleton, XML only around documents and examples | XML-delimited sections | XML outside, Markdown inside |

All four map onto today's four types if two are added or widened: a **maintenance/change** type (refactor,
dependencies, docs, small tweaks; key field: "what must keep working") and, per Codex, a private route for
**security** reports.

## Checked against the pages (2026-12-09)

- Anthropic's guide: long material at the top and the question at the end, "up to 30 percent" better in its own tests
  on long, multi-document input; 3–5 examples; XML tags. Confirmed.
- Google's Gemini guide: context first and the instructions "at the very end", but written for **Gemini 3** only;
  "always include few-shot examples". Confirmed.
- OpenAI's GPT-4.1 guide: instructions at both the start and the end of long context, and if only once, above it;
  JSON did "particularly poorly" for many documents; three short agent reminders raised its **internal** SWE-bench
  Verified score "by close to 20%". Confirmed.
- So the vendors really disagree on order. The pattern that satisfies all three: a short task summary on top, the
  context in the middle, the full task, criteria and output format at the end.
- *Writing Bug Reports for Software Repair Agents* (Bruno et al., USI/Sannio, arXiv 2607.09553, v2 10 Nov 2026):
  exists. Of 500 SWE-bench Verified issues, 441 are bugs, 41 features, 18 refactors. A suggested fix (code or words)
  had "the strongest positive associations" with success; leaving out behaviour context such as reproduction steps
  "does not significantly reduce agent effectiveness" when other cues remain; spans with no useful content "mostly
  consist of template text". The "longer issues do worse" result appears only in an extracted summary, not checked.
  **For SteerMe:** pass only the filled-in fields to the agents, never the empty template headings.
- GEPA: MIT, ~7.8k stars, "Works with as few as 3 examples", 100–500 evaluations. Confirmed.
- Promptfoo: MIT, ~28k stars, "now part of OpenAI" and still open source, runs fully on the PC. Confirmed.
- DSPy: MIT, ~39.5k stars. PromptWizard: MIT. Confirmed.
- Opik: **Apache-2.0**, not MIT as one lane said; its optimizer types (MetaPrompt, GEPA) weren't found on the page.

## Not checked

- Codex: OpenAI's Evals API and dashboard optimizer shut down on 30 November 2026, with migration advice pointing to
  Promptfoo.
- The bug-report study figures in the lanes (Bettenburg 2008 "~82%", Chaparro 2017 percentages, the GIRT-Model
  resolution times 381 → 103 days, Soltani 2020 percentages).
- The `AGENTS.md`/`CLAUDE.md` studies in the Gemini lane ("20%+ more cost").

## How the four lanes did

| Lane | Seconds | Tokens in / out | Notes |
|---|---|---|---|
| Codex | 175 | 112k / 8k | First try failed at once: Codex refuses to start outside a git repository. Fine in the pipeline (always a worktree). Most careful about what it couldn't confirm. |
| DeepSeek | 292 | 242k / 32k | Most complete; every claim checked here held. |
| Hy4-Flash | 258 | 427k / 24k | Wrote that the question wording "was not preserved" and renumbered the questions; content is sound but thinner. |
| Gemini Neon | 325 | 86k / 19k | Its tool gave only search summaries, no page opens, so it has no quotes. Broadest tool table; one wrong licence. Weakest evidence. |

Antigravity isn't allowed read-only work, so Gemini Neon ran in an empty throwaway folder with commands and
connected services denied; it left no files.
