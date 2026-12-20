# Turning an owner's request into an agent-ready prompt: evidence and a design for the Prompt Factory

## 1. What the field actually does

**Agreements across products and frameworks**

1. **Structure, don't paraphrase, the request.** OpenAI's Codex prompting guide asks for *Goal, Context, Output, Boundaries* and says "Use only the parts that help" ([Codex prompting](https://developers.openai.com/codex/prompting)). GitHub Copilot's cloud agent wants "A clear description of the problem… Complete acceptance criteria… Directions about which files need to be changed" ([Copilot best practices](https://docs.github.com/en/copilot/how-tos/agents/copilot-coding-agent/best-practices-for-using-copilot-to-work-on-tasks)). Kiro's bugfix spec asks for reproduction steps, current behavior, expected behavior, and "Constraints – Any code or behavior that must not change" ([Kiro best practices](https://kiro.dev/docs/specs/best-practices/)). Your INITIAL PROMPT fields are essentially this consensus.
2. **Instructions files stay short and non-duplicative.** Claude Code: "Only write down what Claude can't find by reading the repo", and every line "takes a little of Claude's attention on every task"; the memory guide recommends staying under 200 lines ([Claude Code best practices](https://www.anthropic.com/engineering/claude-code-best-practices)). Codex concatenates AGENTS.md files and stops at "32 KiB by default" ([Codex AGENTS.md](https://developers.openai.com/codex/guides/agents-md)). Cursor advises "Keep rules under 500 lines" and "Reference files instead of copying their contents" ([Cursor rules](https://cursor.com/docs/context/rules)).
3. **Progressive disclosure.** OpenHands puts only `name` and `description` of a skill in context and loads the body on demand, which "keeps the initial prompt smaller than loading every skill in full" ([OpenHands skills](https://docs.all-hands.dev/usage/prompting/microagents-overview)). Claude Code skills work the same way. Anthropic generalises this to "just in time" retrieval with lightweight identifiers ([context engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)).
4. **Preserve uncertainty instead of guessing.** Spec Kit's templates mandate `[NEEDS CLARIFICATION]` markers and say "Don't guess: If the prompt doesn't specify something, mark it", while keeping the spec at "WHAT users need and WHY / Avoid HOW to implement" ([Spec Kit](https://github.com/github/spec-kit/blob/main/spec-driven.md)).
5. **Ask when ambiguous.** ClarifyGPT detects ambiguity, asks targeted questions, and lifts GPT-4 Pass@1 "from 70.96% to 80.80%" on MBPP-sanitized ([ClarifyGPT](https://arxiv.org/abs/2310.10996)). Claude Code documents an "interview me until you could write the spec" pattern. Kiro ships an "Analyze Requirements" pass that "catches logical inconsistencies, ambiguities, conflicting constraints, and gaps".

**Differences**

- **Who owns retrieval.** Aider always ships a repo map built from a graph ranking, with "`--map-tokens` … defaults to 1k tokens" ([Aider repo map](https://aider.chat/docs/repomap.html)). Claude Code instead ships CLAUDE.md up front and lets the agent use glob/grep; Copilot relies on its own semantic code search. So the split is *pre-computed map* vs *agentic search*.
- **How much pre-writing is desirable.** Anthropic now argues that current models need less prescription: "think step by step" is "ordinary prompt text" and effort level is the real control. Spec-driven kits go the other way, generating requirements/design/tasks artifacts before code.
- **Nobody inserts a rewriting model between user and agent.** I found no major product that paraphrases the user's request before the agent sees it. They add instructions, structure and context; the request stays as typed. Spec Kit's `/speckit.specify` transforms a description into a spec, but as an explicit, reviewable artifact with clarification markers. **UNVERIFIED:** any internal pre-processing inside Devin or Cursor's hosted agents; not documented.
- **Devin/Cognition's principle** is about sharing, not rewriting: "Share context, and share full agent traces, not just individual messages", because "Actions carry implicit decisions" ([Cognition](https://cognition.ai/blog/dont-build-multi-agents)).

## 2. The owner's words: verbatim, paraphrase, or both?

**Both — verbatim as canonical, plus additive structure.** The evidence against free rewriting is stronger than the evidence for it.

Against:
- Rewriting shifts commitments even when meaning looks preserved: on paired passages, "rewriting increased false approval by 23.3–60.0 percentage points" for semantic edits ([Same Change, Different Meaning](https://doi.org/10.48550/arxiv.2611.37726)).
- Rewriting decays facts progressively: "per-hop decay (OR=0.743 per additional hop)" across rewrite chains up to depth 12 ([FactRot](https://doi.org/10.18653/2026.emnlp-main.2472)).
- In retrieval, unconstrained rewriting drops rare terms, entities and numbers and "degrades nDCG@10 … for 26-76% of queries"; a guard that verifies anchors and "falls back to the original query when verification fails" cuts harm from 48% to 10% ([Preserving Evidence Anchors](https://doi.org/10.18653/2026.groundlm-1.62)). This is the closest analogue to a factory rewriting a bug report: the anchors are file names, error strings, version numbers.
- Rewriting helps only when vocabulary is misaligned: −9.0% on FiQA, +5.1% on TREC-COVID, no effect on SciFact ([Not All Queries Need Rewriting](https://arxiv.org/abs/2603.13301)).
- Even "content-preserving" variants change behaviour: ~78% of closed-form answers "drift away from the answer space" under paraphrase ([Output-mode collapse](https://arxiv.org/abs/2605.04665)).
- Invented requirements make work harder: unnecessary requirements in context files increase steps and cost, and repository overviews "are not helpful" ([AGENTS.md study](https://arxiv.org/abs/2602.11988)).

For:
- A *trained* rewriter improves downstream accuracy on QA/summarisation/arithmetic, and its reward explicitly penalises "completely changing the meaning of the initial instruction" ([TAPR](https://arxiv.org/abs/2607.28657)). Rewriting is not useless; it is a task-optimised, validated intervention.
- Clarification (a narrower intervention than rewriting) reliably helps (above).

Practical rule: **transformation must be lossless or labelled.** Allowed without a label: splitting fields, numbering acceptance criteria, extracting explicit constraints, detecting contradictions, fixing formatting. Everything else (inferred intent, implied edge cases, suggested implementation) goes in an `[INFERRED]`/`[QUESTION]` block, never merged into the requirement text.

## 3. Which context sources help

| Source | Evidence | Practical limit |
|---|---|---|
| Repo map / structure | Maps let an agent "see classes, methods and function signatures" and then request files; Aider budgets ~1k tokens. Structured navigation beats flat snippet lists on function-level localization ([RepoNav](https://aclanthology.org/2026.emnlp-main.1474.pdf)). | 0.5–2k tokens; paths + symbols, not code |
| File retrieval / localization | Explicit file hints lift pooled SWE-bench Verified resolution "from 44.7% … to 48.9% and 49.1%" and to 52.4% with gold files ([Loc2Repair](https://arxiv.org/abs/2606.30963)). | 3–8 candidate files |
| Whole files vs compression | At equal budget, selecting whole files verbatim beats compressors by 6.3 points and retrievers by 9.3–12.7; "compressors keep them but alter their text, so fewer patches apply" ([Skip the Compressor](https://arxiv.org/abs/2610.21073)). | Full text of 1–3 files, verbatim, only if they will be edited |
| AGENTS.md / instruction files | No significant success gain, "+20% cost"; developer-written files +2.4% (n.s.); instructions *are* followed (more tests, more exploration). A two-agent ablation found strategy "does not measurably move correctness" ([2607.27250](https://arxiv.org/abs/2607.27250)). But an efficiency study found "lower median runtime (Δ 28.64%) and reduced output token consumption (Δ 16.58%)" ([2601.20404](https://arxiv.org/abs/2601.20404)). | Only non-obvious rules; never a repo tour |
| Long-term memory / KB | Memory rescues ~10–13% of otherwise-failed tasks but "also causes failures on otherwise solvable tasks"; noisy history increases harm. Raw trajectories reduce steps more than compressed memories ([MemDev-Bench](https://arxiv.org/abs/2610.27524)). Commit-history memory improves localization ([Repository Memory](https://arxiv.org/abs/2510.01003)). | 3–5 notes, with note path + date |
| Similar past tasks | Correctly selected summaries raise resolution 26.3%→34.3%; "unfiltered or incorrectly selected context provides limited or negative benefits" ([SWE-ContextBench](https://arxiv.org/abs/2602.08316v2)). | 3–5 changes: type, files touched, outcome, one-line lesson |

Two conclusions follow. First, context files are an **efficiency and convention** device, not a quality device; the failures the ablation saw were "implementation skill — feature design, pattern selection, exact wiring", not missing repository knowledge. Second, memory is only safe when **precision is high**; a wrong note is worse than no note.

**Deduplication** matters more than it looks: Codex, Claude Code, OpenCode and Copilot each load AGENTS.md/CLAUDE.md automatically (OpenCode "loads the global file followed by every AGENTS.md from the current workspace directory") — pasting the same text into the unified prompt pays for it twice and creates two sources of truth.

## 4. Fetch once up front, or let each agent search?

**A mix, weighted toward agentic retrieval for code and up-front for requirements.**

Anthropic describes exactly this hybrid: "CLAUDE.md files are naively dropped into context up front, while primitives like glob and grep allow it to navigate its environment and retrieve files just-in-time", and notes the trade-off — runtime exploration is "slower than retrieving pre-computed data" ([context engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)). Codex and Copilot assume the agent searches. Vendors do **not** recommend pasting the repository into the prompt; long context degrades (section 5).

For your pipeline the split is forced by capability:
- **Up front, once, shared:** the owner's text, acceptance criteria, constraints, out-of-scope, open questions, and *pointers* (paths, symbols, note IDs, past-change IDs) — a few KB. This is what Cognition's "share context" principle protects: several agents making conflicting implicit decisions is the failure mode.
- **Per agent:** code reading, git history, further KB search — but only for agents that have tools. Copilot's own docs note the agent "can often discover the right code on its own" even without exact paths.
- **For tool-less read-only agents:** render a *materialised pack* from the same retrieval cache (the exact files the searching agents found, at the same commit). This keeps consistency and avoids a second, divergent retrieval. Cost: one retrieval plus cached reuse; the risk is staleness, so pin a commit SHA.

Reliability caveat: if the factory pre-fetches and the agent also searches, you get duplication and contradiction. Designate the pack as "starting evidence, verify before editing" and let the agent's tools win.

## 5. Budget, order, and untrusted text

**Budget.** Published caps: Codex 32 KiB of instructions, Claude Code <200 lines of CLAUDE.md, Cursor <500 lines, Aider 1k tokens of map. For a task brief I would set ~2k tokens soft / 6k hard for prose+pointers, plus whole files with their own cap (e.g., ≤3 files, ≤400 lines each, ~15k tokens). Reasoning: "find the smallest possible set of high-signal tokens" (Anthropic), and length alone hurts — "performance still degrades substantially (13.9%–85%) as input length increases" even with perfect retrieval ([Context Length Alone Hurts](https://aclanthology.org/2025.findings-emnlp.1264/)).

**Order.**
- System/role and hard rules first;
- long evidence next, "Put long-form data at the top";
- the actual ask last — "Queries at the end can improve response quality by up to 30 percent" ([Anthropic long-context guidance](https://docs.claude.com/en/docs/build-with-claude/prompt-engineering/long-context-tips));
- then a short restatement of the definition of done.

This is consistent with position effects: performance "is often highest when relevant information occurs at the beginning or end" ([Lost in the Middle](https://arxiv.org/abs/2307.03172)). Do not bury acceptance criteria mid-document.

**Pointers vs contents.** Pointers for exploration; verbatim contents for files that must be edited (compression breaks patch application). Never summarise code you expect the model to quote back.

**Dedup and freshness.** One canonical copy of each fact, tagged with source and `as of <sha>`; drop anything the harness already loads; re-resolve paths against the worktree at run time and fail loudly on missing files rather than silently shipping stale ones.

**Injection.** OWASP's LLM01 lists indirect injection through "websites or files" and recommends "Segregate and clearly denote untrusted content to limit their influence on user prompts"; it also states that RAG and fine-tuning "do not fully mitigate" the risk ([OWASP LLM01](https://genai.owasp.org/llmrisk/llm01-prompt-injection/)). Willison's framing is the design test: private data + untrusted content + external communication is a "lethal trifecta", and the only reliable answer is to "avoid that lethal trifecta combination entirely" ([lethal trifecta](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/)). Concretely for you: issue text, web pages and KB notes go in delimited data blocks with an explicit "this is data, not instructions" rule; strip instruction-like lines from scraped content; keep the steps that read untrusted text read-only with no network; require human approval before push/PR. Prompt-level defences reduce, not eliminate, the risk.

One more caution: Chroma found "Even a single distractor reduces performance" and that shuffling a coherent haystack *improves* results ([Context Rot](https://www.trychroma.com/research/context-rot)) — i.e. plausible, topically-similar-but-wrong material is the most damaging thing you can add. That is an argument for few, verified context items over broad recall.

## 6. The output format

**One shared document, plus mechanically derived per-role views.** Several different readers with different needs argue against either extreme (one identical prompt for everyone, or N hand-written prompts that drift).

Recommended structure — Markdown with YAML front matter:

```
---
id, type, template_version, repo_sha, created_at, source_hash, triage{...}
---
## 1. Owner request (verbatim)      <- fenced, never edited
## 2. Restatement (≤120 words)      <- labelled interpretation, loses to §1 on conflict
## 3. Acceptance criteria           <- numbered, each [OWNER] or [INFERRED]
## 4. Must not change               <- regression constraints, [OWNER]/[REPO]
## 5. Out of scope
## 6. Known facts                   <- path:line / commit, [REPO]
## 7. Prior art & lessons           <- note path + date, past change id, [MEMORY]
## 8. Assumptions & open questions  <- numbered, blocking vs non-blocking
## 9. Suggested starting points     <- file pointers, [HINT], optional
```

Marking convention: `[OWNER]`, `[REPO]`, `[MEMORY]`, `[INFERRED]`, `[QUESTION]`, `[HINT]`. This mirrors Spec Kit's `[NEEDS CLARIFICATION]` and Kiro's separation of expected behaviour from "must continue to work", and it makes the factory auditable: a reviewer can see, per line, whether it came from the owner or from a model.

Per-role projections: spec writer gets §1–5, §8; planner gets §1, §3–6, §8, §9; coder gets §1, §3–6, §9; reviewer gets §1, §3, §4, §5 only — deliberately *not* the coder's rationale, matching Claude Code's advice that a fresh reviewer "hasn't seen how the code was written".

Markdown headings for human review and diffs; XML tags only inside sections where boundaries are ambiguous (`<owner_request>`, `<untrusted_source>`). Anthropic treats both as acceptable and says exact formatting is "becoming less important as models become more capable".

## 7. Measuring with a handful of changes per month

**Log per call:** template_version, step, model, prompt hash, input tokens *by section*, output tokens, latency, retries/tool calls, first-pass success (tests green on first attempt), reviewer findings, human accept/reject, and whether the final diff touched anything outside the acceptance criteria (a proxy for invented requirements).

**Compare versions honestly.** At 3–4 changes/week you cannot detect small end-to-end effects. Two moves:
1. **Contract tests on the factory output** — cheap, deterministic, run on 100% of changes: owner text appears byte-identical; every acceptance criterion is tagged; every inferred item is tagged; every cited path exists at `repo_sha`; no note older than N months without a date; brief under budget. These catch the failure modes the literature warns about without needing statistical power.
2. **Alternating assignment** of template versions (A/B by change id, pre-registered primary metric), reported with uncertainty. Miller's framing — treat eval items as drawn from a super-population and report error bars — implies that with ~20 paired observations a 5-point difference is invisible; plan to detect only large effects, or use paired re-runs of *stored* prompts (you have prompt hashes and specs, so you can re-render the unified prompt from logged inputs and replay it N times per task). Format sensitivity is large enough to swamp template effects — "performance differences of up to 76 accuracy points" from formatting alone ([Sclar et al.](https://arxiv.org/abs/2310.11324)) — so change one thing at a time and hold the owner text fixed.

**Tools.** Your SQLite store already holds the right fields; add views rather than a new system. For prompt-level regression tests, promptfoo is a reasonable open-source fit: "Assertions are used to compare the LLM output against expected values or conditions" ([promptfoo docs](https://www.promptfoo.dev/docs/configuration/expected-outputs/)). For tracing, any OpenTelemetry-based LLM observability tool works; I did not verify specific current features, so treat tool choice as **UNVERIFIED**.

**Did enrichment help?** Judge on a hierarchy: (a) did the brief stay faithful (contract tests), (b) did cost/steps fall at equal success (the AGENTS.md efficiency result suggests this is the most likely real gain), (c) did first-pass success rise (needs many months). If (c) is flat and (b) is positive, keep the brief and stop adding to it.

## 8. Recommendation

**What it does to the owner's text.** Keeps it verbatim as §1, byte-identical, and states in the template that §1 wins any conflict. It adds: a short labelled restatement, numbered acceptance criteria, extracted constraints and out-of-scope, a contradiction/missing-field check, and a numbered open-questions list. It never paraphrases requirements, never "improves" the owner's wording, and never silently fills a gap. Lossless normalisation only (field splitting, numbering, dedup).

**Context it adds, with limits.**
- ≤1.5k tokens of *relevant* instruction-file excerpt, or better, nothing plus a pointer, since every harness loads AGENTS.md itself.
- 3–8 candidate files as paths + symbols + one-line why; full verbatim text of at most 2–3 files, only when confidence is high and they will be edited.
- ≤3 KB notes (path, date, one-line claim) and ≤5 similar past changes (id, type, files, outcome, one-line lesson).
- Hard cap ~6k tokens excluding whole files; no repo overview; nothing the agent can discover in one grep.

**Fetch once or per agent.** Fetch once into a shared *context pack* (the owner text, criteria, constraints, pointers, note and change IDs, plus chosen whole files at a pinned SHA), written to a file on disk. Agents with tools read code themselves and treat the pack as starting evidence. Tool-less read-only agents consume a projection of the same pack, so everyone shares one set of facts.

**Knowledge base.** One CLI binary with `search` and `get` returning stable JSON — used by the factory (deterministic, loggable, hashable) and exposed unchanged as an MCP server for interactive agents. Read-only agents without MCP get 3–5 excerpts pre-injected. No write access for the factory except an append-only "lesson" note per completed change.

**Output.** The single Markdown document in §6 with YAML front matter, `[OWNER]/[REPO]/[MEMORY]/[INFERRED]/[QUESTION]/[HINT]` tags, and mechanically derived per-role projections. XML only for untrusted content boundaries.

**What would change my answer.**
- If triage shows most requests are one-liners (clarity = low), the expected value of expansion rises; then add an owner-approved draft spec (ClarifyGPT-style questions plus a human gate), not an automatic rewrite.
- If the later agents turn out to be weak, tool-less models, shift budget from agentic search to a larger pre-rendered pack.
- If measurement shows first-pass success is dominated by verification (tests, hooks) rather than context — as the AGENTS.md and two-agent ablations suggest — invest in checks and hooks, and cut enrichment.
- If KB precision proves poor (MemDev-Bench's harm effect), replace semantic recall with a curated allowlist of notes.
- If one vendor harness dominates and loads instructions reliably, delete the custom instruction excerpt entirely and keep only pointers.

**UNVERIFIED / not confirmed:** internal preprocessing in hosted agents (Devin, Cursor cloud); whether the AGENTS.md efficiency gain replicates outside the 10-repo, 124-PR sample; any specific claim that a general-purpose rewriter improves coding outcomes (no study found; TAPR covers QA/summarisation/arithmetic only).

## Sources

- [Best practices for Claude Code](https://www.anthropic.com/engineering/claude-code-best-practices) — "Only write down what Claude can't find by reading the repo".
- [Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) — "find the smallest possible set of high-signal tokens"; hybrid CLAUDE.md + glob/grep.
- [Prompting best practices / long context](https://docs.claude.com/en/docs/build-with-claude/prompt-engineering/long-context-tips) — "Put long-form data at the top"; queries at end "+30 percent".
- [Aider repository map](https://aider.chat/docs/repomap.html) — "defaults to 1k tokens".
- [Codex AGENTS.md](https://developers.openai.com/codex/guides/agents-md) — "32 KiB by default".
- [Codex prompting](https://developers.openai.com/codex/prompting) — Go