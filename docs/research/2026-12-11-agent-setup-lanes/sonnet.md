# SteerMe: how much of each agent's own setup to run with (research report, 2026-12-11)

## Summary

- **The hypothesis holds for stability and safety, but only partly for "better."** Vendor guidance for unattended runs is "start clean, then add back named items." No source I found says to run unattended agents on a developer's personal setup.
- **The accuracy evidence does not favour "nothing" either.** Short, developer-written project instructions and curated, focused skills help a little or a lot. Bloated, generated or unfocused context does not help, and it adds cost.
- **My recommendation is option (c) with (b) as the default, plus (d)-style fingerprinting always on.** Sections 5 and 8 give the detail.

## 1. Professional practice

**Claude Code (`claude -p`, Agent SDK, Actions)**
- Without `--bare`, `-p` loads what an interactive session would, including anything in `~/.claude` [1].
- `--bare` skips hooks, skills, commands, subagents, MCP servers, auto memory and CLAUDE.md. Anthropic calls it "the recommended mode for scripted and SDK calls that don't need hooks" and says it will become the `-p` default [1].
- Bare mode does not use OAuth or subscription login. It needs `ANTHROPIC_API_KEY` or an `apiKeyHelper` [1]. This matters if the owner runs on a subscription.
- You add context back explicitly with `--append-system-prompt(-file)`, `--settings`, `--mcp-config`, `--agents` and `--plugin-dir` [1].
- Finer controls exist [2]:
  - `--setting-sources` takes any of `user`, `project`, `local`.
  - `--strict-mcp-config` loads only the MCP servers you pass.
  - `--disable-slash-commands` turns off skills and commands.
- The GitHub Action runs on a fresh runner, so there is no personal `~/.claude`. Behaviour comes from the repo's CLAUDE.md, the `settings` input, `claude_args`, and plugins named in workflow inputs [7]. It advises: "Keep your `CLAUDE.md` concise, since Claude reads it on every run" [7].
- The `system/init` event reports the model, tools, MCP servers and loaded plugins, with error fields, so a run can state what it loaded [1].

**Codex CLI**
- `codex exec` defaults to a read-only sandbox and reuses saved CLI auth [3].
- `--ignore-user-config` skips `$CODEX_HOME/config.toml`. `--ignore-rules` skips execpolicy rules [3].
- Project config and project-defined MCP servers load only for trusted projects [3][4].
- `-c key=value` overrides any key, for example `mcp_servers.x.enabled=false` [4].
- Servers have `enabled`, `enabled_tools` (allow list) and `disabled_tools` (deny list) [5].
- UNVERIFIED: whether `--ignore-user-config` keeps auth working. Whether a global `~/.codex/AGENTS.md` is skipped is also UNVERIFIED, because that docs page returned 404.

**OpenCode**
- Config merges across global, project and `.opencode/` layers, with managed settings on top. "Settings that do not conflict are preserved" [26]. So user-level config leaks in by default.
- UNVERIFIED: any env var or flag that isolates it. The page did not document one.

**GitHub Copilot coding agent**
- Cloud sandboxes can take a personal dotfiles repo (personal instructions, skills, agents) and personal MCP servers. Sessions on GitHub Actions do not [6]. So personal setup is an explicit opt-in, per environment.

**Cursor background agents**
- UNVERIFIED. The search snippets say environment setup is committed in `.cursor/environment.json` and that cloud agents read AGENTS.md.
- My fetches of the Cursor docs redirected to another company's docs, so I do not cite them.

**Devin**
- Every session boots from a snapshot: "Every session starts from the same clean state" [23]. Blueprints are declarative YAML, labelled "Version controlled" and "Reproducible" [23].
- The page did not cover drift or version history.

**OpenHands**
- Repo-level `.openhands/` holds skills, a `setup.sh` that "will run every time OpenHands begins working with your repository", and hooks [24].
- The page said nothing on personal config or AGENTS.md.

**SWE-agent / mini-SWE-agent**
- mini-SWE-agent "Does not have any tools other than bash", with a linear message history, and is pitched as a baseline [22].
- It is bash-only and does not use the tool-calling interface at all. It is the extreme "SteerMe defines everything" design.

**Aider**
- `.aider.conf.yml` can sit in the home directory or the repo root [29]. I could not confirm load order or conventions-file handling (UNVERIFIED).

**Agent frameworks**
- OpenAI Agents SDK: configuration lives in code (`RunConfig`). Tracing is on by default and wraps agents, tools, handoffs and generations [25].
- LangGraph and CrewAI: not researched.

**Pattern.** Hosted and CI systems have no personal setup to inherit. They define the environment in the repo or in a blueprint and add things by name. SteerMe is unusual because it shares a machine with the owner's setup. That is why "inheriting" is a real question here.

## 2. Reproducibility

- Anthropic's infrastructure-noise study found a 6-point gap on Terminal-Bench 2.0 between the most and least generous resource setups (p<0.01). It recommends treating resource configuration as a controlled variable "like prompt format or temperature" and reporting it [13].
- Its warning: "A few-point lead might signal a real capability gap—or it might just be a bigger VM." [13] The same logic applies to "whatever the owner had installed that day."
- Run-to-run noise exists even when everything is pinned. On SWE-bench Verified, across 60,000 trajectories, single-run pass@1 varied by 2.2–6.0 points depending on which run you pick, with standard deviation above 1.5 points even at temperature 0 [14].
- A separate study of identical runs found repeat-run variation larger than the differences between agent/model pairings. It says to evaluate "as pairings, over repeated attempts" [15]. That was a different task domain (UNVERIFIED for coding generally).
- Snapshot-style environments (Devin [23], Cursor's committed environment file) are the practical form of "config as code."
- Recording "what was loaded":
  - Claude's `system/init` gives tools, MCP servers and plugins [1].
  - The OpenAI SDK traces agents, tools and generations [25].
  - I could not confirm the OpenTelemetry GenAI attribute list. The page I opened had moved.
  - I found no cross-vendor standard for a "loaded context manifest" (UNVERIFIED that none exists).
- Not researched: Nix and other hermetic-build tooling for agents.

## 3. Evidence on context, tools and skills

**Instruction files**
- Gloaguen et al. found context files "does not generally improve task success rates" and raise cost by over 20% on average [8].
- Detail from the paper (Python repos only, one sample per agent, small benchmark) [8b]:
  - LLM-generated files: about −0.5 points on SWE-bench Lite and about −2 on CTXbench.
  - Developer-written files: about +2.4 on CTXbench, not statistically significant against no file. They beat LLM-generated files by about 4 points (p=0.038).
  - Cost rose by up to about 19–23% in both cases.
  - Where repo docs were removed, LLM-generated files helped by about 2.7%.
  - Recommendation: short, non-obvious requirements only.

**Tools and MCP**
- Anthropic's example: five MCP servers with 58 tools used "approximately 55K tokens before the conversation even starts" [10].
- Anthropic says its Tool Search Tool lifted MCP-evaluation accuracy from 49% to 74% (Opus 4) and from 79.5% to 88.1% (Opus 4.5) [10]. This is vendor-reported.
- Anthropic's tool-design guidance: "Too many tools or overlapping tools can also distract agents" [11]. Its context-engineering post names "bloated tool sets" as a common failure and recommends a minimal viable set [12].
- RAG-MCP reports tool-selection accuracy of 43.13% against a 13.62% baseline, and over 50% fewer prompt tokens [27].
- Third-party tests (Stacklok, Arcade) reportedly found tool search accuracy far lower. I saw these only in search snippets, so they are UNVERIFIED. Results clearly depend on the test setup.

**Context length**
- Chroma's study of 18 models: "performance grows increasingly unreliable as input length grows" [9].
- It used deliberately simple synthetic tasks. The authors did not test real agentic work directly [9].
- Anthropic describes context as "a finite resource with diminishing marginal returns" [12].

**Skills**
- SkillsBench: curated skills raised average pass rate from 33.9% to 50.5%. Packages with at most three modules did better than larger bundles [16]. A search summary says self-generated skills gave no benefit (UNVERIFIED beyond the search summary).
- Vercel's evals point the other way on mechanism. A skill was never invoked in 56% of cases, and a compressed AGENTS.md docs index scored 100% against a 53% baseline [17]. This was a single vendor's own Next.js suite.
- This conflicts with the Gloaguen result on AGENTS.md. The likely reason is content: version-specific API docs versus generic repo overviews.

**Where sources disagree**
- Do context files help? Gloaguen says no. Vercel says yes, for targeted docs.
- How accurate is tool search? Anthropic and RAG-MCP report gains. Third parties report lower numbers (UNVERIFIED).
- Cold-start cost of `claude -p`: a dev.to author reports about 150,000 tokens [28], against the owner's own measurement of about 45,000. I would trust the owner's number. The dev.to figure is secondary and likely reflects a different setup.

**What is not measured.** I found no study of "personal user setup versus clean" for coding agents specifically. The evidence is indirect.

## 4. Security and safety

- **Hooks run with your environment.** "A hook process inherits the parent environment", and hooks also run inside subagents [19]. A user-level hook therefore sees whatever credentials SteerMe passes down.
- **Hooks fail open.** "On most events, when a hook fails or times out, Claude Code still carries out the action" [19]. The docs say to use the permission system, not hooks, for hard allow or deny [19].
- **Settings merge.** Hook entries merge across levels, and a project can override `disableAllHooks` [19]. Permission rules from user settings are still read even in bare mode [1].
  - My inference: a user-level allow rule or `PermissionRequest` hook could widen what a "read-only" step may do. Verify this against SteerMe's deny rules before relying on read-only.
- **Headless skips trust prompts.** Without `--bare`, `claude -p` runs a project's hooks and connects its `.mcp.json` servers "even in a folder you've never trusted", with no dialog [1]. The security page says the same for `-p` [20].
- **Configuration-based remote code execution.** Check Point reported CVE-2025-59536 and CVE-2026-21852. Repo-defined hooks, MCP servers and `ANTHROPIC_BASE_URL` could run commands or leak keys before the user consented. Anthropic has patched them [18]. The lesson for SteerMe is that config files in a worktree are executable. Treat third-party repos accordingly.
- **MCP is not vetted.** "Reviewing `.mcp.json` doesn't show every server a session can load", because user-scope servers, connectors and plugins add more [20]. Anthropic "does not security-audit or manage any MCP server" [20].
- **Codex.** Project-defined MCP servers "can run commands outside the sandbox". Use the least permissions needed, and set API keys inline per run, not at job level [3].
- **Prompt injection through tools.** I saw papers on MCP tool poisoning and "rug pulls" only in search results, so details are UNVERIFIED. The direction is consistent with the vendor guidance above: fewer, named, reviewed servers.

## 5. Options for SteerMe

| | Tokens (owner's numbers) | Maintenance | Helps | Fails when | Owner loses |
|---|---|---|---|---|---|
| **(a) Full personal setup** | ~45k Claude, ~18k Codex per call | None | Familiar behaviour, personal skills and KB tools available | Setup changes silently. Hooks or user allow rules alter behaviour or permissions. Metrics can't be compared across days | Nothing, but stability and comparability |
| **(b) SteerMe-defined, nothing personal** | ~8.4k Claude bare (loses project instructions), ~15.8k Codex | High: SteerMe must carry its own instructions, tool lists and skills per tool | Most stable. Safest. Cheapest. Matches vendor CI advice | Auth breaks (Claude `--bare` ignores subscription login [1]). Project conventions are lost. Per-tool config drift: Claude, Codex, OpenCode and `agy` each have different flags | Personal skills and conventions. KB tools, unless SteerMe pastes the content in, as it already does for ≤3 notes |
| **(c) Defined base + named allow-list per persona/stage** | ~10.8k Claude (project instructions kept). Each named item adds its own cost | Medium: a manifest per persona, plus per-tool translation | Stable by default. Useful items stay. Works with focused-skills evidence [16] | Allow-lists grow into (a). Items change underneath (a skill edit alters behaviour, unless pinned). Tools differ in per-item control: Claude has `Skill()` rules and `skillOverrides` [21], Codex has per-server tool lists [5], OpenCode is unclear (UNVERIFIED) | Auto-discovered conveniences. Ad-hoc experiments |
| **(d) Personal setup, snapshotted, versioned, fingerprinted** | Same as (a) | Medium: snapshot and version the owner's dir, tool by tool | Makes drift visible. Keeps everything | Visibility is not control. Snapshots contain secrets and hooks and need care. `-p` still loads whatever is on disk unless a copy is pointed to. Cross-tool snapshots are hard | Little, but the instability is only detected, not removed |

**Other options**
- **(e) Per-persona isolated home directory.** A generated config directory per persona or stage, built from the manifest in (c), with credentials referenced rather than copied. Claude has `--settings` and `--setting-sources`. Codex has `-c` and `--ignore-user-config`. OpenCode needs checking. Whether an isolated home keeps auth working is UNVERIFIED.
- **(f) Container or VM per run.** This is how Devin, Copilot and Cursor get a clean state. It gives the strongest isolation and a pinned toolchain, but it is heavy for a local single-user tool. A lighter version is a per-run worktree plus a minimal environment.
- **(g) Hybrid by stage.** Strict (b) for read-only, review and git/PR stages, where predictability and safety matter most. Allow-list (c) for edit stages, which gain most from conventions and skills.

## 6. Keeping what is useful if personal setup is left out

- **Project instruction file.** Short, developer-written, only non-obvious requirements [8b]. SteerMe's measured gap between the 10.8k and 8.4k configurations is mostly this file. Keep it.
- **Curated context injection.** SteerMe's Prompt Factory already does this with at most 3 KB notes. That makes the KB MCP server redundant in-run, and it keeps the injected content logged. The "focused beats full" results [9][16] support it.
- **Claude Code.** Add back:
  - named plugins with `--plugin-dir` [1];
  - servers with `--mcp-config` plus `--strict-mcp-config` [2];
  - custom agents with `--agents` [1];
  - persona text with `--append-system-prompt-file` [1].
  - Hide or deny individual skills with `skillOverrides` and `Skill(name)` rules [21]. Plugin skills ignore `skillOverrides` and are managed through `/plugin` [21].
- **Codex.** Per-server `enabled`, `enabled_tools` and `disabled_tools`, set through `-c` [4][5].
- **OpenCode.** An `instructions` list takes files, globs or URLs [26].
- **Skills versus passive docs.** Vercel found skills are often not invoked [17]. For must-know conventions, put them in the always-loaded file or the prompt. Use skills for explicit, action-type workflows.
- **Tool lists.** Fewer, distinct tools [11][12]. SteerMe already controls allow/deny per call.

## 7. Telling whether a change helped

- **Method.** Use a fixed task set, run both configurations on the same tasks with repeated runs, and report pass@1 with a confidence interval, plus pass@k and pass^k [14]. Control or report infrastructure: resources, time of day, versions [13].
- **How many runs.**
  - The authors of [14] say to use power analysis and do not give a single number. A search summary quoted about 9 runs for a 2-point gain and about 36 for 1 point. I could not confirm that (UNVERIFIED).
  - A different domain needed "tens to over a hundred" runs to separate agents [15].
  - My own estimate, using a standard two-proportion approximation: telling 60% from 75% success needs about 150 task-runs per arm, and 60% from 80% about 80. A paired design on the same tasks does somewhat better.
- **What this means for the owner.** Don't try to detect a 2-point accuracy difference between (a) and (c). You can't, with one person's volume. Judge on things you can measure cheaply:
  - input-token overhead per call, which is deterministic;
  - run-to-run variance of outcome and token use on the same task;
  - permission violations;
  - drift events, counted from fingerprints.
- **Replay.** The planned full step-by-step transcripts allow replay and diffing, but they don't make model output deterministic [14].

## 8. Recommendation

**Verdict.** "SteerMe defines what each agent uses" is right for stability, comparability and safety. It is not shown to give better accuracy. The evidence says curated and minimal beats both full-personal and empty.

**Do this**

1. **Default to option (c), built from (b).**
   - Claude: `-p --setting-sources project` (or `project,local`), `--strict-mcp-config --mcp-config <generated>`, `--settings <generated deny/allow rules>`, `--disable-slash-commands` or explicit `--plugin-dir` for named skills, and `--append-system-prompt-file <persona>`.
   - Codex: `--ignore-user-config` and `-c` overrides.
   - OpenCode and `agy`: find the isolation mechanism first. I could not verify one for either.
   - Use `--bare` only if the owner uses API-key billing. It breaks subscription login [1].
2. **Keep the project's own AGENTS.md or CLAUDE.md.** It is worth about 2.4k tokens and is the part with measured upside. Keep it short.
3. **Allow-list per persona, with a cap.** At most about 3 named skills and a few named MCP servers per persona. Pin each item (version or hash). Leave the KB MCP server off, since the Prompt Factory already pastes in the notes.
4. **Disable user-level hooks by default.** If a hook is wanted (for example a session logger), allow it by name. Don't use hooks as a safety gate; use permission rules and the sandbox [19].
5. **Always record the loaded context (the (d) idea).**
   - Fingerprint the Claude `system/init` tool, server and plugin lists [1].
   - Record the hash of each instruction file, skill and generated settings file.
   - Record CLI versions.
   - Record the first-call input tokens as an "overhead" metric.
   - Alert when a fingerprint changes for the same persona.
6. **Strict mode for read-only, review and git/PR stages.** Allow-list mode for edit stages. Treat worktrees of third-party repos as untrusted [18].
7. **Use a two-week trial, not a big benchmark.** Run the (a) and (c) configurations on 10–20 real tasks with 3 runs each. Compare token overhead, variance, permission violations and your own review verdicts. Do not claim an accuracy difference below about 15 points.

**What would change my answer**
- If a pilot shows (c) loses on outcomes you care about, and the missing piece is a specific personal skill or tool, add it to the allow-list. Don't go back to (a).
- If one tool cannot be isolated (OpenCode or `agy` may not support it), keep (d) for that tool and mark its metrics "less comparable."
- If the owner is on subscription-only auth and `--bare` or `--ignore-user-config` break login, use the `--setting-sources` route.
- If the owner's setup rarely changes, the stability gain shrinks and (d) alone would be defensible.
- If later evidence shows personal context helps on this owner's tasks, I would move toward (c) with a bigger list.

**Not covered.** Cursor (docs fetch redirected elsewhere), LangGraph, CrewAI, Aider conventions, Antigravity (`agy`), and OpenCode isolation flags.

## Sources

Pages I opened (quotes as returned by the fetch tool):

1. Claude Code headless docs — https://code.claude.com/docs/en/headless — "`--bare` is the recommended mode for scripted and SDK calls that don't need hooks"
2. Claude Code CLI reference — https://code.claude.com/docs/en/cli-reference — "Comma-separated list of setting sources to load (`user`, `project`, `local`)"
3. Codex non-interactive mode — https://learn.chatgpt.com/docs/non-interactive-mode — "By default, `codex exec` runs in a read-only sandbox."
4. Codex advanced config — https://learn.chatgpt.com/docs/config-file/config-advanced — "User and system layers remain separate and still load."
5. Codex MCP config — https://learn.chatgpt.com/docs/extend/mcp?surface=cli — "Set `false` to disable a server without deleting it."
6. GitHub Copilot coding agent concepts — https://docs.github.com/en/copilot/concepts/agents/coding-agent/about-coding-agent — "use a dotfiles repository to bring your personal instructions, skills, and custom agents"
7. Claude Code GitHub Actions — https://code.claude.com/docs/en/github-actions — "Keep your `CLAUDE.md` concise, since Claude reads it on every run"
8. Gloaguen et al., abstract — https://arxiv.org/abs/2602.11988 — "providing context files does not generally improve task success rates"
   - 8b. Same paper, full text — https://arxiv.org/html/2602.11988 — "Omit LLM-generated context files for now"
9. Chroma, Context Rot — https://www.trychroma.com/research/context-rot — "performance grows increasingly unreliable as input length grows"
10. Anthropic, Advanced tool use — https://www.anthropic.com/engineering/advanced-tool-use — "approximately 55K tokens before the conversation even starts"
11. Anthropic, Writing tools for agents — https://www.anthropic.com/engineering/writing-tools-for-agents — "Too many tools or overlapping tools can also distract agents"
12. Anthropic, Effective context engineering — https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents — "finite resource with diminishing marginal returns"
13. Anthropic, Infrastructure noise — https://www.anthropic.com/engineering/infrastructure-noise — "A few-point lead might signal a real capability gap—or it might just be a bigger VM."
14. Rabanser et al., On Randomness in Agentic Evals — https://arxiv.org/abs/2602.07150 — "single-run pass@1 estimates varied by 2.2 to 6.0 percentage points"
15. Identical Runs, Different Results — https://arxiv.org/abs/2609.33812 — "Agents and models should be evaluated as pairings, over repeated attempts"
16. SkillsBench — https://arxiv.org/abs/2602.12670 — "Skill packages with at most three modules performed better" (summary wording)
17. Vercel, AGENTS.md outperforms skills — https://vercel.com/blog/agents-md-outperforms-skills-in-our-agent-evals — "In 56% of eval cases, the skill was never invoked."
18. Check Point Research, Claude Code CVEs — https://research.checkpoint.com/2026/rce-and-api-token-exfiltration-through-claude-code-project-files/ — "Added a stronger warning dialog for untrusted project configurations"
19. Claude Code hooks docs (first ~100k characters) — https://code.claude.com/docs/en/hooks — "On most events, when a hook fails or times out, Claude Code still carries out the action."
20. Claude Code security docs — https://code.claude.com/docs/en/security — "reviewing `.mcp.json` doesn't show every server a session can load"
21. Claude Code skills docs (first ~100k characters) — https://code.claude.com/docs/en/skills — "Plugin skills are not affected by `skillOverrides`."
22. mini-SWE-agent — https://mini-swe-agent.com/latest/ — "Does not have any tools other than bash"
23. Devin environment docs — https://docs.devin.ai/onboard-devin/environment — "Every session starts from the same clean state."
24. OpenHands repository customization — https://docs.openhands.dev/modules/usage/prompting/repository — "will run every time OpenHands begins working with your repository"
25. OpenAI Agents SDK tracing — https://openai.github.io/openai-agents-python/tracing/ — "Each time an agent runs, it is wrapped in `agent_span()`."
26. OpenCode config — https://opencode.ai/docs/config/ — "Settings that do not conflict are preserved."
27. RAG-MCP — https://arxiv.org/abs/2505.03275 — "significantly cuts prompt tokens (e.g., by over 50%)"
28. dev.to, `claude -p` loads (secondary source) — https://dev.to/rulestack/claude-p-what-headless-claude-code-actually-loads-and-when-bare-is-the-right-call-182c — "Bare mode behaves the same on every machine" (summary wording)
29. Aider config — https://aider.chat/docs/config.html — "Most options can also be set in an `.aider.conf.yml` file"

Seen only in search snippets and not cited as fact: Stacklok and Arcade tool-search rebuttals, the 9-run and 36-run power figures, Cursor cloud-agent docs, SWE-agent's six-run variance claim, MCP tool-poisoning papers, and the SkillsBench self-generated-skills result.