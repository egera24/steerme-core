# Agent configuration and context in unattended pipelines

**Scope note:** I researched Claude Code, Codex CLI/cloud, Copilot coding agent, Cursor cloud agents, Devin, OpenHands, SWE-agent/mini-SWE-agent, Aider, LangGraph, CrewAI and the OpenAI Agents SDK. I found nothing on Google Antigravity CLI (`agy`) isolation flags — **UNVERIFIED** for that tool.

## 1. Bottom line

- **Unattended products boot a clean, declared environment; only local CLIs inherit the developer's home directory — and their own docs tell you to switch that off in scripts.** That is the strongest single finding.
- **The hypothesis is right about "stable", weaker about "better".** Isolation is cheap and well-supported. But no study shows that *more* setup improves outcomes; several show it costs money without improving success.
- **Isolation alone is not reproducibility.** Model version, CLI version, project files and the repo itself still drift. Fingerprinting (option d) is a separate, cheap win and should be combined with isolation, not chosen instead of it.

## 2. Professional practice

**Claude Code.** `claude -p` by default loads everything — user hooks, skills, plugins, MCP, `CLAUDE.md` — and the docs are blunt that this happens without any gate: in a `-p` session "You see no workspace trust dialog and no per-server approval prompt." The escape hatch is `--bare`, which works by "skipping auto-discovery of your hooks, skills, custom commands, subagents, MCP servers, auto memory, and CLAUDE.md", and is described as "the recommended mode for scripted and SDK calls that don't need hooks", slated to become the default for `-p`. Anything needed must then be named explicitly: `--settings`, `--mcp-config`, `--agents`, `--plugin-dir`, `--append-system-prompt-file`. Two costs matter for SteerMe: bare mode "doesn't use your subscription login" (API key required), and it drops system reminders and the skill listing, so agent behaviour genuinely changes. In GitHub Actions the runner is fresh, so only repo-committed `.claude/settings.json` and `CLAUDE.md` exist; the Action's docs frame `CLAUDE.md` as the place for "project standards" and warn "Keep your `CLAUDE.md` concise, since Claude reads it on every run."

**Codex CLI and cloud.** `codex exec` is read-only by default; `--ignore-user-config` gives a run that "doesn't load `$CODEX_HOME/config.toml`", and `--ignore-rules` drops user and project execpolicy rules. Project config and project MCP are trusted only for trusted projects ("Codex loads project `.codex/` layers only when you trust the project"). Instructions are layered: "Codex reads `AGENTS.md` files before doing any work", global `~/.codex/AGENTS.md` plus project files, and it "stops adding files once the combined size reaches … `project_doc_max_bytes` (32 KiB by default)". Notably, the docs suggest `CODEX_HOME` for "a different profile, such as a project-specific automation user" — i.e. a first-class way to give an automation its own config root. Codex cloud runs a container per task, uses `AGENTS.md` for project commands, and "secrets are removed before the agent phase starts".

**GitHub Copilot coding agent.** Runs in an "ephemeral development environment"; `copilot-setup-steps.yml` exists so you can "deterministically install tools or dependencies before Copilot starts work". Personalisation exists but is scoped: a dotfiles repository can bring personal instructions and skills into cloud sandboxes, and "This dotfiles personalization does not apply to GitHub Actions-based sessions." For automations, "You control which tools an automation can use."

**Cursor cloud agents.** Repo-level `.cursor/hooks.json` runs; team MCP servers are configured centrally; personal hooks do not travel — "cloud VMs don't have access to your local home directory". (The page I opened is branded "Grok Build" but is served at the Background/Cloud Agents URL and describes the same product.)

**Devin.** The closest thing to option (b) done commercially: YAML *blueprints* at organisation and repository level (`initialize`, `maintenance`, `knowledge`), built into one snapshot per org. "Every session boots a fresh copy." `knowledge` is "Loaded into Devin's context at session start" and is per-repository. "Pinning lets you lock to a specific build's snapshot", and blueprints can live in the repo as `.devin/blueprint.yaml` with version history.

**OpenHands / SWE-agent / Aider.** OpenHands headless is the cautionary case: "Headless mode always runs in `always-approve` mode." SWE-agent puts everything in YAML and a container: you "build a docker image with all the dependencies you need", and each run writes `config.yaml`: "A yaml file containing the configuration used for the experiment". Aider's documented surface is options plus config files ("search for .aider.conf.yml in git root, cwd or home directory") and files you add — "It's best to load the conventions file with `/read CONVENTIONS.md`".

**Frameworks.** LangGraph "does not prescribe prompts or agent architecture"; CrewAI defines each agent from explicit fields ("Agent files support any public `Agent` field"); the OpenAI Agents SDK's primitive is "Agents, which are LLMs equipped with instructions and tools". In all three, everything the agent sees is something a developer wrote down.

**Pattern:** hosted/unattended = clean machine + declared setup + repo-scoped instructions. Local CLI = inherit by default, with an isolation flag the vendor recommends for automation.

## 3. Reproducibility

What actually needs pinning, from these docs: model id, CLI version, prompt template, tool list, MCP servers, hooks, env/secrets scope, and base image. Declarative environments are the norm (Devin blueprints, SWE-agent YAML+Docker, Copilot setup steps, Codex `universal` image with pinned runtimes). Config-as-code is the norm for the *project* layer: committed `.claude/settings.json`, project `.codex/config.toml`, `.devin/blueprint.yaml`, CrewAI JSONC.

Recording "what the agent had loaded" is better supported than I expected:
- Claude Code: "The `system/init` event reports session metadata including the model, tools, MCP servers, and loaded plugins", plus `plugin_errors` and `mcp_server_errors` designed as CI gates.
- Codex: `--json` emits JSONL including `thread.started` and per-turn `usage`.
- SWE-agent: per-instance `config.yaml` replays the run exactly, and each trajectory step stores the full `query` sent to the model.
- Devin: each build page exposes "the configuration the build used".

The gap each of these leaves is the *ambient* layer: none hashes your home directory. That is precisely the layer SteerMe would be adding with option (d).

On standards: the agent-benchmark literature is explicit that this is unsolved in practice — "pervasive lack of reproducibility" in evaluation practice, plus the argument that cost must be reported alongside accuracy (Kapoor et al.). And even "deterministic" settings are not: "accuracy variations up to 15% across naturally occurring runs" over 10 runs in five models (Atil et al.).

## 4. Evidence on context, instructions and tools

**Context length.** Chroma's 18-model study holds task difficulty constant and still finds "performance grows increasingly unreliable as input length grows"; distractors hurt non-uniformly and "even a single distractor reduces performance relative to the baseline". In LongMemEval, ~300-token focused prompts beat ~113k-token full prompts across every family.

**Instruction density.** IFScale (500 keyword instructions, 20 models): "even the best frontier models only achieve 68% accuracy at the max density of 500 instructions", with a bias toward earlier instructions. This is directly relevant to a 45k-token prefill of personal rules: rules compete.

**Instruction files — the sources disagree, and the disagreement is instructive.** Gloaguen et al. (ETH, v3 Sep 2026) find context files "does not generally improve task success rates, while increasing inference cost by over 20%", that instructions *are* followed, and that repository overviews are the unhelpful part. Lulla et al. (Jan 2026, 10 repos, 124 PRs) find "lower median runtime (Δ28.64%) and reduced output token consumption (Δ16.58%)" with comparable completion. These are not contradictory: one measures success and cost, the other measures time and tokens. Read together: **instruction files reliably buy efficiency, not correctness.**

**Tools.** Two credible sources disagree on mechanism. Repantis et al. treat shortlist size as the variable and state the premise plainly: "Show too many tools and the model struggles to choose", then show adaptive shortlists beating fixed depth 5 on selection (93.1% vs 87.1%). Unique AI's evaluation finds the opposite emphasis: going 22→110 distinct tools "changed nothing we could measure", while "semantic overlap is what breaks the agent, not the number of tools" — four overlapping tools cost up to 27 points. Practical synthesis: **count is a cost problem, overlap is a correctness problem, and a personal setup accumulates both.**

**Skills.** Claude Code's design is the useful counter-example to "all context is bad": "a skill's body loads only when it's used", so a skill costs only its (capped) description until invoked. That makes a *small named* skill set cheap — unlike `CLAUDE.md`, which is read in full every run.

**Cost anchor for SteerMe:** 45k vs 8.4k prefill is roughly 5× per call, across six stages, on every change. Even if accuracy were identical, the isolated mode is ~4× cheaper in input tokens.

**Caveat:** all of this is benchmark repositories with tests. A non-coder's projects may have weaker verification, which makes measured success harder to define and makes variance *more* important than mean.

## 5. Options

| | Prefill / cost | Maintenance | Helps | Fails when | Owner loses |
|---|---|---|---|---|---|
| **(a) Full personal setup (today)** | ~45k, ~5× minimal | ~zero for SteerMe | Owner's KB, conventions, familiar behaviour | Anything installed today changes behaviour tomorrow; user hooks run unreviewed inside the pipeline; results never comparable across weeks; stage personas polluted by auto-invoked skills | Nothing — but gains unmeasurable noise |
| **(b) Fully SteerMe-defined** | ~8.4k | High: SteerMe owns prompt, tool list, and must re-inject the repo's own conventions, because bare mode drops `CLAUDE.md` too | Cheapest, most stable, clean attribution, honest per-persona definition | Repo needs a tool/skill SteerMe didn't anticipate; bare mode also drops system reminders and the skill list, changing model behaviour for reasons unrelated to your prompts; needs API-key auth, not subscription | Owner's KB recall (partly offset: Prompt Factory already pastes ≤3 notes), and the long tail of personal tooling |
| **(c) Defined base + allow-list of named items** | ~10–15k (**estimate**, not measured) | Medium: a small registry per persona, reviewed when changed | Keeps the two or three items that earn their place (e.g. read-only KB server at spec/plan), excludes the rest; reconcilable with the measured 10,800 point | Allow-list rots; each addition widens the permission surface; curation effort per persona | Everything not allow-listed — same as (b) for the tail |
| **(d) Snapshot + fingerprint of the user's setup** | ~45k | Low–medium: snapshot job + diff review | Makes drift *visible*; lets you bisect a regression to a config change; keeps familiar behaviour | Still inherits hooks/plugins/MCP risk and the full token cost; snapshot goes stale; "stable until someone reinstalls" | Nothing — but you learn what you were depending on |
| **(e) Two-mode split** | varies | Low | Pipeline runs isolated; an "explore/interactive" persona keeps the full setup for the owner's own use | Two behaviours to reason about; temptation to promote interactive results | Consistency between what the owner sees and what the pipeline does |
| **(f) SteerMe-owned plugin/skill bundle** | small | Medium | SteerMe ships versioned skills in its own repo, loaded by `--plugin-dir` / `CODEX_HOME`; a real answer to "the agent needs skills" | Another artefact to maintain; plugin loading differs per tool | Ad-hoc personal skills |

Note how the owner's own measurements map: 10,800 is essentially (c) with project instructions kept; 8,400 is (b). The gap between them (~2,400 tokens) is the price of the repo's own instructions — which is the part most worth keeping.

## 6. Keeping what is useful without the personal setup

Four channels, all documented:

1. **Project instruction file, injected deliberately.** Codex already merges global + project `AGENTS.md` under a 32 KiB cap; Claude reads `CLAUDE.md`. If SteerMe runs bare, it should read the repo's `AGENTS.md`/`CLAUDE.md` itself and pass it via `--append-system-prompt-file`. That converts an ambient input into a recorded one — and per the ETH result, trim it to non-standard practices, dropping repository overviews.
2. **Curated retrieval.** SteerMe's ≤3 KB notes are the right shape already. What is missing is a record of *which* notes went into *which* call, so a bad outcome can be traced to a bad note.
3. **Named tools per stage.** Claude: `--mcp-config`, `--agents`, `--settings`, `--setting-sources` (documented to restrict which settings sources load — I did **not** verify that omitting `user` alone excludes every user-level plugin and MCP server: **UNVERIFIED**), plus per-skill `disable-model-invocation` and `disallowed-tools`. Codex: `--profile`, `CODEX_HOME`, `-c` overrides, `--ignore-user-config`, `--ignore-rules`. Copilot: per-automation tool selection. Devin: per-repo `knowledge`.
4. **Skills on demand.** Because a skill body loads only when used, a curated set of five to ten SteerMe skills is cheap; a personal skills directory of fifty is not, because every description is listed even when unused.

## 7. Measuring whether a change helped

- **Fixed task set from the owner's own history.** 15–25 finished changes with a known-good outcome (merged after review without owner fixes, vs reverted or heavily edited). Hold out a canary subset never used for tuning.
- **Paired, interleaved design.** Same task, same prompt, both configs, alternating runs so time-of-day and model-version drift hit both arms.
- **Report distributions, not means.** Success (review pass / merged), cost (tokens and money), wall time, and scope violations (files touched outside the change, permission denials). Given 15% run-to-run swings on identical inputs, single runs are noise.
- **Sample size.** For a binary pass/fail at a ~50% base rate, the standard normal approximation gives roughly 400 runs per arm to detect a 10-point difference at 80% power, and roughly 100 per arm for 20 points. Practically: 20 tasks × 5 runs = 100 per arm detects only large effects — which is fine, because only large effects should change the design. Treat anything under ~10 points as unresolved.
- **Replay tooling exists.** Claude `--resume`/`--continue`, `codex exec resume`, SWE-agent `--config config.yaml`, Devin pinned snapshots.

## 8. Recommendation

**The hypothesis holds for stability and cost; it does not yet hold for "better".** Adopt the isolation half now, and treat the quality claim as something to measure rather than assume.

Concretely:

1. **Pipeline default = option (c) built on (b)'s mechanics.** Run each stage in the tool's isolation mode with a SteerMe-owned config root — `--bare` plus explicit `--settings`/`--mcp-config`/`--append-system-prompt-file` for Claude Code, `--ignore-user-config` with a SteerMe `CODEX_HOME` for Codex. This also removes the `-p` trust hazard: no user hooks, no project hooks, no unreviewed MCP server executing with the pipeline's credentials.
2. **Re-inject the repo's own instructions yourself.** Read `AGENTS.md`/`CLAUDE.md` and pass it in. Keep the project's conventions; drop the owner's personal ones.
3. **Allow-list exactly two named user items, per persona, with a reason recorded:** the knowledge-base MCP server, read-only, and only for spec/plan/review — never for code or git stages. Everything else stays home. SteerMe's own skills ship in a versioned SteerMe plugin directory rather than being borrowed from `~/.claude`.
4. **Keep the full personal setup as a separate `explore` persona**, not a pipeline stage. The owner keeps their muscle memory; the pipeline keeps a clean baseline; and the two are never mixed in one measurement.
5. **Fingerprint everything, per call:** CLI version, model id, hash of the exact settings/MCP/agents JSON, prompt template version, and the note ids injected — plus parse `system/init` (Claude) or `--json` init events (Codex) to record what *actually* loaded rather than what you asked for. Fail loudly on `mcp_server_errors` / `plugin_errors`.
6. **Run the A/B in §7 before declaring victory**, on 15–25 of the owner's own past changes.

**What would change my answer:** if the paired test shows the personal setup winning ≥15 points of success at ≤2× cost on the owner's real tasks (then keep it, allow-listed and fingerprinted, per option d); if isolation itself causes the regression — e.g. losing system reminders and the skill listing in `--bare`, or losing subscription auth — rather than the *absence of personal items*; if the KB server turns out to be the main source of correctness, in which case widen its allow-list to every read-only stage; or if SteerMe cannot realistically own prompt and skill maintenance, in which case snapshot-and-fingerprint the status quo first and isolate later.

## Sources

- Anthropic, *Run Claude Code programmatically* — https://code.claude.com/docs/en/headless (quotes: "skipping auto-discovery of your hooks, skills, custom commands, subagents, MCP servers, auto memory, and CLAUDE.md"; "`--bare` is the recommended mode for scripted and SDK calls that don't need hooks"; "You see no workspace trust dialog and no per-server approval prompt."; "The `system/init` event reports session metadata including the model, tools, MCP servers, and loaded plugins.")
- Anthropic, *Settings files and precedence* — https://code.claude.com/docs/en/settings ("your copies aren't read in the cloud environment")
- Anthropic, *Security* — https://code.claude.com/docs/en/security ("reviewing `.mcp.json` doesn't show every server a session can load"; "A `-p` session shows neither prompt.")
- Anthropic, *Extend Claude with skills* — https://code.claude.com/docs/en/skills ("a skill's body loads only when it's used")
- Anthropic, *Claude Code GitHub Actions* — https://code.claude.com/docs/en/github-actions ("Keep your `CLAUDE.md` concise, since Claude reads it on every run")
- OpenAI, *Non-interactive mode* — https://developers.openai.com/codex/non-interactive-mode ("By default, `codex exec` runs in a read-only sandbox"; "`--ignore-user-config`"; "Do not set `OPENAI_API_KEY` or `CODEX_API_KEY` as a job-level environment variable")
- OpenAI, *Config basics* — https://developers.openai.com/codex/local-config ("Codex loads project `.codex/` layers only when you trust the project")
- OpenAI, *Custom instructions with AGENTS.md* — https://developers.openai.com/codex/agent-configuration/agents-md ("Codex reads `AGENTS.md` files before doing any work"; "`project_doc_max_bytes` (32 KiB by default)"; "such as a project-specific automation user")
- OpenAI, *Codex Cloud environments* — https://developers.openai.com/codex/cloud/environments ("If your repo includes `AGENTS.md`, the agent uses it to find project-specific lint and test commands"; "secrets are removed before the agent phase starts")
- GitHub, *Copilot on GitHub.com and GitHub Mobile* — https://docs.github.com/en/copilot/concepts/agents/coding-agent/about-coding-agent ("This dotfiles personalization does not apply to GitHub Actions-based sessions.")
- GitHub, *Configure the development environment for agents on GitHub Actions* — https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/customize-the-agent-environment ("deterministically install tools or dependencies before Copilot starts work")
- GitHub, *Risks and mitigations for Copilot cloud agent* — https://docs.github.com/en/copilot/concepts/agents/coding-agent/risks-and-mitigations ("You control which tools an automation can use")
- GitHub, *Secure use reference* (Actions) — https://docs.github.com/en/actions/reference/security/secure-use ("Pin actions to a full-length commit SHA")
- Cursor, *Cloud Agents* (formerly Background Agents) — https://cursor.com/docs/background-agent ("cloud VMs don't have access to your local home directory")
- Devin, *Environment blueprints* — https://docs.devin.ai/onboard-devin/environment/blueprints ("Every session boots a fresh copy."; "Loaded into Devin's context at session start"; "Pinning lets you lock to a specific build's snapshot")
- OpenHands, *Headless Mode* — https://docs.all-hands.dev/usage/how-to/headless-mode ("Headless mode always runs in `always-approve` mode.")
- SWE-agent, *Command line basics* — https://swe-agent.com/latest/usage/cl_tutorial/ ("build a docker image with all the dependencies you need")
- SWE-agent, *Output files* — https://swe-agent.com/latest/usage/trajectories/ ("`config.yaml`: A yaml file containing the configuration used for the experiment")
- Aider, *Options reference* — https://aider.chat/docs/config/options.html ("search for .aider.conf.yml in git root, cwd or home directory")
- Aider, *Specifying coding conventions* — https://aider.chat/docs/usage/conventions.html ("It's best to load the conventions file with `/read CONVENTIONS.md`")
- LangGraph, *Overview* — https://docs.langchain.com/oss/python/langgraph/overview ("It does not prescribe prompts or agent architecture.")
- CrewAI, *Agents* — https://docs.crewai.com/en/concepts/agents ("Agent files support any public `Agent` field.")
- OpenAI, *Agents SDK* — https://openai.github.io/openai-agents-python/ ("Agents, which are LLMs equipped with instructions and tools")
- Model Context Protocol, *Security Best Practices* — https://modelcontextprotocol.io/specification/2025-06-18/basic/security_best_practices ("Warn that MCP servers run with the same privileges as the client")
- OWASP, *LLM01:2025 Prompt Injection* — https://genai.owasp.org/llmrisk/llm01-prompt-injection/ ("Restrict the model's access privileges to the minimum necessary for its intended operations")
- Hong, Troynikov, Huber, *Context Rot* — https://research.trychroma.com/context-rot ("performance grows increasingly unreliable as input length grows"; "even a single distractor reduces performance relative to the baseline")
- Jaroslawicz et al., *How Many Instructions Can LLMs Follow at Once?* — https://arxiv.org/abs/2507.11538 ("even the best frontier models only achieve 68% accuracy at the max density of 500 instructions")
- Gloaguen et al., *Evaluating AGENTS.md* — https://arxiv.org/abs/2602.11988 ("does not generally improve task success rates, while increasing inference cost by over 20%")
- Lulla et al., *On the Impact of AGENTS.md Files on the Efficiency of AI Coding Agents* — https://arxiv.org/abs/2601.20404 ("lower median runtime (Δ28.64%) and reduced output token consumption (Δ16.58%)")
- Repantis et al., *How Many Tools Should an LLM Agent See?* — https://arxiv.org/abs/2605.24660 ("Show too many tools and the model struggles to choose.")
- Unique AI, *Tool Overload Evaluations* — https://docs.unique.ai/administrators/research-evaluations/agents-tool-use/tool-overload-evaluations ("semantic overlap is what breaks the agent, not the number of tools")
- Kapoor et al., *AI Agents That Matter* — https://arxiv.org/abs/2407.01502 ("pervasive lack of reproducibility")
- Atil et al., *Non-Determinism of "Deterministic" LLM Settings* — https://arxiv.org/abs/2408.04667 ("accuracy variations up to 15% across naturally occurring runs")