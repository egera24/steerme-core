# Session lifecycle: when a session ends and how (2026-12-08)

For phase 2 question 9. Same [brief](2026-12-08-session-lifecycle-lanes/brief.md) to three lanes:
[Codex](2026-12-08-session-lifecycle-lanes/codex.md), [DeepSeek](2026-12-08-session-lifecycle-lanes/deepseek.md),
[Hy4-Flash](2026-12-08-session-lifecycle-lanes/hy4-flash.md). Lane files are unchanged and may contain errors.

## Words

- **Run:** one change going through the pipeline. Lives until finished or cancelled.
- **Session:** one saved conversation, a file plus an ID. Nothing runs between calls.
- **Call:** one running process. Ends by itself; may have to be stopped.

## How long one session should be used

| Lane | Answer |
|---|---|
| Codex | one per task and role; the run is the lasting unit |
| DeepSeek | one per task and role; reuse only while calls are close together and files unchanged |
| Hy4-Flash | one per run, or per resumable task group; archive at the end |

Owner's starting assumption (session lives until the pipeline ends): Hy4-Flash supports it, the other two do not.
Their reasons against: the history grows and is re-sent, caches expire during waits, one bad turn affects every later stage.

All three: track sessions in the runner's own registry, never resume one session from two places, no common standard
(Hy4-Flash names the Agent Client Protocol as the closest), no way to delete a provider's prompt cache from these tools.

## Checked on this PC

- Claude Haiku, headless, running a long shell command:
  - stopping **only the main process** left `bash` and `ping` running;
  - stopping the **whole process tree** (`taskkill /T /F`) left nothing;
  - in both cases the session resumed afterwards and still knew what it had been told.
- `src/steerme/harness.py` and `gates.py` use `subprocess.run(timeout=...)`, which stops only the direct process.
  So a time limit today can leave commands running. Phase 2 must stop the whole tree (Windows Job Object).
- An OpenCode background server was running; `opencode run --standalone` uses a private one instead.
- Clean-up commands exist (`--help`): `claude purge`, `codex archive`/`delete`, `opencode session delete`,
  `agy conversations clean`. Claude and Codex can also skip saving (`--no-session-persistence`, `--ephemeral`).

## Not checked

- Stop and resume for Codex, OpenCode and Antigravity.
- The retention defaults the lanes report (Claude 30 days; no age limit confirmed for the others).
