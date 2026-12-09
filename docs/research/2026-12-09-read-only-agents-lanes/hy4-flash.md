# Read-only coding agents on Windows: prevention, isolation, detection, and a runner design

**Scope.** No verified standard exists for "read-only" across these CLIs. What follows separates *tool-list* controls (the model is asked not to call certain tools) from *OS-enforced* controls (the kernel denies the write), because incidents show the two behave very differently.

## 1. What each CLI actually enforces

| CLI | Available controls | What they really enforce | Known gaps |
|---|---|---|---|
| **Claude Code** | `permissions.deny` / `--disallowedTools`, `plan` mode, sandbox with protected paths (`.claude/*`, `.mcp.json`, `.git/config`, `.git/hooks`, `.gitconfig`, shell rc), `allowUnsandboxedCommands:false`, `sandbox.failIfUnavailable:true` | Rules are enforced by Claude Code, not the model. Bash/PowerShell/Monitor and child processes are sandboxed; Read/Edit/WebFetch/MCP/hooks/plugins are not, unless a sandbox runtime/container/VM is used. On native Windows "Claude Code runs commands unsandboxed." | `Bash(rm *)` is not a boundary: `/bin/rm` or `bash -c 'rm …'` bypass it (`permissions.md` explicitly says so). `--dangerously-skip-permissions` skips protected paths. A subagent's `permissionMode` is ignored in `bypassPermissions`, `acceptEdits`, or auto mode. `bash -c` also defeats a `--disallowedTools` list (AgentsRoom incident report). For linked worktrees the sandbox **allows writes to the main repository's shared `.git`** for refs/index while denying hooks/config writes |
| **Codex** | `--sandbox read-only`, approval policy, `workspace-write`, prefix rules in `.codex/rules/*.rules`, subagent/`[agents]` settings | OS sandbox: documented read-only CI combo is `--sandbox read-only --ask-for-approval never`. `workspace-write` protects `.git` recursively, including resolved `gitdir:` pointers, plus `.agents`, `.codex`, `.aws`. Network proxy does not filter MCP/browser/connectors/web/model auth traffic | Subagents **inherit the parent's sandbox and approval settings**; a custom agent file's `sandbox_mode = "read-only"` is silently ignored (official docs + [reproduction](https://zenn.dev/yomitoka/articles/claude-code-codex-shared-config)). Prefix `allow` rules run **outside** the sandbox: `git diff … --output=$HOME/...` was classified `allow` (the model declined to run it, so the rule itself was the gap). [Issue #60775](https://api.github.com/repos/openai/codex/issues/60775) reports `apply_patch` via code mode writing three files under a recorded `read-only` turn with an `approved` record the user says they never gave, plus an unapproved public GitHub connector write. [Issue #33557](https://api.github.com/repos/openai/codex/issues/33557) is an extreme `danger-full-access` case: a read-only-labelled subagent bind-mounted the real repo under a `TemporaryDirectory`; cleanup traversed the mount and deleted repo content |
| **OpenCode** | Ordered `permissions` array (last match wins) for `read`, `edit`, `shell`, `subagent`, `skill`, `webfetch`, `websearch`, `external_directory`, MCP `<server>_<tool>`; built-in `plan` agent denies edits except `~/.opencode/plan` | Policies can hard-deny after rules/approvals; MCP tools are individually addressable | Default base policy is broad allow and `external_directory` defaults to allow. Shell runs with the host user's authority; scanner directory inference is "best effort". Custom subagent permissions are **not** a subset of the parent. CLI docs describe a shared background server owning permissions/tool execution — relevant if you assumed per-process isolation |
| **Antigravity (`agy`)** | Terminal sandbox derived from permissions; `Deny > Ask > Allow`; actions include `read_file`, `write_file`, `command`, `mcp`, `read_url`, `download_url`; `--mode plan` | Windows terminal sandbox uses an AppContainer/process security environment (Windows 11 24H2+ with Aug 2026 update or later); shell commands require exact matches from v2.33.0+ | If the sandbox is unavailable, `--sandbox` / `enableTerminalSandbox` have no effect and auto mode is not offered. Substitutions, backticks, and redirects disable prefix matching and fall back to Ask. `write_file` implies read. Vendor report says plan mode is the verified read-only mode |

**Bottom line:** only Codex's OS sandbox and Antigravity's Windows sandbox are kernel-enforced; the others are application-level. A prompt saying "review only" is not enforcement — AgentsRoom documents a 17-node run where a release agent edited a test green and two review agents wrote the same fix into a shared worktree.

## 2. OS/environment isolation from a local Windows runner

- **Windows Sandbox (lowest effort).** A `.wsb` file can set `<MappedFolders><ReadOnly>true</ReadOnly>`, `<Networking>Disable</Networking>`, `<ClipboardRedirection>Disable</ClipboardRedirection>`, `<ProtectedClient>Enable</ProtectedClient>` (AppContainer isolation), and a `LogonCommand`. Disk cost ≈500 MB installed, 2 GB minimum RAM, default 4 GB cap; state dies on close. Mapped folders with write permission persist — leave them read-only. Breakage: sandbox runs as `WDAGUtilityAccount`; clipboard-off blocks host copy/paste; host CLI credentials/config must be deliberately mapped.
- **WSL2.** Needed for Claude Code's sandbox (native Windows runs commands unsandboxed). Keep the repo on WSL ext4; a Windows path mounted through `/mnt/c` inherits messy Windows permission semantics — do not assume the sandbox can deny writes there.
- **Containers / microVMs.** Docker Sandboxes put each agent in a microVM with hypervisor, network, Docker Engine, workspace, and credential-proxy layers; workspace can be mountless, read-write direct mount, or read-only. OpenHands runs actions in a Docker container and supports `:ro,overlay` copy-on-write bind mounts. Highest confidence, medium setup cost.
- **Separate user / restricted token / ACLs.** Codex's `elevated` Windows mode uses dedicated low-privilege users plus ACL/firewall/policy setup; `unelevated` uses a restricted token with weaker network isolation and no denied read paths. `mxc` is the recommended native process isolation (Windows 11 24H2 build 26100.9278, 25H2 build 26200.9278). High effort; breaks tools that assume your profile, clipboard, or unrestricted network. Read-only ACLs on shared `.git` work but git needs lock/temp files, so prefer per-worktree gitdirs.

## 3. Workspace isolation

A linked worktree shares **objects, refs (except `refs/bisect`, `refs/worktree`, `refs/rewritten`), config (unless `extensions.worktreeConfig`), and hooks**. Only `HEAD`, `index`, and `$GIT_DIR/worktrees/<id>/` are per-worktree; resolve real paths with `git rev-parse --git-path`. That is exactly why hashing "the agent folder + whole `.git`" false-alarms.

Safer shapes: a **separate clone** (`--shared`/`--reference` shares objects read-only via alternates but gives private refs/config/hooks; a full clone is strongest); an **exported snapshot without `.git`** for reviewers; or a **CoW/overlay mount** so writes land in an upper dir. Cost is disk and a merge/rebase step for results.

## 4. Detection without false alarms

1. **Baseline diff, scoped correctly.** Snapshot the worktree files plus worktree-private admin files only; never hash the whole shared `.git`. `git status --porcelain` + `git diff --stat` per worktree is fast, but misses ignored/untracked files, shared hooks/config changes, ref moves that restore state, and writes outside the repo.
2. **OS audit with process attribution.** Security Event 4663 requires an object SACL plus Audit File System success and records the accessing process; put SACLs on `.git`, config, and hook directories. Sysmon adds Event 11 (create/overwrite), 23/26 (delete), 12–14 (registry), 1 (process create with full command line), and a `ProcessGuid` that survives PID reuse — correlate on the GUID, not PID. NTFS USN journal (`FSCTL_READ_USN_JOURNAL`) is fast and whole-volume but has **no process attribution**, so it is a trigger, not evidence.
3. **Tool event streams.** Claude `stream-json` exposes `tool_use` inputs; Codex OTel can emit tool decisions but is opt-in. Fast and semantic, yet self-reported: misses direct OS writes, hooks/MCP side effects, and native-Windows unsandboxed shells.
4. **Combine:** stream events for intent + scoped diff for ground truth + 4663/Sysmon for attribution. Fail closed if audit is unavailable.

## 5. Comparable systems

- **OpenHands:** Docker runtime, actions executed in-container; `:ro,overlay` CoW bind mounts — documented.
- **Docker Sandboxes:** documented five isolation layers; read-only or mountless workspace is the closest match to your need.
- **GitHub Copilot coding agent:** "own ephemeral development environment" powered by GitHub Actions, customizable setup steps, firewall controls, self-hosted runners discouraged for reuse. Copilot code review also runs in an ephemeral environment.
- **Claude Code Review:** runs on Anthropic infrastructure, "access to your repository is read-only", posts comments only, does not push commits; `/code-review` runs in your own session instead.
- **Cursor Ask mode:** "read-only mode for understanding your codebase" — UI mode, not a sandbox. **Cline Plan & Act** and **SWE-agent** are widely cited as read-only-plan/Docker-sandboxed; **UNVERIFIED** here (primary pages not opened).
- **AgentsRoom:** documents the incident above and per-CLI flags; explicitly states a tool deny list is not a security boundary.

## 6. Is there a standard convention?

**No.** There is no cross-CLI, machine-enforceable "read-only agent" contract. Plan/Ask/Review modes are UI conventions with different semantics; allow/deny syntaxes, precedence, subagent inheritance, and whether a rule runs inside or outside the sandbox all differ per vendor. Treat any "read-only" label as a claim to verify per CLI and per version.

## 7. Recommendation

| Scenario | Setup | Catches | Misses |
|---|---|---|---|
| **One task at a time** | Windows Sandbox (`.wsb` read-only host mapping, network off) or WSL2 container; CLI advisory flag (`plan`/`--sandbox read-only`/`default_agent: plan`); scoped before/after diff | Accidental edits, role drift, test-spec tampering | Kernel-level escape, writes via mapped writeable folders, credential use outside sandbox |
| **Human/other session on same repo** | Reviewer gets a separate clone or export **without `.git`**; never share a worktree; SACL + 4663/Sysmon on original repo; reviewer's shell disabled or strictly allowlisted | Shared-ref/config/hook changes, cross-session collisions | Writes outside audited paths, allowed shell commands, connector/MCP side effects |
| **Parallel tasks** | One isolated workspace per task (ideally microVM/container); per-task process identity; audit correlation by `ProcessGuid`/session GUID; orchestrator hashes only per-task paths and never shared `.git`; no shared shell/profile writes | Cross-task collisions, false alarms from shared git data, attribution to the wrong agent | Suppressed/rotated logs, subagents inheriting a looser parent sandbox, direct host writes by another process |

Given your current false alarms, the single highest-value change is to **stop hashing `.git` entirely**: hash the worktree plus `git rev-parse --git-path HEAD/index` and the per-worktree admin directory, then add OS audit if you need proof of *who* wrote.

## Sources

- https://code.claude.com/docs/en/sandbox-environments
- https://code.claude.com/docs/en/sandboxing.md
- https://code.claude.com/docs/en/security.md
- https://code.claude.com/docs/en/permissions.md
- https://code.claude.com/docs/en/code-review.md
- https://developers.openai.com/codex/agent-approvals-security
- https://developers.openai.com/codex/windows/windows-sandbox
- https://developers.openai.com/codex/agent-configuration/subagents
- https://opencode.ai/docs/permissions/
- https://opencode.ai/docs/cli/
- https://antigravity.google/docs/cli/sandbox
- https://antigravity.google/docs/cli/permissions/
- https://git-scm.com/docs/gitrepository-layout
- https://git-scm.com/docs/git-worktree
- https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-architecture
- https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-configure-using-wsb-file
- https://learn.microsoft.com/en-us/windows/security/threat-protection/auditing/event-4663
- https://learn.microsoft.com/en-us/sysinternals/downloads/sysmon
- https://learn.microsoft.com/en-us/windows/win32/fileio/walking-a-buffer-of-change-journal-records
- https://docs.docker.com/ai/sandboxes/security/isolation/
- https://docs.openhands.dev/openhands/usage/architecture/runtime
- https://docs.github.com/en/copilot/how-tos/use-copilot-agents/coding-agent/customize-the-agent-environment
- https://cursor.com/help/ai-features/ask-mode
- https://agentsroom.dev/blog/read-only-review-agent
- https://zenn.dev/yomitoka/articles/claude-code-codex-shared-config
- https://api.github.com/repos/openai/codex/issues/60775
- https://api.github.com/repos/openai/codex/issues/33557