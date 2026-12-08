# steerme-core

**SteerMe takes a change from a request to a reviewed pull request using headless coding agents.** You approve the
spec and the plan, and you merge the PR.

> **Being rebuilt, phase by phase. There is no pipeline yet.** The earlier GitHub-label runner has been removed.
> The plan, the phase status and the decisions are in [docs/roadmap/](docs/roadmap/README.md).
> What each pipeline stage is for is in [docs/pipeline.md](docs/pipeline.md).

## What is here now

The local store, and the building blocks that the new pipeline reuses, each covered by tests:

| File | Does |
|---|---|
| `src/steerme/store.py` | the local database: changes, agent calls, human interventions |
| `src/steerme/lock.py` | one runner per change |
| `src/steerme/harness.py` + [`roles.yaml`](roles.yaml) + [`prompts/`](prompts/) | calls a headless agent CLI |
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
uv run steer change set LAB-1 --stage charter --status human-checkpoint --note "approve the spec"
uv run steer call LAB-1 "In two sentences: what does this project do?"   # one real agent call
uv run steer changes
uv run steer stats --by stage      # or: persona, session
```

Statuses are `queued`, `running`, `human-checkpoint`, `parked` and `closed`; giving `--outcome`
(`merged`, `rejected`, `cancelled`) closes a change for good.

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
