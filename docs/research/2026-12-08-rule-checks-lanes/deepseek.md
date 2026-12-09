# Rules a non-coder can actually enforce

## Block A — Can R1–R9 be checked?

Three established patterns cover most of this: **policy-as-code** (linters and custom Semgrep rules run in CI), **quality gates** (a build fails below a threshold, as in SonarQube), and **evidence-required findings** (a review comment is only accepted if it quotes the line and shows the command that proves it; BitsAI-CR's second-stage filter raised comment precision to 75.0% this way). **Trajectory checks** inspect what the agent did, not only the final diff — the Agent-as-a-Judge work shows step-level judging can approach human evaluation [18][24][27][28].

The reviewer itself is the weak link. In a study of 31,073 CodeRabbit review/feedback pairs, developers rejected **56.3%** of comments, mostly false positives, redundancy or out-of-scope remarks [20]. On code correctness, GPT-4o approved/rejected correctly only **68.5%** of the time and could worsen up to **24.8%** of already-correct code [19]. In a planted-error benchmark, the best system found **71/100** errors, the worst **30/100**; pooling reached 93, and seven omissions were missed by everything [21]. Treat AI review as a high-recall, low-precision detector, never as the gate.

**R1 — PARTLY.** Script: `git diff --numstat`/`--shortstat`, plus a path allowlist declared in the task; fail on files outside it or a net-line budget. AI: does each hunk serve the request. Uncheckable: "small". Reword: "Change only files in Scope; ≤N changed lines (N set per repo); every hunk maps to a task requirement."

**R2 — PARTLY.** Script: parse the agent's tool-call log and require Read/Grep on the target file, its test file and one caller before the first edit; run the formatter/linter for style (`ruff format --check`, `ruff check`). Duplicate-code detection (`pylint` R0801 or jscpd) catches some non-reuse. AI: whether the right abstraction was reused. Uncheckable: "understood". Reword: "Before editing X, open X, its tests and one caller; list them."

**R3 — PARTLY.** Script: vulture (`--min-confidence 80`, exit code 3) for dead code [14]; `ruff F401/F841` for unused imports/variables; `ruff T201` for `print` [11]; a custom AST walk for function bodies containing only `pass`, `...` or `raise NotImplementedError`; `git diff` to prove replaced code was deleted. AI: whether an option is "for later" versus required. Reword into two: "no print/dead/stub code" (script) and "no new option unused by any caller or test" (reviewer).

**R4 — PARTLY.** Script: `ruff BLE001` flags `except Exception`/`BaseException` [10]; Bandit `B110` flags `try/except/pass` [13]; a custom Semgrep/AST rule flags handlers that return a constant or `None` without logging. AI: whether the fallback is genuinely silent and the log meaningful. Reword: "Every handler re-raises, or logs with `exc_info` and returns a documented error; no bare default return on exception."

**R5 — PARTLY.** Script: `ruff F821` undefined names [12]; pyright/mypy on changed files; `deptry .` for missing/unused dependencies (`DEP001`, `DEP002`) [16]; a dependency-file diff plus a PyPI existence check for each new package. Hallucinated packages are real: 5.2% for commercial models, 21.7% for open-source models [17]. AI: whether the API is used correctly and the dependency justified. Reword: "Every new import resolves; every new package exists on PyPI, is declared, and has a one-line justification."

**R6 — PARTLY, but the strongest rule.** Script: pytest; `diff-cover coverage.xml --fail-under=90` [15]; run the new tests against the parent commit in a `git worktree` and require failure (red-green check); reject new `skip`/`xfail`; AST-count assertions per test before/after; mutation testing (mutmut/PIT) on changed lines to detect assertions that cannot fail. AI: whether the assertion checks the behaviour rather than the implementation. Honest limit: coverage proves execution, not assertion; mutation testing finds weak tests but not missing ones.

**R7 — NOT CHECKABLE as written.** No script can reliably separate "why" from "what"; comment-density and token-overlap heuristics are trivial to game. An AI reviewer can judge it, but this is exactly the subjective, style-like judgment where judges are lenient and verbose-biased; no validated measurement exists (UNVERIFIED). Reword: "Delete comments that restate the next line; every workaround, magic constant or non-obvious branch has a comment naming the reason or ticket." Then check only the second half, sampled, with a quoted line as evidence.

**R8 — PARTLY.** Script: build docs with warnings as errors (Sphinx `-W` and `nitpicky`), doctests, `mkdocs build --strict`, and grep docs for symbols deleted in the diff. AI: compare a prose claim with actual behaviour. Uncheckable: which side is right. Reword: "Every symbol/command named in docs resolves; if prose conflicts with code, open an issue and follow the spec's acceptance tests."

**R9 — PARTLY.** Script: the harness parses its own transcript; the final message must cite commands that (a) appear in the log, (b) exited 0, (c) ran after the last edit; re-run them in a clean checkout and compare claimed test counts with the JUnit XML. AI: whether the output actually demonstrates the claim. Reword: "Final message contains a fenced block of exact commands and exit codes, plus a 'Not verified' list; the harness re-runs the block."

**Small judges.** Prometheus-2-7B reaches 70.8% agreement with human pairwise judgments on MT-Bench versus 79.9% for GPT-4; on HHH, 74.7% versus 91.0% [22]. Position bias across 15 judges and ~150,000 comparisons was significant and judge-dependent [23]. Use a small reviewer only for narrow, rubric-shaped questions ("does this comment quote a line that exists?"), never "is this good?".

## Block B — The UI rule

**The evidence contradicts R10 as written.** NN/g is categorical: "a text label must be present alongside an icon" and "always include a visible text label" [1]. But the platform guidelines are not: Apple says "Consider using text when a short label communicates more clearly than an icon", and explicitly says square buttons should avoid labels [3]. Material defines icon buttons as a normal component, requiring an accessibility label and a tooltip [4]. Microsoft Fluent allows icons as toolbar labels but requires "text labels with a tooltip ... and with `aria-labels`" [5]. So icon-only is legitimate; the disputed word in R10 is "enough", which no script or reviewer can operationalise.

**Accessibility.** WCAG does not require a visible label: 4.1.2 requires a programmatically determinable name, and "names may be visible or invisible" [6]. If a visible label exists, 2.5.3 requires the accessible name to contain it [7]. Icon-only controls need 3:1 non-text contrast [8], and a target of 24×24 CSS px at AA (44×44 at AAA) [2]. A tooltip alone is not an accessible name and is unavailable on touch and to many keyboard users [1][4].

**Do agents over-use text labels?** I found no study supporting that specific claim — mark it **UNVERIFIED**, and note the observed failure is closer to the opposite (emoji-as-icons, unlabeled icons). There is evidence of generic UI: 90 agent-generated sites, none fully accessible, averaging 80.4 violating elements, with labelling among the top categories [25]. The `frontend-design` skill addresses "templated defaults" and AI design tells, not labels [26]. No credible rule pack specifically targets "too many words on buttons" (UNVERIFIED).

**What checks can do.** axe-core: `button-name` (critical), `label-content-name-mismatch`, `image-alt`, `target-size` (WCAG 2.2 rule, disabled by default in 4.14) [9]. Playwright can assert the accessibility tree (`getByRole('button', {name: 'Delete'})`) and count icon-only controls. A design-system lint can restrict icons to an approved set. A vision model on screenshots can spot clutter or a missing label, but cannot verify accessible names or target size — useful only as a sampled second opinion.

**Proposed rule (3 lines):**
> Use a visible text label on buttons and menu items by default. Icon-only is allowed only for actions on the project's approved icon list, and each icon-only control needs an accessible name equal to the action, a tooltip, and a ≥24×24 px target. Never remove a label that distinguishes two actions.

**Check:** axe `button-name`, `label-content-name-mismatch`, `target-size`; a Playwright name assertion per changed control; a lint against the icon allow-list. Any new icon outside the list fails.

## Block C — Recommendation

| Rule (reworded) | Script check | Reviewer question | Cannot be verified |
|---|---|---|---|
| R1: only files in Scope, ≤N lines | `git diff --numstat` + path allowlist | Does each hunk serve a stated requirement? | "Small" in the abstract |
| R2: read X, tests, one caller first | tool-log path check + formatter | Was the right existing code reused? | Comprehension |
| R3: no dead/stub/debug code; no unused option | vulture, ruff F401/F841/T201, AST stub rule | Is this option needed now? | Intent behind a stub |
| R4: handlers re-raise or log with `exc_info` | ruff BLE001, Bandit B110, custom Semgrep | Is the fallback silent or misleading? | Whether the catch is expected |
| R5: imports resolve; packages exist and are declared | ruff F821, pyright, deptry, PyPI check | Is the dependency justified and used correctly? | "Facts" in prose |
| R6: new test fails on parent, passes now; no weakened tests | pytest, diff-cover, parent-commit run, skip/xfail and assertion diff, mutation | Does the test assert behaviour? | Missing tests for untouched code |
| R7: no restating comments; reasons for non-obvious code | none reliable | Does this comment explain a decision? | Almost everything |
| R8: doc symbols resolve; conflicts reported | Sphinx `-W --nitpicky`, doctest, link check | Does the prose match the code? | Which side is correct |
| R9: commands + exit codes + "not verified" | transcript/CI log replay, JUnit XML | Does the output prove the claim? | Unstated omissions |
| R10: label by default; icon-only only from allow-list | axe, Playwright roles, icon-list lint | Is the icon unambiguous here? | Whether the icon is understood |

**Build order (value ÷ effort):**
1. **R9 evidence gate** — cheapest, biggest trust gain for an owner who cannot read code.
2. **R6 test integrity** — diff coverage, parent-commit failure, skip/assertion diff. Catches the most dangerous failure (tests bent to pass).
3. **R4 + R5** — two config lines (ruff/Bandit) plus deptry/F821; almost free.
4. **R3** — vulture and T201; expect whitelisting work.
5. **R1** — a 20-line diff-scope script.
6. **R10** — axe plus an icon allow-list, only for UI projects.
7. **R2, R8** — log parsing and docs builds; useful but narrower.
8. **R7** — last, or drop it; replace with a sampled reviewer question and accept the noise.

Before trusting any AI verdict, calibrate the reviewer: plant 20 known defects (swallowed exception, fake package, deleted assertion, out-of-scope edit), measure its precision and recall, and re-run the set when the model changes. That is the same method as the 100-planted-error benchmark [21], applied to your own pipeline.

## Sources

1. NN/g, *Icon Usability* — https://www.nngroup.com/articles/icon-usability/ — “a text label must be present alongside an icon”.
2. W3C, *Understanding SC 2.5.8 Target Size (Minimum)* — https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum — “at least 24 by 24 CSS pixels”.
3. Apple, *Buttons* — https://developer.apple.com/design/human-interface-guidelines/buttons — “Consider using text when a short label communicates more clearly”.
4. Material 3, *Icon buttons — Accessibility* — https://m3.material.io/components/icon-buttons/accessibility — “tooltip with an accessibility label”.
5. Microsoft Fluent 2, *Toolbar* — https://fluent2.microsoft.design/components/web/react/core/toolbar/usage — “text labels with a tooltip … and with aria-labels”.
6. W3C, *Understanding SC 4.1.2* — https://www.w3.org/WAI/WCAG22/Understanding/name-role-value — “Names may be visible or invisible.”
7. W3C, *Understanding SC 2.5.3* — https://www.w3.org/WAI/WCAG22/Understanding/label-in-name — “where a visible text label does not exist … does not apply”.
8. W3C, *Understanding SC 1.4.11* — https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast — “contrast ratio of at least 3:1”.
9. Deque, *axe-core rule descriptions* — https://github.com/dequelabs/axe-core/blob/develop/doc/rule-descriptions.md — “Ensure buttons have discernible text”.
10. Ruff, *blind-except (BLE001)* — https://docs.astral.sh/ruff/rules/blind-except/ — “catches all exceptions”.
11. Ruff, *print (T201)* — https://docs.astral.sh/ruff/rules/print/ — “print statements used for debugging should be omitted”.
12. Ruff, *undefined-name (F821)* — https://docs.astral.sh/ruff/rules/undefined-name/ — “likely to raise NameError”.
13. Bandit, *B110 try_except_pass* — https://bandit.readthedocs.io/en/latest/plugins/b110_try_except_pass.html — “catch an exception and silently ignore it”.
14. Vulture — https://github.com/jendrikseipp/vulture — “likely to miss some dead code”.
15. diff-cover — https://github.com/Bachmann1234/diff_cover — “--fail-under=80”.
16. deptry — https://github.com/fpgmaas/deptry — “unused or missing dependencies”.
17. Spracklen et al., *Package Hallucinations* — https://arxiv.org/abs/2406.10279 — “5.2% for commercial models and 21.7% for open-source”.
18. Sun et al., *BitsAI-CR* — https://arxiv.org/abs/2501.15134 — “75.0% precision”.
19. Cihan et al., *Evaluating LLMs for Code Review* — https://arxiv.org/html/2505.20206v1 — “68.50%”, “24.80%”.
20. Lin et al., *Is Agentic Code Review Helpful?* — https://arxiv.org/abs/2607.03316 — “56.3% were rejected”.
21. Litvak, *100 Planted Errors* — https://arxiv.org/abs/2611.12820 — “best single system caught 71”.
22. Kim et al., *Prometheus 2* — https://arxiv.org/html/2405.01535v2 — “70.78”, “79.90”.
23. Shi et al., *Judging the Judges* — https://aclanthology.org/2025.ijcnlp-long.18/ — “position bias is not due to random chance”.
24. Zhuge et al., *Agent-as-a-Judge* — https://arxiv.org/abs/2410.10934 — “as reliable as our human evaluation baseline”.
25. Huq et al., *Can Vibe Coding Produce Accessible Websites* — https://arxiv.org/abs/2611.29822 — “average of 80.43 violated interface elements”.
26. Anthropic, *frontend-design skill* — https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md — “commonest tells of a generated page”.
27. Semgrep, *Write rules* — https://semgrep.dev/docs/writing-rules/overview — “Automate code review comments.”
28. SonarQube, *Managing quality gates* — https://docs.sonarsource.com/sonarqube-server/quality-standards-administration/managing-quality-gates.md — “quality gates”.