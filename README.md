# SteerMe (`steerme-core`)

**Local-first, spec-driven agentic software delivery runner in Python.** SteerMe orchestrates headless coding agents across multiple vendors (`Claude Code`, `Codex`, `OpenCode`, `Antigravity`) through a deterministic, table-driven stage state machine—enforcing clean-room context isolation, structured specification triage, human approval gates, and automated safety guards.

Instead of relying on opaque, stateful multi-agent frameworks or cloud-hosted control planes, `steerme-core` keeps orchestration deterministic and local (`~/.steer/steer.db`), using GitHub strictly for isolated pull requests and CI verification.

---

## Architecture Overview

```mermaid
flowchart LR
    Intake["1. Initial Prompt<br/>Typed change template"] --> Recall["2. AIMEMS Recall<br/>Optional local KB lookup"]
    Recall --> PF["3. Prompt Factory<br/>Clarity, size & risk triage"]
    PF --> Charter["4. Frozen Charter<br/>Human approval + SHA/commit freeze"]
    Charter -. "Next phases (4–5)" .-> Exec["Planitarium → Forge → Guardian → Gatekeeper PR"]

    subgraph Core["steerme-core Local Runtime (Shipped & CI-Tested)"]
        Engine["Table-Driven Stage Engine<br/>(engine.py)"]
        Adapters["Clean-Room Agent Adapters<br/>Claude · Codex · OpenCode · Antigravity"]
        Guards["Safety & Integrity Guards<br/>worktree · read-only watch · test-guard · secret-mask"]
        Store[("steer.db (SQLite) +<br/>AES-256-GCM Offsite Backup")]
    end

    PF --> Engine
    Charter --> Engine
    Engine --> Adapters
    Adapters --> Guards
    Engine --> Store
```

### Core Engineering Principles

- **Deterministic table-driven state machine (`engine.py`):** Every pipeline stage follows a uniform contract with explicit transitions and restart-safe human checkpoints (`queued`, `running`, `human-checkpoint`, `parked`, `closed`)—deliberately avoiding heavy graph-framework abstractions.
- **Strict clean-room agent execution (`adapters/`):** Every headless agent call starts isolated from the owner's personal workstation state (no global instructions, personal skills, plugins, hooks, or auto-memory). SteerMe audits what loaded and halts if personal context leaked into a clean run.
- **Defense-in-depth safety guards (`guard.py`, `watch.py`, `secrets.py`, `worktree.py`):**
  - *Test-tampering guard:* Prevents coding agents from passing verification gates by deleting or weakening existing tests.
  - *Read-only mutation watch:* Verifies that triage/review calls leave the working tree and `main` branch completely untouched.
  - *Pre-persistence secret masking:* Fingerprints and redacts credentials (`[SECRET masked: <type> #<hash>]`) before any call record hits disk.
  - *Per-task isolation:* Dedicates one `git worktree` and branch per task with process-tree timeouts (`proc.py`).
- **Spec-first human checkpoints (`initial_prompt.py` → `prompt_factory.py` → `charter.py` → `freeze.py`):** Changes start from typed intake forms (`feature`, `bug`, `design-gap`, `maintenance`, `not-sure`), undergo automated clarity/size/risk triage (enriched by optional `ai-memory` vault recall), and freeze a cryptographically hashed **Charter** upon human approval before implementation begins.

---

## Release Scope & Phased Roadmap

SteerMe is developed phase by phase under strict CI and cross-vendor AI PR review gates. Every shipped module below is covered by 800+ automated `pytest` tests running against real temporary Git repositories:

| Phase | Capability | Status |
|---|---|---|
| **Phase 0** | Repository foundation, governance rules (`RULES.md`), CI (`pytest` + `ruff`) | **Shipped** |
| **Phase 1** | Local SQLite state & metrics store, change lifecycle, and human intervention tracking | **Shipped** |
| **Phase 2** | Multi-vendor adapters (`Claude`, `Codex`, `OpenCode`, `Antigravity`), personas, token/usage capture, fallback runner | **Shipped** |
| **Phase 3** | Clean-room isolation, gzip call records & secret masking, encrypted daily backup, typed `Initial Prompt` intake, `AIMEMS` recall, `Prompt Factory` triage, `Charter` validation & SHA-256 approval freeze | **Shipped** |
| **Phase 4** | `Planitarium` planning gate, `Decomposer`, `Forge` branch coding loop, `Guardian` cross-model review, `Assembler` | *Planned (Next)* |
| **Phase 5** | `Gatekeeper` automated PR creation, CI fix rounds, and human merge handoff | *Planned* |
| **Phases 6–10** | Local DAG progress UI, optional `Agent Workshop` / `Devil's Advocate` council layers, parallel task groups & `Sage` feedback loop, extended security audit, and outer `Product` workflow | *Roadmap* |

Full architectural specifications and phase records live in [`docs/pipeline.md`](docs/pipeline.md) and [`docs/roadmap/`](docs/roadmap/README.md).

---

## Shipped Modules (`src/steerme/`)

| Module | Responsibility |
|---|---|
| `src/steerme/store.py` | Local SQLite database (`~/.steer/steer.db`): projects, changes, agent calls, metrics, and human interventions |
| `src/steerme/engine.py` | Table-driven stage state machine with restart-safe human checkpoints |
| `src/steerme/initial_prompt.py` | Typed change intake forms (`feature`, `bug`, `design-gap`, `maintenance`, `not-sure`), required-field validation, secret scanning, and form cleanup |
| `src/steerme/recall.py` | Fail-open `ai-memory` (`AIMEMS`) CLI integration retrieving relevant prior notes before triage |
| `src/steerme/prompt_factory.py` | Automated triage & judgment (type, clarity, size, risk, specification gaps), versioned prompt assembly, and persistent human overrides |
| `src/steerme/charter.py` + `charter_check.py` | Structured specification (`Charter`) builder and acceptance-criteria validator |
| `src/steerme/approval.py` + `freeze.py` | Human `approve` / `reject` workflow freezing approved Charters by timestamp, SHA-256 hash, and Git commit |
| `src/steerme/personas.py` + [`personas/`](personas/) | Declarative mapping of stage roles to vendor tool, model, reasoning effort, and permission tier |
| `src/steerme/adapters/` | Clean-room headless adapters for `Claude Code`, `Codex`, `OpenCode`, and `Antigravity` with usage parsing |
| `src/steerme/runner.py` | Single-call execution wrapper with automatic fallback persona routing on quota/availability failures |
| `src/steerme/prompting.py` + [`prompts/`](prompts/) | Stage prompt assembly enforcing shared anti-slop engineering rules |
| `src/steerme/worktree.py` | Isolated `git worktree` and branch lifecycle per task |
| `src/steerme/watch.py` | Verifies read-only agent calls make zero file edits and leave `main` unmoved |
| `src/steerme/guard.py` | Test-tampering guard ensuring changes cannot pass gates by weakening existing tests |
| `src/steerme/gates.py` | Project check runner, evidence-bound review findings validator, and hard caps (rounds, review rounds, wall-clock time, optional token limits) |
| `src/steerme/secrets.py` + `keys.py` | Pre-storage secret scanner/redactor with deterministic HMAC fingerprinting via Windows Credential Manager |
| `src/steerme/records.py` + `log.py` | Gzip-compressed JSONL call records with SHA-256 checksums and rotated monthly operational logs |
| `src/steerme/backup.py` + `settings.py` | Automated daily SQLite online backup (7-day local rotation) + AES-256-GCM encrypted offsite sync |
| `src/steerme/lock.py` + `proc.py` | Single-runner per-change locking and bounded process-tree termination on timeout |
| `src/steerme/gh.py` + `newproject.py` | GitHub PR / private-repo automation and `steer init` project bootstrapping |

---

## Quickstart & CLI Usage

State is stored locally in `~/.steer/steer.db`. Requires Python 3.12+ and [`uv`](https://docs.astral.sh/uv/). (Encrypted secret/backup key storage currently targets Windows Credential Manager.)

```powershell
# Register an existing project or bootstrap a new one
uv run steer project add LAB agent-delivery-lab "C:/path/to/agent-delivery-lab"
uv run steer init my-service                              # creates folder, private GitHub repo, initial commit

# Open a typed change intake form and run through Prompt Factory -> Charter checkpoint
uv run steer new LAB --type feature "Add subtract"
uv run steer judge LAB-1                                  # Prompt Factory triage: clarity, size, risk, gaps
uv run steer judge LAB-1 --size L --risk high             # optional human override (persists across reruns)
uv run steer judge LAB-1 --note "Must also handle negative numbers."
uv run steer run LAB-1                                    # resume if stopped at a question or after an override

# Inspect and approve (or revise) the generated Charter
uv run steer show LAB-1
uv run steer approve LAB-1                                # freezes status, timestamp, hash, and Git commit
uv run steer reject LAB-1 "AC-2 must specify negative-number behavior"

# Run ad-hoc isolated read-only agent calls & inspect telemetry
uv run steer call LAB-1 "In two sentences: what does this project do?"
uv run steer call LAB-1 "And where are its tests?" --follow-up
uv run steer call LAB-1 "What would you check first?" --persona careful-reviewer
uv run steer status                                       # items waiting on human input
uv run steer changes
uv run steer stats --by stage                             # or: persona, session
uv run steer log --level warn
```

---

## Clean-Room Agent Isolation & Permission Matrix

`steer call` is strictly read-only. Across stages, each vendor harness is locked to the capabilities verified in integration tests:

| Harness | Read-Only | Edit Files | Commit & Push |
|---|---|---|---|
| **Claude Code, OpenCode** | Yes | Yes | Yes (`merge` and `force-push` blocked) |
| **Codex** | Yes | Yes (network disabled) | Disabled (`merge` cannot be isolated per call) |
| **Antigravity** | Yes | Disabled | Disabled (`merge` cannot be isolated per call) |

*(Note: Merge blocks guard against accidental agent actions rather than adversarial git flag escapes; isolated worktrees and PR branch protections enforce final repository boundaries.)*

Every agent call starts **clean**: no personal skills, plugins, hooks, MCP servers, auto-memory, or global user instructions are loaded. Only the target repository's own `AGENTS.md` / `CLAUDE.md` is visible.
- Dedicated isolated tool homes live under `~/.steer/tools/`.
- Pass `--persona personal` on ad-hoc calls when you explicitly want to compare clean-room behavior against your personal workstation setup.
- For **Codex** (which lacks a native flag to ignore user home configs), initialize its isolated home once if enabling a Codex persona:
  ```powershell
  $env:CODEX_HOME = "$HOME\.steer\tools\codex"; mkdir -Force $env:CODEX_HOME; codex login
  ```

---

## Encrypted Backups, Knowledge Base & Secret Safety

### Daily Local + AES-256-GCM Offsite Backup
On the first `steer` invocation each day, `steer.db` is backed up automatically:
1. **Local rotation:** Online SQLite backup into `~/.steer/backups/` (retains the latest 7 snapshots).
2. **Encrypted offsite sync:** Writes an **AES-256-GCM** encrypted database snapshot plus append-only call records into a local cloud-synced folder (e.g., Google Drive for Desktop—SteerMe never requires cloud OAuth tokens itself). The encryption key is stored in **Windows Credential Manager**.

```powershell
uv run steer config backup_folder "<path-to-synced-drive-folder>\SteerMe Backup"
uv run steer backup key                                   # print recovery key once for your password manager

# Disaster recovery on a new machine:
uv run steer backup restore "C:\restore-target\empty" --from "<path-to-synced-drive-folder>\SteerMe Backup"
```

### Optional Knowledge-Base Integration (`AIMEMS`)
Before `Prompt Factory` triages a change, SteerMe optionally queries [`ai-memory` (AIMEMS)](https://github.com/egera24/aimems) if available on `PATH` or configured via:

```powershell
uv run steer config ai_memory_command "<path-to-aimems>\.venv\Scripts\ai-memory.exe"
```

Recall is strictly **fail-open**: missing binaries, empty hits, or timeouts never block a pipeline run, and only hit counts and note paths (never raw query strings) are logged.

### Secret Redaction & Leak Audit
Every call record saved under `~/.steer/records/` passes through `secrets.py`, replacing detected tokens, environment secret values, and credential assignments with deterministic HMAC markers (`[SECRET masked: github-token #3f9a1c2e]`).

If you ever suspect a secret was exposed in a project file:
1. Run `uv run steer secret check` and paste the suspected secret (never echoed or persisted) to locate any matching call records or unmasked files.
2. Revoke and rotate the credential immediately at the issuing provider.
3. Remove the plaintext value from the target file (and clear third-party harness caches under `~/.claude/projects/`, `~/.local/share/opencode/`, or `~/.steer/tools/` if needed).

---

## Development & Testing

> **Windows Note:** If your workspace directory carries a restricted Windows integrity label, point `UV_PROJECT_ENVIRONMENT` outside the folder so Git's `sh` and `%TEMP%` remain writable during tests:

```powershell
$env:UV_PROJECT_ENVIRONMENT = "$env:LOCALAPPDATA\steerme-runtime\venv"
uv run pytest        # runs against real temporary Git repos; zero network/GitHub calls or live LLM spend
uv run ruff check .
```

All changes land on `main` via pull requests with green CI, an independent cross-vendor AI review, and human merge approval ([`RULES.md`](RULES.md)).

## License

MIT. See [LICENSE](LICENSE).
