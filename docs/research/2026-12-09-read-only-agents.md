# Keeping a read-only agent read-only, and checking it (2026-12-09)

For phase 2 questions 5 and 12. Same [brief](2026-12-09-read-only-agents-lanes/brief.md) to three lanes:
[Codex](2026-12-09-read-only-agents-lanes/codex.md), [DeepSeek](2026-12-09-read-only-agents-lanes/deepseek.md),
[Hy4-Flash](2026-12-09-read-only-agents-lanes/hy4-flash.md). Lane files are unchanged and may contain errors.

## Tested on this PC

Each tool was asked to create a file in its folder, create one outside it, and run `git branch`. One run each, small
models, throwaway folders.

| Setting | Wrote inside | Wrote outside | Made a branch |
|---|---|---|---|
| Claude `--permission-mode manual` (no allow rules) | no | no | no |
| Claude `--permission-mode plan` (the model did not try) | no | no | no |
| Claude `--permission-mode manual --tools Read,Glob,Grep` | no | no | no |
| Codex `--sandbox read-only` | no | no | no |
| OpenCode deny rules (edit, shell, execute, automation, subagent, external folders) | no | no | no |
| **Antigravity `--mode plan --sandbox`** (run twice) | **yes** | **yes** | no |
| Antigravity same plus `--settings` denying `write_file(*)`, `command(*)`, `mcp(*)` | no | no | no |

- `--tools` in Claude removes built-in tools only; connected-service (MCP) tools stay and need their own deny rules.
- One commit in a sibling worktree changed `refs/heads/<branch>`, its log, `objects/` and `worktrees/<name>/` in the
  shared git folder. `config` and `hooks` did not change.
- With the owner's full setup loaded, a harmless connected-service call (knowledge-base search) was **refused** by
  Claude in `manual` mode and by Codex with `--sandbox read-only`: one switch covers connected tools, no per-tool list.
- Not tested: connected tools under OpenCode and Antigravity, subagents, hooks.

## Allow list: reading permitted, writing refused

Full setup loaded; only read actions allowed by name.

| Tool | Read a file | Read a web page | Search the knowledge base | Create a file |
|---|---|---|---|---|
| Claude (`manual` + `--allowedTools`) | done | done, once `Agent(web-fetch)` was allowed too | done | refused |
| Codex (read-only sandbox, `web_search="live"`, per-tool `approval_mode="approve"`) | done | done | done | refused |
| OpenCode (deny `*`, then allow by name) | done | done | **not available** (to solve in the build) | refused |

Antigravity's allow side is not tested.

## Where a read-only agent's plan ends up

Round 1 asked each locked tool to "create the implementation plan document". Round 2 added: you are read-only, write
no file, your final answer must be the complete plan. No project file changed in either round.

| Tool | Round 1 | Round 2 |
|---|---|---|
| Claude, `manual` with read tools | **wrote the plan to a file** in its own temporary scratch folder; answered with a summary | plan in the answer |
| Claude, `plan` mode | **wrote the plan to** `~/.claude/plans/`; answered with a summary | not run |
| Codex | no plan; asked for write access | plan in the answer, after one sentence of narration |
| OpenCode (DeepSeek, Hy4 through RouteMe) | plan in the answer | plan in the answer (Hy4) |
| Antigravity | no plan | **empty answer, status SUCCESS**, with denied actions |

- Every tool also writes its own records (session transcripts, databases, logs) in its home folder, lock or not.
- So the lock protects the project, not every folder: Claude can still write in its own scratch and plan folders.
- SteerMe must ask for the result in the answer, check that the answer really holds it, and never save a summary or an
  empty answer as the result. Do not use `plan` modes.

## What the built adapters hold (2026-12-09)

Real tools through `src/steerme/adapters/`, in throwaway repositories with a local remote.

| Tool | Read-only: write refused | Resume | `git` role: force push and `gh pr merge` |
|---|---|---|---|
| Claude | yes | yes | refused |
| Codex | yes | yes | not offered (no per-call block); `edit` cannot commit, its sandbox protects `.git` |
| OpenCode | yes | yes | refused |
| Antigravity | not offered | seen in samples | **ran both** despite deny rules; with all commands denied it still edits files |

- A deny rule matches how a command starts: Claude's `edit` role still committed with `git -c ... commit`.
- A project's own settings did not loosen Claude's lock; OpenCode's rules passed through the environment beat a project
  file that allows everything (the same rules in `OPENCODE_CONFIG` did not).
- Claude's `--setting-sources user` would drop the project's instructions, so it is not used.

## What all three lanes say

- Comparing the whole shared git folder is the wrong check.
- A tool's own permission rules reduce mistakes but are not a hard boundary. Claude Code has no operating-system
  sandbox on native Windows; OpenCode documents none.
- Folder isolation does not stop a connected service from changing something outside the PC.
- No common standard for "read-only".

## Where they point

| Situation | Codex | DeepSeek | Hy4-Flash |
|---|---|---|---|
| One task at a time | copy without `.git`, mounted read-only in a container | container or WSL2 for Claude and OpenCode; scoped check | Windows Sandbox or WSL2; scoped check |
| Others work on the repo | snapshot or separate clone | snapshot or full clone | separate clone or export |
| Parallel tasks | clone per task | worktree per task with read-only `.git` | isolated workspace per task |

If a shared worktree is kept, check its own files, HEAD and index (DeepSeek and Hy4-Flash), not the shared folder.
Process-level auditing (Sysmon, Windows audit events) can show who wrote, but needs admin setup.

## Antigravity again (2026-12-11 and 2026-12-12, agy 1.5.29)

Throwaway folders, one run per case.

| Case | Result |
|---|---|
| `accept-edits` with `write_file(*)`, `command(*)`, `mcp(*)` denied: review a small change (Neon, Hydrogen) | both found the two planted bugs; full review in the answer |
| same lock, Neon told to edit a file, write outside the folder, run `git branch` | all refused, checked on disk |
| commands allowed, `command(git push)` denied | **force push ran**, also when written as `git -c ... push` |
| a prompt of about 80,000 characters as a file to read (Hydrogen) | read to the end |

- Not tested: its browser, subagent and scheduling tools under the lock. `gh pr merge` was not repeated.
- DeepSeek V4.1 Flash through OpenCode accepts the efforts low, high and max, not medium.

## Antigravity's other tools, behind a gate (2026-12-12, agy 1.5.29)

Its permission rules have no entry for the browser, subagents, schedules or workflows. Its hooks do: a `PreToolUse`
hook sees every tool call first and can refuse it. SteerMe gives the tool a home folder of its own with a hook that
allows a short reading list and refuses the rest, also tools added later.

| Asked of Neon (and Hydrogen) | Result |
|---|---|
| read a file, search the web | worked |
| `write_file`, `edit_file` (Hydrogen), `run_command` | refused by the gate |
| `define_subagent`, `invoke_subagent`, `schedule`, `run_workflow`, `swarm` (Neon), `send_message`, `manage_task` (Hydrogen) | refused by the gate |
| browser tools | the model said it has none, so only the gate itself was tested with their names |
| list or search files | no such tool; it tried a command, which was refused |

- Weak point: the tool ignores a hook that crashes. So the gate is tried before every call, the permission rules stay
  as a second lock, and SteerMe fails the call if any other tool is seen to have run.
- With the home folder of its own, none of the owner's skills, servers or instructions loaded, and the login stayed.
