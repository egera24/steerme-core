# steerme-core

**SteerMe takes a change from a request to a reviewed pull request using headless coding agents.** You approve the
Charter (the spec) and the plan, and you merge the PR.

> **Being rebuilt, phase by phase. There is no pipeline yet.** The earlier GitHub-label runner has been removed.
> The plan, the phase status and the decisions are in [docs/roadmap/](docs/roadmap/README.md).
> What each pipeline stage is for is in [docs/pipeline.md](docs/pipeline.md).

## What is here now

The local store, and the building blocks that the new pipeline reuses, each covered by tests:

| File | Does |
|---|---|
| `src/steerme/store.py` | the local database: changes, agent calls, human interventions |
| `src/steerme/lock.py` | one runner per change |
| [`personas/`](personas/) + `src/steerme/personas.py` | who does the work: tool, model, effort and permission |
| `src/steerme/adapters/` | starts Claude, Codex, OpenCode or Antigravity with its lock, and reads back usage |
| `src/steerme/runner.py` | one call, and the backup persona when the first one is out |
| `src/steerme/prompting.py` + [`prompts/`](prompts/) | the stage's prompt plus the rules every prompt carries |
| `src/steerme/watch.py` | checks that a read-only call changed nothing and `main` did not move |
| `src/steerme/proc.py` | a time limit stops a command and everything it started |
| `src/steerme/worktree.py` | one git worktree and branch per task |
| `src/steerme/guard.py` | test-guard: a change can't pass by weakening its tests |
| `src/steerme/gates.py` | project checks, evidence-bound review findings, cost and time caps |
| `src/steerme/config.py` | runner config and each project's `.steer.yaml` (see `templates/project/`) |
| `src/steerme/gh.py` | opens a pull request |

The rules it keeps are in [RULES.md](RULES.md); the archived design is in `docs/archive/`.

## Try the store

Until the pipeline exists, you move changes by hand. Everything is kept in `~/.steer/steer.db`.

```powershell
uv run steer project add LAB agent-delivery-lab "C:/path/to/agent-delivery-lab"
uv run steer change add LAB "Add subtract"
uv run steer change set LAB-1 --stage charter --status human-checkpoint --note "approve the Charter"
uv run steer call LAB-1 "In two sentences: what does this project do?"   # one real agent call
uv run steer call LAB-1 "And where are its tests?" --follow-up              # same session
uv run steer call LAB-1 "What would you check first?" --persona careful-reviewer
uv run steer changes
uv run steer stats --by stage      # or: persona, session
```

Statuses are `queued`, `running`, `human-checkpoint`, `parked` and `closed`; giving `--outcome`
(`merged`, `rejected`, `cancelled`) closes a change for good.

## Who can do what

`steer call` is always read-only. What each tool was able to hold in tests (2026-12-09):

| Tool | Read-only | Edit files | Commit and push |
|---|---|---|---|
| Claude, OpenCode | yes | yes | yes, merge and force push blocked |
| Codex | yes | yes, without network | not used: merge can't be blocked for one call |
| Antigravity | not used | files only, no commands | not used: merge can't be blocked for one call |

The merge block stops mistakes, not an agent that sets out to get round it (for example `git -c ... commit`).

## Develop

> **Windows:** run from a Python environment **outside** this folder. The folder's integrity label stops a venv inside
> it from spawning Git's `sh` and from writing to `%TEMP%`.

```powershell
$env:UV_PROJECT_ENVIRONMENT = "$env:LOCALAPPDATA\steerme-runtime\venv"   # this terminal only
uv run pytest      # real git repos; no GitHub calls and no real agents
uv run ruff check .
```

Every change goes to `main` through a pull request: CI must be green, an AI from a different vendor reviews it, and
the owner merges.
