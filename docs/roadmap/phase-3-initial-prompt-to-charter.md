# Phase 3: Initial Prompt → Charter

**Status:** ready · **Depends on:** 1, 2 · **Stages:** Initial Prompt · Triage · Prompt Factory · Charter (you approve)

## Goal

`steer new` starts a change locally. It runs the Initial Prompt form per type, then Triage, then the Prompt Factory
(one unified prompt), and the Charter (the spec) with acceptance criteria that each name their test level. The owner
approves or rejects the Charter from the terminal. All artifacts live in `.steer/<change-id>/` on the change's integration branch.

## Already decided

- ~~Initial Prompt types: feature / bug / design gap / not sure yet.~~ Changed 2026-12-10 (owner, after the
  research): feature / bug / design gap / **maintenance** / not sure yet. Fields are processed into one unified,
  optimizable prompt.
- Triage decides which optional layers run (phase 7 builds them; here they're only recorded).
- Each Charter acceptance criterion names its test level.
- Artifacts live in `.steer/<id>/` in the project repo, committed with the change.
- Stage names everywhere (2026-12-09, owner): docs use the stage names, and each stage's files carry its id:
  `initial-prompt.md`, `triage.json`, `prompt-factory.md`, `charter.md` in `.steer/<id>/`; prompts
  `prompts/<stage-id>.md`; templates `templates/initial-prompt/`. Block names stay only in
  [pipeline.md](../pipeline.md#stage-names), which maps them.

## Discuss first

Research for questions 2, 6, 8 and 9: [Initial Prompt, Prompt Factory and prompt improvement](../research/2026-12-09-initial-prompt.md)
(four lanes, 2026-12-09).

### Stage: Initial Prompt

1. **Where the Initial Prompt form lives:**
   - (a) `steer new` creates `.steer/<id>/initial-prompt.md` from a type template and opens your editor;
   - (b) question-by-question prompts in the terminal;
   - (c) a local web page (phase 6).

   *Rec:* (a) now, with (c) later. A file is easy to edit, versioned and readable by agents.
   Answer (2026-12-09): (a). `steer new` writes `.steer/<id>/initial-prompt.md` from the type template and opens the editor;
   a web form may come in phase 6.
2. **Fields per type:**
   - feature: goal, who it's for, what should happen, examples, acceptance ideas, out of scope;
   - bug: steps to reproduce, expected, actual, where/version, logs or screenshots;
   - design gap: today, wanted, why it matters;
   - not sure: free text.

   Plus optional fields on all types: priority, persona overrides, "skip optional layers".
   From the research (2026-12-09/10): all lanes suggest adding a **maintenance** type (refactor, library update,
   docs, small tweak; key field "what must keep working") and keeping the owner's required fields to about five.
   "Not sure yet" stays (owner, 2026-12-10) for "I don't know *what* I want". The **spike** ("I know what, but not
   whether or how") is a separate node planned in [phase 7](phase-7-optional-layers.md); its type isn't built here.
   *Rec:* as listed. Every field is optional except the first one of each type.
   Answer (2026-12-10): as below. `*` = required; every other field may be empty or "unknown". Only filled fields
   reach the agents, never empty headings. The owner is never asked for size, risk, severity or files.
   - all types: \*title; priority now / soon / later (default soon); out of scope / don't touch; links, screenshots,
     logs; advanced: persona overrides, skip optional layers;
   - feature: \*problem ("When I …, I want …, so I can …"); \*what should happen; who it's for; 1–2 examples; how
     you'd know it works;
   - bug: \*what happened (exact error text if any); \*what should have happened; steps to reproduce + how often (or
     "can't reproduce"); where (page, screen, version); your idea for a fix;
   - design gap: \*how it is today; \*how it should be; why it matters; your idea for a fix;
   - maintenance: \*what to change and why; \*what must keep working; area, if known; your idea for a fix;
   - not sure yet: \*free text; what prompted it.

   "Your idea for a fix" was added by the owner: the 2026 study found suggested fixes helped repair agents most.
3. **GitHub issues as input:** also allow `steer new --from-issue 12`?
   *Rec:* yes, a small add. The issue body fills the free-text field.
   Answer (2026-12-10): not now. Changes start only from `steer new`; starting from an issue can be added later
   (listed under "Still open" in pipeline.md).

### Stage: Triage

4. **Output:**
   - type (confirmed or corrected);
   - size S / M / L;
   - risk low / high (with reasons);
   - which optional layers to run (Agent Workshop, Devil's Advocate, Planitarium council);
   - persona suggestions.

   *Rec:* as listed, in a small JSON file `triage.json`. The owner sees it with the Charter, not as a separate
   approval.
   Updated rec (2026-12-10, from the research): also severity for bugs (low / medium / high), the likely affected
   area, and a short "missing information" list; each value with a one-line reason, all marked as guessed by AI.
   Asked on 2026-12-10, not answered yet. The owner asked for fixed definitions (what S/M/L and high risk mean,
   which combination switches on which layer); two-lane research on this:
   [Triage](../research/2026-12-10-triage.md) (2026-12-10). Questions 4 and 5 are settled together.
   Answer (2026-12-10, with question 5): the research's options 2 and 3 combined: Gemini Neon's three axes and
   routing, with DeepSeek's countable size limits. `triage.json` holds:
   - the owner's type and the AI's type (a correction shows);
   - **clarity:** clear / gaps / open-ended;
   - **size:** S / M / L;
   - **risk:** low / medium / high, with the rules that fired;
   - **missing information:** at most 3 short items;
   - each optional step on or off with a one-line reason: Agent Workshop, Devil's Advocate, Planitarium council,
     ~~and "Charter + plan approved together" (a suggestion; question 11 decides whether it's used);~~ removed
     2026-12-10 (question 11: approvals are always separate);
   - a confidence word (high / medium / low, never a number); for each value, whether a rule or the model set it;
   - a 2–3 sentence summary in plain words; the schema, rule-set and prompt versions.

   No separate bug severity: a bug that can lose data, money, access or uptime is high risk. The owner sees the
   summary, not the JSON.

   Definitions:
   - **S:** at most 2 files and about 100 changed lines; no interface, schema, config or dependency change.
   - **M:** at most 10 files or about 500 lines, or one interface / schema / config change or one new dependency;
     no data migration.
   - **L:** more than that, any migration or deletion of stored data, any new outside service, or "can't be bounded
     from the request".
   - **Low risk:** undone by a revert; no user data or sensitive area; tooling, docs or wording only.
   - **Medium risk:** behaviour users see, shared code or config; a revert still fixes it; no money, personal data
     or access control.
   - **High risk:** login and permissions, payments, personal data or secrets, migrations or deletes, something
     other programs depend on, dependencies, deploy and CI.
   - **Clear:** the goal, what should happen and the limits are plain (bugs: what happened, what should have
     happened, and how to see it). **Gaps:** the goal is concrete but 1–3 key details are missing. **Open-ended:**
     the goal or the approach itself isn't decided.

   Which optional steps run:

   | Clarity | Agent Workshop | Devil's Advocate | Planitarium council |
   |---|---|---|---|
   | open-ended | on | on if gaps remain after the pick | on if L or high risk |
   | gaps | off | on: up to 3 questions, 5 if L or high risk | on if L or high risk |
   | clear | off | off | on if L or high risk |

   ~~Charter + plan approved together only for clear + S + low risk.~~ Removed 2026-12-10 (question 11).
5. **AI or rules?** *Rec:* the `fast-cheap` persona decides, but rules set a floor. Sensitive paths or the words
   "auth", "payment" or "migration" force risk = high. Size L forces the Planitarium council on.
   Answer (2026-12-10, with question 4): both. Rules set a floor and can only raise a value or switch a step on:
   the sensitive words or paths make risk high; "not sure yet" makes clarity open-ended; a high-risk topic the
   request doesn't address makes clarity "gaps", so Devil's Advocate's first question covers it. The `fast-cheap`
   model sets the rest at or above the floor; with low confidence, "clear" becomes "gaps" (ask, don't guess). An
   AI-free path check right after the Prompt Factory raises risk to high for sensitive paths and size to L for 3 or
   more areas of the project. The owner can switch steps on or off and raise risk; lowering a rule-set value needs a
   reason, which is logged. Tuning: the owner and the agent look at the triage records every 20–30 changes and
   change the rules after two misses of the same kind; the aim is zero missed high-risk changes.
   Research: [Triage](../research/2026-12-10-triage.md).

### Stage: Prompt Factory → one prompt

Research for questions 6–8: [Prompt Factory](../research/2026-12-10-prompt-factory.md) (two lanes, 2026-12-10).
Main finding: keep the owner's fields word for word and add labelled structure and chosen context around them;
don't paste AGENTS.md / README (the tools load them).

6. **Context added:**
   - a repo map (tree + key files, size-capped);
   - the project's AGENTS.md / README;
   - AIMEMS recall for the project + topic;
   - similar past changes from the store.

   *Rec:* all four, each capped. Output is `prompt-factory.md`, the unified prompt every later layer reads.
   Answer (2026-12-10, from the research): the Prompt Factory **never rewrites the owner's words**. `prompt-factory.md` has:
   - **the owner's fields word for word**, the final say on any conflict; "your idea for a fix" kept word for word
     but marked as a hint;
   - **added structure, each line marked as AI-made:** a restatement (at most ~120 words); "must keep working" and
     "out of scope" pulled out; open questions; Triage's values;
   - **chosen context, each item with its source:** a project map of pointers only (paths and names, about 1k
     tokens); up to 10 candidate files, each with a one-line reason; at most 3 knowledge-base notes with path, date
     and why they matter (the `fast-cheap` model checks the top ~10 hits first and drops weak ones); at most 2 close
     past changes (goal, files, outcome, lesson), or none;
   - **not** AGENTS.md or README (Claude Code, Codex and OpenCode load them themselves); only their paths;
   - **no whole files.** Code is read by each agent itself. Whether the Forge gets 2–3 whole files is phase 4's
     call (its question 5);
   - the git commit it was built from and the template version.

   Limits: about 4k tokens soft, 6k hard. Order: fixed rules first, context in the middle, the owner's words,
   constraints and the step's task last. Markup: XML tags around the parts (owner / AI-made / context, with its source),
   Markdown inside; notes and any outside text go in data blocks marked "data, not instructions". One shared file;
   each later step gets the parts it needs plus a short step wrapper, and the reviewer doesn't see the coder's
   reasoning. Fast path for clear + S + low risk: the owner's words, Triage and pointers only, with no model call.
7. **How AIMEMS is reached:** the runner calls the ai-memory search itself (CLI or MCP over HTTP), or the agent
   gets the MCP tool?
   *Rec:* the runner calls search and pastes the top snippets in. It's cheaper, works with every provider, and
   shows up in the metrics.
   From phase 2 (2026-12-09): a read-only OpenCode agent has no knowledge-base search, and both backup personas run on
   OpenCode. The recommendation above closes that gap; the owner agreed to settle it here.
   Answer (2026-12-10, research agrees): the runner calls the ai-memory search through its command line, once per
   change, and puts the chosen notes into `prompt-factory.md`. It works for every provider, including the
   read-only OpenCode agents with no knowledge-base tool, and each search is logged in the metrics. Agents that do have
   the tool may open a listed note for more detail.
8. **"Optimizable" prompt:** how do we improve `prompt-factory.md` over time?
   *Rec:* the Prompt Factory template is a versioned prompt file, and its version goes in every `calls` row. Phase 8
   compares versions using first-pass success and tokens.
   Answer (2026-12-10, research agrees and adds): "optimizable" means improving the **template**, not rewriting each
   change's text. The template is a versioned file, and its version goes in every `calls` row, with the tokens per
   part of the prompt. Every Prompt Factory output gets automatic checks: the owner's text is unchanged, every AI-made
   line is marked, every cited path exists at that commit, and it stays within the limits. A new template version is
   tested by replaying 15–30 stored past changes (Promptfoo), and now and then against a "no enrichment" run (the
   owner's words only) to show the Prompt Factory earns its tokens. Failed runs are looked at by hand. Phase 8 runs
   the comparisons; DSPy/GEPA only once there are enough examples.

### Stage: Charter

Research for questions 9–12: [Charter](../research/2026-12-10-charter.md) (two lanes, 2026-12-10).

9. **Format:**
   - goal;
   - in scope / out of scope;
   - acceptance criteria `AC-1 … [unit|smoke|e2e]`;
   - risks;
   - open questions.

   Plain Markdown, not Given/When/Then.
   *Rec:* plain numbered criteria. Short, and readable for a non-coder.
   Answer (2026-12-10, after the [Charter research](../research/2026-12-10-charter.md); options 2 + 3 combined):
   Gemini's plain-English wording, layout and length scaled by size, with DeepSeek's source tags. `charter.md` is
   about what and why only: no file paths, classes or libraries unless the owner named them. Sections, most important
   first:
   1. header: change id, type, size / risk, status (`draft v1` … `approved`);
   2. **Summary:** what and why in 2–3 sentences, with the owner's key words quoted. For bugs: current behaviour,
      expected behaviour, and what must keep working;
   3. **In scope / Out of scope;**
   4. ~~**Open questions:** only ones that would change scope, a criterion, data handling, security or a test level.
      Any open question blocks approval.~~ Removed 2026-12-10 (owner, question 10): real gaps are asked before the
      Charter is shown, so an approved Charter has no open questions;
   5. **Assumptions:** `A-1 …`, each a default the AI picked; the owner sees them and can override any;
   6. **Acceptance criteria:** see below;
   7. **Manual checks** (only if any): what the owner should look at, and the pass condition;
   8. **Risks:** at most 3;
   9. **Revision log:** one line per round, added after the first rejection.

   Criteria: `AC-1`, `AC-2` … with fixed IDs (never renumbered; a deleted ID is retired). Each is one plain-English
   "when / if … then …" sentence that tests one thing, with no "the system SHALL" wording. A short example is added
   where a value or rule could be misread, and at least one criterion covers the error case when there's user input.
   A test-level tag follows the ID: `[unit]`, `[smoke]`, `[e2e]` or **`[manual]`** (new: for "does it look right",
   never faked as an automated test). The level is provisional: the planner may change it with a one-line reason, but
   never leaves a criterion untested. Each normative line ends with its source: `(you)`, `(project)` or `(A-n)`;
   a check rejects untagged lines, so the AI can't add requirements silently.
   Example: `AC-2 [unit] If you save with an empty name, the page shows "Name is required" and nothing is saved. (you)`

   Length by Triage size: S ≤ ~250 words and 2–5 criteria; M ≤ ~500 and 4–8; L ≤ ~750 and at most 12. A change
   needing more is split.
10. **Who writes it:** `deep-planner` from `prompt-factory.md` (and, later, Agent Workshop / Devil's Advocate outputs).
    *Rec:* yes. Open questions in the Charter block the approval until they're answered.
    Answer, part 1 (2026-12-10): `deep-planner` writes it from `prompt-factory.md` (and, from phase 7, the Agent
    Workshop's pick and the Devil's Advocate's answers). Before the owner sees it, a script (no AI) checks the format:
    IDs, test-level and source tags, required sections, length for the size. On failure the writer gets one retry.
    Part 2 (2026-12-10, owner): **one way of asking, not two.** The approved Charter never contains open questions,
    only assumptions. If the writer finds a real gap (one that would change scope, a criterion, data handling,
    security or a test level), it stops and the question goes to the owner one at a time before the Charter is
    shown. In phase 3 that's a simple terminal step: the runner shows the question, the owner answers, and the
    writer finishes. From phase 7 the Devil's Advocate takes over this job. Smaller gaps become assumptions (`A-n`)
    the owner can override.
11. **Approvals:** keep the Charter approval and the Planitarium approval separate (3 owner touches: Charter, plan, merge), or
    merge them into one approval after the plan?
    *Rec:* separate for M/L changes; for size S, Triage may skip the Charter approval and you approve Charter + plan
    together.
    Answer (2026-12-10, owner): **always separate**, for every change, so the approach is the same everywhere: you
    approve the Charter, then the plan, then the merge. A combined approval mixes two decisions: if the Charter is
    wrong but the plan is fine, one yes/no can't say so. Triage no longer suggests combining.
12. **Approve / reject UX:** `steer show lab-12`, `steer approve lab-12`,
    `steer reject lab-12 "make AC-3 stricter"` → the Charter is rewritten with the note.
    *Rec:* as listed. Each counts as an intervention, with its wait time.
    Answer (2026-12-10, owner, as recommended; from the [Charter research](../research/2026-12-10-charter.md)):
    - `steer show <id>` prints the Charter with a 4-point checklist above the choice: does the summary match what I
      asked? is the scope right? do the criteria say what I expect, errors included? are the assumptions fine?
    - `steer approve <id>` freezes it: status `approved`, time, a hash of the text and the commit. Planning starts.
    - `steer reject <id> "note"`: the note is required. The writer edits only the parts the note is about (no full
      rewrite), keeps the AC IDs, adds a revision-log line and shows "what changed" first.
    - After 2 rejections it stops rewriting and asks the owner questions one at a time (the terminal question step
      from question 10), then writes the Charter again.
    - Every approval and rejection is an intervention with its wait time.
    - The same commands work for the plan in phase 4.

### Branch and files

13. **When the integration branch is created:** at the Initial Prompt, so every artifact is committed on it from the first
    step, or only at planning?
    *Rec:* at the Initial Prompt. Branch `steer/<id>` with a worktree under `~/.steer/wt/<id>`, and the runner commits each
    artifact.
    Answer (2026-12-10, owner, as recommended): at the Initial Prompt. `steer new` creates branch `steer/<id>`
    (e.g. `steer/LAB-12`, the full change id) with its own worktree under `~/.steer/wt/<id>`; the Initial Prompt file
    opens from there, and the runner commits each stage's file on the branch as it's made. The owner's own project
    folder is never touched. A change dropped early has its branch and worktree removed. (Today's `worktree.py` names
    the branch `steer/<number>`; it moves to the full id.)
14. **Reused ids after a lost database** (added in phase 1, 2026-12-08): the counter would restart at 1.
    *Rec:* before taking a number, skip any whose `.steer/<id>/` folder or `steer/<id>` branch already exists.
    Answer (2026-12-10, owner, as recommended): before taking a number, the runner skips any number whose
    `.steer/<id>/` folder (on `main`) or `steer/<id>` branch (local or on GitHub) already exists, and takes the next
    free one.
15. **A brand-new project from scratch** (added 2026-12-08 from [pipeline.md](../pipeline.md); the owner asked for it):
    how does a change start when there's no repo yet?
    *Rec:* a `steer init <name>` step creates the repo with a starter `.steer.yaml`, the CI template and a protected
    `main`. The first Initial Prompt (type feature) then runs as normal.
    Answer (2026-12-10, owner, as recommended, split by phase): phase 3 builds `steer init <name>`. It creates the
    project folder and a private GitHub repo, writes a starter `.steer.yaml`, makes a first commit on `main` and
    registers the project in the store (its own key, e.g. `NEW`). The first change is then a normal `steer new`
    (usually a feature); picking the language and tools counts as a real gap, so it's asked before the Charter is
    shown. The CI template goes to [phase 5](phase-5-gatekeeper.md) (question 9) and protecting `main` to
    [phase 9](phase-9-security.md) (question 9); both are only noted there.
16. **One module per stage?** (asked by the owner in phase 1, 2026-12-08) The draft build steps group several stages
    into one file (`shape.py`, `plan.py`, `build.py`).
    *Rec:* one module per stage with the same shape (reads files, does its job, writes files, reports a result), and
    one shared engine for order, status, parking and call records. Decide before building the first stage; it also
    changes the build steps of phases 4, 5 and 8.
    Answer (2026-12-08, in phase 1): yes, one module per stage on a shared engine, each named after its stage
    (`sage.py`, not `learn.py`).

### Whiteboard additions (2026-12-11)

Raised in the whiteboard session on phases 1–3. Each one changes what the engine records from the first stage, so
it is settled before build step 1.

17. **Backup of `steer.db`:** it is the only copy of SteerMe's memory, with no backup.
    *Rec:* a safe daily copy with SQLite's own backup method (a plain file copy can catch it half-written) into
    `~/.steer/backups`, the last 7 kept, plus one copy in a folder off this PC. Not on GitHub: a database file grows
    git history with every copy, and it holds folder paths and notes.
    Answer (2026-12-11, owner): yes. Daily at the first `steer` command of the day, SQLite's backup method, last 7
    kept in `~/.steer/backups`; one encrypted copy of the database plus the call records (added, never removed) in
    a **Google Drive** folder; a failed backup is an ERROR and notified. SteerMe only writes to a local folder that
    Google Drive for desktop syncs: no Google login or key in SteerMe. Setup at build time: install Google Drive for
    desktop (not on this PC on 2026-12-11) and set the folder with `steer config`; until then the off-PC copy is
    skipped with a warning.
18. **The `$` column on calls:** only Claude reports a dollar figure, so `cost_usd` is mostly empty, and on a
    subscription it isn't money spent.
    *Rec:* drop it. Tokens are the record; money is worked out later from a dated price history
    ([phase 6](phase-6-progress-page.md), question 6). Reopens phase 1, question 3.
    Answer (2026-12-11, owner): drop `cost_usd`; cost is worked out when needed from the price history, which is
    fetched daily (all providers, SCD type 2, a format change stops the import and tells the owner). The fetch is
    built in phase 6 (owner, same day): models.dev's history lets a backfill rebuild every missed day; what can't wait
    (lab, provider, tokens on every call) is built here.
19. **Who served each call** (owner, 2026-12-11): the same model can come from Anthropic, OpenRouter, OpenCode and
    others. If quality drops after a switch, the data should show the switch. Today `calls` holds the tool and the
    model name only.
    *Rec:* from the first stage each call also records the model maker (vendor), who served it (Anthropic's API,
    OpenAI, OpenCode Go, RouteMe), the route (direct or through RouteMe) and a fingerprint of the persona file, so a
    configuration change shows in the data. What isn't recorded now can't be recovered later. RouteMe's own
    upstream per call: [phase 6](phase-6-progress-page.md), question 8.
    Answer (2026-12-11, owner): each call records the **lab** (model maker), the **provider** (who really served it;
    for RouteMe the upstream behind it) and a **fingerprint of the persona file**. No route field. Note: one call
    through OpenCode makes many requests to RouteMe, and RouteMe may serve them from different upstreams
    (shuffle, fallback), so a RouteMe call can have more than one provider.
20. **The full record of a call** (owner, 2026-12-11): "one call" is one start of an AI tool for one job. Inside it
    the agent works in several turns (reads files, runs tools, thinks, answers); the `calls` row holds the totals and
    the prompt's fingerprint. To trace back what happened, the prompt alone isn't enough. The adapters already
    receive the whole step-by-step stream and keep only the usage. The usual standard (OpenTelemetry) keeps content
    off by default and opt-in, because it can hold sensitive data.
    *Rec:* keep each call's full transcript (the prompt, each step and tool result, the answer; thinking only as far
    as the tool shows it), compressed, checked for secrets before saving, encrypted with a key Windows holds, kept 90
    days; the `calls` row points to it. Reopens phase 1, question 3 ("no prompt text").
    Answer, part 1 (2026-12-11, owner): yes, kept **forever**, compressed, no retention period. Still open: the
    format and the encryption.
    Answer, part 2 (2026-12-11, owner): the stream exactly as the tool sent it (no conversion; a common view across
    tools is built when reading), one gzip file per call outside `steer.db` (e.g.
    `~/.steer/records/LAB-12/<call id>.jsonl.gz`), the `calls` row holds its path and checksum. Secrets are never
    just deleted (owner): each one is replaced by a marker that says a secret was there, what kind, and a short
    keyed fingerprint (the same secret gets the same fingerprint everywhere, but it can't be read back or guessed),
    e.g. `[SECRET masked: github-token #3f9a1c2e]`. Each finding is also recorded (call, kind, fingerprint, time),
    logged as a warning and notified to the owner. What a leak should trigger (stop the change, rotate the key …):
    later. The marker can't be turned back into the secret, on purpose (owner, same day): to learn which secret it
    was, `steer secret check` takes a suspected key, computes its fingerprint, says where it was seen, and stores
    nothing; a short how-to in the docs explains it.
    Answer, part 3 (2026-12-11, owner): only what leaves the PC is encrypted. On the PC `steer.db`, the records and
    the local daily copies stay unencrypted (the records compressed); the off-PC backup (database copy plus records)
    is encrypted with a standard method before it's copied, the key kept by Windows (Credential Manager) and a
    recovery key in the owner's password manager. `steer.db` itself is not encrypted (it holds no prompt text and no
    secrets; encrypting SQLite needs a special build). To check when building: BitLocker is on for this PC.
21. **Lining phase 2 up with question 19** (2026-12-11): a persona's `provider` field means the tool (claude, codex,
    opencode), and `vendor` means the model maker. The `calls` and `sessions` tables copy `provider` as the tool.
    *Rec:* rename `provider` to `tool` and `vendor` to `lab` in the persona files, the code and the store (one
    migration), so "provider" means only who served the call. The provider comes from the tool and the model
    (Claude → Anthropic, Codex → OpenAI, `opencode-go/…` → OpenCode Go, `routeme-…` → RouteMe's upstream). The
    fingerprint is of the persona file that actually ran (the backup's own after a switch).
    Answer, part 1 (2026-12-11, owner): yes, `provider` becomes `tool`. A tool is a program SteerMe starts through
    its own adapter (the Claude, Codex, OpenCode and Antigravity CLIs; a new CLI later is a new tool). RouteMe is a
    provider, not a tool. The provider is read from the model name's prefix (OpenCode's `provider/model`, e.g.
    `opencode-go/…` vs `routeme-opencode/…` for the same model), and for RouteMe from the upstream it reports.
    Answer, part 2 (2026-12-11, owner): yes, `vendor` becomes `lab` in the persona files and the code; the reviewer
    rule reads "the reviewer's lab differs from the builder's".
    Answer, part 3 (2026-12-11, owner): the fingerprint is of the persona that actually ran (the backup's own after a
    switch) and covers only its settings (tool, model, effort, role, lab, backup), not the raw file text, so a comment
    or spacing edit doesn't count as a change.
22. **A log and notifications** (owner, 2026-12-11): many places should tell the owner something (a change stops for
    them, a secret was masked, the price format changed, a backup failed). Nothing is planned for it yet.
    *Rec:* in this phase, one log for all of SteerMe with levels (INFO, WARN, ERROR): a file in `~/.steer/logs/`,
    one line per entry, rotated, never holding secrets; `steer log` shows it. *How* the owner is told (terminal,
    a Windows notification, the progress page, the phone) and what each event should trigger, including a secret
    leak: [phase 6](phase-6-progress-page.md), question 9.
    Answer (2026-12-11, owner): yes, the log in this phase, how the owner is told in phase 6.
23. **How a change moves forward** (whiteboard, 2026-12-11).
    Answer (owner, as recommended): by itself until it needs the owner (a question, the Charter approval, or an
    error that parks it). It then waits, saved in the store; `steer run <id>` resumes it from where it stopped, even
    after a restart; `steer status` shows what waits. Each stop opens an intervention. A `--one-stage` option for
    stepping through by hand may be added cheaply.
24. **The Charter writer has a question and the owner is away** (whiteboard, 2026-12-11).
    Answer (owner, as recommended): the question is asked in the terminal straight away; if the owner isn't there
    (no answer within a set time, or the window is closed), the question is saved, the change stops with a WARN in
    the log, and `steer status` shows it. `steer run <id>` asks it again; the owner answers and the writer finishes.
    Same mechanism as question 23; the wait counts as an intervention.
25. **Which feature and bug for the lab run** (whiteboard, 2026-12-11).
    Answer (owner, as recommended): picked together just before build step 14 (the lab run); the agent suggests 2–3 candidates
    of each type from `agent-delivery-lab` (a feature for an S or M Charter, a bug that can be reproduced).
26. **Phase 3 ends with an approved Charter and no code** (whiteboard, 2026-12-11).
    Answer (owner): yes; code comes in phase 4 (Forge) and reaches a PR in phase 5. The optional layers (Agent
    Workshop, Devil's Advocate, Planitarium council, Spike) stay in phase 7 on purpose: Triage only records them here.
27. **The agent's own setup** (owner, 2026-12-11; reopens phase 2, question 11 "keep the full setup"): with the full
    personal setup, agents' behaviour depends on whatever is installed that day. The owner's hypothesis: SteerMe
    defines what each agent uses; agents leave their own tools at home. Six-lane research:
    [agent setup](../research/2026-12-11-agent-setup.md). All six lanes recommend a SteerMe-defined base, the
    project's own instruction file kept, an explicit named allow-list per persona or stage, and a record of what
    actually loaded on every call; `--setting-sources` rather than `--bare` (bare drops the subscription login).
    OpenCode and Antigravity isolation is untested.
    Answer (2026-12-11, owner): a fully clean agent on every call; for each stage + persona combination SteerMe
    defines what it gets: prompt, permissions, the project's own short instruction file (kept), and named extras
    that start as an empty list. Items are added during real use, one at a time, each after a small replay shows it
    helps, and pinned. Clean mode that keeps the subscription login (not `--bare`). The full setup survives only as a
    "personal" persona for replay comparisons. Every call records what loaded. See DECISIONS, "Agent setup".

## Build steps (approved 2026-12-10; steps 1–4 added and all 14 approved 2026-12-11)

Tests first in each step (fake agents, real git repo from `tests/conftest.py`); `uv run pytest` and
`uv run ruff check .` stay green after each.

1. **Store and personas line-up** (questions 18, 19, 21; `store.py` migration 3, `personas.py`, `personas/*.yaml`,
   adapters): drop `cost_usd`; `provider` becomes `tool` and `vendor` becomes `lab` in the persona files, the code
   and the store; each call records `lab`, `provider` (read from the model name's prefix: Claude → Anthropic, Codex
   → OpenAI, `opencode-go/…` → OpenCode Go, `routeme-…` → RouteMe until phase 6 reads its upstream) and the persona
   fingerprint (the settings of the persona that ran). Tests: the migration keeps old rows, the reviewer rule works
   on `lab`, a comment edit leaves the fingerprint unchanged, a backup switch records the backup's fingerprint.
   Clean agents (question 27): each adapter starts its tool without the owner's personal setup (Claude
   `--setting-sources project,local --strict-mcp-config --disable-slash-commands`, Codex `--ignore-user-config`;
   OpenCode and Antigravity after a hands-on isolation test), keeps the project's instruction file, and adds the
   named extras of the stage + persona combination (an empty list at first). Each call records what actually loaded
   (tool version, tools, MCP servers, plugins, skills, instruction files) as a fingerprint, and fails if something
   unexpected loads. A `personal` persona keeps the full setup, for replay comparisons only. Tests: a clean call
   loads none of a planted user skill, hook or MCP server; the project file is still read; the loaded-setup
   fingerprint changes when an extra is added.
2. **One log** (question 22; `log.py`, `steer log`): INFO / WARN / ERROR, one line per entry in `~/.steer/logs/`,
   rotated; secrets never written. Tests: levels, rotation, a planted secret never reaches the file.
3. **Full call records and secret masking** (question 20; `records.py`, `secrets.py`, `steer secret check`): the
   adapters keep the tool's own stream; secrets are replaced by a one-way marker with a keyed fingerprint (the key
   kept by Windows), each finding is a row and a WARN; the record is saved as one gzip file per call under
   `~/.steer/records/<id>/`, the `calls` row holds its path and checksum. `steer secret check` says where a
   suspected key was seen and stores nothing; a short how-to in the docs. Tests: planted secrets of each kind are
   masked, the same key gives the same fingerprint, a damaged file fails its checksum.
4. **Daily backup** (question 17; `backup.py`): at the first `steer` command of the day, SQLite's backup method into
   `~/.steer/backups` (7 kept); one encrypted copy of the database plus the records into the configured Google
   Drive folder (key in Windows, recovery key with the owner). No folder set yet: the local copies run and a WARN
   says the off-PC copy was skipped; a failure is an ERROR. Tests: a copy taken during a write is whole, the 8th
   copy removes the oldest, the encrypted copy opens with the key and the recovery key.
5. **Shared stage engine** (`src/steerme/engine.py`): one shape for every stage: read files from `.steer/<id>/`,
   do the job, write files, commit them on `steer/<id>`, report a result. It moves the change's stage and status in
   the store, records each agent call in `calls` (persona, tokens, prompt hash, prompt/template version), and parks
   the change on an error. Tests: stage order, a stage failing parks the change, a re-run picks up where it stopped.
   Own table-driven engine, no framework (DECISIONS, 2026-12-11): a written table of allowed stage and status
   moves (a test per move), saved before the next step, a check at stage start that git and the store agree, one
   entry point. Extra tests from the [engine research](../research/2026-12-10-engine.md): crash mid-stage, approval
   after the process exited, a stage added while a change is paused.
   Caps (DECISIONS, 2026-12-11): the engine enforces rounds, review rounds, minutes and a token cap per task;
   `Caps.usd` is replaced by a token field (config, `.steer.yaml` template); a call with no token figure counts as
   "unknown", never 0. Tests: each cap hit parks the task with its reason; an "unknown" call doesn't lift the
   other caps. The token number is provisional; the lab run (step 14) records real totals to set it.
   Stopped calls (added 2026-12-11, owner, moved here from phase 4): when a Claude call is stopped or times out, the
   adapter reads the session id and the tokens from the events it did send, because the final event never comes. Input
   and cache tokens are right that way; output tokens come out too low, so the call is marked "incomplete". Tests: a
   Claude stream cut off before its end keeps its session id and tokens, the call counts towards the token cap, and the
   session can be resumed.
   Permissions (DECISIONS, 2026-12-11): the stage table holds each stage's needed level; Initial Prompt, Triage,
   Prompt Factory and Charter are `read-only`, and the runner commits their files. Test: a read-only stage never
   gets a higher level, whatever the persona's role.
   Moving forward (question 23): a change runs by itself until it needs the owner; `steer run <id>` resumes it from
   where it stopped, `steer status` shows what waits. Test: a run stopped at each kind of stop resumes correctly.
6. **Change ids and the branch** (`store.py`, `worktree.py`): before taking a number, skip any whose `.steer/<id>/`
   folder or `steer/<id>` branch (local or GitHub) exists (question 14). The worktree moves to the full id:
   branch `steer/<id>`, folder `~/.steer/wt/<id>`, created at `steer new` (question 13). `steer drop <id>` removes an
   early change's branch and worktree.
7. **Initial Prompt** (`initial_prompt.py`, `templates/initial-prompt/{feature,bug,design-gap,maintenance,not-sure}.md`):
   `steer new [--type …] "<title>"` creates the id, branch and worktree, writes the type's template and opens the
   editor. On save, a check (no AI) makes sure the required fields are filled; empty fields are dropped before any
   agent sees them (question 2).
8. **Triage** (`triage.py`, `prompts/triage.md`, `triage_rules.yaml`): the rules floor first (sensitive words and
   paths, "not sure yet", unaddressed high-risk topics), then the `fast-cheap` model, which can only raise values.
   Writes `triage.json` with every field from question 4 and records which steps would run (phase 7 builds them).
   `steer triage <id> --set …` lets the owner switch steps or raise risk; lowering a rule value needs a reason, which
   is logged (question 5).
9. **Knowledge-base recall** (`recall.py`): calls the ai-memory command line once per change, lets the `fast-cheap`
   model keep at most 3 of the top ~10 hits, logs the search in the metrics (question 7).
10. **Prompt Factory** (`prompt_factory.py`, `prompts/prompt-factory.md`, versioned): builds `prompt-factory.md` as in
   question 6: the owner's words untouched, AI-made parts marked, a project map of pointers, candidate files, notes,
   past changes, the commit and template version. The fast path (clear + S + low risk) makes no model call. Then the
   AI-free path check, which may raise risk or size. Automatic checks (question 8): owner text unchanged, every
   AI-made line marked, every cited path exists, within 4k/6k tokens.
11. **Charter** (`charter.py`, `prompts/charter.md`, `charter_check.py`): `deep-planner` writes `charter.md` from
   `prompt-factory.md` (question 9 format). If it reports a real gap, the runner asks the owner in the terminal, one
   question at a time, and the writer finishes (question 10). If the owner isn't there, the question is saved, the
   change stops with a WARN and `steer run <id>` asks it again (question 24). The format check (IDs, test-level and source tags,
   sections, length for the size) runs before the owner sees it; one retry on failure.
12. **Approve / reject** (`cli.py`): `steer show <id>` (Charter + the 4-point checklist), `steer approve <id>`
   (freeze: status, time, hash, commit), `steer reject <id> "note"` (targeted edit, AC IDs kept, revision-log line,
   "what changed" first; one-at-a-time questions after 2 rejections). Each is an intervention with its wait time
   (question 12). Written so phase 4 can reuse them for the plan.
13. **New project** (`steer init <name>`): folder, private GitHub repo, starter `.steer.yaml`, first commit on `main`,
   project registered in the store (question 15). No CI template and no branch protection here (phases 5 and 9).
14. **Lab run** on `agent-delivery-lab`: one feature and one bug from `steer new` to an approved Charter, with at
    least one rejection round; plus a `steer init` dry run on a throwaway repo. Also checks: every call has lab,
    provider and fingerprint, each call has a readable record, one backup ran. Feature and bug picked together just
    before (question 25). Results go in the Log.

## Done when

- Two lab changes reach Planitarium-ready with `initial-prompt.md`, `triage.json`, `prompt-factory.md` and `charter.md` committed on
  `steer/<id>`.
- Approvals and rejections are recorded as interventions with wait time.

## Out of scope

Agent Workshop and Devil's Advocate (phase 7, recorded by Triage only); the Spike node (phase 7); Planitarium
(phase 4).

## Log

- 2026-12-08: drafted.
- 2026-12-09: discussing. Renamed to stage names everywhere (owner); question 1 answered.
- 2026-12-09: four research lanes (Codex, DeepSeek, Hy4-Flash, Gemini Neon) on types, fields, prompt structure and
  prompt improvement; summary in `docs/research/2026-12-09-initial-prompt.md`. Next: question 2.
- 2026-12-10: owner kept "not sure yet" and asked for the spike as a separate node; written into phase 7
  (questions 10–17). Question 2 (types: add maintenance?) still open.
- 2026-12-10: owner added the maintenance type (five types). Next: the fields per type.
- 2026-12-10: question 2 answered (fields, with an optional "your idea for a fix").
- 2026-12-10: question 3 answered (no GitHub-issue start for now).
- 2026-12-10: **session stopped here.** Done: questions 1–3, the stage-name rename, the four-lane research
  (`docs/research/2026-12-09-initial-prompt.md`), five types, the Spike node written into phase 7. Next: question 4
  (Triage output; the updated recommendation is under it), then 5–15, then refine the build steps. Branch
  `phase/3-initial-prompt-to-charter`, nothing committed; the phase 2 doc changes ride along in it.
- 2026-12-10: owner asked for fixed Triage definitions and a two-lane research (Gemini Neon, DeepSeek), run
  with the new `research-lanes` skill; summary in `docs/research/2026-12-10-triage.md`. Next: questions 4 and 5
  together, from the options there.
- 2026-12-10: questions 4 and 5 answered together (options 2 + 3 of the Triage research combined). Next: question 6.
- 2026-12-10: two-lane research on the Prompt Factory (`docs/research/2026-12-10-prompt-factory.md`).
  Next: question 6 with the research's findings, then 7 and 8.
- 2026-12-10: questions 6–8 answered from the Prompt Factory research. Next: question 9 (Charter format).
- 2026-12-10: two-lane research on the Charter (`docs/research/2026-12-10-charter.md`). Next: question 9 from its options.
- 2026-12-10: question 9 answered (Charter format, options 2 + 3 combined). Next: question 10.
- 2026-12-10: question 10 answered (deep-planner writes; one way of asking, so no open questions in the Charter; question 9's section 4 removed). Next: question 11.
- 2026-12-10: question 11 answered (approvals always separate; the Triage "combine" field and table line removed). Next: question 12.
- 2026-12-10: **session stopped here.** Done this session: questions 4–11, three two-lane research rounds
  (`docs/research/2026-12-10-triage.md`, `-prompt-factory.md`, `-charter.md`, lane files next to them), the new
  `research-lanes` skill (`~/.claude/skills/research-lanes/`; the Gemini lane may now run commands so it opens
  pages). Next: question 12 (approve / reject flow). The recommendation shown to the owner, not yet answered: `steer
  show` shows the Charter with a 4-point checklist (summary matches? scope right? criteria describe what I expect,
  errors included? assumptions fine?); `steer approve` freezes it (status, time, hash, commit) and planning starts;
  `steer reject <id> "note"` needs a note, the writer edits only the affected parts, keeps AC IDs, adds a
  revision-log line and shows what changed first; after 2 rejections it switches to one-at-a-time questions; each
  approval or rejection is an intervention with its wait time; the same commands work for the plan in phase 4. Then
  questions 13–15, then refine the build steps (they need updating for the decisions above: maintenance template,
  the terminal question step, format checks, no combined approval). Branch `phase/3-initial-prompt-to-charter`,
  nothing committed; the phase 2 doc changes ride along in it.
- 2026-12-10: question 12 answered (approve / reject flow, as recommended). Next: question 13.
- 2026-12-10: question 13 answered (branch and worktree at `steer new`). Next: question 14.
- 2026-12-10: question 14 answered (skip numbers already used in folders or branches). Next: question 15.
- 2026-12-10: question 15 answered (`steer init` in phase 3; CI template to phase 5, protected `main` to phase 9). All questions answered. Next: refine the build steps.
- 2026-12-10: build steps refined from questions 1–16 (10 steps). Waiting for the owner's OK; then status → ready.
- 2026-12-10: owner approved the build steps; status → ready. Next: build step 1 (shared stage engine), tests first.
- 2026-12-10: **session stopped here.** Done this session: questions 12–15, the CI-template and protected-`main` questions added to phases 5 and 9, build steps refined and approved (status ready). Next: build step 1 (shared stage engine), tests first. Branch `phase/3-initial-prompt-to-charter`, nothing committed; the phase 2 doc changes ride along in it.
- 2026-12-10: before build step 1, the owner asked for a review of Muse's outside analysis and two-lane research
  on the engine (own vs LangGraph) and the design gaps: `docs/research/2026-12-10-muse-review.md`,
  `-engine.md`, `-design-gaps.md`. Both engine lanes recommend our own table-driven engine (Muse: LangGraph).
  Build step 1 waits for the owner's engine decision and for which design-gap items go into it.
- 2026-12-11: owner chose our own engine (DECISIONS); build step 1 updated. Next: which design-gap items go into
  build step 1, one at a time.
- 2026-12-11: environment allowlist: stays in phase 9 (question 5). Next: caps and cost in the engine.
- 2026-12-11: caps: rounds, minutes and a token cap, no dollar cap (DECISIONS, RULES.md #5); build step 1
  updated. Next: the remaining design-gap items (capability per stage; agents without GitHub credentials; full
  agent setup; push and branch protection now).
- 2026-12-11: permission level per stage in the engine's stage table (phase 3 stages read-only); build step 1
  updated. Next: agents without GitHub credentials.
- 2026-12-11: agents without GitHub credentials: moved to phase 4 question 20 and phase 9 question 6 (no phase 3
  agent pushes). Next: the full agent setup, then push and branch protection now.
- 2026-12-11: full agent setup kept; noted in phase 6 (setup-token chart) and phase 9 question 5. Next: push and
  branch protection on the test repos now.
- 2026-12-11: turned on: push protection + secret scanning on `steerme-core`, `main` protection on
  `agent-delivery-lab` (phase 9 question 1). All design-gap items settled. Next: build step 1 (own stage engine),
  tests first.
- 2026-12-11: whiteboard session on phases 1–3 (owner): one page per phase on the project whiteboard; questions
  17–20 added (database backup, the `$` column, who served each call, the full record of a call). Still open there:
  the four points on the Phase 3 page. Price history and RouteMe's upstream went to phase 6 (questions 6 and 8).
- 2026-12-11: questions 18 and 19 answered, 20 in part (owner); recorded in DECISIONS.
- 2026-12-11: question 21 answered (owner): `provider` → `tool`, `vendor` → `lab`, fingerprint of the settings of
  the persona that ran.
- 2026-12-11: question 20 part 2 answered (format, secret markers); question 22 added (log and notifications).
- 2026-12-11: question 20 answered in full (format, secret markers, encryption of what leaves the PC only).
- 2026-12-11: build steps 1–4 added from the whiteboard (store line-up, log, call records, backup); old steps
  renumbered 5–14. Approved by the owner the same day. The whiteboard session continues with the owner's phase 2
  questions.
- 2026-12-11: question 27 added (the agent's own setup), six-lane research done; waiting for the owner.
- 2026-12-11: question 27 answered (owner): clean agents, per stage + persona extras starting empty; build step 1
  extended to match.
- 2026-12-11: **whiteboard session paused** by the owner, to continue in a new session. Settled today: all open
  points of phases 1–3 (questions 17–27, phase 6 questions 6, 8, 9), the 14 build steps (approved), clean agents
  (question 27). Next session: (1) the owner's further questions on phase 2; (2) then the dated "whiteboard held"
  line here; (3) then build step 1. Board: one page per phase (Phase 2 page has the persona internals and tool
  rules). Research: `docs/research/2026-12-11-agent-setup.md`. Nothing committed yet: all of today's doc changes
  are in the working tree of `phase/3-initial-prompt-to-charter`.
- 2026-12-11: the owner added one fix to build step 5: a stopped or timed-out Claude call keeps its session id and
  tokens (found in the [watchdog research](../research/2026-12-11-watchdog.md)). The resume point above is unchanged.
- 2026-12-11: all doc changes and research of the day committed on `phase/3-initial-prompt-to-charter`, not pushed. The
  orchestrator and Advisor topic is closed (DECISIONS, "Target pipeline"). Next session starts with the owner's phase 2
  questions, then the "whiteboard held" line, then build step 1.
