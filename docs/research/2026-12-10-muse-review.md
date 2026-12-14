# Review of Muse's analysis (2026-12-10)

Muse (an outside AI) wrote four reports on 2026-12-09/10, kept outside the repo in the owner's Downloads folder:
*SteerMe-Core Deep Analysis*, *Autonomous Trustworthy AI Coding* (audit against a research baseline), *LangGraph for
Steerme-core* and *AI Memory Deep Analysis* (about ai-memory, not reviewed here). This page checks their claims
against the code and the roadmap and sorts them. Claude wrote it; the engine and design-gap questions went to two
research lanes: [engine](2026-12-10-engine.md) and [design gaps](2026-12-10-design-gaps.md).

## What Muse could not see

- Muse read the **public repo at `dc63b36`** (the phase 2 merge). The phase 3 work is on
  `phase/3-initial-prompt-to-charter` and isn't committed, so Muse calls phase 3 "not started, 16 open questions".
  In fact all 16 are answered and the build steps are approved. Some Muse items are already settled there:
  - **Fence untrusted text (P0-6):** the Prompt Factory puts notes and outside text in XML data blocks marked "data,
    not instructions" (phase 3, question 6). That is a fence for this stage. There is no shared fence for every stage
    yet.
  - **Runner-side ai-memory recall (P1-3):** decided (question 7), build step 5.
  - **Branch naming drift `steer/1` vs `steer/LAB-12`:** fixed by build step 2.
  - **Rejected change leaves a branch (C6):** decided: "a change dropped early has its branch and worktree removed".
  - **Two ways of asking / open questions in the Charter:** decided, one way.
- Muse's LangGraph report says itself it **did not look at the repo** and worked from a short brief.
- Muse didn't know the history: the v1 platform grew to 20K lines of governance in 10 days and delivered nothing,
  and the cure was a thin runner (AIMEMS lesson, 2026-12-08). A Prefect prototype was built and not adopted
  (branch `prototype/prefect`). The reason isn't written down. Muse's "the orchestrator decision was never made" is
  half true: an engine choice *was* made (own runner, not Prefect), but LangGraph was never compared.

## Checked in the code (2026-12-10)

| Muse claim | Result |
|---|---|
| 1,469 lines in `src/steerme/` | **Confirmed** |
| `gates.verify`, `Budget`, `gh.create_pr`, `Worktree` have no live caller; only `steer call` runs an agent | **Confirmed** (grep) |
| `Caps.rounds` / `review_rounds` are read nowhere (`config.py:13-14`) | **Confirmed**: `Budget.check()` checks only dollars and minutes |
| Only Claude reports a dollar cost, so the 3 USD cap can't fire for the other three tools | **Confirmed** (`claude.py:44` is the only writer of `cost_usd`) |
| Agents inherit the whole environment (`proc.py:91`) | **Confirmed**, both with and without extra `env` |
| `parse_review("5")` crashes (D7) | **Confirmed**: `AttributeError` for `5`, `[1]` and `"x"` |
| `is_test` matches substrings: `src/latest_utils.py` counts as a test | **Confirmed**, so a code change can pass the "needs a test" rule without a test |
| Renaming a test file away isn't caught | **Confirmed**: `tests/test_x.py` → `tests/test_x.py.bak` passes the guard |
| Weakened assertions pass (`assert True`) | **Confirmed** |
| `worktree.prepare()` reuses an existing folder without checking it; `commit_all()` adds everything | **Confirmed** |
| `push()` always uses `--force-with-lease` | **Confirmed** |
| Codex gets no FORBIDDEN patterns, only its sandbox mode | **Confirmed** |
| B9: "an earlier JSON block can be parsed silently when the last one is broken" | **Wrong**: a broken last block returns "not parsed" (`([], [], False)`); the earlier block isn't used |
| "Phase 2 in review", "Phase 3 not started" | **Out of date** (see above) |

Not re-run: the full test suite (Muse got 189 passed, 1 skipped) and the store/lock cracks (L4), which are small.

## Sorting the findings

**Real bugs in today's code** (cheap, none blocks phase 3 build step 1):
- `parse_review` crash on non-object JSON (D7).
- Test-guard holes: substring `is_test`, renames, weakened assertions, narrow protected paths (D6/B2).
- `Worktree` hygiene: dirty reuse, `add -A` with no scan, no prune (D8/B5).
- `gh.py`: no timeout, a retry can open a duplicate PR (D9/B6).
- Adapter parsers do unchecked dict access on the tools' output (L3).
- Small store cracks (L4) and docs-vs-code drift (L9: `prompt_version` never set, bare model aliases).

These belong to the phase that first calls the code: `parse_review` and the guard in phase 4, `gh.py` in phase 5,
`Worktree` in phase 3 step 2 (it gets rewritten for `steer/<id>` there anyway). A small `fix/` branch could take
the crash and the guard holes now.

**Already known and owned by a phase** (Muse repeats them; nothing new to decide now):
- The push-on-`main` hole (phase 4 Q20), the reviewer test with planted problems (phase 4 Q18), anti-slop and
  mutation checks (phase 4 Q17), session-file deletion (phase 4 Q19), rollback (phase 4 Q15).
- Secret scanning and push protection, the leaked-key routine, what agents can read, a separate login or container,
  hostile text, the POSIX `setsid` gap (phase 9 Q1–Q8).
- What the 10-PR trial counts (phase 5 Q8).

**Against a recorded decision** (only the owner can reopen these; nothing changes silently):
- *Cost is tokens only* (DECISIONS, Metrics) vs Muse's "fill dollars from a price table" (C7). The real problem is
  that a dollar cap exists in code (`Caps.usd`) while the decision says tokens. Either the cap becomes a token cap,
  or the decision changes.
- *Full agent setup kept* (45k vs 11k startup tokens) vs Muse's "trim per role" (G8).
- *No separate GitHub login*, reopened in phase 9 vs Muse's "short-lived scoped token now" (G3).
- *Security is phase 9, after phase 5 and before the trial* vs Muse's "pull the basics forward" (G1). The roadmap
  already says phase 9 runs before the trial. Muse's point is that it should be a hard gate, and that some basics
  (push protection) are free today.
- *Own runner + SQLite* vs Muse's "use LangGraph". See the [engine research](2026-12-10-engine.md).

**New and worth deciding before phase 3 build step 1** (the engine is the next thing built):
1. **The engine itself** (own vs LangGraph or similar). Step 1 *is* the engine, so this is the one truly blocking
   item.
2. **One place where every agent process starts** (`adapters.run` → `proc.run`), so a sandbox can be added later
   without hunting call sites. One sentence in DECISIONS; no code.
3. **Caps that exist must be enforced or removed.** The engine is where rounds get counted, so the rule
   ("a cap in config is checked by the engine, with a test that it parks") belongs in step 1's tests.
4. **A legal-transition table** for stage and status moves. The engine moves them, so it's step 1 work.

**New, but for a later phase** (write into that phase's file, don't build now):
- Reproduction-test-first and a fail-before check, a final verifier on the integrated change (phase 4).
- A golden set of tasks and real metrics instead of "10 merged PRs" (phase 5 checkpoint).
- Stuck / oscillation detection (phase 4 loop).
- Diff hash and base commit on approvals (phase 3 records a hash of the Charter; phase 4 for diffs).
- A new-dependency flag (phase 4), canary secret in the lab project (phase 9).
- Reviewer strength: `gpt-6-luna` reviewing `sonnet` (phase 4, measured with the planted-problem test).

**Overstated:**
- "Three wrong concepts — a rewrite later": the sandbox and the evaluation set are real gaps, but neither changes
  how the phase 3 stages are written, as long as item 2 above (one start point) holds.
- "Unenforced caps are worse than none": fair for the dollar cap, but nothing loops yet, so nothing can overrun
  today.
- G11 "13 stages may be too many": already handled by design; optional stages are switched by Triage and measured.

## Bottom line

Muse is mostly right on facts and finds real bugs, but it reviewed a repo without the phase 3 decisions and
without the project's history. Only one item truly blocks the next build step: **the engine choice**. Three small
rules should go in with it (one start point for agent processes, enforced caps, a transition table). The rest is
work for phases 4, 5 and 9, plus a small fix branch for the confirmed bugs if the owner wants it.
