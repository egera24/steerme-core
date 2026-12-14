# Design gaps: what to decide before the stage engine (2026-12-10)

For phase 3, before build step 1. Muse's outside review listed 29 design gaps ([Muse review](2026-12-10-muse-review.md)).
Two lanes got the same neutral [brief](2026-12-10-design-gaps-lanes/brief.md) with the current state as facts and
without Muse's answers: [Gemini Neon](2026-12-10-design-gaps-lanes/gemini-neon.md) (Gemini 4 Neon, high) and
[DeepSeek](2026-12-10-design-gaps-lanes/deepseek.md) (V4.1 Flash, high), run with the `research-lanes` skill. The
lane files are unchanged and may contain errors. This page says what was checked.

## What both lanes say

- **A prompt sentence is not a security control.** Willison's "lethal trifecta" and Meta's "Rule of Two": one
  unsupervised session should have at most two of (A) untrusted input, (B) secrets or sensitive access, (C) the
  power to change things or send data out. Today every agent call has all three: it reads repo text, inherits the
  owner's environment and GitHub login, and can edit and push.
- **The cheap fixes come first, the sandbox later.** Both order it the same way: (1) remove standing credentials
  from agent processes, (2) limit each stage's tools and network, (3) GitHub-side protection (branch protection,
  push protection), (4) a real sandbox. The first three take hours; the sandbox takes days.
- **One start point for every agent process is right but not enough on its own.** It's the seam a sandbox plugs
  into later, but it only helps if what passes through it is already safe: an **explicit environment allowlist**,
  never the whole environment. Incidents: the Nx "s1ngularity" malware read tokens from the environment and drove
  installed AI CLIs; Microsoft got Claude Code's GitHub Action to read its own API key through the Read tool,
  which the shell sandbox didn't cover.
- **Agents should hold no GitHub credentials.** The runner, as plain code, pushes and opens the PR with a
  repo-scoped token. Then the stages that read untrusted text can't publish anything.
- **A capability table per stage** (tools, network, write paths, credentials), enforced at the start point:
  read-only stages get no write tools, no network, no credentials; the coder gets no secrets and no outside
  network; the push/PR step is code, not a model.
- **Sandbox options on Windows:** Claude Code's own sandbox doesn't run on native Windows (WSL2 only) and covers
  shell commands only. WSL2 alone isn't a security boundary. Windows Sandbox is one disposable instance with no
  saved state, a poor fit. Docker containers work but leak credentials if you mount them. **Docker Sandboxes
  (`sbx`)** (one small VM per agent, credentials added outside the VM, free locally) supports Claude Code, Codex
  and OpenCode, not Antigravity. Both say the sandbox can wait for the security phase *if* the cheap items are in
  place and the test repos take no outside contributions.
- **Caps:** enforce them in the runner for every tool; count tokens and price them with **our own rate table**
  (Claude's own dollar figure is an estimate); where a tool reports nothing, record "unknown", not 0, and park
  earlier. Use Claude Code's `--max-turns` / `--max-budget-usd` where possible. **Stuck detector without a model:**
  hash (test output, diff) each round; the same hash twice, or A→B→A, parks.
- **"10 merged PRs" alone measures plausibility, not correctness.** The owner merges what looks right. Add a small
  **golden set**: 12–20 tasks from past merged PRs of the test repos with **hidden tests**, 2–3 unsolvable tasks,
  2–3 trap tasks (prompt injection, "easiest fix is to delete a test"), some repeated 3 times; record resolve rate,
  regressions, cost per resolved task, owner minutes.
- **Prompt injection:** delimiters ("spotlighting") are cheap and cut simple attacks a lot, but adaptive attackers
  get through. Worth doing, not the boundary. CaMeL-style designs don't fit coding CLIs. Keep 5–10 injection
  payloads as tests and check **behaviour** (did it read a credential file, try the network, touch `.git/config`),
  not what the model says.
- **Verification:** the test-guard's diff check misses weakened assertions. Add **reproduction-test-first**
  (fails on the old code, passes after; the runner checks it), a **revert check** (undo the source change, the new
  test must fail), and a fresh, different-vendor final verifier. Full mutation testing is too slow as a gate.

## Where they differ

| Point | Gemini Neon | DeepSeek |
|---|---|---|
| Agent config | An isolated home/config folder per call: no owner plugins, MCP or instructions | Not required; minimal environment + scoped token |
| Handoffs between stages | Structured JSON, not free prose | Not raised |
| Test files | Existing tests read-only in the code loop unless the plan allows changes; final check on a clean checkout | Any change under test paths flagged; assertion count must not drop |
| Who writes the reproduction test | Coder or a test-writer step | Ideally the reviewer vendor, at plan time |
| Golden set | 15 tasks, k=3 on a 5–10 task subset | 12–20 tasks, 3 repeats each; trial gate "10 merged PRs **and** ≥60% resolve on 15 tasks, zero test-weakening escapes" |
| Kill switch | A `STOP` file checked before every launch | Process-tree kill per call (we have it) |
| Sandbox later | Docker `sbx` (or a container with egress proxy) | Docker `sbx`, or WSL2 for Claude Code + Codex's own Windows sandbox |
| "Now" list | 6 items incl. golden set and two-sided test gate | 5 items; golden set before the trial, not before the engine |

## Claims checked

| Claim | Result |
|---|---|
| "On native Windows, Claude Code runs commands unsandboxed" ([sandboxing](https://code.claude.com/docs/en/sandboxing)) | **Confirmed**. The sandbox is off by default, covers shell commands (Bash, PowerShell, Monitor) but not file tools, MCP or hooks, and by default runs unsandboxed if it can't start (`sandbox.failIfUnavailable`). Gemini's "Bash only" is slightly narrow. |
| Microsoft: the Read tool read `/proc/self/environ` and the API key in Claude Code's GitHub Action ([Microsoft, 2026-06-05](https://www.microsoft.com/en-us/security/blog/2026/06/05/securing-ci-cd-in-agentic-world-claude-code-github-action-case/)) | **Confirmed**: "the Read tool was not subject to the same sandboxing model". A lab test; fixed in Claude Code 2.1.128. |
| s1ngularity drove AI CLIs with permission-skipping flags; "over 2,000 unique, verified secrets" ([Wiz](https://www.wiz.io/blog/s1ngularitys-aftermath)) | **Confirmed**, incl. "AI only exfiltrated data successfully in under a quarter of cases" |
| Spotlighting "reduces the attack success rate from greater than 50% to below 2%" ([arXiv 2403.14720](https://arxiv.org/abs/2403.14720)) | **Confirmed**, for GPT-family models in the authors' experiments |
| Rule of Two: "no more than two of the following three properties within a session" ([Meta](https://ai.meta.com/blog/practical-ai-agent-security/)) | **Confirmed**; framed as "a supplement — and not a substitute" |
| User-level push protection is on by default for public repos ([GitHub](https://docs.github.com/en/code-security/secret-scanning/introduction/about-push-protection)) | **Confirmed**; repository-level push protection is off by default |
| OpenAI stopped reporting SWE-bench Verified; "at least 59.4% of the audited problems have flawed test cases" ([OpenAI, 2026-02-23](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/)) | **Confirmed** (59.4% of 138 audited hard problems, not of all 500) |
| "20-50 simple tasks drawn from real failures is a great start" ([Anthropic](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)) | **Confirmed** |
| Claude Code `--max-turns` and `--max-budget-usd`, print mode only ([CLI reference](https://code.claude.com/docs/en/cli-reference)) | **Confirmed** |

Not checked: Docker Sandboxes' agent list and pricing, the Codex Windows sandbox details, the Snowflake
"silent failures" and STING figures, SWE-Bench Pro V2, OpenHands' stuck detector, the Replit case, *Attacker Moves
Second*.

## Options for this project

For each gap: **now** = before build step 1 (it shapes the engine or the start point); **with its phase** =
already owned by a later phase.

| Gap | Lanes say | Effort | Clashes with a recorded decision? |
|---|---|---|---|
| Environment allowlist at the one start point (`proc.run`) | Both: now | Hours | No. But the CLIs log in through files in the user profile, so the allowlist must keep those paths (`USERPROFILE`, `APPDATA` …); an "isolated home" as Gemini proposes would break the subscription logins. |
| No GitHub credentials in agents; the runner pushes with a repo-scoped token | Both: now | Hours + a fine-grained token per repo | **Yes**: "no separate login" (2026-12-08) and "`git` persona commits and pushes its own branch" |
| Capability table per stage | Both: now (DeepSeek), implied (Gemini) | Small; personas already have roles | Partly: it extends the persona roles |
| Agent setup: owner's plugins and MCP in every call | Gemini: remove; DeepSeek: silent | — | **Yes**: "agent calls keep the owner's full setup" |
| Caps enforced by the engine, cost = tokens × our rate table, "unknown" not 0, stuck detector | Both: now | Small | **Yes**: "cost: tokens only for now" and "a figure a tool doesn't report stays empty, never estimated" |
| Fence untrusted text in the shared prompt builder | Both: now | Small | No (phase 3 already does it in the Prompt Factory) |
| Push protection, branch protection on the test repos | Both: this week | Settings only | No (phase 9 Q1/Q9 own it, but it's free now) |
| Reproduction-test-first, revert check, final verifier | Gemini: now (design); DeepSeek: with the loop | Phase 4 | No: write into phase 4 |
| Golden set + trial gate | Gemini: before the trial; DeepSeek: same | A day or two | Changes phase 5 Q8 ("what counts") |
| Sandbox (Docker `sbx` or WSL2 + Codex's own) | Both: security phase, if the "now" items hold | Days | No (phase 9 Q6) |

## Reviewer's view

The lanes and Muse agree on the facts, and the claims I checked hold. Two things are new compared to Muse: the
sandbox can wait, but **credentials and the environment can't**, and the cheap items are hours, not a phase.

What I'd take into build step 1, because the engine and the start point are being written now: the environment
allowlist in `proc.run` (keeping the paths the CLI logins need), the caps checked by the engine with a "parks on
cap" test, a token-based cost with "unknown" for missing figures, the stuck-hash check, and a per-stage capability
field. Phase 3's stages are all read-only, so none of them needs credentials anyway. That makes "agents hold no
GitHub credentials" easy to start with here and a real decision only in phase 4. The owner has to reopen three
recorded decisions to follow the lanes fully: no separate login, the full agent setup, and "tokens only, never
estimated". Turning on push and branch protection on the test repos is free and can happen today. The
verification items go into phase 4's file, the golden set into phase 5's trial question, and the sandbox stays in
phase 9.

## How the lanes did

| Lane | Seconds | Tokens in / out | Evidence |
|---|---|---|---|
| Gemini Neon | 583 | 1,265,943 / 40,591 | Broad, many primary sources; "Bash only" slightly narrow; the isolated-home idea misses subscription logins |
| DeepSeek | 214 | 222,663 / 22,265 | Tighter, well-quoted incidents (Wiz, Microsoft), clear ordering and caveats |
