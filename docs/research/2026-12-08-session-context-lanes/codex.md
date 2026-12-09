# Context and session management for coding-agent pipelines

*Research date: 8 December 2026. Provider prices and model availability change; check the linked pricing pages at runtime. “UNVERIFIED” means I did not find confirmation in the official documentation reviewed.*

## 1. How existing systems manage work

| System | Documented approach |
|---|---|
| **OpenHands** | Condenses the first half of a conversation into a summary event, on a schedule or when requested. It has a hard-reset fallback when normal condensation cannot proceed. [OpenHands condenser](https://github.com/OpenHands/software-agent-sdk/blob/main/openhands-sdk/openhands/sdk/context/condenser/README.md) |
| **SWE-agent** | Its history processors can remove old observations while retaining recent ones; the agent also limits what it sees through file-view windows. [SWE-agent history processors](https://swe-agent.com/latest/reference/history_processor_config/) |
| **Aider** | Uses a repository map and selected files; it arranges prompts to reuse provider caches and offers optional cache keep-alive pings. Its repository map is tunable and can overwhelm weaker models. [Aider caching](https://aider.chat/docs/usage/caching.html), [options](https://aider.chat/docs/config/options) |
| **Cline** | Treats each task as a goal-specific context, supports resume and Git-based checkpoints, and offers auto-compaction. Its guidance says to continue for work on the same files and start a new task for a different feature or when the agent goes off track. [Task management](https://docs.cline.bot/core-workflows/task-management), [auto-compact](https://github.com/cline/cline/blob/main/docs/features/auto-compact.mdx) |
| **Claude Code** | Supports non-interactive print mode, resume, fork-on-resume, auto-compaction controls, and session persistence. Anthropic describes compaction as retaining key decisions while dropping redundant tool output. [CLI reference](https://code.claude.com/docs/en/cli-reference), [context engineering](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) |
| **Codex CLI** | Supports non-interactive `exec` and `exec resume` for multi-stage runs. Interactive CLI supports resume and fork. **UNVERIFIED:** the reviewed docs do not establish non-interactive fork or a headless compaction threshold. [Non-interactive mode](https://learn.chatgpt.com/docs/non-interactive-mode), [CLI reference](https://learn.chatgpt.com/docs/cli/reference) |
| **OpenCode** | `run` supports non-interactive continuation by session ID or last session. Automatic compaction is configurable; it summarizes older turns and keeps recent turns. Its ACP interface also exposes session fork/resume. [CLI commands](https://opencode.ai/docs/cli/commands/), [compaction](https://opencode.ai/docs/compaction/), [ACP](https://opencode.ai/docs/cli/acp/) |
| **Cursor** | Advises starting a new conversation when long chats lose focus, then selectively referencing prior chats instead of pasting the whole transcript. Static rules are always loaded; skills load when relevant. [Agent best practices](https://cursor.com/blog/agent-best-practices) |
| **Devin** | Its docs recommend breaking large tasks into smaller steps and checking progress. Its environment snapshots preserve repositories and dependencies across sessions. **UNVERIFIED:** I did not find public documentation specifying its conversation compaction policy. [Repository setup](https://docs.devin.ai/onboard-devin/repo-setup) |
| **Goose** | Headless runs default to summarization at context limits; the CLI can instead truncate or clear history. It also has a configurable maximum turn count. [Smart context management](https://goose-docs.ai/docs/guides/sessions/smart-context-management/) |
| **Spec Kit and workflow frameworks** | Spec Kit writes separate specification, plan, and task artifacts, with review gates; this provides durable handoff material. LangGraph checkpoints workflow state by thread for resuming after pauses or failures. These preserve *workflow state*, not necessarily a model’s active context. [Spec Kit workflows](https://github.github.io/spec-kit/workflows/overview.html), [LangGraph persistence](https://langchain-ai.github.io/langgraph/concepts/persistence/) |

## 2. Techniques: benefits, costs, and failure modes

| Technique | What it helps with | Cost or failure mode |
|---|---|---|
| **Compaction / summarization** | Keeps a long task going within the context limit. | Loses detail; consumes a summary call and can reduce cache reuse because the prompt prefix changes. Anthropic warns that aggressive compaction can drop details that matter later. |
| **Clear old tool output / observation masking** | Removes bulky logs and stale observations while preserving recent actions. | Old evidence may be needed later. Masking can retain reasoning with its hidden assumptions; rerun commands or retrieve evidence when correctness depends on it. |
| **Handoff / progress files** | Makes work recoverable and portable across sessions or vendors. Capture goal, decisions, changed files, test status, blockers, and next command. | Becomes stale unless updated from the actual repository and test results. |
| **Fresh session per task or phase** | Bounds session growth and gives a reviewer or new task a clean context. | Requires reloading repository facts; may lose useful implicit reasoning and incur cache writes. |
| **Resume / fork** | Resume preserves task continuity; fork explores a different approach without altering the original transcript. | Resume can preserve an oversized or noisy history. Forks can duplicate cost and diverge from repository state. |
| **Subagents** | Isolates research, review, or a focused subtask; only a short result needs to return to the coordinator. | Adds coordination and cold-prefix costs; parallel agents can conflict if they edit the same files. |
| **Repository maps / targeted file retrieval** | Gives structural context without sending every file. | Maps consume tokens and can be stale or distracting; targeted reads may miss dependencies. |
| **Persistent memory / project rules** | Carries durable conventions or decisions into new sessions. | Always-on material taxes every prompt; stale or overbroad notes mislead. Keep it short and point to canonical files. |
| **Prompt cache TTL / keep-alive / stable prefix** | Reduces repeated input processing when prompts share a stable prefix and requests arrive within the cache lifetime. | Cache hits are provider- and routing-dependent. Keep-alives spend calls; dynamic text early in the prompt defeats prefix reuse. |
| **Token / turn / budget limits** | Bounds runaway work and provides a trigger for handoff or compaction. | A limit can stop useful work mid-step; token counts vary by model and do not alone predict quality. |

## 3. Prompt-cache facts from provider documentation

| Provider | Lifetime | Read / write price relative to normal input | Automatic? Shared between sessions? |
|---|---|---|---|
| **Anthropic** | Default minimum TTL is **5 minutes**, refreshed when used; optional **1 hour** TTL. | 5-minute writes **1.25×**; 1-hour writes **2×**; reads usually **0.1×**, with model-specific exceptions. | API supports automatic caching as well as explicit breakpoints. Same-prefix reuse is documented; caches are isolated by organization and, on some platforms, workspace. Reuse across separate CLI sessions within that boundary is **UNVERIFIED**. [Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) |
| **OpenAI** | For current Responses API models, **30 minutes** default or **12 hours** selectable; older models have different retention modes, typically 5–10 minutes idle for in-memory and up to 24 hours for extended retention. | Responses API writes: **1.25×** for 30m and **2.5×** for 12h. Read rates are model-dependent (commonly 0.1×; some listed models 0.05×). Other API families may have no added write charge. | Enabled by default for supported models, but hits are not guaranteed. A shared prefix can be reused across requests that route to a machine holding it; cache entries are not shared across organizations. [Prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching) |
| **DeepSeek** | Retention duration is **UNVERIFIED** in the official docs reviewed. | Cache miss uses normal input price; cache hit is discounted. Current listed rates vary by model and peak/off-peak period; for example, listed Flash rates are $0.003 cached vs $0.15 uncached off-peak. | Disk context caching is enabled by default and matches overlapping persisted prefixes across requests. Cross-session behavior follows prefix reuse, but exact lifetime and routing guarantees are **UNVERIFIED**. [Context caching](https://api-docs.deepseek.com/guides/kv_cache/), [pricing](https://api-docs.deepseek.com/quick_start/pricing/) |
| **Google Gemini** | Implicit cache has best-effort retention up to **24 hours in RAM**; Gemini 4 may retain evicted prefixes on SSD for up to **12 hours**. Not guaranteed. Older Gemini models also offer explicit cache objects with caller-set TTL. | Implicit hits are **95% off** on documented Gemini 4 models and up to **90% off** on Gemini 3/2.5; no implicit write or storage fee. Explicit-cache costs depend on model and include storage. | Implicit caching is automatic. Identical-prefix stateless requests can share within a project, but eviction and routing make hits opportunistic. Keep-alives do not guarantee retention. [Context caching](https://ai.google.dev/gemini-api/docs/caching) |

## 4. Headless CLI session and context controls

| CLI | Non-interactive resume / fork | Compaction or context control in headless use |
|---|---|---|
| **Claude Code** | `-p --continue` / `-p --resume`; `--fork-session` can fork on resume. | `--autocompact` is a CLI option; `--max-turns` and `--max-budget-usd` also bound print-mode work. |
| **Codex** | `codex exec resume` is documented. **UNVERIFIED:** headless fork is not established by the reviewed official docs. | **UNVERIFIED:** no headless compaction control confirmed in the reviewed non-interactive docs. |
| **OpenCode** | `opencode run --continue` or `--session` resumes headlessly. ACP exposes `session/fork`; a headless `run` fork flag was not confirmed. | Automatic compaction and retained-token/buffer settings are configurable; manual compaction is available through its API. |
| **Antigravity CLI** | `agy -p ... --continue` or `--conversation ID` resumes. No non-interactive fork option found. | Headless prompt and timeout controls are documented; context compaction controls in headless mode are **UNVERIFIED**. |

Sources: [Claude CLI](https://code.claude.com/docs/en/cli-reference), [Codex non-interactive](https://learn.chatgpt.com/docs/non-interactive-mode), [OpenCode CLI](https://opencode.ai/docs/cli/commands/) and [compaction](https://opencode.ai/docs/compaction/), [Antigravity headless](https://antigravity.google/docs/cli/headless/) and [CLI reference](https://antigravity.google/docs/cli/reference/).

## 5. What to do at each pipeline boundary

- **Test fails; retry seconds later:** Continue the same session if the task and model are unchanged. Send the failing command, concise error output, and relevant diff. This keeps local reasoning and often the provider prefix; avoid resending full logs.
- **Review finds issues:** Give the reviewer a fresh context with the spec, diff, and test evidence. For fixes, use a focused implementation context with the findings and current repository state. Do not copy the full review transcript unless a specific detail is needed.
- **Next task in the same group:** Continue only when it builds on the same files and decisions. Otherwise start fresh with the task artifact, shared group decisions, and current diff. This matches Cline’s task-scoping guidance.
- **Human pause of hours or days:** Persist a handoff and use a new session after the provider cache window has likely elapsed. Resume only if the task still benefits from the original history and the CLI/provider can restore it. A saved session is not the same as a warm model cache.
- **Timeout or crash:** Recover from orchestrator checkpoints and repository state first. Resume a session if its last completed step and filesystem state are known; otherwise start fresh from a verified handoff. Make retries idempotent and avoid repeating side-effecting steps blindly.
- **Provider switch:** Start a fresh session with a compact, evidence-based handoff plus current repository state. Do not expect one provider’s cache or session transcript to transfer usefully to another. Keep the spec, tests, and diff as the shared source of truth.

## 6. Measurements and disagreements

Evidence is limited and task-dependent; the studies do not establish one universally best strategy.

- In SWE-bench Verified experiments with SWE-agent across five model configurations, **observation masking halved cost versus a raw agent** and matched or slightly exceeded LLM summarization in solve rate; with Qwen3-Coder 480B, masking scored **54.8%**, raw **53.8%**. This is a preprint and specific to that harness and benchmark. [The Complexity Trap](https://arxiv.org/abs/2508.21433)
- A 2026 Microsoft Research preprint analyzes **13.5 million** Copilot agent sessions. Compaction occurred in **7.8%** of sessions but accounted for **44.2%** of total tokens; synchronous compaction reduced cache hit rate by **57.8%**. Its proposed asynchronous method reduced cost by up to **25.4%** and execution time by **9.6%** in its evaluation. [CompactionBench](https://www.microsoft.com/en-us/research/wp-content/uploads/2026/10/CompactionBench_preprint.pdf)
- Anthropic’s engineering guidance favors high-fidelity summaries for continuity, while the masking study finds simpler omission can be cheaper and comparably effective in its tested setting. OpenHands also reports benchmark use of a balanced condenser, but that is not a direct long-session comparison against fresh handoffs. **I found no controlled primary-source study directly comparing all four: long sessions, compaction, masking, and fresh-session handoffs under this pipeline’s cadence.** [Anthropic guidance](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents), [OpenHands condenser](https://github.com/OpenHands/software-agent-sdk/blob/main/openhands-sdk/openhands/sdk/context/condenser/README.md)

## 7. Standards

There is **no widely adopted cross-provider standard** for agent session IDs, handoff files, context compaction, cache lifetime, or cache sharing. CLIs expose different session models and controls. Workflow checkpointing and plain-text specs/progress files are portable conventions, not a standardized context protocol.

## 8. Recommendation for this pipeline

Use a **bounded session per task**, with explicit handoffs between task groups, human pauses, and provider changes. Keep the spec, plan, task list, test results, and Git diff as durable state. Resume within a task for immediate test/fix rounds; after compaction, a long pause, or a provider switch, reconstruct from those artifacts and the repository rather than replaying the entire history. Use compaction as a fallback for genuinely long single tasks, not as the only session-boundary policy.

Keep static instructions and tool schemas stable at the beginning of requests; put task-specific and changing content later. Apply provider TTLs only where the expected reuse justifies their write premium. There is no source-supported universal context-size threshold for this pipeline; tune it from observed outcomes rather than adopting an arbitrary token cutoff.

Record per step: provider/model and session ID; pause duration; input, output, cached-read, and cache-write tokens; cache-hit ratio and estimated cost; prompt/context size; compaction count and summary tokens; file-read and tool-output tokens; handoff size; time to first response; test pass/fail; retries; and task completion or review-fix rate. Compare these by task type and pause bucket. Those measurements will show whether the pipeline benefits more from resume, compaction, or a fresh handoff.

## Sources

Each source quote below is under 20 words.

- [Anthropic prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) — “Cache write tokens with a 5-minute TTL are 1.25 times”
- [OpenAI prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching) — “Prompt caching is enabled by default for supported OpenAI models.”
- [DeepSeek context caching](https://api-docs.deepseek.com/guides/kv_cache/) — “enabled by default for all users”
- [Gemini context caching](https://ai.google.dev/gemini-api/docs/caching) — “Implicit caching is opportunistic and offers no guaranteed retention window”
- [OpenHands condenser](https://github.com/OpenHands/software-agent-sdk/blob/main/openhands-sdk/openhands/sdk/context/condenser/README.md) — “the first half of all events with a single summary event”
- [SWE-agent history processors](https://swe-agent.com/latest/reference/history_processor_config/) — “strips away old observations to reduce context”
- [Aider caching](https://aider.chat/docs/usage/caching.html) — “The repository map.”
- [Cline task management](https://docs.cline.bot/core-workflows/task-management) — “Switching to a different feature | New task”
- [Claude Code CLI](https://code.claude.com/docs/en/cli-reference) — “When resuming, create a new session ID”
- [Codex non-interactive mode](https://learn.chatgpt.com/docs/non-interactive-mode) — “Resume a non-interactive session”
- [OpenCode compaction](https://opencode.ai/docs/compaction/) — “Compaction is lossy.”
- [Antigravity headless](https://antigravity.google/docs/cli/headless/) — “Headless runs are stateless by default.”
- [Cursor best practices](https://cursor.com/blog/agent-best-practices) — “When you start a new conversation, use `@Chats`”
- [Devin repository setup](https://docs.devin.ai/onboard-devin/repo-setup) — “Divide large tasks into smaller steps”
- [Goose context management](https://goose-docs.ai/docs/guides/sessions/smart-context-management/) — “Headless mode (`goose run`): Automatically summarizes”
- [Spec Kit workflows](https://github.github.io/spec-kit/workflows/overview.html) — “specify, plan, tasks, and implement”
- [LangGraph persistence](https://langchain-ai.github.io/langgraph/concepts/persistence/) — “a checkpointer tracks the current thread”
- [Anthropic context engineering](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) — “overly aggressive compaction can result in the loss”
- [Observation masking study](https://arxiv.org/abs/2508.21433) — “simple observation-masking strategy halves cost”
- [CompactionBench preprint](https://www.microsoft.com/en-us/research/wp-content/uploads/2026/10/CompactionBench_preprint.pdf) — “compaction appears in 7.8% of sessions”