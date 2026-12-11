# SteerMe agent setup: research report

*Research date: December 11, 2026. “UNVERIFIED” marks claims that I could not confirm in a primary source. The token measurements below are from your brief, not independently verified.*

## 1. How comparable systems configure unattended agents

The common pattern is **a managed or declared runtime with project and task context**, not an assumption that an operator’s entire personal setup should follow the agent.

| System | Configuration and context pattern |
|---|---|
| **Claude Code / GitHub Actions** | The CLI has settings at user, project, local, and managed scopes. Anthropic’s base Action says it reads the project’s `.claude/`, `CLAUDE.md`, and `.mcp.json`; the Action lets workflow authors pass settings, permissions, hooks, and MCP configuration. So CI can inherit project configuration while declaring extra automation setup. The base Action warns that it does not itself enforce trust boundaries. ([Settings and precedence](https://code.claude.com/docs/en/settings?_rsc=vr6dg), [base Action trust model](https://github.com/anthropics/claude-code-action/blob/main/base-action/README.md), [Action configuration](https://github.com/anthropics/claude-code-action/blob/main/docs/configuration.md)) |
| **OpenAI Codex CLI / managed Agents API** | `codex exec` is intended for repeatable workflows. Codex recognizes repository `AGENTS.md`; its current docs expose a status/configuration surface. The managed Agents API has a Codex harness and separately configured sandbox, packages, files, network access, and tools. These are two modes: the CLI runs in the local environment, while the managed API uses its own harness and configured execution environment. ([Codex CLI](https://learn.chatgpt.com/docs/codex/cli), [Agents API](https://developers.openai.com/api/docs/guides/agents-api/overview?site_locale=en), [environment security](https://developers.openai.com/api/docs/guides/agents-api/environments/security)) |
| **GitHub Copilot cloud agent** | Cloud agents use repository-level customization, plus a small default MCP set. GitHub and Playwright are defaults; the GitHub token is scoped read-only to the current repository by default. Repository admins can choose servers and allowlist tools. Copilot also supports personal MCP configuration, which may be available across that person’s cloud sessions. ([MCP configuration](https://docs.github.com/en/copilot/concepts/customizations/mcp)) |
| **Devin** | Devin provides its own session environment and uses repository `AGENTS.md`, reusable skills, and retrieved knowledge. Its docs state that skills can come from the repo or personal/org plugins; knowledge retrieval can be shown as “Accessed Knowledge.” Its old Knowledge feature is being migrated to Skills. ([AGENTS.md](https://docs.devin.ai/onboard-devin/agents-md), [skills](https://docs.devin.ai/product-guides/skills), [knowledge](https://docs.devin.ai/onboard-devin/knowledge-onboarding)) |
| **Aider** | Aider explicitly loads config from home, repo root, then current directory, with later files overriding earlier ones. It also offers `--config` to load only one file and supports explicit convention files. Aider is a useful counterexample: this design supports personal configuration, but users must opt into a single config to isolate a run. ([Config](https://aider.chat/docs/config/aider_conf.html), [conventions](https://aider.chat/docs/usage/conventions.html)) |
| **SWE-agent / mini-SWE-agent** | These systems expose model, prompt, environment, and run configuration in YAML and commonly use a Docker environment. SWE-agent documents repeat-attempt configurations; mini-SWE-agent’s config separates agent prompts, environment, model, and run settings. ([SWE-agent competitive runs](https://swe-agent.com/latest/usage/competitive_runs/), [mini-SWE-agent configuration](https://github.com/SWE-agent/mini-SWE-agent/blob/main/docs/advanced/yaml_configuration.md)) |
| **LangGraph / OpenAI Agents SDK** | These frameworks define the harness in code or deployment configuration: model, instructions, tools, middleware, environment, and tracing. LangGraph explicitly describes its agent as “Model + Harness”; the Agents SDK provides per-agent/run configuration and tracing. Neither is an agent CLI that implicitly assembles a developer’s machine-level coding setup. ([LangGraph agents](https://langchain-ai.github.io/langgraph/agents/agents/), [Agents SDK configuration](https://openai.github.io/openai-agents-python/config/)) |

**Cursor:** UNVERIFIED. The URL I tried redirected to unrelated documentation, so I cannot confirm the current behavior of Cursor background agents from a primary source. **OpenHands:** its current docs identify the standalone CLI as no longer actively maintained; the legacy CLI kept settings, MCP configuration, and sessions under `~/.openhands`. I would not use that legacy behavior as a current unattended-agent recommendation. ([OpenHands CLI status](https://docs.openhands.dev/openhands/usage/cli/installation))

## 2. Repeatability and run provenance

A persona fingerprint is a useful start, but the effective run is the combination of model/provider, harness and tool versions, prompt, repository instructions, environment, and runtime-loaded context. A fingerprint of intended settings alone will miss discovered skills, transitive plugin updates, tool descriptions, and environment differences.

For each run, record the **effective configuration** as well as the requested one:

- CLI and plugin versions; resolved model identifier and serving provider.
- Hashes or immutable versions of persona, prompts, global and project instructions, selected skills, and settings.
- MCP server identities, versions, tool names/descriptions or hashes, and permissions; environment/container digest and relevant dependency lockfile.
- What instructions and skills were actually loaded, what knowledge items were injected, and which tools were exposed or used.
- Transcript, tool calls/results, token/time/cost metrics, exit status, and evaluation results.

OpenAI’s agent-evaluation guidance recommends traces for model calls, tools, guardrails, and handoffs, then reusing failures as repeatable tests. NIST’s Generative AI Profile calls for documenting data origin and lineage and evaluating against known ground truth. These support recording context provenance, not simply prompt text. ([OpenAI agent evals](https://developers.openai.com/api/docs/guides/agent-evals), [NIST AI RMF GenAI Profile](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf))

## 3. What evidence says about context, instructions, and tools

- **Long context is not automatically useful.** In controlled QA and retrieval experiments, Liu et al. found that models’ performance could fall when relevant information appeared in the middle of long inputs, sometimes below the no-document baseline. This is strong evidence for context-position effects, but it is **not a direct coding-agent experiment** and does not prove that removing any particular setup improves code quality. ([“Lost in the Middle”](https://cs.stanford.edu/~nfliu/papers/lost-in-the-middle.tacl2023.pdf))
- **Instruction files are widely used, but their performance effect is not settled by usage statistics.** A November 2026 study of 3,387 files across 1,000 repos found that 42.2% of the higher-popularity cohort had multiple instruction formats, and 16.1% of manually paired sections diverged. This supports keeping guidance consistent and maintained; it does not establish that longer or more numerous instruction files improve task success. ([Instruction-file study](https://arxiv.org/abs/2611.02383))
- **Tool-count evidence is mixed and task-dependent.** There is no strong opened primary study here showing a universal optimal number of tools for coding agents. GitHub recommends enabling only tools a task needs, preferably read-only tools. That is a security and configuration recommendation; it is not proof that fewer tools always yield higher accuracy. MCP also sends tool descriptions into model context, so irrelevant servers add both selection options and context. ([GitHub MCP guidance](https://docs.github.com/en/copilot/concepts/customizations/mcp), [OWASP MCP risks](https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet))
- **Repeated agent runs vary.** A 2026 study collected 60,000 SWE-Bench-Verified trajectories across three models and two scaffolds. It reports single-run pass@1 estimates varying by 2.2–6.0 percentage points depending on the run, including at temperature zero. Small apparent gains can therefore be noise. ([“On Randomness in Agentic Evals”](https://arxiv.org/abs/2602.07150))

## 4. Security implications of personal setup

Hooks execute code; MCP servers can expose tools backed by broad permissions; plugins may bring both. A user-level setup makes those capabilities ambient to every run that inherits it. That creates supply-chain and privilege risks, and a prompt or repository instruction cannot replace operating-system isolation.

OWASP describes MCP risks including tool poisoning, changing tool definitions, confused-deputy behavior, over-scoped credentials, and local-server host access. Its DevSecOps guidance recommends reviewing instruction files as code, pinning MCP server versions, restricting network egress, and running local servers with limited filesystem and network access. GitHub warns that delegated cloud-agent work can call configured MCP tools autonomously without asking for approval. ([OWASP MCP security](https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet), [OWASP agent/MCP guidance](https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/), [GitHub MCP guidance](https://docs.github.com/en/copilot/concepts/customizations/mcp))

For SteerMe, user-level hooks, plugins, and servers should not silently inherit access to credentials, network, or tools beyond the role’s declared need. Hashing a setup improves auditability; it does not make an unsafe setup safe.

## 5. Options and trade-offs

| Option | Cost and benefit | Failure mode / owner’s loss |
|---|---|---|
| **A. Full personal setup** | Lowest migration cost; preserves convenience, preferences, and existing integrations. | Highest drift and ambient risk. Results depend on what is installed and changed over time; large implicit context raises token cost. Loses clean attribution of behavior to the persona. |
| **B. Fully SteerMe-defined** | Strongest control and portability; declared persona, prompts, tools, permissions, and curated context. | Highest initial maintenance and per-tool adapter work. May miss useful personal conventions, knowledge, and specialized workflows. |
| **C. Defined base + named allowlist** | Good balance: isolate by default, selectively enable versioned skills or reviewed MCP servers per stage. Keeps useful capabilities without exposing everything. | Requires a small catalog and explicit compatibility/version maintenance. A wrong or stale allowlist can still cause drift or omit something important. |
| **D. Snapshot and fingerprint personal setup** | Lower disruption; exposes changes and improves diagnosis. | Snapshotting file hashes may not pin plugin code, server binaries, external services, or effective context. It records uncontrolled variability rather than eliminating it; user setup may include risky access. |

**Preferred:** C, with D-style provenance applied to the selected configuration and to what actually loaded. Start with a SteerMe-defined base and allow only named, versioned user items by persona or stage. Keep the existing full setup available as a comparison arm during evaluation.

## 6. Preserving useful knowledge and skills

Comparable systems separate broad repository facts from specialized procedures. Copilot recommends minimal general instructions and task-specific skills to avoid filling every context with unrelated detail. Devin supports `AGENTS.md`, skills, and triggered retrieval; Aider supports explicit read-only convention files and a repo map. This fits SteerMe’s Prompt Factory: inject relevant project guidance and at most three retrieved notes, and expose only stage-relevant tools.

Prefer **named, task-relevant** capabilities over all installed skills and MCP servers. Copilot custom-agent profiles can list tools and agent-specific MCP servers; cloud automation can select tools. Claude’s Action accepts explicit settings and MCP configuration. Aider’s `--config` selects one configuration file. These demonstrate control mechanisms, but whether each of SteerMe’s four CLIs can reliably isolate or load only named user skills/servers must be verified per version and invocation. **UNVERIFIED:** I did not confirm selective user-skill/server loading flags across all four CLIs.

## 7. Evaluating a setup change

Use a fixed, representative task set across projects and stages. Hold the model/provider, repository snapshot, prompt, permissions, timeout, and environment constant; change only the setup policy. Score task outcome and review quality, but also token usage, latency, failures, policy violations, and variance. Replay failures as regression cases and retain transcripts plus effective-context manifests.

There is no defensible universal run count. The randomness study recommends multiple independent runs and statistical power analysis, rather than a single pass@1. For SteerMe, run a small paired pilot to estimate per-task and between-run variance, then set the larger run count from the smallest improvement worth detecting. Include repeated runs for each setup on the same tasks; report uncertainty, not just the best score. ([OpenAI evaluation guidance](https://developers.openai.com/api/docs/guides/agent-evals), [agentic randomness study](https://arxiv.org/abs/2602.07150))

## 8. Recommendation

The hypothesis **mostly holds**: SteerMe should define the run’s behavior and capabilities rather than inherit whatever happens to be installed in the user profile. But a strict “nothing of the user’s own” policy would discard useful knowledge and workflows without evidence that they are harmful.

Use **C as the default**: a SteerMe-defined persona base, project instructions, injected relevant notes, and an explicit allowlist of reviewed, named user skills or servers per stage. Record hashes and versions plus the effective loaded-context/tool manifest. Test it against today’s full setup on fixed tasks with repeated runs.

I would change this recommendation if testing shows that a specific personal item gives a durable, material quality gain that cannot be represented cleanly in SteerMe, and it can be pinned, scoped, and permissioned.

## Sources

Each source below was opened; quoted fragments are under 20 words.

- [Claude Code settings and precedence](https://code.claude.com/docs/en/settings?_rsc=vr6dg) — “User”; “Shared project”; “Project local.”
- [Claude Code base Action](https://github.com/anthropics/claude-code-action/blob/main/base-action/README.md) — “does not enforce any trust boundaries on its own.”
- [Claude Code Action configuration](https://github.com/anthropics/claude-code-action/blob/main/docs/configuration.md) — “settings to customize behavior.”
- [Codex CLI](https://learn.chatgpt.com/docs/codex/cli) — “call codex exec from repeatable workflows and pipelines.”
- [OpenAI Agents API](https://developers.openai.com/api/docs/guides/agents-api/overview?site_locale=en) — “OpenAI manages sessions, orchestration, context compaction, and recovery.”
- [OpenAI environment security](https://developers.openai.com/api/docs/guides/agents-api/environments/security) — “Agent-generated code can access the files, credentials, and network available to its environment.”
- [GitHub Copilot MCP](https://docs.github.com/en/copilot/concepts/customizations/mcp) — “allowlist specific tools, preferably read-only tools.”
- [Devin AGENTS.md](https://docs.devin.ai/onboard-devin/agents-md) — “automatically includes up to 16 KiB.”
- [Devin skills](https://docs.devin.ai/product-guides/skills) — “Teach Devin reusable procedures with SKILL.md files.”
- [Devin Knowledge](https://docs.devin.ai/onboard-devin/knowledge-onboarding) — “Knowledge is deprecated and will be removed in a future update.”
- [Aider config](https://aider.chat/docs/config/aider_conf.html) — “You can also specify the `--config` parameter.”
- [Aider conventions](https://aider.chat/docs/usage/conventions.html) — “marked as read-only, and cached if prompt caching is enabled.”
- [SWE-agent competitive runs](https://swe-agent.com/latest/usage/competitive_runs/) — “runs 5 attempts with slightly different configurations.”
- [mini-SWE-agent configuration](https://github.com/SWE-agent/mini-SWE-agent/blob/main/docs/advanced/yaml_configuration.md) — “Agent configuration”; “Environment configuration”; “Model configuration.”
- [LangGraph agents](https://langchain-ai.github.io/langgraph/agents/agents/) — “Agent = Model + Harness.”
- [OpenAI Agents SDK configuration](https://openai.github.io/openai-agents-python/config/) — “SDK-wide defaults that you usually set once during application startup.”
- [Lost in the Middle](https://cs.stanford.edu/~nfliu/papers/lost-in-the-middle.tacl2023.pdf) — “performance is highest when relevant information occurs at the very beginning or end.”
- [Instruction-file study](https://arxiv.org/abs/2611.02383) — “16.1% provide divergent guidance.”
- [On Randomness in Agentic Evals](https://arxiv.org/abs/2602.07150) — “single-run pass@1 estimates vary by 2.2 to 6.0 percentage points.”
- [OpenAI agent evaluation](https://developers.openai.com/api/docs/guides/agent-evals) — “Turn those failures into repeatable tests.”
- [NIST Generative AI Profile](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf) — “Establish known assumptions and practices for determining data origin and content lineage.”
- [OWASP MCP Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet) — “prompt injection, supply chain attacks, and confused deputy problems.”
- [OWASP Agent and MCP Security](https://owasp.github.io/DevSecOpsGuideline/2-Process/2-2-Develop/2-2-5-AI-Agent-and-MCP-Security/) — “Pin versions (exact version or image digest).”
- [OpenHands legacy CLI status](https://docs.openhands.dev/openhands/usage/cli/installation) — “The OpenHands CLI is no longer actively maintained.”