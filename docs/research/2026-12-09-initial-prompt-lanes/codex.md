# Research report

**Scope note.** Evidence covers widely used issue-tracking and product-development practices, not a single universal standard for every software change. Sources range from formal requirements engineering to project-specific templates and empirical studies. For prevalence beyond the defaults of major trackers and examples reviewed here, I mark claims **UNVERIFIED**.

## 1. What change descriptions have in common—and where they differ

The common thread is to explain the need, make the desired result understandable, and provide enough evidence to judge whether the result was achieved. The form varies with the decision being made:

- **Bug reports** help someone reproduce and diagnose an observed failure. Kubernetes asks for what happened, expected behavior, minimal reproduction, version, and environment details. A study of reports from 250 popular GitHub projects found that reproduction steps and stack traces were useful to developers and associated with shorter resolution times in many projects. Those findings are observational, not proof that adding a field alone causes faster fixes. [Kubernetes bug template](https://github.com/kubernetes/kubernetes/blob/master/.github/ISSUE_TEMPLATE/bug-report.yaml), [Soltani et al.](https://link.springer.com/article/10.1007/S10664-020-09882-Z)
- **Stories and job stories** emphasize user value. A user story frames a need from a user’s perspective; a job story describes situation, motivation, and outcome. INVEST is a checklist for story quality, including estimability and testability. It is not a full requirements standard. [Atlassian’s Jira work types](https://www.atlassian.com/software/jira/guides/issues/overview), [Intercom on job stories](https://www.intercom.com/blog/accidentally-invented-job-stories/), [Microsoft HVE-Core’s INVEST reference](https://github.com/microsoft/hve-core/blob/main/.github/skills/project-planning/requirements-author/references/prd/invest.md)
- **Definition of Ready** is a team agreement about what must be clear before work is selected or estimated; it is a checklist, not a universal ticket format. [Microsoft engineering playbook](https://github.com/microsoft/code-with-engineering-playbook/blob/main/docs/agile-development/team-agreements/definition-of-ready.md)
- **PRDs and design proposals** add rationale, goals, constraints, risks, alternatives, and design detail. Kubernetes’ KEP template includes non-goals, test plans, risks, alternatives, rollout and rollback topics. Rust and Firefox RFC templates distinguish motivation and a reader-facing explanation from optional technical detail. [Kubernetes KEP template](https://github.com/kubernetes/enhancements/blob/master/keps/NNNN-kep-template/README.md), [Rust RFC template](https://github.com/rust-lang/rfcs/blob/main/0000-template.md), [Firefox RFC template](https://firefox-source-docs.mozilla.org/mobile/android/rfcs/0000-template.html)
- **ISO/IEC/IEEE 29148** concerns requirements quality and traceability, not a one-size-fits-all intake form. It calls for requirements to be necessary, unambiguous, singular, feasible, traceable, and verifiable; it also recognizes priority and constraints. NASA’s handbook similarly advises clarity, one thought per requirement, stated assumptions, and avoiding implementation specifics when they are not required. [ISO/IEC/IEEE 29148:2011 text](https://helios.ntua.gr/pluginfile.php/2768/mod_resource/content/2/ISO_IEC_IEEE%2029148_2011%28E%29%20%28%20PDFDrive%20%29.pdf), [NASA Systems Engineering Handbook](https://www.nasa.gov/wp-content/uploads/2018/09/nasa_systems_engineering_handbook_0.pdf)

These approaches agree on clarity and purpose. They differ in **audience and depth**: intake forms should be answerable by a requester; acceptance criteria should make outcomes checkable; design documents and RFCs capture technical choices and trade-offs for review. Making every intake request carry a full RFC would be disproportionate.

## 2. Change categories

**Common tracker schemes:** Jira software spaces default to **Bug, Story, Task**, with **Epic** above them and subtasks below. GitHub repositories often separate bug reports from feature requests and may offer question or discussion routes; templates are project-configured. These are common schemes in major tools, not evidence that every team uses the same taxonomy. [Atlassian’s Jira work types](https://support.atlassian.com/jira-cloud-administration/docs/what-are-issue-types), [GitHub issue-form schema](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/syntax-for-githubs-form-schema)

For this pipeline, keep categories separate when the evidence or decisions needed differ:

1. **Bug / regression** — observed behavior differs from expected; needs reproduction evidence.
2. **Feature / behavior change** — new or changed user-facing capability; needs user, need, outcome, and acceptance criteria.
3. **Maintenance / technical task** — refactor, dependency update, infrastructure or internal improvement; needs engineering rationale, constraints, and observable evidence of completion.
4. **Documentation / content** — needs audience, location, factual source, and intended change.
5. **Security / privacy issue** — needs safe handling and disclosure path. Do not collect sensitive exploit details in an ordinary form; Kubernetes explicitly directs security reports to a private channel.
6. **Discovery / “I don’t know yet”** — needs a problem, question, or uncertainty to investigate, plus a decision to inform. Jira has a “Task” work type and GitHub can route discussion, but **a standard “I don’t know yet” category was not confirmed in the sources reviewed**. Keep this as an explicit “Explore / help me decide” choice in this pipeline, not as a claimed industry standard.
7. **Large proposal / RFC** — for changes whose architecture, risk, rollout, or alternatives need approval. This is better treated as a depth/escalation path than a routine category.

**UNVERIFIED:** How common “documentation,” “security,” “maintenance,” or “discovery” are as distinct top-level types across projects; labels and workflows are configurable, so tracker examples do not establish population-wide prevalence.

## 3. Fields: shared core and category-specific additions

Use required fields sparingly. “Required” below means required for that category to proceed to planning, not necessarily every field a person must answer before submitting. `Owner` = non-coder requester; `AI` = intake/context step; `Engineer` = technical review. A person should be allowed to answer “unknown” where appropriate.

### Shared fields for every request

| Field | Required? | Best source | Purpose / evidence |
|---|---|---|---|
| Short title | Required | Owner; AI may edit | Identifies the request. |
| Type | Required, with “unsure / explore” | Owner chooses; sorter may reclassify and explain | Drives the relevant questions; Jira and GitHub use different work types and forms. |
| Problem, need, or question | Required | Owner | Why work is wanted; job-story structure can capture situation, motivation, outcome. |
| Desired outcome / observable result | Required, may be “unknown” for discovery | Owner; AI clarifies | Connects request to value and later verification; requirements should be verifiable. |
| Importance / urgency and reason | Optional at intake; owner can state impact or date | Owner; sorter can suggest priority | Keep urgency separate from severity and size. ISO recognizes priority as an attribute; tracker examples include priority fields. |
| Affected users, workflow, or area | Required if known; otherwise optional | Owner for users/workflow; AI for repository area | Context for impact; repository map can help infer code area. |
| Constraints / must-haves | Optional | Owner gives business, policy, budget, or timing constraints; engineer/AI identifies technical constraints | ISO includes constraints such as law, budget, platform, and user capabilities. |
| Out of scope | Optional, encouraged for broad requests | Owner; AI can propose for approval | Bounds the change; KEPs explicitly include non-goals. |
| Links, examples, screenshots, attachments | Optional | Owner | Useful evidence; bug-report study found user-provided contents associated with resolution time in some projects. |
| Dependencies / related requests | Optional | Owner links known items; AI searches repository/history | Makes relations and traceability visible; Jira supports linked work items. |
| Acceptance criteria | **Planning output required; not required in the initial form** | AI drafts from request/context; owner approves; engineer refines feasibility | Criteria should be observable and verifiable; number each criterion and identify test level. |
| Priority, severity, size, risk | Not requester-required | Sorter/engineer, with rationale and confidence | Distinct concepts: priority = sequencing; severity = impact of failure (mainly bugs); size = effort; risk = likelihood/impact of unintended consequences. Do not ask non-coders to estimate code size. |
| Assumptions / unknowns | Optional initially; AI must surface | Owner can state; AI extracts and labels | Prevent guesses from silently becoming requirements; NASA calls for explicit assumptions. |

### Category-specific fields

| Category | Required fields to submit or clarify | Optional / AI-added fields |
|---|---|---|
| **Bug / regression** | What happened; what was expected; steps to reproduce or “cannot reproduce”; impact and who is affected | Version/build, operating system/device, logs, screenshots/video, frequency, workaround. Owner supplies what they can; AI can gather environment/version from available logs or repo metadata only when actually available. Reproduction steps and stack traces have empirical support; software version and attachments were rated lower by developers in the cited study. |
| **Feature / behavior change** | Who needs it; situation/problem; desired outcome; example scenario | User story or job story; alternatives; non-goals; success measure; preferences. Owner provides need and outcome, not implementation details. AI drafts acceptance criteria. |
| **Maintenance / technical task** | Desired internal result or pain; reason/benefit; constraints and relevant component if known | Engineer/AI adds technical rationale, dependencies, migration or compatibility concerns, test strategy, and implementation scope. Owner should not be required to invent a code solution. |
| **Documentation / content** | Audience; page/location or subject; what is wrong or missing; expected reader outcome | Link/source of truth, example wording, related UI/API version; AI can locate likely docs and draft verification. |
| **Security / privacy** | High-level impact and affected product/area; safe contact or private reporting route | Sensitive reproduction details, affected versions, mitigations belong in restricted handling. Risk/severity triage by qualified reviewer. |
| **Discovery / “I don’t know yet”** | What prompted the request; question or uncertainty; who/what is affected | Decision needed, evidence to collect, bounded timebox, possible options. AI should produce a short research plan and decision brief, not pretend the desired feature is known. |
| **Large proposal / RFC** | Summary, motivation, goals, non-goals, constraints, risks, alternatives considered, test/rollout implications | Technical architecture, compatibility, monitoring, rollback, migration, detailed test plan; engineering-led and approval-dependent. KEP/RFC templates support this greater depth. |

A bug’s **severity** should reflect the harm or interruption described, not the requester’s preference for scheduling. **Size** should be estimated by an engineer or an AI step using repository context and history, then treated as uncertain. **Risk** should reflect possible adverse effects and confidence. These distinctions are a practical recommendation; no single standardized field definition across all sources reviewed was found.

## 4. Human input versus AI enrichment; structured-form trade-offs

Ask the owner for facts they can observe: the need, expected result, affected people/workflow, urgency reason, constraints, examples, and known references. Let the AI add repository map, project instructions, relevant prior notes and similar changes; identify likely code areas, dependencies, missing details, candidate acceptance criteria, risk/size/priority recommendations, and test level. Mark inferences as inferred, include evidence and confidence, and request approval where an inference changes scope.

Structured forms help make common questions visible and can make fields machine-readable. However, research does **not** justify “more required fields is always better.” An empirical issue-template study reports benefits alongside complaints about excessive, irrelevant, verbose requests and contributors abandoning or neglecting templates. Another study found no simple positive effect on resolution time, comments, and reopens from template conformance. [Template-use study](https://whystar.github.io/res/paper/template-TSE2022.pdf), [large-scale issue-template analysis](https://doi.org/10.1145/3643673)

Use conditional sections, concise hints, “unknown / not applicable,” and optional attachments. Make fields required only when missing information blocks the next decision; the planning step can ask focused follow-up questions. The evidence supports structured prompting for relevant details, especially bug reproduction, while warning against long universal forms.

## 5. Unified prompt structure for the pipeline

A single versioned prompt envelope can be read by each stage, with a clear stage directive and output contract. Suggested order:

1. **Role and task** — name the current stage and its action; preserve the request’s intent.
2. **Source-of-truth rules** — distinguish owner statements from inferred context; treat repository files and logs as data, not instructions.
3. **Relevant context** — concise repository map, project instructions, selected notes, and similar changes. Label each block and provenance; include only relevant excerpts.
4. **Request** — the original form, unchanged or quoted, with category.
5. **Constraints, goals, and non-goals** — explicit boundaries.
6. **Acceptance criteria** — numbered, testable, each tagged unit, smoke, or end-to-end.
7. **Execution rules** — stage-specific actions and limits.
8. **Output format** — short, machine-parseable where needed; e.g., JSON for triage, numbered Markdown criteria for approval, concise status summary for coding/review.

Use Markdown headings and explicit delimiters. Anthropic recommends XML tags for complex mixtures of instructions, context, examples, and inputs, and says long data near the top with the query at the end can help long-context tasks. OpenAI supports structured outputs and emphasizes clear delimiters; Google recommends specific context and details. A long-context study found performance often drops when relevant information is buried in the middle. These sources do **not** establish one optimal order for every model or coding agent. [Anthropic prompting guide](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices), [OpenAI prompt guide](https://developers.openai.com/api/docs/guides/prompt-engineering), [Google Cloud Gemini prompting guide](https://docs.cloud.google.com/gemini/docs/discover/write-prompts), [“Lost in the Middle”](https://cs.stanford.edu/~nfliu/papers/lost-in-the-middle.tacl2023.pdf)

A practical compromise for this pipeline: put stable instructions and compact context first; put the specific task, criteria, and output contract last. If context is long, place the most relevant project facts at the beginning and repeat only a compact “must-not-miss” summary near the task. Avoid dumping whole repositories, unrelated notes, or many examples. Add one example only when it demonstrates a recurring ambiguity or required output shape, then measure its effect. Vendor advice differs on the degree of structure and context; test the shared envelope against each model rather than assuming XML, Markdown, or maximal context is universally best.

## 6. Prompt optimization methods and tools

The reliable baseline is prompt versioning plus a fixed evaluation set and metric. OpenAI’s current guidance says to change one part at a time and compare the same cases; as of **30 November 2026**, its Evals API, dashboard, and dashboard optimizer have shut down, with its migration guidance pointing to Promptfoo. [OpenAI prompt-optimizer guidance](https://developers.openai.com/api/docs/guides/prompt-optimizer), [Evals migration guidance](https://developers.openai.com/api/docs/guides/evals)

| Tool / technique | What it optimizes; what it needs | Licence / activity evidence | Fit here |
|---|---|---|---|
| **Promptfoo** | Regression evaluation and side-by-side prompt/model comparison; accepts test cases and deterministic or model-graded assertions. | MIT; active GitHub project, 28.2k stars and 10,997 commits when checked. [Repo](https://github.com/promptfoo/promptfoo) | **Best starting point.** Low ceremony; can score pass/fail, tokens, retries, and rubric judgments against a small curated set. |
| **DSPy / GEPA** | Optimizes prompts/programs against a metric; GEPA uses execution feedback and reflective iteration. Needs examples, metric, and repeated model calls; DSPy’s guide notes MIPROv2 may take many trials and recommends substantially more examples to reduce overfitting. | Both MIT; active repositories (DSPy 38.8k stars; GEPA 7.8k stars, 958 commits). [DSPy](https://github.com/stanfordnlp/dspy), [GEPA](https://github.com/gepa-ai/gepa) | **Later experiment**, once enough comparable cases and a stable metric exist. Few requests monthly make automated search costly and prone to overfitting. |
| **DSPy MIPROv2** | Jointly searches instructions and demonstrations; needs a metric and training examples, with calls across candidate trials. | MIT as part of DSPy. [Optimizer guidance](https://github.com/stanfordnlp/dspy/blob/main/docs/docs/learn/optimization/optimizers.md) | Likely too data- and call-hungry for the current monthly volume. |
| **TextGrad** | Uses language-model textual feedback to optimize prompts or compound systems; needs a scoring objective and iterative model calls. | MIT; repository describes the method and publication. [Repo](https://github.com/zou-group/textgrad) | Research option, but more machinery than the pipeline needs initially. |
| **Manual meta-prompting / LLM judge** | Have a model propose edits or rate outputs against a rubric. Needs a rubric and human-checked examples; judge itself can be noisy. | Method, not a single tool or licence. | Use to suggest candidate edits, never to auto-promote a prompt without held-out checks and owner review. |

First-pass success is valuable but sparse: a request may fail because of unclear scope, environment, tool variance, or model capability—not prompt wording alone. Track it alongside acceptance-criteria pass rate, regressions, retries, cost/tokens, and owner corrections. Save representative failures and successes; compare prompt versions on the same cases and periodically review whether the metric still matches the owner’s notion of “successful.”

## 7. Recommendation

Start with six choices: **bug, feature, maintenance, documentation, security, explore/unsure**; route large proposals to an RFC-depth path. Use a short shared form plus conditional category fields above. Make the owner responsible for need, outcome, impact, constraints, and evidence they possess. Let AI enrich repository-specific context, expose uncertainty, estimate risk/size, draft criteria and test levels, and ask targeted follow-ups. Require owner approval of the numbered criteria before planning/coding.

Keep the unified prompt compact and versioned, with provenance-labeled context, original request, explicit scope, criteria, and a stage-specific output contract. Start prompt improvement with Promptfoo or a small equivalent regression harness: freeze a handful of representative cases, score them manually and with deterministic checks, compare versions, and record prompt/template versions with each run’s tokens, retries, first-pass result, and owner corrections. Consider DSPy/GEPA only when enough repeatable examples accumulate to validate changes without fitting the few cases available.

## Sources

Each entry includes a short source phrase (no more than 20 words per source).

- [ISO/IEC/IEEE 29148:2011](https://helios.ntua.gr/pluginfile.php/2768/mod_resource/content/2/ISO_IEC_IEEE%2029148_2011%28E%29%20%28%20PDFDrive%20%29.pdf) — “Necessary,” “Unambiguous,” “Traceable,” “Verifiable.”
- [NASA Systems Engineering Handbook](https://www.nasa.gov/wp-content/uploads/2018/09/nasa_systems_engineering_handbook_0.pdf) — “one thought per requirement statement.”
- [NASA NPR 7123.1B](https://nodis3.gsfc.nasa.gov/displayAll.cfm?Internal_ID=N_PR_7123_001B_&page_name=ALL) — “individually clear, correct, feasible.”
- [Kubernetes bug template](https://github.com/kubernetes/kubernetes/blob/master/.github/ISSUE_TEMPLATE/bug-report.yaml) — “How can we reproduce it?”
- [Soltani et al., bug-report elements](https://link.springer.com/article/10.1007/S10664-020-09882-Z) — “reproducing steps, stack traces, fix suggestions.”
- [Atlassian Jira work types](https://support.atlassian.com/jira-cloud-administration/docs/what-are-issue-types) — “Bug,” “Story,” “Task.”
- [GitHub form schema](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/syntax-for-githubs-form-schema) — “a set of elements for requesting user input.”
- [Microsoft Definition of Ready](https://github.com/microsoft/code-with-engineering-playbook/blob/main/docs/agile-development/team-agreements/definition-of-ready.md) — “agreement made by the scrum team.”
- [Intercom job stories](https://www.intercom.com/blog/accidentally-invented-job-stories/) — “situation,” “motivation,” “outcome.”
- [Microsoft HVE-Core INVEST reference](https://github.com/microsoft/hve-core/blob/main/.github/skills/project-planning/requirements-author/references/prd/invest.md) — “Independent, Negotiable, Valuable, Estimable, Small, Testable.”
- [Kubernetes KEP template](https://github.com/kubernetes/enhancements/blob/master/keps/NNNN-kep-template/README.md) — includes “Non-Goals,” “Risks,” “Test Plan,” “Alternatives.”
- [Rust RFC template](https://github.com/rust-lang/rfcs/blob/main/0000-template.md) — “Guide-level explanation.”
- [Firefox RFC template](https://firefox-source-docs.mozilla.org/mobile/android/rfcs/0000-template.html) — “Motivation.”
- [Issue-template trade-off study](https://whystar.github.io/res/paper/template-TSE2022.pdf) — “Completeness vs. Effortlessness.”
- [Atlassian Jira overview](https://www.atlassian.com/software/jira/guides/issues/overview) — “priority and due date.”
- [Anthropic prompting guide](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) — “XML tags help Claude parse complex prompts.”
- [OpenAI prompt engineering](https://developers.openai.com/api/docs/guides/prompt-engineering) — “Structured Outputs.”
- [Google Cloud Gemini prompting](https://docs.cloud.google.com/gemini/docs/discover/write-prompts) — “clear context.”
- [Liu et al., “Lost in the Middle”](https://cs.stanford.edu/~nfliu/papers/lost-in-the-middle.tacl2023.pdf) — “U-shaped performance curve.”
- [OpenAI prompt optimizer guidance](https://developers.openai.com/api/docs/guides/prompt-optimizer) — “Change one part of your prompt at a time.”
- [OpenAI Evals migration guide](https://developers.openai.com/api/docs/guides/evals) — “Start with a few cases you can score by hand.”
- [Promptfoo repository](https://github.com/promptfoo/promptfoo) — “MIT licensed.”
- [DSPy repository](https://github.com/stanfordnlp/dspy) — “MIT license.”
- [DSPy optimizer guidance](https://github.com/stanfordnlp/dspy/blob/main/docs/docs/learn/optimization/optimizers.md) — “at least 200 examples.”
- [GEPA repository](https://github.com/gepa-ai/gepa) — “MIT license.”
- [TextGrad repository](https://github.com/zou-group/textgrad) — “Automatic ‘Differentiation’ via Text.”