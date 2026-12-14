# Agent setup: the owner's full personal setup, or one SteerMe defines (2026-12-11)

For the whiteboard session before phase 3. The owner asked whether agents should keep loading the whole personal
setup (global instructions, skills, plugins, hooks, MCP servers) or leave it at home, with SteerMe defining what
each agent uses. In phase 2 (question 11, 2026-12-08) the owner chose the full setup; this research reopens that.
Six lanes got the same neutral [brief](2026-12-11-agent-setup-lanes/brief.md), which stated the owner's hypothesis as a claim
to test:
[Gemini Neon](2026-12-11-agent-setup-lanes/gemini-neon.md) (Gemini 4 Neon, high),
[Opus](2026-12-11-agent-setup-lanes/opus.md) (Claude Opus 5.5, high),
[Sonnet](2026-12-11-agent-setup-lanes/sonnet.md) (Claude Sonnet 5.5, high),
[DeepSeek](2026-12-11-agent-setup-lanes/deepseek.md) (V4.1 Flash, high),
[Hy4](2026-12-11-agent-setup-lanes/hy4.md) (Hy4 Flash, medium, through RouteMe) and
[Codex](2026-12-11-agent-setup-lanes/codex.md) (GPT-6 Luna, high).
The Claude and Codex lanes ran without the owner's user settings, hooks, skills and MCP servers. The lane files are
unchanged and may contain errors. This page says what was checked. The reviewer (Claude) is the same maker as two
lanes; where only those two say something, it is marked.

## What all six lanes say

- **Unattended and hosted agents start clean and add things back by name.** Copilot's cloud agent, Codex cloud,
  Cursor cloud agents, Devin, SWE-agent and the agent frameworks build the agent from repo-level or declared
  configuration; none carry a developer's home-directory setup. Local CLIs load everything by default, and their
  vendors document switches to turn that off for scripts (Claude `--bare` / `--setting-sources` /
  `--strict-mcp-config`, Codex `--ignore-user-config`, Aider `--config`).
- **The hypothesis holds for stability, safety and cost; "better" is not proven.** No study compares a personal
  setup with a clean one for coding agents. The indirect evidence: long or distracting context and big tool sets cost
  tokens and can lower accuracy; short, specific project instructions and small focused skills can help.
- **A fingerprint alone doesn't fix it** ("visibility is not control"): recording the personal setup shows drift but
  keeps the token cost, the drift itself and the hooks and MCP servers running unreviewed.
- **Keep the project's own `AGENTS.md` / `CLAUDE.md`, short.** It is the cheap part (about 2,400 of the measured
  tokens) and the only part with measured upside.
- **SteerMe's own ≤3-note knowledge-base injection is the right shape**, and makes the knowledge-base MCP server in
  every agent largely redundant.
- **Record what actually loaded** on every call (tool version, model, tools, MCP servers, plugins, skills, instruction
  files), not only what SteerMe asked for. Claude's start event reports it.
- **Small accuracy differences can't be proven at one person's volume.** Single runs vary by several points; judge a
  change on tokens, run-to-run variance and permission problems, and only on large quality differences.
- **Recommendation: option (c)** in every lane: a SteerMe-defined base, the project's instructions kept, and an
  explicit, named allow-list of extra items per persona or stage, plus the loaded-setup record.

## Where they differ

| Question | Gemini Neon | Opus | Sonnet | DeepSeek | Hy4 | Codex |
|---|---|---|---|---|---|---|
| Hypothesis | Yes, with one refinement | Mostly; not for accuracy | For stability and safety; partly for "better" | Stable yes, "better" not yet | Qualified yes | Mostly |
| Start the allow-list with | Named skills / MCP where a stage needs them | **Nothing**; add an item only after a replay shows it helps | ≤3 skills + few MCP servers per persona, pinned | Exactly two: the KB server, read-only, for spec/plan/review only | Named items, reviewed | Named, versioned items |
| Knowledge-base MCP server in agents | Off (Prompt Factory does it) | Off; read-only if ever | Off | On, read-only, for spec/plan/review | Lazy retrieval | Not specific |
| Keep the full setup as a separate persona | — | Yes, a "personal" persona for comparison | — | Yes, an "explore" persona, never mixed into measurements | — | Yes, as a comparison arm |
| Stricter for some stages | Per stage | Per-stage profiles | Strict for read-only, review and git; allow-list only for edit stages | Per stage | — | — |
| How to judge it | 25–30 past tasks × 3 runs, paired | 20–30 tasks × 3–5 runs | 10–20 real tasks × 3, two weeks; ignore < ~15 points | 15–25 past changes × 5, paired | ≥5 runs, median | Small paired pilot, then power analysis |
| Extra options named | SteerMe skill bundle in the cross-tool skills format | SteerMe-owned config folder per tool (`CLAUDE_CONFIG_DIR`, `CODEX_HOME`) | Per-persona home folder; container per run (heavy) | SteerMe plugin folder; two-mode split | Lazy-loaded knowledge; setup scripts | — |
| Instruction files | +4% (developer-written) / cost +20% | Roughly neutral; cost direction differs by study | Disagreement: ETH study no vs Vercel yes for targeted docs | "Buy efficiency, not correctness" | Mixed; short concrete ones help | Usage ≠ effect |

Only the two Claude lanes raised: auto memory and `~/.claude.json` are read even when settings sources are off
(Opus), and user permission rules are still read in bare mode (Sonnet, checked below).

## Claims checked

| Claim | Verdict |
|---|---|
| Claude docs: `--bare` is "the recommended mode for scripted and SDK calls that don't need hooks" and will become the `-p` default | **Confirmed** ([headless docs](https://code.claude.com/docs/en/headless)) |
| Bare mode doesn't use the claude.ai (subscription) login; it needs an API key | **Confirmed** (same page). So `--bare` would change how the owner pays |
| `--setting-sources` + `--strict-mcp-config` + `--disable-slash-commands` isolate without bare mode and keep the subscription login | **Confirmed on this PC**: the Opus, Sonnet and smoke-test lanes ran this way on the owner's subscription; Sonnet started at 8,611 tokens |
| Codex `--ignore-user-config` keeps login | **Confirmed on this PC** (the Codex lane ran with it; the CLI help says auth still uses `CODEX_HOME`); 15,914 start tokens |
| Without `--bare`, `claude -p` runs a project's hooks and MCP servers "even in a folder you've never trusted", with no prompt | **Confirmed** (headless docs) |
| Bare mode skips plugins | **Wrong in part**: the docs list hooks, skills, commands, subagents, MCP servers, auto memory and CLAUDE.md; a plugin can be added with `--plugin-dir` |
| Settings files and their permission rules are still read in bare mode | **Confirmed** (headless docs). User allow rules can still apply |
| Claude's `system/init` event reports model, tools, MCP servers and plugins, with error fields | **Confirmed** on the docs and on this PC: with the full setup it lists 49 tools, the owner's plugins, skills and plugin MCP servers (several "needs-auth"), version 2.1.328, and the call started at 45,121 tokens |
| Gloaguen et al.: context files "do not generally improve task success rates" and raise cost over 20% | **Confirmed** (abstract). Lanes' "keep it minimal" advice is not in the abstract (full text not read) |
| Single-run pass@1 varies 2.2–6.0 points (Randomness in Agentic Evals) | **Confirmed** |
| Anthropic Tool Search: 49% → 74% (Opus 4), 79.5% → 88.1% (Opus 4.5); 58 tools ≈ 55K tokens | **Confirmed** (vendor-reported) |
| Opus: the knowledge-base server's write tools could let a "read-only" stage write | **Wrong for today's code**: SteerMe's Claude and OpenCode adapters allow only the three read actions of the knowledge base in read-only calls. Hooks, though, run outside those rules |

Not checked: SkillsBench, the Vercel post, MCPVerse, RAG-MCP, the Check Point CVEs, Devin and Cursor docs, the
OpenTelemetry attribute names, and every sample-size estimate. No lane could verify how to isolate OpenCode's global
config or Antigravity's.

## Options for SteerMe

| Option | Backed by | Start tokens (Claude) | Effort | When it fails | Owner loses |
|---|---|---|---|---|---|
| **(a) Full personal setup** (today) | none as a default; three lanes keep it as a separate comparison persona | ~45,000 | none | silent drift; hooks and MCP run unreviewed; days not comparable | nothing in features |
| **(b) Nothing personal** | all as the base; none as the whole answer | ~8,400 (bare, loses project file) – ~10,800 | high | needs a skill SteerMe didn't foresee; bare needs an API key | personal skills and conventions |
| **(c) Base + named allow-list per persona/stage** | all six | ~10,800 + each named item | medium: a short list per persona, per-tool translation | the list grows back into (a); a listed item changes underneath unless pinned | unlisted conveniences |
| **(d) Personal setup, fingerprinted** | all six as an add-on, none alone | ~45,000 | low–medium | visibility, not control | little |
| **(e) SteerMe-owned config folder or skill bundle per tool** | Gemini, Opus, DeepSeek, Sonnet, Hy4 | low | medium | login may not carry over (untested) | ad-hoc personal items |
| **(f) Full setup only as an "explore/personal" persona** | Opus, DeepSeek, Codex | — | low | tempting to mix results | — |

## Reviewer's view

The six lanes agree more than on any earlier topic, and the two Claude lanes add nothing that the other four
contradict. My earlier recommendation in this conversation (record the tool's version and a fingerprint of the
loaded setup) is what the lanes call option (d); they agree it is worth doing but say plainly it is not enough on its
own, and I accept that. In phase 2 I proposed the trimmed setup (close to (c) with an empty list); the owner chose the
full setup then. On this evidence I would choose (c) with an empty starting list (Opus's version), keep the full setup
as a separate persona for comparison, record what loaded on every call, and use `--setting-sources` rather than
`--bare` because the owner is on a subscription. OpenCode and Antigravity need a hands-on isolation test first.

## How the lanes did

| Lane | Seconds | Tokens in / out | Evidence |
|---|---|---|---|
| Gemini Neon | 606 | 1,221,115 / 32,813 | Widest; many studies with numbers; Antigravity facts unverified |
| Opus | 349 | 1,813,616 / 24,545 | Careful, flags its own inferences; one wrong inference about KB writes |
| Sonnet | 299 | 961,335 / 25,228 | Most security detail (hooks, CVEs); honest about snippet-only claims |
| DeepSeek | 340 | 188,697 / 21,185 | Clear options; good point on overlap vs count of tools |
| Hy4 | 196 | 271,204 / 16,462 | Solid on vendor docs; thinner on studies |
| Codex | 157 | 973,731 / 6,693 | Shortest; most cautious about evidence; Cursor not reached |

## Sources checked by the reviewer

- [Run Claude Code programmatically](https://code.claude.com/docs/en/headless) — accessed 2026-12-11: "`--bare` is the recommended mode for scripted and SDK calls that don't need hooks"
- [Claude Code CLI reference](https://code.claude.com/docs/en/cli-reference) — accessed 2026-12-11: "Disable all skills and commands for this session"
- [Evaluating AGENTS.md](https://arxiv.org/abs/2602.11988) — accessed 2026-12-11: "providing context files does not generally improve task success rates"
- [On Randomness in Agentic Evals](https://arxiv.org/abs/2602.07150) — accessed 2026-12-11: "single-run pass@1 estimates vary by 2.2 to 6.0 percentage points"
- [Anthropic: Advanced tool use](https://www.anthropic.com/engineering/advanced-tool-use) — accessed 2026-12-11: "58 tools consuming approximately 55K tokens before the conversation even starts"
- Local runs on 2026-12-11: `claude` 2.1.328 `system/init` with the full setup (45,121 start tokens); lanes run with
  `--setting-sources project,local --strict-mcp-config --disable-slash-commands` (Sonnet 8,611) and Codex
  `--ignore-user-config` (15,914), both on the owner's own logins.

## Corrected while building (2026-12-12)

Asked each tool, started clean in a throwaway project, which instructions, skills and servers it could see.

| Tool | Switches in this research | What still loaded | What works |
|---|---|---|---|
| Claude 2.1.328 | `--setting-sources project,local --strict-mcp-config --disable-slash-commands` | the personal `CLAUDE.md` and the auto-memory folder | plus `claudeMdExcludes` and `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` |
| Codex 0.174.0 | `--ignore-user-config` | the personal `AGENTS.md` and skills | a `CODEX_HOME` of its own, with its own login (not tried) |
| OpenCode 2.4.4 | untested then | - | `OPENCODE_CONFIG_DIR` (own folder) and `OPENCODE_DISABLE_CLAUDE_CODE=1` |
| Antigravity 1.5.29 | untested then | - | a home folder of its own (`USERPROFILE`) |

So the claim above that the three Claude switches isolate was wrong in part: the Claude lanes of this research had the
owner's `CLAUDE.md` in view.
