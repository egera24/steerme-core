# Headless coding-agent pipelines: cache cold starts, context size, and session files

Research date: 2026-12-08. Provider and CLI docs are treated as authoritative; research papers as measurements. Claims not confirmed on an opened page are marked UNVERIFIED. Nothing here assumes a preferred tool.

## 1. How similar real systems solve it

Claude Code re-sends the whole conversation on every turn: "The model doesn't remember anything between requests" (code.claude.com/docs/en/prompt-caching). It orders requests as system prompt → project context → conversation so only a changed suffix is reprocessed, and keeps transcripts as JSONL per project. Codex provides `codex exec` for scripted runs plus `resume` and `fork` subcommands (developers.openai.com/codex/cli/reference). OpenCode offers `opencode run`, persistent sessions, and configurable auto-compaction. Antigravity scopes conversations to the working directory and offers both in-session `/compact` and on-disk `agy conversations compact`.

Framework-level analogues: OpenHands' `LLMSummarizingCondenser` keeps recent messages intact, preserves goals and critical files, and summarizes older events, claiming "Up to **2x reduction** in per-turn API costs" (OpenHands guide). SWE-agent compresses history through a `HistoryProcessor` (swe-agent.com architecture). CAT/SWE-Compressor makes context maintenance a callable tool with a structured workspace of stable task semantics, long-term memory, and short-term interactions (arXiv 2512.22087). Aider sends a symbol-level repo map with a token budget (aider.chat/docs/repomap.html); Cline auto-summarizes when nearing the context limit (docs.cline.bot/features/auto-compact).

## 2. Named techniques

- **Stable prompt prefix / layer ordering** — Claude Code's system/project/conversation ordering; exact prefix match, no per-segment caching.
- **Longer cache TTL** — 5m vs 1h (Anthropic); `prompt_cache_options.ttl`, `mode`, `prewarm`, `prompt_cache_breakpoint` (OpenAI); explicit TTL on supported Gemini models.
- **Keep-alive / priming** — Google states no guaranteed retention; OpenAI says "maintaining a session doesn't guarantee a cache hit."
- **Resume** — `claude -p --continue/--resume`, `codex exec resume`, `opencode run --continue/--session`, `agy -c`.
- **Fork/branch** — `--fork-session`, `codex exec fork`, OpenCode V1 `--fork`, Antigravity `/fork`.
- **Compaction/summarization** — `/compact` across CLIs; OpenHands condenser; Cline auto-compact.
- **Clearing old tool output / observation masking** — SWE-agent-style history filtering; OpenHands advertises an `observation_masking` condenser in search snippets only: UNVERIFIED on pages I opened.
- **Handoff/progress files** — no standard format found; my recommendation below, not a sourced convention.
- **Fresh session per task** — `/clear` or `/new`; stable prefix (AGENTS.md/CLAUDE.md) preserves warm-cache reuse across sessions.
- **Subagents** — a Claude Code subagent starts its own cache; a fork inherits the parent's prefix.
- **Repository maps, memory files, token budgets** — Aider `--map-tokens` (default 1k); AGENTS.md; Claude Code auto-compact window; OpenCode `keep.tokens`.
- **Rewind** — Claude Code `/rewind` hits "the earlier cache entry"; Antigravity `/rewind` also reverts files.

## 3. Provider cache facts

| Provider | Lifetime / isolation | Price and behavior |
|---|---|---|
| Anthropic | "By default, the cache has a 5-minute lifetime." 1h TTL at 2× write; exact prefix; org/workspace isolated; timer resets on hits | 5m write 1.25×, read 0.1× (0.05×/0.025× exceptions); "The cache is refreshed for no additional cost each time the cached content is used." Min cacheable prompt 512–4096 tokens by model; 20-block lookback. Not session-bound per docs, but exact prefix + same org/workspace required |
| OpenAI | GPT-5.6+: 30m write 1.25×, 12h write 2.5×, read 0.1× (0.05× on some models); min 1,024 visible tokens; caches on individual machines, not shared across orgs/regions. Earlier models: `in_memory` ~5–10 min inactive (up to 1h), `24h` ~30 min (up to 24h) | "Prompt caching is enabled by default for supported OpenAI models." `prompt_cache_key` routes/accounts but doesn't guarantee a hit; "Summarization, compaction, or context truncation can change the prefix and reset cache reuse." |
| DeepSeek | "usually within a few hours to a few days"; default on, full prefix-unit match; best-effort | "The cache system works on a \"best-effort\" basis and does not guarantee a 100% cache hit rate." `deepseek-flash` hit $0.003/$0.006 vs miss $0.15/$0.30 per 1M (off-peak/peak); `v4-pro` hit $0.022/$0.044 vs miss $0.66/$1.32 |
| Google Gemini | Implicit caching default on 2.5+; best-effort RAM up to 24h, Gemini 4 encrypted SSD up to 12h; project-isolated; "no guaranteed retention window or cost savings" | 4,096-token min; 95% cached-input discount on Gemini 4, up to 90% on 3/2.5; last 2,050 tokens always billed standard; new turn needs ≥2,050 tokens to cache full prior request; `thinking_level` change invalidates 100%; adding/reordering tools invalidates system+history; no explicit caching on Gemini 4 |

Claude Code adds its own rules: main conversation gets 1h TTL on a subscription within plan usage, otherwise 5m; set `promptCacheTtl`/`CLAUDE_CODE_PROMPT_CACHE_TTL`. Cache is effectively scoped to machine+directory; parallel sessions in the same directory can share it, sequential sessions only if the startup git snapshot matches (code.claude.com/docs/en/prompt-caching).

## 4. Four CLI facts (headless)

| CLI | Non-interactive resume / fork | Compaction & context control headless | Observability |
|---|---|---|---|
| Claude Code | `claude -p --continue`, `--resume <id|path>`, `--fork-session`; caveat: `claude -p --resume <session>` typed at a terminal attaches to a running background session unless piped I/O or `--output-format json` is present | `auto` auto-compact window by default, configurable in settings; explicit mid-run `/compact` in `-p` UNVERIFIED | JSON with `session_id`, `total_cost_usd`, `cache_creation_input_tokens`, `cache_read_input_tokens`, `ephemeral_1h/5m_input_tokens` |
| Codex | `codex exec resume --last/--all`; `codex exec fork <SESSION_ID> [PROMPT]`; `--worktree` on new/forked runs | `/compact`, `/clear`, `/status`, `/fork` are TUI slash commands; headless auto-compaction config UNVERIFIED | `--json` NDJSON, `--output-last-message` |
| OpenCode | `opencode run --continue`, `--session <id>`, `--archived`; V1 TUI supports `--fork` with `--continue/--session`; V2 headless `--fork` UNVERIFIED (API session endpoints exist) | Auto compaction default true; `keep.tokens` default 15000; `buffer` "15%" (min 16k); manual `opencode api post /api/session/<id>/compact --data '{}'`; native compaction is OpenAI-Responses-specific and not portable | `opencode stats --cost --json`, `--format json` |
| Antigravity | `agy -p`, `-c`/`--continue`, `--conversation <id>`; stream-json in+out keeps one process and reuses warmed conversation; non-interactive `/fork` UNVERIFIED | `/compact` works headless when resuming (`agy -c -p "/compact ..."`) unless `--disable-slash-commands`; `agy conversations compact` shrinks idle SQLite sessions ≥10MB, untouched 10min, with backups | `usage.cache_read_tokens`, `/context`, `--print-timeout` |

## 5. Moment-specific guidance from sources

- **Retry after a failing test:** no source gives a fixed second count; that threshold is UNVERIFIED. Retry in the same session with unchanged model, effort, and tool set so the prefix stays warm. Track time since last request against the active TTL.
- **Fix after a review:** keep the session if the review is still relevant and the cache is warm; otherwise compact at the natural boundary. Claude Code advises "save `/compact` for natural breaks between tasks." If a path was abandoned, `/rewind` beats compaction because it reuses an already-cached prefix.
- **Next task in the same group:** prefer a fresh session with a stable shared prefix; Claude Code says same-directory parallel sessions can read each other's cache, sequential ones only with a matching git snapshot. Antigravity scopes histories per directory to avoid "context pollution."
- **Human pause of hours or days:** assume a cold cache. Resume by ID and supply a handoff file; Claude Code notes compaction "costs the most when you resume an old session." For long idle gaps, 1h/12h/24h TTLs are the only provider-supported way to avoid reprocessing.
- **Timeout or crash:** resume by ID; set `CLAUDE_CODE_RESUME_INTERRUPTED_TURN=1` to continue the interrupted turn. Provider caches are best-effort and machine-local, so budget for a cold write.
- **Switching provider:** start a new session with a handoff; no cache crosses providers, regions, or orgs. Model or tool-set changes also break the prefix (Gemini's `thinking_level` change invalidates 100%).

## 6. Measured evidence vs. opinion

Measurements: Compact-Bench (arXiv 2610.31710) covers 35 SWE-bench repairs, 146 sessions, 106 production chains; damage ranged "5-64% of 22 full-history successes"; LLM summaries retained at most 16.0% of recurring details vs 79.1% for mechanical extraction. The Compaction Cliff paper (arXiv 2608.22752) measured Claude Code's `/compact` on Sonnet 4.6 preserving 53% of safety rules after one round and 10% after five. AutoCompact (arXiv 2610.02163) improved pass rates by "+9.2\% and 5.0\%" on two SWE-bench variants, including a 16K window with fallback compaction. CliffCompaction (arXiv 2609.26779) cut cost "by up to 50%" by only truncating/dropping content and never compacting a compaction; SWE-Compressor (arXiv 2512.22087) reached 57.6% on SWE-Bench-Verified. OpenAI's docs give ~70% and >90% cache-hit examples explicitly labeled possible outcomes, not universal rates. OpenHands' 2× cost claim is a vendor blog measurement.

Disagreement is real: summarizer-centric studies show state loss, while trained/proactive compaction and faithful-truncation studies show gains. Differences lie in what is preserved, when compaction fires, and the benchmark.

## 7. Standards or conventions

There is no formal standard for session-file format, compaction triggers, or handoff schema. The closest widely adopted convention is AGENTS.md — "A simple, open format for guiding coding agents, used by over 60k open-source projects" (agents.md), now stewarded under the Linux Foundation. Provider caching APIs and each CLI's transcript format are de facto, not interoperable, conventions.

## 8. Recommendation and decision rules

Default to **one fresh session per task** with a stable shared prefix (AGENTS.md, fixed model/effort/tools) and a short handoff file. Resume only when the next turn needs the same conversation's detail.

1. Keep the session when the next turn starts within the active TTL and no prefix-changing action occurred.
2. Pin model, effort, and tool set at the start; defer switches to task boundaries.
3. Compact only at natural breaks; never compact a compaction; prefer mechanical extraction of must-survive facts over free-form summaries.
4. Rewind instead of compacting when abandoning a path.
5. After pauses beyond the TTL, after crashes, or on provider switch, resume with a handoff and expect one cold write.
6. Clean disk sessions by age/size; Antigravity's 10MB/10min thresholds are tool defaults, not universal limits.

Numbers the pipeline should record per turn: session ID and model/effort/tool-set hash; git snapshot hash; seconds since last request; `cache_read_input_tokens`, `cache_creation_input_tokens` (and 1h vs 5m split); context tokens before/after compaction and compaction duration; recurring-details retention on sampled handoffs; session file bytes; `total_cost_usd`; task success. Thresholds above are sourced only from the provider/CLI docs cited; anything else is a local policy to be tuned from these measurements.

## Sources

- [Anthropic prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)
- [How Claude Code uses prompt caching](https://code.claude.com/docs/en/prompt-caching)
- [Claude Code headless mode](https://code.claude.com/docs/en/headless)
- [Claude Code sessions](https://code.claude.com/docs/en/sessions)
- [OpenAI prompt caching (developers)](https://developers.openai.com/api/docs/guides/prompt-caching)
- [OpenAI prompt caching (platform)](https://platform.openai.com/docs/guides/prompt-caching)
- [Codex CLI reference](https://developers.openai.com/codex/cli/reference.md)
- [DeepSeek KV cache](https://api-docs.deepseek.com/guides/kv_cache)
- [DeepSeek pricing](https://api-docs.deepseek.com/quick_start/pricing.md)
- [Gemini caching](https://ai.google.dev/gemini-api/docs/generate-content/caching)
- [OpenCode CLI](https://opencode.ai/docs/cli/)
- [OpenCode CLI commands](https://opencode.ai/docs/cli/commands/)
- [OpenCode compaction](https://opencode.ai/docs/compaction/)
- [OpenCode V1 CLI](https://opencode.ai/v1/docs/cli)
- [Antigravity headless](https://antigravity.google/docs/cli/headless)
- [Antigravity resume](https://antigravity.google/docs/cli/commands/resume)
- [Antigravity conversations](https://antigravity.google/docs/cli/conversations/)
- [Antigravity compact](https://antigravity.google/docs/commands/compact/)
- [OpenHands condenser architecture](https://docs.openhands.dev/sdk/arch/condenser)
- [OpenHands context condenser guide](https://docs.openhands.dev/sdk/guides/context-condenser)
- [OpenHands condensation blog](https://openhands.dev/blog/openhands-context-condensensation-for-more-efficient-ai-agents)
- [SWE-agent architecture](https://swe-agent.com/latest/background/architecture/)
- [Aider repo map](https://aider.chat/docs/repomap.html)
- [Aider prompt caching](https://aider.chat/docs/usage/caching.html)
- [Cline auto-compact](https://docs.cline.bot/features/auto-compact)
- [AGENTS.md](https://agents.md/)
- [Compact-Bench](https://arxiv.org/abs/2610.31710)
- [CliffCompaction](https://arxiv.org/abs/2609.26779)
- [Context as a Tool / SWE-Compressor](https://arxiv.org/abs/2512.22087)
- [The Compaction Cliff](https://arxiv.org/abs/2608.22752)
- [AutoCompact](https://arxiv.org/abs/2610.02163)