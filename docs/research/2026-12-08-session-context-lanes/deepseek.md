# Cold starts, context size, and session size in headless coding pipelines

## 1. What comparable systems actually do

| System | Mechanism | Source |
|---|---|---|
| **Claude Code** | Whole harness built around prefix caching: static system prompt + tools → CLAUDE.md → session context → messages. Compaction is a *forked* call reusing the parent's exact prefix; auto-compact window configurable (`--autocompact`, `/autocompact 500k`); `/clear` between unrelated tasks; subagents get their own window and cache. | [prompt-caching doc](https://code.claude.com/docs/en/prompt-caching), [context window](https://code.claude.com/docs/en/context-window), [blog](https://claude.com/blog/lessons-from-building-claude-code-prompt-caching-is-everything) |
| **Codex CLI** | Stateless requests (no `previous_response_id`, for ZDR); appends config changes as *new* messages instead of editing earlier ones; compacts via `/responses/compact` when `auto_compact_limit` is exceeded, returning an opaque `encrypted_content` item. | [Unrolling the Codex agent loop](https://openai.com/index/unrolling-the-codex-agent-loop/) |
| **OpenCode** | Summary compaction (default keep ≈15 000 tokens, buffer 15% ≥16k), *background* summary written ahead of the threshold, native OpenAI compaction as an encrypted checkpoint, manual compaction via API even when `auto` is false. | [Compaction](https://opencode.ai/docs/compaction) |
| **Antigravity CLI** | Headless runs stateless; `-c`/`--conversation` resume; `--input-format stream-json` keeps one process alive across turns ("reuse the warmed-up conversation"); `cache_read_tokens` in output. | [Headless mode](https://antigravity.google/docs/cli/headless) |
| **OpenHands** | "Condenser" abstraction: `LLMSummarizingCondenser` (default), `ObservationMaskingCondenser`, `RecentEventsCondenser`, `PipelineCondenser`; thresholds in event counts. | [Condenser architecture](https://docs.openhands.dev/sdk/arch/condenser) |
| **SWE-agent** | `last_n_observations` history processor replacing old outputs with "Old environment output: (n lines omitted)"; docs warn it breaks caching; `cache_control` processor exists for Anthropic. | [History processors](https://swe-agent.com/latest/reference/history_processor_config) |
| **Aider** | Repository map (tree-sitter + graph ranking) sent with each request, `--map-tokens` defaults to 1k, expanded dynamically. | [Repo map](https://aider.chat/docs/repomap.html) |
| **Cline** | Auto Compact summarises near the limit; docs claim the summarisation "leverages your existing prompt cache"; falls back to rule-based truncation for some models. | [Auto Compact](https://docs.cline.bot/features/auto-compact) |
| **Manus** | Treats KV-cache hit rate as the top metric; append-only context; file system as external memory; "mask, don't remove" tools; `todo.md` recitation. | [Context engineering](https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus) |
| **Spec Kit** | Spec → plan → tasks → implement → converge, with persisted artefacts under `.specify/` and a human review between steps. | [spec-kit](https://github.com/github/spec-kit) |

Pattern: vendors converge on *stable prefix + append-only + compaction that reuses the prefix*, and diverge on *whether old observations are masked*.

## 2. Techniques: what they solve, cost, failure mode

- **Compaction / summarisation** — solves window overflow. Costs a summarisation request (cheap only if prefix-cached) and irreversibly loses detail; OpenCode says plainly "Compaction is lossy". Fails when the summary request itself is cold or the history is mostly fixed instructions.
- **Clearing old tool output / observation masking** — solves window growth cheaply, no model call. Cuts cost roughly in half in the SWE-bench study. Fails on caching: SWE-agent's docs say "using this history processor will break prompt caching", because the prefix mutates every turn.
- **Handoff / progress files** — solves session growth and survives pauses and provider switches; Spec Kit and Manus both externalise state (`todo.md`, `.specify/`). Cost: the model must re-read files (cheap; a repo map or `AGENTS.md`/`CLAUDE.md` bounds exploration). Fails if the handoff omits the failing test or the reason a decision was made.
- **Fresh session per task** — cheapest correct option at task boundaries; matches Claude Code's "/clear when switching to unrelated work". Fails when the task needs tacit context not written down.
- **Resume** — preserves everything, but the first request after a gap is uncached: Claude Code documents that "your first message after a break longer than the cache lifetime misses the cache". Fails hardest exactly in the human-approval case.
- **Fork** — new session ID over the same prefix, so the first request still hits cache (`--fork-session`; Claude Code's `/fork`). Fails when the fork's instructions are prepended rather than appended.
- **Subagents** — isolate verbose output; they get their own cache and do *not* read the parent's (`subagent ... doesn't read the parent's cache`). Fails as a cost saving if used for the main line of work.
- **Repository maps / memory files** — bound re-reading after a cold start (Aider 1k-token map; CLAUDE.md/AGENTS.md). Fails when they drift from the code.
- **Longer cache lifetime** — Anthropic 1 h, OpenAI 12 h, Gemini best-effort 24 h. Cost: Anthropic 1 h writes are 2× input; OpenAI 12 h writes 2.5×. Fails as a saving when work never idles past 5 minutes.
- **Cache keep-alive / prewarm** — OpenAI documents `prompt_cache_options.prewarm`; Gemini warns "priming or periodic keep-alive requests do not guarantee that a prefix stays cached". Fails silently, and keep-alives cost read tokens.
- **Stable prompt prefix** — the single highest-leverage technique; free. Fails on timestamps, non-deterministic JSON/tool ordering, mid-session tool or model changes.
- **Token budgets** — bounded windows (`--max-turns`, `--max-budget-usd`, `buffer`, `keep.tokens`). Fails if the budget is spent before the task's verification step.

## 3. Provider facts (official docs)

| | Anthropic | OpenAI | DeepSeek | Google |
|---|---|---|---|---|
| TTL | 5 min default, 1 h option | 30 min default, 12 h option (Responses API) | "a few hours to a few days", best effort | best-effort 24 h RAM, up to 12 h SSD on Gemini 4 |
| Write | 1.25× (5 m), 2× (1 h) | 1.25× (30 m), 2.5× (12 h) | none | none |
| Read | 0.1× (0.05× on newest Opus/Sonnet; 0.025× Fable) | 0.1× (0.05× on some GPT-6.x) | $0.003 vs $0.15 per MTok off-peak = 0.02× | 95% cheaper on Gemini 4 (≈0.05×) |
| Automatic? | Opt-in field (`cache_control`), incl. one top-level field | "enabled by default" | "enabled by default for all users" | "enabled by default on all Gemini 2.5 and newer models" |
| Cross-session share | Yes within org/workspace, exact prefix; "Different organizations never share caches" | Yes within org/region, but "Caches are not shared across organizations" and machine-local | Yes, disk cache keyed on prefix units | Yes, project-isolated; "Independent stateless requests ... can share an implicit cache entry" |
| Minimum prefix | 512–4096 tokens by model | 1 024 visible tokens (GPT-5.6+) | not documented | 4 096 (Gemini 4) |

Two practical consequences: Anthropic/OpenAI charge a write premium, so a *cold rewrite* after a long gap costs 1.25–2.5× input on the whole prefix; DeepSeek/Google have no write premium, so rewriting is merely the normal input price. Google also recomputes a trailing 2 050-token window every call.

## 4. Tool facts (official docs)

| | Resume (non-interactive) | Fork | Compaction control headless |
|---|---|---|---|
| Claude Code | `-p --resume <id/name>`, `-p --continue` | `--fork-session` with `--resume`/`--continue`; `--session-id` | `--autocompact <auto\|tokens>`, `/compact` with focus text, `idleCompaction` setting, `promptCacheTtl=1h`, `--max-turns`, `--max-budget-usd`, `--bare` |
| Codex CLI | `codex exec resume --last`, `codex exec resume <ID>` (reuses cwd, sandbox, roots) | none documented | `auto_compact_limit` (auto), `compact_prompt`, `model_auto_compact_token_limit_scope`; `--ephemeral` to not persist rollouts |
| OpenCode | `opencode run --continue`, `opencode run --session ses_…` | not documented on the CLI commands page (`--fork` appears only in third-party docs — UNVERIFIED) | `compaction.auto`, `keep.tokens`, `buffer`, `background`, `agents.compaction.model`, manual `POST /api/session/:id/compact` |
| Antigravity | `agy -p … -c`, `agy --conversation <id>` | not in the headless flag table; `/fork` documented only as an interactive command | `--print-timeout`; no compaction flag in the headless reference — UNVERIFIED |

## 5. What sources recommend at each moment

- **Retry seconds after a failing test.** No primary source I found recommends a wait. All four CLIs' documented loops re-invoke immediately and let the test output drive the next edit. A deliberate backoff for *test* failures is UNVERIFIED; documented backoff concerns API/rate-limit errors only.
- **Fix after a review.** Keep the reviewer in a fresh context (different vendor) but give it a written artefact, not the author's transcript — Spec Kit's "reviewing each result before continuing" and OpenCode's summary format ("Objective / Next Move") are the closest documented patterns. Then fix in a *new* session seeded with the review file plus the diff: the author session's cache is cold anyway if the reviewer ran in another vendor.
- **Next task in the same group.** Same session is defensible *if* the gap is seconds and the prefix is unchanged; Claude Code's own advice is to clear at task boundaries and compact "at a natural break in your work, such as between tasks". Given per-task reviews by another vendor, cache is already cold — start fresh with the task file.
- **After a human pause of hours/days.** Do not resume. Anthropic's 1 h cache is the longest paid option and still expires; Claude Code documents the cold first turn; OpenCode's background summary is "Skipped ... after a break longer than the prompt cache lifetime", and held summaries are lost on restart. Rebuild from the handoff file.
- **After timeout/crash.** Resume, then inspect: all four support resumption, and Codex explicitly reuses cwd/sandbox. Watch for double-applied edits — resumption replays history, not filesystem state.
- **Switching provider.** Only at a task boundary, via a handoff file. The Claude Code team's arithmetic: at 100k tokens it is "more expensive to switch to Haiku than to have Opus answer". Cross-vendor switching always pays full input.

## 6. Evidence

**Measured.** Lindenbauer et al. (NeurIPS 2025 DL4Code), SWE-bench Verified, SWE-agent, five models: observation masking "halves cost relative to the raw agent while matching, and sometimes slightly exceeding, the solve rate" of LLM summarisation; their hybrid cuts a further 7% / 11%. Example: Qwen3-Coder 480B $0.61 vs $1.29 per instance, solve rate 54.8% vs 53.8%. ([paper](https://arxiv.org/abs/2508.21433), [repo](https://github.com/JetBrains-Research/the-complexity-trap))

**Measured/derived by vendors.** OpenAI's own arithmetic: one write plus one full read costs 1.35× the input cost versus 2× for two uncached passes; one write plus nine reads costs 2.15× versus 10×. Manus reports ~100:1 input:output token ratio and a 10× cached/uncached price gap. Claude Code's compaction fork is described as "a cache hit at one tenth the price".

**Opinion, clearly labelled.** Manus: "the KV-cache hit rate is the single most important metric for a production-stage AI agent". Anthropic: monitor hit rate "like you monitor uptime". Aider's repo map is argued, not measured, in its docs.

**Where sources disagree.** (a) Masking: the Complexity Trap finds masking as good as summarisation, while SWE-agent's docs say masking "will break prompt caching" — both can be true because the paper measures dollars per instance end-to-end, not cache-hit rate. (b) Compaction timing: Codex aims to remove manual `/compact` in favour of automatic compaction; community reports in OpenAI's forum describe auto-compaction firing mid-task and losing plan state, and practitioners argue for compacting far earlier than the limit (20% vs 90% — blog opinion, not measurement). (c) Native vs summary compaction: OpenCode notes an encrypted checkpoint "only works with the same provider and model", which rules it out for a multi-vendor pipeline.

## 7. Standards

There is no standard. No RFC, ISO or cross-vendor specification covers agent context handoff, compaction, or session resumption. The closest things are: each vendor's own cache/compaction API semantics (mutually incompatible), the agent-client protocol/ACP used for editor integration (transport, not context policy), and the SWE-agent "agent-computer interface" paper's conventions for tool design. Treat any claim of an industry standard for handoff files as UNVERIFIED.

## 8. Recommendation for this pipeline

**Core principle.** Split the three goals across three different boundaries, because one mechanism cannot serve all three: cache warmth is a property of the *prefix*, context size of the *window*, session size of the *transcript*.

1. **Never resume across a pause longer than the provider's TTL.** Record the TTL per provider (Anthropic 5 m unless you set 1 h; OpenAI 30 m unless 12 h; DeepSeek hours-days; Gemini best-effort). Rule: if `now − last_request > TTL`, start a new session from the handoff file. This is the only rule that saves real money on the "hours to days" gap, and it is directly supported by the cold-turn documentation in all four providers.
2. **Set Anthropic TTL to 1 h only for steps whose inter-step gap is usually 5–60 minutes**; keep 5 m when the next call is seconds away, since Anthropic says 1 h is for prompts sent less often than every 5 minutes and costs 2× to write. For OpenAI, 30 m for session context, 12 h only for the shared immutable prefix (spec, constitution, repo map) — it costs 2.5× to write.
3. **One session per task, one prefix shared by all tasks.** Put spec, plan, conventions, repo map and tool set in an immutable prefix; never let a timestamp, a task ID, or the current test output enter it. This is the highest-return change and requires no provider feature.
4. **Compact at task boundaries, not at 90%.** Use the CLI's own cache-aware path where it exists (Claude Code `/compact`, OpenCode background compaction, Codex automatic). Custom summarisation must reuse the parent prefix; a separate "summarise this" call is the documented cost trap. Set OpenCode's `buffer`/`keep.tokens` (defaults 15%/15 000) and Claude Code's `--autocompact` deliberately rather than accepting defaults for a 1M-token model.
5. **Mask, don't compact, inside a task; compact between tasks.** Masking old tool output is the best-measured cheap lever, but it invalidates the prefix each turn — acceptable only when the next call is seconds away and the session is short. Anthropic/OpenAI write premiums make per-turn remasking expensive; DeepSeek/Google (no write premium, 0.02–0.05× reads) tolerate it.
6. **Handoff file is the contract.** Fixed schema: objective, decisions with reasons, files touched, current failing test and its last output, next action. Write it at every step boundary, not only at compaction, so a crash, a pause and a provider switch all cost the same to recover from.
7. **Fork for the reviewer; never re-use the author's session.** A different vendor cannot read the author's cache, so give the reviewer the diff + spec + handoff and accept full input cost — it is bounded and small.
8. **Do not switch models mid-task** for cost reasons; the documented arithmetic says a switch usually costs more than finishing.

**Thresholds with source backing** (use only these; everything else is a guess): 5 min vs 1 h TTL decision; Anthropic cache minimum 512–4 096 tokens by model; OpenAI minimum 1 024 visible tokens; Gemini 4 096; OpenCode `keep.tokens` 15 000 and `buffer` 15%/16k; Aider `--map-tokens` 1k.

**Numbers to record per step** (so the choice can be checked, not argued): model + provider + TTL in effect; `cache_read_input_tokens`, `cache_creation_input_tokens`, `input_tokens`, output tokens (Anthropic fields; OpenAI `cached_tokens`/`cache_write_tokens`; DeepSeek `prompt_cache_hit_tokens`/`miss`; Gemini `total_cached_tokens`/`total_input_tokens`); wall-clock gap since the previous request in the same session; session context tokens at request start; compaction count and whether it was expected; whether the step resumed, forked or started fresh; retries and rounds per task; task outcome (tests pass, review accepted); dollar cost per task. Then compare `cost_per_solved_task` and `cache_hit_rate` by strategy — the two metrics the vendors themselves optimise.

---

## Sources

- [Anthropic — Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) — "By default, the cache has a 5-minute lifetime."
- [OpenAI — Prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching) — "Prompt caching is enabled by default for supported OpenAI models."
- [DeepSeek — Context Caching](https://api-docs.deepseek.com/guides/kv_cache) — "enabled by default for all users"; cleared "usually within a few hours to a few days".
- [DeepSeek — Models & Pricing](https://api-docs.deepseek.com/quick_start/pricing) — cache hit $0.003 vs miss $0.15 per MTok.
- [Google — Context caching](https://ai.google.dev/gemini-api/docs/caching) — "Implicit caching is enabled by default on all Gemini 2.5 and newer models."
- [Claude Code — CLI reference](https://docs.claude.com/en/docs/claude-code/cli-reference) — `--fork-session`, `--autocompact`.
- [Claude Code — How Claude Code uses prompt caching](https://code.claude.com/docs/en/prompt-caching) — "Switching models recomputes the entire request even when the content is identical."
- [Claude Code — Explore the context window](https://code.claude.com/docs/en/context-window) — what survives compaction.
- [Claude Code — Manage costs](https://code.claude.com/docs/en/costs) — "Cache misses: your first message after a break longer than the cache lifetime".
- [Anthropic — Prompt caching is everything](https://claude.com/blog/lessons-from-building-claude-code-prompt-caching-is-everything) — "it would actually be more expensive to switch to Haiku".
- [OpenAI — Unrolling the Codex agent loop](https://openai.com/index/unrolling-the-codex-agent-loop/) — "Cache hits are only possible for exact prefix matches within a prompt."
- [Codex — Non-interactive mode](https://developers.openai.com/codex/non-interactive-mode) — "codex exec resume --last".
- [OpenCode — CLI commands](https://opencode.ai/docs/cli/commands/) — "opencode run --continue".
- [OpenCode — Compaction](https://opencode.ai/docs/compaction) — "Compaction is lossy."; background summary skipped after a long break.
- [Antigravity — Headless mode](https://antigravity.google/docs/cli/headless) — "Headless runs are stateless by default."
- [OpenHands — Condenser architecture](https://docs.openhands.dev/sdk/arch/condenser) — LLMSummarizingCondenser defaults `max_size`, `keep_first`.
- [SWE-agent — History processors](https://swe-agent.com/latest/reference/history_processor_config) — "will break prompt caching".
- [Aider — Repository map](https://aider.chat/docs/repomap.html) — `--map-tokens` "defaults to 1k tokens".
- [Cline — Auto Compact](https://docs.cline.bot/features/auto-compact) — "Summarization leverages your existing prompt cache".
- [Manus — Context Engineering for AI Agents](https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus) — "the KV-cache hit rate is the single most important metric".
- [Lindenbauer et al., The Complexity Trap (arXiv 2508.21433)](https://arxiv.org/abs/2508.21433) — "halves cost relative to the raw agent while matching, and sometimes slightly exceeding, the solve rate".
- [JetBrains-Research/the-complexity-trap](https://github.com/JetBrains-Research/the-complexity-trap) — hybrid "7% and 11% cost reductions".
- [GitHub Spec Kit](https://github.com/github/spec-kit) — "one at a time, reviewing each result before continuing".