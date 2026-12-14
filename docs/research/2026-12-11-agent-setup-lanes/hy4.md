# SteerMe and agents' own configuration/context — research report

*December 2026. Research only; no files were created or changed. Every citation below is from a page actually opened, and each quoted passage is ≤20 words. Items not confirmed by an opened source are labelled UNVERIFIED. Figures supplied in the brief are reported as given, not independently verified.*

---

## 1. What comparable systems do by default

**Claude Code.** Configuration is explicitly layered: "Settings precedence, highest first: managed settings, command line, project local, shared project, user" ([settings](https://code.claude.com/docs/en/settings)). Lists merge rather than replace — "Claude Code combines the lists instead of picking one" — so a user's permission rules silently join project rules. Loaded sources are inspectable: "Run `/status` inside Claude Code to see which settings sources are active."

Headless runs are *not* clean by default: "Without it, `claude -p` discovers and loads them as an interactive session would" — hooks, skills, MCP servers, auto memory and CLAUDE.md. Docs recommend "`--bare` is the recommended mode for scripted and SDK calls that don't need hooks"; in CI, "add `--bare` so Claude Code starts without loading your hooks, auto memory, or `CLAUDE.md`". Bare mode still reads settings files, but a user hook or project MCP server "won't run".

Cloud sessions invert this. "To make your own configuration available in cloud sessions, commit it to the repo"; user `~/.claude/CLAUDE.md` "Lives on your machine, not in the repo", and user skills, user-enabled plugins and locally scoped MCP servers are unavailable. Personal preferences can be re-injected via "a setup script that writes `~/.claude/CLAUDE.md` for preferences you'd rather not put in a shared repository". Each session starts from "a fresh virtual machine (VM) running Ubuntu 24.04 on x86_64".

**Codex.** "By default, the agent runs with network access turned off." For version-controlled folders it recommends "Version-controlled folders: `Auto` (workspace write + on-request approvals)"; unattended CI uses "`--sandbox read-only --ask-for-approval never`", where "Codex can read files and run commands within the read-only sandbox; it never asks for approval." Writable roots protect `"<writable_root>/.agents" is protected as read-only when it exists as a directory` (similarly `.codex`, `.aws`, `.git`). Docs warn: "Prompt injection can cause the agent to fetch and follow untrusted instructions."

**GitHub Copilot.** Environments split sharply. Cloud sandboxes "Supports custom instructions, dotfiles personalization, repository and personal MCP servers, connectors, and content exclusions", but "This dotfiles personalization does not apply to GitHub Actions-based sessions." Actions are capped: "Each Copilot session that runs on GitHub Actions has a maximum execution time of 59 minutes", and its GitHub MCP "only provides access by default to context in the repository where the agent is working".

**Cursor / Grok Build.** Environments are declared: "You can configure environments with agent-led setup, a saved snapshot, or a Dockerfile in `.cursor/environment.json`." Team MCP and repo hooks work in cloud, but "User-level hooks from `~/.cursor/hooks.json` are also not available since cloud VMs don't have access to your local home directory." Run provenance is saved: "The Cloud Agents dashboard shows which environment and Build an agent used, along with environment details and version history."

**Others.** Devin is retiring personal knowledge in favour of skills: "Knowledge is deprecated and will be removed in a future update", retrieved "when relevant, not all at once or all at the beginning". mini-SWE-agent is the deliberate minimal counterpoint: "We now recommend mini-swe-agent instead of SWE-agent: Same performance, much more simple & flexible". OpenHands docs still describe "Most user-facing configuration is done via the Settings UI in the Web app" — but the page is marked legacy, so its current applicability is UNVERIFIED.

**Pattern:** for delegated runs, vendors strip *user-machine* config, keep *repo/team* config, and isolate execution. SteerMe's instinct to define the harness itself is consistent with this.

## 2. Reproducibility: recording what actually loaded

Concrete mechanisms exist, though a dedicated "agent config manifest" standard was not verified (UNVERIFIED). Claude's `system/init` "reports session metadata including the model, tools, MCP servers, and loaded plugins"; plugin and MCP load failures are surfaced so "a CI gate can fail on a non-empty array". Copilot exposes session logs, and Codex offers opt-in OpenTelemetry: "`codex.conversation_starts` (model, reasoning settings, sandbox/approval policy)", tagged with service name, CLI version and environment label. OpenTelemetry's GenAI attributes, however, "have moved to the OpenTelemetry GenAI semantic conventions repository" — so cross-vendor attribute names are still in flux (UNVERIFIED as a stable standard).

**Practical conclusion:** SteerMe should record a per-call manifest — agent/version, model, tool and MCP lists, loaded instruction files with hashes, sandbox/approval mode, prompt-file bytes — and treat load errors as hard failures.

## 3. Measured effects — and disagreements

- **Context files can hurt on average.** The AGENTS.md evaluation found they "does not generally improve task success rates, while increasing inference cost by over 20% on average"; notably, "instructions in the context files are well followed by coding agents" while "repository overviews... not helpful". Authors conclude "any attempts to improve performance should be rigorously evaluated before deployment".
- **But short, concrete files help in some settings.** A controlled five-run study found "My first attempt to measure this, one run per condition, told me the wrong thing"; after "I ran every condition five times and took the median", the result reversed. "Concrete instructions beat aspirational ones", and "AGENTS.md is guidance, not enforcement".
- **Length alone degrades performance.** Chroma held "task complexity constant while varying only the input length"; distractors hurt, lower similarity hurt more, and logically structured haystacks hurt: "models perform worse when the haystack preserves a logical flow of ideas". In the memory task, "Focused prompts average to ~300 tokens" versus "These prompts average out to ~113k tokens", with focused prompts consistently better. Their summary: "what matters more is how that information is presented".
- **Tool definitions are a real tax.** Anthropic measured "58 tools consuming approximately 55K tokens before the conversation even starts" and "we've seen tool definitions consume 134K tokens before optimization". On-demand discovery raised accuracy: "Opus 4 improved from 49% to 74%, and Opus 4.5 improved from 79.5% to 88.1%"; programmatic calling cut "43,588 to 27,297 tokens". Caveat: "Less beneficial when: Small tool library (<10 tools)".
- **Brief's own measurements (user-supplied, not independently verified):** ≈45,000 tokens for full personal setup, 10,800 stripped, 8,400 minimal; Codex 18,000 vs 15,800. These are consistent in direction with the tool-definition evidence but should be re-measured under SteerMe's harness.

**Reconciliation:** the disagreement is mostly about *what* the context is and *how* it is measured. Long overviews and auto-loaded tool schemas cost tokens and add distractors; short, specific, task-scoped instructions sometimes pay off. Single-run comparisons are too noisy to decide either way.

## 4. Security and safety of personal hooks, plugins and MCP

The MCP security spec documents "Arbitrary code execution. Attackers can execute any command with MCP client privileges", plus "No visibility" and data exfiltration from local servers. It requires that "MCP servers MUST NOT accept any tokens that were not explicitly issued for the MCP server", that "MCP servers MUST NOT use sessions for authentication", and recommends "Execute MCP server commands in a sandboxed environment with minimal default privileges". It also covers confused-deputy, SSRF and session-hijacking attacks.

Claude's own warning is directly relevant: "If you omit `--bare`, `claude -p` runs the hooks in a project's `.claude/settings.json` and connects the MCP servers in its `.mcp.json`, even in a folder you've never trusted." Codex counterbalances with "network access turned off", protected `.codex`/`.agents` paths, cached-by-default web search and an approval reviewer; Copilot "checks code it generates for security issues" by default. Cursor blocks user-level hooks in cloud precisely because "cloud VMs don't have access to your local home directory".

**Implication:** in unattended SteerMe runs, *user-scoped* hooks/plugins/MCP are an avoidable execution surface with no human to approve. They should be off by default and admitted only by explicit, reviewed allow-list.

## 5. Options and trade-offs

| Option | Gains | Costs / failure mode | What you lose |
|---|---|---|---|
| **(a) Run each agent's full personal setup** | Preserves the user's tuned tools, reflexes and knowledge; zero migration work. | Token bloat (≈45k in the brief's numbers); non-determinism as personal config drifts; unattended hooks/MCP execute untrusted code; results depend on *whose* machine runs them. | Reproducibility, comparability across agents, security baseline. |
| **(b) Fully SteerMe-defined, clean harness** | Stable, versioned, auditable; matches cloud-agent defaults; cheapest context; `--bare`-style isolation. | Loses personal know-how; may underperform on tasks needing a specific tool or convention; requires SteerMe to own every persona detail. | Personal ergonomics; any capability only the user's setup provided. |
| **(c) Defined base + explicit allow-list of named personal items, per persona/stage** | Keeps the stable base while admitting proven-useful items; makes the trade-off visible and reviewable; aligns with "combines the lists" reality by controlling inputs instead of fighting precedence. | Needs a registry, review process and per-stage policy; mis-specified allow-list can still inject cost or risk. | Nothing inherently, but governance overhead is real. UNVERIFIED that this beats (b) on SteerMe tasks. |
| **(d) Snapshot / version / fingerprint of loaded config** | Makes every run replayable or at least explainable; catches drift; enables CI gates via load-error fields. | Storage and bookkeeping; cannot reproduce external service state or model nondeterminism. | — (it adds information rather than removing capability). |
| **(e) Lazy-loaded knowledge (skills / KB notes / retrieval with triggers)** | Keeps knowledge without always-on cost: "a skill's body loads only when it's used, so long reference material costs almost nothing until you need it". | Requires good trigger descriptions; retrieval can miss; loaded content still recurs in context per turn. | Guaranteed availability of the knowledge on every step. |
| **(f) Environment-level injection (setup script / dotfiles)** | Keeps personal prefs out of the shared repo while making them available in cloud; documented for both Claude and Copilot cloud sandboxes. | Config becomes part of the environment image; must be versioned and fingerprinted like code. | Portability across environments unless replicated. |

## 6. Keeping useful knowledge without personal setup

Convert personal setup into versioned, SteerMe-owned artifacts. The mechanisms are documented: short repo instruction files with "Concrete instructions beat aspirational ones"; nested files for divergent subprojects; skills for procedures, with "description"/trigger-based recall — Devin's migration maps a note's trigger to a skill description and its content "Copied verbatim, with no rewriting". Claude's dynamic context injection can inline live data at skill load time. SteerMe's existing ≤3 KB Prompt Factory notes fit this pattern directly: keep them as retrieved, task-scoped inputs rather than always-loaded persona text.

Where a personal preference is genuinely user-specific (e.g. commit style), inject it through an environment setup script rather than the shared repo — the Claude docs describe exactly that — and fingerprint the script. Keep credentials out of config files; use environment-scoped secrets (Claude "network secrets", Cursor "workspace/team-scoped" secrets).

UNVERIFIED: no source measured whether migrating an existing personal KB into repo-owned skills preserves task quality; the argument here is mechanistic (lazy loading + triggers), not empirical.

## 7. How to evaluate the decision

Use fixed tasks, identical starting commits and prompts, and **multiple runs per condition with a median**. Five runs is a pragmatic floor: "I ran every condition five times and took the median instead of trusting one sample". For statistical grounding, a 60,000-trajectory study found "single-run pass@1 estimates vary by 2.2 to 6.0 percentage points", warned that "reported improvements of 2--3 percentage points may reflect evaluation noise", and recommends to "estimate pass@1 from multiple independent runs per task" plus power analysis and pass@k / pass^k.

Record per run: success, tokens, cost, wall time, diff size, and tail failures (re-orientation, unrequested builds, protected-file touches) — not just the mean. Attach the config manifest from §2. Gate on plugin/MCP load errors. UNVERIFIED: the exact optimal run count for SteerMe's stage mix has not been determined; start at five and increase if confidence intervals overlap small effects.

## 8. Recommendation

**The hypothesis holds, but only in a qualified form.** "SteerMe should define what each agent uses and how it behaves" is well supported: vendors themselves strip user-machine config for delegated runs, tool definitions carry a large token cost, and config precedence plus list-merging make inherited personal settings hard to reason about. "Agents leave their own tools at home" is right as a *default*, supported by security guidance on local MCP/hooks and by the `--bare` recommendation. What is NOT supported is the stronger claim that a clean harness is always *better*: the evidence is mixed — AGENTbench found no general improvement and +20% cost, while the five-run study found short concrete instructions helped. So the stable-basis claim is solid; the performance claim remains UNVERIFIED for SteerMe.

**Concrete policy:** (1) run headless tools in bare/clean mode by default; (2) define a versioned SteerMe base harness, persona YAML, stage prompts and tool set; (3) admit personal items only via an explicit named allow-list per persona/stage, reviewed for necessity; (4) never auto-load user hooks/plugins/MCP in unattended runs; (5) convert useful personal knowledge into short repo/team-owned instructions, lazy-loaded skills and ≤3 KB retrieved KB notes; (6) write a config manifest per call and fail CI on load errors; (7) decide any exception with ≥5 runs per condition, median, cost and tail metrics.

**What would change the answer:** a within-SteerMe A/B showing an allow-listed personal item produces a repeatable gain across ≥5 runs per arm with non-overlapping intervals; a tool that simply cannot function without a user-scoped integration; a vendor reversing its isolation defaults (e.g. `--bare` becoming the default for `-p`); or new evidence that long, always-loaded context instructions reliably help on SteerMe's specific task distribution.

---

## Sources

- Claude Code settings — https://code.claude.com/docs/en/settings
- Claude Code headless / Agent SDK — https://code.claude.com/docs/en/headless
- Claude Code cloud environments — https://code.claude.com/docs/en/cloud-environments
- Claude Code skills — https://code.claude.com/docs/en/skills
- OpenAI Codex agent approvals & security — https://developers.openai.com/codex/agent-approvals-security
- GitHub Copilot on GitHub.com/Mobile — https://docs.github.com/en/copilot/concepts/agents/coding-agent/about-coding-agent
- GitHub Copilot risks and mitigations — https://docs.github.com/en/copilot/concepts/security-governance-and-network-settings/risks-and-mitigations
- Cursor / Grok Build Cloud Agents — https://cursor.com/docs/background-agent (page now serves Grok Build docs)
- mini-SWE-agent — https://mini-swe-agent.com/latest/
- Devin Knowledge — https://docs.devin.ai/product-guides/knowledge
- OpenHands configuration options (legacy) — https://docs.all-hands.dev/openhands/usage/advanced/configuration-options
- Gloaguen et al., *Evaluating AGENTS.md* — https://arxiv.org/abs/2602.11988
- Hong et al., *Context Rot* — https://trychroma.com/research/context-rot
- Anthropic, *Introducing advanced tool use* — https://www.anthropic.com/engineering/advanced-tool-use
- MCP Security Best Practices (2025-11-25) — https://modelcontextprotocol.io/specification/2025-11-25/basic/security_best_practices
- AAIF, *Measuring AGENTS.md: What Five Runs Show* — https://aaif.io/blog/measuring-agents-md-what-five-runs-show-that-one-doesn-t
- Bjarnason et al., *On Randomness in Agentic Evals* — https://arxiv.org/abs/2602.07150
- OpenTelemetry GenAI attribute registry — https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/