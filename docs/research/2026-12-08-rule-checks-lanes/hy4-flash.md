# Can these rules be checked? (December 2026)

**Bottom line:** six of R1–R9 are PARTLY scriptable; R7 and R8 are NOT CHECKABLE as written. R10 is contradicted by the strongest usability source found and must be rewritten.

## Block A — checkability of R1–R9

| Rule | Deterministic script (needs) | AI reviewer; known reliability | Not checkable; reword | Verdict |
|---|---|---|---|---|
| R1 Scope | `git diff --stat`, `git diff --name-only`, `--numstat`; parse agent tool log for writes outside an allow-list. Needs a machine-readable task spec and an agreed line/file budget. | "Is this in scope?" Modern ACR tools on full PRs have "high false positive rates" and best F1 ≈19.4% [SWR-Bench]. | "Small" relative to a task has no ground truth. Reword: *no file outside the task's listed paths; ≤N changed lines without recorded owner approval.* | PARTLY |
| R2 Read first, reuse style | Tool-log check: at least one read of each touched module's test file before first edit; `ruff format --check`, `pytest`. Needs ordered tool log. | Reuse/style is judgment; reviewers miss non-local duplicates because large diffs degrade review (F1 0.657→0.043 above/below ~50 lines [2606.15689]). | "Read" cannot be verified from a log (a read ≠ understanding). Reword as observable trace + formatter/lint pass. | PARTLY |
| R3 No placeholders/dead code | Ruff **F401** unused import, **F841** unused variable, **S110** `try-except-pass`, **S112** `try-except-continue` [Ruff]; AST call-site count for new helpers; grep `TODO|FIXME|print(`. Needs a baseline/exclusion list. | "For later" intent is not observable. | No script proves intent. Split: mechanical *unused symbol / no debug output in diff*; human approves optional helpers. | PARTLY |
| R4 No hidden errors | Ruff S110/S112; Semgrep custom rules using `patterns`, `pattern`, `pattern-not` [Semgrep syntax]; CI must fail on any added `except` without `raise`/`logging`. | Whether a fallback is justified needs context; small judges are weakest on non-obvious defects (performance-bug recall ≈0 [2606.15689]). | "Silent" and "never" are open-ended. Reword: *every new except handler re-raises or logs the exception; no default-return on failure without a logged reason.* | PARTLY |
| R5 No invented APIs/facts | Diff `pyproject.toml`/`requirements*.txt`; `deptry .` reports **DEP001** missing, **DEP002** unused [deptry]; AST/import check that referenced symbols exist. | "Say why before adding" is a prose requirement a small judge can verify only as *presence* of a rationale, not its truth. | Existence of an unseen library is unverifiable offline. Reword: *new dependency requires a rationale string in the PR plus dependency-file diff.* | PARTLY |
| R6 Test by result | `pytest`; `coverage report --fail-under=N` exits 2 on failure [coverage.py]; `mutmut run` kills mutants (mutation score) [mutmut]; run new test files against the pre-change tree to require failure on old code. | Whether an assertion targets the *changed behaviour* needs judgment. | "Never weaken" is intent; detect mechanically via test-diff/assertion-count/`xfail` diff, not semantically. | PARTLY |
| R7 Why, not what comments | Regex for `TODO`, commented-out code; comment-density ratchet. Nothing checks *why*. | No reliable measurement found; LLM judgment of comment quality is UNVERIFIED here. | Semantics not checkable. Drop clause or reword: *no new comment shorter than N words that merely repeats an identifier; rationale goes in the report.* | NOT CHECKABLE |
| R8 Notes contradict code | No script can detect semantic contradiction. | Could ask reviewer to compare, but no reliability measurement found. UNVERIFIED. | Trusting code vs spec is a policy decision. Reword to observable act: *record every notes/code conflict in the report and implement the spec.* | NOT CHECKABLE (core) |
| R9 Evidence-backed "done" | Parse CI log; require stored command output + exit code artifact; fail if claimed commands absent. | Completeness of "all checks" needs reviewer/human. | Negative claims ("nothing else broke") cannot be proven. Reword with a fixed checklist and artifact paths. | PARTLY |

**Reviewer concepts and testing.** Rubric/checklist judging is standard: a Microsoft study reports "rubric content moves the pass rate of correct outputs from 2% to 100%" [MSR], and an exam study finds "answer identity explains 95.6 % of score variance" versus 0.2% for judge identity [2608.17938] — i.e. small judges can work when the rubric is explicit; removing the answer key dropped ICC 0.888→0.628. Evidence-required findings are modelled by SWR-Bench's ground-truth "hit" matching (human–LLM agreement 89.2–94.9%). Testing the reviewer itself uses planted flaws [MSR], mutation-injected bugs plus real PRs, and precision/recall [2606.15689]: the best model's F1 was 0.066 on real PRs vs 0.847 on synthetic ones — a 92% gap. Small judges can be good: Haiku 4.5 beat Sonnet 4.6 (F1 0.365 vs 0.343) at 3.2× lower cost; but a NeurIPS audit warns "a judge can have higher agreement without better discrimination" [NeurIPS 2026]. Treat the reviewer as a calibrated classifier, not an authority.

**Established infrastructure:** policy-as-code with Conftest/Rego (`conftest test`, `conftest verify` for policy unit tests) [conftest]; quality gates on *new code* (SonarQube: ≥80% coverage, ≤3% duplication, can block merge/CI) [SonarQube]. Ratchet = conditions evaluated only on changed code plus `--fail-under`. "Trajectory checks" via tool-log parsing is a sensible local technique but I found no standard named framework — UNVERIFIED.

## Block B — the UI rule

**Evidence against R10.** NNGroup states "a text label must be present alongside an icon" and labels should be visible without hover [Icon Usability]; its search study found the magnifying glass recognised but "The magnifying glass alone makes it much harder to locate the search" [Magnifying Glass]. Apple HIG says "Consider using text when a short label communicates more clearly than an icon", while separately advising *against* labels for macOS square/help buttons where context makes them clear [Buttons]. Fluent permits text-only, text+icon, or icon-only tabs but requires "an aria-label ... Always include a tooltip" [Fluent Tablist]; Fluent Nav "doesn't support an icon-only layout" [search snippet — not opened, UNVERIFIED]. Material's icon-button accessibility page loaded but rendered no text, so I make no claim from it. **Verdict: R10 as written is false as a universal rule**; icon-only is acceptable for familiar, dense, mobile/space-constrained controls, not by default.

**Accessibility of icon-only controls.** WCAG 4.1.2 requires "the name and role can be programmatically determined" [WAI]; 2.5.3 requires visible label text to be in the accessible name when a visible label exists [WAI]; 2.5.8 requires targets "at least 24 by 24 CSS pixels" with a spacing exception [WAI]. Apple recommends a 44×44pt hit region. Tooltip alone does not give a reliable accessible name; use a native button plus `aria-label`/visually hidden text, keep decorative icons out of the name, and provide a tooltip for sighted users.

**AI UI slop.** No controlled measurement that agents *over-use text labels* was found — UNVERIFIED. What exists: [LLM UI Smells](https://gist.github.com/birep/bb865b2799d3f86d55fde62d7911afbb) (eight smells; use as an audit before shipping), [yogthos/llm-ui-smells-skill](https://github.com/yogthos/llm-ui-smells-skill) (trigger: building/restyling/reviewing a screen), [unslop-anything](https://github.com/Pacheche/unslop-anything) (trigger `/unslop-anything`; `slop_scan.py`, ~95 rules; "Zero hits does not mean zero slop"), [broom-design](https://github.com/boburxd/broom-design) (`/broom audit`, `--changed`). These are rule packs, not validated studies. WebCraftBench scores generated apps on aesthetics/usability/alignment with 85.3% agreement with human preferences [arXiv:2609.15387].

**Checking.** axe-core runs in-browser, "only checks rendered content" [Deque]: catches missing accessible names/target issues, not "word where icon suffices". Playwright `toMatchAriaSnapshot()` compares a YAML accessibility tree (roles/names) [Playwright] — excellent for *name presence*, blind to visual redundancy. Source linters/allow-lists find banned fonts/colours/emoji and long button labels deterministically; vision-model screenshot review and human usability testing judge fit but have no measured reliability here.

**Final UI rule (3 lines):**
> **R10′** Use the project's design-system control for the action; choose icon-only only for a familiar glyph in a dense/toolbar context, with an accessible name and tooltip. Otherwise use visible text or icon+text. Never add a label that merely repeats the icon.
> **Check:** Playwright aria snapshot asserts role + accessible name; axe-core (`wcag22aa`) and a 24px target check pass; a design-system allow-list rejects off-system icons; a vision/human review is required to approve icon-only choices.

## Block C — recommendation

| Rule (reworded) | Script check | Reviewer question | Cannot be verified |
|---|---|---|---|
| R1′ listed paths, ≤N lines | `git diff --stat`; tool-log writes | Is every change in scope? | Intent/absolute size |
| R2′ read trace + formatter/lint | log order; `ruff format --check` | Was existing code reused? | Understanding |
| R3′ no new unused/debug symbols | Ruff F401/F841/S110/S112; call-site AST | Is a helper premature? | "For later" motive |
| R4′ log-or-raise on new handlers | Ruff/Semgrep rules | Is fallback justified? | "Silent" |
| R5′ rationale + declared deps | dependency diff; `deptry`; import AST | Is the reason true? | Unseen APIs |
| R6′ tests pass, fail on old code, coverage floor | pytest, `coverage --fail-under`, mutmut | Does test match behaviour? | Test weakened semantically |
| R7 drop / mechanical comment rule | comment regex | (none) | Why vs what |
| R8′ record conflicts, implement spec | presence of conflict note | Does note match code? | Contradiction itself |
| R9′ fixed checklist + artifacts | CI log/output parsing | Are claims complete? | Unchecked unknowns |
| R10′ design-system label policy | aria snapshot, axe-core, allow-list | Is icon-only appropriate? | Visual suitability |

**Build order (value/effort):** (1) evidence artifacts + CI gate for R9/R6 (pytest/coverage output); (2) Ruff R3/R4 and deptry R5 in pre-commit; (3) diff-size/tool-log checks for R1/R2; (4) UI aria/axe gate for R10′; (5) mutation testing and a planted-defect evaluation harness for the reviewer itself — last, because it is expensive and only worth calibrating once the deterministic gates are stable.

## Sources

- [SWR-Bench / Benchmarking LLM-based Code Review](https://arxiv.org/html/2509.01494v1)
- [Bigger Isn't Always Better](https://arxiv.org/html/2606.15689)
- [Rubrics Carry the Standard — Microsoft Research](https://www.microsoft.com/en-us/research/publication/rubrics-carry-the-standard-shapley-attribution-for-checklist-based-llm-judges)
- [Grading Needs a Rubric, Not Intelligence](https://arxiv.org/html/2608.17938)
- [Can We Trust Small Language Models as Judges? NeurIPS 2026](https://neurips.cc/virtual/2026/161275)
- [Conftest docs](https://www.conftest.dev/)
- [SonarQube quality gates](https://docs.sonarsource.com/sonarqube-server/quality-standards-administration/managing-quality-gates/introduction-to-quality-gates.md)
- [coverage.py reporting](https://coverage.readthedocs.io/en/latest/commands/cmd_reporting.html)
- [Ruff S110](https://docs.astral.sh/ruff/rules/try-except-pass/), [S112](https://docs.astral.sh/ruff/rules/try-except-continue/), [F401](https://docs.astral.sh/ruff/rules/unused-import/), [F841](https://docs.astral.sh/ruff/rules/unused-variable/)
- [Semgrep rule syntax](https://semgrep.dev/docs/writing-rules/rule-syntax/)
- [deptry](https://deptry.com/), [mutmut](https://mutmut.readthedocs.io/en/latest/)
- [NN/G Icon Usability](https://nngroup.com/articles/icon-usability), [Magnifying Glass](https://nngroup.com/articles/magnifying-glass-icon/)
- [Apple HIG Buttons](https://developer.apple.com/design/human-interface-guidelines/buttons.md)
- [Fluent Tablist](https://fluent2.microsoft.design/components/web/react/core/tablist/usage)
- [WCAG 4.1.2](https://www.w3.org/WAI/WCAG22/Understanding/name-role-value.html), [2.5.3](https://www.w3.org/WAI/WCAG22/Understanding/label-in-name.html), [2.5.8](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html)
- [axe-core API](https://www.deque.com/axe/core-documentation/api-documentation/), [Playwright aria snapshots](https://playwright.dev/docs/aria-snapshots)
- [WebCraftBench](https://arxiv.org/abs/2609.15387), [LLM UI Smells](https://gist.github.com/birep/bb865b2799d3f86d55fde62d7911afbb), [unslop-anything](https://github.com/Pacheche/unslop-anything), [broom-design](https://github.com/boburxd/broom-design), [llm-ui-smells-skill](https://github.com/yogthos/llm-ui-smells-skill)