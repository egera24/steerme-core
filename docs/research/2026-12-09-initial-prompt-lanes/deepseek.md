# Describing a software change before an AI agent starts

Scope: sources opened December 2026. “UNVERIFIED” marks claims I could not confirm from an opened page. Quotations are ≤20 words.

## 1. What the standards agree on — and where they differ

Five families dominate: issue/bug templates, agile user/job stories, product requirement documents (PRDs), design docs/RFCs, and requirements standards such as ISO/IEC/IEEE 29148.

| Family | Primary job | Distinctive emphasis |
|---|---|---|
| Bug ticket / issue form | Triage and reproduce | Steps, environment, actual vs expected, logs, version |
| User or job story | Small deliverable + conversation | Persona or situation, want, so-that; acceptance criteria added later |
| PRD | Business alignment | Goals, assumptions, user stories, questions, non-goals |
| Design doc / RFC | Technical decision | Context, goals/non-goals, alternatives, drawbacks, unresolved questions |
| IEEE 29148 | Contractual requirement | Necessary, unambiguous, complete, singular, feasible, verifiable, correct, conforming |

They agree on six things:

1. **State the problem before the solution.** Mozilla asks for the problem, not the reporter’s fix; Rust RFCs demand a motivation section; Google design docs start with context and goals.
2. **Name the audience and context.** User stories name a persona; job stories name a situation; bug reports name product/component/version.
3. **Describe observable behaviour.** Mozilla requires “observed (actual) result” and “expected result”; design docs require objective background facts.
4. **Say what is out of scope.** Google design docs use “goals and non-goals”; Atlassian PRDs have a “what we’re not doing” section; Rust RFCs ask what is out of scope.
5. **Make acceptance verifiable.** ISO 29148 requires requirements to be verifiable; Scrum’s INVEST requires clear acceptance criteria; Atlassian’s “3 Cs” make confirmation the third C.
6. **Record alternatives and open questions for uncertain work.** Design docs and RFCs require alternatives, drawbacks and unresolved questions; PRDs keep a questions table.

They differ in purpose and formality. A bug ticket is retrospective and reproducibility-focused; a story is prospective and deliberately incomplete; a PRD is a business alignment document; a design doc/RFC is a technical decision record inviting dissent; IEEE 29148 is a contractual requirement statement demanding singular, testable wording ([1], [2], [3], [8], [15], [16], [18]).

None of these standards was written for an AI reader. The closest direct evidence is a 2026 preprint on “agent-ready” bug reports, which finds that agents benefit less from human-oriented reproduction detail and more from information that narrows the repair search space ([20]).

## 2. Categories used in practice

There is no universal taxonomy. Three schemes dominate:

- **Tracker defaults.** GitHub’s default issue types are “task, bug, and feature” ([7]); Jira’s hierarchy is “epics, stories, and tasks” ([10]).
- **Commit conventions.** Conventional Commits mandates `feat` and `fix`, and allows `build`, `chore`, `ci`, `docs`, `style`, `refactor`, `perf`, `test`, `revert` ([17]).
- **Research classification.** Studies typically classify reports as bug, enhancement/feature request, or question/support/documentation ([19]).

Agile adds the **spike**: “a time-boxed research activity” used when uncertainty is excessive ([12]). That is the source-backed category for “I do not know yet what I want.”

| Category | Evidence of use | Why keep separate | Recommendation |
|---|---|---|---|
| **Bug** | GitHub default; Mozilla’s entire bug form; 441 of 500 SWE-bench issues ([7], [3], [20]) | Needs observed vs expected, reproduction, environment, evidence | Keep |
| **Feature** | GitHub default; 41 of 500 SWE-bench issues ([7], [20]) | Needs outcome, beneficiary, examples, success metric — not reproduction | Keep |
| **Refactor** | Conventional Commits `refactor`; 18 of 500 SWE-bench issues ([17], [20]) | Needs the behaviour that must *not* change and equivalence tests | Keep |
| **Performance** | Conventional Commits `perf`; Mozilla asks for a performance profile ([17], [3]) | Needs metric, baseline, target, workload, measurement method | Keep |
| **Maintenance** (docs, deps, tests, build, CI) | Conventional Commits `docs`, `chore`, `ci`, `test`, `build` ([17]) | Same simple shape; subtype is enough | Merge into one form with a subtype |
| **Spike / unknown** | XP/agile practice ([12]) | Needs a question, timebox, options and a decision — not acceptance criteria | Keep |
| **Task** | GitHub and Jira defaults ([7], [10]) | Fallback when nothing else fits; carries no distinctive information | Keep as triage fallback, not a full form |
| **Question / support** | Common research class ([19]) | Not a build request; should be answered or converted | Triage out |

**Prevalence caveat:** exact shares of change types are UNVERIFIED; no census exists. What is measured is template adoption: only about 5% of GitHub repositories with >10 stars use issue report templates, and bug templates are 48.5% of those templates ([18], [19]). Treat the table as scheme prevalence, not a count of all changes.

**Recommendation:** six form types — Bug, Feature, Refactor, Performance, Maintenance, Spike. Do not add Task or Question as full forms; make Task the fallback and triage Question out.

## 3. Fields and attributes

### 3.1 Shared fields (all categories)

“Req” = required (R), conditional (C), optional (O). “Who” distinguishes the non-coder owner, an engineer, and an AI step after the form.

| Field | What it holds | Req | Who can fill it | Evidence / note |
|---|---|---|---|---|
| **Title** | One-line outcome or failure | R | Owner; AI tightens | Mozilla: summary should “explain the problem, not your suggested solution” ([3]) |
| **Type** | One of six types + subtype | R | Owner selects; AI checks | GitHub defaults and Conventional Commits show the common vocabulary ([7], [17]) |
| **Goal / problem** | Why this change, for whom, job to be done | R | Owner | User/job stories put the user or situation first ([8], [9]) |
| **Current vs desired** | What happens now; what should happen | R for Bug/Feature | Owner | Mozilla requires both; Davies finds these are the only fields present in >50% of reports ([3], [4]) |
| **Reproduction + environment** | Steps, frequency, version, OS, data | C (Bug) | Owner gives symptoms; AI/engineer adds technical detail | Mozilla calls steps “the most important part”; but the 2026 agent study finds reproduction steps not significant for agents ([3], [20]) |
| **Examples / evidence** | Screenshots, logs, links, sample inputs | O | Owner; AI extracts | GitHub issue forms support file uploads; PRDs link interviews and designs ([6], [9]) |
| **Scope / out of scope** | Boundaries and explicit non-goals | R | Owner; AI drafts | Design docs, PRDs and RFCs all require non-goals ([15], [9], [16]) |
| **Constraints / assumptions** | Deadline, compatibility, budget, dependencies | O | Owner + AI | PRDs list assumptions; design docs list constraints ([9], [15]) |
| **Acceptance criteria + test level** | Numbered, observable pass conditions, each marked unit/smoke/e2e | R | AI drafts; owner approves | ISO 29148 requires verifiability; INVEST requires testable criteria ([2], [11]) |
| **Priority** | Business urgency | R | Owner | GitHub’s default Priority field is Urgent/High/Medium/Low ([21]) |
| **Severity / impact** | User, data, security or operational impact | O | AI suggests; owner confirms | GitHub explicitly suggests pinning “Severity” to bugs ([21]) |
| **Size / risk** | Effort, blast radius, security/privacy exposure | O | AI | GitHub has an Effort field; Google design docs require cross-cutting security/privacy review ([21], [15]) |
| **Affected area** | Files, modules, services, screens | O | AI | 2026 study: localisation cues positive but not statistically significant ([20]) |
| **Open questions / rollback** | Decisions pending; how to undo and monitor | O | Owner + AI/engineer | PRDs and RFCs keep unresolved questions; design docs require observability ([9], [16], [15]) |

The unit/smoke/e2e trio is this pipeline’s taxonomy; no standard mandates exactly those three levels. UNVERIFIED as an industry standard, but consistent with “verifiable” and “testable.”

### 3.2 Per-category extras

| Category | Required extras | Optional | What the AI step should add |
|---|---|---|---|
| **Bug** | Observed behaviour, expected behaviour, trigger/frequency, where seen, evidence | Workaround, version, suspected cause | Technical repro, log/stack excerpt, affected files/functions, regression test, severity suggestion |
| **Feature** | Goal/job story, beneficiary, current workaround, desired outcome, 1–3 examples, success metric | Mockups, deadline | Affected modules, constraints, AC/test levels, alternatives, out-of-scope list |
| **Refactor** | Pain/why now, behaviour that must not change, affected area, done signal | Target design | Dependency map, characterisation tests, staged plan, risk, rollback |
| **Performance** | Metric, baseline, target, workload/scenario, measurement method | Profile, hardware | Bottleneck hypotheses, benchmark plan, affected code, regression guard |
| **Maintenance** | Subtype (docs/deps/test/build/CI), what/why, verification | Version, links | Affected files, changelog entry, commands to run, risk |
| **Spike** | Question, timebox, options to compare, decision to make, output | Constraints, links | Research plan, sources, prototype scope, recommendation |

**Cross-category attributes.** Priority, severity, size, risk, affected area, links, attachments, constraints, out-of-scope, acceptance criteria and open questions are shared by all types, but not all should be visible on every form. GitHub’s own design pins fields to types: “you can pin ‘Severity’ to bugs and ‘Impact’ to features” ([21]). Do the same: show Bug fields on Bug, Feature fields on Feature, and keep the common core short.

## 4. Who fills what, and when structure helps or hurts

**Owner (non-coder) should fill only what they uniquely know:**
- goal/problem and who benefits;
- current vs desired behaviour;
- 1–3 concrete examples or screenshots;
- scope and priority;
- approval of the acceptance criteria.

That is roughly 5–6 required fields. Everything else should be optional or AI-filled.

**AI/engineer should add afterwards:**
- repository map and affected files;
- technical reproduction, logs, stack traces, environment details;
- constraints from project instructions and dependencies;
- a first draft of acceptance criteria with test levels;
- size, risk, severity suggestion, similar past changes, rollback/observability.

Evidence that owners cannot reliably supply the technical fields: Davies and Roper found that “only observed behaviour and expected results appeared in more than 50% of reports,” while stack traces and test cases “appeared very infrequently” ([4]). The GIRT-Model authors also report that developers “had trouble filling in an average of two fields,” which motivated letting the model fill masked fields ([19]).

**Evidence that structured forms help.** A study of 100 popular repositories, summarised by GIRT-Model, found projects with templates had “reduced resolution time (from 381.02 days to 103.18 days)” and fewer comments (4.95 → 4.32) ([19]). Template use also correlated with fewer monthly submissions ([19]). This is encouraging but observational: projects that adopt templates may differ from those that do not.

**Evidence that forms hurt.** Only ~5% of eligible repositories use templates; 43% of templates are copied unchanged; and template text can become noise. The 2026 agent study found “unlabeled spans mostly consist of template text” and that “longer issues are associated with lower odds of success” ([18], [19], [20]). Davies and Roper also found “no strong relationship” between the information provided and the bug outcome ([4]). More fields do not automatically mean better changes.

**The gate danger.** Mike Cohn warns: “I do not recommend using a definition of ready,” because requiring everything to be 100% complete before work starts recreates stage-gate waterfall; he recommends guidelines rather than rules ([13]). Scrum.org similarly treats the Definition of Ready as optional, not a Scrum rule ([11]).

**Practical rules:**
- Require at most 5–6 fields; reveal the rest conditionally.
- Allow “unknown” and let the AI propose an answer with a confidence marker.
- Never block submission on fields the owner cannot know.
- Delete fields that are always empty or never change a decision.
- Keep template boilerplate out of the prompt; pass only filled values.
- Treat the form as a conversation starter, not a contract.

## 5. The unified prompt for the coding agent

A good structure, in order:

1. **Role and non-negotiable rules** (short).
2. **Task**: type, title, one-sentence outcome.
3. **Acceptance criteria**: numbered, each with test level and observable pass condition.
4. **Scope**: in scope, out of scope, constraints, assumptions.
5. **Context**: repo map, project instructions, recalled notes, similar past changes, relevant file paths and excerpts.
6. **Examples**: 1–2 canonical input/output or before/after examples.
7. **Output contract**: exact schema — patch + tests + commands run + AC mapping, or review findings with severity and `file:line`.
8. **Verification**: re-read the AC, run the tests, report failures and stop conditions.

**Where context goes — the vendors disagree.** Anthropic says “Put long-form data at the top” and put the query at the end; queries at the end improved quality “by up to 30 percent” in its tests ([21]). Google says “supply all the context first. Place your specific instructions or questions at the very end” ([24]). OpenAI says place instructions “at both the beginning and end of the provided context,” and if only once, above the context works better than below ([23]). *Lost in the Middle* explains why: performance is highest when relevant information is at the beginning or end, and degrades in the middle ([26]).

**Reconciliation:** put a short task + AC block at the top, the long retrieved context in the middle, and repeat the critical AC/output/verification checklist at the very end. This satisfies Anthropic and Google’s “query last” finding and OpenAI’s “both ends” finding.

**Markdown or XML?** All three vendors accept both. Anthropic recommends XML tags for complex prompts and examples ([21]); OpenAI recommends starting with Markdown, says XML also performs well, and found JSON “performed particularly poorly” for long document context ([23]); Google says XML-style tags or Markdown headings, used consistently ([24]). **Recommendation:** Markdown headers for the human-readable skeleton, XML only to wrap retrieved documents, code blocks and examples; avoid JSON for long context.

**How much context?** There is no safe fixed budget. Chroma’s 18-model study found performance “grows increasingly unreliable as input length grows,” even on simple tasks ([25]); Anthropic calls context a finite “attention budget” and recommends the “smallest possible set of high-signal tokens” ([22]). Retrieve just-in-time rather than dumping the repository: a repo map plus file paths, not every file; summaries of notes and similar changes, not raw archives. In Chroma’s LongMemEval experiment, focused ~300-token prompts beat ~113k-token full prompts ([25]).

**Examples.** Anthropic recommends 3–5 examples ([21]); Google says “always include few-shot examples” ([24]); OpenAI’s guide uses examples extensively ([23]). For a cost-sensitive pipeline, start with 1–2 short, diverse examples and test whether more help. Vendors agree examples help; they disagree on the number.

**Agent-specific reminders.** OpenAI reports that three simple reminders — persistence, tool use, and optional planning — “increased our internal SWE-bench Verified score by close to 20%,” and a planning prompt “increased the pass rate by 4%” ([23]). Include those, but keep them short; Anthropic warns that prompts tuned for older models can cause over-verification and over-triggering ([21]).

## 6. Prompt optimisation: techniques and tools

| Approach / tool | What it optimises | What it needs | Licence / activity | Fit for this pipeline |
|---|---|---|---|---|
| **Versioned prompt + eval set** | Nothing automatic; makes comparison possible | 30–50 past changes, a metric, a holdout set | Git; no licence | **Core.** Do this first |
| **Promptfoo** | Prompt/model comparison, assertions, CI | Test cases, assertions, provider keys | MIT; active; now part of OpenAI ([29]) | **Best first tool.** Low cost, runs locally, good A/B reports |
| **LLM-as-judge** | Rubric quality (AC coverage, review quality) | A judge model, a rubric, calibration against owner decisions | No single licence; method | Use for qualitative checks, never as the only metric. Strong judges reach “over 80% agreement” with humans but show position, verbosity and self-enhancement biases ([31]) |
| **DSPy (MIPROv2)** | Instructions and demonstrations for multi-step programs | A metric, a trainset, many model calls | MIT; ~39.5k stars; active ([27]) | Good for the sorter/planner once you have ≥50 labelled cases |
| **GEPA** | Prompts/programs via reflective evolution | A metric, a few examples (3+), 100–500 evaluations | MIT; ~7.8k stars; active ([28], [30]) | Best sample-efficient optimizer; still noisy with ~10 changes/month |
| **APE** | Instruction candidates | A dataset, a score function, many generations | Research method, not a turnkey product ([32]) | Offline experiment only |
| **Meta-prompting / reflection** | Rewrites a prompt from failure traces | Failure examples and a strong critic model | No licence; manual | Cheap monthly review; good for discovering missing fields/sections |

**What fits a small pipeline.** With only a few changes per month, end-to-end prompt optimisation is statistically hopeless: the metric is sparse and noisy. Optimise **sub-prompts separately**:

- **Sorter**: 100+ labelled examples are easy to accumulate; optimise type/size/risk classification with DSPy or simple few-shot prompt search.
- **Planner**: 30–50 approved specs; optimise AC quality with promptfoo A/B and an LLM judge calibrated to owner approvals.
- **Coder/reviewer**: use paired A/B tests on real changes; measure first-pass success, retries, tokens and review rejection. Do not rewrite the whole unified prompt at once.

Log the prompt version/hash, model, token counts, retries, first-pass success and review outcome with every call. Compare versions on the same stratified sample; use a 3-month rolling window; prefer a change that improves first-pass success without increasing tokens. Treat “first-pass success” as: all acceptance criteria pass on the first agent attempt, with no human retry. That definition is pipeline-specific.

## 7. Recommendation

1. **Use six types:** Bug, Feature, Refactor, Performance, Maintenance (with subtype), Spike. Make Task a fallback; triage Question/support out.
2. **Ask the owner for six things only:** goal, current vs desired, examples, scope, priority, and approval of acceptance criteria. Everything else is optional or AI-filled.
3. **Keep a shared core** (title, type, goal, current/desired, scope, constraints, AC + test level, priority, severity, size/risk, affected area, links, open questions/rollback), and show type-specific fields only on that type.
4. **Let the AI add** the repo map, technical reproduction, affected files, constraints, AC draft, test levels, risk, similar changes, rollback and observability. Mark inferred values as inferred.
5. **Design the form as a short interview, not a gate.** No field blocking, “unknown” allowed, no boilerplate passed into the prompt, delete fields that never change a decision.
6. **Build the unified prompt as:** short role/rules → task → numbered AC with test levels → scope/out-of-scope/constraints → long context → 1–2 examples → exact output schema → repeat AC + verification at the end.
7. **Measure and optimise in slices:** version the form and prompt; log first-pass success, retries, tokens and review outcome; A/B one section at a time; use promptfoo first, DSPy/GEPA only on the sorter/planner with enough labelled cases.
8. **Revisit quarterly:** remove fields with low fill rates or no predictive value; add a field only when a failure trace shows the agent lacked it.

## Sources

1. IEEE SA, *IEEE/ISO/IEC 29148-2018* — “It defines the construct of a good requirement, provides attributes and characteristics of requirements.” https://standards.ieee.org/standard/29148-2018.html
2. *Clause 5.2.5: Characteristics of individual requirements* (secondary summary) — “necessary, appropriate, unambiguous, complete, singular, feasible, verifiable, correct and conforming.” https://iso-29148-revision-checker.theartofservice.com/clauses/5-2-5
3. Mozilla, *Bug Writing Guidelines* — “Steps to reproduce are the most important part of any bug report.” https://bugzilla.mozilla.org/page.cgi?id=bug-writing.html
4. S. Davies & M. Roper, *What’s in a bug report?* (ESEM 2014) — “only observed behaviour and expected results appeared in more than 50% of reports.” https://strathprints.strath.ac.uk/50083/
5. GitHub Docs, *Configuring issue templates* — “Issue forms support several field types, including text inputs, dropdowns, checkboxes, and file uploads.” https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/configuring-issue-templates-for-your-repository
6. GitHub Docs, *Managing issue types* — “The default types are task, bug, and feature.” https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/managing-issue-types
7. GitHub Docs, *Managing issue fields* — “Priority (single-select): Urgent, High, Medium, Low”; “you can pin ‘Severity’ to bugs and ‘Impact’ to features.” https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/managing-issue-fields-in-your-organization
8. Atlassian, *User stories with examples and a template* — “As a [persona], I [want to], [so that]”; “This structure is not required.” https://www.atlassian.com/agile/project-management/user-stories
9. Atlassian, *How to create a product requirements document* — “Flag things that are out of scope”; sections include assumptions, user stories, questions. https://www.atlassian.com/agile/product-management/requirements
10. Atlassian, *Epics, stories, and initiatives* — “epics, stories, and tasks are hierarchical issue types.” https://www.atlassian.com/agile/project-management/epics-stories-themes
11. Scrum.org, *Walking Through a Definition of Ready* — “Each PBI should have clear acceptance criteria”; INVEST criteria. https://www.scrum.org/resources/blog/walking-through-definition-ready
12. Mountain Goat Software, *Agile Spikes* — “a time-boxed research activity.” https://www.mountaingoatsoftware.com/agile/what-are-agile-spikes
13. Mountain Goat Software, *Definition of Ready: What It Is and Why It’s Dangerous* — “I do not recommend using a definition of ready.” https://www.mountaingoatsoftware.com/blog/the-dangers-of-a-definition-of-ready
14. Mountain Goat Software, *Job Stories Offer a Viable Alternative to User Stories* — “A job story is focused less on the user performing some function than on the job to be done.” https://www.mountaingoatsoftware.com/agile/job-stories-offer-a-viable-alternative-to-user-stories
15. M. Ubl, *Design Docs at Google* — “Goals and non-goals”; “Design docs should be sufficiently detailed but short enough to actually be read by busy people.” https://www.industrialempathy.com/posts/design-docs-at-google/
16. Rust RFC template — “Why should we *not* do this?”; “What related issues do you consider out of scope.” https://raw.githubusercontent.com/rust-lang/rfcs/master/0000-template.md
17. Conventional Commits 1.0.0 — “fix: a commit of the type fix patches a bug”; “types other than fix: and feat: are allowed.” https://www.conventionalcommits.org/en/v1.0.0/
18. N. Nikeghbal et al., *GIRT-Data* — “only nearly 5% of GitHub repositories (with more than 10 stars) utilize it.” https://arxiv.org/html/2303.09236v2
19. N. Nikeghbal et al., *GIRT-Model* (MSR 2024) — “reduced resolution time (from 381.02 days to 103.18 days)”; “43% of IRTs are duplicated”; “trouble filling in an average of two fields.” https://arxiv.org/html/2402.02632
20. V. L. Bruno et al., *Writing Bug Reports for Software Repair Agents* (preprint, Nov 2026) — “show the strongest positive associations with pass probability”; “longer issues are associated with lower odds of success”; “unlabeled spans mostly consist of template text.” https://arxiv.org/html/2607.09553
21. Anthropic, *Prompting best practices* — “Put long-form data at the top”; “up to 30 percent”; “Include 3–5 examples for best results.” https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices
22. Anthropic, *Effective context engineering for AI agents* — “smallest possible set of high-signal tokens”; “context rot.” https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
23. OpenAI, *GPT-4.1 Prompting Guide* — “place your instructions at both the beginning and end”; “Markdown: We recommend starting here”; “JSON performed particularly poorly”; SWE-bench “close to 20%.” https://raw.githubusercontent.com/openai/openai-cookbook/main/examples/gpt4-1_prompting_guide.ipynb
24. Google, *Prompt design strategies* — “supply all the context first. Place your specific instructions or questions at the very end”; “always include few-shot examples.” https://ai.google.dev/gemini-api/docs/prompting-strategies
25. K. Hong, A. Troynikov & J. Huber, *Context Rot* (Chroma, 2025) — “performance grows increasingly unreliable as input length grows.” https://research.trychroma.com/context-rot
26. N. F. Liu et al., *Lost in the Middle* (TACL 2023) — “performance is often highest when relevant information occurs at the beginning or end.” https://arxiv.org/abs/2307.03172
27. DSPy repository — “algorithms for optimizing their prompts and weights”; MIT; ~39.5k stars. https://github.com/stanfordnlp/dspy
28. L. A. Agrawal et al., *GEPA* (ICLR 2026) — “can often turn even just a few rollouts into a large quality gain”; “35x fewer rollouts.” https://arxiv.org/abs/2507.19457
29. Promptfoo repository — “Compare performance of GPT, Claude, Gemini”; “Promptfoo is now part of OpenAI”; MIT. https://github.com/promptfoo/promptfoo
30. GEPA repository — “Works with as few as 3 examples”; “100–500 evaluations”; MIT. https://github.com/gepa-ai/gepa
31. L. Zheng et al., *Judging LLM-as-a-Judge* (NeurIPS 2023) — “achieving over 80% agreement”; position, verbosity and self-enhancement biases. https://arxiv.org/abs/2306.05685
32. Y. Zhou et al., *Large Language Models Are Human-Level Prompt Engineers* (APE) — “searching over a pool of instruction candidates proposed by an LLM.” https://arxiv.org/abs/2211.01910