# Research report: should SteerMe add a separate QA agent?

**Verdict: good only in a narrow form, and still unproven for SteerMe.** Don’t add an agent that reruns tests the ordinary runner already runs. If you add one, trial a test designer that works from the approved Charter **before Forge writes code**, can’t see Forge’s changes, and has no command access. Let the ordinary runner execute its proposed tests. Start with changes that alter observable behavior or important logic; skip changes such as documentation-only edits. Keep the tests tied to named criteria and the owner-approved plan.

The evidence supports that design more clearly than it supports the broader claim that a different-model agent should test code after it has been written. Even for the test-first design, the studies use benchmarks rather than SteerMe’s projects and workflow. Treat the choice of model and the expected benefit as hypotheses to measure.

## 1. What professional testing practice says

ISTQB treats independence as a spectrum, from developers testing their own code through peer or dedicated testers to external testers. It says developers can efficiently find many defects in their own code, while some independence helps testers notice different failures and challenge assumptions. It recommends multiple test levels, with some handled independently. The listed drawbacks include slower feedback, weaker collaboration, bottlenecks, lost developer ownership of quality, and testers lacking useful implementation knowledge. [ISTQB Foundation Level syllabus](https://istqb-main-web-prod.s3.amazonaws.com/media/documents/ISTQB-CTFL_Syllabus_2018_v3.1.1.pdf#page=63)

DORA and Google emphasize fast, automated testing throughout development, with developers owning tests and testers contributing alongside them. DORA also gives testers a continuing role in exploratory, usability, and acceptance testing. Google recommends tests with narrow scope and notes that larger system tests tend to be slower, less reliable, and harder to debug. [DORA test automation](https://dora.dev/capabilities/test-automation/), [Google’s testing chapter](https://abseil.io/resources/swe-book/html/ch11.html)

Microsoft’s published guidance likewise combines automated pipeline testing with exploratory, manual, and user acceptance testing. It treats requirement traceability, clear test ownership, and test maintenance as part of the strategy. [Azure Test Plans](https://learn.microsoft.com/en-us/azure/devops/test/overview?preserve-view=true&view=azure-devops), [Azure testing practices](https://learn.microsoft.com/en-us/azure/well-architected/design-guides/testing)

The apparent disagreement is about *where to place independence*, not whether testing matters. ISTQB describes benefits of independent testing; DORA and Google warn against moving test ownership away from developers or postponing feedback to a separate phase. These positions fit together: keep developers responsible for fast, lower-level checks, and use independent perspectives where they can catch assumptions or exercise workflows the builders may miss. SteerMe’s runner and Guardian already cover much of that division.

## 2. What AI coding systems do

The examples distinguish **separate roles** from **different models**. A tester agent is not necessarily a model-independent tester.

| System or pattern | What the test or review role does | What this establishes |
|---|---|---|
| **AgentCoder** | A test designer generates cases; a separate executor runs them and feeds results to the programmer for refinement. | A multi-role, iterative pattern. The paper describes its tests as generated for the generated code; it does not establish a different model for the tester. [Paper](https://arxiv.org/abs/2312.13010) |
| **MetaGPT** | Its QA engineer responds after code is written by writing tests, running them, and returning feedback. | A separate QA role in the workflow, but no evidence here of a different-model requirement. [QA implementation](https://github.com/FoundationAgents/MetaGPT/blob/main/metagpt/roles/qa_engineer.py) |
| **ChatDev** | The workflow has testing after coding, split into static code review and dynamic system testing. | A staged reviewer/tester workflow; the paper does not establish that its roles use different models. [Paper](https://arxiv.org/abs/2307.07924) |
| **MapCoder** | A debugging agent refines a solution based on test outcomes. | Test feedback can be part of a multi-agent code-generation loop; this is not evidence that a different model independently designs tests. [Paper](https://arxiv.org/abs/2405.11403) |
| **Jules** | Its published workflow had one coding agent write code and tests, run them, and open a PR. Later it added visual verification for web apps. | Testing and visual checking need not be performed by an independent test author. Google announced Jules would wind down on December 31, 2026; it did not attribute that decision to dropping a QA feature. [Jules launch](https://jules.google/docs/changelog/2025-05-19), [changelog](https://jules.google/docs/changelog/) |
| **OpenAI’s engineering guidance** | Recommends a separate session for initial test generation, with tests reviewed by engineers and checked before implementation continues. Its code review guidance separately emphasizes high-signal findings and the cost of false alarms. | A primary-source example of separating test generation from implementation context, while retaining human ownership. [Engineering guide](https://cdn.openai.com/business-guides-and-resources/building-an-ai-native-engineering-team.pdf#page=12), [code verification](https://openai.com/safety-alignment/scaling-code-verification/) |
| **GitHub Copilot code review** | Can review pull requests separately and use repository context and optional agentic capabilities. | A separate review step is available; the docs do not establish that it is an independent test-authoring agent or that it reruns SteerMe’s tests. [Copilot code review docs](https://docs.github.com/en/copilot/concepts/agent-capabilities/agent-powered-workflows-and-operations/code-review) |

These are examples of designs, not proof that the extra role improves a real project’s outcomes. In particular, results from code-generation benchmarks do not show what would happen after SteerMe’s runner, test guard, Guardian, Assembler, and CI have all run.

**UNVERIFIED:** I did not confirm the owner’s stated model names, subscription entitlements, or the current tester/QA behavior of every named commercial tool, including Cursor, Devin, and Qodo. Nor did I find evidence that a product explicitly tried and then dropped a separate QA agent because it failed. Jules’ announced wind-down is a product-level event, not evidence about the value of independent testing.

## 3. Evidence on generated tests and a different model

A 2026 study of **1,140 programming tasks across 139 Python libraries** compared tests generated from a task description with tests generated after seeing an implementation. Across five evaluated models, including Claude Haiku 4.5 and DeepSeek V4 Flash, the task-description-only tests detected more faults. In its simulated workflows, the test-first setup improved fault detection over the code-first agentic setup by **7.9% to 17.7%**, with statistically significant differences. This supports withholding the implementation while designing tests. It does **not** show that another model is necessary: the comparison was about context and workflow, and the benchmark tasks are not SteerMe software changes. [Study](https://arxiv.org/abs/2607.05139)

The same paper found that line coverage did not consistently explain which test suites detected more faults. Its task-description-only approach also did not simply win by producing the largest suite. This cautions against treating test count or coverage as proof of test quality.

Other studies flag oracle errors: tests can encode the behavior the code happens to implement rather than the behavior the specification requires. A controlled study across **24 open-source Java repositories** found LLM-generated oracles could capture actual behavior instead of expected behavior. [Study](https://arxiv.org/abs/2410.21136)

AgentCoder’s benchmark results show why test quality matters as well as test execution. On HumanEval and MBPP, its GPT-4 test designer’s test accuracy was reported as **89.6% and 91.4%**. The paper warns that an incorrect expected result can mislead the programmer. But those benchmark numbers use older models and short programming tasks; they are not a forecast of SteerMe’s failure rate. AgentCoder’s reported pass@1 gains also compare a full iterative framework against other benchmark systems, so they cannot isolate the effect of a separate QA model. [AgentCoder results](https://arxiv.org/abs/2312.13010)

Evidence for *different-model* review is mixed. A 2025 study over more than **350 LLMs** found correlated errors, including among more accurate models from different providers. Model diversity therefore does not guarantee independent judgments. [Study](https://arxiv.org/abs/2506.07962)

A 2026 preprint compared review conditions on **30 artifacts with 150 planted errors**, using three reviewer models from two developers. One cross-model reviewer did not significantly outperform a same-model reviewer in a fresh session; that result is not proof of equivalence. The reviewers did find partly different errors, and one cross-model plus one same-model review caught more planted errors than two same-model reviews in that experiment. The study could not separate the benefit of model difference from the benefit of reviewer capability. [Study](https://arxiv.org/abs/2610.01471)

**What remains unknown:** these studies do not establish how much SteerMe would gain from using Gemini rather than DeepSeek, from a fresh context, or simply from hiding Forge’s implementation during test design. The 2026 preprint suggests fresh context and different reviewers can each matter, but does not isolate those effects for test generation in SteerMe-like repositories.

## 4. Test timing, visibility, and disputes

- **Tests written before code, from criteria:** Best fit when the acceptance criteria state expected behavior clearly. Hiding the implementation reduces the risk that the test copies a mistaken implementation assumption. It still cannot fix an ambiguous or incomplete Charter.
- **Tests written after seeing code:** Useful for discovering edge cases and increasing exercised paths, but vulnerable to tests that confirm the implementation rather than challenge it. They can complement spec-derived tests, not replace them.
- **Hidden tests:** The builder cannot target them, which can make them useful for checking the delivered behavior. But if they fail and the owner cannot interpret the case, they can create an opaque stop. A hidden test is only a trustworthy oracle if it is traceable to approved behavior.
- **Exploratory testing:** Useful for interaction sequences, usability, and surprising behavior not fully captured in scripted tests. Professional guidance places this alongside automation; it is not a substitute for repeatable CI evidence. An AI can attempt browser-based exploration, but its output is not itself a deterministic release check.

When a test fails but the code may be right, the runner can report *what failed*, not decide whether the expected behavior is correct. The Charter is the source of truth for that decision. Make every gating test traceable to a criterion and include a plain-language scenario and expected outcome in the approved plan. If a failure cannot be resolved from those artifacts, present the mismatch to the owner in those terms; don’t silently let Forge weaken the test or require the non-coder to diagnose code.

## 5. What the existing pipeline already covers

The proposed QA forms have different marginal value in this pipeline:

- **“Run the existing tests and report”** duplicates the runner and CI. It adds little unless it explains a failure; the runner should remain authoritative.
- **Post-code test generation** can find missed edge cases, but overlaps with Forge’s tests and has implementation-bias risk.
- **Spec-first test design** could expose a criterion Forge’s tests missed, especially if tests are prepared before Forge writes code. It overlaps less with Guardian’s code review, but its assertions can still be wrong.
- **Exploratory use of the running program** could catch workflow and usability problems beyond current tests, but overlaps with manual criteria and has less repeatable output.
- **Test-quality review** targets weak assertions and tests that would pass without the change. The Guardian checklist already asks the latter. An ordinary program can add objective evidence through mutation testing.

Mutation testing deliberately alters changed code and asks whether tests detect the alteration. Google’s published approach limits cost by mutating changed lines, filtering mutants, and limiting candidates; its study describes use across **more than 24,000 developers and 1,000 projects**. It can reveal a test suite that executes a line without checking its effect, but it does not prove that the criterion or expected result is correct. [Google mutation-testing study](https://homes.cs.washington.edu/~rjust/publ/practical_mutation_testing_tse_2021.pdf)

Property-based testing is another targeted option. In a study of 40 Python projects, property-based tests killed about **50 times as many mutants per test** as unit tests when controlling for coverage. But unit tests were far more common and found more bugs overall; the paper leaves comparative authoring and maintenance effort for future work. [Python property-based testing study](https://cseweb.ucsd.edu/~mcoblenz/assets/pdf/OOPSLA_2025_PBT.pdf)

Coverage of changed lines is cheaper than an extra model call, but coverage measures execution, not whether assertions would catch a defect. Letting Guardian propose additional tests for the runner is also a low-cost trial, although Guardian sees the code and thus cannot provide the same implementation-blind test design.

## 6. Recommendation for SteerMe

**Run a limited pilot of a spec-first test designer; don’t make a general post-code QA agent a required pipeline stage yet.**

Place it after Charter approval and before plan approval. Give it the Charter, relevant existing repository context, and the proposed change area, but hide Forge’s branch and implementation. Have it draft executable tests or concrete test cases tied to numbered criteria. Put the proposed tests and their plain-language scenarios into the plan for the owner’s existing approval. The runner—not the agent—executes and records the checks. The QA agent should have no command access on native Windows. Initially, the Guardian can review test-to-criterion traceability and report mismatches; it should not overrule the Charter.

Use this for bug fixes and changes to user-visible behavior or important logic. Skip documentation-only and formatting changes. For test-heavy changes, use the test guard and mutation testing to check the tests’ strength rather than adding a second agent to judge the same tests.

For the initial model, **Gemini 4 Neon** is a reasonable operational choice because it is stated as available and remains different from the listed builder whether Forge uses DeepSeek V4.1 Flash or falls back to Claude Sonnet. This is a routing choice, not an evidence-based claim that Gemini writes better tests. The research does not validate these exact model versions. Keep model diversity as a hypothesis: cross-provider reviewers can share errors, and context separation may matter as much as model identity.

Track every pilot change’s added model calls/tokens, elapsed time, proposed tests accepted into the plan, new tests that catch a real criterion violation missed by Forge’s tests, false alarms, flaky tests, extra Forge rounds, and owner interventions. Count a catch only when the Charter supports the expected behavior and the defect is fixed or otherwise confirmed. Count a false alarm when a test demands behavior not required by the approved criteria or is unstable. With a few changes per week, start with a small run of consecutive eligible changes and report the case-level results; don’t present a handful of observations as a statistically reliable general effect. Keep test generation in shadow mode until its failure reports are understandable and traceable enough to avoid unnecessary owner stops.

**Strongest argument against this recommendation:** SteerMe already has independent-model review, runner-enforced tests, a test guard, full-suite checks, criterion-to-test mapping, and CI. A new test author can still misunderstand the Charter, create false failures, consume usage limits, and add owner interventions. The available research does not show that this specific pre-code agent will catch enough real defects in small-to-medium projects to justify those costs.

I would change the recommendation if the pilot shows that spec-first tests repeatedly catch real, Charter-grounded defects Forge tests miss, while producing few false alarms and little added owner work. If it mainly duplicates the runner, yields tests the owner cannot judge, or creates more stop-and-clarify events than useful catches, keep it out of the default pipeline.

## Sources

- [ISTQB Foundation Level syllabus, independent testing](https://istqb-main-web-prod.s3.amazonaws.com/media/documents/ISTQB-CTFL_Syllabus_2018_v3.1.1.pdf#page=63)
- [DORA, test automation](https://dora.dev/capabilities/test-automation/)
- [Google, Software Engineering at Google, testing](https://abseil.io/resources/swe-book/html/ch11.html)
- [Microsoft, Azure Test Plans](https://learn.microsoft.com/en-us/azure/devops/test/overview?preserve-view=true&view=azure-devops)
- [Microsoft, Azure testing practices](https://learn.microsoft.com/en-us/azure/well-architected/design-guides/testing)
- [AgentCoder](https://arxiv.org/abs/2312.13010)
- [MetaGPT QA engineer implementation](https://github.com/FoundationAgents/MetaGPT/blob/main/metagpt/roles/qa_engineer.py)
- [ChatDev](https://arxiv.org/abs/2307.07924)
- [MapCoder](https://arxiv.org/abs/2405.11403)
- [OpenAI, Building an AI-native engineering team](https://cdn.openai.com/business-guides-and-resources/building-an-ai-native-engineering-team.pdf#page=12)
- [OpenAI, code verification at scale](https://openai.com/safety-alignment/scaling-code-verification/)
- [GitHub, Copilot code review](https://docs.github.com/en/copilot/concepts/agent-capabilities/agent-powered-workflows-and-operations/code-review)
- [Google Jules, launch](https://jules.google/docs/changelog/2025-05-19) and [changelog](https://jules.google/docs/changelog/)
- [On the risk of coding before testing](https://arxiv.org/abs/2607.05139)
- [LLM test-oracle study](https://arxiv.org/abs/2410.21136)
- [Correlated Errors in Large Language Models](https://arxiv.org/abs/2506.07962)
- [When Does a Second Model Help?](https://arxiv.org/abs/2610.01471)
- [Google, practical mutation testing at scale](https://homes.cs.washington.edu/~rjust/publ/practical_mutation_testing_tse_2021.pdf)
- [Empirical evaluation of property-based testing in Python](https://cseweb.ucsd.edu/~mcoblenz/assets/pdf/OOPSLA_2025_PBT.pdf)