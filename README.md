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
| `src/steerme/engine.py` | the stage engine: one shape for every stage, moves from a table, stops that survive a restart |
| `src/steerme/lock.py` | one runner per change |
| `src/steerme/log.py` | what happened, one line per entry |
| `src/steerme/records.py` | the full record of every call: prompt, steps, tool results, answer |
| `src/steerme/secrets.py` + `keys.py` | masks secrets before anything is saved; Windows keeps the fingerprint key |
| `src/steerme/backup.py` + `settings.py` | the daily copy of the database, and the encrypted copy in Google Drive |
| [`personas/`](personas/) + `src/steerme/personas.py` | who does the work: tool, model, effort and permission |
| `src/steerme/adapters/` | starts Claude, Codex, OpenCode or Antigravity clean and locked, and reads back usage |
| `src/steerme/runner.py` | one call, and the backup persona when the first one is out |
| `src/steerme/prompting.py` + [`prompts/`](prompts/) | the stage's prompt plus the rules every prompt carries |
| `src/steerme/watch.py` | checks that a read-only call changed nothing and `main` did not move |
| `src/steerme/proc.py` | a time limit stops a command and everything it started |
| `src/steerme/worktree.py` | one git worktree and branch per task |
| `src/steerme/guard.py` | test-guard: a change can't pass by weakening its tests |
| `src/steerme/gates.py` | project checks, evidence-bound review findings, time cap |
| `src/steerme/config.py` | runner config and each project's `.steer.yaml` (see `templates/project/`) |
| `src/steerme/gh.py` | opens a pull request, makes a private repo |
| `src/steerme/newproject.py` | `steer init`: a brand-new project, from folder to registered |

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
uv run steer log --level warn      # what needs a look; without --level, everything
uv run steer secret check          # where a key was seen; it asks for the key
uv run steer config                # the settings, e.g. the Google Drive folder
uv run steer status                # what waits for you
uv run steer init my-shop          # a brand-new project: folder, private GitHub repo, first commit
uv run steer new LAB --type feature "Add subtract"   # a new change: opens the form to fill in
uv run steer run LAB-1             # move a change forward until it needs you
uv run steer show LAB-1            # the Charter, with four things to check before you decide
uv run steer approve LAB-1         # yes: the Charter is frozen (status, time, hash, commit)
uv run steer reject LAB-1 "AC-2 must say what happens with a negative number"   # no: it is edited, only there
uv run steer judge LAB-1           # the Prompt Factory's judgement: type, clarity, size, risk, gaps
uv run steer judge LAB-1 --size L --risk high   # a wrong value: yours wins, also when it runs again
uv run steer judge LAB-1 --note "It must also handle negative numbers."   # one sentence; it looks again
```

Statuses are `queued`, `running`, `human-checkpoint`, `parked` and `closed`; giving `--outcome`
(`merged`, `rejected`, `cancelled`) closes a change for good.

## Who can do what

`steer call` is always read-only. What each tool was able to hold in tests (2026-12-12):

| Tool | Read-only | Edit files | Commit and push |
|---|---|---|---|
| Claude, OpenCode | yes | yes | yes, merge and force push blocked |
| Codex | yes | yes, without network | not used: merge can't be blocked for one call |
| Antigravity | yes | not used | not used: merge can't be blocked for one call |

The merge block stops mistakes, not an agent that sets out to get round it (for example `git -c ... commit`).

## Clean starts

An agent starts without your personal setup: no skills, plugins, hooks, connected servers, memory or global
instructions. It keeps your login and reads the project's own `AGENTS.md` / `CLAUDE.md`. SteerMe records what each call
loaded; if something personal loaded anyway, the call fails and waits for you.

- The tools' own folders are in `~/.steer/tools/`. Don't put anything in them.
- `personas/_extras.yaml` names what a stage and persona get on top. It is empty.
- `--persona personal` loads your full setup, to compare the two.
- **Codex** needs its own login once, because no switch keeps your personal files out. No persona uses it today:

  ```powershell
  $env:CODEX_HOME = "$HOME\.steer\tools\codex"; mkdir -Force $env:CODEX_HOME; codex login
  ```

## The backup

`steer.db` is SteerMe's only memory, so the first `steer` command of each day copies it:

- **On this PC:** a whole copy in `~/.steer/backups/`, made with SQLite's own backup method. The last 7 are kept.
- **Off this PC:** one encrypted copy of the database, and every call record not yet there, in a Google Drive folder
  (Google Drive for desktop syncs it; SteerMe never talks to Google). Records are only added there, never removed.
  Encryption is AES-256-GCM. The key is in the Windows Credential Manager.

Set the folder once, then save the recovery key in your password manager:

```powershell
uv run steer config backup_folder "D:\My Drive\SteerMe Backup"
uv run steer backup key            # the recovery key: it is the key itself, written out
```

A failed copy is an ERROR in `steer log` and a warning on screen. It is tried again at the next command. Until a folder
is set, only the local copy runs, with one warning a day.

**On a new PC** (Windows has no key there), with Google Drive for desktop installed and signed in:

```powershell
uv run steer backup restore "C:\somewhere\empty" --from "D:\My Drive\SteerMe Backup"   # asks for the recovery key
```

It writes `steer.db` and `records/` into an empty folder, never over something; copy them into `~/.steer` yourself with
SteerMe closed. Not in the copy: the log and the settings.

## The knowledge base

Before the Prompt Factory judges a change, SteerMe searches your notes once with the `ai-memory` command line. It finds
the program on the PATH, or you point to it once:

```powershell
uv run steer config ai_memory_command "C:\Python Projects\AI Memory\.venv\Scripts\ai-memory.exe"
```

No program, no hits, an error or a time-out never stops a change: the search is skipped and `steer log` says why. The
log and the store keep only counts and the paths of the notes found, never the words searched for.

## If a key leaked

Every call's full record is kept in `~/.steer/records/`. A secret in it is replaced by a marker before saving, for
example `[SECRET masked: github-token #3f9a1c2e]`, and you get a warning. The same key always gets the same code.

1. **Find out which key it was.** Run `steer secret check` and paste the key you suspect. It isn't shown or stored. It
   lists the calls that had it, and any file that holds it unmasked.
2. **Replace the key** at the service it belongs to, and switch the old one off. Do this first: an agent had it, so its
   AI provider did too. Deleting files doesn't undo that.
3. **Take it out of where the agent found it**, usually a file in the project. If it was ever committed, it stays in the
   git history; the replaced key is then harmless.
4. **Clean up the copies, if you want to.** The AI tools keep their own session files, which SteerMe doesn't mask:
   `~/.claude/projects/`, `~/.local/share/opencode/` and `~/.steer/tools/`.

The mask knows the usual key formats, values next to words like `password`, and the keys in this PC's environment
variables. A key of another shape can get through; step 1 finds that one too.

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
