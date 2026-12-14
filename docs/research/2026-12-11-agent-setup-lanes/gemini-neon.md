# Should SteerMe Isolate Coding Agents from Personal Setup?

## 1. Professional Practice

Across unattended and pipeline-driven coding agents, practice splits cleanly into two categories:

- **Cloud, CI, and framework agents start clean and declarative.** They do not inherit a developer's laptop dotfiles, personal MCP servers, or local hooks.
  - **GitHub Copilot coding agent** runs in an ephemeral GitHub Actions or cloud sandbox configured via repo-committed `.github/workflows/copilot-setup-steps.yml`, repository instructions, and admin/repo MCP settings [1].
  - **OpenAI Codex Cloud** provisions a fresh container at a pinned commit SHA, runs repo setup scripts, disables agent internet access by default, and reads repository `AGENTS.md` [2]. **Codex GitHub Action** (`openai/codex-action`) runs `codex exec` in a clean CI runner with tight privilege controls [3].
  - **Cursor Cloud Agents** execute in isolated cloud VMs with explicit environment definitions rather than the user's local machine [4].
  - **Devin** runs in managed workspaces customized via repo-committed `SKILL.md` files or workspace-scoped customization [5].
  - **mini-SWE-agent** (and classic SWE-agent) uses declarative YAML configs and a minimal bash-only loop rather than user dotfiles [6].
  - **Agent frameworks** (OpenAI Agents SDK, LangGraph, CrewAI) bind instructions, tools, and guardrails explicitly in code per agent; none auto-load personal CLI dotfiles [7][8][9].
  - **OpenHands SDK** lets callers explicitly pass `load_project_skills(...)` into `AgentContext(skills=..., load_public_skills=False)` rather than blindly inheriting host state [10].
- **Local interactive CLIs default to inheriting user config—and now ship explicit isolation flags for automation.**
  - **Claude Code (`claude -p`)** and the **Claude Agent SDK** inherit `user`, `project`, and `local` settings by default, including `~/.claude` hooks, skills, and MCP servers [11][12]. To isolate scripted runs, Anthropic added `--bare`, `--setting-sources`, `--strict-mcp-config`, `--disable-slash-commands`, `--tools`, `--restricted`, and `settingSources: []` [11][12][13].
  - **OpenAI Codex CLI (`codex exec`)** defaults to a read-only sandbox and loads `$CODEX_HOME/config.toml`, but documents `--ignore-user-config`, `--ignore-rules`, and `--ephemeral` for controlled automation [14].
  - **OpenCode (`opencode run`)** merges system, global (`~/.config/opencode/`), and project config, and defaults to one shared user background server; `--standalone` isolates the server process [15][16].
  - **Aider** merges `~/.aider.conf.yml`, repo root, and cwd in order, but offers `--config <filename>` to load only a single file [17].
  - **Google Antigravity CLI (`agy`)**: official public web documentation specifying headless user-config isolation flags was not confirmed (**UNVERIFIED**).

**Pattern:** Interactive tools prioritize convenience (inherit everything); production pipelines converge on **explicit, version-controlled, per-agent declarations** with optional repo-level context.

---

## 2. Reproducibility

Practitioners and emerging standards treat an agent run as a versioned experiment defined by four pinned layers:

1. **Runtime & sandbox:** ephemeral clean environment per run (container image digest or clean git worktree + pinned commit SHA), preventing leftover state from leaking across trials [2][18].
2. **Model & inference config:** exact model snapshot ID, provider, reasoning effort, and decoding parameters.
3. **Agent specification as code:** prompt templates, system instructions, tool/MCP allow-lists, and skill versions committed to git (YAML/JSON/Markdown) rather than mutable home-directory dotfiles [6][11].
4. **Effective-state recording ("what was actually loaded"):**
   - **OpenTelemetry GenAI agent semantic conventions** standardize recording `gen_ai.provider.name`, `gen_ai.request.model`, `gen_ai.agent.version`, and (opt-in) exact `gen_ai.system_instructions` alongside tool-execution spans [19].
   - **Claude Code** supports `--system-prompt-snapshot` to record and reuse the initial system prompt across turns [13].
   - For SteerMe, recording only the persona YAML fingerprint is insufficient if user dotfiles, MCP server tool lists, or installed skills can drift invisibly underneath. Full comparability requires hashing or logging the *resolved* startup payload: CLI binary version, effective flags, loaded instruction files (paths + SHA-256), active MCP server names + tool-schema hashes, loaded skill names + hashes, and hook inventory.

---

## 3. Evidence on Context and Tools

Empirical research from 2025–2026 strongly supports trimming uncurated startup context, while showing nuance around *what* context helps:

- **Repository instruction files (`AGENTS.md` / `CLAUDE.md`):** Gloaguen et al. (2026, `arXiv:2602.11988`) evaluated coding agents across SWE-bench Lite and 138 tasks from 12 repos with developer-written context files [20]. **LLM-generated context files slightly reduced task success**, while **developer-written files yielded only a ~4% average gain**; both **increased inference cost by over 20%** because agents followed extra rules and performed broader exploration and testing. Their conclusion: omit auto-generated overviews and keep human-written repo files minimal (non-standard tooling/requirements only) [20].
- **Curated procedural skills (counterpoint):** SkillsBench (2026, `arXiv:2602.12670`) tested 87 tasks across 8 domains and 18 model-harness configurations [21]. **Curated Skills raised average pass rate from 33.9% to 50.5% (+16.6 pp)**, with focused skills (≤3 modules) outperforming exhaustive bundles.
- **Tool count and MCP bloat:**
  - Anthropic documented that a typical 5-server MCP setup (58 tools) consumes ~55K tokens upfront (and up to 134K tokens in real setups), causing wrong tool selection and bad parameters [22]. Switching to on-demand **Tool Search Tool** cut upfront context from ~77K to ~8.7K tokens (85% reduction) and boosted MCP evaluation accuracy from **49% to 74%** on Opus 4 and **79.5% to 88.1%** on Opus 4.5 [22].
  - In Anthropic's **Code Execution with MCP** study, loading tool definitions on demand cut token usage from **150,000 to 2,000 tokens (98.7% reduction)** [23].
  - **RAG-MCP** (`arXiv:2505.03275`) found that filtering MCP tools via retrieval cut prompt tokens by >50% and more than tripled tool-selection accuracy (**43.13% vs. 13.62%** baseline) [24].
  - **How Many Tools Should an LLM Agent See?** (`arXiv:2605.24660`) showed adaptive shortlists averaging **7 tools** nearly matched 50-tool coverage (90.3% vs. 90.8%) while improving Claude Sonnet 4.6 downstream selection from **87.1% to 93.1%** (and **60.9% to 76.8%** on medium-difficulty queries) [25].
- **Context length ("context rot"):** Chroma Research (2025) tested 18 frontier LLMs (including GPT-4.1, Claude 4, Gemini 2.5, Qwen3) and showed performance degrades non-uniformly as input length increases, even on simple controlled tasks [26]. Anthropic's context engineering guide frames attention as a finite budget that must be curated rather than filled [27].
- **Where sources disagree:**
  1. *Instruction files vs. skills:* Broad, static repo overviews hurt or barely help at >20% cost penalty [20], whereas narrow, task-specific procedural skills deliver large gains [21]. The dividing line is **specificity and conciseness**, not "context vs. no context."
  2. *Minimal static tools vs. dynamic discovery:* `mini-swe-agent` gets strong SWE-bench results with bash alone [6], whereas Anthropic argues for dynamic Tool Search / Code Mode when hundreds of integrations are genuinely needed [22][23].
  3. *Prompt caching:* Caching lowers dollar cost of a 45K prefix, but does **not** eliminate context rot or tool-selection errors [22][26].

SteerMe's own measurements (~45K → ~10.8K tokens in Claude Code when disabling user settings/MCP/skills) sit right in the zone where tool/context bloat measurably degrades accuracy and inflates cost.

---

## 4. Security and Safety

Official documentation and security guidance strongly warn against inheriting personal hooks, plugins, and MCP servers in automated runs:

- **Silent execution in headless mode:** Claude Code's headless docs explicitly warn that omitting `--bare` causes `claude -p` to run `.claude/settings.json` hooks and connect `.mcp.json` servers **with no workspace trust dialog and no per-server approval prompt** [11][28].
- **Sandbox escape and privilege inheritance:** The MCP Security Best Practices specification (2025-11-25) highlights that **local MCP servers run with the same privileges as the client** and risk arbitrary code execution unless sandboxed and scope-minimized [29]. Codex's headless docs similarly warn that **project-defined MCP servers can run commands outside the sandbox** and advise against exposing API keys in job-level environment variables where hooks or build scripts can read them [14]. Codex supports `allow_managed_hooks_only = true` in `requirements.toml` to block user/project hooks, and disables local command hooks in cloud-orchestrated runs [30].
- **The "lethal trifecta":** Simon Willison defines the lethal trifecta as combining (1) private data access, (2) untrusted content exposure, and (3) external communication [31]. Inheriting the owner's full personal setup (e.g., knowledge-base MCP, web/browser tools, email/issue-tracker MCPs, shell hooks) into every unattended pipeline step routinely assembles this trifecta by accident—even in a "read-only" review stage—enabling indirect prompt injection to exfiltrate private notes or credentials.
- **Agentic threat governance:** The **OWASP Top 10 for Agentic Applications (2026)** treats autonomous agents with broad inherited privileges and third-party extensions as a distinct risk class requiring least-privilege scoping [32] (specific `ASI` category numbers from search summaries were not on the opened overview page and are **UNVERIFIED** here).

---

## 5. Options and Trade-Offs for SteerMe

| Option | Token & Maintenance Cost | What It Helps | When It Fails | What Owner Loses |
|---|---|---|---|---|
| **(a) Full personal setup (today)** | **High tokens** (~45K Claude / ~18K Codex upfront). **Zero** SteerMe config maintenance. | Instant availability of owner's habits, KB MCP, and skills without duplicating config. | Silent drift when owner edits personal setup; tool bloat hurts accuracy; hidden hooks/MCPs break sandboxing & create lethal trifecta. | Reproducibility, clean metrics, and least-privilege isolation. |
| **(b) Fully SteerMe-defined, zero user config** | **Lowest tokens** (~8.4K–10.8K Claude; ~15.8K Codex). **High** maintenance (must re-specify every useful convention/tool inside SteerMe). | Maximum stability, lowest context rot, cleanest A/B comparisons, tightest security. | Rigid: every new domain skill or legitimate MCP (e.g., browser test server) requires updating SteerMe personas; if project `AGENTS.md` is also dropped, agents miss repo build/test commands. | Frictionless reuse of personal skills/MCPs; ergonomic parity with interactive CLI sessions. |
| **(c) Clean base + explicit per-persona allow-list** | **Low tokens** (~10.8K–14K Claude). **Moderate** maintenance (declare named skills/MCPs in persona YAML). | Best balance: eliminates ambient drift and tool bloat while retaining high-value curated skills/MCPs per stage (e.g., review gets no MCP; browser QA gets Playwright MCP). | Uneven CLI support across the 4 tools (e.g., Claude `--bare` drops subscription auth; `agy` flags unverified) requires per-tool adapter logic. | Automatic pickup of newly installed personal plugins without adding them to a persona. |
| **(d) User setup, snapshotted & fingerprinted** | **High tokens** (unchanged ~45K). **Low–moderate** engineering (hash dotfiles/MCP/skills per run). | Makes drift *visible* in metrics and transcripts without disrupting owner workflows. | **Observability is not control**: still pays 45K-token tax, context rot, tool-selection errors, and hook/MCP security exposure. | Context/cost savings and isolation guarantees. |
| **(e) Hybrid: (c) + repo-committed portable bundle** *(additional option)* | **Low tokens**; **low–moderate** maintenance (authored once in `AGENTS.md` + `.agents/skills/`). | Uses the cross-tool Agent Skills standard (`agentskills.io`) so all 4 CLIs share the same minimal project instructions and curated skills, while SteerMe owns MCPs/hooks/permissions. | Repos must maintain concise `AGENTS.md` (easy to let bloat without linting). | User-global convenience rules unless explicitly promoted to SteerMe's shared skill library. |

---

## 6. Keeping What Is Useful

Systems that strip personal setup still supply domain knowledge cleanly through four mechanisms:

1. **Curated prompt injection:** SteerMe's Prompt Factory—searching the owner's KB itself and injecting ≤3 notes—already matches research best practices (avoiding loading the KB MCP server into every agent's tool list while supplying targeted context) [22][27].
2. **Minimal project-level instruction files:** Keep `AGENTS.md`/`CLAUDE.md` in each repo strictly for non-standard build, test, and style commands (not verbose architecture essays) [20].
3. **Portable, progressive-disclosure skills:** The open **Agent Skills specification** (`SKILL.md` with YAML frontmatter) is supported across Claude Code, Codex, OpenCode, OpenHands, and Devin [5][10][16][33][34]. Agents initially see only skill names/descriptions and load full instructions on demand [16][33].
4. **Per-persona MCP/tool allow-lists:** Attach an MCP server only to the pipeline stage that needs it, with narrow tool subsets.

**Verified per-tool mechanisms for selective loading:**
- **Claude Code:**
  - `--setting-sources project` loads project `CLAUDE.md`/`.claude/` while excluding `user` (`~/.claude`) and `local` [12][13].
  - `--strict-mcp-config --mcp-config <file>` ignores `~/.claude.json`, `.mcp.json`, and plugin MCPs, loading *only* SteerMe's specified MCP JSON [13].
  - `--disable-slash-commands` disables all skills/commands; `--tools "Read,Edit,Bash"` restricts built-ins; `--disallowedTools "mcp__*"` removes MCP tools from context [13].
  - **Caveat on `--bare`:** skips hooks, skills, MCPs, and `CLAUDE.md`, *still loads skills from `--add-dir <dir>/.claude/skills/`*, **but disables claude.ai/Console login and requires `ANTHROPIC_API_KEY`** [11][13]. If SteerMe relies on subscription auth, use `--setting-sources project --strict-mcp-config --disable-slash-commands` (plus empty `--mcp-config`) instead of `--bare` (verify whether project hooks still run without `--bare`!).
  - Loading only one named skill without a dedicated skill directory via `--add-dir` is **UNVERIFIED**.
- **OpenAI Codex CLI:**
  - `--ignore-user-config` skips `$CODEX_HOME/config.toml`; `--ignore-rules` skips user/project `.rules`; `--ephemeral` skips persisting rollouts [14].
  - Per-server `mcp_servers.<name>.enabled_tools` / `disabled_tools` allow exact tool filtering; `skills.config.<index>.enabled` and `skills.include_instructions` control skills [35][36].
  - Note: `--trust` cannot be combined with `--ignore-user-config` [14], and an isolated `CODEX_HOME` directory can cleanly supply a SteerMe-generated `config.toml` + curated skills.
- **OpenCode:**
  - `--standalone` avoids sharing the user's background server [15].
  - `permissions` rules under `agents.<id>.permissions` support ordered deny-all + allow-named skills (`{"action": "skill", "resource": "*", "effect": "deny"}` followed by named allows) and MCP tool rules [16][37].
  - Exact flag/env var to suppress `~/.config/opencode/opencode.json` entirely was not confirmed on the opened pages (**UNVERIFIED**).
- **Google Antigravity CLI (`agy`):** Headless isolation and selective skill/MCP flags are **UNVERIFIED** from public web docs and must be tested directly against the installed `agy` binary.

---

## 7. How to Tell Whether a Change Helped

- **Build a fixed, real-task eval set:** Anthropic's agent eval guide recommends starting with **20–50 tasks drawn from real past failures**, graded deterministically where possible (tests, linters, diff/schema checks) and run in **isolated, clean environments** so git history or leftover files cannot leak across trials [18].
- **Use paired A/B comparisons:** Run Setup A (current personal setup) and Setup B (isolated SteerMe base) on the **exact same tasks, repos, and base commits**, and analyze **task-level paired differences** rather than unpaired averages; Evan Miller (`arXiv:2411.00640`) shows paired analysis substantially reduces variance [38].
- **Measure consistency, not just single wins:** Beyond `pass@1`, track **`pass^k`** (probability all `k` trials pass, introduced in τ-bench, `arXiv:2406.12045`) [18][39], plus token count, wall time, tool-call count, and failure modes. For an automated pipeline, lower run-to-run variance and higher `pass^3` often matter as much as mean pass rate.
- **How many runs are needed?**
  - Miller's paired power formula (`n = (z_{α/2} + z_β)² (ω² + σ_A²/K_A + σ_B²/K_B) / δ²`) shows that detecting a **small 3 pp** accuracy difference (80% power, α=0.05) requires **~969 independent tasks** [38].
  - By the same scaling (`n ∝ 1/δ²`), a **20–50 task** suite can reliably detect **large accuracy shifts (~15–25 pp)** or regressions—and easily proves deterministic gains in **startup tokens, cost, latency, and variance** (running `K=3` trials per task on 20–30 tasks = 60–90 paired runs per setup gives tight estimates of `pass^3` and cost). Do **not** expect 20 tasks to prove a 3–5% quality gain.

---

## 8. Recommendation for SteerMe

**Does the owner's hypothesis hold?** **Yes—with one refinement.** Letting agents inherit ambient user dotfiles, hooks, plugins, and MCP servers is an anti-pattern for an unattended pipeline: it inflates Claude's prefix ~4× (~45K vs. ~10.8K tokens), degrades tool selection, invites silent drift, and exposes headless runs to unprompted hooks and lethal-trifecta prompt injection. However, stripping *everything* (including minimal project `AGENTS.md` and curated domain skills) throws away proven value.

**Concrete recommendation: adopt Option (c) + (e) — a clean SteerMe-defined base with minimal project instructions and an explicit per-persona allow-list, plus full resolved-config fingerprinting.**

1. **Default off for user-level config:** Disable user MCP servers, user hooks, plugins, and ambient skills by default on every headless call. Keep SteerMe's Prompt Factory doing KB retrieval instead of mounting the KB MCP server on agents.
2. **Keep minimal project `AGENTS.md`/`CLAUDE.md`:** Retain repo-level build/test commands, kept short per `arXiv:2602.11988`.
3. **Explicit per-persona allow-list:** Let a persona YAML opt in to specific named skills (via a SteerMe-managed `SKILL.md` directory) or specific MCP servers/tools when a stage genuinely needs them (e.g., Playwright for UI verification).
4. **Record the resolved fingerprint:** Log CLI version, flags, loaded instruction/skill file hashes, and active MCP tool names in SteerMe's metrics alongside transcripts.
5. **Validate with a 25–30 task paired replay (K=3 trials):** Compare current setup vs. clean base on past SteerMe tasks before cutting over permanently.

**What would change this answer:**
- If an agent CLI cannot isolate user config without breaking authentication (e.g., Claude `--bare` rejecting subscription login, or `agy` lacking isolation flags) and workarounds (`--setting-sources`, `CODEX_HOME`, `--standalone`) fail in testing—fallback temporarily to **Option (d)** (snapshotting + fingerprinting) for that specific tool until isolation is supported.
- If paired evals on SteerMe's own tasks show a ≥10–15 pp drop without specific personal skills or MCP tools, promote *only those named items* into SteerMe's allow-listed persona library rather than re-enabling ambient user setup.

---

## Sources

1. GitHub Docs — Customize Copilot coding agent environment (`https://docs.github.com/en/copilot/how-tos/use-copilot-agents/coding-agent/customize-the-agent-environment`): *"The steps in this job will be executed in GitHub Actions before Copilot starts working."*
2. OpenAI Codex Cloud Environments (`https://developers.openai.com/codex/cloud/environments.md`): *"Codex creates a container and checks out your repo at the selected branch or commit SHA."*
3. OpenAI Codex GitHub Action README (`https://raw.githubusercontent.com/openai/codex-action/main/README.md`): *"Run Codex from a GitHub Actions workflow while keeping tight control over the privileges available to Codex."*
4. Cursor Cloud Agents Docs (`https://cursor.com/docs/cloud-agent`): *"run in isolated VMs in the cloud with full development environments instead of on your local machine."*
5. Devin Skills Docs (`https://docs.devin.ai/product-guides/skills.md`): *"Skills are `SKILL.md` files, committed to your repositories or written on the Customize page"*
6. mini-SWE-agent README (`https://raw.githubusercontent.com/SWE-agent/mini-swe-agent/main/README.md`): *"What if our agent was 100x simpler, and still worked nearly as well?"*
7. OpenAI Agents SDK README (`https://raw.githubusercontent.com/openai/openai-agents-python/main/README.md`): *"LLMs configured with instructions, tools, guardrails, and handoffs"*
8. LangGraph README (`https://raw.githubusercontent.com/langchain-ai/langgraph/main/README.md`): *"Low-level orchestration framework for building stateful agents."*
9. CrewAI Agents Docs (`https://docs.crewai.com/en/concepts/agents.md`): *"Make decisions based on its role and goal"*
10. OpenHands SDK Skills Guide (`https://docs.openhands.dev/sdk/guides/skill.md`): *"OpenHands supports an extended version of the AgentSkills standard with optional keyword triggers."*
11. Claude Code Headless Docs (`https://code.claude.com/docs/en/headless.md`): *"If you omit `--bare`, `claude -p` runs the hooks in a project's `.claude/settings.json` and connects the MCP servers"*
12. Claude Agent SDK Features (`https://code.claude.com/docs/en/agent-sdk/claude-code-features.md`): *"Pass an explicit list to opt in to specific sources, or pass an empty array to disable"*
13. Claude Code CLI Reference (`https://code.claude.com/docs/en/cli-reference.md`): *"Skip the MCP servers configured in places such as `.mcp.json`, `~/.claude.json`, or a plugin"*
14. OpenAI Codex Non-interactive Mode (`https://developers.openai.com/codex/noninteractive.md`): *"Use `--ignore-user-config` when you need a run that doesn't load `$CODEX_HOME/config.toml`"*
15. OpenCode CLI Docs (`https://opencode.ai/docs/cli/`): *"By default, OpenCode discovers or starts one shared background server for your user account."*
16. OpenCode Skills Docs (`https://opencode.ai/docs/skills/`): *"Place the same rules under agents.<id>.permissions to apply them only to one agent."*
17. Aider YAML Config Docs (`https://aider.chat/docs/config/aider_conf.html`): *"You can also specify the --config <filename> parameter, which will only load the one config file."*
18. Anthropic — Demystifying evals for AI agents (`https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents`): *"In reality, 20-50 simple tasks drawn from real failures is a great start."*
19. OpenTelemetry GenAI Agent Spans (`https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/gen-ai-agent-spans.md`): *"The system message or instructions provided to the GenAI model separately from the chat history."*
20. Gloaguen et al. (2026) — Evaluating AGENTS.md (`https://arxiv.org/abs/2602.11988`): *"providing context files does not generally improve task success rates, while increasing inference cost by over 20% on average."*
21. SkillsBench (2026) (`https://arxiv.org/abs/2602.12670`): *"Curated Skills raise the average pass rate from 33.9% to 50.5% (+16.6 percentage points; 25.5% normalized gain)"*
22. Anthropic — Introducing advanced tool use (`https://www.anthropic.com/engineering/advanced-tool-use`): *"Opus 4 improved from 49% to 74%, and Opus 4.5 improved from 79.5% to 88.1% with Tool Search Tool"*
23. Anthropic — Code execution with MCP (`https://www.anthropic.com/engineering/code-execution-with-mcp`): *"This reduces the token usage from 150,000 tokens to 2,000 tokens—a time and cost saving of 98.7%."*
24. RAG-MCP (2025) (`https://arxiv.org/abs/2505.03275`): *"cuts prompt tokens (e.g., by over 50%) and more than triples tool selection accuracy (43.13% vs 13.62% baseline)"*
25. How Many Tools Should an LLM Agent See? (2026) (`https://arxiv.org/abs/2605.24660`): *"nearly matches the coverage of showing 50 tools (90.3% vs 90.8%) while presenting only 7 on average."*
26. Chroma Research — Context Rot (2025) (`https://research.trychroma.com/context-rot`): *"models do not use their context uniformly; instead, their performance grows increasingly unreliable as input length grows."*
27. Anthropic — Effective context engineering for AI agents (`https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents`): *"Context engineering refers to the set of strategies for curating and maintaining the optimal set of tokens"*
28. Claude Code Security (`https://code.claude.com/docs/en/security.md`): *"In an interactive session, Claude Code shows the workspace trust dialog when you start it"*
29. MCP Security Best Practices (`https://modelcontextprotocol.io/specification/2025-11-25/basic/security_best_practices`): *"Warn that MCP servers run with the same privileges as the client"*
30. OpenAI Codex Config Docs (`https://raw.githubusercontent.com/openai/codex/main/docs/config.md`): *"Admins can set top-level `allow_managed_hooks_only = true` in `requirements.toml` to ignore user, project, and session hook configs"*
31. Simon Willison — The lethal trifecta (`https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/`): *"If your agent combines these three features, an attacker can easily trick it into accessing your private data"*
32. OWASP Top 10 for Agentic Applications for 2026 (`https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/`): *"a globally peer-reviewed framework that identifies the most critical security risks facing autonomous and agentic AI systems."*
33. OpenAI Codex Skills Docs (`https://developers.openai.com/codex/skills.md`): *"Skills use progressive disclosure to manage context efficiently. ChatGPT and Codex start with each skill's name and description"*
34. Agent Skills Specification (`https://agentskills.io/specification`): *"A skill is a directory containing, at minimum, a SKILL.md file"*
35. OpenAI Codex MCP Docs (`https://developers.openai.com/codex/mcp.md`): *"Codex stores MCP configuration in `config.toml` alongside other Codex configuration settings."*
36. OpenAI Codex Config Reference (`https://developers.openai.com/codex/config-reference.md`): *"Include the automatic skills instructions in the model context. Defaults to `true`."*
37. OpenCode MCP Servers Docs (`https://opencode.ai/docs/mcp-servers/`): *"MCP tools consume model context, so add only the servers you need."*
38. Miller (2024) — Adding Error Bars to Evals (`https://arxiv.org/abs/2411.00640`): *"conducting statistical inference on the question-level paired differences, rather than the population-level summary statistics"*
39. Yao et al. (2024) — τ-bench (`https://arxiv.org/abs/2406.12045`): *"We also propose a new metric (pass^k) to evaluate the reliability of agent behavior over multiple trials."*
