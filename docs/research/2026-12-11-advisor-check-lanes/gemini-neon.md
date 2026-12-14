# Critical Design Review: SteerMe "Advisor" Persona & Guardian Drift Check

> **Epistemic convention:** Sections and bullets explicitly distinguish **[Design reasoning]** from **[Source-backed facts]**. Anything omitted from the proposal is marked *not specified*; unverified external details are marked **UNVERIFIED**.

---

## 1. Verdict

**[Design reasoning]**

- **Whole proposal:** **Not acceptable as proposed.** Bundling five loosely specified jobs into a new persona before Planitarium–Gatekeeper even exists adds premature failure surface, subscription-quota pressure, and silent-error risk for a single non-coder user. Trim to a narrow escalation classifier (J2) plus logging (J5), and handle the rest with deterministic runner code.
- **J1 (Going in circles):** **Not needed.** Forge caps at 3 rounds; calling an LLM between rounds 2 and 3 to maybe skip *one* round adds cost and false positives over simple deterministic counters.
- **J2 (Unclear failure escalation):** **Acceptable with changes.** The only defensible advisory AI call, provided hard rules run first, cross-vendor independence is strictly enforced, and failure/uncertainty defaults to parking.
- **J3 (Mid-task worker question):** **Not acceptable as specified.** No cross-CLI headless pause/resume protocol is defined, workers usually guess rather than ask, and Charter-quoting invites silent product decisions.
- **J4 (Plain-words status report):** **Not needed at MVP (acceptable with changes if opt-in).** A deterministic SQLite template is zero-hallucination and quota-free; an LLM summary should only ever be an optional, labeled gloss *below* raw facts.
- **J5 (Record of advice):** **Acceptable with changes.** Good measurement hygiene, but it is runner telemetry for *all* decisions (rules, Guardian, escalation), not an Advisor persona job.
- **Decided Guardian drift check:** **Acceptable with changes.** Keep *local* scope checking in Guardian, move *whole-change* drift detection to a separate cumulative pass (Assembler), and route plan/goal drift straight to the escalation ladder.

---

## 2. Gaps (Missing or Undefined Details)

**[Design reasoning]**

| Gap (Proposal Status) | Severity | Why It Matters | Smallest Fix |
|---|---|---|---|
| **G1. Headless question transport** (*not specified*) | **High** | Headless CLIs exit after a turn; no contract defines how a worker signals "question" vs "done", preserves uncommitted edits, or resumes without corrupting round counts. | Standardize a runner contract (structured final JSON `status: done \| blocked_question` or sentinel file + WIP commit/stash) and CLI session resume; cap questions separately from failure rounds. |
| **G2. Model, vendor & fallback collision** (*not specified*) | **High** | Only Anthropic and OpenAI are listed. If Builder (Sonnet) falls back to OpenAI or Advisor/Guardian (OpenAI) falls back to Anthropic, both silently share a vendor. | Enforce `advisor.vendor != active_builder.vendor` at call time *after* fallback resolution; add a 3rd vendor fallback or fail closed (park). |
| **G3. Input packet & secret boundary** (*not specified*) | **High** | Raw logs/worker text risk prompt injection, quota spikes, and secret leakage (conflicting with the runner's ban on copying agent/command output into notes). | Define a strict, size-capped, secret-scrubbed typed JSON packet per job; isolate raw call logs from runner summary notes. |
| **G4. Unavailability / error / "unsure" handling** (*not specified*) | **High** | Rate limits, timeouts, malformed JSON, or low confidence have no defined transition—risking crash loops or silent bypass. | Fail-closed defaults: J1→run round 3 (or park on hard counter); J2/J3→park for owner; J4→render deterministic template. |
| **G5. Allowed-moves table & trigger precedence** (*not specified*) | **High** | Multiple signals can fire simultaneously with conflicting actions; code cannot validate "allowed moves" without an explicit transition table. | Codify precedence: Hard rules > Guardian blocking evidence > Advisor (monotonically upward-only on escalation level). |
| **G6. Persona split & call budgets** (*not specified*) | **Medium** | One blended persona conflates code-failure triage with non-coder UX prose; uncapped J3 calls can exhaust subscription limits. | Drop the 5th persona; reuse cross-vendor Reviewer for J2; hard-cap J3 (if built) at 2 questions/task. |
| **G7. Quote verification in J3** (*not specified*) | **Medium** | LLMs paraphrase or fabricate quotes while claiming they came from the Charter. | Require `{doc_id, section_id, verbatim_quote}` mechanically substring-verified by runner code; reject otherwise and park. |
| **G8. J5 ground-truth outcome labeling** (*not specified*) | **Low–Med** | Without objective outcome tags, J5 logs cannot prove whether advice helped—especially with a non-coder owner. | Log objective downstream events (`next_round_passed`, `parked_later`, `owner_overrode`, `replan_count_delta`). |

---

## 3. Edge Cases and Failure Scenarios

**[Design reasoning]**

1. **Crash or rate limit mid-Advisor call:** Forge round 2 fails → runner calls J1 → 429 quota error or Windows reboot before response saves. Because transactional state for in-flight advisory calls is *not specified*, resume either loops retrying the Advisor (burning remaining quota), skips straight to park, or loses the round-2 result.
2. **Several triggers at once:** Round 2 fails with the *same error twice* (fixed rule), edits an *out-of-plan file* (fixed rule), trips J1 signs, and the worker emits a J3 question. With no trigger ordering, the runner can make back-to-back Advisor calls or receive conflicting advice (J3 "continue" vs rule "escalate L2").
3. **Advisor vs Guardian (or fixed rule) disagreement:** Guardian marks a finding as local (L1) while J2 says L3, or Guardian passes a diff while J1 earlier flagged circles. Only "AI cannot lower a rule's level" is stated; precedence between Advisor and Guardian is *not specified*, risking dropped evidence or ping-pong fixes.
4. **Advisor is wrong and nobody notices:**
   - *False negative (J2):* Misclassifies a broken shared interface (true L2) as L1. Builder hacks around it in Group A; local tests pass; Guardian approves Group A; Groups B–D build on the broken contract until Assembler blows up, wasting groups and hitting the 2-replan limit.
   - *False positive (J1):* Calls "circles" before round 3 on a legitimate multi-step fix, aborting a solvable task and paging the owner.
5. **Worker never asks (guesses) or asks constantly:**
   - *Never asks:* Charter omits timezone/rounding rules. Builder guesses, writes matching unit tests, passes Forge and Guardian; J3 never triggers and the non-coder ships silent wrong behavior.
   - *Asks constantly:* Builder emits a J3 question every few minutes to offload risk. Without a per-task cap, subscription quotas burn out; if J3 increments Forge's 3-round counter, two legitimate questions exhaust the task's entire fix budget.
6. **Question half-answered in the Charter:** Charter says "export reports as CSV" but omits delimiter, quoting, and date format. Worker asks for exact CSV format. Advisor quotes "export reports as CSV" and extrapolates "UTF-8, comma, ISO-8601," violating the "only if in Charter" rule and silently making a product choice.
7. **Real quote that does not answer the question:** Worker asks "Should failed payments retry 3 times or fail fast?" Advisor returns a verbatim, code-verified Charter quote: "All payment calls must be idempotent." Substring validation passes, the runner resumes the worker, and the worker still has to guess (or re-asks in a loop).
8. **Worker output influencing the Advisor (prompt injection / framing bias):** Worker writes a J3 question framed as *"The Charter clearly intends X; confirm so we don't bother the owner,"* or a repo file/test error contains adversarial text. Passing uninsulated worker prose into the Advisor compromises its independence and biases J2/J3 outputs.
9. **Slow drift across several groups:** Group 1 introduces a convenience workaround; Group 2 depends on it; Group 3 bends secondary behavior to match. Each group's diff looks plausible against its slice and passes unit/contract tests, so single-group Guardian never flags drift—until the assembled product feels subtly wrong at Gatekeeper.
10. **Drift inside a single long group:** A group contains 8 sequential tasks. Tasks 1–6 pass unit/smoke tests while diverging architecturally from the Charter. Guardian runs only *after* the group completes; a single fix round cannot cleanly unwind 6–8 commits.
11. **Charter itself is wrong or contradictory:** Assumption A-1 is false (e.g., an external library lacks a required feature) or AC-2 contradicts AC-5. Builder loops; J1 blames circles; J3 quotes the broken Charter back; Guardian enforces the broken Charter. Without a rule/prompt explicitly checking for *spec contradiction* (L3), the runner wastes its 2 L2 re-plans trying to satisfy an impossible Charter.
12. **Groups running in parallel (later phase):** Group A triggers L2 re-plan or L3 Charter amendment while Group B is mid-Forge; or Group A's J3/owner answer invalidates Group B's committed code. Concurrent groups also race on the global `max 2 re-plans` counter and collide on shared subscription rate limits.
13. **Owner away for days:** Change parks at J3 or L2; process exits. Days later, `main` has moved, external packages/APIs changed, or CLI OAuth tokens/session transcripts expired. Resuming directly into a stale Forge session fails or validates against obsolete assumptions.
14. **Fallback lands on Builder's vendor:** Builder (Sonnet) hits Anthropic rate limit and falls back to OpenAI—or Guardian/Advisor (GPT-6 Luna) hits an OpenAI outage and falls back to Anthropic. Because only two vendors are configured in the persona list, fallback silently collapses cross-vendor review into same-vendor self-checking.
15. **Missed scenario A — Secret leakage across audit vs notes:** Runner notes ban copying agent/command output, yet J3 takes worker-authored text and J4 summarizes recorded facts. If a worker includes a secret/token in a question or error summary and the Advisor paraphrases it into a J4 report or J5 log, the secret-hygiene guarantee fails.
16. **Missed scenario B — Session-resume state desync:** If a worker pauses mid-task for J3 with dirty working-tree files, and a later crash or CLI resume flag discrepancy resets working state or drops schema enforcement, the resumed worker either re-applies edits twice or loses half-finished work.

---

## 4. Overlap and Simplicity

**[Design reasoning]**

- **Direct overlaps with existing/planned components:**
  - **J1** duplicates Forge's 3-round ceiling plus deterministic runner counters (same error twice, out-of-plan files, token cap, unchanged git diff).
  - **J2** duplicates the already-planned cross-vendor escalation-level AI in the open questions—it is the same capability renamed.
  - **J4** duplicates a deterministic template over SQLite state (the runner *already* stores short, secret-free reasons). Wrapping short deterministic reasons in LLM prose adds latency and hallucination risk without new facts.
  - **J5** is a SQLite audit table, not an agent job.
- **One persona vs separate calls:** Do **not** create a unified Advisor persona. Each call is already stateless and read-only; bundling failure triage (needs strong technical reasoning, cross-vendor from Builder) with owner UX prose (needs plain language, low risk) creates conflicting prompt objectives. Reuse the existing **Reviewer persona** for J2 with a dedicated prompt/schema.
- **Drop or replace with plain code:** Drop J1 (replace with deterministic counters + normalized error-hash and diff-hash stagnation checks). Replace J4 with a plain deterministic status card (optional on-demand `explain` command later). Defer J3 until empirical runs justify cross-CLI pause/resume plumbing.
- **Over-engineered for one user?** **Yes.** Nothing past Charter is built yet. Designing a 5th persona and evaluating future AI-led parallel orchestration before completing 10 real sequential changes optimizes for hypothetical problems while delaying working software.

---

## 5. The Guardian's Drift Check

**[Design reasoning]**

- **Can a single-group reviewer judge whole-change drift?** Only **partially**. Seeing one group's diff lets Guardian catch *acute local drift* (gold-plating, out-of-scope features, violating an explicit Charter boundary). It **cannot** reliably detect *cumulative cross-group drift* (small individually valid deviations compounding across groups) or missing integration intent, because it lacks prior groups' diffs and full-change behavior.
- **Effect on its main job (finding bugs):** Overloading a strict, evidence-backed bug reviewer with subjective product-alignment judgment splits attention. Either bug recall drops (attention diluted toward high-level commentary), or Guardian emits weak, speculative "drift" blocks that erode the rule "a blocking finding needs evidence."
- **What it should see:** Keep Guardian's packet minimal: Charter goal + in/out scope + group's acceptance criteria + group plan + group diff + defect checklist (still **never** the builder's story or handoff notes). Add a **separate, dedicated whole-change drift pass** at Assembler (or every N groups) comparing the Charter goal/scope against the *cumulative* diff/behavior.
- **What a drift finding should trigger:** Split by root cause:
  - *Local implementation drift* (code wandered from an intact plan/Charter) → **1 normal Forge fix round**, requiring diff evidence citing the violated Charter scope/goal line.
  - *Plan or goal drift* (implementing the approved plan itself diverges from the Charter, or Charter is ambiguous) → **straight to the escalation ladder (L2/L3)**; a Forge fix round cannot repair a broken plan.

**[Source-backed facts]**
- Maddila et al. (2026, ARCTIC) found that existing AI code reviewers over-index on style/low-value items while under-indexing correctness, security, and performance, and showed that **separating drift detection** (via backtranslation against intent) achieved near-perfect human agreement (QWK = 0.907) and reduced code misalignment by 5.76 points (`p = 0.026`). *Strength: Strong (large-scale empirical rollout on 18,000-review taxonomy). Transfers well to separating bug review from drift auditing.*

---

## 6. Evidence from Practice and Research

**[Source-backed facts — with strength & transferability]**

### A. Headless coding agents asking questions mid-task
- **Claude Code:** Headless mode (`claude -p`) supports `--output-format json --json-schema` and `--resume <session_id>`, but `--permission-prompts none` explicitly removes `AskUserQuestion` so the model cannot call it; `--bare` also does not use subscription logins. Pausing on `AskUserQuestion` requires the Agent SDK's `canUseTool` callback or a `PreToolUse` hook returning `defer` so the process can exit and resume later. *(Primary docs; strong, direct transfer.)*
- **OpenAI Codex CLI:** `codex exec` supports `--output-schema`, `--json` JSONL streaming, and `codex exec resume <SESSION_ID>`, with no native headless interactive-question tool documented; parity of `--output-schema` on `resume` is **UNVERIFIED** (issue-tracker reports not directly opened). *(Primary docs; strong transfer.)*
- **OpenCode:** `opencode run` is non-interactive, while its built-in `question` tool requires a client supporting an interactive form (dismissing cancels it). Exact headless session-resume flags for `opencode run` are **UNVERIFIED**. *(Primary docs; strong transfer.)*
- **Devin & OpenHands & Copilot:** Hosted/SDK stateful runtimes handle mid-task pauses natively—Devin's v3 API exposes `status_detail: 'waiting_for_user'` and `'waiting_for_approval'`; OpenHands' SDK tracks `WAITING_FOR_CONFIRMATION`, `PAUSED`, and `STUCK` inside an event-sourced `ConversationState`; GitHub Copilot keeps continuous cloud sessions across surfaces. **Antigravity's** headless mid-task question mechanism is **UNVERIFIED**.
- **[Design reasoning] Transfer:** SteerMe drives local stateless CLIs, not a unified hosted runtime. J3 therefore requires a custom runner-enforced structured exit + session-resume protocol across heterogeneous tools.

### B. Detecting stuck/looping agents: LLM vs counters
- **OpenHands `StuckDetector`:** Production SDK uses **purely deterministic rules** over the last 20 events (repeating action-observation, action-error, monologue, alternating A-B cycles, context errors)—no LLM judge. *(Primary repo source; strong, direct transfer.)*
- **Park & Choi (2026):** Across 54 autonomous cycles, self-verdicts suffered a "progress mirage" (56% zero/negative delta despite claiming progress), and even the strongest in-band LLM judge reading artifacts, diffs, and verdict history accepted cycles where 44% were regressions and rejected 38% of improvements; out-of-band external oracles were structurally required. *(Controlled 2026 study; strong transfer—SteerMe already has test suites + a 3-round cap, making J1 redundant and mirage-prone.)*
- **Hou et al. (2026):** Found 68 confirmed Infinite Agentic Loops across 47 repos caused by unbounded feedback paths in framework semantics—solved by structural bounds, not advisory LLMs. *(Large empirical audit; strong transfer.)*

### C. Do coding agents ask when they should, or guess?
- **Fang et al. (2026, ClarifyCodeBench):** Demonstrated *Capability Decoupling* (strong code generation does not translate to clarifying ambiguity), a *Reasoning Paradox* (more reasoning tokens give marginal ambiguity-detection gains), and sharp degradation as ambiguity density rises. *(2026 benchmark; strong transfer.)*
- **Li et al. (2026, ClarEval):** Evaluated 11 agents and found even top coders like GPT-5-Coder lack strategic clarification skills. *(2026 benchmark; strong transfer.)*
- **Cemri et al. (2025, MAST):** Across 1,600+ multi-agent traces, failing to ask for clarification was a core inter-agent misalignment failure mode. *(Large trace study; strong transfer.)*
- **Edwards & Schuster (2026, Ask or Assume?):** Decoupling underspecification detection from code execution raised resolve rate on underspecified SWE-bench Verified to 69.40% with calibrated questioning. *(2026 SWE-bench study; strong transfer—supports checking ambiguity **before** Forge rather than expecting a busy builder to pause mid-task.)*

### D. AI reliability in failure attribution / classification (J2)
- **Zhang et al. (2025, Who&When):** Best automated failure attribution achieved 53.5% accuracy on responsible agent and only 14.2% on decisive error step; SOTA reasoning models (o1, DeepSeek R1) failed practical usability. *(ICML benchmark; strong evidence against fine-grained root-cause trust.)*
- **Liu et al. (2026, Who&When Pro):** Expanded to 12,326 controlled failed trajectories across 26 benchmarks showing systematic sensitivity across model families and protocols (exact per-model accuracy inside full PDF **UNVERIFIED**).
- **Cemri et al. (2025, MAST):** Coarse taxonomy annotation via LLM-as-a-Judge achieved high human agreement *when guided by a rigorous fixed taxonomy*.
- **[Design reasoning] Transfer:** Coarse 3-bucket triage (L1/L2/L3) with structured facts is far easier than step-level attribution, so J2 is viable **only** as a guarded triage suggestion after deterministic rules—never as ground truth.

### E. Reliability of AI-written status reports (J4)
- **Bao et al. (2024, FaithBench):** Modern LLMs across 8 families still hallucinate on grounded summarization, and even the best automated detectors achieve near-50% accuracy on challenging hallucinations. *(Benchmark; moderate transfer—structured SQLite inputs are simpler than prose RAG, yet subtle misframing remains undetectable automatically.)*
- **GitHub Copilot docs:** Explicitly separate change summaries from review and warn that logs/summaries do not replace verification. *(Primary doc; moderate transfer.)*

---

## 7. Impact on the Non-Coder Owner

**[Design reasoning]**

- **Does this reduce or increase owner burden?** As designed, it likely **adds risk while barely reducing decisions**. J1 introduces premature stops; J3 fires rarely (because builders guess) yet hides product choices when it over-interprets the Charter; J4 trims reading time only by introducing an untrustworthy translation layer over short reasons the runner already owns.
- **How the Advisor could mislead the owner:**
  1. *Confident glossing (J4):* Softening a blocked or partial failure into reassuring prose that nudges the owner to approve or merge prematurely.
  2. *Silent product decisions (J3):* Stretching a vague Charter phrase into an authoritative answer, hiding an unapproved UX/logic assumption.
  3. *Misframed escalations (J2):* Recommending L3 (rewrite Charter) for a plan bug, or L1 (local tweak) for an architectural conflict, wasting the owner's attention or re-plan budget.
- **How would they notice?** Without structural anchors, **usually too late** (manual testing or post-merge). Mitigation: always render a **deterministic fact box first** (stage, failed criterion IDs, test counts, stop reason code, exact Charter/plan citations) above any optional AI summary, and list every auto-answered J3 question (if ever added) on the Gatekeeper approval screen.

---

## 8. Alternatives

**[Design reasoning]**

### Alternative 1: No New Persona — Deterministic Runner + Existing Reviewer (Recommended MVP)
- **Design:** Drop Advisor completely. Handle J1 via deterministic runner checks (identical normalized error hash 2×, unchanged/oscillating git diff, out-of-plan file edits, 3-round hard cap). Handle J2 by calling the existing **Reviewer persona** (already cross-vendor) with a strict JSON escalation prompt *only* when deterministic rules don't settle the level. Replace J3 with a **pre-Forge ambiguity pass** during Planitarium; any genuine mid-task blocker exits with `blocked_reason` and parks for the owner. Replace J4 with deterministic Markdown templates over SQLite state. Keep J5 as a runner SQLite table for all decisions.
- **Cost:** Zero new persona/prompts to maintain; lowest subscription-quota consumption; minimal code before real runs.
- **When it fails:** Owner gets interrupted if a mid-task question really was verbatim in the Charter; deterministic status cards may feel terse on novel errors (fixable via an opt-in `explain` command).

### Alternative 2: Front-Loaded Spec Hardening + Post-Merge Drift Audit
- **Design:** Spend the cross-vendor AI budget *at boundaries* rather than mid-Forge: (1) an adversarial **Ambiguity & Contradiction Check** on Charter + Planitarium output before owner approval (implementing *Ask or Assume?* decoupling), and (2) a dedicated **Whole-Change Drift Audit** at Assembler (using backtranslation against Charter goal/scope, per ARCTIC). Keep Forge strictly rule-governed with direct park on hard limits.
- **Cost:** Fixed, predictable overhead (2 extra cross-vendor calls per change—never unbounded mid-task loops).
- **When it fails:** Cannot rescue unanticipated codebase discoveries mid-Forge without parking; adds one pre-build review step for the owner.

### Alternative 3: Post-Park-Only Triage Function (Trimmed Advisor = J2 + Optional J4 + J5)
- **Design:** Keep the proposal's "suggest from fixed moves, code decides" contract, but invoke it **only after** a deterministic rule or 3-round limit has already parked execution—never mid-Forge (no J1, no J3). In one cross-vendor call, it proposes L1/L2/L3 and appends a plain-language explanation *under* the deterministic SQLite fact header.
- **Cost:** At most 1 cross-vendor call per parked failure; eliminates trigger collisions and mid-task CLI pause plumbing.
- **When it fails:** Never aborts a semantically spinning round 3 early; never answers mid-task questions automatically.

---

## 9. What Would You Change?

**[Design reasoning]**

### Must fix before building
1. **Cut J1:** Use deterministic error-hash, diff-hash, out-of-plan-file, and 3-round limits in runner code.
2. **Cut or redesign J3:** Do not ship mid-task Q&A without a cross-CLI exit/resume schema, WIP-file preservation, verbatim-quote verification, and a per-task question cap (prefer an upfront Planitarium ambiguity check instead).
3. **Enforce runtime cross-vendor invariant post-fallback:** Verify `judge.vendor != active_builder.vendor` *after* fallback; configure a 3rd vendor or fail closed to park.
4. **Specify fail-closed transitions, trigger precedence, and sanitized packets:** Hard rules > Guardian > J2 (upward-only); explicit timeout/429 defaults; secret scrubbing between audit logs and runner notes.
5. **Make deterministic status templates primary (replace J4):** Show raw SQLite facts/reason codes first; treat any LLM prose as optional, clearly labeled commentary.
6. **Split Guardian drift:** Limit per-group Guardian to *local* scope creep (fix round if local, straight to L2/L3 if plan/Charter drift); add a cumulative drift pass at Assembler.

### Should fix
1. Reuse the existing Reviewer persona for J2 instead of introducing a 5th persona.
2. Add stale-resume checks when the owner returns after days (base-branch drift, expired CLI auth, assumption re-check).
3. Surface any AI escalation/assumption decisions in a short Gatekeeper digest before merge.

### Can wait for trial data
1. Whether mid-task Charter quoting (J3) or semantic loop judging (J1) has real value.
2. Whether an AI coordinator should lead parallel groups (revisit only after 20+ sequential runs and concurrency-safe SQLite/quota locking).

### Evidence that would change my verdict
Trial data from 20–30 real SteerMe changes showing: (a) ≥25% of round-3 failures are semantic loops missed by error/diff hashes; (b) workers reliably pause and ask questions verbatim-answered in the Charter/plan without silent guessing, with reliable resume across all 4 CLIs; (c) J2 matches post-mortem escalation levels >80% of the time; or (d) deterministic status cards measurably confuse the owner while J4 prose improves decisions without hallucination errors.

---

## Sources

1. **Claude Code Docs — Headless Mode** (`https://code.claude.com/docs/en/headless.md`): *"Claude Code removes the tools that need an answer from a person"* / *"bare mode doesn't use your subscription login"*
2. **Claude Agent SDK Docs — User Input** (`https://code.claude.com/docs/en/agent-sdk/user-input.md`): *"so the process can exit and resume later from the persisted session"*
3. **OpenAI Codex Docs — Non-Interactive Mode** (`https://learn.chatgpt.com/docs/non-interactive-mode.md`): *"request a final response that conforms to a JSON Schema"*
4. **OpenCode Docs — Tools** (`https://opencode.ai/docs/tools.md`): *"A client must support the interactive form, and dismissing it cancels the question."*
5. **OpenCode Docs — CLI** (`https://opencode.ai/docs/cli.md`): *"submit a prompt without opening the interactive interface"*
6. **Devin API v3 — Get Session** (`https://docs.devin.ai/api-reference/v3/sessions/get-organizations-session.md`): *"'waiting_for_user' (needs user input), 'waiting_for_approval' (awaiting action approval in safe mode)"*
7. **OpenHands SDK — `stuck_detector.py`** (`https://raw.githubusercontent.com/OpenHands/software-agent-sdk/main/openhands-sdk/openhands/sdk/conversation/stuck_detector.py`): *"Detects when an agent is stuck in repetitive or unproductive patterns."*
8. **OpenHands SDK — `state.py`** (`https://raw.githubusercontent.com/OpenHands/software-agent-sdk/main/openhands-sdk/openhands/sdk/conversation/state.py`): *"Conversation is stuck in a loop or unable to proceed"*
9. **GitHub Docs — Copilot on GitHub** (`https://docs.github.com/api/article/body?pathname=/en/copilot/concepts/copilot-surfaces/copilot-on-github`): *"Logs do not replace your own review and testing."*
10. **Park & Choi (2026), arXiv:2607.25152** (`https://arxiv.org/abs/2607.25152`): *"accepted cycles of which 44 percent were real-world regressions and rejected 38 percent of real improvements"*
11. **Hou et al. (2026), arXiv:2607.01641** (`https://arxiv.org/abs/2607.01641`): *"manual review confirms 68 IAL failures across 47 projects, achieving 91.9% precision."*
12. **Zhang et al. (2025), arXiv:2505.00212** (`https://arxiv.org/abs/2505.00212`): *"achieves 53.5% accuracy in identifying failure-responsible agents but only 14.2% in pinpointing failure steps"*
13. **Liu et al. (2026), arXiv:2607.09996** (`https://arxiv.org/abs/2607.09996`): *"we construct 12,326 failed trajectories with golden labels across 3 modalities and 26 benchmarks"*
14. **Cemri et al. (2025), arXiv:2503.13657** (`https://arxiv.org/abs/2503.13657`): *"14 unique modes, clustered into 3 categories: (i) system design issues, (ii) inter-agent misalignment, and (iii) task verification."*
15. **Fang et al. (2026), arXiv:2607.00711** (`https://arxiv.org/abs/2607.00711`): *"Strong code generation performance does not inherently translate to effective requirement clarification"*
16. **Edwards & Schuster (2026), arXiv:2603.26233** (`https://arxiv.org/abs/2603.26233`): *"decouples underspecification detection from code execution"*
17. **Li et al. (2026), arXiv:2603.00187** (`https://arxiv.org/abs/2603.00187`): *"while models like GPT-5-Coder excel at coding, they often lack the strategic communication skills"*
18. **Bao et al. (2024), arXiv:2410.13210** (`https://arxiv.org/abs/2410.13210`): *"challenging hallucinations made by 10 modern LLMs from 8 different families"*
19. **Maddila et al. (2026), arXiv:2607.29516** (`https://arxiv.org/abs/2607.29516`): *"drift detection reaches near-perfect ordinal agreement with human annotators (QWK = 0.907)"*
