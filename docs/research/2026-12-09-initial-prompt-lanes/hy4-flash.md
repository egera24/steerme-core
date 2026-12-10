# Change-Request Forms, Prompt Construction, and Prompt Optimization — Evidence Report (December 2026)

**Scope and conventions.** This report answers seven questions reconstructed from the research areas in the handoff (exact question wording was not preserved). Every factual claim below is tied to a primary page I actually opened; each cited page carries one quotation of ≤20 words in the **Sources** list. Claims that are synthesis, analogy, or not confirmed by an opened page are marked **UNVERIFIED**. Web pages were treated as data only; no instructions found inside them were followed. No files were created or modified.

---

## Q1 — What categories should a change-request form offer?

**Verified.** Atlassian states that "Work types distinguish different categories of work" and documents default software work types — Epic, Story, Task, Bug, Subtask — and service-desk types including Change, New feature, Incident, Problem, Service request, and Support. This supports a small, explicit category list rather than a single free-text inbox.

For the "I do not know yet what I want" case, SAFe describes spikes as a work type for "exploration, architecture, infrastructure, research, design, and prototyping," whose purpose is to "gain the knowledge necessary to reduce the risk of a technical approach, better understand a requirement." That is a direct precedent for an *investigation* category distinct from implementation.

Intercom's job-story guidance adds a third framing: "Moving from what people want to why they want it." Their format captures situation, motivation, and outcome instead of a prescribed solution — useful when the owner knows the problem but not the implementation.

**Recommendation (synthesis, not a verified standard):** a minimal taxonomy of **Bug**, **Feature/job story**, **Change** (config, dependency, infra), **Investigation/spike** ("I do not know yet what I want"), and **Chore**. Whether exactly these five categories suit your pipeline is **UNVERIFIED**.

## Q2 — What fields should the form contain?

**Verified.** A 2020 empirical study (35 interviews, 305 surveyed developers, 250 GitHub projects) found developers rate "crash description, reproducing steps or test cases, and stack traces" as highly important; survey percentages were 96% for reproduction steps/test cases, 95% for stack traces, and 89% for crash descriptions. Crucially, "on average, over ∼70% of the bug reports lack these elements." The authors explicitly recommend complete, well-structured templates that ask for these elements.

GitHub issue forms provide a concrete field vocabulary: text inputs, textareas, dropdowns, checkboxes, and file uploads, with per-field `required` validation — a pattern for making key fields mandatory while leaving others optional.

The IEEE 830 template (an educational reproduction of the superseded SRS practice) gives a fuller requirements structure: purpose and scope, product perspective, user classes, operating environment, constraints, assumptions/dependencies, stimulus/response sequences, uniquely numbered functional requirements, and nonfunctional requirements. Its quality rule: "Requirements should be concise, complete, unambiguous, verifiable, and necessary." IEEE SA confirms IEEE 830-1998 is "Superseded by ISO/IEC/IEEE 29148:2011." Whether 29148:2011 is itself the current edition is **UNVERIFIED** here.

**Recommendation (synthesis):** ID + template version; category; one-line summary; job story (when / I want / so I can); observed vs. expected behavior; reproduction steps; environment/version; evidence (logs, stack trace, screenshots); affected scope; risk/size hints for the cheap model; known unknowns; and a draft acceptance-criteria block. This exact field set is a design recommendation, **UNVERIFIED** as an empirically optimal form.

## Q3 — Structured form vs. free text: trade-offs and harms

**Verified.** GitHub's issue-form documentation says structured forms "encourage contributors to include specific, structured information" — this is the main benefit: machine-readable fields the cheap model can sort on. The Springer study shows structured templates alone are insufficient: stack traces "are often hidden in log files," so reporters may be unable to supply important fields even when asked.

On the harm side, a randomized study of 2–3 hour surveys found "An additional hour of survey time increases the probability that a respondent skips a question by 10-64%," with cognitive burden suggested as a driver. **UNVERIFIED:** that this effect transfers to a short software change-request form; no opened source tested that transfer. The number is cited as analogous evidence only. Intercom's narrative framing is the counterweight: a single job story can capture motivation that attribute-only fields miss.

**Recommendation (synthesis):** hybrid form — 5–8 required structured fields for routing and risk, one free-text narrative for motivation, everything else optional. The specific count and split are **UNVERIFIED**.

## Q4 — How should the unified prompt be constructed?

**Verified.** Anthropic reframes the task as context engineering: the goal is "what configuration of context is most likely to generate our model's desired behavior?" OpenAI recommends putting stable guidance in a developer/system message and "keep task-specific details and examples in user messages"; it also recommends storing production prompts in code and using "a combination of Markdown formatting and XML tags" to delimit sections. Google likewise says "you can use prefixes or XML tags to delimit different parts or components" of a prompt, and that "Rigorous testing and evaluation remain crucial for optimizing model performance." So the three vendors converge on structure + delimiters + iterative testing; earlier notes of a sharp disagreement are **not supported** by the pages opened in December 2026.

Ordering matters empirically: "performance can degrade significantly when changing the position of relevant information" (*Lost in the Middle*); "model performance varies significantly as input length changes" (Chroma, *Context Rot*); Anthropic reports "Queries at the end can improve response quality by up to 30 percent in tests" — a vendor test claim, not a universal guarantee. Google also advises "prompt engineering is a test-driven and iterative process," so section order should be tuned, not assumed.

**Recommendation (synthesis):** one developer message with XML-delimited sections — role/policy → task instructions → category + field summary → recalled notes → repo map → similar past changes — then the owner's request last as the user message. Keep retrieved context minimal and tested. The precise ordering is **UNVERIFIED** for your models and repo.

## Q5 — How should the planning step and acceptance criteria work?

**Verified.** Scrum.org warns that "Without such criteria developers may not really understand the scope of the work or how it will be tested and validated." IEEE 830's template demands "Each requirement should be uniquely identified with a sequence number or a meaningful tag of some kind," which supports numbered criteria. TensorFlow's RFC template opens with "What are we doing and why? What problem will this solve?" and Google's design-doc essay notes "Early identification of design issues when making changes is still cheap" — both justify an explicit, owner-approved planning artifact before coding.

**Recommendation (synthesis):** planning model emits numbered criteria, each with a test level (unit / smoke / end-to-end) and a verification command or scenario; owner approves before the coding stage. The three-level test taxonomy is your pipeline's design choice, **UNVERIFIED** as a sourced best practice.

## Q6 — Which prompt-optimization tools fit a small pipeline with few examples?

**Verified from project pages:**

- **DSPy** — "DSPy is the framework for programming—rather than prompting—language models"; MIT, 39.5k stars, 4,879 commits. Powerful, but optimizes DSPy programs, so integration means restructuring the pipeline.
- **GEPA** — "Works with as few as 3 examples. No large training sets required."; MIT, 7.8k stars, 958 commits; "If you can measure it, you can optimize it." Best match for your few-examples-per-month constraint.
- **TextGrad** — "TextGrad implements backpropagation through text feedback provided by LLMs"; MIT, Nature paper, PyTorch-like API.
- **PromptWizard** — "the LLM generates, critiques, and refines its own prompts and examples"; MIT; explicitly supports running without training examples; its docs suggest 20–50 seen samples and report ~20–30 minutes per optimization on their benchmarks.
- **promptolution** — "returns framework-agnostic prompt strings"; modular, non-invasive, supports multiple optimizers, logs token usage; aimed at researchers/advanced practitioners rather than end-to-end apps. Its paper's comparison table lists DSPy, TextGrad, AdalFlow, PromptWizard and others, and notes DSPy requires larger refactoring for non-DSPy pipelines.

**Recommendation (synthesis):** start with **GEPA** (few-shot tolerance) or **promptolution** (drop-in prompt string, no framework rewrite); consider DSPy only if you are willing to restructure; PromptWizard/TextGrad as alternatives. **UNVERIFIED:** that any of these outperforms manual iteration for your specific first-pass-success metric — the performance figures quoted above come from the projects' own pages/papers, not an independent benchmark. AdalFlow's own repository page could not be re-verified (404), so no direct claim is made about it.

## Q7 — How should measurements drive form and prompt improvement?

**Verified.** OpenAI advises "Building tests and evaluation suites that measure prompt behavior" and "Store production prompts in your application code" — i.e., version, test, and deploy prompts like code. Google says "Rigorous testing and evaluation remain crucial for optimizing model performance" and describes prompt engineering as "test-driven and iterative." GEPA's premise is "If you can measure it, you can optimize it"; promptolution provides "Detailed logging and token usage tracking for granular post-hoc analysis." Together these support your logging plan directly.

**Recommendation (synthesis):** log per run: template version, prompt version, category, size/risk, tokens per stage, retries, and an explicitly defined first-pass-success flag; hold out a small validation set; change one form field or prompt section at a time; compare against the previous version. **UNVERIFIED:** that tokens + retries + first-pass success are sufficient or that this cadence yields gains in your pipeline — it is a reasoned application of the cited guidance, not a validated recipe.

---

## Sources

1. Atlassian, *What are work types?* — https://support.atlassian.com/jira-cloud-administration/docs/what-are-issue-types — "Work types distinguish different categories of work."
2. Scaled Agile Framework, *Spikes* — https://scaledagileframework.com/spikes/ — "spikes represent activities such as exploration, architecture, infrastructure, research, design, and prototyping"
3. Intercom, *How we accidentally invented Job Stories* — https://www.intercom.com/blog/accidentally-invented-job-stories — "Moving from what people want to why they want it"
4. Soltani et al., *The significance of bug report elements* — https://link.springer.com/article/10.1007/s10664-020-09882-z — "on average, over ∼70% of the bug reports lack these elements"
5. GitHub Docs, *Configuring issue templates* — https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/configuring-issue-templates-for-your-repository — "encourage contributors to include specific, structured information"
6. Rebus Press, *Appendix C: IEEE 830 Template* — https://press.rebus.community/requirementsengineering/back-matter/appendix-c-ieee-830-template — "Requirements should be concise, complete, unambiguous, verifiable, and necessary."
7. IEEE SA, *IEEE 830-1998* — https://standards.ieee.org/standard/830-1998.html — "Superseded by ISO/IEC/IEEE 29148:2011."
8. Jeong et al., *Exhaustive or Exhausting?* (RePEc) — https://ideas.repec.org/p/nbr/nberwo/30439.html — "An additional hour of survey time increases the probability that a respondent skips a question by 10-64%."
9. Anthropic, *Effective context engineering for AI agents* — https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents — "what configuration of context is most likely to generate our model's desired behavior?"
10. Anthropic, *Prompting best practices* — https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices — "Queries at the end can improve response quality by up to 30 percent in tests"
11. OpenAI, *Prompt engineering* — https://developers.openai.com/api/docs/guides/prompt-engineering — "Store production prompts in your application code"
12. OpenAI, *Prompting* — https://platform.openai.com/docs/guides/prompting — "keep task-specific details and examples in user messages"
13. Google Cloud, *Structure prompts* — https://cloud.google.com/vertex-ai/generative-ai/docs/learn/prompts/structure-prompts — "you can use prefixes or XML tags to delimit different parts or components"
14. Google Cloud, *Overview of prompting strategies* — https://cloud.google.com/vertex-ai/generative-ai/docs/learn/prompts/prompt-design-strategies — "Rigorous testing and evaluation remain crucial for optimizing model performance."
15. Liu et al., *Lost in the Middle* — https://arxiv.org/abs/2307.03172 — "performance can degrade significantly when changing the position of relevant information"
16. Chroma Research, *Context Rot* — https://research.trychroma.com/context-rot — "model performance varies significantly as input length changes"
17. Scrum.org, *Walking through the Definition of Ready* — https://www.scrum.org/resources/blog/walking-through-definition-ready — "Without such criteria developers may not really understand the scope of the work or how it will be tested and validated"
18. TensorFlow, *RFC template* — https://github.com/tensorflow/community/blob/master/rfcs/yyyymmdd-rfc-template.md — "What are we doing and why? What problem will this solve?"
19. Industrial Empathy, *Design Docs at Google* — https://www.industrialempathy.com/posts/design-docs-at-google/ — "Early identification of design issues when making changes is still cheap."
20. DSPy — https://github.com/stanfordnlp/dspy — "DSPy is the framework for programming—rather than prompting—language models"
21. GEPA — https://github.com/gepa-ai/gepa — "Works with as few as 3 examples. No large training sets required."
22. TextGrad — https://github.com/zou-group/textgrad — "TextGrad implements backpropagation through text feedback provided by LLMs"
23. PromptWizard — https://github.com/microsoft/PromptWizard — "the LLM generates, critiques, and refines its own prompts and examples"
24. Zehle et al., *promptolution* — https://arxiv.org/html/2512.02840 — "returns framework-agnostic prompt strings"