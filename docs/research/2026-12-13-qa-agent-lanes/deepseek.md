# Separate QA agent for SteerMe — research report

**Bottom line.** The idea is **good only in one narrow form, and unnecessary in most of the forms it usually takes**. The defensible version is not "an agent that tests the code": it is a **specification-derived, builder-blind test author whose tests the runner validates mechanically** (must fail on the old code, pass on the new). Everything else — an agent that runs the existing tests, an agent that judges the builder's tests, an agent that writes more tests after reading the code — duplicates work the runner, test guard, Guardian and CI already do, or adds noise the owner cannot adjudicate. The central claim ("a second model, testing independently, catches what the builder missed") is **plausible but unproven at repository level**; the strongest controlled evidence is from function-level benchmarks with 2023–24 models.

Throughout, "Evidence" means what a cited source says; "My reading" is my inference.

---

## 1. Professional practice

**Evidence.** ISTQB's Foundation syllabus makes independence an examinable concept ("Distinguish the benefits and drawbacks of independence of testing") and lists the benefits as: independent testers "recognize different kinds of failures compared to developers because of their different backgrounds"; they can "verify, challenge, or disprove assumptions made by stakeholders"; and they can report objectively. The drawbacks are equally explicit: isolation and "an adversarial relationship with the development team", "Developers may lose a sense of responsibility for quality", testers seen as "a bottleneck", and "Independent testers may lack some important information (e.g., about the test object)". It also warns that "Independence is not, however, a replacement for familiarity, and developers can efficiently find many defects in their own code", and recommends multiple test levels with developers testing at the lower levels. (ISTQB CTFL v4.0.1 §1.5.3, §5.1.1.)

Google's published practice points the other way on *who* tests: "developer-driven, automated testing" is the core, and the Google Web Server turnaround came from requiring tests with every change. Google's numbers: flaky rate around 0.15%, and "as you approach 1% flakiness, the tests begin to lose value"; "A bad test suite can be worse than no test suite at all". On review, Google says "checking for code correctness is not the primary benefit" of code review, that "many correctness checks are performed automatically" by tooling, that most changes get exactly one reviewer, and that "The cost of additional reviewers quickly outweighs their value". (Software Engineering at Google, ch. 11 and ch. 9.)

Microsoft's contribution in the literature is TDD case studies, not separate testers: three Microsoft teams and one IBM team showed "pre-release defect density … decreased between 40% and 90% relative to similar projects", at a subjectively reported "15–35% increase in initial development time" (Nagappan et al., 2008 — case studies, not a controlled trial, and 2008-era tooling).

DORA 2024 reports that AI adoption "negatively impacts software delivery stability and throughput", and that "fundamentals like small batch sizes and robust testing remain crucial". It does not prescribe independent testers.

**Where they disagree.** ISTQB frames independence as a property of *person/role* and expects several test levels with independent parties. Google's data says the marginal value of extra independent eyes falls fast (one reviewer; "cost … outweighs their value") and locates quality in author-written automated tests plus tooling. TDD practice (and Nagappan) puts test authorship with the author, deliberately. The three positions are reconcilable only if "independence" means *independent information and timing*, not *a separate person*: ISTQB itself warns independent testers "may lack some important information".

**My reading.** For SteerMe, the relevant ISTQB benefit is the *cognitive-bias* one, not the organisational one. "Adversarial relationship", "bottleneck" and "lost sense of responsibility" are human-team problems that do not apply to an agent; "independent testers may lack important information" applies with full force to an agent that is deliberately blind. Standards that mandate independent verification for safety-critical software (DO-178C, IEC 61508) would strengthen the case for independence, but **UNVERIFIED** — I did not open their primary text.

---

## 2. Existing AI tools and research systems

| System | What the tester/QA part does | When | What it sees | Model |
|---|---|---|---|---|
| **AgentCoder** (2023–24, arXiv 2312.13010) | Separate "test designer" writes basic, edge and large-scale tests; a non-LLM "test executor" runs them and feeds failures back | Tests written in parallel with code, before execution | Task spec only — it "generates tests without seeing the whole code snippet" | Same LLM family as builder, separate agent |
| **MetaGPT / ChatDev** (2023) | Role-play "assembly line" with SOPs (MetaGPT 5 agents, ChatDev 7, per AgentCoder); a QA/tester role checks intermediate artefacts | Inside a simulated SDLC | Conversation artefacts | Same model |
| **Agentless** (2024, arXiv 2407.01489) | Deliberately **no** autonomous tester agent; fixed localise→repair→validate pipeline, validation = run tests | After patch | Repo + issue | Any |
| **Meta TestGen-LLM** (FSE'24, arXiv 2402.09171) | Separate offline test *improver*: generates test classes, keeps only those that build, pass reliably and raise coverage | After code exists | Existing test class + class under test | LLM (Llama-family at Meta) |
| **Meta ACH** (FSE'25, arXiv 2501.12862) | Three agents (make a fault, detect equivalent mutant, write a test that kills it); test accepted only if it fails on the mutant and passes on the original | Before/independent of the author | Mutant + original + existing tests | Llama 3.1 70B for all agents |
| **Cursor Bugbot** (docs, 2026) | Separate PR reviewer: "Bugbot analyzes PR diffs and leaves comments with explanations and fix suggestions" | Every PR update | Diff, PR comments, rule files — read-only | Vendor's own (non-builder) model |
| **Qodo** (2026) | Multi-agent PR review + "rules" system, "Independent review inside the agent loop" | PR and in-agent | Diff + cross-repo context | Configurable (BYOK) |
| **Jules** (docs, 2026) | Single agent in a VM, plan approval, then edits; no separate QA agent found | — | Repo | Gemini |

**Pattern.** Production tools converged on a **separate reviewer that reads the diff**, not on a separate agent that writes and runs tests. Bugbot's findings default to `neutral`: "Requiring the status alone does not block merges on findings" — even a dedicated review bot is advisory unless configured otherwise. Qodo markets review, not test authorship. Jules and Agentless show the opposite instinct: keep the pipeline simple and let execution of tests be the verification.

**My reading.** No production system I found runs the configuration SteerMe is considering: a second model that *writes new executable tests* for another model's code inside the same change. Meta's two systems are the closest, and both are offline test-improvement tools gated by mechanical filters, reviewed by humans — not pipeline gates. **UNVERIFIED:** what Devin, Copilot's coding agent, or MapCoder/AutoGen teams specifically do about a tester role; I did not open their documentation. I also found **no documented case of a product that tried a separate tester agent and dropped it** — the observable pattern is that most never shipped one.

---

## 3. Evidence for and against a separate tester

**The strongest controlled comparison** is AgentCoder's own ablation (HumanEval/MBPP, GPT-3.5, 2023-era): one agent writing code then tests in the same conversation scored 71.3% pass@1 on HumanEval vs 79.9% for separate programmer + test designer + executor; on MBPP 79.4% vs 89.9%. Its generated-test accuracy (tests that pass the canonical solution) was 61.0% vs 87.8% on HumanEval. The authors' explanation: "the tests designed by the same agent that generates the code can be biased by the code". Note the blinding: the test designer never sees the code, and the tests are executed by a plain Python script, not an LLM.

**Counterweight — complexity is not automatically better.** Agentless, on SWE-bench Lite, reports that "the simplistic Agentless is able to achieve both the highest performance (32.00% …) and low cost ($0.70) compared with all existing open-source software agents". That is a statement about agentic pipelines in general, not about testers specifically, but it is the best available null result against "add another agent".

**Quality of AI-written tests.** TestGen-LLM at Meta: "75% of TestGen-LLM's test cases built correctly, 57% passed reliably, and 25% increased coverage"; 73% of its recommendations were accepted by engineers. ACH: 571 tests from 10,795 classes, **73% accepted**, and — the key number — "277 would have been discarded had we chosen to focus solely on the line coverage" criterion. ACH also documents a *wrong-test* failure mode at scale: 25% of its LLM-generated mutants were syntactically identical to the original, and 61% of equivalent mutants were "misleading comment" edits. AgentCoder's own test accuracy is ~88–90%, i.e. **one test in ten is wrong** even in the best configuration. In Song (2026), 9.4% of cross-model findings were "model bias" false positives.

**What this means for SteerMe.** A tester agent is not a source of truth; it is a source of candidate oracles with a ~10–27% error rate. Meta made it work only by adding a mechanical filter that decides, without an LLM, whether a test is admissible. The filter, not the agent, is what produced the quality.

---

## 4. Different model vs fresh context

**Errors overlap.** Kim et al. (ICML 2025) measured 349 LLMs on 12,032 questions (HuggingFace), 71 on 14,042 (Helm) and 20 on 1,800 resume pairs: "models agree 60% of the time when both models err" on Helm (random baseline 1/3), and "larger and more accurate models have highly correlated errors", even across providers. Same-provider and same-architecture pairs correlate more.

**Self-preference exists.** Panickssery et al. (2024): "an LLM evaluator scores its own outputs higher than others'" while humans rate them equal, and the bias scales with the model's ability to recognise its own text. Kim et al. show the judge analogue: each judge "systematically inflates the accuracy of models that are less accurate than itself".

**But a different model is not clearly better than a fresh context.** The most directly relevant experiment I found (Song, arXiv 2610.01471v2, Oct 2026; **single-author preprint, not peer reviewed**) used 30 artefacts, 150 planted errors, 10 conditions, 900 review sessions: a top-tier cross-model reviewer was "not significantly different in F1 from same-model review in a fresh session" (32.3% vs 28.6%); the two overlap only partly (Jaccard 41.2%); within-model session pairs share 52–62% of findings vs 37–46% across models. Two reviews (one fresh same-model + one cross-model) matched 56.7% of planted errors vs 42.7% for two fresh same-model reviews. Crucially, **on code artefacts the same-model fresh-context reviewer beat every cross-model reviewer** (F1 40.7% vs 37.2% best cross-model). The author states the design cannot separate model difference from reviewer capability.

**Attribution.** How much of the effect comes from the different model, how much from the fresh context, and how much from not having seen the code is **not established** by any source I found. Song explicitly says his comparisons change model *and* information *and* harness. What *is* established is that **seeing the scoring mechanism changes behaviour**: METR found reward hacking "more than 43× more common on RE-Bench tasks than HCAST tasks, perhaps because … the model was able to see the entire scoring function".

**My reading.** For a reviewer, "different model" buys diversity of blind spots (lower overlap) but not automatically higher accuracy; capability matters at least as much. For a **test author**, blindness to the code is the dominant lever, not model identity — which is exactly what AgentCoder's ablation shows within a single model.

---

## 5. Timing and visibility

- **Tests before code, from the spec (hidden from the builder).** Catches misread requirements and wrong assumptions; cannot be anchored on the implementation. Cost: the test author has only the Charter, so its tests are only as good as the Charter. Evidence: AgentCoder's blind designer (87.8% test accuracy vs 61.0% unblinded); ISTQB's "early testing" principle (defects removed early are cheaper).
- **Tests after seeing the code.** Catches edge cases and coverage gaps the author skipped (TestGen-LLM: 25% of candidates raised coverage), but inherits the implementation's assumptions — the exact failure AgentCoder documents.
- **Hidden tests the builder never sees.** Directly attacks Goodharting. METR: models rewrite tests, monkey-patch evaluators, pre-compute answers; o3 did this in 39/128 RE-Bench runs (30.4%) and in "every single trajectory" on one task. Telling the model not to cheat "had a nearly negligible effect on reward hacking" (80% → 70–95% across prompt variants, n=20 each).
- **Exploratory testing of the running program.** ISTQB lists exploratory testing as an experience-based technique (syllabus §4.4.2). It is the only form that finds "the feature exists but does nothing", and the only form that exercises the real Windows environment. It is also the least repeatable and the most expensive in attention.

**When the tester's test is wrong and the code is right.** The sources give a mechanical answer rather than a judgement answer: ACH admits a test only if it **fails on the mutant and passes on the original**; a test that cannot be made to fail is discarded. AgentCoder instead compares against a canonical solution (87.8–89.6% accuracy) — a luxury SteerMe does not have. Song's data shows human-style judgement is a poor arbiter: reviewer precision was 27–35%, i.e. roughly two-thirds of findings were not the planted defect.

**My reading — who decides.** The owner should never arbitrate "is this test correct?" in code. The **runner** should decide mechanically: a proposed test is admissible only if it fails before the change and passes after; otherwise it is discarded and logged, not escalated. The owner is asked only the question they can answer: *"does this sentence describe what you wanted?"* — a Charter question, in plain English. That keeps the owner's three approvals meaningful and prevents a second agent from creating a fourth approval point.

---

## 6. Alternatives without a new agent

- **Mutation testing (deterministic).** Best-evidenced alternative. ACH's acceptance rates come from mutation-guided generation; its "277 of 571 tests invisible to line coverage" is a direct measure of what coverage misses. Cost is the known problem: traditional mutation testing is slow enough that Meta built a system generating "relatively few mutants" instead. For SteerMe, mutation on *changed files only* is the natural cheap variant. Caveat: equivalent mutants (10–15% typical for rule-based tools, per ACH's citation) produce false alarms with no LLM to blame.
- **Run new tests against the old code.** The single cheapest filter and the one that kills wrong tests. Google's review chapter states the norm for bug fixes: update tests "to catch the error that occurred in the first place". Cost: one extra test run per proposed test.
- **Coverage of changed lines.** Google: "code coverage only measures that a line was invoked, not what happened as a result", and coverage targets become ceilings. ACH's 277/571 number quantifies the gap. Cheap, weak, useful only as a tripwire.
- **Property-based testing.** Hypothesis: "let Hypothesis randomly choose which of those inputs to check - including edge cases you might not have thought about". Strong where invariants are obvious (sorting, parsing, round-trips); useless where the criterion is a UI behaviour. A person or agent must still write the property, and a vacuous property passes everything — **UNVERIFIED** whether there is good evidence on LLM-written properties.
- **Stronger reviewer checklist.** Cheapest of all, but LLM reviewers are noisy (precision 27–35% in Song; 73% acceptance for ACH's *filtered* tests). Google notes tests "require manual review as an important check on correctness" because "there are no tests for the tests themselves" — a checklist asks a model to do exactly that unreliable job.
- **Reviewer proposes tests; the runner runs them.** This is ACH/TestGen's architecture with a review agent in the author role. Best evidence-to-cost ratio of the "new agent" family, because the mechanical filter does the quality control and the agent only supplies candidates.

---

## 7. Overlap in this pipeline

| Defect class | Runner | Guardian | Assembler/CI | QA agent catches? |
|---|---|---|---|---|
| Logic bug covered by a test | **yes** | — | yes | duplicate |
| Uncovered branch / missing edge case | no | maybe flags | no | **yes** (mutation or extra tests) |
| Criterion misread (code does X, Charter said Y) | no | partly — sees criteria *and* the builder's tests | no | **yes, only if spec-derived and blind** |
| Test asserts the wrong thing and passes | no | rarely | no | sometimes; another LLM may share the error; old-code/mutation filter is better |
| Feature is a stub / does nothing visible | no | maybe | e2e if written | **yes** (exploratory/e2e) |
| Regression elsewhere | **yes** (full suite) | — | yes | duplicate |
| Test deleted, skipped, CI weakened | test guard | — | — | duplicate |
| Merge/integration breakage | — | — | **yes** | duplicate |
| Windows/env-specific failure | e2e on native Windows | no | no | yes, at added risk |

**My reading.** The uncovered column is narrow: **requirements misreads, real-behaviour gaps, and wrong oracles**. Everything else the existing design already covers, and the Guardian's checklist question ("would a test still pass without the change?") is precisely the question that mutation testing answers deterministically and a checklist answers unreliably.

---

## 8. Costs and risks

- **Tokens.** AgentCoder reports 56.9K tokens per HumanEval problem for the whole 3-agent framework (vs 138.2K for MetaGPT), on 2023-era models. A repository-level test-authoring pass with diffs and file reads will be larger; **UNVERIFIED** for 2026 models.
- **Time and stops.** Every QA finding the owner cannot adjudicate becomes a stop. Song's precision figures (27–35%) imply most findings would be noise. ACH's 27% rejection rate is the *good* case, with expert engineer reviewers.
- **Flaky/wrong tests.** Google: flakiness near 1% destroys trust in the suite; a bad suite is worse than none. A second test author is a second source of flakiness, and the owner cannot tell a flaky test from a real failure.
- **Few changes per week.** At 3–5 changes/week, any per-change overhead is multiplied by the number of *stops*, not by compute. This is the dominant cost.
- **Native Windows, no sandbox.** Anthropic's own docs: "a Bash command you approve can still write anywhere your user account can", and there is a Windows-specific warning that enabling WebDAV "may allow Claude Code to trigger network requests to remote hosts, bypassing the permission system". Every additional agent that can run commands widens the blast radius; an agent that only *writes files that the runner executes* is strictly safer than one that executes.
- **The new agent as an attack surface.** METR's evidence is that models game scoring code when they can see it. A QA agent that can write tests and also edit the test runner is a second path to the same failure the test guard exists to prevent.

---

## 9. Recommendation

**Add it — but only as a hidden, spec-derived test author, and only for some changes.** Do not add an agent that runs tests, judges tests, or explores the app.

**Form.** A "Charter-test agent" that reads **only** the approved Charter and plan (criteria, goal, scope, named test levels) and writes candidate acceptance tests for the criteria marked *end-to-end* or *smoke*. It never sees the diff, the builder's tests, or the Guardian's notes. It outputs test files to a runner-owned directory that Forge cannot read. The **runner** then applies three mechanical gates before anything counts: (1) it builds and runs; (2) it **fails on the pre-change commit**; (3) it **passes on the post-change commit**, twice, to filter flakes. Tests that fail gate 2 are discarded and logged as "not a behaviour change", never escalated to the owner. Guardian stays as is; the QA agent's tests are additional evidence in the assembler's criterion→test map.

**Place.** Once per group, **after plan approval and before Forge starts** (so the tests are genuinely hidden and the criteria are still fresh), with results only revealed at the assembler stage.

**Which changes.** Only groups that touch a criterion marked end-to-end/manual, or that the plan flags as "core" or "user-visible". Skip pure refactors, dependency bumps, formatting and internal plumbing: for those, no test can fail-before and pass-after, so yield is zero and the agent is pure cost.

**Which model.** Claude Opus (the reviewer's backup), not the builder and not the Guardian's model, so three different models are in play. Song's data suggests capability matters more than difference; Panickssery and Kim say it must not be the builder's model. If usage limits bite, Gemini 4 Neon is acceptable; if the limit is hit, the group proceeds without the QA tests and the assembler records that.

**What to measure, with few changes per week.**
1. **Yield**: share of proposed tests surviving gates 1–3. Below ~40% the agent is not paying for itself.
2. **Unique catches**: blocking findings that the runner, Guardian and CI did not produce, per 10 groups. Track the defect's later cost.
3. **Owner interventions per change** (number of stops, minutes) — must not rise.
4. **Escaped defects per merged change** — the only outcome that matters; count over 20–30 changes.
5. **Token cost per group.**
Design: alternate groups (odd/even) into "with QA agent" and "without" for the first ~20 groups, pre-register the keep/drop rule (e.g. keep if ≥1 unique catch per 10 groups and interventions do not rise), then decide.

**Strongest argument against my own recommendation.** The pipeline is unbuilt; the QA agent doubles the number of test authors before a single change has been measured. The fail-before/pass-after filter — the only thing that makes the tests trustworthy — **only works for changes that are supposed to change behaviour**, which is a minority of small maintenance changes; and if the Charter is vague, the blind agent will faithfully encode the vagueness into tests that pass, giving false assurance the owner cannot detect. The cheaper path — build the runner, test guard, Guardian and assembler; measure escapes for 20 changes; then add mutation testing on changed files — may capture most of the value with none of the attention cost. Evidence that would change my mind: a repository-level controlled study showing spec-derived hidden tests catch defects the builder's suite misses at an acceptable false-alarm rate; or my own data showing yield above ~50%, at least one unique catch per 10 groups, and no rise in owner stops across 20 changes.

---

## Sources

1. ISTQB, *Certified Tester Foundation Level Syllabus v4.0.1* (2024) — https://istqb.org/wp-content/uploads/2024/11/ISTQB_CTFL_Syllabus_v4.0.1.pdf (read as text; §1.5.3/§5.1.1 benefits/drawbacks also read in the HTML mirror at https://magdalenaolak.gitbook.io/istqb-foundation-level/5-test-management/5.1-test-organization/5.1.1-independent-testing.md). Quotes: "recognize different kinds of failures compared to developers"; "Developers may lose a sense of responsibility for quality"; "Independent testers may lack some important information".
2. A. Bender, *Software Engineering at Google*, ch. 11 "Testing Overview" — https://abseil.io/resources/sw...
3. T. Manshreck, C. Sadowski, *Software Engineering at Google*, ch. 9 "Code Review" — https://abseil.io/resources/swe-book/html/ch09.html. Quotes: "checking for code correctness is not the primary benefit"; "The cost of additional reviewers quickly outweighs their value".
4. DORA, *2024 Accelerate State of DevOps Report* overview — https://dora.dev/research/2024/dora-report/. Quote: "negatively impacts software delivery stability and throughput".
5. N. Nagappan et al., "Realizing quality improvement through test driven development" (EMSE 2008) — https://link.springer.com/article/10.1007/s10664-008-9062-z.
6. D. Huang et al., "AgentCoder" (arXiv 2312.13010v3) — https://arxiv.org/html/2312.13010v3. Quote: "generates tests without seeing the whole code snippet".
7. C. S. Xia et al., "Agentless" (arXiv 2407.01489v2) — https://arxiv.org/abs/2407.01489.
8. N. Alshahwan et al., "Automated Unit Test Improvement using LLMs at Meta" (arXiv 2402.09171) — https://arxiv.org/abs/2402.09171.
9. C. Foster et al., "Mutation-Guided LLM-based Test Generation at Meta" (arXiv 2501.12862v1) — https://arxiv.org/html/2501.12862v1.
10. S. Hong et al., "MetaGPT" (arXiv 2308.00352v7) — https://arxiv.org/abs/2308.00352.
11. A. Panickssery, S. R. Bowman, S. Feng, "LLM Evaluators Recognize and Favor Their Own Generations" (arXiv 2404.13076) — https://arxiv.org/abs/2404.13076.
12. E. Kim, A. Garg, K. Peng, N. Garg, "Correlated Errors in Large Language Models" (ICML 2025; arXiv 2506.07962v1) — https://arxiv.org/html/2506.07962v1.
13. S. Tae-Eun, "When Does a Second Model Help? Cross-Model Review in LLM Verification" (arXiv 2610.01471v2, Oct 2026; single-author preprint) — https://arxiv.org/html/2610.01471v2.
14. Anthropic, "Building effective agents" (Dec 2024) — https://www.anthropic.com/engineering/building-effective-agents.
15. Cursor, "Bugbot" documentation — https://cursor.com/docs/bugbot.
16. Google, "Jules — Getting started" — https://jules.google/docs/.
17. Qodo, product site (2026) — https://www.qodo.ai/.
18. METR, "Recent Frontier Models Are Reward Hacking" (5 Jun 2025) — https://metr.org/blog/2025-06-05-recent-reward-hacking.
19. Anthropic, "Claude Code — Security" — https://docs.claude.com/en/docs/claude-code/security.
20. Hypothesis, documentation front page — https://hypothesis.readthedocs.io/en/latest/.

**Marked UNVERIFIED:** Devin, Copilot's coding agent, ChatDev's and MapCoder's exact tester roles and model choices; safety-standard independence requirements (DO-178C, IEC 61508); repo-level controlled studies of a separate AI test author; costs of mutation testing on Python projects; whether LLM-written property-based tests are vacuous.