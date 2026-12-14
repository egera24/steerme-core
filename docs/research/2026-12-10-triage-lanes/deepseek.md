# Triage design for a one-owner, agent-driven delivery pipeline

## 1. What professional triage actually decides

Four traditions solve four different problems, and the pipeline is trying to do all four in one step.

**Open source (Kubernetes).** Triage is a recurring social process, not a gate: "categorizing issues and pull requests based on factors such as priority/urgency, SIG ownership" [1]. New items get `needs-triage`; a SIG accepts with `/triage accepted`; it sets `kind/*` (bug, feature, support), `priority/*`, and ownership. Priority is explicitly a scheduling scale, not an impact scale: `critical-urgent` means "drop what you're doing", `important-soon` "ideally in time for the next release", `backlog` "Deferrable indefinitely" [1]. Items missing facts get `triage/needs-information` and, with no reply in 20 days, are closed [1].

**ITIL/ITSM.** Change enablement classifies each change and assigns an authority. "Standard changes are pre-approved, low-risk, and repeatable changes"; "Normal changes require risk assessment and approval" and are routed by risk and impact; emergency changes are expedited and reviewed afterwards [3]. The modern emphasis is delegated authority (a change authority, a peer reviewer, or an automated pipeline gate) rather than a central board for everything [3].

**Design-doc gates (Rust, Python, Kubernetes).** Rust sends "bug fixes and documentation improvements" through normal pull requests, and reserves the RFC process for "substantial" changes [13]. Python: "Most enhancements and bug fixes don't need a PEP" [14]. Kubernetes: "KEPs are required for most non-trivial changes" — controversial items, most new features except the very smallest, major changes, and wide-ranging changes [15]. All three leave the boundary to judgement, with examples rather than numbers.

**Product intake.** Shape Up treats incoming requests as "raw ideas" and immediately sets an *appetite* (a time budget) and narrows the problem before any solution work [4].

**Where they agree:** triage decides *type, owner, urgency, and how much process*; a human or a delegated authority owns the decision; the expensive path is reserved for a minority of items; incompleteness is a legitimate triage outcome (ask, park, or close) rather than a reason to guess.

**Where they differ:** OSS optimises for volume and uses cheap labels plus consensus meetings; ITIL optimises for accountability and uses risk plus named authority; product teams optimise for value and use appetite. Only ITIL makes risk the primary routing variable. None of them lets an automated classifier be the final authority on a high-impact change.

## 2. Size: useful as a bucket, useless as a forecast

Practitioners use four incompatible scales:

| Scale | Definition | Source |
|---|---|---|
| Appetite | "a time budget for a standard team size"; small batch = 1–2 weeks, big batch = 6 weeks | [4] |
| Story points | "unitless, project-specific effort estimates" | [7] |
| Lines/files | "100 lines is usually a reasonable size for a CL, and 1000 lines is usually too large"; "The number of files that a change is spread across also affects its 'size.'" | [5] |
| Time box | fixed calendar window, variable scope | [4] |

The evidence says human size judgements are weak. Across 37,440 user stories in 37 projects, the correlation between expert story points and actual development time was "strong for only 7% of the projects", and "the human estimator tends to misestimate in 78% of the cases" [6]. Shape Up's distinction is the right frame: "Estimates start with a design and end with a number" [4] — estimating before design is conceptually backwards.

LLMs do better than that on curated backlog text: zero-shot, "LLMs can predict story points better than supervised deep learning models trained on 80% of the data", and a few examples improve it further [7]. But that study used issue titles and descriptions written by developers, not a non-coder's two-sentence form, and story points differ per project, so the result does not transfer as an absolute number.

**Implication:** size should be a coarse routing bucket defined by *expected touch surface*, not hours, and should be verified later against the actual diff. That is exactly what Google's rule does: size is about reviewability, and file spread counts as much as line count [5].

## 3. Risk: the reliable signals arrive late

The standard model is multiplicative: "Risk = Likelihood * Impact", with likelihood and impact each scored 0–9 and collapsed to low/medium/high [8]. That works when you can enumerate threat agents, vulnerabilities and business impact. A one-line request from a non-coder gives you almost none of that.

Better textual triggers exist. Nygard's definition of an "architecturally significant" decision — one that would "affect the structure, non-functional characteristics, dependencies, interfaces, or construction techniques" [9] — is a checklist you can apply to prose. So are hazard topics: authentication/permissions, payments, personal data, secrets, migrations and deletions, external contracts, dependencies, deploy/infra.

The strongest *empirical* risk signals are post-hoc, not pre-hoc. Relative code churn predicted defect density and separated fault-prone from clean binaries "with an accuracy of 89.0 percent" [10] — but churn requires a diff. Path-based review rules (CODEOWNERS: "Code owners are automatically requested for review" [32]) require a file list. DORA's change fail rate — "the ratio of deployments that require immediate intervention" [11] — is an outcome metric for tuning, not a per-change predictor, and DORA itself warns against turning metrics into targets [11].

So: **topic-level risk can plausibly be flagged from the request text; the accuracy of doing so is UNVERIFIED.** Treat intake risk as a floor plus explicit unknowns, and re-check risk after the plan names files, dependencies and data changes. I found no study validating text-only risk classification of non-coder requests.

## 4. Bugs: severity is impact, priority is a decision

Bugzilla is unusually clear. "The Severity field indicates how severe the problem is—from blocker ('application unusable') to trivial ('minor cosmetic issue')"; priority "is used to prioritize bugs, either by the assignee, or someone else with authority to direct their time such as a project manager" [12]. Severity is a property of the defect; priority is a property of the schedule. Kubernetes collapses both into priority labels with time horizons [1].

Is severity useful to this pipeline? Only as a *hazard input*, not as a five-level field. Multiclass severity prediction is hard: zero-shot LLMs reach macro-F1 0.305–0.321, below every TF-IDF baseline (0.430–0.489), and fine-tuned models reach only ~0.49–0.53 while missing most extremes — one fine-tuned model found 36% of Critical reports, another found 69% of Critical but only 21% of Minor [31]. Binary "severe/not" results that look like 98% accuracy should be treated with suspicion (class imbalance, duplicated reports). For a solo owner, the practical severity question is binary: *could this lose data, money, access, or uptime?* Priority is then trivial: now or later.

## 5. Routing to process depth: what the evidence supports

Thresholds in the wild are qualitative ("substantial", "non-trivial", "major") [13][14][15]. ITIL's fast lane is the pre-approved standard change: the process is authorised once, then instances skip assessment [3]. That is the correct pattern for a pipeline: authorise *classes* of change, not individual changes.

On adaptive effort, the evidence is fairly consistent:

- **More compute helps mainly on hard problems.** The benefit of test-time compute "critically varies depending on the difficulty of the prompt"; compute-optimal allocation improved efficiency more than 4x over best-of-N [22].
- **More compute on easy problems is waste.** o1-like models allocate "excessive computational resources ... for simple problems with minimal benefit", and generate *more* solution rounds on easier problems [23].
- **Self-critique without an external signal does not work.** "LLMs struggle to self-correct their responses without external feedback", sometimes degrading [20]. An external critic does work: model critiques were preferred over human critiques in 63% of cases, and "models catch more bugs than human contractors paid for code review" [24].
- **Multi-agent debate helps on reasoning/factuality** [21], but multi-agent systems fail for structural reasons: 14 failure modes in three categories (system design, inter-agent misalignment, task verification) [26]. A simple three-phase pipeline beat complex agents on SWE-bench Lite at lower cost [25].
- **Routing is only as good as the classifier.** "Routing works well for complex tasks where there are distinct categories ... and where classification can be handled accurately" [27], and complexity should be added "only when it demonstrably improves outcomes" [27].
- **Clarifying questions pay off when ambiguity is real** — see §6.

**There is no published evidence mapping size × risk combinations to optional steps.** That table has to be designed from mechanism (does the step add information the next step lacks?) and then measured. The defensible mechanism: extra steps pay when (a) the request is ambiguous, (b) there is an external verifier, or (c) the task is genuinely hard; they waste effort when the request is clear and the change is small.

## 6. Missing information

The classic finding: bug reports suffer "an information mismatch between what developers need and what users supply"; steps to reproduce and stack traces are the most useful and the hardest for reporters to provide [16]. Kubernetes encodes the operational response: label `triage/needs-information`, comment, close if no reply in 20 days [1].

For code generation specifically, ambiguity is measurable and models are bad at handling it unprompted. HumanEvalComm injects inconsistency, ambiguity and incompleteness and measures whether models ask [17]. Baseline models ask rarely — a fine-tuned model reaches a "63% communication rate (40% absolute increase)" [18], implying roughly 23% before tuning. ClarifyCodeBench adds two findings that matter here: strong code generation "does not inherently translate to effective requirement clarification", and clarification "degrades sharply as the density of ambiguities increases" [19]; more reasoning tokens gave only marginal gains at spotting ambiguity [19].

**What should happen when information is missing:** ask before writing the spec, one question at a time, capped (3–5), each question tied to a decision it unblocks. If the owner cannot answer, record the assumption explicitly and let the spec approval be the point where it is confirmed. Never let the model silently fill a gap and present it as fact.

## 7. Model versus rules

**LLM zero-shot classification of ordinal labels is weak.** On four-level severity, zero-shot LLMs lost to TF-IDF [31]. Cheap lexical baselines are strong, auditable and deterministic.

**LLMs have known scoring biases.** Ratings "cluster near the midpoint of scales and are often excessively lenient", and LLMs "reproduce the familiar patterns of human raters" when judging items one at a time [28]. Notably, the same study found LLMs were more accurate when evaluating several items *simultaneously* [28] — absolute labels drift, comparative judgements anchored to examples are better.

**Confidence is not a probability.** Verbalised confidence is better calibrated than token probabilities, "often reducing the expected calibration error by a relative 50%" [29], but it is still an estimate that must be validated against outcomes, not displayed as a percentage without evidence.

**Runs are not reproducible.** At temperature 0, one model produced "80 unique completions" out of 1000 identical requests, because batch size changes numerics [30]. Any single-shot label can flip. Log the exact prompt and model version, use an enum-constrained schema, and re-run only when the record will route an expensive step.

**Rules win** where the signal is lexical or path-based and the policy must not drift: hard hazard keywords, protected paths, "any migration file → high", "type = not sure → workshop". **Models win** on reading intent, detecting ambiguity, drafting questions, and choosing within a band. **Hybrid, with rules as a floor:** a rule can force a step or a risk level up; a model can raise but never lower a rule-set level; the owner can override upward freely and downward only with a recorded reason.

**Tuning with ~3 changes/week.** You cannot fit a classifier on 150 examples/year. Instead: (1) hand-review the first 20–30 triage records; (2) audit every override and every escaped defect; (3) change a threshold only after two misses of the same kind, and record which rule id would have caught them; (4) track four numbers — high-risk under-calls (target 0), override rate, share of optional steps whose output the owner discarded, and spec/plan rework. Tune rules, not weights.

## 8. What the triage record should contain

A single JSON object, written before the spec and shown with it:

- `schema_version`, `change_id`, `created_at`, `policy_version`, `model_id`, `prompt_hash`
- `type`: one of feature / bug / design_gap / maintenance / unsure, plus `type_owner_stated` (the form value) so a reclassification is visible
- `size`: S/M/L, `size_basis` (expected files, expected lines, or "unknown"), `inferred: true`
- `risk`: low/medium/high, `risk_factors[]` each with `rule_id` and the matched phrase
- `hazards[]`: auth, payments, pii, secrets, destructive_data, dependency, public_api, infra, none
- `ambiguity`: clear / gaps / unusable, plus `open_questions[]` (max 3, one sentence each)
- `steps`: workshop, devil_advocate, planning_council, spec_plan_combined — each boolean with a one-line `why`
- `confidence`: per field, low/medium/high, plus `basis`: rule / model / owner-stated
- `owner_summary`: 2–3 plain sentences: what will happen, why, and the questions

**What the owner sees:** the summary, the questions, and a single "change how this is handled" control — not the JSON, not the score. **What the owner can override:** add or remove optional steps, raise risk, correct the type, answer or dismiss questions. Risk set by a hard rule can be raised but not silently lowered; a lowered floor is logged and shown in the PR description.

## 9. Recommendation

**Definitions.**

| Field | Value | Definition |
|---|---|---|
| size | **S** | One self-contained change: ≤2 files, ≤100 changed lines, no interface, schema, config or dependency change. |
| | **M** | ≤10 files or ≤500 lines, or one interface/schema/config change, or one new dependency; no data migration. |
| | **L** | >10 files, >500 lines, any migration/backfill/delete, any new external service, or "cannot be bounded from the request". |
| risk | **low** | Failure is fixed by revert; no user data, no sensitive path; affects only tooling, docs or copy. |
| | **medium** | User-visible behaviour, shared code or config; recoverable by revert; no money, PII or access control. |
| | **high** | Touches auth/permissions/sessions, payments/pricing/entitlements, PII or secrets, migrations/deletes, an external contract, dependencies or deploy. |

**Who decides.** Rules set type-to-step defaults, all hazard floors, and the spec+plan rule. The model sets size within the middle band, detects ambiguity, drafts questions, and may raise risk. The owner may add steps and raise risk at any time, and may lower size or remove a step with a logged reason.

| size | risk | Workshop | Devil's Advocate | Planning council | Spec+plan |
|---|---|---|---|---|---|
| S | low | – | – | – | **combined** |
| S | medium | – | only if `gaps` | – | **combined** |
| S | high | – | **yes** | optional (2+ plausible designs) | separate |
| M | low | – | only if `gaps` | – | **combined** |
| M | medium | – | only if `gaps` | – | separate |
| M | high | – | **yes** | **yes** | separate |
| L | low | only if no concrete outcome | only if `gaps` | **yes** | separate |
| L | medium | only if no concrete outcome | **yes** | **yes** | separate |
| L | high | **yes** | **yes** | **yes** | separate |

Overrides on top of the table: `type = unsure` → Workshop on. `ambiguity = unusable` → Devil's Advocate on, spec blocked until questions are answered. Any hazard not addressed in the request → first Devil's Advocate question.

Always on, unchanged: context, spec, plan, code, cross-vendor review, PR.

**What would change my answer**

- If S changes routinely exceed 500 lines or 10 files, the size definitions are wrong — switch to two buckets (bounded / unbounded) and route on ambiguity and risk only.
- If any high-risk change is discovered post-hoc to have touched auth, money or data while triage said low, move those to path-and-keyword rules only; the model loses the right to set risk.
- If combined spec+plan approval causes plan rework in more than about one change in five, revert to separate approvals for M as well.
- If Workshop ideas are rarely selected, or Devil's Advocate questions are mostly answered "I don't know", replace them with a fixed three-question checklist.
- If a second vendor's review finds nothing across a long run of S/low changes, demote review to a single reviewer for that cell.
- If text-only risk detection is later validated (it is currently UNVERIFIED), the model can take over medium-risk assignment; until then rules stay the floor.

## Sources

1. Kubernetes Contributors, *Issue Triage Guidelines* — https://www.kubernetes.dev/docs/guide/issue-triage/ — "categorizing issues and pull requests based on factors such as priority/urgency, SIG ownership"; "Deferrable indefinitely."
2. *Change Enablement in ITIL 4* (ITSM.tools, 2026) — https://itsm.tools/change-enablement/ — "Standard changes are pre-approved, low-risk, and repeatable changes."
3. R. Singer, *Shape Up*, ch. 3 — https://basecamp.com/shapeup/1.2-chapter-03 — "the appetite as a time budget for a standard team size."
4. Google, *eng-practices: Small CLs* — https://google.github.io/eng-practices/review/developer/small-cls.html — "100 lines is usually a reasonable size for a CL, and 1000 lines is usually too large."
5. V. Tawosi, R. Moussa, F. Sarro, *On the Relationship Between Story Point and Development Effort* (ESEM 2022) — https://discovery.ucl.ac.uk/id/eprint/10151116 — "the human estimator tends to misestimate in 78% of the cases."
6. P. P. Shetty et al., *Story Point Estimation Using Large Language Models* (arXiv 2603.06276) — https://arxiv.org/abs/2603.06276 — "Story points are unitless, project-specific effort estimates."
7. OWASP, *Risk Rating Methodology* — https://owasp.org/www-community/OWASP_Risk_Rating_Methodology — "Risk = Likelihood * Impact."
8. M. Nygard, *Documenting Architecture Decisions* (2011) — https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions — "affect the structure, non-functional characteristics, dependencies, interfaces, or construction techniques."
9. N. Nagappan, T. Ball, *Use of Relative Code Churn Measures to Predict System Defect Density* (ICSE 2005) — https://www.microsoft.com/en-us/research/publication/use-of-relative-code-churn-measures-to-predict-system-defect-density/ — "relative measures of code churn is highly predictive of defect density."
10. DORA, *Software delivery performance metrics* — https://dora.dev/guides/dora-metrics-four-keys/ — "the ratio of deployments that require immediate intervention."
11. Bugzilla, *Understanding a Bug* — https://bugzilla.readthedocs.io/en/latest/using/understanding.html — "The Severity field indicates how severe the problem is."
12. Rust project, *RFCs README* — https://github.com/rust-lang/rfcs/blob/master/README.md — "Many changes, including bug fixes and documentation improvements can be implemented and reviewed via the normal GitHub pull request workflow."
13. Python, *PEP 1* — https://peps.python.org/pep-0001/ — "Most enhancements and bug fixes don't need a PEP."
14. Kubernetes, *KEP README* — https://github.com/kubernetes/enhancements/blob/master/keps/README.md — "KEPs are required for most non-trivial changes."
15. N. Bettenburg et al., *What Makes a Good Bug Report?* (FSE 2008), abstract quoted at https://neverworkintheory.org/2011/08/30/what-makes-a-good-bug-report.html — "an information mismatch between what developers need and what users supply."
16. J. J. W. Wu, F. H. Fard, *HumanEvalComm* (TOSEM 2025) — https://arxiv.org/abs/2406.00215 — "communication skills of LLMs ... being able to ask clarifying questions."
17. J. J. W. Wu et al., *Can Code Language Models Learn Clarification-Seeking Behaviors?* — https://arxiv.org/abs/2504.16331 — "63% communication rate (40% absolute increase)."
18. Z. Fang et al., *ClarifyCodeBench* (arXiv 2607.00711) — https://arxiv.org/abs/2607.00711 — "Strong code generation performance does not inherently translate to effective requirement clarification."
19. J. Huang et al., *Large Language Models Cannot Self-Correct Reasoning Yet* (ICLR 2024) — https://arxiv.org/abs/2310.01798 — "LLMs struggle to self-correct their responses without external feedback."
20. Y. Du et al., *Improving Factuality and Reasoning through Multiagent Debate* — https://arxiv.org/abs/2305.14325 — "multiple language model instances propose and debate their individual responses."
21. C. Snell et al., *Scaling LLM Test-Time Compute Optimally* — https://arxiv.org/abs/2408.03314 — "critically varies depending on the difficulty of the prompt."
22. X. Chen et al., *Do NOT Think That Much for 2+3=?* — https://arxiv.org/abs/2412.21187 — "excessive computational resources are allocated for simple problems with minimal benefit."
23. N. McAleese et al., *LLM Critics Help Catch LLM Bugs* — https://arxiv.org/abs/2407.00215 — "models catch more bugs than human contractors paid for code review."
24. C. S. Xia et al., *Agentless* — https://arxiv.org/abs/2407.01489 — "the simplistic Agentless is able to achieve both the highest performance."
25. M. Cemri et al., *Why Do Multi-Agent LLM Systems Fail?* — https://arxiv.org/abs/2503.13657 — "14 unique modes, clustered into 3 categories."
26. Anthropic, *Building effective agents* (2024) — https://www.anthropic.com/engineering/building-effective-agents — "Routing works well for complex tasks where there are distinct categories."
27. R. M. Rilke, D. Sliwka, *When Algorithms Rate Performance?* (IZA DP 18371, 2026) — https://www.iza.org/publications/dp/18371 — "ratings cluster near the midpoint of scales and are often excessively lenient."
28. K. Tian et al., *Just Ask for Calibration* (EMNLP 2023) — https://arxiv.org/abs/2305.14975 — "verbalized confidences ... are typically better-calibrated than the model's conditional probabilities."
29. H. He / Thinking Machines Lab, *Defeating Nondeterminism in LLM Inference* (2025) — https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/ — "we generate 80 unique completions."
30. A. Kanatov et al., *Bug Severity Classification with Fine-Tuned Open LLMs* — https://arxiv.org/abs/2610.34127 — "zero-shot runs reach macro-F1 0.305 and 0.321, below every TF-IDF model."
31. GitHub Docs, *About code owners* — https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners — "Code owners are automatically requested for review."

Note: the ITIL 4 source is a practitioner summary because the AXELOS practice guide is not openly readable; the standard/normal/emergency taxonomy is corroborated across ITSM sources but I did not open an AXELOS page directly.