# AI slop in agent-written software

*Research checked 8 December 2026. “Slop” is a contested label, not a standardized defect category. A smell is a reason to inspect a change, not proof it is bad or AI-written.*

## 1. Definition and checkable symptoms

A 2026 study of developer discussions describes slop as low-quality output with a veneer of competence, low production effort, and mass producibility. It distinguishes slop from hallucination: correct code can still waste reviewers’ time. A newer coding-agent study defines *code slop* more narrowly as unnecessary code volume, control-flow complexity, or maintainability debt beyond task needs. These definitions disagree on scope: one covers many artifacts and social costs; the other measures code maintainability. Neither makes “AI-written” synonymous with “slop.” ([Baltes et al., 2026](https://assets.empirical-software.engineering/pdf/ieeesw26-ai-slop.pdf#page=1) — “superficial competence”; [Gandhi et al., COLM 2026 Workshop](https://borowiecki.dev/pdf/2612.01914#page=15) — “unnecessary code volume, control-flow complexity, and maintainability debt”)

**Reviewable symptoms:** duplicated helpers or dead code; needless abstractions, nesting, and complexity; unexplained fallback-on-fallback; swallowed exceptions, unsafe casts, TODO stubs, or fictional imports/services; tests changed to make broken code pass; broad formatting or debug artifacts unrelated to the task; comments that narrate obvious code; docs or PRs that are verbose, vague, or claim work the diff does not show. These are recurring practitioner complaints and scanner targets, not a universally agreed checklist. ([Baltes et al., 2026](https://assets.empirical-software.engineering/pdf/ieeesw26-ai-slop.pdf#page=4) — “test subversion”; [aislop repository](https://github.com/scanaislop/aislop) — “swallowed exceptions, hidden fallbacks, `as any` casts”)

For UI, commonly flagged tells include generic gradients, decorative sparkle icons, redundant pill badges, repeated card grids, and generic typography. These are aesthetic judgments: the same pattern can be intentional when it serves a design system or user need. PR/commit prose likewise needs a truth check against the actual change; style alone cannot reliably establish authorship or quality. ([antislop rules](https://github.com/miqdadbadjuber/anti-slop) — “FORBIDDEN as default without purpose”; [Baltes et al., 2026](https://assets.empirical-software.engineering/pdf/ieeesw26-ai-slop.pdf#page=1) — “from generated code and pull requests to documentation and bug reports”)

## 2. Where teams intervene

| Moment | Typical mechanisms and purpose |
|---|---|
| Brief / plan | Human supplies behavior, acceptance examples, scope, and non-goals; `AGENTS.md`/`CLAUDE.md` carries durable project rules. Use a spec or plan for multi-file work. |
| Coding | Agent skills or slash commands give task-specific workflows; hooks can run deterministic checks after edits. Subagents can work separately on bounded implementation or audit tasks. |
| Test / self-review | Run tests, formatters, linters, security/dependency scanners; ask the coding agent to inspect its diff, test changes, and report exact commands/results. |
| Independent review | A different-vendor agent reviews the diff against the task, tests, and repository invariants. Treat it as another reviewer, not a guarantee. |
| PR / CI | Require small, scoped diffs, review checklist, automated checks, and required human approval. CI is the hard gate; review bots flag issues but can miss them or create noise. |
| Periodic cleanup | Scan for duplication, dead code, complexity, and stale docs; refactor only with behavior checks. Avoid optimizing a score alone. |

This mapping reflects tool capabilities and practitioner proposals; there is no evidence that every team follows every stage. Claude Code documents persistent project instructions, on-demand skills, and event-triggered hooks; Codex documents scoped repository review rules and warns tests/branch protection remain hard enforcement. ([Claude Code overview, undated](https://code.claude.com/docs/en/overview?_rsc=1w3nc) — “Hooks let you run shell commands before or after”; [OpenAI, 20 July 2026](https://developers.openai.com/blog/custom-code-review-rules-for-codex) — “tests, branch protections, and required approvals continue to provide hard enforcement”)

## 3. Real artifacts and adoption evidence

| Artifact | What it does; when it runs | Adoption evidence seen |
|---|---|---|
| [`antislop`](https://github.com/miqdadbadjuber/anti-slop) | Cross-agent rule pack/skills for generic UI, copy, accessibility, and code-comment patterns; agent loads relevant skills when prompted/task-matched. | Directory page reported 4,599 GitHub stars, but its snapshot was about two months old when opened; not an install count. ([page](https://agentmods.dev/plugins/miqdadbadjuber/anti-slop/anti-slop), observed 8 Dec 2026 — “4,599 stars”) |
| [`aislop`](https://github.com/scanaislop/aislop) | Deterministic scanner for dead code, duplication, unsafe casts, swallowed errors, formatting, and security; manual scan, edit hook, pre-commit, or CI gate. | UNVERIFIED: repository page opened, but no current star count or independent adoption measure verified. ([repo](https://github.com/scanaislop/aislop), undated — “no LLM in the runtime path”) |
| [`desloppify`](https://github.com/peteromallet/desloppify) | Mechanical scan plus LLM review of subjective code quality; manual agent fix loop or full-codebase CI profile. | GitHub showed 4.2k stars on 8 Dec 2026; stars indicate interest, not usage. ([repo](https://github.com/peteromallet/desloppify), observed 8 Dec 2026 — “dead code, duplication, complexity”) |
| [`Ruff`](https://github.com/astral-sh/ruff) and [`pytest`](https://github.com/pytest-dev/pytest) | Ruff lint/format: local, pre-commit, or CI. Pytest: explicit test run and CI gate. General quality tools, not AI detectors. | GitHub showed 50.4k Ruff stars and 14.6k pytest stars in pages observed 8 Dec 2026; not agent-specific adoption. ([Ruff](https://github.com/astral-sh/ruff), observed 8 Dec 2026 — “Python linter and code formatter”; [pytest](https://github.com/pytest-dev/pytest), observed 8 Dec 2026 — “small tests”) |
| [`Bandit`](https://github.com/PyCQA/bandit) + [`pip-audit`](https://github.com/pypa/pip-audit) | Python security lint and dependency vulnerability audit; run locally and in CI. | UNVERIFIED: tool purpose verified on project pages; no reliable current adoption counts verified. ([Bandit](https://github.com/PyCQA/bandit), undated — “common security issues”; [pip-audit](https://github.com/pypa/pip-audit), undated — “known security vulnerabilities”) |
| Codex Code Review rules in [`AGENTS.md`](https://developers.openai.com/blog/custom-code-review-rules-for-codex) | Scoped custom review rules; invoked for review, not a deterministic gate. | OpenAI reports internal eval of 98% custom-finding recovery with rules vs. 58.3% baseline; company eval, not independent evidence. ([OpenAI, 20 July 2026](https://developers.openai.com/blog/custom-code-review-rules-for-codex) — “98% … compared with 58.3%”) |

## 4. What evidence says

**Measured, with limits:** GitClear’s analysis of 153 million changed lines reported rising churn and duplication in the period around AI adoption; its 2025 report says 2024 was the first year copy/pasted lines exceeded moved lines. This is observational vendor research, not a controlled causal test of coding agents. ([GitClear, 2024/2025 report](https://gitclear-public.s3.us-west-2.amazonaws.com/GitClear-AI-Copilot-Code-Quality-2025.pdf#page=5) — “Copy/Pasted lines exceeded the count of ‘Moved’ lines”)

Test quality is not captured by test count or coverage alone. A study of 20,505 generated Java test suites found recurring smells including assertion roulette and magic-number tests; this is benchmark evidence for its models/languages, not every current agent. ([“On the Diffusion of Test Smells,” online 7 Aug 2026](https://doi.org/10.1145/3838597) — “Assertion Roulette and Magic Number Test”)

A December 2026 controlled benchmark evaluated 2,268 long-horizon agent runs on 42 Python evolution tasks. Adaptive cleanup reduced measured code volume, complexity, and maintainability debt more than a final cleanup pass; results varied by model, and strict task resolution also varied. This supports checking maintainability alongside tests, not a universal “cleanup works” guarantee. ([Gandhi et al., COLM 2026 Workshop](https://borowiecki.dev/pdf/2612.01914#page=15) — “A single final cleanup pass barely reduces slop”)

**What remains unproven:** I found no independent causal study showing that a particular `AGENTS.md`/`CLAUDE.md` length or skill pack reliably reduces real-world slop. OpenAI’s guidance warns that long, overlapping instructions can waste context or conflict; its custom-review eval is narrower than general code quality. Claims that a particular anti-slop plugin “fixes” outcomes are UNVERIFIED absent controlled evaluation. ([OpenAI, 11 Sep 2026](https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra) — “descriptions can often contradict each other”; [OpenAI review eval](https://developers.openai.com/blog/custom-code-review-rules-for-codex) — “small, scoped sets”)

## 5. Recommendation: small Python project, owner cannot read code

Use an independent, different-vendor agent review plus deterministic CI. The human owner should approve against visible behavior and a short plain-language report; an AI reviewer cannot replace understanding of product requirements.

**Always-on rules (10 lines):**

1. Implement only the requested behavior; ask when requirements conflict or are missing.
2. Read the relevant code and tests before editing; follow existing project patterns.
3. Keep the diff small; avoid unrelated formatting, dependencies, abstractions, and files.
4. Reuse existing helpers; remove temporary files, debug output, and dead code.
5. Handle errors explicitly; never hide exceptions or invent fallback behavior.
6. Do not invent APIs, services, requirements, or dependencies.
7. Add or update tests for each changed behavior, including relevant failure cases.
8. Never weaken or delete a test merely to make the suite pass.
9. Run the project checks; report exact commands and pass/fail results.
10. Summarize changed behavior, files, risks, and anything not verified in plain language.

**Independent reviewer checklist:** Does the diff meet each acceptance example? Is every changed path necessary? Are tests asserting outcomes and failure cases, and were existing tests weakened? Are imports/dependencies real and required? Are errors, authorization, input boundaries, and secrets handled safely? Does documentation/PR text match the implementation and test evidence? Did checks run, with outputs? List findings with file/line, severity, and concrete reproduction; say “not assessed” where evidence is missing. Require no unresolved critical/high findings before human approval.

**Deterministic checks:** `pytest -q`; `ruff check .`; `ruff format --check .`; `bandit -r src`; `pip-audit`; and a CI script that fails on any nonzero exit, detects deleted/modified tests in the diff, flags new dependencies for owner approval, and records the changed-file list. Add `coverage` or mutation testing only when the project has meaningful behavioral tests; coverage alone does not establish test strength. CI required checks should block merge.

**Load on demand:** A planning/spec template for larger features; an `antislop` UI skill only for interface work; a focused security review checklist for auth, file/network input, or secrets; a cleanup scan during periodic maintenance. Keep tool rules short and promote repeated, verified failures into the permanent list.

## Sources

- [Baltes et al., “An Endless Stream of AI Slop” (2026)](https://assets.empirical-software.engineering/pdf/ieeesw26-ai-slop.pdf)
- [Gandhi et al., “Evaluating Code Slop in Long-Horizon Coding Agents” (COLM 2026 Workshop)](https://borowiecki.dev/pdf/2612.01914)
- [GitClear AI Code Quality Research](https://gitclear-public.s3.us-west-2.amazonaws.com/GitClear-AI-Code-Quality-2025.pdf)
- [“On the Diffusion of Test Smells in LLM-Generated Unit Tests” (7 Aug 2026)](https://doi.org/10.1145/3838597)
- [Claude Code overview](https://code.claude.com/docs/en/overview?_rsc=1w3nc)
- [OpenAI Codex review rules (20 Jul 2026)](https://developers.openai.com/blog/custom-code-review-rules-for-codex)
- [OpenAI skills and prompts guidance (11 Sep 2026)](https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra)
- [antislop](https://github.com/miqdadbadjuber/anti-slop), [aislop](https://github.com/scanaislop/aislop), [desloppify](https://github.com/peteromallet/desloppify)
- [Ruff](https://github.com/astral-sh/ruff), [pytest](https://github.com/pytest-dev/pytest), [Bandit](https://github.com/PyCQA/bandit), [pip-audit](https://github.com/pypa/pip-audit)