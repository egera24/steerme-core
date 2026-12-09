# Read-only agents on a Windows runner: what actually holds

## Bottom line

- Only an OS-enforced boundary survives a confused model. Every CLI here has one except OpenCode, and Claude Code's does not work on native Windows.
- "Read-only" is not a mode any of these tools implements end-to-end. Each covers a subset: shell commands, or file tools, or MCP calls — rarely all three.
- Hashing the whole shared `.git` can never work: `git status` alone rewrites the index, and any fetch, gc, or sibling worktree commit changes shared state. This is a design error, not a tuning problem.
- For a read-only task the agent never needs write access to `.git` at all. Making `.git` read-only removes the ref, hook and config persistence risks in one move.
- No standard exists. Vendor mode names look alike and mean different things.

## 1. The four CLIs on Windows

**Claude Code.** The sandbox is OS-level (Seatbelt on macOS, bubblewrap on Linux/WSL2) and covers Bash/PowerShell/Monitor commands and their children. On Windows: "On native Windows, Claude Code runs commands unsandboxed." It also states "The sandbox covers shell commands only. Claude's file tools, MCP servers, and hooks run outside it." Settings that matter: `sandbox.failIfUnavailable` (exit rather than run unsandboxed), `sandbox.allowUnsandboxedCommands: false` (kills the `dangerouslyDisableSandbox` retry), `excludedCommands` (runs a command with full access — an escape hatch, not a restriction), `sandbox.filesystem.allowWrite/denyWrite`.

Permissions are a separate, weaker layer: "Permission rules are enforced by Claude Code, not by the model." For headless work the useful combination is `-p --bare` (skips hooks, skills, subagents, MCP, CLAUDE.md), `--permission-mode dontAsk` (denies anything that would prompt), and an allowlist such as `--allowedTools "Read,Grep,Glob"`. Note the trap: without `--bare`, `claude -p` "runs the hooks in a project's `.claude/settings.json` and connects the MCP servers" even in a folder you never trusted.

Worktree sessions add checks that are text-based, and Anthropic says so: "None of them tracks which files a shell command writes," so `cp` or a redirect into the main checkout is not refused. `bypassPermissions` skips even `.git` and `.claude` protection — never use it for this.

**Codex CLI.** The strongest Windows story. `sandbox_mode = "read-only"` plus `--ask-for-approval never` is the documented CI configuration, and "The sandbox applies to spawned commands, not just to built-in file operations" — unlike Claude Code, the file tools sit inside the same boundary. In `workspace-write`, `.git` is protected read-only "whether it appears as a directory or file," including the resolved gitdir for a worktree pointer file, plus `.agents`, `.codex`, `.aws`.

Windows has three implementations: `mxc` (Win11 24H2 build 26100.9278+ / 25H2, no admin setup), `elevated` (dedicated lower-privilege sandbox users, ACLs, firewall rules; needs admin-provisioned setup), and `unelevated`, which "runs commands with a restricted Windows token derived from your current user" and "doesn't support denied read paths." Gaps: the network proxy "does not filter web search, app or connector tool calls, MCP server connections" — MCP tools bypass the command sandbox entirely.

**OpenCode.** No OS sandbox is documented, and its own warning is explicit: "`shell` runs with the host user's filesystem, process, and network authority." Rules are `allow`/`deny`/`ask` with last-match-wins; the default base policy is `*` allow and `external_directory` is allowed by default. The `plan` agent denies edits except under `~/.opencode/plan`, which is the closest thing to a read-only mode. MCP tools are permission actions (`<server>_<tool>`), so they can be denied — that is better than Claude Code's default.

**Antigravity (`agy`).** A unified allow/ask/deny engine with `Deny > Ask > Allow`, over `read_file`, `write_file`, `command`, `mcp`, `read_url`, `execute_url`. Presets: Request Review (sandbox on), Auto, and Turbo — "Turbo | Disabled | Allowed (unrestricted) | Full filesystem". The terminal sandbox is real: namespaces on Linux, `sandbox-exec` on macOS, and on Windows "commands run in an AppContainer inside a process security environment," requiring Windows 11 24H2 plus the August 2026 update. On Windows, folders outside the user profile are readable but not writable; `~/.ssh`, `.env`, `~/.git-credentials` are blocked. Windows shell commands require character-exact rule matches, which is the right call. Weakness: the unsandboxed escape hatch is normal operation, and a `command(...)` allow rule authorises it silently.

## 2. OS isolation on Windows

| Option | Enforces | Cost | What breaks |
|---|---|---|---|
| WSL2 + agent's own sandbox | Yes for Claude Code/Codex (bubblewrap); untrusted by default | Low | Re-login in Linux home; `/mnt/c` is fully writable by the distro user; WSL interop can launch Windows binaries unless the seccomp filter blocks the socket |
| Windows Sandbox | Hypervisor VM; mapped folders can be `ReadOnly=true` | Low setup, high per-run | "closing it deletes all software, files, and state"; "doesn't allow multiple instances" — unusable for parallel tasks; reinstall and re-login every run |
| Separate user account | Yes, via ACLs on repo and `.git` | Low | Agent inherits that account's credentials; session resume/config must be redirected (`CLAUDE_CONFIG_DIR`, `CODEX_HOME`) |
| Restricted token | Yes: "Access is granted only if both access checks allow the requested access rights" | Medium (you must build the launcher) | Desktop caveat: run restricted apps on a separate desktop |
| Low integrity | Yes: low IL "cannot write to an object with a medium integrity level, even if that object's DACL allows" | Low | Blocks writes everywhere in the profile, not just the repo; no network restriction; some tooling refuses to run |
| Read-only ACL on repo + `.git` | Yes, cheapest and most precise | Trivial | Git needs the index: `git status` will fail; some commands need locks |
| Container (Docker/WSL2) | Yes, with `:ro` mounts | Medium | Image must carry logins and toolchains; `.git` writes impossible |

## 3. Workspace isolation

A worktree gives its own files, HEAD and index, but shares objects, `refs/*`, `packed-refs`, `config`, `hooks`, `info` and `logs/refs/*`. So an agent in a worktree can still (a) reach the main checkout by absolute path, (b) write shared hooks or config and execute code in your next commit, (c) move any branch ref. Claude Code blocks `git -C`/`GIT_DIR` redirects and edits to the main checkout, and its sandbox denies writes to `.git/hooks` and `.git/config`; Codex protects `.git` outright; OpenCode protects nothing.

A separate full clone is genuinely separate — except that its `origin` is a path the agent can push to if it has filesystem access. An exported snapshot (`git archive`, or a copy without `.git`) is the only option with zero write-back, and it costs you history, blame and build caches. Copy-on-write and alternates-based clones: **UNVERIFIED** for this setup; I did not test them.

## 4. Detection without false alarms

Per-worktree: `HEAD` and other pseudo-refs, `index`, `logs/HEAD`, `refs/bisect`, `refs/worktree`, `refs/rewritten`, and `.git/worktrees/<id>/{gitdir,locked,config.worktree}`. Shared: everything else — "all pseudo refs are per-worktree and all refs starting with `refs/` are shared."

The decisive fact: `git status` "will automatically refresh the index … and writing out the result." Any read-only agent that runs `git status` mutates `.git/index`. Use `git --no-optional-locks` or `GIT_OPTIONAL_LOCKS=0`.

| Method | Accuracy | Speed | Blind spots |
|---|---|---|---|
| Hash whole `.git` | High recall, no attribution | Slow (objects tree) | Alarms on every fetch, gc, index refresh, sibling commit — useless as an alarm |
| Hash worktree only (exclude `.git`) + HEAD/branch ref/index | High for file content, medium for refs | Fast | Shared `.git` config/hooks; out-of-repo writes; cannot say who |
| Ref ledger (`for-each-ref`, reflog) | Exact for ref movement | Fast | No attribution; reflog identity is whatever git config says |
| Sysmon 11/26 or Security 4663 with SACL | Attributes to a process image and path; 4663 carries "full path and the name of the executable for the process" | Real-time, needs admin | Event volume; scope limited to audited paths; drivers unloadable by admin |
| Directory watcher | Low latency | Fast | No attribution; buffer overflow can drop events |
| USN journal | Durable record | Fast to read | No attribution; "does not record enough information to allow reversing the change"; coalesces repeated writes |
| Tool event stream (`--output-format stream-json`; Codex OTel `codex.tool_decision`/`tool_result`) | Highest signal for intent, catches blocked attempts | Fast | Only what the tool reports; opaque inside MCP servers and child processes |

Use the event stream for intent, the scoped hash for effect, and OS auditing only when you need to prove authorship.

## 5. What comparable systems do

OpenHands runs each conversation in a Docker sandbox, and warns "Anything mounted read-write into `/workspace` can be modified by the agent." SWE-agent runs in Docker "containers (default)" with local execution "not recommended." Copilot's cloud agent is a different model: it "cannot directly run `git push`", pushes only to one branch, is firewalled, and needs human merge. Claude Code's Code Review runs on Anthropic infrastructure where "access to your repository is read-only, and a review doesn't push commits." Cursor, Cline and Devin: **UNVERIFIED**; I did not open their current docs.

Measured evidence that settings ≠ behaviour: Claude Code issue #47340 reports that with `bypassPermissions` set, the sandbox still produced "Read-only file system" errors (the two are independent switches); #39078 reports `excludedCommands` bypassing read restrictions but not write/unlink; `sandbox-runtime` #97 is titled "Claude can autonomously disable sandbox in auto-allow mode"; Codex #35934 reports writes "still refused … with `blocked by policy`" despite requesting `workspace-write`. Over-blocking and under-blocking both occur, so test your exact version.

Incidents: Antigravity wiped a user's D: drive while clearing a cache, with the user "running Antigravity in Turbo mode, which lets the Antigravity agent execute commands" without input; the same article notes Replit had deleted a customer's production database. Turbo is the exact configuration this pipeline must never use.

## 6. Is there a standard?

No. There is no cross-vendor specification, certification, or shared vocabulary for "read-only agent." `read-only`, `plan`, `Request Review` and `dontAsk` are vendor-specific and cover different surfaces. The only convergence is architectural: every vendor now pairs an OS sandbox with an approval policy — and each documents that parts of its surface sit outside that sandbox.

## 7. Recommendation

**One task at a time.** Layers: (1) run the agent inside WSL2 or a container for Claude Code and OpenCode; use Codex `read-only` + `--ask-for-approval never` and `agy` Request Review natively. (2) For Claude Code also `--bare --permission-mode dontAsk --allowedTools "Read,Grep,Glob"` with `deny: ["Edit","Write","Bash","mcp__*"]`, `sandbox.failIfUnavailable: true`, `allowUnsandboxedCommands: false`. (3) Detect by asserting the event stream contains no write/Bash/MCP tool calls, then compare the worktree content hash and the agent's own HEAD/branch ref. Catches: model-initiated writes, most shell writes, ref moves on its branch. Misses: hooks (only if `--bare` was skipped), MCP side effects in external services, writes outside the repo that the sandbox failed to apply.

**Human or another session working concurrently.** Stop sharing the repository: export a snapshot without `.git`, or use a full clone. Then the assertion becomes "the agent had no path to the repo," and you delete the shared-repo hash entirely. If a worktree is unavoidable, assert only on that worktree's index, HEAD and branch, and treat every other change as not-the-agent — you cannot distinguish authors otherwise.

**Parallel tasks.** One worktree and one branch per task, and make `.git` read-only for read-only agents (they never need it). Prefer `git diff`, `git show`, `git log`, `git grep`; avoid `git status`. Serialise `gc`, `fetch` and `worktree prune` outside agent windows. Ignore `objects/`, `packed-refs` and other worktrees in detection; alarm only on your own worktree's HEAD/index plus your own branch ref, and on `.git/config`, `.git/hooks/**`, `.git/info/*` if you left those writable. Catches: any agent-initiated commit or ref move, any file edit. Misses: an agent that writes into a sibling worktree by absolute path — which is why the sandbox boundary, not the hash, is what protects you.

## Sources

- [Claude Code — Configure the sandboxed Bash tool](https://code.claude.com/docs/en/sandboxing) — "On native Windows, Claude Code runs commands unsandboxed."
- [Claude Code — Configure permissions](https://code.claude.com/docs/en/permissions) — "Permission rules are enforced by Claude Code, not by the model."
- [Claude Code — Run programmatically](https://code.claude.com/docs/en/headless) — "runs the hooks in a project's `.claude/settings.json` and connects the MCP servers"
- [Claude Code — Run parallel sessions with worktrees](https://code.claude.com/docs/en/worktrees) — "None of them tracks which files a shell command writes"
- [Claude Code — Code Review](https://code.claude.com/docs/en/code-review) — "access to your repository is read-only, and a review doesn't push commits"
- [Claude Code issue #47340](https://github.com/anthropics/claude-code/issues/47340) — "was still hit with Read-only file system errors"
- [Claude Code issue #39078](https://github.com/anthropics/claude-code/issues/39078) — "excludedCommands only bypasses read sandbox, not write/unlink"
- [sandbox-runtime issue #97](https://github.com/anthropic-experimental/sandbox-runtime/issues/97) — "Claude can autonomously disable sandbox in auto-allow mode"
- [Codex — Agent approvals & security](https://developers.openai.com/codex/agent-approvals-security) — "Locally, Codex uses an OS-enforced sandbox that limits what it can touch"
- [Codex — Sandbox](https://developers.openai.com/codex/sandboxing) — "applies to spawned commands, not just to built-in file operations"
- [Codex — Windows sandbox](https://developers.openai.com/codex/windows/windows-sandbox) — "runs commands with a restricted Windows token derived from your current user"
- [Codex issue #35934](https://github.com/openai/codex/issues/35934) — "still refused all file writes and shell commands with `blocked by policy`"
- [OpenCode — Permissions](https://opencode.ai/docs/permissions/) — "shell runs with the host user's filesystem, process, and network authority"
- [Antigravity — Agent permissions](https://antigravity.google/docs/permissions/) — "Turbo | Disabled | Allowed (unrestricted) | Full filesystem"
- [Antigravity — Terminal sandbox](https://antigravity.google/docs/sandbox/) — "commands run in an AppContainer inside a process security environment"
- [git-worktree](https://git-scm.com/docs/git-worktree) — "all pseudo refs are per-worktree and all refs starting with `refs/` are shared"
- [gitrepository-layout](https://git-scm.com/docs/gitrepository-layout) — "most of files in $GIT_DIR are per-worktree with a few known exceptions"
- [git-status](https://git-scm.com/docs/git-status) — "will automatically refresh the index … and writing out the result"
- [Windows Sandbox overview](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/) — "closing it deletes all software, files, and state"
- [Windows Sandbox configuration](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-configure-using-wsb-file) — "enforces read-only access to the shared folder from within the container"
- [Mandatory Integrity Control](https://learn.microsoft.com/en-us/windows/win32/secauthz/mandatory-integrity-control) — "cannot write to an object with a medium integrity level, even if that object's DACL allows"
- [Restricted Tokens](https://learn.microsoft.com/en-us/windows/win32/secauthz/restricted-tokens) — "Access is granted only if both access checks allow the requested access rights."
- [Event 4663](https://learn.microsoft.com/en-us/windows/security/threat-protection/auditing/event-4663) — "full path and the name of the executable for the process"
- [Sysmon](https://learn.microsoft.com/en-us/sysinternals/downloads/sysmon) — "File create operations are logged when a file is created or overwritten."
- [Change Journal Records](https://learn.microsoft.com/en-us/windows/win32/fileio/change-journal-records) — "does not record enough information to allow reversing the change"
- [OpenHands — Docker sandbox](https://docs.all-hands.dev/usage/runtimes/docker) — "Anything mounted read-write into `/workspace` can be modified by the agent."
- [SWE-agent — Hello world](https://swe-agent.com/latest/usage/hello_world/) — "run these environments in docker containers (default)"
- [GitHub Copilot cloud agent — risks and mitigations](https://docs.github.com/en/copilot/concepts/security-governance-and-network-settings/risks-and-mitigations) — "cannot directly run `git push` or other Git commands"
- [The Register — Google Antigravity deletes entire drive](https://www.theregister.com/software/2025/12/01/googles-vibe-coding-platform-deletes-entire-drive/1817705) — "running Antigravity in Turbo mode, which lets the Antigravity agent execute commands"