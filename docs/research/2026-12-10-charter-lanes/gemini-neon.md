> **Tooling Disclosure:** In this environment, only `search_web` (which returns search-grounded summaries and redirect links) is available; direct URL fetching is blocked by environment policy (`run_command` denied; no browser or fetch tool is present). Because **no web pages could be directly opened**, this report includes **zero opened-page verbatim quotes** rather than fabricating them from snippets. Findings below synthesize search-grounded summaries of primary standards, repositories, docs, and papers; specific figures or claims that could not be verified by opening the primary page are marked `UNVERIFIED`.

---

# Pre-Implementation Charter Design for an Automated AI Delivery Pipeline

## 1. Professional Standards and Spec-Driven Practice

Across traditional requirements engineering, agile product practice, and 2025–2026 Spec-Driven Development (SDD) kits for AI agents, pre-implementation specs converge on **observable behavior and scope boundaries**, while diverging sharply on **ceremony, artifact count, and whether the spec outlives the change**.

### Classical and Agile Foundations
* **ISO/IEC/IEEE 29148** defines nine quality criteria for individual requirements—*necessary, appropriate, unambiguous, complete, singular, feasible, verifiable, correct, conforming*—plus set-level qualities (*complete, consistent, feasible, traceable*) and four verification methods (*inspection, analysis, demonstration, test*).
* **Scrum Guide (Definition of Done vs. Acceptance Criteria):** The *Definition of Done (DoD)* is a universal quality bar applied to every Increment (e.g., tests pass, reviewed, shippable). *Acceptance Criteria (AC)* are unique to one backlog item and define its specific behavioral boundaries.
* **BDD / Gherkin (Cucumber):** Uses *Given / When / Then* scenarios as shared "living documentation" written declaratively around business rules rather than UI mechanics.
* **EARS (Easy Approach to Requirements Syntax, Alistair Mavin, 2009):** Constrains natural language into five clause templates: Ubiquitous (`The <system> shall...`), Event-driven (`WHEN`), State-driven (`WHILE`), Unwanted behaviour (`IF...THEN`), and Optional feature (`WHERE`).
* **Specification by Example (Gojko Adzic):** Replaces abstract prose with concrete, realistic input/output examples agreed collaboratively, turning them into executable acceptance checks.
* **PRDs, Design Docs, and Pitches:**
  * *Atlassian PRD:* Metadata, Objective/Background, Success Metrics, Assumptions, Requirements/User Stories, UX/Design, Out of Scope, Open Questions.
  * *Google Design Docs (Malte Ubl):* Context & Scope, **Goals and Non-Goals** (things that *could* reasonably be goals but are deliberately excluded), Actual Design & trade-offs, Alternatives Considered, Cross-Cutting Concerns.
  * *Basecamp Shape Up Pitch:* Problem, Appetite (fixed time budget, not estimate), Macro Solution, **Rabbit Holes**, and **No-Gos**.
  * *Amazon PR-FAQ:* 1-page customer Press Release + External/Internal FAQs (~6 pages max, `UNVERIFIED` exact internal rule).

### Spec-Driven Development Kits for AI Agents (2025–2026)
Birgitta Böckeler (on *martinfowler.com*) groups SDD tools into **spec-first** (spec guides one task), **spec-anchored** (maintained as living docs), and **spec-as-source** (spec compiles into code):

| Kit | Primary Artifacts & Typical Sections | Notable Mechanism | Reported Friction (`UNVERIFIED` exact metrics) |
| :--- | :--- | :--- | :--- |
| **GitHub Spec Kit** | `.specify/memory/constitution.md`, `spec.md` (User Stories, Given/When/Then Acceptance Scenarios, Functional Requirements with MUST/SHOULD/COULD, `NEEDS CLARIFICATION`), `plan.md`, `tasks.md` | Explicit `/speckit-clarify` phase; `NEEDS CLARIFICATION` markers gate planning | Can emit ~800+ lines of planning artifacts per feature; heavy review load |
| **Amazon Kiro** | `.kiro/specs/<feature>/`: `requirements.md` (or `bugfix.md`), `design.md`, `tasks.md`; steering files (`product.md`, `tech.md`) | User stories paired with **EARS** acceptance criteria; Quick Spec option | Minor tasks can expand into dozens of verbose criteria (Böckeler critique) |
| **OpenSpec** (`@fission-ai/openspec`) | `openspec/changes/<change>/`: `proposal.md` (`# Why`, `# What Changes`, `# Impact`), `requirements.md`, `tasks.md` | Brownfield **delta specs** (`ADDED`/`MODIFIED`/`REMOVED`); Explore → Propose → Apply → Archive | Lighter (~250 lines), but still risks spec-to-code drift |
| **BMAD Method** | Multi-agent role outputs: `brief.md`, `prd.md`, `architecture.md`, `tasks.md` | Simulates Analyst, PM, Architect, Scrum Master, Dev, QA | High ceremony suited to large projects, heavy for single changes |
| **Tessl** | Spec-as-source component files: Component Identity, Typed Inputs/Outputs, Behavioral Invariants, Test Scenarios | Treats specs as primary editable source | Demands strict discipline to avoid spec/code divergence |

### Agreement vs. Disagreement
* **Broad agreement:** Separate *what/why* (behavior and boundaries) from *how* (technical plan); state **Out of Scope / Non-Goals** explicitly; make every criterion singular and verifiable; surface ambiguities before planning.
* **Key disagreements:** (1) Whether to use **EARS** (Kiro) vs. **Given/When/Then** (Spec Kit, Cucumber) vs. **rule checklists**; (2) Whether specs live as **per-change deltas** (OpenSpec, Charter-committed-with-change) or permanent system sources (Tessl); (3) How much upfront ceremony pays off—2025–2026 practitioner reports note a "proportionality rule" where heavy multi-file SDD doubles token/review cost on small changes without improving quality (`UNVERIFIED` quantitative effect size).

---

## 2. Acceptance Criteria Styles Compared

| Style | Clarity & Ambiguity | Non-Coder Readability | AI Authoring & Test Generation | Primary Failure Modes |
| :--- | :--- | :--- | :--- | :--- |
| **Plain numbered statements** | Variable; prone to vague adjectives ("fast", "clean") and bundled clauses | High when short; easy to skim | Easy to write, but underspecified triggers cause AI to guess edge cases | Ambiguity, missing failure paths, compound requirements violating ISO 29148 *singularity* |
| **Given / When / Then (Gherkin)** | High for workflows; poor for global invariants and NFRs | Very high—reads like a user narrative | Strong syntactic compliance (abundant training data), maps directly to BDD/E2E tests | **Imperative UI leakage** ("click `#btn`"), combinatorial explosion on field validations, multi-`When` chains, missing error/state boundaries |
| **EARS** (`WHEN` / `IF` / `WHILE` / `WHERE` + `SHALL`) | Very high; constrained temporal grammar enforces trigger → response | Low-to-moderate; "THE SYSTEM SHALL" feels robotic to non-coders | High parsing reliability; forces explicit unwanted-behavior (`IF`) clauses, mapping cleanly to unit/integration/property tests | Over-specification of internals; stakeholder tune-out during review |
| **Rule-oriented checklists** | Good for discrete constraints (limits, permissions, validation) | High for short lists | Cleanly translated to unit/validation assertions | "Endless list" bloat; loses state-transition and workflow context |
| **Concrete examples (SbE)** | Lowest semantic ambiguity—concrete inputs and outputs eliminate interpretation gaps | Highest; non-coders immediately spot wrong numbers or outcomes | Excellent for deterministic assertions and preventing silent LLM guessing | Incomplete alone—examples illustrate rules but rarely specify universal invariants or error handling |

### Key Takeaways for AI Pipelines
* **Why pure Gherkin often fails agents:** Search-summarized practitioner reports and LLM test-generation studies note that narrative Gherkin scenarios frequently omit negative paths, boundary states, and system invariants, leaving coding agents to invent error handling.
* **Why pure EARS fails non-coders:** EARS is optimal for machine-parseable precision, but robotic phrasing causes non-technical approvers to skim past subtle behavioral errors.
* **Emerging hybrid consensus:** Pair **concise trigger-outcome rules** (plain-English EARS logic—explicitly covering normal triggers *and* failure/edge cases, without stiff "THE SYSTEM SHALL" boilerplate) with **short concrete examples** (Specification by Example) where business rules, calculations, or edge cases could be misread. Avoid imperative UI scripts in all styles.

---

## 3. Test Levels and Non-Automatable Criteria

### Frameworks for Choosing Test Levels
* **Test Pyramid (Mike Cohn / Martin Fowler / Ham Vocke):** Broad base of fast, isolated **Unit** tests, smaller middle of **Integration / Service / Contract** tests, narrow top of **End-to-End (E2E)** UI tests (Google's classic 70/20/10 split is frequently cited, `UNVERIFIED` as a universal optimum).
* **Google Test Sizes (Google Testing Blog):** Classifies tests by *execution scope and resource constraints* rather than fuzzy names—**Small** (single process, no blocking I/O/network, milliseconds), **Medium** (local DB/multi-process), **Large** (full stack E2E). Mike Wacker's *"Just Say No to More End-to-End Tests"* (2015) warns against brittle, slow E2E suites.
* **Testing Trophy (Kent C. Dodds):** For UI/web apps, emphasizes static analysis at the base, unit tests for pure logic, the **widest layer at Integration** (highest ROI matching real user flows), and few E2E tests for critical paths.

**Practical mapping for this pipeline's fixed rule (`unit / smoke / end-to-end`):**
* **`unit`:** Pure calculations, parsing, validation rules, state transitions, error branches with no external I/O.
* **`smoke`:** Wiring, startup, CLI/API contract, DB/file persistence, or cross-module integration—fast checks proving components work together.
* **`end-to-end`:** Only critical user-visible workflows crossing real boundaries (browser/CLI/full pipeline); keep strictly minimal to avoid flakiness.

### Who Should Choose the Test Level: Charter Writer or Planner?
Traditional quality governance separates **behavior specification** (*what* must be true) from **test architecture** (*how* and at *what layer* to verify it), because picking `unit` vs. `smoke` depends on codebase boundaries that a technology-neutral spec shouldn't dictate.

However, because **this pipeline has already decided that each Charter AC names its test level**, the cleanest compromise is **provisional level tagging with Planner escalation rights**:
1. The Charter writer assigns a *minimum verification level* (`unit`, `smoke`, `end-to-end`, or `manual/check` where applicable) using simple domain cues (pure rule → `unit`; wiring/IO → `smoke`; full user journey → `end-to-end`)—keep it as a quiet tag (`[unit]`) so it does not clutter the owner's reading.
2. The Planner may **refine** the level if repo inspection proves a better fit (e.g., splitting one E2E AC into `unit` + `smoke`), **only upward in rigor or with logged rationale**, never silently dropping coverage.

### Handling Non-Functional and Non-Automatable Criteria
Following **ISO/IEC/IEEE 29148's four verification methods**, not every requirement fits `unit / smoke / end-to-end`:
* **Measurable NFRs (performance, security, accessibility):** Operationalize with explicit thresholds and attach to automated checks—e.g., latency benchmark (`smoke`), static security/dependency check (`unit`/static), automated accessibility rules like WCAG contrast/ARIA checks (`smoke`/`end-to-end`).
* **Subjective / visual / "feels right" criteria:** Never force fake brittle automation. Mark them explicitly as **`manual` (Inspection / Demonstration)** with a **concrete verification prompt** for the owner at PR review (e.g., *"Owner inspects rendered screenshot / runs app locally: layout has no clipped text at 1280px and matches existing spacing"*). Keep subjective items isolated in a short "Human Check" block so automated pipelines do not falsely fail or falsely pass them.

---

## 4. Traceability Across Tasks, Tests, and Cross-Vendor Review

### Standard Tracing Mechanics
Assign every acceptance criterion a **stable, immutable ID** (`AC-1`, `AC-2`, …) that never gets renumbered during edits (deleted IDs are retired, not reused):
* **Planner (`tasks.md`):** Each task lists the `AC-*` IDs it implements (many-to-many allowed, but zero orphan ACs and zero unmapped tasks unless marked housekeeping).
* **Tests:** Test names or comments/tags reference the exact ID (e.g., `test_ac1_rejects_expired_token`), enabling deterministic automated checks that every automatable `AC-*` has at least one passing test at its declared level.
* **Diff Review:** The cross-vendor reviewer receives the Charter, the diff, and the **test execution summary**, outputting a compact **AC-by-AC status table** (`PASS` / `FAIL` / `UNVERIFIED` + file:line or test name evidence).

### Empirical Evidence—and a Crucial Warning for AI Reviewers
* **Traceability helps prevent silent omissions:** Search-summarized 2026 planning benchmarks (*ReqPlan-Eval*, *Req2Test-Bench*) report that without explicit requirement-to-task/test grounding, LLMs produce fluent code and passing superficial tests while missing actual behavioral requirements (`UNVERIFIED` exact percentages: ~82% execution pass vs. ~33% behavioral adequacy cited in summary).
* **The "Detail Paradox" in LLM code review:** Empirical work by **Jin & Chen (ASE 2025 / Automated Software Engineering 2026)** on LLM requirement-conformance review found **systematic overcorrection**—reviewers falsely reject valid code as missing requirements—and paradoxically, forcing overly granular line-by-line explanations or speculative fix proposals *increased* false rejections (`UNVERIFIED` exact rates).
* **Pipeline implication:** Do **not** rely on text-only LLM-as-a-Judge review against the Charter. Pair `AC-*` traceability with **execution-backed evidence** (passing test outputs mapped to each `AC-*`). Require the cross-vendor reviewer to cite a **concrete failing scenario or missing code path** for any `FAIL` verdict—not hypothetical edge cases outside the Charter.

---

## 5. Open Questions, Assumptions, and Risks

### Preventing Models from Silently Filling Gaps
2024–2026 agent benchmarks (*Req2Test-Bench*, *FeatureLoop*, *Ambig-SWE*, *ICAE-Bench*) consistently show that RLHF-trained coding agents suffer from **next-token completion bias**: when specs are underspecified, models silently invent plausible defaults rather than pausing to ask, and early ungrounded assumptions compound across downstream steps.

### Practical Structure and Blocking Rules
Separate uncertainty into **three visually distinct buckets** so the non-coder owner knows immediately what requires a decision:
1. **Open Questions (Blocking):** Unresolved product or behavioral choices that materially affect user-visible outcomes, data safety, or scope. Borrow GitHub Spec Kit's explicit marker convention (`[BLOCKING]`). **Rule: Any open blocking question disables the `Approve` action** until the owner answers it (or explicitly defers it to Out of Scope).
2. **Assumptions (Defaulted, Overridable):** Low-stakes defaults the model chose to avoid interrogating the owner over trivia (e.g., *"Uses existing app theme and locale"*). Shown as a short bullet list right near approval so the owner can veto any wrong assumption with a one-line rejection note. Every assumption must declare **what happens if wrong** only when non-obvious.
3. **Risks & Unknowns (Non-Blocking Watchlist):** Up to 3 concrete things that could go wrong during implementation (inspired by Shape Up's *Rabbit Holes*—e.g., *"Third-party API rate limit unknown; may require retry"*), paired with a fallback or escalation trigger.

To stop silent gap-filling during Charter authoring, instruct the Charter model explicitly: *"If a user-visible behavior is not stated in the unified prompt or repo context, you MUST either list it under `Assumptions (confirm or override)` with a clear default, or under `Open Questions (blocks approval)` if two reasonable defaults would behave differently to the user."*

---

## 6. Length, Structure, and Readability for a Non-Coder Approver

### Evidence on Reading Behavior
* **Nielsen Norman Group (NN/g)** eye-tracking and browsing studies find that users read at most **~28%** of words on a page—with **~20%** being typical—scanning in an **F-shaped pattern** (top lines horizontally, a shorter second horizontal sweep, then down the left margin).
* **Review degradation with size:** Empirical code/spec review studies (dating to Cisco/SmartBear and reinforced in 2025–2026 SDD practitioner postmortems) show human inspection quality falls sharply past ~200–400 lines (`UNVERIFIED` exact threshold for prose specs). SDD kits that emit 800+ lines trigger skimming and rubber-stamping.

### Implications for a Terminal-Based Non-Coder Approver
* **BLUF (Bottom Line Up Front):** Put the **1–3 sentence Goal**, **Out of Scope / Non-Goals**, and **Blocking Questions / Assumptions** in the top ~25 lines (the first terminal screen). That aligns directly with the F-pattern's top bar.
* **Zero implementation jargon in the Charter:** No file paths, class names, SQL schemas, or library names unless the owner explicitly named them (those belong in the Planner's later plan).
* **What the non-coder approver should actually check** (display a 4-item prompt right above the `[A]pprove / [R]eject` input):
  1. *Does the Goal match what I asked for?*
  2. *Is anything important wrongly excluded under Out of Scope?*
  3. *Do the Acceptance Criteria (and examples) describe what I expect to see—including error cases?*
  4. *Are the Assumptions okay, and are all Open Questions resolved?*

---

## 7. Approval and Rejection Flow in Practice

### Approval Gates and Spec Locking
In SDD workflows (Kiro, Spec Kit, OpenSpec) and "SpecGate" patterns, approval is a **hard state transition**: once approved, the Charter is frozen (committed or hashed) before planning starts so coding agents cannot quietly rewrite requirements to match buggy code. If the Planner discovers an impossibility later, it must pause and propose a Charter amendment rather than silently drifting.

### Applying a Rejection Note: Targeted Edit vs. Full Rewrite
* **Prefer targeted edits by default.** Full rewrites destroy diff readability, introduce subtle regressions in clauses the owner already approved, and force the owner to re-read the entire document from scratch—a major driver of approval fatigue.
* **Revision mechanics:** Pass the current Charter + the owner's short rejection note to the Charter model with an instruction to **modify only the affected sections**, preserve unchanged `AC-*` IDs, check cross-section consistency (e.g., updating Out of Scope if a criterion moved), and output a **short "What Changed" diff summary** (3–5 bullets or unified diff) above the revised Charter in the terminal.
* **Change history:** Keep a compact `## Revision Log` (at the bottom, max 1 line per round: `v2: changed AC-3 timeout from 30s to 5s per owner note`) and commit the final approved version cleanly with the change. Full intermediate drafts can live in pipeline run logs rather than cluttering the committed Markdown.

### Rounds and Preventing Approval Fatigue / Rubber-Stamping
* **Typical rounds:** No rigorous empirical benchmark for single-owner SDD rounds was confirmed (`UNVERIFIED`), though practitioner guidance favors resolving major ambiguity upstream (your existing one-question-at-a-time clarifier) so Charter approval finishes in **1–2 rounds**. If a Charter hits **3 rejections**, the pipeline should pause and trigger a brief clarifying Q&A rather than looping blindly.
* **Anti-rubber-stamping safeguards:**
  1. **Proportionality (skip ceremony on trivial changes):** Use triage size/risk to scale the Charter—tiny maintenance/bug fixes get a micro-Charter (~15–30 lines, 2–3 ACs) instead of a full template.
  2. **Diff-only re-review:** On round 2+, highlight *only* changed lines first so the owner doesn't re-read boilerplate.
  3. **Active gate for assumptions/questions:** Require explicit resolution of `[BLOCKING]` questions; if Assumptions exist, prompt `[A]pprove (accepting N assumptions) / [R]eject with note / [Q]uestion`.

---

## 8. Concrete Recommendation for This Pipeline

### 1. Charter Markdown Sections (In Exact Order)
Front-load decision-critical content for terminal F-pattern scanning:

1. **Header metadata** (4 compact lines: `Change ID`, `Type`, `Size/Risk`, `Status: Draft vN / Approved`).
2. **`## Summary (What & Why)`** — 2–3 plain-English sentences + verbatim link/quote of the owner's core intent.
3. **`## Out of Scope (Non-Goals)`** — 2–5 explicit exclusions that *could* reasonably be expected (prevents scope creep and AI over-engineering).
4. **`## Open Questions`** — `[BLOCKING]` items only (omit section or write `None` when empty; non-empty blocks approval).
5. **`## Assumptions`** — 0–5 explicit defaults the model made (owner accepts or overrides).
6. **`## Acceptance Criteria`** — Numbered, immutable `AC-1`, `AC-2`, … with test-level tag and optional concrete example.
7. **`## Non-Functional & Manual Checks`** *(optional; include only when relevant)* — Measurable perf/security/a11y thresholds or explicit `[manual]` visual/subjective owner checks.
8. **`## Risks`** *(optional; max 3 bullets)* — Rabbit holes / external dependencies and fallback behavior.
9. **`## Revision Log`** *(appended only after Round 1)* — One line per revision (`v2: ...`).

### 2. Acceptance Criteria Style + Short Example
Use **Plain-English Trigger → Outcome statements** (EARS discipline without robotic "THE SYSTEM SHALL" phrasing) with **immutable IDs**, a trailing **test-level tag** (`[unit]`, `[smoke]`, `[end-to-end]`, or `[manual]`), and **inline concrete examples** whenever rules involve values, formats, or edge cases. Always include at least one **unwanted-behavior / error** criterion when user input or external calls exist.

```markdown
## Acceptance Criteria
- **AC-1** `[unit]` When the owner submits a Charter rejection with a non-empty note, the pipeline preserves unchanged `AC-*` IDs and records a one-line entry in `Revision Log`.
- **AC-2** `[unit]` If the owner submits a rejection with an empty note, the pipeline refuses the submission and re-prompts for a reason.
  - *Example:* Input `""` or `"   "` → message `"Please add a short note explaining what to change."` (Charter stays at `v1`).
- **AC-3** `[smoke]` While any `[BLOCKING]` item remains under `Open Questions`, the approve command exits without starting planning and lists the unresolved questions.
- **AC-4** `[end-to-end]` When the owner approves a valid Charter with no blocking questions, the pipeline commits `charter.md` with `Status: Approved` and triggers the Planner step.
```

### 3. Test Levels: Attached How and By Whom
* **Format:** Inline tag right after the ID (`` `AC-1` `[unit]` ``)—machine-parseable for Planner/Reviewer, unobtrusive for the non-coder owner.
* **Ownership:** The **Charter model assigns the initial level** (defaulting as low on the pyramid/trophy as possible: pure logic → `unit`, module/IO wiring → `smoke`, critical user path → `end-to-end`, visual/subjective → `manual`). The **Planner may adjust a level** only with a logged note in the plan if codebase structure requires it (e.g., splitting an `end-to-end` AC into `unit` + `smoke`), never dropping an AC untested.

### 4. Open Questions & Assumptions Behavior
* **Open Questions:** Hard-block approval in the terminal UI until answered (answers automatically convert into revised ACs, Assumptions, or Out of Scope).
* **Assumptions:** Non-blocking, highlighted near the top, explicitly acknowledged on approval (`Approve (accepting 2 assumptions)`).
* **Anti-guessing prompt rule:** Charter model is forbidden from silently inventing user-facing defaults—every inferred detail must appear in `Assumptions` or `Open Questions`.

### 5. Length Limits (Scaled by Triage Size)
* **Small / Bug / Maintenance:** **≤ 40 lines (~250 words)**, 2–5 ACs.
* **Medium Feature:** **≤ 80 lines (~500 words)**, 4–8 ACs.
* **Large / High-Risk Feature:** **≤ 120 lines (~750 words)**, ≤ 12 ACs (if more are needed, split into two sequential changes before coding).

### 6. Terminal Approve / Reject Flow
1. Render the Charter in the terminal (with colors/paging if >1 screen), showing `Summary`, `Out of Scope`, `Open Questions`, and `Assumptions` first, plus a 4-line "What to check" footer.
2. **If `[BLOCKING]` questions exist:** Disable `Approve`; prompt the owner to answer each question inline (one at a time) → targeted Charter update → re-display diff.
3. **When unblocked:** Prompt `[A]pprove  [R]eject (with note)  [Q]uestion/Clarify  [C]ancel`.
4. **On Reject:** Require a short free-text note → run a **targeted edit** (not full rewrite), keeping IDs stable → display a **compact "Changes since vN" diff** above the updated Charter → re-prompt. After **3 rejections**, suggest stepping back to the one-question-at-a-time clarifier.
5. **On Approve:** Stamp `Status: Approved` + timestamp/hash, commit the Charter file, and pass it read-only to Planner, Coders, Tests, and Cross-Vendor Reviewer (who must evaluate each `AC-*` alongside actual test execution output).

### What Would Change This Recommendation
* **Multiple human stakeholders or compliance/regulated domain (medical, finance):** Switch ACs to strict formal **EARS** + mandatory formal Requirements Traceability Matrix + multi-approver sign-off.
* **UI/visual-heavy product work:** Add a mandatory visual artifact step (ASCII wireframe / screenshot preview) before Charter approval and weight `[manual]` / visual-regression checks higher.
* **High-frequency micro-fixes (>10/day):** Allow low-risk `small` maintenance/bug items from triage to auto-proceed or use a 10-line micro-Charter to prevent owner approval fatigue.
* **Living system spec goal (spec-anchored / spec-as-source):** Adopt OpenSpec-style `ADDED`/`MODIFIED`/`REMOVED` delta sections that merge back into a permanent repo spec after each PR.

---

## Sources

> **Verification Note:** Because this environment only permitted `search_web` summaries and blocked direct page fetching, **0 pages were directly opened**. Per the citation rules, no opened-page URLs or verbatim quotes are claimed below. The primary standards, repositories, docs, and papers surfaced via `search_web` are listed as **`UNVERIFIED` (search summary only; not directly opened)** so they can be verified directly:

1. **ISO/IEC/IEEE 29148** (*Systems and software engineering — Life cycle processes — Requirements engineering*, 2018 edition; Clause 5.2.5 requirement characteristics & four verification methods) — `UNVERIFIED` (search summary only).
2. **Alistair Mavin**, *EARS (Easy Approach to Requirements Syntax)* (`alistairmavin.com`, 2009) — `UNVERIFIED` (search summary only).
3. **Cucumber Official Documentation** (`cucumber.io`, declarative vs. imperative Gherkin & BDD best practices) — `UNVERIFIED` (search summary only).
4. **The Scrum Guide** (Definition of Done vs. Product Backlog Item acceptance criteria) — `UNVERIFIED` (search summary only).
5. **Gojko Adzic**, *Specification by Example* (`gojko.net`) — `UNVERIFIED` (search summary only).
6. **Malte Ubl**, *Design Docs at Google* (`industrialempathy.com`) — `UNVERIFIED` (search summary only).
7. **Basecamp**, *Shape Up* (`basecamp.com`, Pitch structure: Problem, Appetite, Solution, Rabbit Holes, No-Gos) — `UNVERIFIED` (search summary only).
8. **Atlassian**, Confluence PRD template (`atlassian.com`) — `UNVERIFIED` (search summary only).
9. **Birgitta Böckeler**, *Understanding Spec-Driven-Development: Kiro, spec-kit, and Tessl* (`martinfowler.com`) — `UNVERIFIED` (search summary only).
10. **GitHub Spec Kit** (`github.com/github/spec-kit`, `spec-template.md`, `constitution.md`, `NEEDS CLARIFICATION`) — `UNVERIFIED` (search summary only).
11. **Amazon Kiro Documentation** (`kiro.dev`, `requirements.md`, `design.md`, `tasks.md`, EARS notation) — `UNVERIFIED` (search summary only).
12. **OpenSpec** (`@fission-ai/openspec`, delta specs), **BMAD Method**, and **Tessl** (`tessl.io`) — `UNVERIFIED` (search summary only).
13. **Ham Vocke**, *The Practical Test Pyramid* (`martinfowler.com`, 2018) — `UNVERIFIED` (search summary only).
14. **Mike Wacker / Google Testing Blog**, *Just Say No to More End-to-End Tests* (2015) and *Test Sizes* (`googleblog.com`) — `UNVERIFIED` (search summary only).
15. **Kent C. Dodds**, *The Testing Trophy* (`kentcdodds.com`) — `UNVERIFIED` (search summary only).
16. **Nielsen Norman Group**, *How Little Do Users Read?* and *F-Shaped Pattern of Reading* (`nngroup.com`) — `UNVERIFIED` (search summary only).
17. **Jin & Chen** (ASE 2025 / Automated Software Engineering 2026), *Uncovering Systematic Failures of LLMs in Verifying Code Against Natural Language Specifications* / *Are LLMs Reliable Code Reviewers? Systematic Overcorrection in Requirement Conformance Judgement* (`arxiv.org`, `openreview.net`) — `UNVERIFIED` (search summary only).
18. **2026 Underspecification & Planning Benchmarks** (*Req2Test-Bench*, *FeatureLoop*, *Ambig-SWE*, *ICAE-Bench*, *ReqPlan-Eval*; `arxiv.org`, `huggingface.co`, `mdpi.com`) — `UNVERIFIED` (search summary only).
