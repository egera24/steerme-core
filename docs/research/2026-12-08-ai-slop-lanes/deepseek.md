# AI slop in agent-built software: definitions, countermeasures, evidence

## 1. Definition

The most useful working definition is economic, not genetic: slop is output that *looks* finished but transfers verification cost to someone else. SpecStory: "AI-generated code that reads as finished but is bloated, duplicated, or poorly tested because nobody checked it closely" — and explicitly, "Being AI-generated does not make code slop" [1]. scanaislop sharpens it to value: code that "adds review or maintenance cost without adding enough value" [2]. TRIM narrows further to *CodeSlop*: "residual and functionally unnecessary edits" left by the agent's own search — a clean, well-named line can be slop if removing it changes nothing the tests observe [3]. That last definition is the only one with a formal test (behaviour-preserving minimal patch).

| Surface | Concrete, checkable symptoms |
|---|---|
| **Code** | Near-duplicate helpers; unused functions and speculative abstraction; comments narrating the next line; swallowed exceptions / silent fallbacks; type escapes (`as any`, `# type: ignore`); invented APIs or parameters; god files and long functions; happy-path-only branches [2][4] |
| **Tests** | Written from the same prompt as the code; assert that code runs, not what it returns; mock the thing under test; no error/edge cases; "runnable but … lack strong assertions" [21]; a passing suite giving "a false sense of security" [22] |
| **Docs** | Docstrings restating the signature; generated READMEs with unverifiable claims; prose tells (hedging, staged reveals, unsourced claims) — targeted by linters [30], but **no study I found measures doc slop specifically: UNVERIFIED** |
| **Commit / PR text** | Bloated descriptions: AI PR bodies averaged 4,102 characters vs 1,408 for humans [6]. LLVM now requires "Pull request descriptions must be fully human-written" [7]. Commit-message slop is anecdotal — **UNVERIFIED** |
| **UI** | Unchosen defaults: gradient buttons, glassmorphism, emoji-as-icons, three identical cards, only the success state. Measured across 509 sites: default typeface on 57%, "AI purple" on only 9% — the tells move [32] |

**Where definitions disagree.** (a) *Provenance vs quality*: the Linux Foundation counts "low-quality AI-generated contributions" and estimates they are 25% of incoming PRs (31% on large projects) [5]; Stenberg rejects the label for curl's AI-assisted reports because "the reports are typically accurate and correct, even if much too wordy" [9]. (b) *Code vs waste*: some treat slop as a patch property [3], others as tokens and review hours that produce no delivered value [4-ish framing in 5]. (c) *Severity*: maintainers' countermeasures are mostly social — close PR (48.4%), ban user (20.8%), disallow agents (13.8%) — not technical [8]. Notably, oxc's policy: "Low-quality or unreviewed AI content will be closed immediately" [8]. So "slop" is sometimes a quality claim and sometimes a border-control policy.

## 2. At which moments teams act

| Moment | Mechanism actually used | Honest limit |
|---|---|---|
| Briefing | Short `AGENTS.md`/`CLAUDE.md`: commands, traps, conventions | Context files did **not** raise task success and cost "over 20%" more inference [10]. Use them for what the agent cannot infer |
| Planning | Spec-driven workflows (spec → plan → tasks), brainstorming/plan skills | Process evidence is mostly practitioner, not controlled — **UNVERIFIED** |
| Coding | Always-on rules + on-demand skills; `PostToolUse` hooks for format/lint | Hooks give "deterministic control: certain actions always happen rather than relying on the LLM" [26] |
| Testing | TDD skill (fail-first), mutation testing on the diff | Coverage is a weak proxy; mutation is the better oracle [21][22] |
| Self-review | `/deslop`-style diff cleanup; trajectory/patch minimisation | Self-gating is the weakest gate: a self-scoring filter showed "acceptance scores rise while benchmark correctness falls" [16] (contested in part [44]) |
| Independent review | Second-vendor agent + fixed checklist; subagent with fresh context | Best review agent caught 71.9% of human-found bugs; humans ~50%; together 82.1% [17]. Another benchmark's best was 44.2% [18] |
| PR | Diff-size limits, PR template, human-written description rule | Human approval rates drift up 30.1%→36.8% while comments fall 22% [15] |
| CI | Linters, type checks, dead-code, duplication, security, dependency audit as blocking gates | A planted-bug study found all linters together caught 11% of bugs [42] |
| Periodic cleanup | Deslop passes, duplication/complexity trend reports | Slop regrows: erosion rose in 77% of trajectories even with quality prompts [4] |

## 3. Real artefacts

| Name | URL | What it does | When it runs | Adoption (seen 2026-12-08) |
|---|---|---|---|---|
| **Sentry skills** (`deslop`, `code-review`, `find-bugs`) | github.com/getsentry/skills | Removes AI residue from a branch diff; review checklists | On demand / plugin | 1.2k★, Apache-2.0 [27] |
| **Superpowers** | github.com/obra/superpowers | Skills methodology: brainstorm → plan → TDD → subagent review; "Mandatory workflows, not suggestions" | Auto-triggered per session | 335k★, 29.9k forks [28] |
| **GitHub Spec Kit** | github.com/github/spec-kit | `/speckit-specify → plan → tasks → implement → converge`; a spec carried through implementation | Always-on process | ~154k★ [29] |
| **SlopCodeBench** | github.com/SprocketLab/slop-code-bench | Measures verbosity + structural erosion over iterative checkpoints | Evaluation / periodic | ~324★ (2026-11-22) [4] |
| **stopslop** | github.com/mgiovani/stopslop | 57 deterministic rules over code, prose, CSS, image metadata; tiered CI failure | CI gate | 5★ — real but tiny [30] |
| **anti-slop plugin** | github.com/paslavskyi/anti-slop | `deslop` + `domain-review` skills with a `Stop`-hook nudge after ≥30 changed lines | Hook + on demand | 1★ [31] |
| **Claude Code hooks/skills** | code.claude.com/docs | Deterministic shell gates; skills whose body "loads only when it's used" | Always (hooks) / on demand (skills) | Official docs [25][26] |

Adoption signal is lopsided: the durable adoption is in *general* tools and large skill packs, while purpose-built "slop linters" are numerous and mostly single-digit stars. Star counts measure attention, not efficacy.

## 4. Evidence: measured vs opinion

**Measured, reasonably strong**
- SlopCodeBench (36 problems, 196 checkpoints, 15 agents): agent code is "2.3x more verbose and 2.0x more eroded" than 473 Python repos; erosion rose in 77% of trajectories, verbosity in 75.5%; explicit quality guidance cut initial slop by up to a third but did **not** slow degradation, at +12.1% cost and −2.3pp correctness [4].
- TRIM: 17.9%–32.9% of agent patch content is removable with negligible correctness loss, validated by re-running tests [3].
- GitClear (623M changes): block duplication +81% (2023→2026), refactoring moves −70% [20].
- Veracode (80 tasks, 100+ models): "45% of code samples failed security tests"; no improvement with model size or recency [19].
- Test quality: LLM tests are often executable but shallow [21]; expert-scenario auditing finds suites "incorrect, overspecified, or incomplete" [22].
- Instruction files: no general success gain, +20% cost [10]; adherence is bimodal — instructions followed consistently or never [11]; conditional phrasing is followed less often [12]; stale files are followed over the code in 90.1% of choices [13]; 16.1% of multi-format section pairs diverge [14].
- Human gate decay: approval 30.1%→36.8%, inline comments −22%, latency +3.5× [15].
- Instruction-list length: 2025 frontier models hit 68% accuracy at 500 simultaneous instructions [23]; a 2026 replication puts the new ceiling near ~2,000 [24]. So 12 lines is not a model-capacity limit — it is an attention and verification limit.

**Opinion or unverified**
- That any particular rules list improves outcomes: no controlled trial found — **UNVERIFIED**.
- "Slop scores" from third-party linters: rules are hand-built, not validated against bug rates — **UNVERIFIED**.
- Whether AI-written docs hurt comprehension — **UNVERIFIED**.
- The strongest self-review claim is itself disputed: a published review notes the rubber-stamp numbers are not all in the tables [44]. Treat "AI cannot review itself" as plausible, not settled.

## 5. Recommendation: small Python project, agent writes, other-vendor agent reviews, non-coding owner

**(a) Always-on rules — 12 lines, prescriptive, no conditionals** (put in `AGENTS.md`; symlink `CLAUDE.md`)

```
1. Smallest diff that passes tests. Grep for an existing helper before adding one.
2. No new dependency without asking. Verify it exists on PyPI and pin it.
3. Every new function needs a test that fails without the change.
4. Never swallow errors: no bare except, no silent fallback, no default that hides failure.
5. No `# type: ignore` or `Any` without a one-line reason on the same line.
6. Edit existing modules. Create no new file unless the task names it.
7. Docstrings state inputs, outputs and failure modes. No comment that narrates code.
8. Before saying done, run: ruff check, mypy, pytest. Paste the output.
9. If documentation and code disagree, follow the code and report the conflict.
10. List every assumption and everything you did not do, in the final message.
11. PR text: what changed, why, how verified, max 200 words, no emojis.
12. Never claim "done" without a command whose output proves it.
```

Line 9 is the highest-value sentence in the list: it moved code-following from 4.2% to 91.4% and test pass rate from 89.4% to 100% [13].

**(b) Reviewer checklist** (give verbatim to the other-vendor agent; require file:line and a verdict per item)

1. Scope: does the diff do only what the task asked? List unrelated changes.
2. Duplication: does an equivalent function already exist? Name it.
3. Error paths: every `except`, fallback and default — does failure become visible?
4. Tests: for each new test, would it fail if the production change were reverted?
5. Invented APIs: check every new call/argument against the installed version.
6. Size: functions >50 lines or files grown >300 lines — flag.
7. Security: untrusted input reaching SQL/shell/templates; secrets in code or logs.
8. Claims: does the PR text match the diff? Quote any mismatch.
Output `PASS / FAIL / BLOCK` per item, "unknown" rather than a guess, and no style nits.

**(c) Deterministic checks a script can run** (blocking, in this order)

```bash
ruff format --check . && ruff check .        # style + bugbear rules
mypy --strict src/                            # type escapes surface here
vulture src/ --min-confidence 80              # dead code
radon cc src/ -n C -s                         # complexity ≥ C fails
jscpd --threshold 3 --min-lines 10 src/       # duplication
pytest -q --cov=src --cov-report=xml
diff-cover coverage.xml --fail-under=90       # only new lines must be covered
mutmut run --paths-to-mutate $(git diff --name-only origin/main | grep '\.py$')
bandit -r src/ -ll                            # security
pip-audit                                     # known-vulnerable deps
git diff --shortstat origin/main              # fail if > 400 changed lines
```

Tool reality: ruff (52k★) [33], vulture (5k★) [34], radon (2k★) [35], mutmut (1.6k★) [36], jscpd (6.7k★) [37], bandit (8.4k★) [38], pip-audit (1.4k★) [39], mypy (21k★) [40], diff-cover (856★) [41]. Wire the *hook* to run format+ruff+mypy after each edit, and the CI job to run the rest — hooks do not depend on the model choosing to comply [26].

**(d) Load only on demand**

- `/deslop`-style diff cleanup before opening a PR (Sentry's skill is 23 lines) [27].
- Full mutation run and an erosion/verbosity report monthly, not per commit.
- Spec Kit `specify → plan → tasks` for any feature touching more than one module [29].
- Prose/doc linter (stopslop) on README and docs [30].
- A security-review skill when auth, payments or file uploads change.

The through-line: rules shape the first draft, the reviewer catches intent errors, and only deterministic gates actually bind. Given 71.9% best-agent recall and measurable human habituation [15][17], the owner should require *evidence artifacts* — command output, failing-then-passing test, coverage on new lines — rather than reading code.

## Sources

1. SpecStory, "What is AI slop in code?", 2026-09-28 — https://specstory.com/learning/verification/ai-slop
2. scanaislop, "What Is AI Slop?", 2026-04-08 — https://scanaislop.com/blog/what-is-ai-slop/
3. Mathai et al., "TRIM: Reducing AI-Generated CodeSlop", arXiv 2607.18161, 2026-07-20 — https://arxiv.org/abs/2607.18161
4. Orlanski et al., "SlopCodeBench", arXiv 2603.24755, 2026 — https://arxiv.org/abs/2603.24755
5. Linux Foundation, "25% of Incoming Pull Requests are Considered AI Slop", 2026-10-20 — https://www.linuxfoundation.org/press/new-lf-research-survey-shows-generative-ai-cuts-open-source-coding-time-in-half-but-25-of-incoming-pull-requests-are-considered-ai-slop
6. "Do AI-Generated Pull Requests Get Rejected More?", MSR 2026, 2026-07-31 — https://dl.acm.org/doi/full/10.1145/3793302.3793568
7. LLVM, "AI Tool Use Policy", 2026-12-06 — https://www.llvm.org/docs/AIToolPolicy.html
8. "The Landscape of AI Policies in Popular Open Source Projects", arXiv 2609.07542, 2026-09-07 — https://arxiv.org/abs/2609.07542
9. D. Stenberg, "'ignore the slop'", 2026-10-22 — https://daniel.haxx.se/blog/2026/10/22/ignore-the-slop
10. Gloaguen et al., "Evaluating AGENTS.md", arXiv 2602.11988, rev. 2026-09-29 — https://arxiv.org/abs/2602.11988
11. Voria et al., "Do They Do as They Are Told?", arXiv 2611.13709, 2026-11-10 — https://arxiv.org/abs/2611.13709
12. Tsuchida et al., "Do Coding Agents Follow AGENTS.md?", arXiv 2611.04367, 2026-11-03 — https://arxiv.org/abs/2611.04367
13. Xu & Wu, "Stale Instruction Files Override the Code", arXiv 2610.30571, 2026-10-22 — https://arxiv.org/abs/2610.30571
14. Shanto et al., "Evidence-Based Template for Agent Instruction Files", arXiv 2611.02383, 2026-11-07 — https://arxiv.org/abs/2611.02383
15. Yu et al., "Habituation at the Gate", arXiv 2606.22721, 2026-06-21 — https://arxiv.org/abs/2606.22721
16. Song et al., "When AI Reviews Its Own Code", arXiv 2606.28438, v2 2026-10-12 — https://arxiv.org/abs/2606.28438
17. "CRBugBench", arXiv 2610.13668, 2026-10 — https://arxiv.org/abs/2610.13668
18. Kodus CodeReviewBench, "The best AI code reviewer finds fewer than half the bugs", 2026-08-21 — https://www.codereviewbench.com/blog/ai-code-review-recall-2026
19. Veracode, "2025 GenAI Code Security Report", 2025-07-30 — https://www.veracode.com/genai-code-security-report
20. GitClear, "The Maintainability Gap", 2026 — https://www.gitclear.com/the_ai_code_quality_maintainability_gap
21. Arefin & Zaman, "VibeCheck", arXiv 2609.05978, 2026-08-23 — https://arxiv.org/abs/2609.05978
22. "Correct According to Whom?", ASE 2026, 2026-10-07 — https://dl.acm.org/doi/10.1145/3832783.3844564
23. Jaroslawicz et al., "How Many Instructions Can LLMs Follow at Once?", arXiv 2507.11538, 2025-07-15 — https://arxiv.org/abs/2507.11538
24. Arize AI, "Models got an order of magnitude better at following instructions", 2026-05-12 — https://arize.com/blog/llm-instruction-following-benchmark-2026/
25. Claude Code docs, "Extend Claude with skills" — https://code.claude.com/docs/en/skills
26. Claude Code docs, "Automate actions with hooks" — https://code.claude.com/docs/en/hooks-guide
27. Sentry, `getsentry/skills` — https://github.com/getsentry/skills
28. `obra/superpowers` — https://github.com/obra/superpowers
29. GitHub, `spec-kit` — https://github.com/github/spec-kit
30. `mgiovani/stopslop` — https://github.com/mgiovani/stopslop
31. `paslavskyi/anti-slop` — https://github.com/paslavskyi/anti-slop
32. Anti Web Slop, "What Gives Away an AI-Made Website", 2026-10-29 — https://antiwebslop.com/en/guides/what-gives-away-ai-generated-websites
33. `astral-sh/ruff` — https://github.com/astral-sh/ruff
34. `jendrikseipp/vulture` — https://github.com/jendrikseipp/vulture
35. `rubik/radon` — https://github.com/rubik/radon
36. `boxed/mutmut` — https://github.com/boxed/mutmut
37. `kucherenko/jscpd` — https://github.com/kucherenko/jscpd
38. `PyCQA/bandit` — https://github.com/PyCQA/bandit
39. `pypa/pip-audit` — https://github.com/pypa/pip-audit
40. `python/mypy` — https://github.com/python/mypy
41. `Bachmann1234/diff_cover` — https://github.com/Bachmann1234/diff_cover
42. EvalEng, "AI Writes the Code. Who Reviews It?", 2026-10-29 — https://evaleng.com/blog/where-human-review-still-pays-off
44. CounterResearch, review of arXiv 2606.28438, 2026-10-18 — https://counterresearch.org/reviews/song-2026-recursive-code/