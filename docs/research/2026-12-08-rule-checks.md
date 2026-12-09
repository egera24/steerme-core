# Can the anti-slop rules be checked? Plus a UI rule (2026-12-08)

Second research round for phase 2, question 8, after [the first](2026-12-08-ai-slop.md). The same three lanes got one
brief; Claude reviewed them, checked the claims that matter and tried the Python checks. Lane reports, as received and
unchecked: [Codex](2026-12-08-rule-checks-lanes/codex.md) · [DeepSeek](2026-12-08-rule-checks-lanes/deepseek.md) ·
[Hy4-Flash](2026-12-08-rule-checks-lanes/hy4-flash.md).

## Answer

Yes, if each rule says who checks it. No rule is fully checkable by a script as first worded. All three lanes agreed.

| # | Rule (reworded) | A script can check | The reviewer judges | May block? |
|---|---|---|---|---|
| 1 | Do only what the task asks. Keep the change small. | size; files outside the plan | anything not asked for | yes |
| 2 | Look for existing code first, reuse it and follow its style. | formatter | copies of existing code | yes |
| 3 | No dead code, stubs, debug output or "for later" extras. | unused imports and variables, commented-out code, `print` | unused options and helpers | yes |
| 4 | Never hide an error: raise or log it. No silent default. | `except: pass`, catch-all `except` | silent fallbacks | yes |
| 5 | Invent no functions or packages. A new package needs a reason. | undefined names, tests, dependency-file change | whether the reason holds | yes |
| 6 | Test each changed behaviour by its result. Never weaken, skip or delete a test. | test guard; new tests run against the old code | whether the test proves the behaviour | yes |
| 7 | Comments say why, not what. | nothing | restating comments | no, advice only |
| 8 | The spec says what to build. For how things work today, trust the code over notes. Report conflicts. | nothing | was the conflict reported | no, advice only |
| 9 | Claim only what you ran. List what you didn't check. | SteerMe runs the checks itself and ignores the claim | unproven claims | yes |

A blocking finding needs file and line (already decided).

## Tried here

Ruff, which the project already uses, on a file with planted problems
(`--select F401,F841,F821,BLE001,S110,S112,T201,ERA001`):

- **Caught:** unused import, unused variable, undefined name, `except: pass`, catch-all `except`, `print`,
  commented-out code.
- **Missed:** `return 8080` after a caught error, `config.get("timeout") or 30`, a `NotImplementedError` stub, an
  unused "for later" option.
- **On this project:** 6 hits, all `print` in `cli.py`, which is how a command-line tool shows output. So every
  project needs its own exceptions.

Not tried: running new tests against the old code, dead-code and dependency scanners, any UI check. Running new tests
on old code also "fails" when the new module simply doesn't exist yet, which proves little.

## The reviewer is the weak part

- In [one study](https://arxiv.org/html/2606.15689), the best model scored F1 0.066 (very low) on real pull requests.
  F1 was 0.66 on changes under 10 lines and 0.04 over 150 lines. A small model beat a larger one, so size alone
  doesn't decide. Limits: 150 samples, answers not labelled by people.
- Developers rejected [56% of one review tool's comments](https://arxiv.org/abs/2607.03316) among those they replied
  to.

So: scripts are the gate, reviewed changes stay small, and the reviewer is tested with planted problems before its
verdicts are trusted.

## UI rule

- [Nielsen Norman Group](https://www.nngroup.com/articles/icon-usability/) (2014): only a few icons (home, print,
  search) are widely understood; it says to show a text label.
- [WCAG 2.2](https://www.w3.org/WAI/WCAG22/Understanding/name-role-value.html): a control's name may be invisible, so
  icon-only is allowed if the name exists for screen readers.
- Apple's and Google's guideline pages didn't load for the check, so claims about them are unverified.
- No study was found showing AI adds too much text. That is the owner's observation.

"When an icon is enough" can't be checked. A per-project icon list can:

> Actions on the project's icon list are icon-only, with a hidden name and a hover tooltip. Every other control gets a
> short text label. Don't invent new icon-only controls.

A browser test can then verify that each control has a name, that listed actions show no text and that no unlisted
control is icon-only. The rule goes only into UI projects' prompts.

## Errors found in the lanes

DeepSeek used a study of psychology papers as evidence about review, stated the 56% figure as if it covered all AI
reviewers, and quoted a Google page that didn't load in the check.
