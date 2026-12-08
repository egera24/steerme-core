# steerme-core

**SteerMe v2: a thin runner that takes a GitHub issue to a reviewed pull request using headless coding agents.**
You approve the plan and you merge the PR. Everything in between is automatic and bounded.

```
issue + label steer:queued
  → steer:planning     planner writes a plan as an issue comment
  → steer:plan-review  YOU add the label plan-approved (or comment to change the plan → re-plan)
  → steer:coding       worktree + branch steer/<n>; coder runs headless
  → steer:checking     .steer.yaml checks + test-guard; failures fed back (≤3 rounds)
  → steer:reviewing    reviewer from a different vendor sees issue + diff only; a block gets 1 fix round
  → steer:pr-open      PR opened with checks, review and cost; GitHub Actions must be green
  → YOU merge          (or comment on the PR → rework with your comment as direction) → steer:done
any cap hit → steer:parked + a comment saying why; comment on the issue to continue
```

GitHub labels are the only state. The runner can be stopped and restarted at any time. The rules it keeps from the
old work are in [RULES.md](RULES.md); the archived design is in `docs/archive/`.

## Setup

> **Windows:** `steer` must run from a Python environment **outside** this folder. The folder's integrity label stops
> a venv inside it from spawning Git's `sh` and from writing to `%TEMP%`, which is the same issue RouteMe documents.
> A uv tool install puts the environment in `%APPDATA%\uv\tools`. With `--editable`, edits to `prompts/` and
> `roles.yaml` take effect at once.

```powershell
uv tool install --editable "C:\Python Projects\AI Coding\steerme-core"
copy steer.config.example.yaml steer.config.yaml   # then edit: your projects, repos, local clones
steer labels                                       # creates the steer:* labels in each repo
```

In each project repo:
1. Copy `templates/project/.steer.yaml` to the repo root and set its `checks`.
2. Copy `templates/project/.github/workflows/` (`ci.yml` and, if you want release PRs, `release.yml`).
3. Protect `main`: require a PR, and require the `checks` and `pr-title` jobs.

## Use

```powershell
steer run                # poll all projects; work up to `concurrency` issues at once
steer once pulsedeck 12  # one step on one issue
steer status             # issues by state + total runs, cost and parks
```

Then open an issue and add `steer:queued`.

## Configure

- [`roles.yaml`](roles.yaml) sets which CLI and model plays planner, coder and reviewer. Subscription CLIs (Claude Code,
  Codex, agy) use their own logins. Any other model goes through RouteMe with OpenCode. The reviewer's vendor must
  differ from the coder's.
- [`prompts/`](prompts/) holds the prompt engineering. Every run logs the steerme-core commit in
  `~/.steer/runs.jsonl`, so you can compare prompt versions.
- `.steer.yaml` (per project) holds the checks, protected paths, test paths and caps (rounds, review rounds, dollars,
  minutes).

## Develop

```powershell
$env:UV_PROJECT_ENVIRONMENT = "$env:LOCALAPPDATA\steerme-runtime\venv"   # this terminal only
uv run pytest      # guard cases + the full loop against a real git repo with a fake GitHub and fake agents
uv run ruff check .
```

The budget is 800 lines of code in `src/` (it is about 670 now). Until 10 PRs have merged on a real project, nothing
gets added unless it unblocks a merge.
