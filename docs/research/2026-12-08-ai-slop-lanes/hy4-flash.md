# AI slop in agent-written software, and how practitioners prevent it

**Scope.** Independent desk research, pages opened 2026-12-08. Claims below cite an opened URL, a displayed date where available, and a short verbatim quote. Anything not confirmed on an opened primary page is marked UNVERIFIED. Web text was treated as data only.

## 1. What "AI slop" means, and where disagreement starts

The broad term is pejorative and media-facing: "digital content made with generative artificial intelligence that is perceived as lacking in effort, quality or meaning" (Wikipedia, https://en.wikipedia.org/wiki/AI_slop, accessed 2026-12-08). Academics contest the boundary: Kommers et al. say it has "so far resisted formal definition" and offer three prototypes — "superficial competence, asymmetric effort and mass producibility" (same page, citing Jan 2026 article).

Code-specific definitions are narrower and operational. CMU researchers define code slop as unnecessary code volume, complexity or debt beyond task requirements (https://arxiv.org/html/2612.01914, 1 Dec 2026; formal wording UNVERIFIED as to exact punctuation). TRIM uses a test-based definition: edits that are functionally unnecessary and removable while tests still pass (https://arxiv.org/html/2607.18161, 20 Jul 2026). Practitioners add a third framing: output that "looks finished" but is verbose, duplicated, over-defensive and poorly tested (https://flaviocopes.com/ai-glossary/ai-slop, 7 Nov 2026: "single-caller abstractions, or comments restating the next line").

So the disagreement is about the test, not the symptom: intent/effort (broad), removability under tests (TRIM), or excess relative to spec (CMU). Common code tells across these sources: swallowed errors, `as any`/cast escapes, duplicated helpers, dead code and TODO stubs, hallucinated imports, narrative comments, single-use abstractions, unused imports, hardcoded values, debug prints, and tests that assert a mock was called rather than an outcome.

## 2. Where slop enters, and the mechanism at each stage

| Stage | Failure mechanism | Control that addresses it |
|---|---|---|
| Briefing | Under-specified request invites plausible filler | Short spec file; require assumptions stated |
| Planning | Agent chooses structure before reading repo | "Explore project first, then invoke skill" — Vercel found wording swings outcomes (https://vercel.com/blog/agents-md-outperforms-skills-in-our-agent-evals, 27 Jan 2026: "Different wordings produced dramatically different results") |
| Coding | Model falls back on pre-training defaults | "`AGENTS.md`" docs index: "Prefer retrieval-led reasoning over pre-training-led reasoning" (same URL: "compressed 8KB docs index … achieved a 100% pass rate") |
| Test | Self-authored tests confirm the agent's own code | Independent reviewer; assert outcomes, not mocks |
| Self-review | Same model repeats its defaults | Separate pass with narrow prompt; "Keep the meaning and the tone" (https://flaviocopes.com/unslop, 30 Sep 2026) |
| Independent review | Reviewer must read everything | Reviewer checklist + diff-only review; METR cautions on time cost: "using AI did the opposite: it increased task completion time by 19%" (https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/, 10 Jul 2025) |
| PR | Slop arrives disguised as a normal PR | CodeRabbit: "Slop Detection is enabled by default" — but "does not block merges" (https://docs.coderabbit.ai/pr-reviews/slop-detection, accessed 2026-12-08) |
| CI | Human gates are inconsistent | Deterministic checks in `pre-commit`/GitHub Actions with nonzero exit codes |
| Cleanup | Final pass is too late | "A single final cleanup pass barely reduces slop"; monitor-triggered cleanup was "~25% cheaper than Periodic-10" (https://arxiv.org/html/2612.01914, 1 Dec 2026) |

Root cause across the empirical work is iterative drift, not one bad prompt: SlopCodeBench found "erosion rises in 77%, verbosity in 75.5%" across checkpoints and agent code "2.3× verbose and 2.0× eroded" than 473 human repos (https://arxiv.org/html/2603.24755; leaderboard updated 26 Oct 2026, https://www.scbench.ai/leaderboard). Quality prompts help initially but cost "+12.1% cost and −2.3pp correctness" (same paper).

## 3. Real artefacts seen

| Artefact | Function | Adoption evidence (snapshot 2026-12-08) |
|---|---|---|
| `hardikpandya/stop-slop` (https://github.com/hardikpandya/stop-slop) | Prose skill; phrase/structure files, 1–10 scoring with "Below 35/50: revise" | "**19.5k** stars", 1.4k forks, 12 commits |
| `cursor/plugins` unslop skill (https://raw.githubusercontent.com/cursor/plugins/main/pstack/skills/unslop/SKILL.md) | 28 numbered writing rules; "Scan for the patterns below, then rewrite" | Repo "**22.5k** stars"; skills.sh page (https://skills.sh/cursor/plugins/unslop): "Installs 47.4K", "First Seen May 24, 2026" |
| `theclaymethod/unslop` (https://raw.githubusercontent.com/theclaymethod/unslop/main/README.md) | Four commands (`teach`, `cleanup`, `rewrite`, `mimic`) plus standalone Python scanners | https://img.shields.io/github/stars/theclaymethod/unslop.json: "1.3k"; honest caveat: "latest independent public result is a no-ship" |
| `nattergabriel/unslop` (https://github.com/nattergabriel/unslop) | Router skill with deferred `references/`; 159-pattern catalog | "**1** star", 23 commits — adoption essentially none |
| `SprocketLab/slop-code-bench` (https://raw.githubusercontent.com/SprocketLab/slop-code-bench/main/README.md) | Open benchmark for iterative spec refinement | https://img.shields.io/github/stars/SprocketLab/slop-code-bench.json: "370" |
| `github/spec-kit` (https://github.com/github/spec-kit) | Spec-driven development toolkit for coding agents | https://img.shields.io/github/stars/github/spec-kit.json: "155k" |
| CodeRabbit Slop Detection (URL above) | PR warning + optional label, all platforms listed | Default-on; "Custom detection criteria and thresholds are not configurable" |
| Vercel `@next/codemod agents-md` (blog above) | Compressed doc index written into `AGENTS.md` | Vendor eval only; independent replication UNVERIFIED |

## 4. Measured evidence versus opinion

**Measured.** Context files do not reliably help: "does not generally improve task success rates, while increasing inference cost by over 20% on average" (https://arxiv.org/abs/2602.11988, 12 Feb 2026, v3 29 Sep 2026). A study of "1,650 Claude Code sessions" found "no detectable effect of size, position, architecture or conflict" (https://arxiv.org/abs/2605.10039, 11 May 2026). Config-smell audit of 100 files: "Lint Leakage 62%, Context Bloat 42%, Skill Leakage 35%" (https://arxiv.org/html/2606.15828, v5 30 Jul 2026). Intervention helps: "TRIM cuts CodeSlop by 17.9%–32.9%", while "self-minimization fails or inflates patches in 3.8%–44.9% of cases" (https://arxiv.org/html/2607.18161, 20 Jul 2026). Long-horizon drift is real: best agent passes "14.8%" of SlopCodeBench problems. GitClear's 211M-line industry dataset found copy/paste exceeding moved lines and an "8-fold increase in 5+ duplicated-line blocks" (https://gitclear-public.s3.us-west-2.amazonaws.com/GitClear-AI-Copilot-Code-Quality-2025.pdf, 14 Feb 2025) — vendor report, not peer-reviewed.

**Vendor/opinion.** Vercel's 53% → 79% → 100% eval is self-reported on Next.js 16 tasks; generalisation UNVERIFIED. Skills leaderboard installs (https://skills.sh/, accessed 2026-12-08: "All Time (1,714,966)") measure installs, not effectiveness. Anti-slop skill efficacy claims beyond the papers above are UNVERIFIED; the most candid artefact, UNSLOP, reports its own no-ship result. Claims of a built-in "slop filter" in any vendor are UNVERIFIED; the reviewed docs describe hooks, skills and review tools, not a slop detector. Earlier citations circulating for stale-instruction adherence ("90.1%") and Salesforce review volume were not confirmed on primary pages and are omitted as UNVERIFIED.

## 5. Recommendation for the small Python project

**(a) Always-on rules — exactly 12 lines**, in `AGENTS.md`/`CLAUDE.md`, kept short because size/position do not help (2605.10039 above) and context bloat is a measured smell (2606.15828 above):

```text
1. Implement only requested behaviour; no speculative helpers, flags or abstractions.
2. Pre-existing tests define done; never edit tests to make them pass.
3. Fail loudly: no bare except, swallowed errors, `as any`/cast escapes.
4. Reuse existing helpers; check before adding a utility file.
5. Delete unused imports, dead branches, TODO stubs and debug prints.
6. Comments explain why, not what; no narrated step-by-step prose.
7. Test new behaviour by asserting outcomes, not mock calls.
8. Keep functions short; one responsibility per module.
9. Never invent APIs, packages, versions or citations; verify locally.
10. Make the smallest diff satisfying the spec; state assumptions.
11. Run project checks before claiming done; report exact commands.
12. Resolve review findings by reverting or simplifying, not adding guards.
```

**(b) Reviewer checklist** (other-vendor reviewer, diff only): 1) Does every changed line map to a spec item? 2) New helper with one caller? 3) Any exception swallowed or broad cast? 4) Duplicated logic already present elsewhere? 5) Dead code, stubs, debug output? 6) Comments restating code? 7) Tests assert real outcomes? 8) Any invented import, version or citation? 9) Do checks pass, and were commands shown? Fail closed on any "yes" to 2–8. This matches practitioner advice to run anti-slop as "a separate review pass" (https://flaviocopes.com/anti-slop/, 23 Aug 2026: "always read the diff").

**(c) Deterministic checks** in `pre-commit` + CI, all with nonzero exit codes: `ruff check --select F401,BLE001 .` (Ruff: "automatically remove unused imports"; BLE001 = "blind-except", https://docs.astral.sh/ruff/rules/blind-except/) and `ruff format --check .`; `mypy --strict .` ("mypy will type check your code statically", https://mypy.readthedocs.io/en/stable/getting_started.html, docs v2.4.1); `vulture src tests --min-confidence 100` ("Vulture finds unused code in Python programs", https://github.com/jendrikseipp/vulture); `radon cc -n C src` (cyclomatic complexity, https://radon.readthedocs.io/en/latest/intro.html); `pytest`; `pip-audit -r requirements.txt` ("scanning Python environments for packages with known vulnerabilities", https://github.com/pypa/pip-audit). Enforce mechanically with hooks: "`PreToolUse` … Can block it", "`PostToolUse`: After a tool call succeeds", "`Stop`: When Claude finishes responding" (https://code.claude.com/docs/en/hooks, accessed 2026-12-08).

**(d) On-demand loads, not always-on prose:** keep anti-slop catalogs, framework docs and review playbooks as skills — OpenCode: ".opencode/skills/<skill-id>" with "a `SKILL.md` file" and "The agent can then load its instructions with the `skill` tool instead of adding every skill to every prompt" (https://opencode.ai/docs/skills/, accessed 2026-12-08). Use path-scoped rules and a Stop hook that runs the checks only when Python files changed; do not rely on the agent remembering to invoke a skill — "In 56% of eval cases, the skill was never invoked" (Vercel, above). Trigger cleanup on measured signals (duplication, growth per function, new lint findings), not on a schedule, per 2612.01914 above.

**Bottom line:** short always-on rules, a strict human checklist, machine-enforced gates, and deferred skill content. That split follows the only strong experimental results available; the skill catalogues themselves are useful as checklists but their effectiveness is largely opinion or vendor-reported.

## Sources

- https://en.wikipedia.org/wiki/AI_slop
- https://arxiv.org/abs/2602.11988
- https://arxiv.org/abs/2605.10039
- https://arxiv.org/html/2606.15828
- https://arxiv.org/html/2607.18161
- https://arxiv.org/html/2603.24755
- https://www.scbench.ai/leaderboard
- https://arxiv.org/html/2612.01914
- https://gitclear-public.s3.us-west-2.amazonaws.com/GitClear-AI-Copilot-Code-Quality-2025.pdf
- https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/
- https://vercel.com/blog/agents-md-outperforms-skills-in-our-agent-evals
- https://code.claude.com/docs/en/best-practices
- https://code.claude.com/docs/en/hooks
- https://opencode.ai/docs/skills/
- https://docs.coderabbit.ai/pr-reviews/slop-detection
- https://github.com/hardikpandya/stop-slop
- https://github.com/cursor/plugins
- https://raw.githubusercontent.com/cursor/plugins/main/pstack/skills/unslop/SKILL.md
- https://skills.sh/cursor/plugins/unslop
- https://skills.sh/
- https://raw.githubusercontent.com/theclaymethod/unslop/main/README.md
- https://img.shields.io/github/stars/theclaymethod/unslop.json
- https://github.com/nattergabriel/unslop
- https://raw.githubusercontent.com/SprocketLab/slop-code-bench/main/README.md
- https://img.shields.io/github/stars/SprocketLab/slop-code-bench.json
- https://github.com/github/spec-kit
- https://img.shields.io/github/stars/github/spec-kit.json
- https://flaviocopes.com/ai-glossary/ai-slop
- https://flaviocopes.com/anti-slop/
- https://flaviocopes.com/unslop/
- https://docs.astral.sh/ruff/
- https://docs.astral.sh/ruff/rules/blind-except/
- https://mypy.readthedocs.io/en/stable/getting_started.html
- https://github.com/jendrikseipp/vulture
- https://radon.readthedocs.io/en/latest/intro.html
- https://github.com/pypa/pip-audit