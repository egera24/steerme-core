> **Research & Verification Note:** This environment provides `search_web` (grounded search summaries with redirect URLs) only; direct page fetching, browser access, and shell commands are disabled. Because raw web pages could not be directly opened, verbatim quotes from opened pages cannot be certified and are omitted (`UNVERIFIED`). Every factual claim below is grounded in primary works surfaced via `search_web`, and unconfirmed specifics are explicitly marked `UNVERIFIED`.

---

## 1. Standards & Best Practices for Describing Software Changes

Software engineering relies on a spectrum of pre-work specifications, from lightweight issue tickets to formal specifications:

- **Formal Requirements (IEEE 830 → ISO/IEC/IEEE 29148:2018):** IEEE 830 was superseded in 2011 by ISO/IEC/IEEE 29148 (revised 2018). It defines lifecycle processes and individual requirement quality criteria—unambiguous, verifiable, concise, traceable, feasible—and recommends per-requirement attributes: unique ID, type, source, status/priority, rationale, verification method (inspection, analysis, demonstration, or test), and risk/difficulty.
- **GitHub Issue Forms & OSS Trackers:** Large open-source repositories (e.g., Kubernetes, VS Code, React, Rust) migrated from free-text Markdown templates to YAML-based GitHub Issue Forms (`.github/ISSUE_TEMPLATE/*.yml`, often setting `blank_issues_enabled: false`) with dropdowns, checkboxes, and selective `required: true` fields.
- **User Stories & INVEST (Connextra / Mike Cohn / Bill Wake):** *"As a [role], I want [goal], so that [benefit]"* evaluated by **INVEST** (Independent, Negotiable, Valuable, Estimable, Small, Testable).
- **Job Stories (Intercom / Alan Klement):** *"When [situation], I want to [motivation], so I can [expected outcome]."* Replaces vague personas with triggering context and motivation.
- **Definition of Ready (DoR, Scrum):** Pre-execution gate checking that an item is understood, sized, dependency-cleared, linked to UX/assets, and paired with testable acceptance criteria (often Given/When/Then).
- **Modern PRDs (Atlassian, Marty Cagan, Amazon PR-FAQ):** Problem-first, outcome-oriented documents covering problem statement, target audience, success metrics, **non-goals**, user workflows, dependencies/assumptions, and rollout phases—intentionally avoiding prescribing technical implementation.
- **Shape Up Pitches (Basecamp):** Five elements: *Problem*, *Appetite* (fixed time budget rather than estimate), *Solution* (rough sketch), *Rabbit Holes* (known traps), and *No-Gos* (explicit exclusions).
- **RFCs / Technical Design Docs (e.g., Rust RFCs, Kubernetes KEPs):** Context, goals and **non-goals**, proposed architecture, alternatives considered (including "do nothing"), risks/mitigations, rollout/rollback, and observability.

**Where they agree:**
1. **Problem before solution:** Separate *why* and *what outcome* from *how to build it* (PRDs, Job Stories, Shape Up, GitHub feature forms).
2. **Explicit boundaries (non-goals / out of scope):** Vital to stop scope creep (PRDs, RFCs, Shape Up No-Gos).
3. **Verifiable success criteria:** Every standard demands testable verification before work starts (ISO 29148 verification methods, INVEST "Testable", DoR Given/When/Then, PRD KPIs).
4. **Reproducibility for defects:** Bug standards universally prioritize steps to reproduce and observed vs. expected behavior (Bettenburg et al. 2008; Chaparro et al. 2017).

**Where they differ:**
- **Who owns the solution:** PRDs, User/Job Stories, and feature forms keep implementation open; RFCs/Design Docs specify architecture before coding.
- **Granularity & timing:** ISO 29148 and RFCs front-load rigor for high-risk or system-level work; User Stories treat tickets as placeholders for conversation; Shape Up shapes upfront to eliminate mid-cycle unknowns, whereas XP/Scrum resolve unknowns dynamically via time-boxed Spikes.
- **Persona vs. context:** User Stories anchor on user roles; Job Stories drop roles in favor of situational triggers.

---

## 2. Change Request Categories in Practice

Issue trackers converge on a small set of schemes:

| Scheme / Platform | Built-in Categories | Prevalence & Practice |
| :--- | :--- | :--- |
| **Triad** (Shortcut / formerly Pivotal-style) | **Feature, Bug, Chore** | Very common in product-led agile teams; separates user value, defects, and maintenance. |
| **Hierarchical Enterprise** (Jira) | **Epic, Story, Task, Bug, Sub-task** (+ custom Spike) | Dominant in enterprise/Scrum orgs (exact market-share % `UNVERIFIED`). |
| **Code-centric** (GitHub Issues & Projects) | Basic **Task, Bug, Feature** + YAML Forms + Labels (`kind/*`) + **Discussions** | Standard in OSS; large repos add RFC/Enhancement and route questions/ideas to Discussions. |
| **Flat + Labels** (Linear) | Flat **Issue** + `type/bug`, `type/feature`, `type/chore`, `type/spike` + Templates | Increasingly popular in small, fast engineering teams; avoids rigid schema overhead. |
| **Exploration / Unknowns** (XP, SAFe, OSS) | **Spike** (Technical / Functional), **Discovery**, **RFC**, **Discussion** | Standard way to model *"I don't know yet what I want"* without polluting delivery velocity. |

**Which categories deserve separate forms (because they require different inputs):**
1. **Bug (Defect):** Needs *observed vs. expected behavior*, *reproduction steps*, and *evidence* (screenshots/logs/errors). Asking a bug reporter for "proposed solution" wastes time.
2. **Feature (New capability / behavior change):** Needs *problem/situation*, *desired outcome*, *examples/mockups*, and *out of scope*. Asking for "steps to reproduce" makes no sense.
3. **Change / Chore (Maintenance, copy/UI tweak, refactor, dependency/config update):** Needs *current state*, *target state*, and *what must remain unchanged* (invariants). Much lighter than a feature.
4. **Explore / Discovery ("I do not know yet what I want"):** Modeled on XP/SAFe **Spikes**, **Discovery** tickets, and **RFCs**. Its output is *knowledge or options*, not merged production code. It needs *the question/problem to investigate*, *decision to unblock*, and *desired deliverable* (options memo, prototype, feasibility check) rather than acceptance criteria for a PR.

Keeping more than 4–5 categories rarely helps: sub-distinctions like "epic vs. story" or "refactor vs. chore" are better handled via size/labels inferred during triage than separate human forms.

---

## 3. Fields & Attributes: Per Category and Cross-Category

Evidence from empirical studies shows a sharp divide between **high-value narrative fields** and **noisy administrative metadata**:
- **Bettenburg et al. (FSE 2008, Apache/Eclipse/Mozilla):** Developers ranked **steps to reproduce** #1 (~82% called it critical), followed by stack traces, test cases, and observed vs. expected behavior. Standard mandatory fields (product, component, hardware, OS) were frequently rated low-importance or filled inaccurately.
- **Chaparro et al. (2017):** Across thousands of bug reports, **observed behavior** appeared in 93.5%, **steps to reproduce** in only 51.4%, and **expected behavior** in only 35.2%—missing S2Rs and EB were major resolution bottlenecks.
- **Herraiz et al. (MSR 2008, Eclipse):** Eclipse's 7-level severity field overlapped heavily in actual resolution outcomes; simplifying to fewer tiers reduces noise without losing triage signal.

### A. Shared / Cross-Category Attributes

| Attribute | What It Holds | Req / Opt | Who Fills It | Evidence / Rationale |
| :--- | :--- | :--- | :--- | :--- |
| **Title & ID** | Short summary + unique tracking key | Req | Owner (title); Pipeline (ID) | Traceability (ISO 29148). |
| **Category / Type** | `bug` / `feature` / `change` / `explore` | Req | Owner chooses template; AI validates | Routes to the right form and workflow steps (GitHub Forms). |
| **Priority / Urgency** | Business scheduling order (e.g., Now / Next / Later) | Opt (default: Normal) | **Owner** (business urgency) | Only the owner knows business urgency; keep to 3 coarse tiers to avoid Herraiz 2008 label noise. |
| **Severity** | Technical impact (crash/data loss vs. cosmetic) | Opt / Auto | **AI triage** (from impact + repo) | Human-assigned severity is empirically subjective and inflated (Herraiz 2008; severity reliability studies). |
| **Size / Appetite** | Effort/complexity tier (XS/S/M/L) or owner's appetite | Opt | **AI triage** (size); **Owner** (optional appetite cap) | Non-coders cannot estimate code size; Shape Up "Appetite" captures how much effort the problem is worth. |
| **Risk** | Blast radius (auth, billing, data schema, rollback difficulty) | Auto | **AI triage + Planner** | Non-coders miss hidden architectural risk; drives optional steps (extra review, E2E tests). |
| **Affected Area** | User-visible screen/workflow vs. code modules/files | Opt (user area) / Auto (code) | **Owner** (screen/feature name); **AI** (files/modules) | Bettenburg 2008 found reporters often misidentify internal components; repo map + AI locates files reliably. |
| **Links & Attachments** | Screenshots, mockups, error logs, URLs, related tickets | Opt | **Owner** (visuals/logs); **AI** (past similar tickets/notes) | Bettenburg 2008 notes screenshots help GUI bugs; logs/stack traces drastically narrow search space. |
| **Constraints** | Business, UX, budget, legal, or compatibility rules | Opt | **Owner** (business/UX); **AI** (project instructions/tech constraints) | ISO 29148 & OpenAI/Anthropic guides: explicit constraints prevent unwanted rewrites. |
| **Out of Scope (Non-Goals)** | What must *not* be changed or built now | Opt (strongly prompted on features) | **Owner** (business scope) + **AI Planner** (refined & confirmed) | Universal consensus across PRDs, RFCs, and Shape Up No-Gos to stop scope creep. |
| **Acceptance Criteria + Test Level** | Numbered, binary verifiable checks (`unit` / `smoke` / `e2e`) | Req before coding | **Owner** gives plain-English "done"; **AI Planner** drafts formal ACs; **Owner approves** | ISO 29148 verifiability, INVEST, DoR; Claude Code & OpenAI guides emphasize runnable pass/fail verification. |

### B. Category-Specific Fields

| Category | Field | Holds | Req / Opt | Owner vs. Engineer vs. AI | Evidence |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Bug** | Observed Behavior | What actually happened + exact error text | Req | **Owner** | Present in 93.5% of reports; baseline diagnostic signal (Chaparro 2017). |
| **Bug** | Expected Behavior | What should have happened instead | Req | **Owner** | Missing in 64.8% of free-text reports; essential to define the fix (Chaparro 2017). |
| **Bug** | Steps to Reproduce | Numbered actions + frequency (always/sometimes) | Req | **Owner** (plain steps); **AI** turns into repro test | Ranked #1 by ~82% of developers (Bettenburg 2008); missing in ~48.6% without prompting (Chaparro 2017). |
| **Bug** | Environment / Version | OS, browser, app version, stack trace | Opt | **Owner** (if visible); **AI / harness** captures git SHA/env automatically | Bettenburg 2008: users struggle to supply stack traces and misreport env fields; automate where possible. |
| **Feature** | Problem / Situation | Job-story style: *When [X], I struggle with [Y], so I want [Z]* | Req | **Owner** | Prevents premature solution bias (Intercom Job Stories; Cagan PRDs; GitHub feature forms). |
| **Feature** | Desired Outcome / Rough Idea | Plain-English description or sketch of the end state | Req | **Owner** | Grounds the planner without forcing technical design. |
| **Feature** | Edge Cases / Examples | Concrete sample inputs, user flows, or "what if" cases | Opt | **Owner** (1–2 examples); **AI Planner** expands | Pulls spec toward concrete reality; feeds acceptance tests. |
| **Change / Chore** | What to Change (Current → Target) | Exact behavior, text, setting, or flow to update | Req | **Owner** | Compact framing avoids feature-form overhead for small edits. |
| **Change / Chore** | Must Keep Working (Invariants) | Existing behaviors that must not break | Opt | **Owner** + **AI** (existing tests) | Prevents regressions on small changes. |
| **Explore** | Question / Goal | What uncertainty or idea needs clarifying | Req | **Owner** | Matches XP/SAFe Spike definition: produce knowledge, not code. |
| **Explore** | Decision Needed & Output Format | E.g., "Compare 2–3 options with pros/cons and effort" | Req | **Owner** (choice from defaults) | Keeps exploration bounded instead of open-ended rambling. |
| **Explore** | Known Context / Hunches | Constraints, inspiration links, things already ruled out | Opt | **Owner**; **AI** adds codebase feasibility & memory notes | Prevents re-treading rejected ideas (RFC Alternatives Considered). |

---

## 4. Human vs. AI Division of Labor & Structured Form Evidence

**Division of labor:**
- **Human (non-coder owner) fills in only what cannot be inferred from the repository:** intent/problem ("why"), observable symptoms and steps, concrete examples/screenshots, business priority/appetite, business constraints, and final approval of the spec/ACs.
- **AI steps infer and enrich everything derivable from code, git, and memory:** type validation, technical severity, size/complexity, risk flags, affected files/modules (via repo map), architectural constraints (via project instructions), similar past changes/notes, formal numbered acceptance criteria mapped to `unit`/`smoke`/`e2e` levels, and optional pipeline steps to trigger.

**Evidence that structured forms help vs. free text:**
- Empirical MSR studies—including **Li et al.** (*"To Follow or Not to Follow: Understanding Issue/Pull-Request Templates on GitHub"*) and related template-mining studies—show structured templates consistently **reduce clarification comment rounds and back-and-forth discussion**, improve initial completeness, and correlate with **faster triage/resolution** compared with blank free-text issues.
- Chaparro et al. (2017) demonstrate that without explicit prompts, reporters omit expected behavior (~65% of the time) and reproduction steps (~49% of the time).

**When structured forms hurt:**
- **Form fatigue & abandonment:** Templates demanding >2 minutes of effort or technical jargon cause users to skip reporting or bypass to informal channels (GitHub issue-form best practices; MSR maintainer surveys).
- **Placeholder garbage ("malicious compliance"):** Li et al. found substantial non-compliance in templates—users delete sections or type `"n/a"`, `"-"`, or `"just do it"` into over-enforced required fields.
- **Noisy metadata:** Enforcing technical dropdowns (component, OS, 7-level severity) on non-technical reporters yields inaccurate labels that mislead downstream automation (Bettenburg 2008; Herraiz 2008).

**Takeaway:** Keep owner-facing Markdown forms to **3–5 short required questions** in plain English, make everything else optional, and let AI fill all technical metadata.

---

## 5. Designing an Optimal Unified Prompt for AI Coding Agents

### Context Limits, Positional Bias, and "Context Rot"
Published measurements consistently show that **effective context length is far smaller than advertised window size**:
- **Lost in the Middle (Liu et al., 2023):** U-shaped attention curve—models retrieve reliably from the beginning and end of prompts but degrade sharply on middle content.
- **RULER (Hsieh et al., 2024):** Multi-hop tracing and aggregation collapse well below nominal context ceilings.
- **NoLiMa (Modarressi et al., 2025):** Removing literal lexical overlap caused **11 of 13 models** claiming 128K+ windows to drop below **50% of their short-context baseline at just 32K tokens** (e.g., GPT-4o dropped from 99.3% to 69.7%).
- **Context Rot (Chroma, July 2025, 18 frontier models):** Accuracy degrades continuously as input tokens grow, well before window overflow. **Topically related distractors** (similar vocabulary, wrong facts—exactly what careless RAG/memory recall injects!) and low semantic similarity sharply amplify errors.
- **Anthropic's *Effective Context Engineering* (Sept 2025):** Frames attention as a finite budget; goal is the **smallest possible set of high-signal tokens**, plus compaction, tool-result clearing, structured notes, and sub-agent isolation.
- **`AGENTS.md` / `CLAUDE.md` empirical studies (2025–2026 arXiv, incl. ETH Zurich):** Bloated repository instruction files cause **over-exploration**, increase token/inference cost by **20%+**, and yield **neutral or slightly lower task success**. Direct prescriptive rules outperform conditional phrasing; keep repo instructions strictly to non-inferable facts (build/test commands, project quirks), enforcing hard prohibitions deterministically via hooks/permissions rather than prompt text.

### Official Vendor Guidance & Where Vendors Disagree

| Dimension | Anthropic (Claude 4+ / Claude Code) | OpenAI (GPT-4.1 / GPT-5 / o-series / Codex) | Google (Gemini 2.5 / 3) | Disagreement / Synthesis |
| :--- | :--- | :--- | :--- | :--- |
| **Context vs. Task Order** | Long docs/context at **top**, task/query at **bottom** (internal tests: up to 30% lift on multi-doc tasks). | GPT-4.1 guide: instructions at **both beginning AND end** best; if once, **above** context beats below. | Context/reference data **first**, task **last** with anchoring cue (*"Based on the information above..."*). | **Direct disagreement** on single-placement order. **Best multi-vendor pattern:** brief goal/role header at **top**, bounded context in **middle**, full task + ACs + constraints + output format at **bottom**. |
| **Markup & Delimiters** | Strongly prefers semantic **XML tags** (`<context>`, `<instructions>`, `<example>`). | GPT-4.1 guide: **Markdown** headers/lists first; **XML** also strong for nested docs (`<doc id=...>`). | Clear text separators (`###`), XML tags, or PTCF framing. | **Low conflict:** Use **XML tags for outer section boundaries** (context vs. task vs. memory) and **Markdown inside** each section. |
| **Reasoning / CoT** | Avoid manual `<scratchpad>` / "think step by step" when extended thinking is enabled; avoid overprompting. | Reasoning models (o1/o3): explicitly **discourage** manual "think step by step." | Let native thinking handle routine logic; use explicit steps only for complex multi-step constraints. | **Convergence in 2025–2026:** Drop boilerplate "think step by step" from unified prompts; tune API reasoning effort per step instead. |
| **Few-Shot Examples** | Strongly recommended (3–5 diverse examples) for strict formats/schemas. | Reasoning models: try **zero-shot first**; add examples only if output format fails. | Strongly recommended (3–5 shots) for consistency and format. | **Disagreement:** Include 1–2 concise examples *only* for structured outputs (e.g., spec/review schema), not for open-ended coding. |
| **Constraints & Scope** | Prefer **positive framing** ("what to do instead of what not to do") + explain *why*; enforce hard bans deterministically. | Explicit constraints ("what must not change") + literal instruction-following + persistence cues if model stops early. | Direct, unambiguous constraints and format specs. | Combine both: state **positive target behavior + rationale**, keep a short **Out of Scope / Do Not Change** list, and enforce hard safety rules via tool permissions/hooks. |

### High-Performing Unified Prompt Components (Coding Agents)
Across OpenAI's coding-agent contract (Context → Goal → Constraints → Verification → Receipt) and Anthropic's Claude Code guidance:
1. **Tight, filtered context:** Repo map (pointers/symbols, not full files), lean project instructions, top 2–3 *relevant* memory notes/past changes (drop weak matches to prevent distractor rot). Let agents read full files on demand.
2. **Explicit Acceptance Criteria + runnable verification:** Numbered binary checks naming exact test commands (`unit` / `smoke` / `e2e`)—gives agents a deterministic pass/fail loop.
3. **Explicit Out-of-Scope block:** Prevents drive-by refactors and scope drift.
4. **Structured Receipt / Output Contract:** Exact artifact expected from the current stage (spec, patch + test log, or review verdict).

---

## 6. Prompt Optimization Over Time & Open-Source Tools

### Techniques & Statistical Reality for Low-Volume Pipelines
1. **Prompt Versioning (Git or Registry):** Treat templates like code—version every change, tag every run with `(form_version, prompt_version, model, tokens, retries, first_pass_success)`.
2. **Online A/B Testing:** Fails at low volume. With only a few tasks per month (e.g., 10–30 runs/month), detecting even a 15–20% lift in a binary metric (`first_pass_success`) requires dozens to hundreds of samples per arm—taking quarters while models and the codebase drift underneath.
3. **Offline Regression Evaluation Sets:** Far better for low-N pipelines. Replay a curated set of 10–30 frozen historical tasks (especially past failures) against prompt v1 vs. v2 and compare pass rate + token cost.
4. **LLM-as-a-Judge:** Useful for subjective stages (spec clarity, review quality), but **Zheng et al. (2023, MT-Bench)** documented systematic **position, verbosity, style, and self-enhancement biases**. Practitioners (**Hamel Husain / Shreya Shankar**) advise replacing 1–5 Likert scales with **decomposed binary pass/fail checks + short written rationales**, which lowers variance and needs fewer samples—and whenever possible, prefer deterministic checks (tests, linters, schema validators) over LLM judges.
5. **Error Analysis & Reflective Meta-Prompting:** Inspect failure traces (where retries or review rejections happened), classify failure modes (missing form info vs. bad context retrieval vs. prompt ambiguity), and propose targeted template edits—either manually or via reflective optimizers (e.g., GEPA).

### Open-Source Prompt Optimization & Evaluation Tools (2026)

| Tool / Engine | What It Optimizes / Does | Requirements (Data, Metric, Calls) | License & Activity (2026) | Fit for This Small Pipeline? |
| :--- | :--- | :--- | :--- | :--- |
| **Promptfoo** | CLI/CI prompt evaluation, regression matrices, LLM-as-judge, red-teaming | Small YAML test suite (5–30+ cases), deterministic or judge assertions; low call count (1× per case/variant) | **MIT**; very active (acquired by OpenAI early 2026; remains OSS & vendor-agnostic) | **Strong fit.** Ideal for versioned regression testing of triage/spec/prompt-assembly steps on a single PC. |
| **DSPy (`stanfordnlp/dspy`)** — *BootstrapFewShot / MIPROv2 / GEPA* | Modular LM programs: instructions + few-shot demos | `BootstrapFewShot`: ~10–20 examples. `MIPROv2`: **50–200+ examples**, Optuna Bayesian search, often **10k–25k+ calls** on multi-module apps. `GEPA`: **20–100 examples**, trace-based text feedback, up to 35× fewer rollouts than RL | **MIT**; ~39.4k GitHub stars, very active | **Partial fit.** `MIPROv2` is too data/call-heavy for end-to-end coding runs. **`GEPA`** fits well *once* 20+ logged traces accumulate—best applied to cheap stages (triage/context-filter), not full coding loops. |
| **GEPA (`gepa-ai/gepa`)** | Standalone Genetic-Pareto reflective prompt/agent evolution (ICLR 2026) | 20–100 examples + metric returning score + textual failure trace; far fewer rollouts than RL/MIPROv2 | Open-source (exact standalone SPDX `UNVERIFIED`; MIT inside DSPy); rapidly growing in 2026 | **Conditional fit** for cheap pipeline stages (triage/spec) or periodic offline reflection once ≥20 traces exist. |
| **Opik (`opik-optimizer` by Comet)** | Tracing, prompt versioning + `MetaPromptOptimizer`, `Evolutionary`, `GepaOptimizer`, `FewShotBayesian`, `HRPO` | Eval dataset + scoring metric; `MetaPrompt`/`HRPO` work on smaller sets, `Evolutionary`/`Bayesian` need more trials | **Apache 2.0**; thousands of stars, active | **Good optional fit** if you want local tracing + built-in reflective optimizers (`MetaPrompt`/`HRPO`/`GEPA`) in one stack. |
| **Langfuse** | Production tracing, prompt registry/versioning, trace-linked evals | Runtime logs/traces (no APO optimizer built in) | **MIT**; very active (structurally partnered/acquired with ClickHouse; self-hostable) | **Optional fit** for dashboards/tracing; heavier than needed if SQLite/JSONL + Git already logs runs on one Windows PC. |
| **TextGrad (`zou-group/textgrad`)** | Textual "backpropagation" through LLM computation graphs | Iterative LLM critique/update calls per step; metric/feedback signal | **MIT**; ~3.8k stars, active | **Weak fit.** Designed for differentiable graph optimization; overkill for headless multi-agent CLI prompts with few monthly runs. |
| **PromptWizard (`microsoft/PromptWizard`)** | Iterative critique-and-synthesize instruction + few-shot optimization | Labelled task dataset + evaluator; multi-round dual-LLM calls | Microsoft OSS + CLA (exact SPDX `UNVERIFIED`); ~4.0k stars | **Weak fit.** Built for benchmark/dataset-scale prompt synthesis rather than low-N end-to-end coding agents. |
| **AdalFlow** | PyTorch-like modular library for auto-optimizing prompts/RAG | Dataset + pipeline metric + iterative optimizer calls | **MIT** (exact 2026 star count/velocity `UNVERIFIED`) | **Weak fit.** Requires rewriting pipeline logic into its framework. |
| **Promptim (`hinthornw/promptimizer`)** | Dataset-driven iterative prompt rewriter | LangSmith-coupled datasets + evaluators | **MIT**; ~700+ stars, experimental | **Poor fit.** Tightly coupled to LangSmith; experimental. |

---

## 7. Concrete Recommendation for This Pipeline

### 1. Categories (4 Markdown Form Templates)
Keep exactly **4 types**—no more:
1. **`bug`** — something is broken.
2. **`feature`** — new capability or meaningful workflow addition.
3. **`change`** — small tweak, copy/UI adjustment, config/chore, or cleanup.
4. **`explore`** — *"I don't know yet what I want"* (outputs a short options/feasibility brief + recommended next form, **never** goes straight to coding/PR).

### 2. Fields: Owner Form vs. AI-Enriched Metadata

**Shared owner fields (all 4 forms — keep total completion ≤ 2 minutes):**
- `Title` *(req)*
- `Priority` *(opt, default `normal`: `urgent` / `normal` / `low`)*
- `Constraints / Out of Scope` *(opt, 1–3 bullets of "must keep / do not touch")*
- `Links / Attachments` *(opt: screenshots, logs, URLs)*

**Category-specific owner fields:**
- **`bug`:** `What happened` *(req)*, `What should happen` *(req)*, `Steps to reproduce + how often` *(req)*.
- **`feature`:** `Problem & situation ("When..., I struggle with...")` *(req)*, `Desired outcome` *(req)*, `1–2 concrete examples` *(opt)*.
- **`change`:** `Current → Target state` *(req)*, `What must keep working` *(opt)*.
- **`explore`:** `Question / goal to clarify` *(req)*, `Decision needed` *(req, e.g., pick approach / feasibility / rough effort)*.

**Fields AI steps add (never ask the non-coder owner for these):**
- **Cheap Triage Model:** validates `type`, assigns `severity` (3 tiers: high/med/low), `size` (S/M/L), `risk` (low/med/high + reason), and `optional_steps` (e.g., skip deep review on low-risk `S`, require E2E on high-risk).
- **Context Assembler:** maps to `affected_files` (compact repo map pointers, not raw file dumps), injects lean non-inferable project instructions, and retrieves at most **2–3 high-relevance** memory notes / past similar changes (strict similarity threshold to prevent distractor rot).
- **Planning Model:** produces numbered **Acceptance Criteria** (binary pass/fail), each tagged `[unit]`, `[smoke]`, or `[e2e]`, plus explicit **Non-Goals** and **Test Commands** for owner approval.

### 3. Unified Prompt Structure (Cross-Vendor Safe)
Use **XML tags for outer sections** and **Markdown inside**, bracketing context with a top goal header and bottom instructions (reconciling Anthropic, OpenAI, and Google guidance):

```xml
<task_summary>
  ID, Type, Priority, Size, Risk, One-sentence Goal (anchors attention at top)
</task_summary>

<context>
  <project_instructions>Lean, non-inferable build/test/architecture rules only</project_instructions>
  <repo_map>Relevant module/file pointers only (read full files via tools)</repo_map>
  <recalled_memory>At most 2–3 high-signal past notes/changes (omit weak hits)</recalled_memory>
</context>

<change_request>
  Normalized owner form fields + attachments/log pointers
</change_request>

<specification>
  Approved Plan Summary, Numbered Binary Acceptance Criteria ([unit]/[smoke]/[e2e]),
  Explicit Out-of-Scope / Do-Not-Change list, Positive Constraints (+ rationale)
</specification>

<stage_instructions>
  Current step role (Plan / Implement / Review), runnable verification commands,
  and exact output receipt schema (no boilerplate "think step by step")
</stage_instructions>
```

Keep static injected context lean (target well under ~15–20K tokens before agent tool reads) so agents avoid context rot and over-exploration. Enforce absolute safety boundaries (e.g., protected files/secrets) via CLI/harness permissions, not prompt prose.

### 4. Low-Volume Optimization Loop (Form + Unified Prompt)
Do **not** run live A/B tests or 10k-call Bayesian optimizers (`MIPROv2`) on end-to-end coding runs. Instead:
1. **Log structured failure causes** on every run alongside `(form_ver, prompt_ver, model, tokens, retries, first_pass_success)`: tag every retry or review rejection with one root cause (`missing_owner_info`, `wrong_triage`, `context_noise`, `ambiguous_ac`, `agent_error`).
2. **Monthly human-in-the-loop reflection (5–15 runs):** Group failure tags. If `missing_owner_info` repeats, refine a form prompt/placeholder (never add a field unless it would have prevented ≥2 real failures). If `context_noise` repeats, tighten retrieval cutoffs or trim project instructions.
3. **Offline regression gate with Promptfoo (MIT):** Freeze 15–30 real past tickets (especially past failures) as a local Promptfoo suite testing the cheap **triage**, **context-filter**, and **spec-generation** stages with binary assertions + token-budget caps before merging prompt-template edits in Git.
4. **Graduate to reflective APO selectively:** Once you have ≥20–30 logged traces with textual failure diagnostics, run **GEPA** (via DSPy or standalone) *only* on the cheap, fast triage/spec stages—never directly on expensive full-codebase agent loops.

---

## Sources

> All sources below were surfaced via `search_web` grounding; raw pages could not be directly opened in this environment, so verbatim quotes are omitted (`UNVERIFIED`).

- **ISO/IEC/IEEE 29148:2018** (superseding IEEE 830-1998) — Systems and software engineering: Life cycle processes — Requirements engineering (via `ieee.org`, `reqview.com`, `modernrequirements.com` in `search_web`).
- **GitHub Docs — Issue Forms & Templates** (`.github/ISSUE_TEMPLATE/`, `config.yml`, `blank_issues_enabled`) (via `github.com` in `search_web`).
- **Bettenburg, N., Just, S., Schröter, A., Weiss, C., Premraj, R., & Zimmermann, T. (FSE 2008)** — *"What Makes a Good Bug Report?"* (via `thomas-zimmermann.com`, `computer.org` in `search_web`).
- **Herraiz, I., Germán, D. M., González-Barahona, J. M., & Robles, G. (MSR 2008)** — *"Towards a Simplification of the Bug Report Form in Eclipse"* (via `semanticscholar.org`, `researchgate.net` in `search_web`).
- **Chaparro, O. et al. (2017)** — *"Detecting Missing Information in Bug Descriptions"* (OB 93.5%, S2R 51.4%, EB 35.2%) (via `github.io`, `arxiv.org` in `search_web`).
- **Li, Y. et al.** — *"To Follow or Not to Follow: Understanding Issue/Pull-Request Templates on GitHub"* (via `github.io`, `researchgate.net` in `search_web`).
- **Basecamp — *Shape Up*** (Problem, Appetite, Solution, Rabbit Holes, No-Gos) (via `basecamp.com` in `search_web`).
- **Mountain Goat Software (Mike Cohn) / Intercom / Atlassian / Linear / Shortcut / GitHub** — User Stories & INVEST, Job Stories, DoR, PRDs, and issue-type schemes (via `mountaingoatsoftware.com`, `atlassian.com`, `linear.app`, `github.com` in `search_web`).
- **Liu, N. F. et al. (2023)** — *"Lost in the Middle: How Language Models Use Long Contexts"* (via `arxiv.org` in `search_web`).
- **Hsieh, C.-P. et al. (2024)** — *"RULER: What's the Real Context Size of Your Long-Context Language Models?"* (via `github.io`, `researchgate.net` in `search_web`).
- **Modarressi, A. et al. (2025)** — *"NoLiMa: Long-Context Evaluation Beyond Literal Matching"* (via `arxiv.org` in `search_web`).
- **Hong, K., Troynikov, A., & Huber, J. (Chroma, July 2025)** — *"Context Rot: How Increasing Input Tokens Impacts LLM Performance"* (via `trychroma.com`, `github.com` in `search_web`).
- **Anthropic (Sept 2025 & Docs)** — *"Effective Context Engineering for AI Agents"*, Claude 4+ Prompting Best Practices, Long Context Tips, and Claude Code Best Practices (via `anthropic.com`, `claude.com` in `search_web`).
- **OpenAI Cookbook & Docs** — *GPT-4.1 Prompting Guide*, *Reasoning Models (o1/o3) Prompting Guide*, *GPT-5 / Codex Prompting Guidance* (via `openai.com`, `github.com` in `search_web`).
- **Google Gemini Official Prompt Design Strategies** (Gemini 2.5 / 3 context order & prompting) (via `google.com` in `search_web`).
- **2025–2026 Empirical Studies on `AGENTS.md` / `CLAUDE.md`** (incl. ETH Zurich evaluation & instruction-compliance studies) (via `arxiv.org`, `agents.md`, `infoq.com` in `search_web`).
- **Zheng, L. et al. (2023)** — *"Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena"* & **Hamel Husain** — Binary vs. Likert evals (via `hamel.dev` in `search_web`).
- **Open-Source Optimization & Eval Repositories** — DSPy (`stanfordnlp/dspy`, `dspy.ai`), GEPA (`gepa-ai/gepa`, ICLR 2026 `arxiv.org`), Promptfoo (`github.com`), Opik (`comet-ml/opik` / `opik-optimizer`, `comet.com`), Langfuse (`langfuse.com`), TextGrad (`https://github.com/zou-group/textgrad`), PromptWizard (`https://github.com/microsoft/PromptWizard`), Promptim (`https://github.com/hinthornw/promptimizer`), AdalFlow (via `search_web`).
