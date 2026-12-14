# Phase 2: Personas and adapters

**Status:** done · **Depends on:** 1 · **Blocks:** personas, roles/permissions, effort, fallback, token
capture (cross-cutting)

## Goal

Replace `roles.yaml` with one file per persona (`personas/`). One adapter per provider does three things:
- turns a persona into a CLI or API call;
- enforces its permission level;
- returns the usage the metrics need (tokens in / out / cache-read / cache-write, turns, time to first token).

Projects map pipeline layers to personas in `.steer.yaml`. The anti-slop rules file is added here, because every
prompt includes it from now on.

## Already decided

- A persona is a provider route, model, effort and role. The stage picks the prompt (question 2).
- Permissions are `read-only` / `edit` / `git`. Only the runner opens PRs, and nobody but the owner merges.
- Effort is low / medium / high / max, translated per adapter. Where a model has none, it's ignored and logged.
- `.steer.yaml` maps layers to personas, and the Initial Prompt can override this (phase 3).
- One named fallback per persona, used once on a quota or outage error and logged. The vendor rule still holds.
- Day one: `fast-cheap`, `deep-planner`, `builder`, `careful-reviewer`.

## Discuss first

1. **Providers in this phase:** Claude CLI and Codex CLI first. OpenCode → RouteMe as the third, so any other
   model (OpenRouter, API keys, RouteMe aliases) works. Antigravity later?
   *Rec:* claude + codex + opencode/RouteMe. Antigravity waits until someone needs it.
   Answer (2026-12-08): all four: Claude, Codex, OpenCode/RouteMe and Antigravity.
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
   *Rec (revised 2026-12-08, after the owner asked for best practices and future needs):*
   - No `prompt` in a persona: the stage picks its prompt. `deep-planner` already has to run the Charter, Planitarium,
     Devil's Advocate and Planitarium council judge prompts. (Changes a recorded decision.)
   - A stage also states the permission it needs. A call gets the lower of that and the persona's `role`; a persona
     below the need is refused.
   - steerme-core defines the personas and the default persona per stage. A project's `.steer.yaml` and the Initial
     Prompt only pick other names; they can't redefine a persona.
   - No raw CLI flags. Unknown or misspelled fields are refused at load.
   - The vendor rule is checked for builder and reviewer including their fallbacks. The CLI's own silent fallback
     (`claude --fallback-model`) isn't used.

   Added after the owner's follow-up (2026-12-08):
   - one file per persona (`personas/builder.yaml`), with the stage defaults in their own small file, so a later UI
     builder can add or change one persona without touching the others;
   - the persona is chosen when a stage starts: default → project → change. The owner may switch it for a stage that
     hasn't started, at any stop (approval or park). The command for that belongs to phases 3–4.

   Checked: Claude Code, Codex and OpenCode each have their own agent-file format (model, effort or permissions), so
   SteerMe keeps one neutral file and the adapters translate. No cross-tool standard was found.
   Answer (2026-12-08): the revised recommendation with the follow-up additions. One file per persona; it replaces the
   single `personas.yaml` above.
3. **Day-one persona values:** which model and effort for each of the four?
   *Rec:*
   - `fast-cheap`: a cheap model (via RouteMe or Haiku-class), low effort, read-only;
   - `deep-planner`: Opus, high effort, read-only;
   - `builder`: Codex, medium effort, git;
   - `careful-reviewer`: Claude Sonnet, high effort, read-only (a different vendor from builder).

   The values get checked against the metrics after phase 5.

   *Found 2026-12-08:* the owner's Codex plan (Go) offers only `gpt-6-luna` and `gpt-5.6-luna`, which Codex describes
   as models for easier tasks.
   *Rec (revised 2026-12-08):*

   | Persona | Tool and model | Effort | Role |
   |---|---|---|---|
   | `fast-cheap` | Claude, Haiku 5.5 | low | read-only |
   | `deep-planner` | Claude, Opus 5.5 | high | read-only |
   | `builder` | Claude, Sonnet 5.5 | medium | git |
   | `careful-reviewer` | Codex, `gpt-6-luna` | max | read-only |

   Trade-off: a stronger builder and a weaker reviewer, with most tokens on the Claude plan. The other way round
   (Codex builds, Claude Sonnet reviews at high) keeps the draft above.
   Answer (2026-12-08): Claude builds. `fast-cheap` Haiku 5.5 medium; `deep-planner` Opus 5.5 medium; `builder` Sonnet
   5.5 medium; `careful-reviewer` Codex `gpt-6-luna` high. Roles as in the table.
4. **Token capture:** Claude `--output-format stream-json`, which gives per-turn usage, time to first token and
   cache fields, or plain `json`, which gives totals only? Codex `exec --json` (events with token counts)?
   *Rec:* stream-json for Claude and `--json` for Codex. Verify the exact field names in this phase against the
   installed CLI versions and record the fixtures in `tests/fixtures/`.
   Answer (2026-12-08): detailed, from all four tools. Record a real sample from each; a figure a tool doesn't report
   stays empty, never estimated.
5. **Permission enforcement:** use the harness flags (Claude permission mode / allowed tools; Codex
   `--sandbox read-only|workspace-write`), plus a runner check that a read-only call left `git status` clean?
   *Rec:* both. The runner check catches a flag that silently didn't apply. `git` role = the runner lets the agent
   commit; otherwise the runner commits.
   Answer (2026-12-08): both. A read-only call that changed files counts as failed. A tool that can't really enforce
   read-only is refused for read-only work, and the owner is told which one.
   *Tested 2026-12-08, OpenCode 2.4.4:* with `edit` and `shell` denied, a model still found the `execute` tool's
   `automation.create` with a shell action; the shell deny blocked it and no file appeared. The adapter must also deny
   `execute` and automations. The project's `opencode.json` is where these rules went, so the adapter has to make sure
   a repo can't loosen them.
6. **Effort mapping:** the exact flag per CLI (Claude effort/thinking setting; Codex `model_reasoning_effort`;
   the OpenRouter `reasoning` parameter via OpenCode).
   *Rec:* a small table in each adapter, verified against the CLI help in this phase.
   Answer (2026-12-08): as recommended, with the four levels only (no `xhigh`).
7. **Fallback trigger:** what counts as quota or outage (exit code + message patterns per adapter: rate limit,
   usage limit, 5xx, CLI not found)?
   *Rec:* a pattern list per adapter. Anything else is a normal failure and goes to the round counter, not to
   fallback.
   Owner (2026-12-08): backups are set from day one, to test them. Proper error handling for the possible cases (429,
   404 and so on). Backup models: DeepSeek through the OpenCode CLI, and OpenCode's `hy4-flash` through RouteMe Hub may
   be used too. Both answered a one-word test (`opencode-go/deepseek-v4-pro`,
   `routeme-opencode/opencode/hy4-flash`); a wrong model name gave a `provider.no-route` error.
   *Rec (which persona gets which, and what each error does):*

   | Persona | Backup |
   |---|---|
   | `builder`, `deep-planner` | `backup-deepseek` (DeepSeek Flash) |
   | `careful-reviewer`, `fast-cheap` | `backup-hy4` (Hy4-Flash via RouteMe) |

   | Error | What happens |
   |---|---|
   | 429, rate or usage limit, out of credit | backup |
   | 5xx, overloaded, network down, tool won't start | backup |
   | 404, model not found or retired | backup, plus a warning to fix the persona |
   | 401 / 403, login expired or no access | park: "log in again" |
   | Prompt too long, other refused request | park |
   | Persona time limit | normal failure, no backup |
   | Unrecognised error | normal failure, no backup |
   | Backup fails too | park, with both reasons |

   The store keeps the error's kind and status number, never the raw message (no secrets).
   Answer (2026-12-08): the pairing and error rules above, with DeepSeek Flash instead of V4 Pro:
   `opencode-go/deepseek-v4.1-flash` (the only DeepSeek Flash on the owner's paid OpenCode plan; it answered a one-word
   test).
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
   *Rec (revised 2026-12-08, after the three-lane research the owner asked for):* the nine rules and the Guardian
   checklist in [the research report](../research/2026-12-08-ai-slop.md). Rules alone don't hold quality, so they stay
   short and grow only from problems actually seen.
   Owner (2026-12-08): every rule must be checkable in practice, and add a UI rule: no text on menu items and buttons
   where an icon is enough.
   *Rec (after the second research round):* the reworded rules in [the checks report](../research/2026-12-08-rule-checks.md),
   each with its checker; rules 7 and 8 are advice and never block. The UI rule uses a per-project icon list and goes
   only into UI projects. Phase 2 writes the rule files and the reviewer checklist; the script checks are phase 4.
   Answer (2026-12-08): accepted, with the icon-list version of the UI rule.
9. **Session resume:** will task groups need one CLI session across several tasks (Claude `--resume`,
   `codex exec resume`)? Phase 4 decides; here we only check that the adapters *can* resume and that they return
   a `session_id`.
   *Rec:* capture `session_id` now and build resume support only if phase 4 chooses it.
   Research (2026-12-08): [session and context handling](../research/2026-12-08-session-context.md). It favours resume
   for immediate retries inside one task, and fresh sessions elsewhere.
   Lifecycle (2026-12-08): [when a session ends](../research/2026-12-08-session-lifecycle.md). A time limit today stops
   only the main process and can leave commands running; the adapters must stop the whole process tree.
   Answer (2026-12-08): **one session per task** (and per role).
   - Phase 2 builds resume into all four adapters, records each session (ID, task, role, folder, last used,
     open/closed), never resumes one from two places, and stops a call together with everything it started.
   - A failed check resumes the same session. It closes when the task passes, fails or is cancelled; after a long
     wait the next call starts fresh from the handoff note. The end of a run closes anything still open.
   - Left to phase 4: whether a review fix resumes, and when session files are deleted.
10. **A limited GitHub login for agents** (decided in phase 0, 2026-12-08): agents use the owner's login today, so
    only instructions stop them merging. Which kind of login, and how does the runner hand it to agent calls without
    putting it in prompts or logs? Note that a login able to push code may also be able to merge, so verify that the
    chosen setup really blocks it.
    *Rec:* decide after checking GitHub's current options in this phase.
    Checked (2026-12-08):
    - Merging needs the same permission as pushing (Contents: write), per GitHub's
      [fine-grained token permissions](https://docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens)
      (read through a page summary).
    - `main` on steerme-core and the lab needs a pull request and passing checks but no approval, so any login that can
      push can also merge.
    - A separate login helps only if the agent can't reach the owner's stored login on the same PC.

    *Rec (proposed):* agents get no GitHub login; they commit, and the runner pushes. This changes the `git` role
    ("commit and push its own branch"). It is a fence, not a wall: a separate Windows user or a container would be the
    wall.
    Answer (2026-12-08): **no separate login**, rollback plus guards (the proposal above wasn't taken).
    - The owner's reason: an agent that can run commands can get around a login limit, and a merge can be reverted.
    - Guards: the protection on `main` stays; merge and force-push commands are blocked in each tool's permissions;
      SteerMe stops and warns if `main` moved during a call.
    - The `git` role stays: commit and push its own branch.
    - Reopened in [phase 9](phase-9-security.md) before a project deploys on merge, uses real secrets or touches real
      data.
11. **Start-up tokens per call** (found in phase 1, 2026-12-08): a two-sentence question on the tiny lab repo wrote
    44,944 and read 44,241 cache tokens. Probably the CLI's own setup (user instructions, plugins, tools), not
    measured yet. Should agent calls start with a stripped-down setup?
    *Rec:* measure with and without it, then strip what a persona doesn't need.
    Measured (2026-12-08, Claude Haiku, a tiny repo, tokens carried before any work):

    | Setup | Tokens | Project's own instructions |
    |---|---|---|
    | today, everything | about 45,000 | kept |
    | without MCP servers | about 42,000 | kept |
    | also without user settings | about 38,000 | kept |
    | also without skills, only six tools (`--setting-sources project,local --strict-mcp-config --disable-slash-commands --tools ...`) | about 10,800 | kept |
    | `--safe-mode`, six tools | about 8,400 | **lost** |

    - In the lab project the fourth setup used 9,400 and did not see the owner's global instructions. A folder inside
      the user's home still picks them up.
    - Codex: 18,000 today, 15,800 with `--ignore-user-config`. OpenCode and Antigravity are not measured.

    *Rec (proposed):* the fourth setup for every call: SteerMe's rules and the project's instructions, nothing of the
    owner's personal setup. A persona can't add to it for now.
    Answer (2026-12-08): **keep the full setup** (the proposal above wasn't taken). Agent calls load the owner's
    instructions, plugins, skills and connected services.
    - Build note: loading a tool isn't permission to use it. The permission locks (questions 5 and 10) must cover
      connected-service tools too, because the changed-folder check can't see what they do outside the project.
    - The metrics record each call's start-up tokens, so the cost stays visible.
12. **The changed-folder check of `steer call`** (from the third phase 1 review, 2026-12-08): it reads git's shared
    folder, so work in another worktree of the project during a call raises a false alarm. The owner left it for
    this phase.
    *Rec:* stop agents writing with the harness permission flags (question 5), run each read-only call where nothing
    else is working, and narrow the check to that worktree.
    *Rec (refined 2026-12-08):* narrow the check: every file in that worktree, its own HEAD and index, plus git's
    settings and hooks; ignore the shared branches, objects, logs and other worktrees. A throwaway copy per call would
    also work, but Claude's cache and resume are tied to the folder.
    Research and test (2026-12-09): [read-only agents](../research/2026-12-09-read-only-agents.md). Antigravity's plan
    mode writes files; it needs explicit deny rules.
    *Rec (changed 2026-12-09):* read-only calls work in their own separate clone (no link back), one fixed folder per
    task and role so cache and resume survive. Check that clone, plus the real project's git settings and hooks.
    Containers or a Windows sandbox belong to phase 9.
    Owner (2026-12-09): **no separate copy**; a second path can confuse the agent and the owner. Proposes controlling
    read-only through the persona and the prompt alone, which would reopen question 5.
    Tested 2026-12-09: with the full setup loaded, an allow list lets Claude and Codex read files, web pages and the
    knowledge base while writes are refused. A locked agent may still write in its own scratch or plan folder and answer
    with only a summary.
    Answer (2026-12-09): **both** the tool's own lock and a strict read-only prompt (question 5 stands). No separate copy.
    - Read-only means an allow list: read and search files, read web pages, search the knowledge base.
    - The prompt asks for the whole result in the answer and no file at all; SteerMe checks the answer before saving it,
      and an empty or summary-only answer is a failure.
    - The changed-folder check covers the call's own folder, its HEAD and index, and git's settings and hooks; it ignores
      what other worktrees do. The `main`-moved warning (question 10) stays.

## Build steps (approved 2026-12-09)

Tests come first in every step.

1. **Samples:** record real output from all four tools (a normal answer, a resumed one, an error) in
   `tests/fixtures/`, with nothing private in them.
2. **Personas:** `personas/<name>.yaml` for the four day-one personas and the two backups, and
   `personas/_stages.yaml` for the default persona per stage. `src/steerme/personas.py` loads and checks them
   (unknown fields refused, vendor rule including backups). A project's `.steer.yaml` may only pick names.

   | Stages | Default persona |
   |---|---|
   | Triage, Prompt Factory, Sage | `fast-cheap` |
   | Agent Workshop, Devil's Advocate, Charter, Planitarium, Decomposer | `deep-planner` |
   | Forge, Assembler, Gatekeeper | `builder` |
   | Guardian | `careful-reviewer` |

3. **Adapters:** `src/steerme/adapters/` for Claude, Codex, OpenCode and Antigravity, one `run` each: start or resume,
   effort, permission level, usage figures, session ID, and the kind of error.
4. **Stopping:** a time limit stops the call and everything it started (agents and the test gates).
5. **Permissions:** read-only allow list per tool; merge and force-push blocked for `edit` and `git`; a project's own
   settings can't loosen either. A tool that fails the read-only test is refused for read-only work (Antigravity today).
6. **Prompts:** `prompts/_rules.md`, the UI rule, the read-only wording and the reviewer checklist.
7. **Checks around a call:** the answer is checked before use; the narrowed changed-folder check; the `main`-moved
   warning.
8. **Backups:** the error table from question 7, one backup try.
9. **Store:** sessions (ID, task, role, folder, last used, open/closed), error kind and status, start-up tokens.
10. **`steer call`:** `--persona` to choose one and `--follow-up` to resume the last session. Remove `roles.yaml` and
    `harness.py`; update README and CHANGELOG.
11. **Lab run:** questions through Claude, Codex and OpenCode with a follow-up each; one forced backup; a write attempt
    that is refused; `steer stats --by persona`. The write side of `edit` / `git` is tried in a throwaway folder.

## Done when

- Every call in a lab run has persona, model, effort, role and token fields filled where the tool provides them.
- A read-only persona can't change the project; a change that slips through is caught.
- A simulated quota error switches to the backup once; a follow-up resumes the same session.
- A time limit leaves nothing running.
- `roles.yaml` and `harness.py` are gone; tests are green.

## Out of scope

New pipeline layers; personas beyond the day-one four.

## Changed after the phase

- 2026-12-12 (owner): new persona set, backups and reviewer rule. They replace the answers to questions 3 and 7 and the
  stage table's Sage line; see [DECISIONS](DECISIONS.md), "Personas". Built in phase 3, step 1.

## Log

- 2026-12-08: drafted.
- 2026-12-09: all 12 questions answered; build steps proposed.
- 2026-12-09: build steps approved. Built steps 1–10. Found while testing the real tools
  ([results](../research/2026-12-09-read-only-agents.md#what-the-built-adapters-hold-2026-12-09)):
  - Codex and Antigravity report running totals on a resumed session; the adapters count the difference or the steps.
  - Antigravity ran a forbidden force push despite a deny rule, so it gets file editing only. Codex is not used for the
    `git` role. No day-one persona is affected.
  - OpenCode has no knowledge-base search when read-only (it is a backup only).
  - "Summary-only answer" can only be told apart once a stage says what its answer must hold (phases 3–4).

- 2026-12-09: **lab run** on `agent-delivery-lab` (store in `%LOCALAPPDATA%\steerme-runtime\phase2-lab`, so the
  everyday database was not upgraded):
  - a question and a follow-up through Claude (`fast-cheap`), Codex (`careful-reviewer`) and OpenCode
    (`backup-deepseek`), all answered; `steer stats --by persona` showed tokens for each;
  - a wrong model name on `fast-cheap` (404) switched to `backup-hy4` once, with a warning to fix the persona;
  - a request to create a file was declined and the lab stayed clean; the tools' own locks were proven separately in
    throwaway repositories;
  - closing the change closed its sessions.
  - **Found and fixed:** after a time limit the agent's `ping` kept running, because Git's shell leaves a Windows job
    that permits it. The job no longer permits it; rerun: `ping` seen running, gone afterwards.
  - **Fixed too:** start-up tokens were also counted on follow-ups; `backup-deepseek` has no `medium` effort, so it is
    set to `high`.
  - Tests: 161 pass, ruff clean.
  - Left: commit, pull request and the review by another vendor, when the owner asks.
- 2026-12-09: pull request 3 reviewed by Codex (`gpt-6-luna`, high): BLOCK, three findings, all true. Fixed: a persona
  chosen by hand could break the vendor rule; other spellings of a push to `main` were not blocked (real Claude and
  OpenCode now refuse them and still push their own branch). Noted for phase 9: the Linux time limit.
- 2026-12-09: two more Codex checks of the fixes. The second found `git push --all` / `--mirror` open and the `gh api`
  pattern too broad (fixed). The third confirmed both and blocked on one more: a plain `git push` while on `main`. Not
  fixed here: no agent has a `git` role call yet, GitHub refuses direct pushes to `main` on this repository, and the
  check belongs to the runner (phase 4, question 20).
- 2026-12-09: the owner merged pull request 3; phase 2 is done. The open review finding is part of a wider analysis the
  owner asked for ([phase 9](phase-9-security.md), question 8).
