> **Verification & Tool Note:** This research environment permits only `search_web` (which returns synthesized search summaries) and denies shell/MCP access, with no raw URL-fetch tool. Consequently, **zero web pages were directly opened**, and no verbatim page quotes can be verified. All external numbers, flags, and paper findings below are marked **UNVERIFIED** pending direct inspection of the primary sources.

---

# Prompt Factory Research Report (December 2026)

## 1. Professional Practice: Context Engineering, Rewriting, and Coding Agents

Industry practice has shifted from **prompt engineering** (tuning instruction phrasing) to **context engineering**—managing the entire token window at inference time (instructions, tools, retrieved data, history) as a finite "attention budget" aimed at the smallest set of high-signal tokens (Anthropic, *Effective context engineering for AI agents*, UNVERIFIED).

**Meta-prompting and prompt optimization** (Anthropic’s Metaprompt / Prompt Improver; OpenAI’s Playground Generate / meta-prompting guides, UNVERIFIED) are built primarily to turn rough developer ideas into reusable *system prompts* backed by evaluations—not to freely rewrite a user’s per-task specification.

How major coding-agent products and open-source harnesses handle task intake and context:
- **Claude Code (Anthropic):** Loads a small static project anchor (`CLAUDE.md`, recommended under 200 lines), path-scoped `.claude/rules/*.md`, and on-demand `SKILL.md` workflows, then relies on just-in-time (JIT) `grep`, `glob`, and file reads (UNVERIFIED).
- **OpenAI Codex CLI:** Loads hierarchical `AGENTS.md` files (global, repo root, subdirectory) and emphasizes capping terminal output to avoid polluting context (UNVERIFIED).
- **Cursor:** Replaced monolithic `.cursorrules` with `.cursor/rules/*.mdc` supporting three activation modes (`alwaysApply`, path `globs`, and agent-selected by description), paired with AST-chunked semantic indexing and an interactive Plan Mode (UNVERIFIED).
- **Aider:** Computes a structural **repo map** via Tree-sitter AST parsing and Personalized PageRank biased toward active files, compressed to a default 1,000-token budget (`--map-tokens`) (UNVERIFIED).
- **Spec-Driven Development (Amazon Kiro, GitHub `spec-kit`):** Turns high-level user requests into version-controlled markdown artifacts (`requirements.md` using EARS/user stories → technical design → task list → implementation) with explicit human approval gates before coding (UNVERIFIED).
- **Devin (Cognition), GitHub Copilot coding agent, OpenHands, SWE-agent:** Layer global rules, workspace metadata, and the task prompt inside a sandboxed edit–test–verify loop. Cognition’s *"Don't Build Multi-Agents"* warns that parallel coding agents make conflicting implicit decisions, favoring single-threaded writes, read-only helper subagents, and full-context handoffs over lossy summaries (UNVERIFIED).

**Where they agree:** Keep always-loaded instructions minimal; separate requirements/planning from coding; anchor correctness in automated tests/verification; avoid dumping whole repositories into prompts.  
**Where they differ:** Code discovery (vector indexing in Cursor vs. JIT `grep`/`glob` in Claude Code vs. AST/PageRank repo map in Aider), workflow formality (artifact-gated SDD vs. direct agent loop), and whether context is pre-loaded or fetched lazily.

---

## 2. The Owner’s Own Words: Verbatim, Paraphrase, or Both?

**Keep the owner’s filled fields verbatim, and add structured analysis alongside them—never replace or overwrite the original text.**

Research highlights a tightrope between under-specification and over-rewriting:
- **Ambiguity drives silent hallucination:** Recent benchmarks (*Clarity Is Not Assumed*, arXiv:2604.21505; *Knowing but Not Showing*, arXiv:2605.25284; *ClarifyCodeBench*, arXiv:2607.00711 — UNVERIFIED) report that ambiguous requirements systematically degrade code generation, models default to **silent assumption-making** instead of asking clarifying questions, and stronger chain-of-thought reasoning yields only marginal gains in spotting ambiguity.
- **Open-ended rewriting causes meaning drift and lost details:** Query- and prompt-rewriting literature documents two recurring failure modes: *over-expansion* (adding generic or unrequested requirements that trigger scope creep and "prompt-induced waste") and *omission* (dropping narrow constraints, edge cases, or negative boundaries), compounded by goal drift over long horizons (UNVERIFIED).
- **When expansion/structuring helps:** Bounded, slot-based extraction—mapping raw text into explicit fields (goal, constraints, non-goals, candidate ambiguities/open questions) while preserving the original input—improves clarity without mutating intent (UNVERIFIED).

For a **non-coder owner**, verbatim wording in fields like *"what must keep working"*, *"out of scope"*, and examples often encodes domain nuances that an LLM "cleanup" flattens. Equally important: the owner’s *"idea for a fix"* should be preserved verbatim but explicitly labeled as a **non-binding hint**, so downstream planners/coders solve the root problem rather than blindly implementing a suboptimal fix.

---

## 3. Context Sources for a Coding Task

| Source | Evidence (Helps vs. Hurts) | Typical Limits | Selection Strategy |
| :--- | :--- | :--- | :--- |
| **Repo map (e.g., Aider)** | Helps orient agents on modules/signatures without a vector DB; hurts if bloated or substituted for reading real code (UNVERIFIED). | ~1,000–2,000 tokens (Aider default: 1,000 tokens, expanded when no files are attached, UNVERIFIED). | Seed Tree-sitter + Personalized PageRank (or directory/symbol digest) from keywords/files mentioned in the form; otherwise cap to top-level structure + active modules. |
| **File retrieval** | Targeted candidate paths save search turns; dumping full files upfront causes context rot and stale assumptions (UNVERIFIED). | 5–15 file paths with 1-line rationales; inline excerpts only if a downstream agent lacks file-read tools. | Keyword/symbol grep + recent `git log` hotspots for touched areas; prefer pointers over bodies. |
| **Project instructions (`AGENTS.md`, `CLAUDE.md`, `README`)** | **Mixed empirical results:** Gloaguen et al. (arXiv:2602.11988, UNVERIFIED) found LLM-generated context files *decreased* success (~2–3%) and raised cost >20%, while human-written files gave modest gains (~+4%) at ~19–20% higher cost via over-exploration. Lulla et al. (arXiv:2601.20404, 10 repos/124 PRs, UNVERIFIED) found `AGENTS.md` cut median runtime (~28.6%) and output tokens (~16.6%) with comparable completion. *Configuration Smells in AGENTS.md* (arXiv:2606.15828, UNVERIFIED) flags bloat, lint leakage, and contradictions. | Keep `CLAUDE.md`/`AGENTS.md` <200 lines (Anthropic guidance, UNVERIFIED); apply the "two-question test" (omit facts easily found by reading code). | **Do not paste `AGENTS.md`/`CLAUDE.md` into the unified prompt** for agents that auto-load them (Claude Code, Codex CLI, OpenCode) to avoid duplication. Reference only exact test/build commands if an agent won’t auto-load them. |
| **Knowledge base / long-term memory** | Helps transfer verified lessons and architecture decisions; **hurts** when naive RAG injects superficially similar "false friend" notes (arXiv:2507.00014 *SWE-Bench-CL*; arXiv:2606.28434 *SWE-MeM*; selective repair retrieval, UNVERIFIED). | 3–5 short note excerpts (~800–1,500 tokens total). | Hybrid search (keyword + semantic) → **relevance gate** (fast LLM/rubric check: "Does this directly constrain or inform this task?") → drop weak hits, drafts, or outdated notes unless flagged. |
| **Similar past pipeline tasks (SQLite)** | Structured episodic summaries (spec, touched files, retry/failure causes) prevent repeat mistakes; raw transcripts add severe noise (UNVERIFIED). | 0–2 compact summaries (~300–600 tokens total). | Filter to same repo + overlapping type/files + high similarity; omit entirely if no strong match exists. |

---

## 4. Up-Front Context vs. Agentic Retrieval vs. Hybrid

Vendor guidance (Anthropic’s *Effective context engineering for AI agents*, UNVERIFIED) and production coding agents converge on a **hybrid** strategy:
- **Pure up-front RAG** guesses needs before exploration starts, injecting irrelevant tokens (context rot) and missing exact symbols/error strings that `grep` finds immediately.
- **Pure agentic (JIT) retrieval** keeps contexts lean and adapts mid-task, but burns extra turns/cost rediscovering known project pointers—and **breaks completely for agents without the relevant search tools**.

**Implications for this pipeline (mixed tool access):**
- **Knowledge base & SQLite history → Fetch once up front in the Prompt Factory.** Because read-only OpenCode agents have *no* KB tool (and re-querying SQLite/KB per step wastes tokens and creates inconsistent context across stages), the Prompt Factory should query the KB once (via its local CLI for deterministic, scriptable orchestration—avoiding MCP tool-poisoning surface and transport flakiness—or via MCP if the Prompt Factory itself runs as an MCP-enabled agent) and embed the filtered, budgeted snippets + note paths into the dossier. Agents *with* KB MCP access can still follow note paths for deeper reads if needed.
- **Repository code → Lightweight pointers up front, JIT reads per agent.** All worktree-based coding agents (including read-only OpenCode agents configured with `read`/`glob`/`grep` allowed and `edit`/`bash` denied, UNVERIFIED) can inspect files directly. Pre-fetch only a compact repo map and candidate file pointers; let each agent read full files on demand. (If a specific reviewer step truly has *zero* file-read tools, attach bounded excerpts only to that step’s input.)

---

## 5. Context Budgets, Ordering, Freshness, and Prompt-Injection Safety

### Long-Context Degradation and Budgets
- **Lost in the Middle** (Liu et al., arXiv:2307.03172, UNVERIFIED): Models attend best to the beginning and end of context, with sharp accuracy drops in the middle.
- **Context Rot** (Chroma, `research.trychroma.com/context-rot`, UNVERIFIED): Across 18 frontier models tested, accuracy degraded well before nominal context limits, especially when distractors were semantically similar to the target.
- **Practical budget:** Keep the Prompt Factory’s enriched task dossier compact—roughly **2,000–5,000 tokens total**—using lightweight identifiers (file paths, symbol names, KB note paths) rather than full document bodies so multi-turn downstream agents retain headroom for tool outputs and diffs.

### Ordering (Attention + Prompt Caching)
Prompt caching across Anthropic, OpenAI, and Gemini relies on **exact prefix matching**: static content first, dynamic content last (UNVERIFIED). Combining caching with *Lost in the Middle*:
1. **Top (static, cacheable):** Pipeline contract, step instructions, and untrusted-data security rule.
2. **Middle (semi-static/reference):** Repo map, candidate file pointers, KB excerpts, past-task lessons.
3. **Bottom (dynamic, highest recency attention):** **Owner’s verbatim request**, extracted hard constraints (*must keep working* / *out of scope*), and open questions/step objective.

### Deduplication and Freshness
- Never inline `AGENTS.md`/`CLAUDE.md` when the runner auto-loads them.
- Deduplicate overlapping KB notes and SQLite summaries by ID/hash.
- Stamp every dossier with the **git HEAD SHA**, retrieval timestamp, and each KB note’s path and last-updated date; instruct downstream agents to treat repo code at HEAD as authoritative whenever a note or past task conflicts with current code.

### Defending Against Untrusted Text (Prompt Injection)
External links, screenshots/OCR text, issue descriptions, KB notes, and even repo rules files are untrusted data channels (*Rules File Backdoor* and *MCP Tool Poisoning*, UNVERIFIED). Apply defense-in-depth:
1. **Instruction Hierarchy** (Wallace et al., arXiv:2404.13208, UNVERIFIED): State explicit precedence in the system/developer prompt (`System/Pipeline Rules > Owner Request > Retrieved Reference Data`).
2. **Spotlighting / Strict Delimiting** (Hines et al., arXiv:2403.14720, UNVERIFIED): Wrap every external or retrieved block in explicit XML tags carrying source/trust attributes (e.g., `<reference_data source="kb_note" trust="untrusted">`), escape any colliding closing tags inside payloads, and explicitly instruct models to treat tagged blocks strictly as passive data.
3. **Web link hygiene:** Never auto-scrape and paste raw external web pages directly into the shared prompt; either leave URLs as references or sanitize/summarize them in an isolated read-only pass with strict length limits.

---

## 6. Output Format: Unified Dossier vs. Step-Specific Views

### Formatting Across Vendors
Anthropic, OpenAI, and Gemini all parse Markdown and XML well, but best practice across vendors is **hybrid XML + Markdown**: use **XML tags** for unambiguous top-level section and trust boundaries (resisting prompt injection and structural drift in long prompts), and **Markdown** inside each section for clarity (UNVERIFIED).

### One Shared Artifact, Thin Step-Specific Views
Following Cognition’s context-sharing principle (avoiding lossy telephone-game summaries across stages, UNVERIFIED), the Prompt Factory should emit **one canonical, versioned Task Dossier** that every downstream stage can inspect—paired with a **thin per-step wrapper** (system prompt + small projection) tailored to each stage’s job:
- **Idea workshop / Clarifying questions:** Sees full dossier, focuses heavily on `<ambiguities_and_open_questions>` and `<owner_request>`.
- **Spec writer / Planner / Coder:** Sees full dossier + any answers captured from the clarifying-question step.
- **Cross-vendor reviewer:** Sees `<owner_request>`, `<constraints_and_guardrails>`, spec, and diff; optionally **strips `<owner_fix_idea>`** or keeps it flagged as a hint so reviewers evaluate the actual implementation against requirements rather than anchoring on an early guess.

### Explicit Provenance Marking
Every section must clearly distinguish authority so no agent confuses machine inference or stale notes with owner intent:
- `<owner_request authority="authoritative" verbatim="true">` — exact filled Markdown fields, unmodified.
- `<owner_fix_idea authority="hint_only" verbatim="true">` — separated so agents don't treat a non-coder’s guess as a mandatory implementation spec.
- `<triage_metadata>` — type, clarity, size, risk, enabled steps.
- `<structured_brief authority="machine_derived">` — concise goal summary, extracted testable constraints (*must keep working*, *out of scope*), and explicit `<open_questions>` (gaps/ambiguities the Factory *must not* invent answers for).
- `<repo_pointers authority="reference_verify_in_code">` — budgeted repo map + candidate file paths + short rationale.
- `<kb_context authority="reference_untrusted">` — gated KB excerpts with path, date, and why-relevant line.
- `<past_changes authority="reference_untrusted">` — 0–2 similar past pipeline runs (outcome + failure/retry lesson).

---

## 7. Measuring and Improving with Few Examples per Month

At a few changes per week (~10–20/month), **online A/B tests have almost zero statistical power**: noisy task difficulty will swamp real template differences, and black-box prompt optimizers (such as DSPy/GEPA) carry high **overfitting risk** on tiny datasets without a strict holdout split (UNVERIFIED).

### What to Log (in the Existing SQLite Store)
Extend per-run and per-stage records with:
- `template_version` and `dossier_hash`.
- Token breakdown by section (owner text, structured brief, repo map, KB, past changes) plus total downstream tokens.
- KB retrieval audit: notes retrieved, notes passing the relevance gate, and notes actually referenced in downstream transcripts/specs.
- Clarification telemetry: number of Factory-flagged open questions vs. questions the owner actually had to answer.
- Outcome metrics: first-pass success, retry count, human rework/rejection, and a **binary failure-mode tag** (`lost_owner_detail`, `invented_requirement`, `missing_kb`, `irrelevant_kb_noise`, `wrong_file_pointers`, `instruction_conflict`).

### How to Compare Versions and Verify Enrichment Helped
1. **100% manual error analysis on failures** (Hamel Husain / Anthropic evals guidance, UNVERIFIED): At 10–20 runs/month, review every failed or retried run, label binary pass/fail, and group root causes before editing the template.
2. **Paired offline replay on historical commits:** Build a growing golden set of **15–30 real past tasks** pinned to their parent git commit SHA. Replay template `vN` vs. `vN+1` on the **exact same tasks** (paired evaluation removes task-difficulty variance). Where budget permits, run $k=2\text{–}3$ trials on flaky tasks to separate capability (`pass@k`) from pipeline consistency (`pass^k`) (Anthropic, *Demystifying evals for AI agents*, UNVERIFIED).
3. **Periodic "zero-enrichment" ablation:** Replay 10–15 historical tasks with *only* the verbatim owner form + minimal triage metadata (no Factory rewrite, no KB/repo-map injection). If the Prompt Factory does not beat this baseline on first-pass success or total tokens/retries, prune sections until it does.

### Open-Source Tools That Fit
- **Promptfoo** (primary fit): Lightweight local CLI + YAML matrix runner, supports deterministic checks, `llm-rubric` assertions, and side-by-side diffs for 10–30 golden cases on a single Windows PC (UNVERIFIED).
- **Inspect AI** (secondary fit): Python-native framework well suited if you later want automated multi-turn agent replay and `pass@k` scoring (UNVERIFIED).
- **Langfuse**: Useful for trace UI/scoring, but heavier infrastructure than needed when you already have local SQLite + Promptfoo (UNVERIFIED).
- **DSPy / GEPA**: Defer until you have 30–50+ labeled tasks with a dedicated holdout validation split (UNVERIFIED).

---

## 8. Concrete Recommendation for This Pipeline

1. **Owner’s text — Preserve verbatim + bounded extraction:** Never rewrite or replace the owner’s filled fields. Embed them verbatim in `<owner_request>`, split out the owner’s fix idea into `<owner_fix_idea authority="hint_only">`, and add a short `<structured_brief>` that lists only (a) a 2–3 sentence task restatement, (b) extracted hard constraints (*must keep working* / *out of scope*), and (c) explicit `<open_questions>` for ambiguities—strictly forbidding the Factory from inventing requirements.
2. **Context to add and hard budgets (target total dossier ≤ 4,000 tokens):**
   - **Repo map + pointers (≤ 1,500 tokens):** Deterministic Tree-sitter/symbol map (or shallow directory + key-symbol digest) + up to 10 candidate file paths with 1-line reasons; no full file dumps.
   - **`AGENTS.md` / `CLAUDE.md` / `README` (0 tokens inlined by default):** Let Claude Code, Codex CLI, and OpenCode auto-load them from the worktree; only note their paths (or extract exact test/build commands solely for a runner that does not auto-load them).
   - **Knowledge base (≤ 1,200 tokens, max 3–5 snippets):** Fetch top ~10 hybrid hits, run a cheap LLM relevance gate, keep only high-confidence applicable notes with path + date, and drop unverified drafts unless flagged.
   - **SQLite past tasks (≤ 500 tokens, max 2 items):** Include only same-project tasks with high overlap, summarized as `goal + files touched + retry/failure lesson`.
   - **Skip heavy enrichment on trivial tasks:** If TRIAGE marks `size=tiny` and `clarity=high`, emit a fast-path dossier (verbatim request + light pointers, skipping LLM synthesis/expansion).
3. **Fetch timing & KB access:** Fetch **KB + SQLite + repo map once up front** in the Prompt Factory via the KB’s **local CLI** (deterministic, works identically for read-only OpenCode agents with no KB tool, avoids MCP overhead/tool-poisoning risk), while leaving **full repository file reading** to each agent just-in-time in the worktree.
4. **Output format:** One canonical versioned Markdown+XML Task Dossier stored per run, ordered for KV caching and attention (static rules → untrusted reference context wrapped in XML → authoritative verbatim owner request & constraints at the end), passed with a thin step-specific wrapper to each downstream agent.
5. **Measurement loop:** Log section token counts, KB gate stats, and binary failure tags in SQLite; inspect every failure manually; validate every template change with paired **Promptfoo** replay against 15–30 pinned historical commits plus a periodic no-enrichment ablation.

### What Would Change This Recommendation
- **All downstream agents gain a reliable read-only KB tool/MCP:** Shift KB from inlined snippets to lightweight note-title/path pointers + JIT `get_note` calls (keeping only 1–2 critical policy notes upfront).
- **Large monorepo (>5,000–10,000 files) or weak grep performance:** Add a scoped AST/semantic code retriever or per-package repo map rather than a whole-repo map.
- **Volume grows to >50 changes/week:** Introduce automated holdout-split optimization (e.g., DSPy/GEPA) and powered online A/B tests.
- **Untrusted external users submit the initial form:** Move `<owner_request>` into `<untrusted_data>` with strict Spotlighting/datamarking and require human approval before executing shell/coder steps.

---

## Sources

**Directly opened pages:** *None.* As noted above, this environment restricted web access to `search_web` summaries and blocked shell/MCP tools, so no raw pages were opened and no verbatim page quotes are claimed.

**Primary references surfaced via `search_web` summaries (all UNVERIFIED — pages not directly opened):**
- Anthropic Engineering, *Effective context engineering for AI agents* (`anthropic.com`)
- Anthropic Engineering, *Demystifying evals for AI agents* (Jan 2026, `anthropic.com`)
- Chroma Research, *Context Rot: How Increasing Input Tokens Impacts LLM Performance* (`research.trychroma.com/context-rot`)
- Gloaguen et al., *Evaluating AGENTS.md: Are Repository-Level Context Files Helpful for Coding Agents?* (`arXiv:2602.11988`)
- Lulla et al., *On the Impact of AGENTS.md Files on the Efficiency of AI Coding Agents* (`arXiv:2601.20404`)
- *Configuration Smells in AGENTS.md Files: Common Mistakes in Configuring Coding Agents* (`arXiv:2606.15828`)
- Fang et al., *ClarifyCodeBench: Evaluating LLMs on Clarifying Ambiguous Requirements for Code Generation* (`arXiv:2607.00711`)
- *Clarity Is Not Assumed: Understanding LLM-Based Code Generation under Ambiguous Requirements* (`arXiv:2604.21505`)
- *Knowing but Not Showing: LLMs Recognize Ambiguity but Rarely Ask Clarifying Questions* (`arXiv:2605.25284`)
- *SWE-Bench-CL: Continual Learning for Coding Agents* (`arXiv:2507.00014`)
- *SWE-MeM: Learning Adaptive Memory Management for Long-Horizon Coding Agents* (`arXiv:2606.28434`)
- Liu et al., *Lost in the Middle: How Language Models Use Long Contexts* (`arXiv:2307.03172`)
- Hines et al. (Microsoft Research), *Defending Against Indirect Prompt Injection Attacks With Spotlighting* (`https://arxiv.org/abs/2403.14720`)
- Wallace et al. (OpenAI), *The Instruction Hierarchy: Training LLMs to Prioritize Privileged Instructions* (`arXiv:2404.13208`)
- Cognition Labs, *Don't Build Multi-Agents* (`cognition.com`)
- OpenAI Codex CLI (`https://github.com/openai/codex`) and `AGENTS.md` specification (`https://agents.md`)
- Aider documentation (`aider.chat`), GitHub `spec-kit` (`github.com`), Cursor documentation (`cursor.com`), OpenCode (`github.com`), Promptfoo (`promptfoo.dev`), Inspect AI, Langfuse, and Hamel Husain’s evals guides (`hamel.dev`).
