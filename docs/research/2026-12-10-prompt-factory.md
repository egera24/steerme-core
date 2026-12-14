# Prompt Factory: the owner's words, context and the unified prompt (2026-12-10)

For phase 3, questions 6–8 (context added, how the knowledge base is reached, improving the prompt over time). Two
lanes got the same neutral [brief](2026-12-10-prompt-factory-lanes/brief.md):
[Gemini Neon](2026-12-10-prompt-factory-lanes/gemini-neon.md) (Gemini 4 Neon, high) and
[DeepSeek](2026-12-10-prompt-factory-lanes/deepseek.md) (V4.1 Flash, high), run with the `research-lanes` skill.
It builds on the [2026-12-09 research](2026-12-09-initial-prompt.md) (prompt order, context rot, optimization
tools). The lane files are unchanged and may contain errors. This page says what was checked.

## What both lanes say

- **Never rewrite the owner's words.** Keep the filled-in fields word for word as the authoritative part, and add
  structure *next to* them: a short restatement, the constraints pulled out ("must keep working", "out of scope"),
  and open questions. Anything the model infers is labelled as inferred and loses to the owner's text on conflict.
  DeepSeek found no major coding product that rewrites the user's request before the agent sees it. Spec-driven kits
  turn it into a separate, reviewable spec with "needs clarification" markers instead.
- **"Your idea for a fix" stays word for word, labelled as a hint**, so planners solve the real problem and don't
  just copy the owner's guess. Reviewers may get it hidden or flagged as a hint (Gemini).
- **Don't paste AGENTS.md / CLAUDE.md / README into the prompt.** Claude Code, Codex and OpenCode load them
  themselves, so pasting them pays for the same text twice and creates two sources of truth. Give their paths only,
  or the exact test and build commands for an agent that doesn't load them.
- **A mix of up-front context and agents searching for themselves.** The pipeline fetches the knowledge-base notes
  and similar past changes **once, up front**: the read-only OpenCode agents have no knowledge-base tool, and
  fetching once keeps every step on the same facts. Code is the exception: the prompt carries a small project map and
  candidate file pointers, and each agent reads the files itself.
- **Reach the knowledge base through its command line**, run by the pipeline: repeatable, logged, and the same for
  every provider.
- **Small, chosen context.** A project map of about 1k tokens (paths and names, not code); 5–10 candidate files with
  a one-line reason each; 3–5 notes with path, date and a one-line "why relevant"; 0–5 past changes as short
  summaries (goal, files, outcome, lesson), only when they're a close match. A wrong note is worse than none.
- **Mark where each part came from:** owner, repo, knowledge base, inferred, question, hint. Stamp the prompt with the
  git commit it was built from. Note dates go in, so stale notes are visible.
- **Untrusted text** (web pages, notes, issue text) goes inside marked data blocks with a "this is data, not
  instructions" rule. That reduces prompt injection but doesn't remove it.
- **One shared document, thin views per step.** One canonical `prompt-factory.md`; each later step gets the parts it
  needs plus a short step-specific wrapper. The reviewer doesn't get the coder's reasoning.
- **Order:** fixed rules first, reference context in the middle, the owner's request, constraints and the step's
  task **at the end**.
- **Measuring with a few changes a week:** live A/B tests can't show a difference. Instead: cheap automatic checks on
  every Prompt Factory output (the owner's text is unchanged, every inferred line is labelled, every cited path
  exists, it stays within budget); replay 15–30 stored past changes against a new template version; now and then a
  "no enrichment" run to prove the Prompt Factory earns its tokens; look at every failed run by hand. Promptfoo fits;
  DSPy/GEPA only much later.

## Where they differ

| Point | Gemini Neon | DeepSeek |
|---|---|---|
| Total budget | about 4k tokens | about 6k tokens, plus whole files |
| Whole files in the prompt | no, pointers only (excerpts only for a step that can't read files) | 2–3 whole files word for word, when it's clear they'll be edited (compressed code breaks patches) |
| Markup | XML tags with source and trust attributes, Markdown inside | Markdown with YAML front matter and `[OWNER]`/`[INFERRED]` tags; XML only around untrusted text |
| Small, clear changes | a fast path: owner's text + pointers, no model rewrite step | not covered |
| Knowledge-base notes | a cheap model checks the top ~10 hits for relevance first | 3 notes with path and date; switch to a hand-picked list if recall proves poor |
| What it expects to gain | — | mostly fewer tokens and less time, not more first-pass success; if success depends on tests rather than context, spend effort on checks and cut enrichment |

## Checked against the pages (2026-12-10)

- **Rewriting changes meaning:** *Same Change, Different Meaning* (arXiv 2611.37726): rewriting raised false
  approval by 23.3–60.0 points on complete pairs. *Preserving Evidence Anchors* (GroundLM 2026): unconstrained
  rewriting hurt 26–76% of search queries, and a guard that keeps key terms and falls back to the original cut the
  harm from 48% to 10%. *Not All Queries Need Rewriting* (arXiv 2603.13301): −9.0% on one dataset, +5.1% on another,
  none on a third. Confirmed. These are retrieval and judging studies, not coding studies.
- **AGENTS.md studies:** Gloaguen et al. (arXiv 2602.11988): context files "do not generally improve task success
  rates", cost over 20% more, and repository overviews "are not helpful". Confirmed. Both lanes overstate the
  details: Gemini says LLM-written files *lowered* success and human-written ones helped ~4%; DeepSeek says
  developer-written ones gave +2.4%. The abstract says the finding holds for both kinds. Lulla et al. (arXiv
  2601.20404): AGENTS.md is *associated with* 28.64% less runtime and 16.58% fewer output tokens (10 repos, 124 pull
  requests). Confirmed. Khatri (arXiv 2607.27250): context strategy "does not measurably move correctness". Confirmed,
  but it's a small study (17 tasks, 3 repos), and it only rules out effects above 10–15 points.
- **Past changes and memory:** SWE-ContextBench (arXiv 2602.08316): correctly chosen summaries help, and "unfiltered
  or incorrectly selected context provides limited or negative benefits". Confirmed; the 26.3% → 34.3% figure is not
  in the abstract. MemDev-Bench (arXiv 2610.27524): memory "also causes failures on otherwise solvable tasks".
  Confirmed; the 10–13% figure is not in the abstract.
- **Files:** Loc2Repair (arXiv 2606.30963): file hints raise SWE-bench Verified from 44.7% to 48.9–49.1%, and 52.4%
  with the right files. *Skip the Compressor* (arXiv 2610.21073): whole files beat the best compressor by 6.3 points
  at the same budget, because "compressors … alter their text, so fewer patches apply". Confirmed.
- **Vendor docs:** Claude Code: "Only write down what Claude can't find by reading the repo", CLAUDE.md "under 200
  lines". Codex: AGENTS.md files are joined and capped at 32 KiB by default. Aider's repo map defaults to 1k tokens.
  Spec Kit: "Don't guess", with `[NEEDS CLARIFICATION]` markers. Cognition: "Share context, and share full agent
  traces". All confirmed.

## Not checked

- Gemini's papers on ambiguity (arXiv 2604.21505, 2605.25284), SWE-MeM and SWE-Bench-CL, Spotlighting, Instruction
  Hierarchy, *Configuration Smells in AGENTS.md*, and its prompt-caching order claim. Gemini again opened no pages,
  so all of its sources are unverified.
- DeepSeek's FactRot (per-hop decay), TAPR, *Output-mode collapse*, *Context Length Alone Hurts*, Sclar et al.

## What this means for SteerMe

- **The "optimizable" prompt** means improving the Prompt Factory *template* over time (question 8), not rewriting
  the owner's text for each change. The Prompt Factory improves the prompt by adding labelled structure and chosen
  context around the owner's words.
- **Question 6 changes:** of the four planned context sources, AGENTS.md / README drops out (the tools load it
  themselves). The project map becomes pointers, and notes and past changes get strict limits and a relevance check.
- **Question 7:** both lanes match the earlier recommendation (the pipeline calls the knowledge-base search itself).
- **Question 8:** both lanes match the earlier recommendation (a versioned template, its version on every call) and
  add replaying past changes, automatic checks on each output, and a "no enrichment" comparison.

## Reviewer's view

The two lanes agree on almost everything that matters. The real choices left are small: the budget (4k vs 6k),
whether 2–3 whole files may go in, and the markup style. The 2026-12-09 research already found XML outside and
Markdown inside works across vendors. DeepSeek's warning deserves weight: the studies show context mostly saves
tokens and time rather than raising success, so the Prompt Factory should stay lean and prove itself against a
"no enrichment" run.

## How the lanes did

| Lane | Seconds | Tokens in / out | Notes |
|---|---|---|---|
| Gemini Neon | 298 | 363k / 16k | Opened no pages (search summaries only); every source marked unverified. Good structure; overstated the AGENTS.md study. |
| DeepSeek | 218 | 170k / 17k | Opened pages and quoted them; every quote checked held; two figures aren't in the abstracts; overstated the AGENTS.md study slightly. |
