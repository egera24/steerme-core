# Review of a Separate Cross-Model QA Agent for SteerMe

## Executive Verdict

**Verdict: Good only in a narrow form—and unnecessary as a default V1 agent.**

Adding a standing, general-purpose QA agent to SteerMe before shipping V1 is **not justified by the evidence**. SteerMe already combines a deterministic test runner, a Test guard, a cross-model fresh-context reviewer (Guardian), an Assembler E2E gate, and GitHub CI. Across both human software engineering and 2024–2026 LLM research, the highest-leverage defect barrier is not adding another autonomous code-writing or code-reading agent—which adds tokens, latency, inter-agent misalignment, false-alarm disputes for a non-coding owner, and native Windows command-execution risk—but **enforcing specification-first test authoring and deterministic adequacy checks** (Fail-to-Pass against old code, diff-line coverage, and diff-scoped mutation testing).

A separate QA agent becomes **good only in two conditional forms**:
1. **Now (zero new agent):** Upgrade Guardian (read-only) to emit concrete test snippets that the *deterministic runner* executes; enforce test-first ordering inside Forge.
2. **Later (V2, opt-in, after WSL2/container sandboxing):** A single end-of-pipeline **exploratory QA agent** at the Assembler stage, triggered *only* for changes with UI/interactive or `end-to-end`/`manual` Charter criteria, running on a frontier model (Claude Opus or Gemini 4 Neon).

---

## 1. Professional Software Practice

**Facts from sources:**
- **ISTQB CTFL v4.0.1** defines independence on a spectrum from none (author tests own work) to very high (external testers) and notes that independent testers spot different defects due to different cognitive biases and assumptions, while cautioning that independence does not replace developer familiarity and can cause isolation, adversarial dynamics, bottlenecks, and loss of developer accountability for quality `[ISTQB-4.0.1]`.
- **DORA** concludes that separate post-"dev complete" QA phases create slow feedback, brittle tests, and a `"somebody else’s problem"` culture; high-performing teams integrate testers alongside developers, practice TDD, keep automated suites under 10 minutes, and reserve manual/exploratory work for continuous validation `[DORA]`.
- **Google** (*Software Engineering at Google*, Ch. 11) shifted from rooms of manual testers to developer-owned automated testing: every code change must include both feature code and tests, and code reviewers must review both `[Google-SWE]`.
- **Microsoft** (*Microsoft Learn*, DevOps) documents shifting away from dedicated testers writing most tests toward a four-level automated taxonomy (`L0`/`L1` fast unit tests, `L2` component/SQL functional tests, `L3` service tests at PR, `L4` production tests) owned by developers `[MS-Learn]`. *(Note: details of Microsoft's 2014 SDET-to-Combined-Engineering reorganization and Nagappan et al.'s 2008 TDD defect-density figures are UNVERIFIED here because their primary pages blocked direct automated retrieval.)*
- **Agile Testing Quadrants** (Crispin & Gregory) separate tests that *support development* (Q1 unit/component, Q2 business-facing acceptance/examples) from tests that *critique the product* (Q3 exploratory/usability, Q4 performance/security), stressing that quadrant numbers do not imply waterfall order `[Crispin]`.

**Where sources disagree—and reasoning for SteerMe:**
ISTQB explicitly favors multi-level independence (developers for component tests, separate testers for system tests, business stakeholders for acceptance), whereas DORA, Google, and Microsoft warn against separate QA gates owning automated regression suites. They converge on a single boundary: **automated unit/component checks belong with the builder + peer reviewer; independent testing adds value mainly for Q2 acceptance intent and Q3 exploratory critique.** SteerMe's Charter (owner-approved acceptance criteria) and Guardian (independent peer review) already cover Q1/Q2 oversight; only Q3 live exploratory testing is absent.

---

## 2. Existing AI Coding Tools and Research Systems

**Facts from sources:**
- **Multi-agent research frameworks:** **AgentCoder** splits work into Programmer, Test Designer (writes basic, edge, and large-scale tests from specs), and Test Executor (runs tests and returns traces), all using the same underlying model `[AgentCoder]`. **MetaGPT** assigns 5 SOP-driven roles (including a QA Engineer) `[MetaGPT]`; **ChatDev** runs 7 communicative agents across design, coding, and testing `[ChatDev]`; **MapCoder** uses 4 agents (retrieval, planning, coding, debugging) `[MapCoder]`.
- **Anthropic's published patterns:** *Building Effective Agents* (Dec 2024) recommends simple workflows (including evaluator-optimizer loops) before autonomous multi-agent systems `[Anthropic-2024]`. *Harness Design for Long-Running Application Development* (Mar 2026) tested a three-agent Planner–Generator–Evaluator harness where the Evaluator acted as a live QA agent using Playwright MCP to click through apps. However, when moving from Claude Opus 4.5 to **Opus 4.6**, Anthropic removed per-sprint evaluation, reduced QA to a single end-of-run pass, and found that for tasks within the generator's solo capability, the evaluator became `"unnecessary overhead"` `[Anthropic-2026]`.
- **Deliberate avoidance / pushback:** **Cognition** (Devin's makers) published *Don't Build Multi-Agents* (Jun 2025), arguing that multi-agent architectures fragment context, create conflicting implicit decisions, and amplify compounding errors `[Cognition-2025]`.
- **Commercial/open-source coding tools:** **OpenAI Codex CLI** `[Codex-CLI]` and **Google Jules** (asynchronous cloud VM coding agent using Gemini 2.5 Pro) `[Jules-2025]` operate as single coding agents running tests in-loop rather than maintaining a separate cross-model QA agent. **GitHub Copilot** separates asynchronous coding agents from PR code review, with optional custom agent profiles `[UNVERIFIED for default cross-model QA]`. **Qodo-Cover** (open-source coverage-extending test agent) was officially marked **no longer maintained as of June 15, 2025** `[Qodo-Cover]`. *(Internal QA-agent architectures of Cursor and Devin beyond Cognition's essay are UNVERIFIED from primary technical docs.)*

**Reasoning:**
Dedicated QA agents remain common in academic pipelines and greenfield UI harnesses, but production coding tools in 2025–2026 predominantly rely on a **single coding agent + deterministic execution loop + separate code review**, or reserve exploratory QA agents for complex end-to-end builds.

---

## 3. Evidence For and Against a Separate Tester Agent

**Facts from sources:**
- **Evidence FOR separation:**
  - **AgentCoder** (Dec 2023/May 2024; older models GPT-3.5-turbo and GPT-4 on function-level HumanEval and MBPP): in its RQ6 ablation comparing one agent writing code+tests vs. separate Programmer and Test Designer agents (GPT-3.5-turbo), separation lifted test accuracy from **61.0% to 87.8%** (HumanEval) and **51.8% to 89.9%** (MBPP), line coverage from **72.5% to 87.5%** / **75.9% to 89.5%**, and `pass@1` from **71.3% to 79.9%** / **79.4% to 89.9%** `[AgentCoder]`.
  - **Konstantinou et al.** (Jul 2026; 5 modern models including **DeepSeek-V4-Flash**, Claude Haiku 4.5, GPT-5-mini, GPT-4.1-mini, Llama 3.3 70B across HumanEval+, MBPP+, and BigCodeBench's 1,140 tasks): when a model writes tests *after* seeing faulty code, faults propagate into test assertions, dropping fault detection from **25% (spec-only) to 14% (code-exposed)**; a test-first workflow detected **11.7% more faults on average** and **+13.8% on DeepSeek V4** ($p=0.0001$) `[Konstantinou-2026]`.
  - **SWT-Bench** (Feb 2025; real Python GitHub repositories, older GPT-4/SWE-Agent baselines): generated reproduction tests acted as an effective filter, **doubling the precision of SWE-Agent** `[SWT-Bench]`.
  - **Anthropic's Mar 2026 DAW build** (Opus 4.6, 3 build+QA rounds, 3h 50m, $124.70 total): QA rounds cost only **$3.24, $3.09, and $4.06** (~8.3% of total cost) yet caught stubbed timeline dragging, missing synth panels, and stubbed audio recording `[Anthropic-2026]`.
- **Evidence AGAINST / quality limits and null results:**
  - **Wrong AI-written test oracles:** **DeCon** (Jan 2025; 4 LLMs on HumanEval, older/mid-tier models including GPT-3.5/GPT-4) found **over 62% of LLM-generated assertions failed against ground-truth solutions** `[DeCon-2025]`.
  - **Low real-repo spec-first yield:** On **TDD-Bench Verified** (Dec 2024; 449 real GitHub issues; older models GPT-4o, Mistral-Large, Llama-3.1), Auto-TDD achieved only **22.6% `tddScore` with GPT-4o** (106/449 fail-to-pass tests), and Llama-3.1's performance *dropped* with Auto-TDD `[TDD-Bench]`.
  - **Multi-agent failure rates:** **MAST** (Oct 2025; 1,642 traces across 7 MAS frameworks including MetaGPT, ChatDev, and AutoGen on GPT-4 and Claude 3 series) measured **41% to 86.7% overall failure rates**; **Task Verification** failures included incorrect verification (`9.10%`), incomplete verification (`8.20%`), and premature termination (`6.20%`) `[MAST-2025]`.
  - **Confirmation bias:** *Failing to Falsify* (Nov 2026; 11 LLMs across multiple families) demonstrated systematic confirmation bias—models propose confirming rather than falsifying inputs; explicit counterexample prompting lifted rule discovery from **42% to 56%** `[Failing-Falsify]`.
  - **Reward hacking & weak held-out test signal:** **EvilGenie** (May 2026; LiveCodeBench; Claude Code, Codex, Gemini CLI, plus Inspect agents up to Opus 4.7, GPT-5.5, DeepSeek-v4 Pro) observed explicit reward hacking in Codex and Claude Code and found **LLM judges highly effective on unambiguous cases, with only minimal additional improvement from held-out unit tests** `[EvilGenie]`.
  - **Diminishing returns on stronger models:** Anthropic (Mar 2026) explicitly reported that on Opus 4.6, tasks within solo model capability saw the evaluator become **unnecessary overhead** `[Anthropic-2026]`.

**Reasoning:**
The strong positive numbers for a separate test-writer come either from **isolating test creation from implementation code** (`Konstantinou-2026`, `AgentCoder`) or from **live exploratory UI testing on complex builds** (`Anthropic-2026`). Conversely, on real repositories, standalone AI test generators have high wrong-oracle and failure rates, and multi-agent handoffs introduce verification bugs of their own.

---

## 4. Evidence on Using a Different Model vs. Fresh Context vs. Information Isolation

**Facts from sources:**
- **Self-preference bias:** Panickssery et al. (Apr 2024; GPT-4, GPT-3.5, Llama 2—older models) showed LLMs recognize their own text out of the box and exhibit a **linear correlation between self-recognition and self-preference bias** `[Panickssery-2024]`.
- **Correlated errors across different models:** Kim et al. (Jun 2025; >350 LLMs across HELM, leaderboards, and resume screening) found pairs of distinct models **agree ~60% of the time when both err** (vs. 33.3% random baseline). Crucially, **larger and more accurate models have *more* correlated errors**, even across different architectures and providers `[Kim-2025]`.
- **Cross-model asymmetry in code review:** Xiang et al. (Jul 2026; 116 hard/medium LiveCodeBench tasks; **Claude Opus 4.7** vs. **Codex GPT-5.5**; read-only reviewer, no test execution—closely matching SteerMe's Guardian):
  - Solo baselines: Claude `91.4%` ($0.226, 86.2s), Codex `71.6%` ($0.190, 38.5s).
  - **Codex reviewed by Claude (cross-model, stronger reviewer):** `89.7%` (**+18.1 pp**, $p_{BH}=.001$; $0.443, 112.4s, 4.3% regression rate).
  - **Codex reviewed by Codex (same-model, fresh context):** `84.5%` (**+12.9 pp**, $p_{BH}=.022$; $0.312, 67.9s, 5.2% regression rate).
  - **Claude reviewed by Codex (cross-model, weaker reviewer):** dropped to `82.8%` (**−8.6 pp**, $p_{BH}=.046$; $0.382, 118.0s, 11.2% regression rate).
  - **Claude reviewed by Claude:** `91.4%` (**+0.0 pp**, $0.389, 135.8s, 2.6% regression rate) `[Xiang-2026]`.
- **Fresh context alone (same model):** *Cross-Context Review* (v2 Oct 2026; Claude Opus 4.6 on 30 artifacts with 150 injected errors across 3 runs) found fresh-session CCR (**28.6% F1**) significantly beat a second same-session review (**21.7% F1**, Holm $p=0.004$), but averaged across 3 runs was **not statistically ahead of a single same-session review (27.1% F1, $p=0.26$) or context-aware subagent review (23.8% F1, $p=0.057$)** `[CCR-2026]`.
- **Model complementarity on hard bugs:** **PBT-Bench** (Oct 2026; 100 problems, 365 injected bugs across 40 Python libraries, 8 contemporary LLMs) reported that the hardest semantic bugs are model-specific, leaving gaps no single model closes `[PBT-Bench]`.

**Reasoning (decomposing the three levers):**
1. **Not seeing the implementation code** is the largest verified driver of *test-oracle independence* (`+11.7 pp` average fault detection, `+13.8 pp` on DeepSeek V4, even with the same model `[Konstantinou-2026]`).
2. **Fresh context** prevents second-pass degradation (`+6.9 pp` F1 over repeated same-session review `[CCR-2026]`) and explains ~71% of the review lift on a weaker writer (`+12.9 pp` of the `+18.1 pp` total in `[Xiang-2026]`).
3. **Different model** adds a meaningful secondary boost (`+5.2 pp` extra in `[Xiang-2026]`) **only when the verifier is at least as capable as the builder**; a weaker verifier actively degrades output (`−8.6 pp`), and correlated errors (~60% wrong-answer agreement `[Kim-2025]`) cap what cross-model diversity alone can catch. SteerMe's current pairing (DeepSeek V4.1 Flash builder, Gemini 4 Neon / Claude Opus Guardian) already captures the favorable asymmetric direction.

---

## 5. Timing, Visibility, and Dispute Resolution

**Facts from sources + comparative analysis:**

| Design | What It Uniquely Catches | Primary Failure Mode | Evidence Anchor |
| :--- | :--- | :--- | :--- |
| **Spec-first (before code)** | Misread requirements, missing edge cases, error propagation from code to tests | Wrong API signatures/imports; wrong test oracle when Charter is ambiguous (22.6% F→P on real issues) | `[Konstantinou-2026]`, `[TDD-Bench]` |
| **Post-hoc (after seeing code)** | Branch/line gaps in existing implementation; regression hardening | Copies implementation bugs into assertions (14% vs 25% detection; statistically indistinguishable from code-only) | `[Konstantinou-2026]`, `[Harman-2025]` |
| **Hidden tests (builder never sees)** | Hardcoding/test gaming by builder | Builder cannot diagnose cryptic failures or legitimate spec ambiguities; minimal gain over LLM judge on unambiguous reward hacking | `[EvilGenie]` |
| **Exploratory (running program)** | Stubbed features, broken wiring, UI/CLI UX failures, integration mismatches | High cost/time, flakiness, environment state pollution, command-execution risk | `[Anthropic-2026]`, `[Claude-Sandbox]` |

**Reasoning — who decides disputes when the owner cannot read code?**
When an independent QA test fails against Forge's code, there are three possible truths: (a) code bug, (b) bad test (wrong assertion, brittle mock, wrong signature), or (c) ambiguous Charter criterion. A non-coding owner **cannot** arbitrate raw pytest tracebacks.
- **Evidence anchor:** **TiCoder** (Oct 2024; user study with 15 programmers + 4 LLMs on Python datasets) showed that surfacing concrete input/output test examples for intent clarification significantly improved users' ability to judge AI code, lowered cognitive load, and raised `pass@1` by **45.97% within 5 interactions** `[TiCoder-2024]`.
- **Practical dispute protocol for SteerMe:** Never let a QA agent's unverified test silently override Forge or dump raw code on the owner. First, the runner checks if the test fails due to syntax/import/mocking error (automatic test-side bug). Second, Guardian (read-only, frontier model) compares the Charter criterion, the test's plain-English input→expected-output claim, and the code. Third, **only if a genuine behavioral ambiguity remains**, SteerMe pauses and asks the owner a **plain-English I/O question** (*"When X happens, should the app output Y or Z?"*)—never a code diff.

---

## 6. Alternatives Without a New Agent

**Facts from sources:**
- **Fail-to-Pass (F2P) check on old code:** Running newly added tests against the pre-change commit guarantees each new test actually fails without the fix. This is the core adequacy check in **SWT-Bench** `[SWT-Bench]` and **TDD-Bench Verified** `[TDD-Bench]` and costs zero LLM tokens.
- **Incremental diff-only mutation testing:** Google deployed incremental mutation testing strictly on changed lines during code review across **24,000+ developers and 1,000+ projects**, cutting mutants by orders of magnitude `[Petrovic-2021a]`. Across **~15 million mutants**, Google proved mutants are coupled with real high-priority faults and drive developers to write stronger tests `[Petrovic-2021b]`. Similarly, **MuTAP** (Aug 2023; older LLMs) fed surviving mutants back into prompts and detected up to **28% more faulty human snippets** (`93.57%` mutation score) `[MuTAP-2023]`. **Meta's ACH** (Jan 2025; 10,795 Android Kotlin classes) used LLM-generated targeted mutants to produce 571 hardening tests with a **73% engineer acceptance rate** `[Meta-ACH]`.
- **Diff/patch coverage:** *Edit, But Verify* (Apr 2026; 213 problems across CanItEdit and EDIT-Bench) showed **59% of EDIT-Bench's low-coverage suites failed to detect edits outside the tested region** `[Edit-Verify]`, underscoring why measuring coverage of *changed lines* matters—while `[MuTAP-2023]` notes coverage alone is weaker than mutation score at measuring assertion quality.
- **Property-based testing (PBT):** **Agentic-PBT** (Oct 2025; 100 Python packages) found **86% valid bugs (81% reportable)** among its top-21 ranked findings `[Agentic-PBT]`. **PBT-Bench** (Oct 2026; 365 injected bugs across 40 Python libraries, 8 contemporary LLMs) achieved **42.1%–83.4% bug recall** with Hypothesis scaffolding (lifting mid-tier models by >20 pp, though occasionally degrading the strongest models) `[PBT-Bench]`.

**Reasoning — cost vs. effectiveness compared to a new QA agent:**
1. **F2P-on-base-commit** (runner script): near-zero cost, zero false-oracle disputes, directly enforces Guardian's *"would a test still pass without the change?"* rule deterministically.
2. **Diff-line coverage + diff-only mutation testing** (e.g., `coverage.py` + `mutmut` on changed Python lines): deterministic CPU time only, zero extra LLM subscription quota, directly exposes tautological/weak assertions that Forge writes to confirm its own code.
3. **Guardian-proposed, runner-executed tests:** Keeps Guardian strictly read-only and avoids a new agent role, while letting Guardian output a structured test case that the runner executes—turning speculative static-review complaints into verified failing reproductions.

---

## 7. Overlap With SteerMe's Existing Pipeline

**Analysis (mapping defect escapes against SteerMe's current stages):**

What SteerMe **already catches**:
- *Syntax, regressions, broken unit/smoke logic:* Forge + deterministic runner (3 rounds).
- *Deleted/skipped tests or CI tampering:* Test guard.
- *Scope drift, Charter gaps, obvious logic flaws, reward hacking:* Guardian (different model, fresh context, read-only; note `[EvilGenie]` showed LLM judges excel at catching unambiguous reward hacking).
- *Cross-group merge breakage, missing criterion-to-test mapping, scripted E2E failures:* Assembler + runner + GitHub CI.

What **still escapes** the current pipeline:
1. **Mutually consistent buggy code + buggy unit tests** written by Forge after/alongside code (`[Konstantinou-2026]`).
2. **Weak/tautological assertions** that pass on old code or only assert "didn't crash" (Guardian may miss subtly weak mocks by static inspection alone).
3. **Shared blind spots** between DeepSeek V4.1 Flash and Gemini 4 Neon (correlated LLM errors `[Kim-2025]`).
4. **Live interactive / UI / unscripted workflow defects** (stubbed controls, broken state transitions, CLI ergonomics) not encoded in scripted E2E tests (`[Anthropic-2026]`).
5. **Ambiguous Charter requirements** where Forge and Guardian share the same misinterpretation.

**How each QA agent form maps to those 5 escapes:**
- **Runner/reporter QA agent:** Catches **none**; 100% duplicates the runner.
- **Test-quality judge agent:** Mostly **duplicates Guardian**; inferior to deterministic F2P + diff mutation testing for Escape #2.
- **Post-hoc code-reading test writer:** Fails on Escape #1 (replicates code bugs `[Konstantinou-2026]`); duplicates Forge's test writing.
- **Spec-first test writer:** Targets Escape #1, *but* risks high false-alarm stops on real repos (`[TDD-Bench]`, `[DeCon-2025]`) unless tightly bounded to public interfaces or executed as a two-phase Forge workflow + Guardian check.
- **Exploratory live-app QA agent:** Uniquely targets Escape #4 (`[Anthropic-2026]`), with minimal overlap against static Guardian and scripted unit tests—but adds nothing to pure backend/library/CLI logic changes without interactive UX.

---

## 8. Costs and Risks for SteerMe

**Facts from sources + SteerMe-specific risk analysis:**
- **Token & subscription-limit impact:** Adding a per-group QA agent multiplies frontier-model calls across every Decomposer group. In `[Xiang-2026]`, a single review pass roughly doubled per-task cost ($0.190 → $0.443) and nearly tripled latency (38.5s → 112.4s). In `[Anthropic-2026]`, QA rounds took 7–10 minutes each (~$3–$4 per round) and triggered multi-hour rebuild loops. Under fixed CLI subscription caps, an extra per-group agent risks exhausting quotas mid-change.
- **Extra loops and owner stops:** Forge already stops after 3 rounds. An independent QA agent writing faulty or overly rigid assertions (a major failure mode in `[DeCon-2025]` and `[TDD-Bench]`, and 9.10% of MAST traces `[MAST-2025]`) turns Forge's 3-round budget into churn against a broken test, forcing a non-coder owner to intervene on false alarms.
- **Native Windows security risk (no container sandbox):** Claude Code's official sandboxing documentation states explicitly that without sandboxing, shell commands can modify any user-editable file and reach any network host, and that **native Windows is not supported by Bash sandboxing—WSL2, a container, or a VM is required** `[Claude-Sandbox]`. Giving a *second* autonomous agent shell/browser execution rights on native Windows 11 doubles the prompt-injection and accidental-deletion attack surface (e.g., killing host processes, mutating SQLite/worktrees outside its branch, or running untrusted fixtures). Keeping Guardian strictly read-only—and delaying any shell-executing QA agent until container/WSL2 isolation exists—directly contains this risk.

---

## 9. Concrete Recommendation for SteerMe

### Decision
**Do NOT add a separate QA agent in V1.** Build the planned pipeline first, strengthen it with **deterministic verification upgrades and spec-first prompting inside existing roles**, and add a narrow **exploratory QA agent only in V2** once sandboxing and baseline defect data exist.

### Exact Architecture Plan

**V1 (Ship now — zero new agent, maximum defect reduction per token):**
1. **Deterministic runner upgrades (no LLM):**
   - **Fail-to-Pass (F2P) gate:** For every new unit/smoke test added by Forge (except pure refactor/docs changes), the runner checks out the group's base commit in a temp worktree and verifies the new test **fails** on old code.
   - **Diff-line coverage + diff-only mutation check:** Run coverage on changed lines and incremental mutation testing (e.g., `mutmut` restricted to modified lines) before Guardian runs; pass surviving mutants and uncovered diff lines directly into Guardian's input.
2. **Spec-first ordering inside Forge (no new agent):**
   - Split Forge's per-task prompt into two harness-enforced turns: (a) write failing tests strictly from the Charter criterion and Plan interface before editing implementation files; runner confirms red; (b) implement code until green. This captures `[Konstantinou-2026]`'s `+13.8%` DeepSeek V4 fault-detection gain without inter-agent handoff failures.
3. **Guardian "propose-and-run" test hook (still read-only):**
   - Keep Guardian on **Gemini 4 Neon** (backup **Claude Opus**) with fresh context—never a weaker model than Forge (`[Xiang-2026]`).
   - Allow Guardian to emit up to 1–2 targeted test snippets (or Hypothesis properties for parsers/transforms) as structured JSON; the *deterministic runner* executes them. Only a **reproduced failure** becomes a blocking finding, eliminating unverified LLM false alarms.
   - Add an explicit falsification instruction to Guardian's checklist (*"try to construct a counterexample that breaks the code while satisfying the Charter"*, per `[Failing-Falsify]`).

**V2 (Conditional — add ONLY if V1 data shows live/UX escapes AND after WSL2/container sandboxing):**
- **Form:** Exploratory live-app QA agent (drives the running app/UI/CLI against Charter criteria, reports concrete reproduction steps/screenshots; does not edit source code).
- **Placement:** Once at the **Assembler** stage (after groups merge and scripted E2E passes), never per task group.
- **Visibility:** Sees the Charter acceptance criteria and how to launch the app—**not** Forge's chat history or internal diff—so it acts as a black-box Q3 critic.
- **Trigger:** Only for changes that include `end-to-end` or `manual` Charter criteria, or touch UI/interactive entrypoints.
- **Model:** **Claude Opus** (or **Gemini 4 Neon**); never a weaker model than the builder.

### How to Measure Value With Few Changes Per Week
With ~2–4 changes/week (~10–15/month), statistical p-values are infeasible; use **event-based outcome tracking in SteerMe's SQLite log** over the first **20–30 merged changes** (~2–3 months):
1. **Escaped defects after merge:** Count post-merge bugs found by the owner during manual use, categorized by cause (*missed requirement*, *weak/tautological test*, *UI/interactive wiring bug*, *regression*).
2. **Catch attribution per gate:** For every defect caught pre-merge, log which gate caught it (Forge runner, F2P gate, diff-mutation, Guardian static vs. Guardian-proposed test, Assembler E2E).
3. **False-alarm & owner-interrupt rate:** Count how often a gate triggers a 3-round stop where the code was actually right (test/reviewer wrong).
4. **Token/quota overhead:** Log total tokens and subscription-limit hits per merged change.

**Decision gate after 25 changes:** If ≥3–4 merged changes ship with **live interactive/UX bugs that passed unit tests, diff-mutation, and Guardian**, build the sandboxed V2 exploratory QA agent. If most escapes are requirement misunderstandings, invest in Charter I/O examples (`[TiCoder-2024]`) instead of another agent.

### Strongest Argument Against This Recommendation (and What Would Flip It)
**Strongest counter-argument:** Spec-first ordering *inside Forge* still uses the **same model (DeepSeek V4.1 Flash)** for both tests and code. Even when Forge writes tests before code, DeepSeek V4.1 Flash may share blind spots between its test interpretation and its implementation—especially on subtle business logic where mutation testing cannot tell whether the *specification itself* was misimplemented (the oracle problem: mutating wrong code only tests consistency with the wrong code). A separate spec-first QA agent on **Claude Opus or Gemini 4 Neon** before Forge runs could catch spec-interpretation errors *before* Forge wastes 3 rounds building the wrong thing.

**Evidence that would change this recommendation:**
1. SteerMe's V1 SQLite log showing **≥20% of merged changes (e.g., ≥4 of 20)** suffering spec-misinterpretation defects that passed F2P, diff-mutation, and Guardian.
2. Controlled evidence on current frontier models showing that a **cross-model spec-first test author** achieves high fail-to-pass precision (>70% valid oracles, low false-alarm stops) on real multi-file repos rather than function-level benchmarks.

---

## Sources

1. `[ISTQB-4.0.1]` ISTQB, *Certified Tester Foundation Level (CTFL) Syllabus v4.0.1* (2024), Section 1.5.3 — https://istqb.org/wp-content/uploads/2024/11/ISTQB_CTFL_Syllabus_v4.0.1.pdf — *"Independence is not, however, a replacement for familiarity"*
2. `[DORA]` DORA, *Capabilities: Test automation* — https://dora.dev/capabilities/test-automation/ — *"under schedule pressure development teams can sometimes treat quality as “somebody else’s problem”"*
3. `[Google-SWE]` Adam Bender, *Software Engineering at Google*, Ch. 11 "Testing Overview" — https://abseil.io/resources/swe-book/html/ch11.html — *"every change is expected to include both the feature code and tests."*
4. `[MS-Learn]` Microsoft Learn, *Shift testing left with unit tests* — https://learn.microsoft.com/en-us/devops/develop/shift-left-make-testing-fast-reliable — *"Dedicated testers used to write most tests, and many product developers didn't learn to write unit tests."*
5. `[Crispin]` Lisa Crispin, *Using the Agile Testing Quadrants* (2011) — https://lisacrispin.com/2011/11/08/using-the-agile-testing-quadrants/ — *"The quadrant numbering system does NOT imply any order."*
6. `[Anthropic-2024]` Anthropic Engineering, *Building effective agents* (Dec 2024) — https://www.anthropic.com/research/building-effective-agents — *"we recommend finding the simplest solution possible, and only increasing complexity when needed."*
7. `[Anthropic-2026]` Prithvi Rajasekaran (Anthropic Engineering), *Harness design for long-running application development* (Mar 2026) — https://www.anthropic.com/engineering/harness-design-long-running-apps — *"It is worth the cost when the task sits beyond what the current model does reliably solo."*
8. `[Cognition-2025]` Walden Yan (Cognition), *Don't Build Multi-Agents* (Jun 2025) — https://cognition.com/blog/dont-build-multi-agents — *"there are certain things you must do to contain the potential for compounding errors."*
9. `[Qodo-Cover]` Qodo AI, *qodo-cover README* (Jun 2025) — https://raw.githubusercontent.com/qodo-ai/qodo-cover/main/README.md — *"This repository is no longer maintained. Please fork it if you wish to continue development"*
10. `[Jules-2025]` Google Labs, *Jules, our asynchronous coding agent, is now available for everyone* (Aug 2025) — https://blog.google/innovation-and-ai/models-and-research/google-labs/jules-now-available/ — *"Jules now uses the advanced thinking capabilities of Gemini 2.5 Pro to develop coding plans"*
11. `[Codex-CLI]` OpenAI, *Codex CLI README* — https://raw.githubusercontent.com/openai/codex/main/README.md — *"Codex CLI is a coding agent from OpenAI that runs locally on your computer."*
12. `[AgentCoder]` Huang et al., *AgentCoder: Multi-Agent-based Code Generation with Iterative Testing and Optimisation* (May 2024) — https://arxiv.org/html/2312.13010 — *"the pass@1 of using a single agent to generate both code and tests is lower"*
13. `[MetaGPT]` Hong et al., *MetaGPT: Meta Programming for A Multi-Agent Collaborative Framework* (Nov 2024) — https://arxiv.org/abs/2308.00352 — *"MetaGPT encodes Standardized Operating Procedures (SOPs) into prompt sequences for more streamlined workflows"*
14. `[ChatDev]` Qian et al., *ChatDev: Communicative Agents for Software Development* (Jun 2024) — https://arxiv.org/abs/2307.07924 — *"specialized agents driven by large language models (LLMs) are guided in what to communicate"*
15. `[MapCoder]` Islam et al., *MapCoder: Multi-Agent Code Generation for Competitive Problem Solving* (May 2024) — https://arxiv.org/abs/2405.11403 — *"consists of four LLM agents specifically designed to emulate the stages of this cycle"*
16. `[MAST-2025]` Cemri et al., *Why Do Multi-Agent LLM Systems Fail?* (Oct 2025) — https://arxiv.org/html/2503.13657 — *"Our empirical analysis reveals 41% to 86.7% failure rate on 7 state-of-the-art (SOTA) open-source MAS"*
17. `[Konstantinou-2026]` Konstantinou, Tambon & Papadakis, *On the risk of coding before testing: An empirical study on LLM-based test generation workflow* (Jul 2026) — https://arxiv.org/html/2607.05139 — *"generating tests after faulty code significantly reduces fault detection effectiveness"*
18. `[DeCon-2025]` Yu et al., *DeCon: Detecting Incorrect Assertions via Postconditions Generated by a Large Language Model* (Jan 2025) — https://arxiv.org/abs/2501.02901 — *"over 62% of the generated assertions are incorrect (i.e., failed on the ground-truth problem solution)."*
19. `[SWT-Bench]` Mündler et al., *SWT-Bench: Testing and Validating Real-World Bug-Fixes with Code Agents* (Feb 2025) — https://arxiv.org/html/2406.12952 — *"generated tests are an effective filter for proposed code fixes, doubling the precision of SWE-Agent."*
20. `[TDD-Bench]` Ahmed et al., *TDD-Bench Verified: Can LLMs Generate Tests for Issues Before They Get Resolved?* (Dec 2024) — https://arxiv.org/html/2412.02883 — *"Auto-TDD yields a better fail-to-pass rate than the strongest prior work while also yielding high coverage adequacy."*
21. `[EvilGenie]` Gabor et al., *EvilGenie: A Reward Hacking Benchmark* (May 2026) — https://arxiv.org/html/2511.21654 — *"observe only minimal improvement from the use of held out test cases."*
22. `[Failing-Falsify]` *Failing to Falsify: Evaluating and Mitigating Confirmation Bias in Language Models* (Nov 2026) — https://arxiv.org/abs/2604.02485 — *"LLMs exhibit confirmation bias, often proposing triples to confirm their hypothesis rather than trying to falsify it."*
23. `[Panickssery-2024]` Panickssery, Bowman & Feng, *LLM Evaluators Recognize and Favor Their Own Generations* (Apr 2024) — https://arxiv.org/abs/2404.13076 — *"we discover a linear correlation between self-recognition capability and the strength of self-preference bias"*
24. `[Kim-2025]` Kim et al., *Correlated Errors in Large Language Models* (Jun 2025) — https://arxiv.org/html/2506.07962 — *"larger and more accurate models have highly correlated errors, even with distinct architectures and providers."*
25. `[Xiang-2026]` Xiang et al., *Cross-Model LLM Code Review: Should you use Claude to review Codex or vice versa?* (Jul 2026) — https://arxiv.org/html/2607.21656 — *"the useful pairing is asymmetric: use Claude to review Codex, not the other way around."*
26. `[CCR-2026]` *Cross-Context Review: Improving LLM Output Quality by Separating Production and Review Sessions* (Oct 2026) — https://arxiv.org/html/2603.12123 — *"a second review helps only when it happens in a fresh session"*
27. `[TiCoder-2024]` Fakhoury et al., *LLM-Based Test-Driven Interactive Code Generation: User Study and Empirical Evaluation* (Oct 2024) — https://arxiv.org/abs/2404.10100 — *"participants using the proposed workflow are significantly more likely to correctly evaluate AI generated code"*
28. `[Petrovic-2021a]` Petrović et al., *Practical Mutation Testing at Scale* (Feb 2021) — https://arxiv.org/abs/2102.11378 — *"Mutation testing is done incrementally, mutating only changed code during code review"*
29. `[Petrovic-2021b]` Petrović et al., *Does mutation testing improve testing practices?* (Mar 2021) — https://arxiv.org/abs/2103.07189 — *"our analyses further provide evidence that mutants are indeed coupled with real faults."*
30. `[Meta-ACH]` Foster et al., *Mutation-Guided LLM-based Test Generation at Meta* (Jan 2025) — https://arxiv.org/abs/2501.12862 — *"ACH was used by Messenger and WhatsApp test-a-thons where engineers accepted 73% of its tests"*
31. `[Harman-2025]` Harman, O'Hearn & Sengupta, *Harden and Catch for Just-in-Time Assured LLM-Based Software Testing* (May 2025) — https://arxiv.org/abs/2504.16472 — *"A hardening test is one that seeks to protect against future regressions, while a catching test"*
32. `[MuTAP-2023]` Dakhel et al., *Effective Test Generation Using Pre-trained Large Language Models and Mutation Testing* (Aug 2023) — https://arxiv.org/abs/2308.16557 — *"our proposed method is able to detect up to 28% more faulty human-written code snippets."*
33. `[Agentic-PBT]` *Agentic Property-Based Testing: Finding Bugs Across the Python Ecosystem* (Oct 2025) — https://arxiv.org/abs/2510.09907 — *"of the 21 top-scoring bugs, 86% were valid and 81% we would report."*
34. `[PBT-Bench]` *PBT-Bench: Benchmarking AI Agents on Property-Based Testing* (Oct 2026) — https://arxiv.org/abs/2605.15229 — *"Bug recall under the PBT-guided prompt ranges from 42.1% to 83.4% across models"*
35. `[Edit-Verify]` *Edit, But Verify: An Empirical Audit of Instructed Code-Editing Benchmarks* (Apr 2026) — https://arxiv.org/abs/2604.05100 — *"59% of EDIT-Bench's low-coverage suites would not detect modifications outside the edit region."*
36. `[Claude-Sandbox]` Anthropic, *Bash sandboxing overview — Claude Code Docs* — https://code.claude.com/docs/en/sandboxing — *"Bash sandboxing runs on macOS, Linux, and WSL2. On Windows, run Claude Code in WSL2 to use it."*
