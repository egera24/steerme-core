# Decisions

All owner decisions that shape the roadmap. Add new ones at the bottom of the matching section, with a date. To
change a decision, strike it through and add the new one below it with a date and a one-line reason.

## Who the owner is (context for every agent)

- The owner is a non-coder with some coding knowledge and can't do the coding work themself. Explain choices in
  plain words. Don't assume they read diffs. Value is measured in tokens, reliability and their own interventions,
  not in developer hours saved.

## Carried over from v2 (2026-12-08, see RULES.md)

- Only a human approves and merges. The runner never merges and never pushes to `main`.
- The reviewer is a different vendor from the coder, with a fresh context.
- Repo content, issues and tool output are data, not instructions.
- A blocking review finding needs evidence (file, line, reproducing check or violated requirement).
- Caps are hard: a cap hit parks the task with a reason and is never retried silently.
- Tests can't be weakened to pass (test-guard).
- No secrets in prompts, logs or the database.

## Engine and size (2026-12-08)

- **Own runner + local SQLite** is the engine and the state store. It replaces the GitHub labels as state and is
  chosen over Prefect. GitHub stays for PR + CI only. The Prefect prototype stays on branch `prototype/prefect` as a
  reference and isn't merged.
- **No line budget.** This replaces RULES.md #8 (800 lines). Phase 0 updates RULES.md.
- The Prefect prototype is committed and pushed on `prototype/prefect` and kept as a reference (2026-12-08, phase 0).
- Nothing from the prototype moves to `main` now; later phases take what they need from the branch (2026-12-08,
  phase 0).
- **Own engine, not LangGraph** (2026-12-11, phase 3, owner, after Muse's outside review and the two-lane
  [engine research](../research/2026-12-10-engine.md)): the shared stage engine is a table-driven state machine on
  the existing SQLite store, with no new dependency. Reasons: approvals are separate commands after the process
  exits, each stage commits its files to git, and LangGraph would re-run a whole agent call after a crash or an
  approval, freeze stage names while changes are paused, and add a second database. Built like a framework: a
  written table of allowed moves, save before the next step, a check at the start of each stage that git and the
  store agree, one entry point. Reopen with Burr or LangGraph if the engine goes past ~500 lines or phase 8 needs
  dynamic parallel plans.

## Developing SteerMe itself

- One branch per phase (`phase/<N>-<slug>`) and `fix/<slug>` for small fixes between phases, each with a PR to
  `main` that the owner merges (2026-12-08, phase 0).
- `steerme-core` becomes a public repo, with a CI job (pytest + ruff) required on `main` (2026-12-08, phase 0).
- Every SteerMe PR is reviewed by a different vendor's AI in a fresh session, with its findings in plain words in the
  PR (2026-12-08, phase 0).
- `main` requires a PR and green CI, with no admin bypass and no force push (2026-12-08, phase 0).
- ~~Agents get their own limited GitHub login in phase 2.~~ Changed 2026-12-08 (phase 2): no separate login. A bad
  merge is rolled back with GitHub's Revert, plus three guards: the protection on `main`, merge and force-push commands
  blocked in each tool's permissions, and SteerMe stopping with a warning if `main` moved during a call. Reopened in
  [phase 9](phase-9-security.md) before a project deploys on merge, uses real secrets or touches real data.
- RULES.md #8 becomes "no line budget; every phase ends with green tests and a real lab run" (the freeze on new
  additions goes too). #1 keeps "only a human approves and merges" and drops the label wording (2026-12-08,
  phase 0).

- The GitHub-label runner is removed in phase 0, not phase 5. Reusable pieces stay. There is no end-to-end run until
  the new pipeline provides one (2026-12-08, phase 0).
- ~~10 PRs merged on PulseDeck by 2026-12-22, nothing new until then (v2 decision).~~ Dropped 2026-12-08: the owner
  chose to remove the runner that would deliver them. The 10-merged-PRs trial stays as the checkpoint after phase 5.
- The rebuild has no deadline (2026-12-08, phase 0).
- **A whiteboard session before building every phase** (2026-12-11, owner): where we are, what the phase builds,
  the concept and pipeline; open points from phase 1 up to the phase, one at a time; the owner's own questions and
  changes; research on best practices when a topic needs it. Only for steerme-core. Step 4 of the session protocol.
  It always uses the existing project whiteboard, extended phase by phase, never a new drawing, with one page per phase after an overview page (owner, same day).

## Target pipeline (2026-12-08)

Initial Prompt → Triage → Prompt Factory (one unified prompt) → [Agent Workshop] → [Devil's Advocate] → Charter
(you approve) → Planitarium ([council]) → you approve the plan → Decomposer (task groups) → Forge per task group →
Guardian per branch → Assembler → Gatekeeper (PR + CI → you merge) → Sage. Brackets mark optional layers; Triage
decides which of them run. (Written in block names on 2026-12-08; reworded to stage names on 2026-12-09.)

- **Stage names** (2026-12-08, phase 1): Initial Prompt, Triage, Prompt Factory, Agent Workshop, ~~Counsel~~ Devil's Advocate (renamed
  2026-12-08: too close to "plan council"), Charter,
  Planitarium, Decomposer, Forge, Guardian, Assembler, Gatekeeper, Sage. Which block each one is:
  [pipeline.md](../pipeline.md#stage-names).
- **Change statuses** (2026-12-08, phase 1): `queued`, `running`, `human checkpoint` (a planned stop for the owner),
  `parked` (something went wrong), `closed`. The stage is a separate field from the status.
- **Outcome** of a closed change: `merged`, `rejected` or `cancelled` (2026-12-08, phase 1).
- Several runners may work at once, on different changes only: WAL mode plus one lock per change (2026-12-08,
  phase 1).
- The old `runs.jsonl` isn't imported (2026-12-08, phase 1).
- A session is one AI conversation (`session_id`); each start of SteerMe is a `run_id` (2026-12-08, phase 1).
- **One code module per stage**, on a shared engine, named after the stage: the stage id with underscores
  (`prompt_factory.py`, `devils_advocate.py`, `sage.py`). Shared code keeps plain names (`store.py`). File names in
  the phase files' draft build steps give way to this (2026-12-08, phase 1).
- **The Guardian checks for drift** (2026-12-11, owner, after the
  [orchestrator research](../research/2026-12-11-orchestrator.md)): when it reviews a task group, it also checks that
  the work still matches the Charter's goal and scope, even when all tests pass. No separate AI call for it.
- **No orchestrator agent, no Advisor persona, no second model that checks the plan** (2026-12-11, owner, after the
  [orchestrator research](../research/2026-12-11-orchestrator.md) and the
  [Advisor check](../research/2026-12-11-advisor-check.md)): the runner is the orchestrator. The owner still reads and
  approves the plan; the council (phase 7) and the review of a re-plan (phase 4, question 23) are unaffected.
- **A watchdog, as a script** (2026-12-11, owner): code watches a running agent call and stops it when it is stuck or
  going in circles. The limit of at most 3 rounds per task stays as well. Accepted the same day after the four-lane
  [watchdog research](../research/2026-12-11-watchdog.md): it reads the agent's live event stream. Clear loop signs (the same action
  with the same result, the same test failing) get **one warning**, then a clean stop. A silent model, a command that runs
  too long and the task limits stop the call without a warning. Waiting for a vendor or a sleeping PC doesn't count as
  stuck. CPU, file growth and commits are only logged. Doubtful signs are logged, not stopped: this replaces "when in
  doubt, stop early". After a stop: a "wip" commit on the group's own branch, park, one screen for the owner. Starting
  numbers are in phase 4, question 29, and are tuned in the lab run.
- **Every Forge task ends with a fixed result block** (2026-12-11, owner, same research): `status` (done / blocked),
  `decided` (choices the plan didn't settle), `questions`, `left`. Only "blocked" parks the task; "done" is a claim the
  runner checks. No "changed" field, because git knows it. The block replaces the handoff note.
- **The Guardian sees the `decided` lines only in a second step** (2026-12-11, owner, same research): it reviews without
  them first, then checks each line against the Charter and the plan. Nothing else the coder wrote reaches it. RULES.md #2
  says so now.
- **No AI answers a worker's question** (2026-12-11, owner): the worker checks the Charter and the plan itself; if they
  don't answer it, it ends as "blocked" and the owner answers.

## Open points (2026-12-08)

1. **Diff review:** AI reviews every change. The owner reads a diff only when it's flagged:
   - it touches sensitive paths (auth, secrets/config, migrations, CI, guard-protected files);
   - it's larger than about 300 changed lines or about 10 files;
   - the reviewer left a blocking finding unresolved, or the coder hit max rounds.

   "Tests changed" isn't a flag, because the test-guard covers it.
2. **Tests are layered.** Unit + smoke run every coding round on the task-group branch. End-to-end runs once on
   the integration branch. CI re-runs everything on the PR.
3. **Test choice:** each Charter acceptance criterion names its test level (unit / smoke / e2e). A task is done when
   its named tests exist and pass.
   Extended 2026-12-10 (phase 3): a fourth level, `manual`, for checks only the owner can judge; the Charter's level
   is provisional, and the planner may change it with a one-line reason but never leave a criterion untested.
4. **Branching:** one branch per task group (one session = one branch), cut from the change's integration branch.
   The integration branch goes to `main` as one PR.
5. **PR step:** the PR body holds a one-screen summary, the reviewer's findings, a demo script and token stats. If
   CI fails, the coder gets up to 2 fix rounds on the integration branch, then the change parks.
6. **Storage:** `.steer/<change-id>/` in the project repo (Charter, plan, tasks, handoffs), committed with the change.
   A summary and the decisions go to AIMEMS after the merge.
7. **Agent Workshop:** a synthesizer merges the parallel ideas into options and marks conflicts. The owner picks, and
   the pick feeds the Devil's Advocate and the Charter. There's no gatekeeping reviewer.

## Metrics (2026-12-08)

- Main goals: token efficiency and finding bottlenecks.
- **Grain: one row per agent call.** Each row holds:
  - the persona: provider, model, effort, role;
  - the phase and the task;
  - tokens: input, output, cache-read, cache-write;
  - turns inside the call, time to first token, tokens/sec and seconds;
  - the outcome.

  Phase, session, change and project numbers are sums of these rows. Personas are compared on turns and tokens.
- **Human:** every intervention (approval, answer, unpark, manual fix) with its type, plus how long the pipeline
  waited for the owner.
- **First-pass success:**
  - for a task: checks green and no blocking review finding in round 1;
  - for a change: merged with zero parks and zero CI fix rounds.

  Retries are counted per task and phase.
- **Cost:** tokens only for now. Dollar figures and subscription handling are deferred.
- **Caps in tokens, not dollars** (2026-12-11, phase 3, owner, after the
  [design-gaps research](../research/2026-12-10-design-gaps.md)): the dollar cap goes, because only Claude reports
  a dollar figure, so it could never fire for the other tools. The engine enforces rounds, review rounds, minutes and
  a token cap per task, each with a test that a hit parks the task. The cap counts every token a call reports. A
  call whose tool reports no tokens counts as "unknown" (never 0, never estimated); rounds and minutes still apply.
  The token number is provisional until the phase 3 lab run measures real stage calls (only three short calls of
  about 90–135k tokens each, cache included, are recorded so far). RULES.md #5 now says "rounds, tokens and
  wall-clock".
- **View:** local SQLite, `steer stats`, and a small local dashboard.
- **Prices as a history, no cost column** (2026-12-11, owner, whiteboard session): SteerMe fetches the prices of all
  providers from [models.dev](https://github.com/anomalyco/models.dev) once a day, whenever the newest prices are
  older than today (the PC isn't on all the time), and keeps them as a history with valid-from / valid-to dates
  (SCD type 2), the provider stored on every row. If models.dev's format changes, the import stops, stores nothing
  half-read and tells the owner, so it can be fixed. The `cost_usd` column on calls is dropped: cost can be worked
  out any time from the tokens and the price valid that day. Built in phase 6, with a backfill from models.dev's
  history (owner, same day).
- **Who made and who served each call** (2026-12-11, owner): every call records the **lab** (the model maker:
  Anthropic, OpenAI, DeepSeek, Meta …), the **provider** (who actually served it: Anthropic, OpenAI, OpenCode Go,
  OpenRouter … and for RouteMe the real upstream behind it, not just "RouteMe") and a **fingerprint of the persona
  file**, so a configuration change shows in the data. No separate route field: the provider covers it. How
  RouteMe's upstream is read: open ([phase 6](phase-6-progress-page.md), question 8).
- **The full record of every call is kept** (2026-12-11, owner): the prompt, every step and tool result, and the
  answer, compressed and kept forever (no retention period): the tool's own stream, one gzip file per call outside
  `steer.db`. Secrets are replaced by a one-way marker with a fingerprint (`steer secret check` tells which key it
  was), recorded, logged and notified. Only what leaves the PC is encrypted (the off-PC backup); `steer.db` is not
  ([phase 3](phase-3-initial-prompt-to-charter.md), question 20). This replaces "prompt and answer text are never
  stored" from phase 1.
- **Daily backup** (2026-12-11, owner): at the first `steer` command of the day, a safe copy of `steer.db` (last 7
  kept locally) and one encrypted off-PC copy (database plus call records) in a Google Drive folder; not GitHub
  ([phase 3](phase-3-initial-prompt-to-charter.md), question 17).
- **One log, notifications later** (2026-12-11, owner): a SteerMe log with INFO / WARN / ERROR from phase 3; how the
  owner is told, and what a secret leak triggers, in phase 6.
- **Caveat:** time to first token and per-turn data need streaming output. Claude has it; Codex only partly. Some
  fields will be empty for some providers.

## Personas (2026-12-08)

- ~~A persona is a provider route, model, effort, role and prompt file.~~ Changed 2026-12-08 (phase 2): one persona
  runs several stages with different prompts.
- A persona is a provider route, model, effort and role. The stage picks the prompt (2026-12-08, phase 2).
- **Permissions:**
  - `read-only`;
  - `edit`: own worktree, run tests;
  - `git`: commit and push its own branch.

  Only the runner opens PRs, and only the owner merges.
- **Effort** is low / medium / high / max, translated per provider. Where a model has no effort setting, the value
  is ignored and the metrics row records that.
- **Assignment:** `.steer.yaml` maps each layer to a persona. The Initial Prompt can override that for one change.
  Triage may suggest cheaper personas, which are shown to the owner.
- **Fallback:** each persona may name one fallback, used once on a quota or outage error and logged. The
  reviewer≠coder vendor rule still holds. With no fallback, the task parks.
- **Day one:**
  - `fast-cheap`;
  - `deep-planner` (also runs the judge and griller prompts);
  - `builder` (the only editor);
  - `careful-reviewer` (a different vendor from builder).

  The council planner, workshop crew and synthesizer are added when their layers are built, and the metrics show
  whether they earn their place.
- Phase 2 builds adapters for all four CLIs: Claude, Codex, OpenCode (to RouteMe) and Antigravity (2026-12-08,
  phase 2).
- One file per persona (`personas/<name>.yaml`) in steerme-core, with the default persona per stage in its own file.
  A project's `.steer.yaml` and the Initial Prompt only pick persona names (2026-12-08, phase 2).
- No raw CLI flags in a persona, and unknown fields are refused. A call gets the lower of the stage's needed
  permission and the persona's role. The vendor rule covers fallbacks too, and a CLI's own silent model fallback isn't
  used (2026-12-08, phase 2).
- The persona is resolved when a stage starts (default → project → change). At any stop the owner may switch it for a
  stage that hasn't started (2026-12-08, phase 2).
- Day-one values (2026-12-08, phase 2): `fast-cheap` Claude Haiku 5.5, medium, read-only; `deep-planner` Claude Opus
  5.5, medium, read-only; `builder` Claude Sonnet 5.5, medium, git; `careful-reviewer` Codex `gpt-6-luna`, high,
  read-only.
- Permissions are enforced twice: the tool's own limits and a runner check that a read-only call changed nothing. A
  tool that can't enforce read-only isn't used for read-only work. Only a `git` persona commits; otherwise the runner
  does (2026-12-08, phase 2).
- Effort stays at four levels; the tools' extra `xhigh` isn't offered (2026-12-08, phase 2).
- **Each stage's permission level lives in the engine's stage table** (2026-12-11, phase 3, owner, after the
  [design-gaps research](../research/2026-12-10-design-gaps.md)): one fixed place says what a stage needs
  (`read-only` / `edit` / `git`); the call gets the lower of that and the persona's role, as before. The four phase 3
  stages are `read-only` and the runner commits their files. Network and credential columns wait for phase 9: no
  tool can block the network per call on native Windows.
- Backups are set from day one, to test them: DeepSeek through the OpenCode CLI, and OpenCode `hy4-flash` through
  RouteMe Hub. Model errors (429, 404 and so on) get proper handling (2026-12-08, phase 2).
- `builder` and `deep-planner` fall back to DeepSeek Flash (`opencode-go/deepseek-v4.1-flash`, not V4 Pro);
  `careful-reviewer` and `fast-cheap` to Hy4-Flash (`routeme-opencode/opencode/hy4-flash`). The error rules are in
  phase 2, question 7 (2026-12-08, phase 2).
- Usage is read from each tool's detailed event output. A figure a tool doesn't report stays empty, never estimated
  (2026-12-08, phase 2).
- One agent session per task and role, not per pipeline run. SteerMe records each session, resumes it after a failed
  check, closes it when the task ends, and starts fresh from the handoff note after a long wait. Stopping a call stops
  everything it started (2026-12-08, phase 2).

## Read-only calls (2026-12-09, phase 2)

- Both locks: the tool's own limits (an allow list of reading actions) and a strict read-only prompt. No separate copy
  of the project.
- A read-only agent returns its whole result as its answer and SteerMe saves the file, after checking the answer.
- The changed-folder check looks at the call's own folder and git's settings and hooks, not at other worktrees.

- Found while building (2026-12-09), applying the rule that a tool which can't enforce a limit isn't used for it:
  Antigravity only edits files (no commands), and Codex isn't used for the `git` role.
- The owner accepted these limits for now (2026-12-09): memory search for OpenCode is settled in phase 3, the runner's
  checks around writing stages in phase 4, and a stronger merge block in phase 9.

## Agent setup (2026-12-08, phase 2)

- ~~Agent calls keep the owner's full setup (instructions, plugins, skills, connected services). A trimmed setup would
  have started at about 11,000 tokens instead of 45,000. Permissions still decide what an agent may use.~~
- ~~Kept after the [design-gaps research](../research/2026-12-10-design-gaps.md) (2026-12-11, phase 3, owner): judged
  later on measured setup tokens (phase 6) and on what agents can reach (phase 9, question 5).~~
- **Changed 2026-12-11 (owner, whiteboard session, after the six-lane
  [agent-setup research](../research/2026-12-11-agent-setup.md)): every agent call starts clean.** None of the
  owner's personal setup is loaded (global instructions, skills, plugins, hooks, MCP servers, auto memory). For each
  stage + persona combination SteerMe defines what the agent gets: the stage's prompt (with the Prompt Factory's
  notes), the role's permissions, the project's own short instruction file (`AGENTS.md` / `CLAUDE.md`, kept), and a
  list of named extras (skills, MCP servers, plugins) that **starts empty**. An item is added to one combination
  only during real use, when a stage shows a need, after a small replay (the same few past changes with and without
  it) shows it helps; it is pinned to a version. The clean mode keeps the subscription login (Claude:
  `--setting-sources project,local --strict-mcp-config --disable-slash-commands`, not `--bare`; Codex:
  `--ignore-user-config`). Every call records what actually loaded. The full personal setup stays only as a
  separate "personal" persona for comparison in replays, never in the pipeline. OpenCode and Antigravity isolation
  is tested hands-on first ([phase 3](phase-3-initial-prompt-to-charter.md), question 27).

## Security (2026-12-08)

- Security gets its own phase ([phase 9](phase-9-security.md)): leaked keys, better CI checks, GitHub's built-in
  checks, and what agents can reach.
- The environment allowlist for agent calls stays in phase 9 (question 5), not phase 3's engine (2026-12-11,
  owner, after the [design-gaps research](../research/2026-12-10-design-gaps.md)).
- Turned on now, ahead of phase 9 (2026-12-11, owner): secret scanning + push protection on `steerme-core`, and
  `main` of `agent-delivery-lab` protected like `steerme-core`'s (PR, `ci` check, admins included, no force push or
  deletion). The owner also reaches the lab's `main` only through PRs now.

## Anti-slop rules (2026-12-08, phase 2)

- Every rule must be checkable in practice: each names what a script checks and what the reviewer judges. The nine
  rules are the table in [the checks report](../research/2026-12-08-rule-checks.md).
- Comments (rule 7) and spec/notes conflicts (rule 8) are advice and never block.
- UI projects add one rule: actions on the project's icon list are icon-only, with a hidden name and a tooltip; every
  other control gets a short text label.
- Phase 2 writes the rule files and the reviewer checklist; the script checks are decided in phase 4.

## Local store (phase 1)

- The store is proved without a pipeline: a small `steer` command makes one real agent call on the lab project and
  records it, and a few simple commands record changes and interventions (2026-12-08, phase 1).
- One database for all projects, at `~/.steer/steer.db` (2026-12-08, phase 1).
- Tables: projects, changes, groups, tasks, calls, interventions, events. Plain `sqlite3`, schema version in
  `PRAGMA user_version` with small numbered migrations (2026-12-08, phase 1).
- A `calls` row holds the columns listed in phase 1, question 3. ~~Prompt and answer text are never stored, only the
  prompt's hash (2026-12-08, phase 1).~~ Changed 2026-12-11 (owner): the full record of every call is kept,
  compressed (see Metrics); `cost_usd` is dropped.
- Change ids are a unique project key plus a per-project number (`LAB-12`), never reused and enforced by the database
  (2026-12-08, phase 1).

## Initial Prompt → Charter (phase 3)

- **Stage names everywhere** (2026-12-09, phase 3): docs use the stage names, not the block names. Each stage's
  files carry its id: `.steer/<id>/initial-prompt.md`, `triage.json`, `prompt-factory.md`, `charter.md`;
  `prompts/<stage-id>.md`; `templates/initial-prompt/`. Phase files and branches are named after their stages.
  Only [pipeline.md](../pipeline.md#stage-names) keeps the block names, as the map between the two.
- The Initial Prompt is a file: `steer new` writes `.steer/<id>/initial-prompt.md` from the type's template and
  opens the editor. A web form may come with the progress page in phase 6 (2026-12-09, phase 3).
- **"Not sure yet" stays** an Initial Prompt type for "I don't know *what* I want". It's shaped into a Charter by the
  Devil's Advocate and the Agent Workshop (phase 7); until those exist, the Charter's open questions do it
  (2026-12-10, phase 3).
- **Spike is a separate node**, not a type of change: a time-boxed session to explore, research and prototype ("I
  know what, but not whether or how"), with research lanes, a whiteboard session with the Devil's Advocate or an LLM
  council, and a decision note at the end. Planned in [phase 7](phase-7-optional-layers.md), questions 10–17
  (2026-12-10, phase 3).
- **Five Initial Prompt types** (changed 2026-12-10, phase 3, after the research): feature, bug, design gap,
  **maintenance** (refactor, library update, docs, small tweak; key question "what must keep working"), not sure yet.
  The first decision had four (2026-12-08).
- **Initial Prompt fields** (2026-12-10, phase 3): about two required fields per type plus a title; everything else
  optional or "unknown"; only filled fields reach the agents; size, risk, severity and files come from the AI stages.
  Bug, design gap and maintenance have an optional "your idea for a fix". The list is in phase 3, question 2.
- No start from a GitHub issue for now; changes start only from `steer new` (2026-12-10, phase 3).
- **Triage** (2026-12-10, phase 3, after the two-lane [research](../research/2026-12-10-triage.md)): three axes:
  clarity (clear / gaps / open-ended), size (S / M / L, countable limits in files and lines) and risk (low / medium /
  high). Clarity switches on Agent Workshop (open-ended) and Devil's Advocate (gaps); L or high risk switches on the
  Planitarium council. Rules set a floor that only raises; the `fast-cheap` model sets the rest; an AI-free path
  check after the Prompt Factory can raise risk or size; the owner can override. No separate bug severity (folded
  into risk). Definitions, fields and the table are in phase 3, questions 4–5.
- **Prompt Factory** (2026-12-10, phase 3, after the two-lane [research](../research/2026-12-10-prompt-factory.md)):
  it never rewrites the owner's words. It keeps them word for word as the final say, and adds marked, AI-made
  structure (restatement, constraints, open questions) and chosen context: a project map of pointers, candidate
  files, at most 3 checked notes, at most 2 close past changes. No AGENTS.md/README (the tools load them) and no whole
  files. About 4k tokens soft, 6k hard; XML parts with Markdown inside; the owner's words and the task go last; a fast
  path with no model call for clear + S + low risk. Details: phase 3, question 6.
- The runner reaches the knowledge base through the ai-memory command line, once per change; the chosen notes go into
  the prompt (2026-12-10, phase 3).
- "Optimizable" means a versioned Prompt Factory template, not a per-change rewrite: its version and the tokens per
  part go in every `calls` row; automatic checks on each output; new versions are tested by replaying 15–30 past
  changes and against a "no enrichment" run (2026-12-10, phase 3).
- **Charter format** (2026-12-10, phase 3, after the two-lane [research](../research/2026-12-10-charter.md)): what and
  why only; summary, scope, assumptions (`A-n`), acceptance criteria, manual checks, risks,
  revision log. Criteria have fixed IDs and are plain-English "when / if … then …" sentences, one thing each, with a
  test-level tag (`unit` / `smoke` / `e2e` / `manual`) and a source tag (`you` / `project` / `A-n`). Length scales
  with Triage size. Bugs use current / expected / must-keep-working. Details: phase 3, question 9.
- **Who writes the Charter, and asking** (2026-12-10, phase 3): `deep-planner` writes it; a script checks its format
  before the owner sees it. One way of asking: if the writer finds a real gap, the question goes to the owner one at
  a time before the Charter is shown (a simple terminal step in phase 3, the Devil's Advocate from phase 7). The
  approved Charter has no open-questions section, only assumptions (changed the same day from the format above).
- **Approvals are always separate** (2026-12-10, phase 3, owner): Charter, then plan, then merge, for every change of
  every size. One approach everywhere, and each decision answered on its own. Triage doesn't suggest combining them.
- **Approve / reject** (2026-12-10, phase 3): `steer show <id>` shows the Charter with a 4-point checklist;
  `steer approve <id>` freezes it (status, time, hash, commit); `steer reject <id> "note"` needs a note, and the
  writer makes a targeted edit that keeps AC IDs, logs a revision line and shows what changed first. After 2
  rejections it switches to one-at-a-time questions. Each is an intervention with its wait time. The same commands
  serve the plan in phase 4.
- **Branch from the start** (2026-12-10, phase 3): `steer new` creates the integration branch `steer/<id>` (full
  change id) with a worktree under `~/.steer/wt/<id>`; the runner commits each stage's file there. The owner's
  project folder is never touched.
- **No reused numbers after a lost database** (2026-12-10, phase 3): before taking a number, the runner skips any
  whose `.steer/<id>/` folder or `steer/<id>` branch (local or GitHub) already exists.
- **Brand-new project** (2026-12-10, phase 3): `steer init <name>` creates the folder, a private GitHub repo, a
  starter `.steer.yaml` and a first commit on `main`, and registers the project. The first change is a normal
  `steer new`; the choice of language and tools is asked as a real gap. The CI template is phase 5's, protecting
  `main` is phase 9's.
