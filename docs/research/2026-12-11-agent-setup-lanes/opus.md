# How much of each coding tool's personal setup SteerMe should use: research report

## Summary

The owner's hypothesis mostly holds, for stability, security and cost. For accuracy the evidence is mixed and the measured effects are small. Three findings matter most:

- **Unattended runs start close to clean by default.** Anthropic now recommends a "bare" mode for scripted Claude Code calls and plans to make it the default. GitHub's Copilot cloud agent configures MCP at the repository level, and repository servers cannot use personal secrets.
- **Instruction files have mixed effects.** Extra instruction files reliably cost more tokens and steps but do not reliably improve success. Many tools hurt most models. Distracting context degrades results.
- **You cannot cheaply prove a small accuracy gain.** Single runs vary by several percentage points even at temperature 0. Cost, time and consistency can be measured much more cheaply than accuracy.

My recommendation is option (c): a base that SteerMe defines, the project's own instruction file kept, and an explicit, versioned allow-list of named personal items for each stage.

I did not use the owner's knowledge-base MCP. It was not available in this session.

---

## 1. Professional practice: inherit the personal setup, start clean, or in between?

| System | Default for headless or pipeline runs | What docs recommend |
|---|---|---|
| **Claude Code `claude -p`** | Without `--bare`, it loads hooks, skills, subagents, MCP servers, auto memory and CLAUDE.md "as an interactive session would, including anything configured in… `~/.claude`" | "`--bare` is the recommended mode for scripted and SDK calls… and will become the default for `-p`." In CI, add `--bare` "so Claude Code starts without loading your hooks, auto memory, or `CLAUDE.md`." [1] |
| **Claude Agent SDK** | If `settingSources` is left out, it loads user, project and local settings. A change to load nothing by default was "briefly changed… and then reverted" [2] | "Isolation is especially important for CI/CD pipelines… where local customizations should not leak in" [2]. Some inputs are read even with `settingSources: []`: `~/.claude.json`, auto memory, and claude.ai connectors [3] |
| **Claude Code GitHub Action** | Runs on a fresh runner. Configuration comes from the repo CLAUDE.md plus the action's `claude_args`, `settings`, `plugins` and `mcp-config` inputs | "Define project standards in CLAUDE.md"; "Keep your CLAUDE.md concise, since Claude reads it on every run" [4] |
| **Codex `codex exec`** | Read-only sandbox by default. Loads `$CODEX_HOME/config.toml` and global plus project AGENTS.md | "Use `--ignore-user-config` when you need a run that doesn't load `$CODEX_HOME/config.toml`"; "set the least permissions needed" [5][6] |
| **GitHub Copilot cloud agent** | Ephemeral Actions or cloud environment defined in `copilot-setup-steps.yml`. MCP servers come from repository settings | "Repository-level servers cannot reference personal MCP server secrets"; "allowlist specific tools, preferably read-only tools" [7][8] |
| **OpenHands** | AGENTS.md "Full content is included in the initial system prompt." Personal skills in `~/.agents/skills/` do load, but "project skills override user skills" [9] | A layered setup with the project winning |
| **mini-SWE-agent / SWE-agent** | Deliberately minimal: "Does not have any tools other than bash"; "every step… just appends to the messages" [10]. SWE-agent runs entirely from YAML files given with `--config` [11] | Built as a reproducible baseline |
| **Aider** | Merges `.aider.conf.yml` from the home directory, the git root and the current directory. `--config <file>` "will only load the one config file" [12] | A single explicit file is possible |
| **OpenAI Agents SDK** | The agent is defined in code: `instructions`, `model`, `model_settings`, `tools`, `mcp_servers` [13] | No user-level config files mentioned on the page I opened |
| **OpenCode** | Merges global (`~/.config/opencode`), project and managed system config; "The system config overrides all of them" [14] | I could not verify a flag that turns off global config. Treat as UNVERIFIED |
| **Antigravity CLI** | Global rules come from `~/.gemini/GEMINI.md`. MCP comes from `~/.gemini/config/mcp_config.json` and `.agents/mcp_config.json` [15] | I could not verify headless flags or a way to relocate config. Treat as UNVERIFIED |

Not verified:
- **Cursor:** its cloud-agent doc URLs redirected to an unrelated domain, so I could not open them.
- **Devin, LangGraph, CrewAI:** not researched in primary sources. UNVERIFIED.

**Pattern:** hosted and CI systems start from a clean, repository-defined environment. Project instruction files are kept. Tools and MCP are explicitly allow-listed. Local CLIs default to inheriting everything, and their vendors now document ways to turn that off for automation.

## 2. Reproducibility: pinning, declarative setup, recording what was loaded

- **Clean environment per run.** Anthropic's evals guide says each trial should be "isolated" from a clean environment so that leftovers don't create correlated failures [16]. HAL, a large public agent leaderboard, used "a standardized evaluation harness" and published "all agent logs" [17].
- **Recording what was loaded, Claude Code.** The `system/init` stream event "reports session metadata including the model, tools, MCP servers, and loaded plugins," with `plugin_errors` and `mcp_server_errors` so CI can fail when something doesn't load [1]. This is the most direct record available.
- **Recording what was loaded, Codex.** It offers a plaintext log (`-c log_dir=…`) and suggests asking the agent to summarize its instructions [6]. That is weaker.
- **Config as code.** All the tools offer it:
  - Claude: `--settings`, `--mcp-config`, `--strict-mcp-config`, `--plugin-dir`, `--setting-sources`, `--append-system-prompt-file` [1][18]
  - Codex: profile files at `$CODEX_HOME/<name>.config.toml`, plus per-server `enabled`, `enabled_tools` and `disabled_tools` [19]
  - Aider: `--config` [12]
- **Hidden inputs.** Auto memory and `~/.claude.json` are read unless you disable or relocate them (`CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, `CLAUDE_CONFIG_DIR`) [3]. A fingerprint of SteerMe's own persona files alone does not cover these.
- **Standard telemetry.** The OpenTelemetry GenAI conventions have moved to a separate repository. I could not confirm the attribute names (for example a system-instructions attribute) or their stability, so treat those as UNVERIFIED.

## 3. Evidence on context, instructions and tools

**Instruction files: the studies disagree**

- **Gloaguen et al. (ETH, ICLR 2026)** [20]
  - Scope: SWE-bench Lite (300 tasks) and a benchmark of 138 tasks with developer-written files. Agents: Claude Code, Codex and Qwen Code.
  - Main result: "providing context files does not generally improve task success rates."
  - Accuracy: LLM-generated files changed success by about −0.5 to −2 points; developer-written files by about +2.4 points. Neither was statistically significant.
  - Cost: rose about 20–23%, with more steps.
  - Per model, developer files *lowered* Claude Code/Sonnet 4.5 from 73.2% to 70.3% but helped the others.
  - Advice: files "should only contain specific additional instructions beyond what is already available in the codebase."
  - Limitation: one run per setting.
- **Lulla et al. (2026)** [21]
  - Scope: Codex only, 10 repositories, 124 pull requests.
  - Result: with AGENTS.md, median runtime fell 28.6% and output tokens fell 16.6%, with "comparable task completion."
  - Limitation: the authors say the metrics "do not capture whether agent-produced changes are correct."
- **A third study** on categories of instructions found "the number of instructions alone does not determine token usage" [22].

So: concise, human-written project instructions are roughly neutral to slightly helpful. The direction of the cost effect depends on the study and the tool.

**Long and noisy context**

- Chroma tested 18 models. "performance grows increasingly unreliable as input length grows"; "Even a single distractor reduces performance" [23].
- Anthropic's context-engineering guide advises "the smallest set of high-signal tokens" and warns against "bloated tool sets" [24].
- Claude Code's own docs say extra features "add noise that makes Claude less effective; skills may not trigger correctly" [25].

**Many tools or MCP servers**

- **MCPVerse** [26]: "most models suffer performance degradation when confronted with larger tool sets." Claude 4 Sonnet held steady from the minimal ("Oracle") to the standard tool set (62.3 to 62.4) but dropped to 44.2 at maximum scale.
- **Anthropic** [27]: tool definitions reached "134K tokens before optimization." Tool Search raised Opus 4 tool-selection accuracy "from 49% to 74%." Claude Code now has tool search on by default, so idle MCP tools are cheap [25]. This explains why MCP servers are not the main token cost for this owner.

**Where sources disagree**

- Whether instruction files save or cost tokens: Codex study versus ETH study.
- Whether larger tool spaces hurt strong agentic models: MCPVerse finds some models gain at moderate scale.

**What this means for the owner's measurements (my inference)**

- For Claude Code, the user-level setup adds about 34,000 tokens per call (45,000 vs 10,800), roughly 76% of startup context. Most of it is not project knowledge.
- For Codex, the user config adds only about 2,200 tokens.
- Dropping the project's own file saves only about 2,400 tokens (10,800 vs 8,400). Keeping it is cheap.

## 4. Security and safety

- **Project files run code without trust prompts.** Without `--bare`, `claude -p` "runs the hooks in a project's `.claude/settings.json` and connects the MCP servers in its `.mcp.json`, even in a folder you've never trusted" [1]. A `-p` session shows neither the trust prompt nor the MCP approval prompt [28].
- **Reviewing the repo does not show every MCP server.** Servers can come from other scopes, connectors and plugins [28]. Anthropic "does not security-audit or manage any MCP server" [28].
- **Local MCP servers can run arbitrary code.** The MCP spec lists "Arbitrary code execution" for local servers and says clients should execute them "in a sandboxed environment with minimal default privileges" [29].
- **Tool descriptions can be attacked.** "Tool poisoning" hides instructions in tool descriptions. A "rug pull" changes a description after approval. Invariant Labs recommends that clients "pin the version of the MCP server and its tools" [30].
- **Credentials.** Codex warns: "Do not set `OPENAI_API_KEY`… as a job-level environment variable" where repo code runs [5]. Copilot keeps personal MCP secrets out of repository servers [8]. Copilot also notes that agents use MCP tools "autonomously and [do] not ask for approval" [8].
- **OWASP Top 10 for Agentic Applications 2026.** It exists, but the official page I opened only had the introduction [31]. Its supply-chain item (ASI04) and "least agency" principle are UNVERIFIED from primary text.

**What this means for SteerMe (inference):**
- **The knowledge-base server can write.** It exposes write tools (`write_note`, `revise_note`), and the owner's global instructions tell agents to "save proactively." A "read-only" SteerMe stage could therefore change the knowledge base through MCP even with file writes blocked, unless those tools are denied.
- **Hooks are code that runs outside SteerMe's permission model.** They run on every call.

## 5. Options and trade-offs

**(a) Full personal setup (today)**
- **Cost:** about 45,000 tokens at startup per Claude call (prompt caching may reduce the money cost; UNVERIFIED for this setup). Zero maintenance in SteerMe.
- **Helps:** the agent behaves like the owner's interactive sessions, with every skill and the knowledge-base server available.
- **Fails when:** a plugin or skill update, a new hook, a session-start note map, or auto memory changes behaviour silently between runs. Results become hard to compare. Hooks and MCP servers widen the attack surface, and knowledge-base writes can bypass a stage's role. Personal and SteerMe instructions can conflict; Claude's docs say "There is no hard precedence rule between levels" [3]. The knowledge-base server also duplicates SteerMe's own three-note injection.
- **Owner loses:** nothing in features, but gives up comparability and least privilege.

**(b) Fully SteerMe-defined, nothing personal** (`--bare` / `settingSources: []` / `--ignore-user-config`)
- **Cost:** about 8,400–10,800 tokens at startup. SteerMe has to maintain its own instructions.
- **Helps:** the most stable and auditable option, and the safest.
- **Fails when:**
  - A stage really needs a personal skill, such as a review checklist.
  - Practical caveat: bare mode "doesn't use your subscription login" and needs an API key [1]. That changes billing for a subscription user. The non-bare route (`--setting-sources project --strict-mcp-config`) avoids this [18].
  - In bare mode, hooks don't run even if supplied, so SteerMe can't use hooks as guardrails [1].
- **Owner loses:** personal conventions and know-how, unless they are copied into SteerMe or the repo.

**(c) Defined base plus an explicit allow-list of named personal items per persona or stage** *(recommended)*
- **Cost:** about 10,000–15,000 tokens. Moderate maintenance: one list per persona, reviewed when something changes.
- **Mechanisms per tool:**
  - Claude: `--setting-sources project`, `--strict-mcp-config --mcp-config <file>`, `--plugin-dir`, `--add-dir` for selected skills, `skillOverrides`, `Skill(name)` permission rules, `--disable-slash-commands` [1][18][32]
  - Codex: profile files, `mcp_servers.<id>.enabled_tools`, `skills.config` (seen in search snippets only, not on a page I opened, so UNVERIFIED) [19]
- **Helps:** stability, plus deliberate reuse of the items that earn their place.
- **Fails when:** an allow-listed item still points at a live, changing source (for example a skill folder the owner edits). Fix this by copying or pinning (option d). Each tool has different isolation switches and gaps, and some inputs are always read [3].
- **Owner loses:** un-curated, spur-of-the-moment additions.

**(d) Personal setup, snapshotted, versioned and fingerprinted**
- **Cost:** same tokens as (a). Low maintenance, plus hashing.
- **Helps:** changes become *visible*, and you can tie a regression to a change. The `system/init` event helps here [1].
- **Fails when:** visibility is not control. The setup is still large and noisy, and attack surface and knowledge-base write side effects remain. Hook output and MCP server behaviour are dynamic, so a hash of the config files does not capture them.
- **Owner loses:** little, but gains less.

**(e) Additional option: a SteerMe-owned tool home per persona**
- **How:** point each tool at a SteerMe-managed config directory (`CLAUDE_CONFIG_DIR` [3], `CODEX_HOME` [6]) that holds only curated, version-controlled items.
- **Fit:** this is how (b) or (c) can be implemented while keeping the tools' normal (non-bare) behaviour.
- **Caveat:** whether login or subscription credentials carry over to a relocated directory is UNVERIFIED. Test it.

**(f) Additional option: per-stage profiles**
- **What:** read-heavy stages (spec, plan, review) get a lean base. Only stages with demonstrated benefit get named extras.
- **Basis:** this follows the "minimal viable set of tools" advice [24] and Copilot's "preferably read-only tools" advice [8].

## 6. Keeping what is useful without the personal setup

- **Project instruction file:** keep it, but keep it short and specific. The evidence supports human-written, non-redundant content [20]. Claude's docs: "Keep CLAUDE.md under 200 lines" [25].
- **Curated context injection:** SteerMe's Prompt Factory with at most three knowledge-base notes is the explicit form of what the session-start hook and knowledge-base server do implicitly. It also matches "just-in-time" retrieval [24]. If a stage needs live lookup, expose a **read-only** knowledge-base server through `--mcp-config` / `enabled_tools`, with the write tools denied.
- **Named skills:**
  - Claude SDK `skills` option: "a list of skill names, or `[]`" [3]
  - Claude CLI: `skillOverrides` off or name-only, `Skill(name)` rules, `--plugin-dir` for one packaged plugin [18][32]
  - Subagents can preload named skills through a `skills:` field [25]
  - Codex: per-server `enabled_tools` [19]
- **Guardrails:** put them in SteerMe's permission flags, or in hooks SteerMe supplies, rather than in prose. Claude's docs: an instruction "is a request, not a guarantee" [25].

## 7. How to tell whether a change helped

- **Task set:** Anthropic: "20-50 simple tasks drawn from real failures is a great start." Grade "what the agent produced, not the path." Run multiple trials, and report pass^k for consistency [16].
- **Variance:** single-run pass@1 varies "by 2.2 to 6.0 percentage points." The standard deviation is above 1.5 points "even at temperature 0" [33]. "Detecting a 2% improvement… requires approximately 9 runs per agent" on a full benchmark [33]. Miller recommends paired comparisons and planning experiments for statistical power [34].
- **A practical design for SteerMe:**
  - Replay 20–30 past changes from fixed commits in fresh worktrees under each setup. Use the same model and persona, and the same tasks for both setups (paired).
  - Run 3–5 times per task.
  - Compare success, pass^k, tokens, time and variance across runs.
- **Rough estimate (mine):** 20 tasks × 5 runs can only detect differences in success of about 10–20 points. Token, cost and variance differences show up with far fewer runs.
- **Implication:** for a decision about stability, measure variance and cost directly. Do not wait for a statistically significant accuracy result.

## 8. Recommendation

**The hypothesis largely holds.** The case rests on stability, least privilege and cost, not on proven accuracy gains.

1. Adopt **(c), implemented as (e) where possible**:
   - Each persona runs without user-level settings, skills, plugins, hooks, MCP servers, auto memory or claude.ai connectors.
   - The project's own AGENTS.md / CLAUDE.md is kept.
   - For Claude: `--setting-sources project --strict-mcp-config`, `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, and connectors disabled. Use `--bare` only if API-key billing is acceptable.
   - For Codex: `--ignore-user-config` plus a SteerMe profile.
2. **Allow-list named items per stage.** Copy each one into SteerMe's repository, version it and hash it. Start with none. Add an item only after a replay shows it helps.
3. **Knowledge base:** rely on SteerMe's three-note injection. If any stage gets the knowledge-base server, make it read-only (write tools denied).
4. **Record what was loaded:** for every call, store the `system/init` model, tools, MCP and plugin lists (Claude) and the effective config (Codex) next to the persona fingerprint. Fail the call if something unexpected loads.
5. **Keep (a) as a named "personal" persona** for comparison, and run the replay comparison from section 7 once before switching.

**What would change this:**
- A paired replay showing the full setup meaningfully better (≥10 points) on the owner's own tasks, or a specific personal skill that consistently helps a stage. Then allow-list that skill; I would still not go back to (a).
- Relocating config or using bare mode turns out to break subscription login or raise costs a lot. Then use `--setting-sources` and strict MCP flags without bare mode.
- OpenCode or Antigravity offer no reliable way to exclude user config. Then pin a SteerMe-owned config directory for those tools, or use them less.

---

## Sources
1. [Run Claude Code programmatically](https://code.claude.com/docs/en/headless): "`--bare` is the recommended mode for scripted and SDK calls"
2. [Migrate to Claude Agent SDK](https://code.claude.com/docs/en/agent-sdk/migration-guide): "Isolation is especially important for CI/CD pipelines… where local customizations should not leak in."
3. [Use Claude Code features in the SDK](https://code.claude.com/docs/en/agent-sdk/claude-code-features): "Inputs such as managed policy settings and the global `~/.claude.json` config are still read."
4. [Claude Code GitHub Actions](https://code.claude.com/docs/en/github-actions): "Keep your `CLAUDE.md` concise, since Claude reads it on every run"
5. [Codex non-interactive mode](https://learn.chatgpt.com/docs/non-interactive-mode): "By default, `codex exec` runs in a read-only sandbox."
6. [Codex AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md): "Files closer to your current directory override earlier guidance."
7. [Copilot: customize the agent environment](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/coding-agent/customize-the-agent-environment): "ephemeral, single-use runners that are not reused for multiple jobs"
8. [Copilot: MCP and cloud agent](https://docs.github.com/en/copilot/concepts/agents/cloud-agent/mcp-and-cloud-agent): "Repository-level servers cannot reference personal MCP server secrets."
9. [OpenHands skills](https://docs.openhands.dev/overview/skills): "project skills override user skills, and user skills override public skills"
10. [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent): "Does not have any tools other than bash"
11. [SWE-agent configuration](https://swe-agent.com/latest/config/config/): "A configuration is represented in one or more `.yaml` files"
12. [Aider .aider.conf.yml](https://aider.chat/docs/config/aider_conf.html): "will only load the one config file"
13. [OpenAI Agents SDK: Agents](https://openai.github.io/openai-agents-python/agents/): "System prompt or dynamic instructions callback. Strongly recommended."
14. [OpenCode config](https://opencode.ai/docs/config/): "The system config overrides all of them."
15. [Antigravity CLI migration](https://www.antigravity.google/docs/cli/gcli-migration): "Servers are defined inside a standalone `mcp_config.json` profile."
16. [Anthropic: Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents): "20-50 simple tasks drawn from real failures is a great start."
17. [HAL (arXiv 2510.11977)](https://arxiv.org/abs/2510.11977): "a standardized evaluation harness that orchestrates parallel evaluations across hundreds of VMs"
18. [Claude Code CLI reference](https://code.claude.com/docs/en/cli-reference): `--strict-mcp-config`: "Skip the MCP servers configured in places such as `.mcp.json`, `~/.claude.json`, or a plugin"
19. [Codex config reference](https://learn.chatgpt.com/docs/config-file/config-reference): `enabled_tools`: "Allow list of tool names exposed by the MCP server."
20. [Evaluating AGENTS.md (arXiv 2602.11988)](https://arxiv.org/html/2602.11988): "providing context files does not generally improve task success rates"
21. [Impact of AGENTS.md on efficiency (arXiv 2601.20404)](https://arxiv.org/html/2601.20404): "the presence of AGENTS.md is associated with a lower median runtime"
22. [Agentic instruction categories (arXiv 2610.21421)](https://arxiv.org/abs/2610.21421): "the number of instructions alone does not determine token usage"
23. [Chroma: Context Rot](https://www.trychroma.com/research/context-rot): "Even a single distractor reduces performance relative to the baseline"
24. [Anthropic: Effective context engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents): "find the smallest set of high-signal tokens"
25. [Claude Code: Extend Claude Code](https://code.claude.com/docs/en/features-overview): "add noise that makes Claude less effective; skills may not trigger correctly"
26. [MCPVerse (arXiv 2508.16260)](https://arxiv.org/html/2508.16260v2): "most models suffer performance degradation when confronted with larger tool sets"
27. [Anthropic: Advanced tool use](https://www.anthropic.com/engineering/advanced-tool-use): "we've seen tool definitions consume 134K tokens before optimization."
28. [Claude Code security](https://code.claude.com/docs/en/security): "does not security-audit or manage any MCP server."
29. [MCP Security Best Practices](https://modelcontextprotocol.io/specification/draft/basic/security_best_practices): "Execute MCP server commands in a sandboxed environment with minimal default privileges"
30. [Invariant Labs: Tool poisoning](https://invariantlabs.ai/blog/mcp-security-notification-tool-poisoning-attacks): "Clients should pin the version of the MCP server and its tools"
31. [OWASP Top 10 for Agentic Applications 2026](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/): "identifies the most critical security risks facing autonomous and agentic AI systems"
32. [Claude Code skills](https://code.claude.com/docs/en/skills): "When you add allow rules, Claude isn't limited to the skills they name."
33. [On Randomness in Agentic Evals (arXiv 2602.07150)](https://arxiv.org/html/2602.07150v2): "standard deviations exceeding 1.5 percentage points even at temperature 0"
34. [Miller, Adding Error Bars to Evals (arXiv 2411.00640)](https://arxiv.org/abs/2411.00640): "measuring differences between two models, and planning an evaluation experiment"