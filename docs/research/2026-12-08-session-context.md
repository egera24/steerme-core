# Cold starts, context size, session size (2026-12-08)

For phase 2 question 9 (and phase 4 question 6). Three lanes got the same neutral [brief](2026-12-08-session-context-lanes/brief.md):
[Codex](2026-12-08-session-context-lanes/codex.md), [DeepSeek](2026-12-08-session-context-lanes/deepseek.md),
[Hy4-Flash](2026-12-08-session-context-lanes/hy4-flash.md). The lane files are unchanged and may contain errors; this page says what was checked.

## Where all three agree

- One session per task, not one long session.
- State lives in files (spec, plan, handoff note, test results, git diff), not only in the conversation.
- Keep the start of every prompt stable (rules, tools, model) so the cache can be reused.
- Compaction (summarising the history) is a fallback; it loses detail.
- A switch to another provider starts fresh from the handoff note.
- No cross-vendor standard exists.

## Moment by moment

| Moment | Codex | DeepSeek | Hy4-Flash |
|---|---|---|---|
| Check fails, retry at once | same session | no source on this; keeps one session per task | same session |
| Fix after review | fresh, with findings | fresh, with review file and diff | same session if cache warm |
| Next task in group | fresh unless same files and decisions | fresh | fresh |
| After hours or days | fresh from handoff | fresh from handoff | resume by ID plus handoff, expect cold cost |
| Timeout or crash | resume only if file state is known | resume, then inspect | resume |
| Other provider | fresh | fresh | fresh |

DeepSeek's reason for the review row (the author's cache is cold because another vendor reviewed) is wrong: only time expires a cache.

## Checked here

- Claude Code docs: headless `claude -p` gets a **1-hour** cache on a subscription within plan usage, 5 minutes otherwise.
  Sequential sessions share cache only if the git status at start matches; model changes break it.
- Test on this PC (Claude Haiku, subscription, the owner's full setup, tiny repo): every call's cache writes were 1-hour.
  A fresh session carried about 45,000 tokens, about 30,000 of them read from cache and 13,000-18,000 written.
  Resuming a one-turn session cost the same as a fresh one. This says nothing about long histories.
- Resume exists headless in all four CLIs (`--help` on this PC). Fork exists in Claude, Codex (`exec fork`) and OpenCode
  (`run --fork`); `agy --help` shows none.
- Papers (abstracts only): hiding old tool output halved cost at a similar solve rate
  ([2508.21433](https://arxiv.org/abs/2508.21433)); summary-only continuation damaged 5-64% of earlier successes
  ([2610.31710](https://arxiv.org/abs/2610.31710)); `/compact` on Sonnet 4.6 kept 53% of safety rules after one round, 10% after five
  ([2608.22752](https://arxiv.org/abs/2608.22752)).

## Not checked

- The Microsoft CompactionBench figures in the Codex lane (the PDF text could not be extracted).
- How DeepSeek through `opencode-go` and Hy4 through RouteMe cache.
- No study found compares long sessions, compaction and fresh handoffs at this pipeline's pace.
- No lane found a sourced token threshold for "too big".

## Numbers to record per call

Provider, model, session ID, fresh/resumed/forked, seconds since the session's last call, plain, cache-read, cache-write
and output tokens, context size, compactions, result.
