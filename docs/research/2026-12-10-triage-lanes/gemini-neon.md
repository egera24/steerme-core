# Research Report: Triage Design for an Automated AI Software Delivery Pipeline

> **Methodological & Tooling Note:** This research environment provides grounded web search (`search_web`) only; direct URL fetching, browser access, and shell commands are unavailable. Consequently, raw pages could not be directly opened (**direct full-page open: UNVERIFIED**). Every citation below comes from grounded `search_web` retrieval of primary documentation, repositories, or papers, and verbatim quotes are included only where returned verbatim in grounded output.

---

## 1. Professional Standards and Practice for Triaging Incoming Work

Across open-source governance, IT service management (ITSM), bug triage, and product-team intake, triage is an **intake filter and routing gate**, not a full planning phase.

- **Large Open-Source Projects:**
  - **Kubernetes** (`k8s.dev/docs/guide/issue-triage/`): Special Interest Groups (SIGs) triage incoming issues through five steps: search/deduplicate, classify type (`kind/bug`, `kind/feature`, `kind/support`, `needs-more-information`), set priority (`priority/critical-urgent`, `priority/awaiting-more-evidence`), assign SIG ownership (`sig/*`), and follow up on stale items, assisted by bots (Prow, Triage Party) [S1].
  - **VS Code** (`microsoft/vscode` wiki): Uses a three-tier flow—an ML bot running every 30 minutes via `.github/classifier.json` to predict feature areas with confidence scores, a rotating human "Inbox Tracker" who routes or flags missing info (`/needsMoreInfo`), and Feature Area Owners who accept, milestone, or close issues [S2].
  - **Python** (`devguide.python.org`): Triagers deduplicate, clarify titles, and apply `type-*` (`type-bug`, `type-crash`, `type-feature`, `type-refactor`, `type-security`), component, and OS labels. Crucially, reporters are explicitly instructed *not* to self-assign security severity; the Python Security Response Team (PSRT) scores it independently using CVSSv4 [S3].
  - **Rust** (`forge.rust-lang.org`): Focuses formal prioritization (`P-critical`, `P-high`, `P-medium`, `P-low`) on regressions and unsoundness/miscompilation via `@rustbot prioritize` (`I-prioritize`), assigning priority with written rationale [S4].
- **ITIL 4 Change Enablement:** Replaces monolithic Change Advisory Board (CAB) gatekeeping with risk-matched **Change Authorities** across three types: **Standard** (low-risk, repeatable, pre-authorized once at template level), **Normal** (requires risk assessment and authority matched to Minor/Significant/Major risk), and **Emergency** (accelerated assessment weighing the risk of *not* acting, followed by post-implementation review) [S5].
- **Product-Team Intake:** Tools like **Linear Triage** isolate raw inbound requests in a dedicated inbox before they enter the backlog; a rotating "goalie" accepts, declines, deduplicates, snoozes, or requests missing info, optionally assisted by deterministic Triage Rules and AI label/duplicate suggestions [S6].

**Agreement vs. Disagreement:**
- **Universal agreement:** Triage decides *what kind of item this is*, *whether enough information exists to proceed*, *whether it is a duplicate/out of scope*, and *who/what workflow owns the next step*. Requesters are rarely trusted to self-rate severity or risk.
- **Key differences:** Open-source projects focus on routing to human maintainers and deferring estimates; ITIL focuses on pre-authorizing routine work and escalating high-risk changes; product teams focus on backlog hygiene and scope shaping.

---

## 2. Size: Scales, Definitions, and Estimation Reliability

### Scales Used in Practice
1. **T-Shirt Sizes (`XS`–`XXL` or `S`/`M`/`L`):** Coarse relative buckets for early intake when requirements are still fuzzy. In **Kubernetes Prow**, `size/*` labels are defined deterministically on PR diffs by total lines changed: `XS` (0–9), `S` (10–29), `M` (30–99), `L` (100–499), `XL` (500–999), `XXL` (1,000+) [S7].
2. **Lines & Files Changed (Post-Code):** **Google's Engineering Practices** (`eng-practices`) treats ~100 lines as reasonable and 1,000 lines as usually too large, explicitly noting that **file spread matters** (200 lines across 50 files is far larger cognitively than 200 lines in one file) [S8].
3. **Story Points:** Relative complexity/effort numbers (commonly Fibonacci via Planning Poker). A systematic literature review by Usman et al. (2014) found story points and use-case points were the dominant agile size metrics, paired almost exclusively with subjective expert judgment rather than validated hour-conversion models [S9].
4. **Shape Up "Appetite" (Time Boxes):** Basecamp's Shape Up replaces estimation ("how long will this take?") with a fixed time budget—`"How much time are we willing to spend on this idea?"`—split into **Small Batch** (1–2 weeks) and **Big Batch** (6 weeks), keeping time fixed and scope variable [S10].

### Reliability of Estimating Size from Short Descriptions
- **Humans:** Magne Jørgensen's empirical studies show human software effort estimates suffer systematic **optimistic bias**, with projects overrunning estimates by an average of 30–40%, driven by anchoring, overconfidence, and confusion between best-case and most-likely outcomes [S11].
- **Language Models:** Recent arXiv benchmarks on LLM story-point/effort estimation from issue descriptions show **zero-shot LLMs have mediocre raw numerical accuracy** compared with fine-tuned encoders or historical models, though accuracy improves substantially with few-shot historical retrieval (RAG) or structured multi-agent deliberation [S12]. Crucially, **neither humans nor LLMs can reliably estimate implementation size from a short non-coder description without inspecting the codebase**, because a one-sentence UI tweak can touch one file or require a cross-cutting refactor.

---

## 3. Risk: Classification, Signals, and Pre-Code Detectability

### Frameworks and Critiques
- **Risk Matrices (Likelihood × Impact):** Widely used, but Tony Cox's landmark 2008 *Risk Analysis* paper (*"What's Wrong with Risk Matrices?"*) proved that coarse grids suffer severe **range compression** (correctly ordering `"less than 10%"` of random hazard pairs), can invert rankings, and can yield `"worse than useless"` or worse-than-random prioritization when frequency and severity are negatively correlated [S13].
- **ITIL 4 Risk Assessment:** Evaluates four concrete dimensions rather than just a grid: risk of implementing, risk of *not* implementing, downstream dependencies, and rollback/backout readiness [S5].
- **DORA Change Failure Rate (CFR):** Google DORA's research demonstrates that external heavyweight CAB approvals **do not improve change failure rate or stability** and often degrade both speed and stability by encouraging larger batches; lightweight peer review plus CI/CD automation outperforms heavyweight boards [S14].
- **Sensitive Areas & Path-Based Rules (`CODEOWNERS`):** Industry security practice gates high-risk domains—authentication, authorization, cryptography/secrets, payments/billing, data migrations, and CI/CD workflows—using repository path rules (e.g., `.github/CODEOWNERS`, enforced on the base branch via last-match-wins precedence and branch protection) [S15].
- **Empirical Defect-Risk Signals:** Kamei et al. (2013, IEEE TSE) evaluated 14 Just-in-Time (JIT) defect prediction metrics across five dimensions (*Diffusion, Size, Purpose, History, Experience*). **Diffusion**—specifically Number of Modified Subsystems (`NS`), Directories (`ND`), Files (`NF`), and code-change `Entropy`—plus low subsystem experience (`SEXP`) strongly predict defect-inducing changes [S16].

### Pre-Code Detectability from a Non-Coder Request
Two classes of risk behave very differently before code exists:
1. **Domain / Impact Risk (Moderately detectable pre-code):** Authentication, permissions, payments, irreversible data deletion/migration, external APIs/webhooks, security/privacy, and deployment/config changes can often be spotted from a non-coder's description via intent keywords and domain concepts.
2. **Structural / Diffusion Risk (Poorly detectable pre-code):** Whether a change spans multiple subsystems (`NS`), touches fragile high-churn files, or breaks implicit invariants is **not reliably detectable** from a non-coder's short form alone. It becomes visible only after a codebase-aware context or planning step maps affected paths.

---

## 4. Bugs: Severity vs. Priority

Industry trackers strictly separate **Severity** (technical impact on the system) from **Priority** (scheduling urgency):

- **Mozilla Bugzilla:** Severity `S1` (catastrophic/data loss/no workaround, >25% users), `S2` (serious/no satisfactory workaround), `S3` (normal/workaround exists), `S4` (cosmetic/trivial); Priority `P1` (current release) through `P5` (won't fix) [S17].
- **Chromium:** Uses `Pri-` (`P0` emergency/stable regression through `P4` future) for engineering scheduling, paired with separate `Critical`/`High`/`Medium`/`Low` security severity ratings tied to patching SLOs [S17].
- **Who sets each:** Triagers or engineers assess technical severity (again, Python's PSRT explicitly bars reporters from scoring severity [S3]); product or release managers set priority.

**Is severity useful to this automated pipeline?**
- **Priority is not needed at triage:** One owner submitting a few changes per week already decides what to run and when.
- **Separate bug severity is largely redundant with Risk:** For an automated coding pipeline, high-severity bugs (data corruption, crashes, security flaws) already map to **High Risk** (requiring tighter verification, rollback thought, and deeper planning). Keeping a separate S1–S4 scale adds classification noise without driving a distinct optional workflow step—unless a future rule routes `crash/security` bugs to mandatory regression-test verification.

---

## 5. Routing to Process Depth: Standards and AI Agent Research

### Industry Thresholds for Heavyweight Design Process
- **Rust RFCs (`rust-lang/rfcs`):** Required for "substantial" changes—language semantics/syntax, removing features, large `std` additions. Explicitly skipped for objective quality wins, internal-only changes, and refactoring where `"changing shape does not change meaning"` [S18].
- **Kubernetes KEPs (`kubernetes/enhancements`):** Required for `"most non-trivial changes"`, `"Anything that may be controversial"`, most new features, and wide-ranging cross-SIG changes; rule of thumb: `"If an enhancement would be described in either written or verbal communication to anyone besides the KEP author or developer"` [S19].
- **Python PEPs (PEP 1):** Reserved for major new features, standards, or process changes; minor improvements go straight to the tracker, and ideas must be vetted publicly before writing a PEP [S20].
- **Architecture Decision Records (Nygard, 2011):** Triggered by **architectural significance**—hard to reverse, lasting structural/cost/quality impact, resolving genuine trade-offs, or constraining future choices (`"the large-scale responses create spaces for the smaller scale to fit into"`) [S21].
- **Google Design Docs (Malte Ubl):** Triggered by **ambiguous solutions** (multiple viable approaches), architectural complexity, cross-team impact, or security/privacy stakes—not trivial, obvious changes [S22].

### AI Agent Research on Adaptive Effort
1. **Clarifying Questions (Devil's Advocate):** Strong positive evidence *when inputs are underspecified*. **ClarifyGPT** (Mu et al., `arXiv:2310.10996`) detected ambiguity via code-consistency checks and asked targeted questions, raising GPT-4 Pass@1 on MBPP-sanitized from **70.96% to 80.80%** [S23]. **Ambig-SWE** (Vijayvargiya et al., `arXiv:2502.13069`) showed that interactive clarification on underspecified SWE-bench tasks yielded `"up to a 74% performance boost"` over non-interactive runs, while noting models natively struggle to recognize underspecification without explicit scaffolding [S24]. Late-2026 work (*Ask or Assume?*) confirmed that decoupling underspecification detection from coding conserves questions on clear tasks while recovering resolve rates on vague ones [S24].
2. **Critique and Self-Correction:** **Huang et al.** (ICLR 2024, `arXiv:2310.01798`) and **Kamoi et al.** (TACL 2024, `arXiv:2406.01297`) demonstrated that **intrinsic same-model self-critique fails or degrades reasoning** ("wavering"), whereas correction succeeds when grounded in **external feedback**—test execution, tools, or human input [S25]. This validates Devil's Advocate (which extracts *external* ground truth from the owner) and cross-vendor review, while warning against ungrounded self-critique loops.
3. **Multi-Agent Debate & Planning Councils:** Recent 2024–2026 arXiv studies show that under **equal token budgets**, naive multi-agent debate frequently **wastes compute** compared with a single strong model, suffering from premature consensus ("herding"), self-bias, and persuasive "debate hacking" [S26]. Debate/councils pay off specifically on **high-complexity, non-saturating tasks** when combining **heterogeneous models** (different vendors/blind spots) under structured protocols that prevent herding (e.g., independent proposals merged by a neutral judge—matching this pipeline's Planning Council) [S26].
4. **Adaptive Compute Routing:** 2025–2026 frameworks (**BEST-Route**, **RTR**, **VDAR-Router**, **ACRouter**) route both model tier and reasoning strategy based on estimated difficulty and execution feedback to prevent "overthinking" on simple tasks [S27].
5. **Size × Risk to Optional Steps Mapping:** There is **no verified empirical benchmark** establishing a universal mapping from a 2D size × risk matrix to specific agent steps like Workshop vs. Devil's Advocate vs. Council (**UNVERIFIED**). The principled mapping from the literature is **problem-matched**:
   - *Goal openness* → **Agent Workshop** (divergent option generation).
   - *Missing constraints / ambiguity* → **Devil's Advocate** (convergent external ground-truth extraction).
   - *High irreversibility / architectural complexity / cross-cutting risk* → **Planning Council** (heterogeneous error detection before code).

---

## 6. Missing Information and Ambiguity Detection

- **Empirical Gap:** Bettenburg et al. (2008) showed developers overwhelmingly need steps to reproduce, stack traces, and test cases, which reporters find hardest to supply [S28]. Analyzing ~3,000 bug reports, Chaparro et al. (2017) found **93.5%** stated Observed Behavior (OB), but only **51.4%** included Steps to Reproduce (S2R) and **35.2%** included Expected Behavior (EB) [S29].
- **Why Non-Coders Amplify This:** A non-coder naturally describes symptoms or desired outcomes, not edge cases, failure modes, data lifecycle, or acceptance boundaries. Standard LLMs tend to silently assume missing details rather than pause (*Ambig-SWE*, *Ask or Assume?*) [S24].
- **Detection Methods:**
  1. **Type-specific checklists (high precision):** For `bug`: check presence of OB, EB, and S2R/context [S29]. For `feature`/`design gap`: check user trigger, desired outcome, non-goals, and edge cases.
  2. **Explicit underspecification classifier:** Decouple ambiguity detection from planning so a fast prompt explicitly asks: *"What could two reasonable engineers build differently from this request?"* (mirroring ClarifyGPT's divergence check [S23]).
- **What Should Happen:** Route *open-ended / unclear goals* (`not sure yet`, `design gap` with no chosen approach) to **Agent Workshop**; route *concrete goals with missing constraints or repro details* to **Devil's Advocate** (capped at e.g. 3–5 questions, one at a time, always allowing an *"you decide / sensible default"* escape hatch so the owner is never trapped by technical trivia).

---

## 7. Model vs. Rules: Reliability, Hybrid Design, and Low-Volume Tuning

### LLM Classification Reliability
- **Accuracy vs. Classical Baselines:** 2024–2026 arXiv studies on bug severity classification found zero-shot small/open LLMs (e.g., Llama 3 8B, Qwen 2.5 7B) scored **lower macro-F1 (~0.30–0.32)** than classical TF-IDF classifiers (~0.43–0.49), with severe class bias on minority/minor tiers [S30].
- **Calibration & Overconfidence:** Post-trained LLMs are systematically overconfident in verbalized probabilities (frequently reporting 90–99% on errors) and bunch around round numbers [S31].
- **Central Tendency Bias:** On ordinal scales (e.g., 1–5 or XS–XL), LLMs compress predictions toward the middle, under-predicting extremes—a major hazard for "High Risk" detection [S31].
- **Non-Determinism:** **Tamba (2026, `arXiv:2606.26185`)** demonstrated that `temperature=0` is *not* sufficient for determinism on borderline classifications due to inference-stack variance, omitted parameters silently default to `temperature=1.0` (causing up to ~50% pass/fail flips on borderline items), and newer provider APIs have begun withdrawing temperature controls entirely [S32].

### Rules vs. Models vs. Hybrid
- **Rules excel at:** Hard safety floors (sensitive keywords/domains, `not sure yet` form type, and **post-context file-path globs** like `CODEOWNERS`), schema enforcement, and auditability.
- **LLMs excel at:** Detecting semantic ambiguity, missing OB/EB/S2R, hidden scope implications, and phrasing plain-English rationales.
- **Hybrid (Best Pattern):** Deterministic rules act as a **ratchet-up floor** (rules can *raise* risk or turn *on* a step, never downgrade safety); a schema-constrained LLM classifies above the floor using **3 coarse levels** (to reduce central-tendency ambiguity); a lightweight **post-context path check** upgrades risk/size if the Context step discovers sensitive files or wide subsystem spread (`NS`/`NF`); the owner can override.

### Tuning Thresholds with Few Examples per Month
At a few changes per week (~8–20/month), sample sizes are far too small for ML retraining or statistically powered A/B tests. Following practitioner error-analysis guidance (Hamel Husain, Eugene Yan [S33]):
1. Log every run's triage JSON, owner overrides, token cost, retries, review rejections, and first-pass success.
2. Run a **manual error analysis every 20–30 changes (roughly quarterly)**: inspect false negatives (changes triaged `S`/`low` that failed first-pass, needed >1 retry, or failed cross-vendor review) and false positives (heavy steps that produced trivial/unchanged plans).
3. Tune by **editing deterministic floor rules and adding 3–5 real historical gold examples** (few-shot anchors) to the triage prompt—optimizing recall on high-risk failures over precision.

---

## 8. Triage Record Output and Non-Coder UX

Grounded in **Google PAIR** and **Microsoft HAX Toolkit** guidelines (`G2` set expectations, `G4` show contextually relevant info, `G8` support efficient correction, `G11` explain why) [S34]:

- **Machine Record (JSON):** Keep it compact, schema-validated, with explicit provenance (`inferred_by: "rule" | "model"`), plain-language `reasons`, **qualitative confidence buckets** (`high` / `medium` / `low` — never raw decimals like `0.83`, which mislead non-coders [S34]), detected `missing_info` items, and `rules_triggered`.
- **Owner View (Shown Alongside Spec):** Never show raw JSON or technical jargon. Display a 3-line summary banner at the top of the spec:
  - *Process chosen:* e.g., **"Standard path + Quick Q&A (Medium size, Low risk)"**
  - *Why (plain English):* 1–2 short bullets referencing the owner's own words (e.g., *"Touches login flow; missing what should happen on invalid password"*).
  - *One-click override:* **"Make it lighter"** / **"Add extra planning"** — except when a hard security/data-loss rule fired, where downgrading requires a single explicit confirmation (*"This touches authentication/data deletion — skip Planning Council anyway?"*).

---

## 9. Concrete Recommendation for This Pipeline

### Core Design Principle
Do **not** force Size and Risk to decide everything. Separate **three orthogonal 3-level axes**—**`clarity`**, **`size`**, and **`risk`**—and run a **two-point hybrid check**: Triage sets initial routing from the form, and a zero-LLM deterministic **path-rule check right after Context** can ratchet `risk` or `size` *up* (e.g., turning on Planning Council before planning starts) if sensitive paths or many subsystems are touched.

### Triage JSON Schema (Compact)
```json
{
  "schema_version": "1.0",
  "form_type": "bug | feature | design_gap | maintenance | not_sure_yet",
  "inferred_type": "bug | feature | design_gap | maintenance",
  "clarity": "clear | gaps | open_ended",
  "size": "S | M | L",
  "risk": "low | medium | high",
  "confidence": "high | medium | low",
  "inferred_fields": ["inferred_type", "size", "risk", "clarity"],
  "rules_triggered": ["rule_id_or_empty"],
  "missing_info": ["Short plain-English gap, max 3"],
  "optional_steps": {
    "agent_workshop": false,
    "devils_advocate": true,
    "planning_council": false,
    "combine_spec_and_plan_approval": false
  },
  "owner_summary": "1-2 plain-English sentences explaining why this path was chosen."
}
```

### Concrete Axis Definitions
- **`clarity`** (drives Workshop & Devil's Advocate):
  - `clear`: Goal, observable trigger/outcome, and scope boundaries are unambiguous (for bugs: OB + EB + repro context present).
  - `gaps`: Goal is concrete, but 1–3 key constraints, edge cases, or bug repro/expected-behavior details are missing.
  - `open_ended`: Goal or approach itself is undecided (multiple valid product directions; default floor for `not_sure_yet` or open `design_gap`).
- **`size`** (3 levels to counter central-tendency bias):
  - `S`: Localized tweak/fix; expected 1–2 files in one area, single obvious implementation, easily reversible.
  - `M`: Bounded feature/bug/refactor; ~3–10 files or one subsystem, minor edge cases, straightforward tests.
  - `L`: Cross-cutting feature/overhaul; multiple subsystems, new workflows/APIs/schemas, or >10 files expected.
- **`risk`** (impact + irreversibility + sensitive domain, *not* likelihood×impact):
  - `low`: Reversible UI/copy/docs/internal tooling/isolated logic; no persistent data or security impact.
  - `medium`: Core user-facing workflow, shared state/config, external API integration, or bug affecting main functionality without data loss.
  - `high`: Auth/permissions, payments/billing, secrets/crypto, destructive data changes/schema migrations, CI/CD/deployment scripts, or crash/data-loss/security bugs.

### Who Decides: Hybrid (Rules as Floor + Cheap LLM Above + Owner Override)
1. **Deterministic Floor Rules (always win upward):**
   - `form_type == "not_sure_yet"` → floor `clarity = open_ended`.
   - Keyword/intent match on sensitive domains (auth, login, password, token, billing, payment, delete/drop, migration, schema, secret, security, deploy/workflow) → floor `risk = high`.
   - **Post-Context path rule** (zero-cost glob check on candidate files before Plan): matches sensitive paths (CODEOWNERS-style) → ratchet `risk = high`; spans ≥3 subsystems → ratchet `size = L`.
2. **Cheap Fast LLM (schema-constrained):** Sets `inferred_type`, `clarity`, `size`, `risk` (at or above rule floors), `missing_info`, `confidence`, and `owner_summary`. If `confidence == "low"`, automatically ratchet `clarity` from `clear` → `gaps` (ask before guessing).
3. **Owner Override:** Displayed in plain English with the Spec; one click to add or remove optional steps (with confirmation if overriding a `high`-risk rule).

### Concrete Routing Table

| `clarity` | `size` | `risk` | Agent Workshop | Devil's Advocate | Planning Council | Combine Spec+Plan Approval? |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| `open_ended` | any | `low` / `medium` | **ON** | ON *(only if gaps remain after pick)* | OFF *(ON if `L`)* | No |
| `open_ended` | any | `high` | **ON** | **ON** | **ON** | No |
| `gaps` | `S` / `M` | `low` / `medium` | OFF | **ON** *(cap 3 Qs)* | OFF | No |
| `gaps` | `L` | any | OFF | **ON** *(cap 5 Qs)* | **ON** | No |
| `gaps` | any | `high` | OFF | **ON** *(cap 5 Qs)* | **ON** | No |
| `clear` | `S` | `low` | OFF | OFF | OFF | **Yes** *(candidate)* |
| `clear` | `S` / `M` | `medium` | OFF | OFF | OFF | No |
| `clear` | `M` | `low` | OFF | OFF | OFF | No |
| `clear` | `L` | any | OFF | OFF | **ON** | No |
| `clear` | any | `high` | OFF | OFF | **ON** | No |

*Note on combining Spec + Plan approval:* Safe **only** for `(clear, S, low)`—analogous to ITIL's pre-authorized Standard Change [S5]—where acceptance criteria and file edits fit on one short screen. Never combine when `risk >= medium`, `size >= M`, or `clarity != clear`.

### What Would Change This Recommendation
1. **Triage gains cheap repo-index read access:** If Triage inspects a cached repo map before routing, `size` and path-based `risk` move from two-stage to single-stage with higher accuracy.
2. **Telemetry contradicts Planning Council ROI:** If quarterly error analysis (20–30 runs) shows single-planner + cross-vendor review achieves equal first-pass success and zero extra retries on `(M/L, medium)` or `(S, high)`, narrow Planning Council strictly to `(L, high)` + irreversible migrations.
3. **Owner fatigue with Devil's Advocate:** If the owner frequently skips/overrides Q&A on `(gaps, S, low)`, replace interactive Q&A on small low-risk items with *"assume sensible default and state assumptions clearly in Spec."*
4. **Volume or compliance jumps:** Above ~50 changes/week or with regulated/multi-tenant production data, add automated shadow evaluation of triage drift and mandatory human security sign-off on sensitive path globs.

---

## Sources

*All entries were retrieved via grounded `search_web` summaries (direct raw page opening unavailable in this tool environment: **UNVERIFIED**). Verbatim quotes (≤20 words) are included only where literally returned in grounded output.*

- **[S1]** Kubernetes Contributors — Issue Triage Guidelines (`https://k8s.dev/docs/guide/issue-triage/`, `https://www.kubernetes.dev/docs/guide/issues-management/`). Grounded terms: `kind/bug`, `kind/feature`, `needs-more-information`, `priority/critical-urgent`.
- **[S2]** Microsoft VS Code Wiki (`github.com/microsoft/vscode`, *Issue Tracking* / *Issues Triaging* / *Automated Issue Triaging*). Grounded terms: `.github/classifier.json`, `/needsMoreInfo`, `needs more info`, `important`.
- **[S3]** Python Developer's Guide (`devguide.python.org` — Triaging Issues & Security Response Team). Grounded terms: `type-bug`, `type-crash`, `type-feature`, `type-security`, `CVSSv4`.
- **[S4]** Rust Forge (`forge.rust-lang.org` — Compiler Team Issue Prioritization). Grounded terms: `@rustbot prioritize`, `I-prioritize`, `P-critical`, `P-high`.
- **[S5]** ITIL 4 Change Enablement (Atlassian, ServiceNow, IT Process Maps, ITSM.tools). Standard, Normal, and Emergency changes; decentralized Change Authority.
- **[S6]** Linear Documentation (`linear.app` — Triage Inbox & Triage Intelligence/Rules). Intake inbox, Accept/Decline/Duplicate/Snooze actions, Triage Rules.
- **[S7]** Kubernetes Prow `size` Plugin (`github.com/kubernetes/test-infra`, `config/prow/plugins.yaml`). Quote: `"Lower bounds in number of lines changed; XS is assumed to be zero."`
- **[S8]** Google Engineering Practices (`google.github.io/eng-practices` — *Small CLs*). Thresholds: `100 lines` reasonable, `1000 lines` usually too large; file spread guidance.
- **[S9]** Usman, M., Mendes, E., et al. (2014). *Effort Estimation in Agile Software Development: A Systematic Literature Review* (25 primary studies; story points, Planning Poker, MRE/MMRE).
- **[S10]** Basecamp — *Shape Up* (`basecamp.com`). Quote: `"How much time are we willing to spend on this idea?"`; Fixed Time / Variable Scope; Small Batch vs. Big Batch.
- **[S11]** Jørgensen, M. (Simula Research Laboratory). Empirical studies on software effort estimation optimistic bias (30–40% average overruns, anchoring, prediction intervals).
- **[S12]** arXiv preprints on LLM Story Point Estimation (*Story Point Estimation Using Large Language Models*; *Agile Story-Point Estimation: Is RAG a Better Way to Go?*; *Search-based Optimisation of LLM Learning Shots*; *SEEAgent*).
- **[S13]** Cox, L. A. (2008). *"What's Wrong with Risk Matrices?"*, *Risk Analysis*. Quotes: `"worse than useless"`, `"less than 10%"`.
- **[S14]** Google DORA (`dora.dev` — Streamlined Change Approval Processes / 2019 State of DevOps). Heavyweight CABs vs. peer review, CI/CD automation, and Change Failure Rate.
- **[S15]** GitHub Docs (`docs.github.com` — About Code Owners / `.github/CODEOWNERS`). Last-match-wins precedence, base-branch enforcement, branch protection gating.
- **[S16]** Kamei, Y., et al. (2013). *A Large-Scale Empirical Study of Just-in-Time Quality Assurance*, IEEE TSE. 14 metrics across 5 dimensions (Diffusion: `NS`, `ND`, `NF`, `Entropy`; `SEXP`).
- **[S17]** Mozilla Bugzilla (`mozilla.org` — `S1`–`S4`, `P1`–`P5`) & Chromium Issue Tracker (`chromium.org` / `googlesource.com` — `Pri-` `P0`–`P4` and security severity).
- **[S18]** Rust RFCs Repository (`github.com/rust-lang/rfcs` `README.md`). Quote: `"changing shape does not change meaning"`.
- **[S19]** Kubernetes Enhancements (`github.com/kubernetes/enhancements` `README.md` / community KEP guidance). Quotes: `"most non-trivial changes"`, `"Anything that may be controversial"`.
- **[S20]** Python PEP 1 (`peps.python.org` — *PEP Purpose and Guidelines*). Threshold for major features/standards vs. routine tracker issues.
- **[S21]** Nygard, M. (2011). *Documenting Architecture Decisions* (`cognitect.com` / `martinfowler.com`). Quote: `"the large-scale responses create spaces for the smaller scale to fit into"`.
- **[S22]** Ubl, M. *Design Docs at Google* (`industrialempathy.com`). Ambiguous solutions, complexity, cross-team impact, and security/privacy thresholds.
- **[S23]** Mu, F., Shi, L., Wang, S., et al. *ClarifyGPT: Empowering LLM-based Code Generation with Intention Clarification*, `arXiv:2310.10996` (FSE). GPT-4 MBPP-sanitized Pass@1: 70.96% → 80.80%.
- **[S24]** Vijayvargiya, S., et al. *Ambig-SWE: Interactive Agents to Overcome Underspecificity in Software Engineering*, `arXiv:2502.13069` (Quote: `"up to a 74% performance boost"`); *Ask or Assume?* (arXiv, 2026); *Saving SWE-Bench*, `arXiv:2510.08996`.
- **[S25]** Huang, J., et al. *Large Language Models Cannot Self-Correct Reasoning Yet*, ICLR 2024 (`arXiv:2310.01798`); Kamoi, R., et al. *When Can LLMs Actually Correct Their Own Mistakes?*, TACL 2024 (`arXiv:2406.01297`).
- **[S26]** 2024–2026 arXiv studies on Multi-Agent Debate vs. compute-normalized Single-Agent Systems (*ColMAD*, *CortexDebate*, herding/self-bias, heterogeneous error detection).
- **[S27]** 2025–2026 arXiv papers on adaptive compute routing (*BEST-Route*, *Route-To-Reason (RTR)*, *MoMA*, *ACRouter*, *VDAR-Router*).
- **[S28]** Bettenburg, N., Just, S., Schröter, A., Weiss, C., Premraj, R., & Zimmermann, T. (2008). *What Makes a Good Bug Report?*, FSE (Apache, Eclipse, Mozilla; CUEZILLA).
- **[S29]** Chaparro, O., et al. (2017). *Detecting Missing Information in Bug Descriptions*, ESEC/FSE. Presence rates: OB 93.5%, S2R 51.4%, EB 35.2%.
- **[S30]** 2024–2026 arXiv evaluations of LLM vs. TF-IDF/CodeBERT/hybrid bug severity and type classification (macro-F1 ~0.30–0.32 zero-shot vs. ~0.43–0.49 TF-IDF; constrained decoding & RAG).
- **[S31]** arXiv studies on LLM verbalized confidence overconfidence, self-consistency calibration, and ordinal-scale central tendency bias.
- **[S32]** Tamba, H. (2026). *Necessary, Not Sufficient, and No Longer Available: Grader Non-Determinism After the Withdrawal of Sampling Controls*, `arXiv:2606.26185`.
- **[S33]** Husain, H. (`hamel.dev`) & Yan, E. (`eugeneyan.com`). LLM evaluation error analysis on small sample batches (30–100 traces) and risk-aligned threshold tuning.
- **[S34]** Google PAIR Guidebook & Microsoft HAX Toolkit (`microsoft.com` — Guidelines `G2`, `G4`, `G8`, `G11`). Qualitative confidence buckets, plain-language explanations, and one-click overrides.
