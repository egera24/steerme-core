# Charter design for a one-change, owner-approved spec

## 1. What professional practice converges on

I compared the current spec-driven kits with requirements-engineering standards and older agile practice. They do not use one template, but they converge on a similar information model.

| Source | Artifacts and sections | Criteria form | Approval gate |
|---|---|---|---|
| **GitHub Spec Kit** | `spec.md`: prioritised user scenarios, an “Independent Test” per story, acceptance scenarios, `FR-###` requirements, key entities, `SC-###` success criteria, assumptions, edge cases. Plan and tasks are separate. [1] | Given/When/Then scenarios plus testable requirement statements | Quality checklist; clarification before planning [2][3] |
| **Amazon Kiro** | `requirements.md` (user stories, EARS acceptance criteria, edge cases), `design.md`, `tasks.md`. Each phase feeds the next. [5][6] | EARS: “WHEN … THE SYSTEM SHALL …” [6] | Review and confirm each phase; Quick Spec explicitly skips gates [7] |
| **OpenSpec** | `proposal.md` (why, what, capabilities, impact), delta `spec.md` (requirements and scenarios), optional `design.md`, `tasks.md`. [11] | `SHALL` requirement plus at least one WHEN/THEN scenario | Fluid: apply once tasks exist; no rigid phase gates [11][12] |
| **BMAD** | Ticket/PRD: numbered requirements, constraints, “what done looks like”, out of scope; story file: “flat atomic EARS requirements, verification checks, boundaries” [13][14][15] | EARS plus verification checks | Approve story breakdown and story files; blocking open questions stop refinement [14] |
| **Google design doc** | Context/scope, goals/non-goals, design, alternatives, cross-cutting concerns. 10–20 pages for a large project; 1–3 pages for a “mini design doc”. [20] | Prose and trade-offs, not acceptance criteria | Review, often multiple rounds |
| **ISO/IEC/IEEE 29148** | Defines required requirement information items and bidirectional traceability; treats a “good requirement” as necessary, unambiguous, complete, singular, feasible, verifiable, correct, conforming. [31][32] | Well-formed requirement statements | Verification and validation |

**What they agree on**

1. **What and why come before how.** Spec Kit, Kiro, OpenSpec and BMAD all separate the behaviour spec from design/tasks. OpenSpec states it directly: “A spec is a behavior contract, not an implementation plan.” [11]
2. **Criteria must be observable and testable.** Spec Kit requires every requirement to be testable and every user story independently testable. [1][2] Kiro claims EARS requirements can be “directly translated into test cases”. [6]
3. **Scope, edge cases, assumptions and dependencies are part of the spec.** Spec Kit has explicit Assumptions and Edge Cases sections; OpenSpec has impact and modified capabilities; BMAD has constraints, out-of-scope and open questions. [1][11][13]
4. **Identifiers and traceability matter.** Spec Kit uses `FR-###`/`SC-###`; OpenSpec requires every requirement to have a scenario; Kiro links requirements to properties and tasks. [1][9][11]

**Where they differ**

- **Syntax:** Spec Kit prefers Given/When/Then; Kiro and BMAD prefer EARS; OpenSpec uses `SHALL` statements plus scenarios.
- **Number of artifacts:** one `spec.md` (Spec Kit), three files (Kiro), four artifacts (OpenSpec), or a ticket tree (BMAD).
- **Ceremony:** Kiro has explicit phase approval; Spec Kit has checklists and clarification; OpenSpec markets itself as “lighter” than Spec Kit’s “rigid phase gates” [12]; BMAD sizes the process to the work.
- **Length:** Google’s design doc is 10–20 pages, but that is a design document, not a one-change Charter. BMAD’s epic PRD is about 2,000 words. [15][20] Neither is a good target for a non-coder approving one change.

Two older sources are useful but should not be copied wholesale. Scrum’s Definition of Done is an increment-level quality bar: “a formal description of the state of the Increment” [19]; it does not replace per-change acceptance criteria. A PRD is product- or epic-level; BMAD’s own guidance says an epic PRD is roughly 2,000 words. [15] A Charter is narrower.

## 2. Acceptance-criteria styles compared

| Style | Strengths | Typical failure |
|---|---|---|
| **Plain numbered statements** | Short, scannable, easy for a non-coder; good for simple rules | Compound or vague statements; no trigger or observable outcome; “fast”, “user-friendly”, “robust” |
| **Given/When/Then (Gherkin)** | Concrete, executable, good for multi-step user flows; forces context, action and observable result | Verbose; too many steps; UI-specific or implementation-specific steps; one scenario per requirement; fragile when labels change |
| **EARS** | One sentence; forces preconditions, trigger, system and response; concise and directly testable | Awkward for visual/“feels right” criteria; multiple behaviours in one sentence; authors still omit conditions; formal “shall” tone |
| **Checklists** | Good for readiness, quality gates and Definition of Done | Not behaviour; easy to tick without evidence; becomes rubber-stamping |
| **Examples / specification by example** | Excellent for clarifying business rules and edge cases; accessible to non-coders | Incomplete by nature; examples do not state the general rule; cannot be the only technique |

**Evidence.**

- The EARS controlled experiment (10 participants, 3 PLC requirements) found EARS easy to use, but “completeness being the most common issue” when rewriting and testing. Different participants chose different EARS patterns for the same requirement. [26] This is a small, domain-specific study; do not overgeneralise.
- An LLM Gherkin study (107 requirements, four documents) found high structural validity but mixed semantic coverage: 94.3% vs 92.9% semantic coverage for epic-organised vs requirement-aligned output. The naive baseline actually had higher negative-scenario coverage, 81.2% vs 67.0%. [27] This is a 2026 preprint with four documents; treat it as directional, not settled.
- Cucumber’s own reference recommends 3–5 steps per example and says `Then` should assert an observable output, not a database record. [17]
- The Agile Alliance warns that acceptance tests containing implementation details are hard for customers to review and can fail on “minor or cosmetic changes”. [18]
- Martin Fowler’s specification-by-example note says examples are often easier for non-nerds to produce, but “can’t be the only requirements technique”. [24]

**Practical conclusion:** use numbered EARS statements as the primary form, add one concrete example only where a rule is non-obvious, and use Gherkin only for multi-step user flows. Do not write a full Gherkin feature file for every criterion. Do not use checklists as acceptance criteria; use them as a separate readiness gate.

## 3. Test levels: unit, smoke, end-to-end

Google distinguishes **size** (resources: small runs in one process, medium on one machine, large across machines) from **scope** (how much code is validated). Its rough mix is 80% narrow unit, 15% medium integration, 5% end-to-end. [21] Fowler’s pyramid gives the same shape: “The more high-level you get the fewer tests you should have.” [22] Kent Dodds’ trophy adds a useful confidence test: “The more your tests resemble the way your software is used” the more confidence they give. [23]

**Who should choose the level?** The spec writer should propose it, and the planner should confirm or change it after design. Test level depends on architecture and on where seams can be isolated, which is not fully known when the Charter is written. Google’s size definitions are about resource access, not about the wording of the requirement. [21] Kiro also puts the testing strategy in `design.md`, after requirements. [6] So: the Charter states the required observable outcome and a provisional level; the planner may change it with a one-line reason in the change log. The reviewer checks the final level against the evidence.

**Non-functional criteria.** Make them measurable and give them a level. Google explicitly includes “testing performance, behavioral correctness, accessibility, and security” in what should be tested. [21] Performance becomes a smoke or end-to-end check with a threshold; security becomes a smoke check plus a review; accessibility can be an automated check plus a manual check.

**Criteria that cannot be automated.** Add an explicit `manual` value, or a separate “Manual acceptance” subsection. Name the person, the evidence (screenshot, recording, walkthrough) and the pass condition. Do not label a visual judgement as “e2e” just to fit the vocabulary. A criterion such as “the page feels calm” is not testable until it is turned into observable examples or a named reviewer’s checklist.

## 4. Traceability: criteria to tasks, tests and review

The minimum chain is:

`AC-03` → planner task `T-07` → test named `test_AC_03_*` → reviewer verdict `AC-03: PASS/FAIL/UNVERIFIED`.

Spec Kit’s `/analyze` command already does a version of this: it builds a requirements inventory, maps tasks to requirements, and flags “Requirements with zero associated tasks”. [3] Its task template maps every task to a user story for traceability. [4] Kiro’s property-based testing extracts properties from EARS requirements and keeps a “clear, traceable link between your requirements and the tests”. [9]

Two 2026 studies are relevant, with caveats:

- A preprint on “citation discipline” compared Spec Kit, OpenSpec and a variant requiring per-line `REQ-XXX` citations. Only the cited condition enabled automated hallucination detection (86.4% and 88.0% detection, 0% for the alternatives). The trade-off was lower output determinism. [29] This is a preprint, one author, and focused on generated code, not diff review.
- A peer-reviewed workshop paper (SpecOps 2026) found that asking an agent to document pre-conditions, post-conditions and undefined behaviour before generating tests improved bug detection by 9.8 percentage points and branch coverage by 2.5 points. [30]

I found **no direct study** showing that per-criterion traceability makes an AI reviewer catch missed requirements in a diff-review setting. That specific claim is **UNVERIFIED**. The reasonable inference is that requiring a per-AC verdict with evidence makes omissions visible and auditable, even if it does not prove better recall.

## 5. Open questions, assumptions and risks

The kits converge on explicit markers:

- Spec Kit allows at most three `[NEEDS CLARIFICATION]` markers and requires them to be gone before planning. [2] It also has an Assumptions section. [1]
- Kiro’s “Analyze Requirements” looks for ambiguities, “unstated assumptions”, conflicting constraints and missing edge cases. [8]
- OpenSpec says open questions are only for genuinely deferrable unknowns; if an answer would change the spec, approach or task breakdown, “resolve it now”. [11]
- BMAD tags guesses `[ASSUMPTION]`, records an owner and what each open question blocks, and will not mark an epic refined while blocking questions remain. [14][15]

**Recommendation:** split into `Q-01 [BLOCKING]` and `Q-02 [DEFERRED]`. A question blocks approval if its answer could change scope, an acceptance criterion, data handling, security, or a test level. A deferred question must have a default, an owner and a date; the owner sees it and can accept the default explicitly. To stop silent filling, require every normative sentence in the Charter to be tagged `[from prompt]`, `[from context]` or `[assumption A-01]`. A validator rejects untagged normative text. This is the same idea as Spec Kit’s clarification markers and the citation study’s per-line requirement citations. [2][29]

Risks should be separate from assumptions: `R-01`, likelihood, impact, mitigation, and whether the risk is acceptable. A high risk can block approval or require a named owner; a low risk should not clutter the owner’s first screen.

## 6. Length and readability for a non-coder

The evidence is blunt. NN/g found users have time to read at most 28% of an average page, “20% is more likely”, and read half the information only on pages of 111 words or less. [25] Google’s design-doc guidance says “sufficiently detailed but short enough to actually be read by busy people”, with 1–3 pages for a mini design doc. [20] BMAD’s epic PRD is about 2,000 words, but that is a capability-level document. [15] A 2026 study of SDD practice found that “most tool users read specs only partially or delegated their review”. [28]

**Recommendation:** 1–2 pages, 500–800 words for the Charter body, hard cap 1,000 words and seven acceptance criteria. Put the owner-facing part first:

1. **Decision requested** — one line.
2. **Problem and change in plain language** — quote the owner’s words, ≤120 words.
3. **In scope / out of scope** — three bullets each.
4. **Blocking questions** — if any, no approval.
5. **Acceptance criteria** — the contract.

Then assumptions, risks, verification detail and change log.

**What the approver should check** (not code or library choices):

- Is the problem described accurately, in my words?
- Is anything in scope that I did not ask for, or missing that I did ask for?
- Is each criterion something I could see or verify?
- Are the blocking questions genuinely blocking, and are the defaults acceptable?
- Is the manual/visual evidence credible?
- Do the risks match what I am being asked to accept?

## 7. Approval and rejection in practice

Kiro’s review gate lets the reviewer comment on exact passages and send comments at once. [5] Spec Kit’s clarification loop asks up to five targeted questions, one at a time, and writes the answers into the spec and a `Clarifications` section. [2] OpenSpec deliberately has no rigid phase gate; artifacts can be updated at any time. [12] BMAD asks for approval of the story breakdown and story files and flags assumptions. [14]

There is **no published typical number of review rounds** that I could verify. The practice literature describes iterative refinement, not a count. [28] Treat any fixed “three rounds” claim as **UNVERIFIED**.

**Recommended reject flow:**

1. `reject <id> "note"` requires a short note.
2. The model maps the note to the affected `AC-`/`Q-` IDs and proposes a **targeted patch**, not a full rewrite.
3. Show the owner a diff of only the changed criteria and any dependent criteria.
4. On confirmation, append a `## Change log` entry: round, note, changed IDs, timestamp, new Charter hash.
5. Re-review only the changed criteria and their dependents; re-approve the whole Charter.

Full rewrite only if more than about one third of the criteria change, or if the structure is invalid. That threshold is my judgment, not a sourced rule.

**Avoiding rubber-stamping:** show “what changed since last round”; require the owner to confirm the problem statement and the out-of-scope list explicitly; make the reject note mandatory; cap at two revise rounds, then switch to one-question-at-a-time clarification or the idea workshop. For low-risk maintenance changes, a lighter one-screen Charter is reasonable; for high-risk changes, do not auto-approve.

## 8. Recommendation for this pipeline

**Charter sections, in order:**

1. `# Charter: <title>` + metadata: ID, date, status, prompt hash, author model.
2. `## Decision` — “Approve this change?” + risk level.
3. `## Plain summary` — owner’s words verbatim + problem, who is affected, what changes (≤120 words).
4. `## Scope` — In / Out / non-goals.
5. `## Blocking questions` — `Q-01`, owner, default, what it blocks.
6. `## Acceptance criteria` — `AC-01 …` in EARS, each with a level and optional example.
7. `## Assumptions` — `A-01`, why, impact if wrong.
8. `## Risks` — `R-01`, likelihood, impact, mitigation.
9. `## Verification` — test-level counts, manual checks, commands, evidence required.
10. `## Change log` — append-only rounds, notes, approvals.

**Acceptance-criteria style:** numbered EARS statements, not full Gherkin. One short example:

> `AC-02 [unit] IF the request text is empty, THEN THE SYSTEM SHALL refuse submission and show "Describe the change".`

The `[unit]` tag is the provisional level. The planner may change it to `[smoke]` or `[e2e]` after design, recording `AC-02: unit → smoke (reason)` in the change log. Add `[manual]` as a fourth value for visual or “feels right” checks, with named evidence. Do not fake an automated test for a human judgement.

**Open questions and assumptions:** blocking questions stop approval. Deferred questions need a default, owner and date. Every normative sentence is tagged to the prompt, context or an assumption; untagged text fails validation.

**Length:** 500–800 words, 1–2 pages, seven criteria maximum. If it does not fit, split the change or move detail to an appendix.

**Approve / reject flow:** `charter review` shows the summary, criteria table, blocking questions and the diff since the last round. `approve` records the Charter hash, owner and timestamp in a git trailer. `reject "note"` produces a targeted patch and a change-log entry, then re-reviews only what changed. Two rounds maximum, then clarify.

**What would change my answer:**

- If the owner will not read even one page, reduce the owner-facing part to a 300-word card plus the three riskiest criteria.
- If there is no reliable automated test runner on Windows, use more `manual`/smoke checks and fewer e2e tests.
- If most changes are bugs, use a Kiro-style bugfix Charter (`current behaviour` / `expected behaviour` / `unchanged behaviour`) rather than the feature template. [10]
- If the work is regulated or audited, adopt ISO 29148-style bidirectional traceability and formal sign-off, with no deferred blocking questions. [31][32]
- If the pipeline adopts Cucumber and the team will maintain step definitions, use Gherkin for multi-step flows; otherwise EARS is shorter and easier for a non-coder.
- If approval fatigue persists, batch low-risk maintenance changes or auto-approve them with post-hoc review; do not do that for feature or security changes.

## Sources

1. GitHub Spec Kit, `spec-template.md` — https://raw.githubusercontent.com/github/spec-kit/main/templates/spec-template.md
2. GitHub Spec Kit, `specify.md` — https://raw.githubusercontent.com/github/spec-kit/main/templates/commands/specify.md
3. GitHub Spec Kit, `analyze.md` — https://raw.githubusercontent.com/github/spec-kit/main/templates/commands/analyze.md
4. GitHub Spec Kit, `tasks-template.md` — https://raw.githubusercontent.com/github/spec-kit/main/templates/tasks-template.md
5. Kiro, “Specs” — https://kiro.dev/docs/specs/
6. Kiro, “Feature Specs” — https://kiro.dev/docs/specs/feature-specs/
7. Kiro, “Requirements-First Workflow” — https://kiro.dev/docs/specs/feature-specs/requirements-first/
8. Kiro, “Analyze Requirements” — https://kiro.dev/docs/specs/analyze-requirements/
9. Kiro, “Correctness with Property-based tests” — https://kiro.dev/docs/specs/correctness/
10. Kiro, “Bugfix Specs” — https://kiro.dev/docs/specs/bugfix-specs/
11. OpenSpec, “spec-driven” — https://openspec.dev/docs/schemas/spec-driven
12. OpenSpec README — https://github.com/Fission-AI/OpenSpec
13. BMAD, “How BMad Works” — https://docs.bmad-method.org/start/how-bmad-works/
14. BMAD, “Plan an Epic’s Stories” — https://docs.bmad-method.org/plan/plan-an-epics-stories/
15. BMAD, “Write a PRD” — https://docs.bmad-method.org/plan/write-a-prd/
16. Alistair Mavin, “EARS” — https://alistairmavin.com/ears/
17. Cucumber, “Gherkin Reference” — https://cucumber.io/docs/gherkin/reference/
18. Agile Alliance, “Acceptance Testing” — https://www.agilealliance.org/glossary/acceptance/
19. Scrum Guides, “The 2020 Scrum Guide” — https://scrumguides.org/scrum-guide.html
20. Malte Ubl, “Design Docs at Google” — https://www.industrialempathy.com/posts/design-docs-at-google/
21. Google, *Software Engineering at Google*, Chapter 11 — https://abseil.io/resources/swe-book/html/ch11.html
22. Martin Fowler, “The Practical Test Pyramid” — https://martinfowler.com/articles/practical-test-pyramid.html
23. Kent C. Dodds, “The Testing Trophy and Testing Classifications” — https://kentcdodds.com/blog/the-testing-trophy-and-testing-classifications
24. Martin Fowler, “Specification By Example” — https://martinfowler.com/bliki/SpecificationByExample.html
25. Jakob Nielsen, “How Little Do Users Read?” — https://www.nngroup.com/articles/how-little-do-users-read/
26. Salari et al., “An Empirical Investigation of Requirements Engineering and Testing Utilizing EARS Notation in PLC Programs,” *SN Computer Science* (2025) — https://link.springer.com/article/10.1007/s42979-025-03843-3
27. Siddeeq et al., “Epic-Organized vs. Requirement-Aligned Gherkin,” arXiv:2607.01980 — https://arxiv.org/html/2607.01980v1 (preprint)
28. Agarwal et al., “Spec-Driven Development as Prescribed and as Practiced,” arXiv:2608.25202 — https://arxiv.org/html/2608.25202v5 (preprint)
29. Subham Panda, “Citation Discipline in Spec-Driven Development,” arXiv:2606.30689 — https://arxiv.org/abs/2606.30689 (preprint)
30. Tufano et al., “Grounding AI Agents in Contracts,” arXiv:2608.17177 — https://arxiv.org/abs/2608.17177 (to appear, SpecOps 2026)
31. ISO, “ISO/IEC/IEEE 29148:2018” — https://www.iso.org/standard/72089.html
32. Cam Adkins, “ISO/IEC/IEEE 29148 and What Makes a Requirement Good” — https://notes.camadkins.com/cs/standards/ieee-29148-requirements-engineering (secondary summary; the standard itself is paywalled)