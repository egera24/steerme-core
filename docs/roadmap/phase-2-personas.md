# Phase 2: Personas and adapters

**Status:** not started · **Depends on:** 1 · **Blocks:** personas, roles/permissions, effort, fallback, token
capture (cross-cutting)

## Goal

Replace `roles.yaml` with `personas.yaml`. One adapter per provider does three things:
- turns a persona into a CLI or API call;
- enforces its permission level;
- returns the usage the metrics need (tokens in / out / cache-read / cache-write, turns, time to first token).

Projects map pipeline layers to personas in `.steer.yaml`. The anti-slop rules file is added here, because every
prompt includes it from now on.

## Already decided

- A persona is a provider route, model, effort, role and prompt file.
- Permissions are `read-only` / `edit` / `git`. Only the runner opens PRs, and nobody but the owner merges.
- Effort is low / medium / high / max, translated per adapter. Where a model has none, it's ignored and logged.
- `.steer.yaml` maps layers to personas, and the intake form can override this (phase 3).
- One named fallback per persona, used once on a quota or outage error and logged. The vendor rule still holds.
- Day one: `fast-cheap`, `deep-planner`, `builder`, `careful-reviewer`.

## Discuss first

1. **Providers in this phase:** Claude CLI and Codex CLI first. OpenCode → RouteMe as the third, so any other
   model (OpenRouter, API keys, RouteMe aliases) works. Antigravity later?
   *Rec:* claude + codex + opencode/RouteMe. Antigravity waits until someone needs it.
   Answer: _open_
2. **The `personas.yaml` shape:**
   ```yaml
   personas:
     builder:
       provider: codex-cli        # adapter name
       vendor: openai
       model: gpt-6.2-sol
       effort: medium
       role: git                  # read-only | edit | git
       prompt: coder              # prompts/coder.md
       fallback: builder-backup
       timeout_min: 45
   ```
   *Rec:* this shape. The adapter owns the exact CLI flags, so personas never contain raw commands.
   Answer: _open_
3. **Day-one persona values:** which model and effort for each of the four?
   *Rec:*
   - `fast-cheap`: a cheap model (via RouteMe or Haiku-class), low effort, read-only;
   - `deep-planner`: Opus, high effort, read-only;
   - `builder`: Codex, medium effort, git;
   - `careful-reviewer`: Claude Sonnet, high effort, read-only (a different vendor from builder).

   The values get checked against the metrics after phase 5.
   Answer: _open_
4. **Token capture:** Claude `--output-format stream-json`, which gives per-turn usage, time to first token and
   cache fields, or plain `json`, which gives totals only? Codex `exec --json` (events with token counts)?
   *Rec:* stream-json for Claude and `--json` for Codex. Verify the exact field names in this phase against the
   installed CLI versions and record the fixtures in `tests/fixtures/`.
   Answer: _open_
5. **Permission enforcement:** use the harness flags (Claude permission mode / allowed tools; Codex
   `--sandbox read-only|workspace-write`), plus a runner check that a read-only call left `git status` clean?
   *Rec:* both. The runner check catches a flag that silently didn't apply. `git` role = the runner lets the agent
   commit; otherwise the runner commits.
   Answer: _open_
6. **Effort mapping:** the exact flag per CLI (Claude effort/thinking setting; Codex `model_reasoning_effort`;
   the OpenRouter `reasoning` parameter via OpenCode).
   *Rec:* a small table in each adapter, verified against the CLI help in this phase.
   Answer: _open_
7. **Fallback trigger:** what counts as quota or outage (exit code + message patterns per adapter: rate limit,
   usage limit, 5xx, CLI not found)?
   *Rec:* a pattern list per adapter. Anything else is a normal failure and goes to the round counter, not to
   fallback.
   Answer: _open_
8. **Anti-slop rules:** one `prompts/_rules.md` included in every prompt. Contents:
   - small diffs;
   - no refactors nobody asked for;
   - no dead or commented-out code;
   - no fake, skipped or trivially true tests;
   - no new dependencies without saying why;
   - follow the existing style;
   - say "I don't know" rather than invent.

   Is anything to add?
   *Rec:* this list. The reviewer prompt checks the same list.
   Answer: _open_
9. **Session resume:** will task groups need one CLI session across several tasks (Claude `--resume`,
   `codex exec resume`)? Phase 4 decides; here we only check that the adapters *can* resume and that they return
   a `session_id`.
   *Rec:* capture `session_id` now and build resume support only if phase 4 chooses it.
   Answer: _open_
10. **A limited GitHub login for agents** (decided in phase 0, 2026-12-08): agents use the owner's login today, so
    only instructions stop them merging. Which kind of login, and how does the runner hand it to agent calls without
    putting it in prompts or logs? Note that a login able to push code may also be able to merge, so verify that the
    chosen setup really blocks it.
    *Rec:* decide after checking GitHub's current options in this phase.
    Answer: _open_
11. **Start-up tokens per call** (found in phase 1, 2026-12-08): a two-sentence question on the tiny lab repo wrote
    44,944 and read 44,241 cache tokens. Probably the CLI's own setup (user instructions, plugins, tools), not
    measured yet. Should agent calls start with a stripped-down setup?
    *Rec:* measure with and without it, then strip what a persona doesn't need.
    Answer: _open_
12. **The changed-folder check of `steer call`** (from the third phase 1 review, 2026-12-08): it reads git's shared
    folder, so work in another worktree of the project during a call raises a false alarm. The owner left it for
    this phase.
    *Rec:* stop agents writing with the harness permission flags (question 5), run each read-only call where nothing
    else is working, and narrow the check to that worktree.
    Answer: _open_

## Build steps (draft)

1. Record real CLI outputs as fixtures (stream-json, codex `--json`, an error case for quota).
2. Tests: parse usage from the fixtures; persona loading; the vendor rule; fallback once; the read-only check.
3. `src/steerme/personas.py` (load + validate) and `src/steerme/adapters/` (`claude_cli.py`, `codex_cli.py`,
   `opencode.py`). Each one has a single `run(persona, prompt, cwd) -> CallResult`.
4. Replace `harness.py` and `roles.yaml`. Map the old roles to layers in `.steer.yaml`. The store writes the usage
   fields.
5. Add `prompts/_rules.md`; update the coder and reviewer prompts to use it.
6. Lab run: one issue. `steer stats --by persona` shows tokens for both Claude and Codex calls.

## Done when

- Every call in a lab run has persona, model, effort, role and token fields filled where the CLI provides them.
- A read-only persona that changes a file is caught; a simulated quota error switches to the fallback once.
- `roles.yaml` and `harness.py` are gone; tests are green.

## Out of scope

New pipeline layers; personas beyond the day-one four.

## Log

- 2026-12-08: drafted.
