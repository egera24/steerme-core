# Phase 3: Initial Prompt → Charter

**Status:** done · **Depends on:** 1, 2 · **Stages:** Initial Prompt · Prompt Factory (with triage) · Charter (you approve)

## Goal

`steer new` starts a change locally. It runs the Initial Prompt form per type, then the Prompt Factory
(triage and one unified prompt; question 33), and the Charter (the spec) with acceptance criteria that each name their test level. The owner
approves or rejects the Charter from the terminal. All artifacts live in `.steer/<change-id>/` on the change's integration branch.

## Already decided

- ~~Initial Prompt types: feature / bug / design gap / not sure yet.~~ Changed 2026-12-10 (owner, after the
  research): feature / bug / design gap / **maintenance** / not sure yet. Fields are processed into one unified,
  optimizable prompt.
- ~~Triage~~ The Prompt Factory decides which optional layers run (phase 7 builds them; here they're only recorded). Triage
  has been part of it since 2026-12-13 (question 33).
- Each Charter acceptance criterion names its test level.
- Artifacts live in `.steer/<id>/` in the project repo, committed with the change.
- Stage names everywhere (2026-12-09, owner): docs use the stage names, and each stage's files carry its id:
  `initial-prompt.md`, ~~`triage.json`,~~ `prompt-factory.md`, `charter.md` in `.steer/<id>/`; prompts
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

### Stage: Triage (since 2026-12-13 part of the Prompt Factory, question 33)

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
   Changed 2026-12-13 (owner, question 33): no rules floor and no path check; the AI judges, based on the definitions above.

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
    Checked 2026-12-12: Windows reports it **off** for C:.
    Answer (2026-12-13, owner): BitLocker stays **off**; no encryption on this PC. The records and the local copies are
    readable to whoever holds the disk. Only the off-PC copy is encrypted. Don't raise it again unless the owner does.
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
28. **What counts as "large material"?** (owner, 2026-12-12) Decided: large material goes to an agent as a file, for
    every model, while the task, the rules and the acceptance criteria stay in the prompt. Measured: the code and tests
    of phases 0, 1 and 2 were about 46,000, 42,000 and 109,000 characters of diff, so about 500 changed lines already pass
    the 30,000 characters our Gemini adapter accepts. An 80,000-character file was read to the end (one test).
    *Rec:* decide by kind, not by size, so the same thing always travels the same way. **Always a file:** code changes
    (diffs), test and check output, source files, research reports. **Always in the prompt:** the task, the rules, the
    acceptance criteria, the owner's own words. A safety limit on top, the same for every tool: a prompt over 30,000 characters is refused
    before the call, with the size of each part. The reviewer lists which files of the change it checked.
    Answer (2026-12-12, owner): the recommendation, **for now**; the owner isn't sure yet. Look at it again after the
    phase 4 lab run, the first with real code changes to review.
29. **One persona per stage?** (owner, 2026-12-12) Triage and Prompt Factory share `fast-cheap`; the Charter and five
    other stages share `deep-planner`. The owner wants each block to call its own persona, so the system is more flexible.
    *Rec:* yes. The code already allows it. A separate persona on the same model is not an independent opinion; that
    matters only for builder and reviewer, where the rule compares models. The cost: about 12 files to update when a
    model changes. Share the backups; make each persona when its stage is built.
    Answer (2026-12-12, owner): yes, as recommended. Named after the stage: `triage`, `prompt-factory` and `charter` in
    this phase (build steps 8, 10 and 11), the others with their stages. `fast-cheap` and `deep-planner` go when no
    stage uses them any more. Which model each one runs is a separate question; Triage's is question 30.
30. **Which model does Triage?** (owner, 2026-12-12) The owner doubts that Haiku fits: Triage judges and assumes, it doesn't
    just carry something out.
    *Rec:* Sonnet 5.5, backup DeepSeek V4.1 Flash. It is one short call per change, so the saving with Haiku is small, and
    a gap it misses can cost a wrong Charter and a rejection round. No test of ours shows that Sonnet is better here.
    Answer (2026-12-12, owner): Sonnet, as recommended. Compare it with Haiku on 15–30 past changes once they exist. It
    replaces "the `fast-cheap` model" in question 5 and build step 8.
31. **Who finds the gaps, and who asks the owner?** (2026-12-12) Today three blocks do it: Triage lists missing information,
    the Prompt Factory writes open questions, the Charter writer finds gaps again.
    *Rec:* one job each. Triage finds the gaps (at most 3) and never asks; the Prompt Factory passes the list on and adds no
    questions of its own (changes question 6); only the Charter writer asks, one at a time, before the Charter is shown;
    from phase 7 the Devil's Advocate asks instead. The Charter writer may still ask about a serious gap it meets while
    writing. Downside: what Triage misses, only the Charter writer can still catch.
    Updated rec (2026-12-13, after question 33): the Prompt Factory lists the gaps the project doesn't answer, and the Charter
    writer settles each one: answered from the project, asked, or written down as an assumption. A script checks that none
    is forgotten.
    Answer (2026-12-13, owner): yes.
    - The Prompt Factory lists only gaps whose answer would change the result, the most important first. No fixed maximum
      (replaces "at most 3" in question 4). It asks nothing.
    - The Charter writer settles each gap: answered from the project, asked (one question at a time), or, for small things,
      an assumption the owner sees and can reject. It may add gaps it finds itself. From phase 7 the Devil's Advocate asks.
    - A script checks that every listed gap is settled before the owner sees the Charter.
    - If an answer changes the whole idea, the Prompt Factory runs again with that answer.
32. **Still to settle, one at a time** (2026-12-12, from the owner's 15 questions; the recommendations are the agent's):
    1. *"Not sure yet" until phase 7:* the Agent Workshop and the Devil's Advocate don't exist yet. *Rec:* hide the type until
       then. Phase 7's cap of 15 questions also conflicts with Triage's 3 and 5.
       Answer (2026-12-13, owner): not hidden; the type is there from the start. Until phase 7 the Charter writer's
       questions shape it (decided 2026-12-10). How many questions: no fixed maximum (question 31).
    2. *The look of the Initial Prompt forms:* the fields are decided, the owner hasn't seen the forms. *Rec:* show all five
       before build step 7.
       Answer (2026-12-13, owner): all five seen and approved, see [the forms](#initial-prompt-forms-approved-2026-12-13).
    3. *Overriding Triage:* its summary is shown only with the Charter, after the optional steps would have run. *Rec:* show
       it right after Triage without stopping; an override restarts from there.
       Answer (2026-12-13, owner): yes, shown straight after the Prompt Factory, and the change goes on without waiting. The
       same summary is at the top of the Charter. Three ways to correct it: a wrong value is set by the owner, and the Charter
       is written again; a wrong understanding gets one sentence, and the Prompt Factory looks again with it; a wrong request
       is fixed in the form, and the change starts again from there. A value the owner set always wins, also when the Prompt
       Factory runs again. The exact command is settled when it is built. If the lab run shows many corrections, a stop can be
       added.
    4. *Triage rules:* the sensitive words and paths and what counts as an "area" aren't listed. *Rec:* one shared list, plus
       each project's own paths in `.steer.yaml`; looks-only changes count as low risk.
       Dropped 2026-12-13: no fixed rules (question 33). Sensitive topics are part of the definitions the AI gets.
    5. *`triage.json` when Triage runs again:* it would be overwritten. *Rec:* one current file with a short history inside.
       Answer (2026-12-13, owner, with point 3): yes; the history shows later how often the AI was wrong.
    6. *Splitting a brand-new product:* nothing cuts it into several changes. *Rec:* the first change is the smallest working
       version. The project's goal and tools belong in its own instruction file, not in every form.
       Answer (2026-12-13, owner): moved to its own phase, [phase 10](phase-10-product.md). Until then question 15 stands.
    7. *Prompt Factory numbers* (10 files, 3 notes, 2 past changes, 4k / 6k tokens): judgement, not proven. *Rec:* a settings
       file; the limit covers only the added context, never the owner's words; no past changes at first.
       Answer (2026-12-13, owner): no fixed numbers; only what the Prompt Factory has read and can give a reason for. No past
       changes at first (question 33).
    8. *Fast path and path check:* without a model call nobody picks files, so there is little to check. (Dropped 2026-12-13, question 33: both are gone.)
       *Rec:* a script picks
       them by name; if the risk goes up, the full version runs.
    9. *What the Prompt Factory adds:* *Rec:* the project's exact test commands. Open: how screenshots reach the agents.
       Answer (2026-12-13, owner): the test commands go in. A screenshot is saved next to the form and named in the prompt;
       test each tool with pictures in build step 10.
    10. *Charter lengths* (question 9): from one research lane. *Rec:* no minimum number of criteria, a warning above the
        range, 12 stays the limit.
        Answer (2026-12-13, owner): no fixed length at all (replaces the lengths by size in question 9). Every criterion is
        something the owner would really check, and nothing is said twice. More than about 12 criteria is only a reason for
        the writer to consider a split; criteria that belong together stay together.
        **Splitting:** SteerMe suggests it with the parts and their order, the owner says yes or no. No: one Charter for
        everything. Yes: this change keeps part 1, and its Charter names the rest as out of scope with the new id. Part 2
        becomes its own change, with a form filled in from the owner's words, which the owner can check and change. It waits
        until the owner starts it and then goes through all the blocks. Each part is useful on its own, and nothing from the
        request gets lost. This is not the Decomposer's split into task groups (phase 4), which stays inside one change.
    11. *Changing the Charter by hand, and "I asked for the wrong thing":* neither is defined. *Rec:* change it only with `steer
        reject`, and stop if an approved file was changed; for a wrong request, edit the Initial Prompt and start again from
        ~~Triage~~ there (the second part was answered on 2026-12-13, point 3).
        Answer (2026-12-13, owner): the Charter changes only through `steer reject` with a note, never by hand; exact words in
        the note are used as they are. An approved Charter can still be rejected while planning hasn't started; it becomes a
        draft again. After that, phase 4 decides (its L3, amending the Charter). Any other change to the file, before or
        after the approval, stops the change and the owner is told.
    12. *Cheaper persona suggestions from Triage* (DECISIONS): `triage.json` has no field for them. *Rec:* drop the idea.
        Dropped 2026-12-13: not part of the approved Prompt Factory design (question 33).
    13. *Skipping the form* (added 2026-12-13): pipeline.md lets the owner give only a short description; question 2 requires
        about two fields. *Rec:* keep the required fields.
        Answer (2026-12-13, owner): yes, always, also for a tiny change. The form can't be skipped.
    14. *Which project `steer new` means* (added 2026-12-13): the command has no project in it. *Rec:* the folder the owner
        is in, or a project key typed with the command.
        Answer (2026-12-13, owner): both. A typed key wins over the folder. If SteerMe can't tell, it creates nothing and
        shows the list of projects. It always confirms the project (`LAB-12 created in agent-delivery-lab`).
    15. *Secrets in the form* (added 2026-12-13): the form is committed to git and nothing checks it for pasted keys.
        *Rec:* check on save, with `secrets.py`, before the commit.
        Answer (2026-12-13, owner): yes, stop and ask; never hide it automatically, because the owner's words aren't changed.
        SteerMe names the line and the kind, never the value; nothing is committed or sent to an agent, and the text is
        kept. The owner removes it, or says it's a false alarm, which is logged without the text. The title is checked
        before the change is created. Not caught: unusual passwords in a sentence, and text in pictures.
    All 15 points are answered (2026-12-13).

33. **Triage becomes part of the Prompt Factory** (2026-12-13, owner, while going through the blocks).
    Reasons: the Triage we planned judged size, risk and gaps without seeing the code; once it looks at the code, it does the
    same search as the Prompt Factory. SteerMe has no queue of requests to sort, and nothing happens between the two blocks.
    The [Triage research](../research/2026-12-10-triage.md) covers what to judge and how the values are defined. Its brief
    took a quick Triage without code as given, so "with code" and "one step or two" were never compared, and a short search on
    2026-12-13 found no direct test. The lab run has to show whether the judgements match what each change turned out to be.
    Answer (2026-12-13, owner):
    - One block, called **Prompt Factory**. It **also does the triage**: type, clarity, size, risk, gaps and which optional
      steps run. The docs say so wherever the block is described.
    - It looks at the code before it judges, in the same AI call that finds the files.
    - **No fixed rules for risk or size.** The AI estimates both, based on predefined rules: the definitions in question 4 are
      part of its prompt. This drops from questions 4 and 5: the rules floor, the sensitive-word script, the path check after
      the Prompt Factory, and the reason needed to lower a value.
    - **The AI does the analysis alone** (same day). It searches the project and opens the files it needs; it doesn't read the
      whole codebase. The agent had proposed a script that first lists which file uses which. A trial mapped SteerMe's own
      44 code files in 0.2 seconds, but such a list shows what is affected, not what will change; it needs support for each
      language and misses links that exist only as text. Look at it again only if the lab run shows high token use or missed
      dependencies.

    Proposed by the agent, **approved by the owner the same day:**
    - What goes into `prompt-factory.md`: the owner's words, which count if anything disagrees; a short summary marked as
      AI-made; the judgement; the gaps; the file list; useful knowledge-base notes with their date; how to run the project's
      tests. Left out: the project overview (the research found overviews "not helpful"), past changes at first, and the
      content of code files. No fixed numbers: only what the Prompt Factory has read and can give a reason for. Long
      material goes along as a file (question 28). A screenshot is saved next to the form and named in the prompt; whether
      all four tools can open pictures has to be tested while building.
    - It is finished when it can answer five questions, each with the files it is based on or "not found": where in the
      project is this; what else uses it and could break; does it touch something sensitive; are there tests for it; which
      gaps does the project not answer. No limit on files. The persona's time limit stays as an emergency stop: the change
      then stops and the owner is told.
    - It doesn't look for the cause of a bug and doesn't design the solution.
    - The file list for later agents: only files it opened and checked, each with one line on why; unsure ones marked
      "maybe"; names only, never the content; marked as a hint ("start here, but check for yourself"). No fixed maximum
      (question 6 said 10). Wrong context can harm ([research](../research/2026-12-10-prompt-factory.md)), so a short,
      correct list beats a complete one. The lab run compares it with the files really changed.
    - When it is unsure between two values, it takes the higher one and says why.
    - Files: `prompt-factory.json` (the judgement, replaces `triage.json`) and `prompt-factory.md` (the prompt).
    - The persona `prompt-factory` runs Sonnet 5.5, as decided for Triage in question 30. The fast path without a model call
      goes, because the judgement always needs one.
    - The AI fills in a fixed template (named fields, only allowed values), not free text. The owner's words aren't in it; the
      script takes them from the form. Claude, Codex and Antigravity have a built-in option for a fixed format (`--json-schema`,
      `--output-schema`; seen in their help on 2026-12-13, not tried yet); `opencode run` shows none, and the backup runs there.
    - So a script without AI checks every answer: all fields there, allowed values only, a reason for each value, the named
      files exist. It never changes or repairs a value. On a mistake the AI gets the exact error in the same session and
      corrects it once; if it is still wrong, the change stops and the owner is told.

    Where other text in this repo still says "Triage", it means this part of the Prompt Factory.

## Initial Prompt forms (approved 2026-12-13)

The owner approved these five forms (question 32, point 2); build step 7 turns them into the templates. `*` = required.
Lines in `<!-- -->` are hints: the script removes them and a hint never counts as an answer. The title is filled in from
`steer new`. An optional field may stay empty or say "unknown". If a required field is empty, the script names it, the
text is kept and the change waits.

```markdown
# Feature: <title> *
## The problem *
<!-- When I …, I want …, so I can … -->
## What should happen *
<!-- What you see or can do when it's finished -->
## Who it's for
## Examples
<!-- One or two real ones -->
## How you'd know it works

# Bug: <title> *
## What happened *
<!-- Paste the exact error text if there is one -->
## What should have happened *
## Steps to see it, and how often
<!-- 1. … 2. … / always, sometimes, or "can't reproduce" -->
## Where
<!-- Page, screen, version -->
## Your idea for a fix
<!-- Passed on as a hint, not as an order -->

# Design gap: <title> *
## How it is today *
## How it should be *
## Why it matters
## Your idea for a fix

# Maintenance: <title> *
## What to change, and why *
## What must keep working *
## Area, if you know it
## Your idea for a fix

# Not sure yet: <title> *
## What's on your mind *
<!-- Write freely, in any order -->
## What prompted it
```

The same ending on every form:

```markdown
---
## Priority: soon
<!-- now / soon / later -->
## Out of scope / don't touch
## Links, screenshots, logs

## Advanced
Other personas:
Skip optional steps:
```

## Build steps (approved 2026-12-10; steps 1–4 added and all 14 approved 2026-12-11)

Tests first in each step (fake agents, real git repo from `tests/conftest.py`); `uv run pytest` and
`uv run ruff check .` stay green after each.

1. **Done 2026-12-12 (see the log).** **Store and personas line-up** (questions 18, 19, 21; `store.py` migration 3, `personas.py`, `personas/*.yaml`,
   adapters): drop `cost_usd`; `provider` becomes `tool` and `vendor` becomes `lab` in the persona files, the code
   and the store; each call records `lab`, `provider` (read from the model name's prefix: Claude → Anthropic, Codex
   → OpenAI, `opencode-go/…` → OpenCode Go, `routeme-…` → RouteMe until phase 6 reads its upstream) and the persona
   fingerprint (the settings of the persona that ran). Tests: the migration keeps old rows, the reviewer rule works
   on the model, a comment edit leaves the fingerprint unchanged, a backup switch records the backup's fingerprint.
   New persona set (2026-12-12, DECISIONS "Personas"; effort high everywhere): the persona files, `_stages.yaml` (Sage → `deep-planner`) and the
   backups; `backup-hy4` goes. The reviewer rule compares models instead of makers, backups included, and one model under
   two names (`opus`, `claude-opus-5-5`) counts as the same. Antigravity gets a read-only mode: not `plan`; file
   writing, commands and connected services denied, and its browser, subagent and scheduling tools denied too or the
   tool stays refused. Tests: no builder / reviewer pair shares a model; a real read-only run tries each of those tools.
   Clean agents (question 27): each adapter starts its tool without the owner's personal setup (Claude
   `--setting-sources project,local --strict-mcp-config --disable-slash-commands`, Codex `--ignore-user-config`;
   OpenCode and Antigravity after a hands-on isolation test), keeps the project's instruction file, and adds the
   named extras of the stage + persona combination (an empty list at first). Each call records what actually loaded
   (tool version, tools, MCP servers, plugins, skills, instruction files) as a fingerprint, and fails if something
   unexpected loads. A `personal` persona keeps the full setup, for replay comparisons only. Tests: a clean call
   loads none of a planted user skill, hook or MCP server; the project file is still read; the loaded-setup
   fingerprint changes when an extra is added.
2. **Done 2026-12-12 (see the log).** **One log** (question 22; `log.py`, `steer log`): INFO / WARN / ERROR, one line per entry in `~/.steer/logs/`,
   rotated; secrets never written. Tests: levels, rotation, a planted secret never reaches the file.
3. **Done 2026-12-12 (see the log).** **Full call records and secret masking** (question 20; `records.py`, `secrets.py`, `steer secret check`): the
   adapters keep the tool's own stream; secrets are replaced by a one-way marker with a keyed fingerprint (the key
   kept by Windows), each finding is a row and a WARN; the record is saved as one gzip file per call under
   `~/.steer/records/<id>/`, the `calls` row holds its path and checksum. `steer secret check` says where a
   suspected key was seen and stores nothing; a short how-to in the docs. Tests: planted secrets of each kind are
   masked, the same key gives the same fingerprint, a damaged file fails its checksum.
4. **Done 2026-12-13 (see the log).** **Daily backup** (question 17; `backup.py`): at the first `steer` command of the day, SQLite's backup method into
   `~/.steer/backups` (7 kept); one encrypted copy of the database plus the records into the configured Google
   Drive folder (key in Windows, recovery key with the owner). No folder set yet: the local copies run and a WARN
   says the off-PC copy was skipped; a failure is an ERROR. Tests: a copy taken during a write is whole, the 8th
   copy removes the oldest, the encrypted copy opens with the key and the recovery key.
5. **Done 2026-12-13 (see the log).** **Shared stage engine** (`src/steerme/engine.py`): one shape for every stage: read files from `.steer/<id>/`,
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
   Permissions (DECISIONS, 2026-12-11): the stage table holds each stage's needed level; Initial Prompt,
   Prompt Factory and Charter are `read-only`, and the runner commits their files. Test: a read-only stage never
   gets a higher level, whatever the persona's role.
   Moving forward (question 23): a change runs by itself until it needs the owner; `steer run <id>` resumes it from
   where it stopped, `steer status` shows what waits. Test: a run stopped at each kind of stop resumes correctly.
6. **Done 2026-12-13 (see the log).** **Change ids and the branch** (`store.py`, `worktree.py`): before taking a number, skip any whose `.steer/<id>/`
   folder or `steer/<id>` branch (local or GitHub) exists (question 14). The worktree moves to the full id:
   branch `steer/<id>`, folder `~/.steer/wt/<id>`, created at `steer new` (question 13). `steer drop <id>` removes an
   early change's branch and worktree.
7. **Done 2026-12-13 (see the log).** **Initial Prompt** (`initial_prompt.py`, `templates/initial-prompt/{feature,bug,design-gap,maintenance,not-sure}.md`):
   `steer new [KEY] [--type …] "<title>"` creates the id, branch and worktree, writes the type's template and opens the
   editor. On save, a check (no AI) makes sure the required fields are filled; empty fields are dropped before any
   agent sees them (question 2). Updated 2026-12-13 (question 32, points 1, 2, 13–15): the five approved forms, hints
   removed; no way to skip the required fields; the project from the typed key or the folder; a secret in the title or the
   form stops the change before the commit. `store.TYPES` gets `maintenance`. Tests: a hint doesn't count as an answer; an
   empty required field keeps the text and waits; a typed key wins over the folder; an unknown folder creates nothing;
   a planted key is neither committed nor shown; a false alarm goes on and is logged.
8. **Merged into step 10** (2026-12-13, question 33): Triage is part of the Prompt Factory.
9. **Done 2026-12-13 (see the log).** **Knowledge-base recall** (`recall.py`; rewritten 2026-12-13): calls the ai-memory command line once per change and hands
   the hits to the Prompt Factory, which picks the useful ones in its own call. Logs the search in the metrics (question 7).
   Tests: no knowledge base or no hits stops nothing.
10. **Done 2026-12-13 (see the log).** **Prompt Factory, with triage** (`prompt_factory.py`, `prompts/prompt-factory.md`, versioned; rewritten 2026-12-13,
   questions 31 and 33; question 32, points 3, 5, 7 and 9):
   - One read-only AI call. It finds the place in the project and what depends on it, judges type, clarity, size and risk from
     the definitions in question 4, and lists gaps, files and notes in a fixed template. "Not found" instead of a guess; the
     higher value when in doubt.
   - A script checks the format, with one correction in the same session; then the change stops and the owner is told.
   - A script writes `prompt-factory.json` (the judgement with its history and which optional steps would run; phase 7 builds
     them) and builds `prompt-factory.md`: the owner's words unchanged, AI-made parts marked, the test commands, the commit and
     the template version.
   - The judgement is shown and the change goes on. The owner can set a value, add one sentence, or edit the form; a value the
     owner set survives a new run.
   - Adds the persona `prompt-factory` (Sonnet 5.5, effort high, backup DeepSeek V4.1 Flash). The stage `triage` goes from
     `store.STAGES` and `personas/_stages.yaml`; old rows keep it.
   - Tests: a wrong value is sent back once with its error and the second failure stops the change; a file that doesn't exist
     is refused; the owner's words are the same byte for byte; an owner's value survives a new run; a time-out stops the change.
     By hand: does each tool open a screenshot?
11. **Done 2026-12-14 (see the log).** **Charter** (`charter.py`, `prompts/charter.md`, `charter_check.py`; rewritten 2026-12-13, questions 9, 10, 24 and 31;
   question 32, points 3 and 10):
   - The persona `charter` (the same model as `deep-planner`, question 29) writes `charter.md` from `prompt-factory.md`, in the
     format of question 9, with the judgement at the top and no fixed length.
   - It settles every gap on the Prompt Factory's list: from the project, by asking, or as an assumption. The runner asks in the
     terminal, one question at a time. If the owner isn't there, the question is saved, the change stops with a WARN and
     `steer run <id>` asks it again. An answer that changes the whole idea sends the change back to the Prompt Factory.
   - It may suggest a split. If the owner agrees, this change keeps part 1; part 2 becomes a new change with a form filled in
     from the owner's words, `queued` until the owner starts it.
   - The format check (no AI) runs before the owner sees the Charter: IDs, test-level and source tags, sections, every gap
     settled. One correction, then the change stops.
   - Tests: a forgotten gap is sent back; an untagged line is refused; a closed window keeps the question; "no" to a split keeps
     one change; "yes" makes a second one that doesn't start by itself.
12. **Done 2026-12-14 (see the log).** **Approve / reject** (`approval.py`, `freeze.py`, `cli.py`; updated 2026-12-13, question 32, point 11): `steer show <id>` (Charter + the 4-point
   checklist), `steer approve <id>` (freeze: status, time, hash, commit), `steer reject <id> "note"` (targeted edit, AC IDs kept,
   revision-log line, "what changed" first; one-at-a-time questions after 2 rejections). An approved Charter can be rejected
   until planning starts. A Charter file that SteerMe didn't write itself stops the change. Each approval and rejection is an
   intervention with its wait time (question 12). Written so phase 4 can reuse them for the plan. Tests: a hand edit before and
   after the approval is noticed; a rejected approved Charter is a draft again.
13. **Done 2026-12-14 (see the log).** **New project** (`steer init <name>`): folder, private GitHub repo, starter `.steer.yaml`, first commit on `main`,
   project registered in the store (question 15). No CI template and no branch protection here (phases 5 and 9).
14. **Done 2026-12-14 (see the log).** **Lab run** on `agent-delivery-lab`: one feature and one bug from `steer new` to an approved Charter, with at
    least one rejection round; plus a `steer init` dry run on a throwaway repo. Also checks: every call has lab,
    provider and fingerprint, each call has a readable record, one backup ran. Feature and bug picked together just
    before (question 25). Results go in the Log.

## Done when

- Two lab changes reach Planitarium-ready with `initial-prompt.md`, `prompt-factory.json`, `prompt-factory.md` and `charter.md` committed on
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
- 2026-12-12: the owner's phase 2 questions on personas answered; new persona set and reviewer rule recorded (DECISIONS,
  "Personas"; RULES #2), build step 1 extended. Question 28 added.
- 2026-12-12: effort high for every persona (owner); question 28 answered for now; a small benchmark proposed (phase 4,
  question 31). Phase 2 page of the whiteboard updated. Next: the owner's word that the whiteboard session is done, then build step 1.
- 2026-12-12: **whiteboard held** (owner closed the session). Building starts with step 1.
- 2026-12-12: **build step 1 done** (not committed; 244 tests and ruff green). Built as planned, with these findings:
  - **The planned Claude switches were not clean**: the owner's `CLAUDE.md` still loaded. Fixed with `claudeMdExcludes` and
    auto memory off. Claude now also gets a fixed list of tools, so in read-only work it has no writing tool at all.
  - **Codex** still loads the personal `AGENTS.md` and skills with `--ignore-user-config`. It now runs from its own folder,
    which needs its own login once (README, "Codex"). No persona uses it, so this path is not tried for real.
  - **OpenCode** starts clean with a settings folder of SteerMe's and its Claude compatibility off.
  - **Antigravity** starts clean with a home folder of SteerMe's; the login stays. A gate there refuses every tool that
    isn't on a short reading list. The real Neon run was refused for writing, commands, subagents, scheduling, workflows
    and swarms. The CLI lists browser tools, but the model said it has none, so those were refused only in the gate's own
    tests. It can't list files, so it gets the project's file list with the prompt. It is now used for read-only work only.
  - A call fails and waits for the owner when something personal loaded, when a tool doesn't say what it loaded, or
    when a Gemini tool got past the gate.
  - Real runs in a throwaway copy: all four personas and Sonnet answered; DeepSeek and Sonnet edited and committed,
    and `gh pr merge` was refused for both. First request of a Claude Haiku call: 7,164 tokens clean, 39,116 with the personal setup.
  - Extras are MCP servers for Claude only so far; skills and other tools are added when one is needed.
  - Antigravity's provider is recorded as Google (the plan didn't name it). The old `$` cap in `gates.py` went with
    `cost_usd`; the token cap comes in step 5.
- 2026-12-12: **build step 2 done** (not committed; 271 tests and ruff green). `steer log` shows the last 50 entries, with
  `--level`, `--change` and `--last`. Logged so far: changes added and moved (WARN when one waits for the owner),
  every agent call, backups, refused or failed calls, a changed project folder or a moved `main` (ERROR), crashes.
  - One file per month and the last 12 kept, instead of renaming a full file: Windows refuses to rename a file another
    SteerMe window has open. A lock lets one window write at a time; without it entries got lost in the test.
  - Secrets: the log holds only SteerMe's own words, never the question, the answer, a note or a tool's error text. A mask
    (`secrets.py`) covers what slips through. It knows common key shapes, so a key of an unknown shape could pass; step 3
    adds the fingerprint and the finding record to the same file.
  - `steer log` works when the database doesn't open. Typing mistakes aren't logged.
- 2026-12-12: **build step 3 done** (not committed; 350 tests and ruff green). Every start of a tool has its record: the
  prompt, the tool's stream line by line as it came, its error output. `steer secret check` asks for a key and searches
  the findings, every record, the database and the log.
  - A secret recognised once is masked in the whole record, also where it stands without its name or is cut in two by
    Antigravity's stream. The keys in this PC's environment variables are masked whatever their shape.
  - Code and examples (`password = get_password()`, `your-api-key`) are left alone, so that warnings stay worth reading.
  - The fingerprint key is in the Windows Credential Manager. Without it, a record with a secret is not saved (ERROR).
    If the key is ever lost, old findings can't be compared, and the check says so.
  - Real run with made-up secrets in a file: Claude Haiku repeated the password in its answer, DeepSeek read it and
    refused, Gemini refused without reading. No secret was left in any record.
  - Not masked: the answer on the owner's screen, and the tools' own session files (seen for Claude and OpenCode). The
    README's "If a key leaked" names those folders.
  - BitLocker is off on this PC, so the records, kept forever, are readable to whoever gets hold of the disk.
  Next: build step 4, daily backup. It needs the Google Drive folder from the owner.
- 2026-12-12: the owner asked 15 questions on Triage, Prompt Factory, Charter and the UI. Question 29 added and answered
  (one persona per stage). The other open points are settled one at a time before build step 8. Question 30 answered (Triage on Sonnet).
  **Session stopped here** by the owner, to think. Nothing committed. Next session: question 31, then the list in question
  32, one at a time; then update the build steps and the Phase 3 page of the whiteboard (it lacks the optional steps, the path
  check and the knowledge-base search). Build step 4 (daily backup) doesn't depend on these and needs only the Google Drive
  folder. The owner's UI and whiteboard wishes are in [phase 6](phase-6-progress-page.md), question 10.
- 2026-12-13: going through the blocks one by one with the owner, Initial Prompt first. The five forms approved and "not
  sure yet" kept visible (question 32, points 1 and 2); points 13–15 added. Point 6
  (a brand-new product) moved to the new [phase 10](phase-10-product.md). Points 13–15
  answered and build step 7 updated: the Initial Prompt block is settled.
- 2026-12-13: Triage merged into the Prompt Factory and its fixed rules dropped (question 33, owner). Question 31
  answered (gaps), and question 32, points 3 and 5 (the judgement is shown straight away, without waiting). The AI does the
  analysis alone, without a script for the facts (question 33). The complete Prompt
  Factory design approved, with a fixed answer template and one correction; build steps 8–10 rewritten. Charter: no fixed length, and how
  a split works (question 32, point 10). It changes only by a note
  (point 11). **Questions 31–33 are all answered and build steps 7–12 rewritten: the design of phase 3 is complete.** Next: build
  step 4 (daily backup; needs the Google Drive folder from the owner), then steps 5–14.
- 2026-12-13: whiteboard updated to this design: the Phase 3 page (with a new frame for the Prompt Factory and the Charter),
  the overview and the phase list, which now shows phase 10.
- 2026-12-13: whiteboard made usable for agents: how-to (slug, tools, rules) in the roadmap README and AGENTS.md, and `scripts/check_whiteboard.py` checks that text fits its boxes. Run on all 94 boxes: nothing runs out of its box, so the board was left as it is.
- 2026-12-13: **build step 4 done** (not committed; 373 tests and ruff green). The first `steer` command of the day copies `steer.db`
  with SQLite's backup method into `~/.steer/backups` (7 kept), then writes one encrypted copy of the database and every new
  record into `D:\My Drive\SteerMe Backup` (set with `steer config backup_folder`). `steer backup key` shows the recovery key;
  `steer backup restore <empty folder>` brings everything back. Real first run on this PC worked.
  - **Encryption:** AES-256-GCM (new dependency `cryptography`). Each file is signed with its own name, so a moved or changed
    file is refused. The recovery key is the key itself, written out; it is the owner's to save (not printed in the session).
  - **Off-PC copy:** the database copy is replaced each day; records are only added, one file each, and never read again once
    there. A record damaged on this PC (checksum) is not copied and is an ERROR. Drive not running: the folder is not made
    in its place, the local copy still runs, and it is tried again at the next command (the same ERROR is logged once a day).
  - Every command now runs this first, so a failed backup shows as a warning on screen as well as in `steer log`.
  - **Open for the owner:** save the recovery key (`steer backup key`). BitLocker: the owner decided to keep it off (question 20).
  - `tests/test_check_whiteboard.py::test_wrapping_counts_lines` fails here (3 lines, 2 expected); the file is untracked and not
    part of this step.
  Next: build step 5, the shared stage engine.
- 2026-12-13: **build step 5 done** (not committed; 616 tests and ruff green; `engine.py` is 413 lines, under the ~500 that DECISIONS
  names for reopening Burr or LangGraph). A stage is `Stage(id, run, writes, maybe, approval, when)`; `run(ctx)` returns `Done`,
  `Wait(reason, "answer" or "approval")`, or raises `gates.Parked(reason)`. The engine commits the stage's files on `steer/<id>`
  (only those, and only if something changed), moves the change, records every call, and parks on a cap, a crash or a refused call.
  - **The table:** `STATUS_MOVES` (12 allowed moves), the stage moves (the same stage, the next one, or the two steps back that the
    design names: Charter to Prompt Factory, Prompt Factory to Initial Prompt) and `NEEDS` (each stage's level; all 13 stages have one,
    and the levels of the later stages are provisional until their phase). Every move has a test: 25 status and 169 stage pairs.
  - **Stops:** a question (`Wait` "answer": `steer run` asks it again), an approval (`engine.approve` and `engine.reject` with a
    required note; the CLI commands are step 12), a park (`steer run` unparks it). What a change waits for is saved when the stop
    opens (`interventions.kind`), so it survives a restart. `steer status` lists them with how long they wait.
  - **Crash:** a change still `running` with nobody holding its lock was cut off. The stage runs again from its start, after the
    engine removed what the cut-off run left of the stage's own files; the agent calls it already made stay recorded. Git and the
    store are compared at every stage start: branch, files changed by hand, files SteerMe didn't make, and every finished stage's
    files in git. A mismatch parks the change and names the files; nothing is repaired or deleted except the stage's own leftovers.
  - **Skipped stages:** the optional layers that nothing builds yet (`triage`, Agent Workshop, Devil's Advocate) are passed with an
    event "not built"; a stage whose `when` says no is passed with "skipped"; a later stage with no module stops the change as
    `queued` ("no module for planitarium yet").
  - **Caps:** `gates.Budget` counts rounds, review rounds, minutes and tokens per run of a stage. `Caps.usd` is now `tokens`
    (3,000,000, provisional until the lab run); an old `usd:` line in a `.steer.yaml` is ignored. A call with no token figure is
    "unknown" and never counts as 0; the other caps still hold. Every cap hit parks with its reason, a test each.
  - **Stopped calls:** a Claude call cut off before its last event keeps its session id and tokens (input and cache right, output
    too low), is marked `incomplete` in `calls`, and counts towards the cap. The other tools: not done.
  - **Shared call code:** `engine.ask` is the one place that runs a call, watches a read-only folder, records the call with its full
    record and keeps the session; `steer call` and the stages both use it.
  - `steer run <id> [--one-stage]` and `steer status` exist; `steer run` needs the worktree at `~/.steer/wt/<id>`, which step 6 makes.
  - Store: `store.open_intervention`, `store.stopped`, `set_state(ask=...)`; the intervention stats call an open one "still open" by
    its missing answer time, not by a missing kind.
  Next: build step 6, change ids and the branch.
- 2026-12-13: the owner set the token cap to **unlimited** by default (DECISIONS, RULES.md #5): `Caps.tokens` is `None`, a number in
  `.steer.yaml` still caps, and tokens are still counted. The "3,000,000" in the step 5 entry above is history.
- 2026-12-13: **build step 6 done** (not committed; 638 tests and ruff green). Questions 13 and 14 as the owner answered them.
  - **Names:** `Worktree(clone, root, change_id, base)` makes branch `steer/<id>` and folder `<root>/<id>` (e.g. `steer/LAB-12`,
    `~/.steer/wt/LAB-12`), the same folder `engine.worktree_of` and `steer run` look in.
  - **Free numbers:** `worktree.taken_numbers(clone, key, base)` finds every number that already has a local `steer/<id>` branch,
    a branch on GitHub, or a `.steer/<id>/` folder on the base branch. `store.add_change(..., taken=...)` skips them, and a skipped
    number is not handed out later. If GitHub cannot be reached it is an error ("cannot reach origin"), not a guess.
  - **`steer drop <id>`:** only for a change at or before the Charter (`store.is_early`) and not closed. It removes the worktree, the
    local branch and, if it got there, the GitHub branch (GitHub is asked first, so an unreachable GitHub leaves everything as it
    was), then closes the change as `cancelled`. Past the Charter it refuses and names `steer change set <id> --outcome cancelled`.
  - **Not wired yet:** `steer change add` (the low-level command) does not call `taken_numbers`; `steer new` does, in step 7, and
    creates the worktree at the same time.
  Next: build step 7, the Initial Prompt and `steer new`.
- 2026-12-13: **build step 7 done** (not committed; 669 tests and ruff green). The five approved forms are in
  `templates/initial-prompt/` (one file per type and a shared ending); `store.TYPES` has `maintenance`.
  - **`steer new [KEY] [--type …] "title"`:** the project is the typed key, else the project whose folder you are in (the inner one
    if nested); if neither, nothing is created and the projects are listed. Without `--type` it asks (in a terminal) or says to
    give one. It confirms `LAB-12 created in agent-delivery-lab`, opens `$VISUAL` / `$EDITOR` (Notepad if neither), and when the
    editor closes the change runs by itself. A secret in the title stops it before anything is created; if GitHub cannot be
    reached nothing is created either. A failure after the number was taken removes the branch and worktree again.
  - **The check (`initial_prompt.py`, no AI):** the required fields come from the type's own template, so a deleted `*` does not
    help. A hint is not an answer; `unknown` counts as empty; priority must be now, soon or later. On a mistake the change waits
    (`human-checkpoint`, answer), the text is kept, and the message names the fields. Empty fields and hints are dropped, and the
    cleaned form is committed as `.steer/<id>/initial-prompt.md` ("LAB-12: initial-prompt").
  - **Secrets (question 15):** the message names the line and the kind, never the value; nothing is committed or shown; the text is
    kept. `steer form <id>` opens the form again; `steer form <id> --false-alarm` accepts the flagged text, logged as a warning
    without the text. It holds for that exact text only: any later edit is looked at again.
  - **Deviation from question 1:** the form is edited as a draft in `~/.steer/drafts/<id>.md`, not in the worktree, because the
    engine treats an uncommitted file in `.steer/<id>/` as a stray and parks the change. Only the cleaned form reaches the branch.
  - **Also:** `steer new KEY --type bug "title"` works (argparse leaves the far side of an option over; `main` puts it back for
    `new`). `steer form` refuses a change that is past the Initial Prompt (that is `steer reject`, step 12).
  - **Not wired yet:** the stage after this one (the Prompt Factory) has no module, so a finished form leaves the change queued at
    `prompt-factory` ("no module for prompt-factory yet").
  - The full run took 10 minutes this time (2–3 earlier), while other test runs were stuck on the PC; the new tests are 5 s at most.
  Next: build step 9, knowledge-base recall (step 8 is merged into step 10).
- 2026-12-13: **build step 9 done** (not committed; 689 tests and ruff green). `recall.recall(db, change_id, query)` runs
  `ai-memory search --json` once and returns the hits (path, title, heading, a snippet cut at 600 characters, type, date,
  `weak`, `outdated`, `valid_until`); the Prompt Factory (step 10) picks the useful ones in its own call.
  - **The program:** the setting `ai_memory_command` (`steer config ai_memory_command <file>`), else `ai-memory` on the PATH. On this
    PC it is `C:\Python Projects\AI Memory\.venv\Scripts\ai-memory.exe`; not set in the real settings yet. `--json` is read instead of the text.
  - **It never stops a change:** no program, no hits, an error, a time-out (60 s) or an answer in an unknown shape give an empty
    result and a WARN line in `steer log` with the reason in SteerMe's own words. A changed format is a failure, never a guess.
  - **Metrics:** each search is a row in the new `recalls` table (store migration 6: time, outcome, number of hits, the note
    paths, "degraded" if the search ran without its meaning part). The words searched for, which come from the form, and the
    program's error text are never stored or logged.
  - **The words:** `recall.query_for(form)` is the title (without "Bug:" and the like) and the owner's answers, without priority,
    advanced, out of scope and links, at most 400 characters, cut at a word.
  - `initial_prompt._parse` is now `parse` (public). A real search through `recall.py` worked on this PC.
  - **Mistake while building (repaired):** looking for the program, I ran `uv run` inside the AI Memory project, which half-rebuilt its
    `.venv`. Repaired the same day (the editable install and PyYAML's files); `ai-memory doctor` is OK. Never run `uv` there.
  Next: build step 10, the Prompt Factory with triage (step 8 is merged into it).
- 2026-12-13: the owner asked whether recall ties SteerMe to ai-memory. It stays as built (owner): optional, set by `ai_memory_command`,
  skipped with one warning if the program is missing, so dropping ai-memory later breaks nothing. A generic `knowledge_command` was
  offered and not taken; switching to another notes tool means editing `recall.py`.
- 2026-12-13: **build step 10 done** (not committed; 705 tests and ruff green, apart from the whiteboard test that already failed; 42 of the tests are new). `prompt_factory.py` and `prompts/prompt-factory.md`
  (template 1). The persona `prompt-factory` (Sonnet, high, backup DeepSeek V4.1 Flash) replaces `fast-cheap` there; the stage
  `triage` is gone from `store.STAGES`, `engine.NEEDS` and `_stages.yaml` (old rows keep it).
  - **The call:** one read-only call per run. The prompt holds the written definitions (clarity, size, risk, the optional-step table),
    the five things to find, the owner's words in `<owner-words>`, the owner's added sentences, and the knowledge-base hits as data.
    The AI answers in one fenced `json` block with fixed fields. `prompting.render` got `rules=False`: the coding rules don't
    belong in this prompt.
  - **The check (`check`, no AI):** all fields and no extra ones, allowed values only, a reason for each value, found needs files and
    not found needs none, every named file exists in the project (relative, inside it), a note must be one the search found. It never
    changes a value. A mistake goes back once in the same session (with the earlier answer when there is no session, e.g. after a
    backup took over); a second mistake, a failed call, a time-out or a secret in the answer parks the change and writes nothing.
  - **Files:** `prompt-factory.json` (`current` = the AI's answer, `owner` = what the owner set, `history` = every run's values,
    notes with their dates, the test commands) and `prompt-factory.md` (AI-made block, files as a hint, notes, test commands,
    `<owner>` with the form byte for byte, the owner's sentences). The judgement is printed at once and the change goes on.
  - **`steer judge <id>`** shows it; `--type/--clarity/--size/--risk` set a value (a commit, wins over the AI, survives a new run, the
    `.md` is rebuilt); `--note "one sentence"` is added to the next call and, at the Charter, sends the change back to the Prompt
    Factory. The AI is not told the owner's values, so its history shows how often it was wrong.
  - **Chosen while building (say if you disagree):** (1) the answer format is a block in the prompt, not the tools' `--json-schema` /
    `--output-schema` flags: it works the same for all four tools, OpenCode included, and the flags stay untried; (2) the knowledge-base
    search runs at each Prompt Factory run, not once per change (keeping the hits would put their text into git); (3) which optional
    steps run is the AI's answer from the table in its prompt, not a script's.
  - **Real run** on a throwaway copy of the lab (local origin, scratch home): the standalone `claude` login has expired ("log in again":
    `claude auth login`), so Sonnet could not run; SteerMe parked the change with that message. With DeepSeek on OpenCode the call
    took 41 s, passed the check at the first try and wrote both files. Sonnet's own answer is not tried yet.
  - **Not done:** the by-hand test whether each tool opens a screenshot; the screenshot is not saved or named yet.
  Next: build step 11, the Charter.
- 2026-12-14: **build step 11 done** (not committed; 744 tests and ruff green, apart from the whiteboard test that already failed; 38 of the tests are new). `charter.py`, `charter_check.py`, `prompts/charter.md` (template 1); the
  persona `charter` (Opus, high, backup Gemini Neon) replaces `deep-planner` for this stage.
  - **The writer** answers in one of four ways, each a `json` block (a Charter also in `<charter>`): a **question** (one at a time), a
    **split** proposal, **restart** ("the answer changed the whole idea"), or the **Charter** with a `gaps` list that says how each gap
    was settled (`project`, `asked` with the question's id, or `assumption` with the `A-n`). It is the same ask-check-correct loop as
    the Prompt Factory's (`prompt_factory.ask_checked`): a wrong answer goes back once in the same session, then the change stops.
  - **The format check (`charter_check.py`, no AI):** the sections and their order (no "Open questions" section), `AC-n [unit|smoke|e2e|manual]`
    with a source `(you|project|A-n)` on every criterion and every line of In scope, Out of scope and Manual checks, an `(A-n)` that
    exists, assumptions `A-n:`, at most 3 risks, every listed gap settled, an `asked` gap resting on an answered question. No length rule.
  - **Questions:** shown in the terminal one at a time with the reason; nobody there (not a terminal, closed window, or 30 minutes) keeps
    the question: the change waits with a WARN and `steer run <id>` asks it again, without calling the writer for it again. Answers, the
    split and the restart count are in `charter-questions.json` and committed at once (`Context.save`), so a later failure loses
    nothing. An answer that looks like a secret is not saved. A stop against a writer that never finishes: 12 rounds in one run (not
    a limit on questions).
  - **Split:** yes makes each later part a new change (`initial_prompt.create`) with the owner's whole form, the part's title and a line
    "Split from LAB-1, part 2 of 2", left `queued` at the Initial Prompt until the owner starts it; this change keeps part 1 and
    its Charter names the new ids as out of scope. It is made once, also when the window is closed in between. No: one Charter,
    and the writer is told not to propose it again.
  - **Restart:** the engine got a result `Back(stage, reason)`; the Prompt Factory runs again at once and takes every answer given at the
    Charter as one of the owner's sentences. The second restart in one change stops it for the owner.
  - **Top of the Charter:** the script writes the header (id, title, `draft v1`, the judgement with the owner's values marked); the
    writer writes from `## Summary` on. The Charter is printed, and the change waits for the approval (`engine.approve`; the commands
    `steer show / approve / reject` are step 12).
  - **Real run** on the throwaway lab copy: Sonnet (Prompt Factory, 13 s) and Opus (Charter, 18 s) both passed the check at the first try;
    two gaps were settled as assumptions, no question asked. A question, a split and a restart were not seen with a real model.
  - **Not done here (step 12):** `steer show/approve/reject`, a rejection's targeted edit, the kept AC ids on a rewrite (the check does
    not yet compare with an earlier Charter), the revision log.
  Next: build step 12, approve / reject.
- 2026-12-14: **build step 12 done** (not committed; 773 tests and ruff green, 29 more than before; the whiteboard test passed this time; the full run came before the last lint-only edits, which were re-run in the Charter, approval and engine tests). `approval.py`, `freeze.py`, `steer show / approve / reject`, a revision mode in `charter.py`.
  - **`steer show <id>`:** the Charter, then the four questions (does the Summary match what I asked? is the scope right? do the criteria
    say what I expect, errors included? are the assumptions fine?), then the choice. An approved Charter shows the time and a short
    fingerprint instead of the choice. A change before the Charter has nothing to show.
  - **`steer approve <id>`:** `freeze.freeze` sets the status to `approved (vN)`, writes `charter-approval.json` (version, time, SHA-256 of the
    approved text, the commit it came from) and commits both as SteerMe. The engine moves the change to `planitarium`, `queued`, and
    closes the intervention, so the wait time is recorded. `engine.approve` and `engine.reject` got a `during` hook that runs under the
    lock before anything moves; the freeze and the refusals live there, so a refused approval changes nothing.
  - **`steer reject <id> "note"`:** the note is required, kept in the owner's words (only `<`, `>` escaped, like the other owner sentences), and a
    note that looks like a secret is refused. The Charter stage runs again at once with the note: the writer gets the Charter as it stands and
    the words, with the order to edit, not rewrite, and to keep every id. **A script, not the writer,** checks it (`charter_check.kept`:
    an id of the earlier Charter is gone, a retired one comes back, or a new one is numbered below an old one are all errors; a deleted
    criterion stays as `AC-3 retired: why`) and refuses a Charter that is the same as before or that carries its own Revision log. A script
    also finds what changed (`charter_check.changes`, section by section) and prints it before the Charter; the same finding makes the
    Revision log line (`- v2, date: you said "..."; changed Acceptance criteria (AC-2).`). Lines of older rounds are carried over.
  - **After one edit it asks:** `charter.REWRITE_ROUNDS = 1`. Rejection 1 is edited; at the 2nd the writer must ask a question
    (`status question`, gap `new`) before it writes, and a Charter written without asking is sent back once. The question goes through the
    same terminal step as before (closed window: it waits, `steer run` asks again). Owner confirmed 2026-12-14: "after 2 rejections" means the
    second rejection already asks (my first reading, edit twice and ask on the third, was wrong; the research's "two rounds" counts the first draft).
  - **A rejected approved Charter** (`engine.reopen`): allowed while the change is at `planitarium`, `queued`, and no call or finished stage
    exists there. `freeze.thaw` makes it `draft vN (rejected, being rewritten)`, removes the approval record (both in one commit) and the
    change goes back to `charter`, `queued`. Once planning has started it is refused and says phase 4 decides. `STEPS_BACK` got
    `(planitarium, charter)`. This path has no wait to record (the change was not stopped), so it is a rejection without an intervention row.
  - **Hand edits:** `freeze.problem` finds three things: an unsaved change to `charter.md` or its record, a commit of either that is not by SteerMe
    (checked by the author's address), and a text that no longer matches the approved hash. `show`, `approve` and `reject` refuse with the
    reason and how to undo it; the engine checks it before every stage that exists (`_disagreement`) and parks. The status stays as it is.
  - Charter template is now version 2 (`$revision`, retired criteria). The Charter stage may also write `charter-approval.json` (`maybe`).
  - Engine is 478 lines (limit 500 in a test). Not done: the plan's own approval and checklist (phase 4 adds an entry to `freeze.SUBJECTS` and
    `approval.CHECKLISTS`); no real-model run of a rejection yet (step 14).
  Next: build step 13, `steer init <name>`.
- 2026-12-14: **build step 13 done** (not committed; 802 tests and ruff green, 29 more than before, all in `tests/test_newproject.py`). `newproject.py`, `gh.ready` / `gh.create_repo`, `steer init <name> [--folder F] [--key K]`, `templates/new-project/` (starter `.steer.yaml`, `README.md`).
  - **What it makes:** the folder (default: a folder with the name, in the current folder), `git init -b main`, the starter files, one commit "chore: start the project" by SteerMe (no git identity needed), a private GitHub repo under the logged-in account, `origin`, the push, and the project in the store. The key is the first four letters or digits of the name (`my-shop` is `MYSH`; `--key` overrides).
  - **The starter `.steer.yaml` has no checks** (`checks: []`): the language and tools are not known until the first change asks (question 15). The older `templates/project/` is for a project that already exists.
  - **Refused before anything is made:** a bad repo name, a bad or taken key, a taken name, a folder that is already there (left alone), a folder inside another git project, a missing parent folder, `gh` not installed or not logged in.
  - **If the GitHub half fails** (name taken there, no network, push refused) the folder and its first commit stay, nothing is registered, and the message says to run the same command again: it sees its own folder (a `.git` and a `.steer.yaml`), makes the repo only if there is no `origin` yet, pushes and registers. No second first commit, no second repo.
  - **Not done:** CI template (phase 5), protected `main` (phase 9), a real run against GitHub (step 14 does the dry run on a throwaway repo; delete that repo afterwards).
  Next: build step 14, the lab run (feature and bug picked together first, question 25).
- 2026-12-14: **question 25 settled for the lab run (owner, as recommended).** Feature: add `divide(a, b)` to `labcalc.py` (gaps to ask about: dividing by zero, whole or decimal answer). Bug: `add('2', '3')` returns `'23'` instead of refusing text or adding numbers (the lab has no real bug, so this is a reported wrong behaviour that can be reproduced in one line). Both go through `steer new` in `agent-delivery-lab`. Older open lab issue #4 ("Add a subtract function") and the branches `steer/4` and `steer/f-*` are from the old runner and are left alone.
- 2026-12-14: **Google Drive moved from `D:` to `G:`** (owner). `backup_folder` is now `G:\My Drive\SteerMe Backup` (the earlier encrypted copy was already there). **To do later (owner's request): a fixed path for the backup.** A drive letter changes (it just did), so the backup should not depend on one: upload the encrypted copy to Google Drive itself (its API, by folder id or name) instead of writing into a synced folder. Not planned into a phase yet; decide where it goes (a small step in phase 3 before the lab-run check, or a later phase) with the owner.
- 2026-12-14: **build step 14 done: the lab run** (real models, real lab clone, nothing pushed from the lab). Two changes from `steer new` to an approved Charter, frozen on `steer/<id>` at planitarium, queued:
  - **LAB-4, feature "Add a divide function"** (size S, risk low, 3 gaps). The Charter writer asked one question (divide by zero); owner answered "a" (Python's normal error). Charter v1 had 5 criteria and a README fix nobody asked for. **Rejection round:** the owner-style note "I did not ask for any README change…" gave v2 in one targeted edit: README moved to out of scope, AC-5 kept as `AC-5 retired: …` (no renumbering), A-2 and the manual check gone, a Revision log line added, "Unchanged: Summary, Risks" printed. Approved as v2.
  - **LAB-5, bug "Add joins text instead of refusing it"** (size S, risk low, 3 gaps). One question (refuse only text or everything that is not a whole number); owner answered "a" (everything). 8 criteria, approved as v1.
  - **Both branches** hold `initial-prompt.md`, `prompt-factory.json`, `prompt-factory.md`, `charter.md`, `charter-questions.json` and `charter-approval.json` (done-when met). Commits are all by SteerMe.
  - **Calls:** 7 for these two changes: one Prompt Factory call each (Sonnet 5.5, 12-15 s) and 2-3 Charter calls each (Opus 5.5, 7-18 s; LAB-4 has three, with the rejection edit), plus no call by the form stage. All have `lab` anthropic, `provider` Anthropic, the same `setup_sha` and a record file; the one record opened read fine (13 lines). No call failed and no backup persona was used. Whole-store totals: charter 6 calls, 6,475 tokens out, 111,500 cache read; prompt-factory 2 calls, 3,374 tokens out.
  - **Interventions:** 2 answers (waits 17 min, the owner was away from the terminal), 4 approval rows with waits of 8 s to 1 min. Rejection 1 has no row by design (the change was not stopped).
  - **Backup:** ran on the first command after the Drive moved to `G:`; `steer.db.enc` and `records/` are in `G:\My Drive\SteerMe Backup`, and `steer backup restore` decrypted it into an empty folder (6 records). **Correction after the review (same day):** the restored database held only LAB-1 to LAB-3, because the Drive copy was the morning snapshot (see the review finding on `backup.py`); the records were newer than the database next to them. Not run: the real recovery key was not used (a key exists on this PC).
  - **Questions need a terminal.** A question is read from a real terminal; from a program without one (my shell) it waits and `steer run` asks it again. This worked as designed. The owner answered in the terminal panel tabs the agent opened.
  - **`steer init` dry run** on real GitHub: `steer init steer-init-dry-run-0001 --key DRY` in a throwaway store (`STEER_HOME`), made the private repo `egera24/steer-init-dry-run-0001`, one commit by SteerMe on `main`, pushed. Registered only in the throwaway store. The repo was deleted the same day, after the owner gave `gh` the `delete_repo` right (`gh auth refresh -s delete_repo`; that right is still on the login).
  - **Not seen:** a split question, a second rejection (the 2nd makes the writer ask first), a closed-window wait on the form, the by-hand test of images in each tool (step 10). Recall ran without `ai_memory_command` set ("notes used: 0").
  - **Token cap:** a Prompt Factory + Charter run to the first checkpoint is about 3,500 tokens out and ~50,000 cache-read; far below any cap. The 3,000,000 default stays provisional until Planitarium and Forge calls exist (phase 4).
  Next: phase 3 is built. Owner review of the whole phase, then commit and PR on the owner's word (PR reviewed by a different vendor's AI in a fresh session). Open: the drive-letter-free backup, `ai_memory_command`.
- 2026-12-14: **review of the whole phase (one reviewer, high effort; the big modules were read, not every line) found 6 problems, all fixed the same day** (810 tests and ruff green, 8 more than before; each fix has a test that failed first):
  1. **Backup could destroy the only Drive copy on a new PC.** With no key on the PC and a copy already in Drive, a new key was made and the copy overwritten. Now nothing is written and the message says `steer backup restore`; `steer backup restore` no longer runs the daily backup first.
  2. **The Drive copy was the morning snapshot.** A fresh copy of the database is now taken whenever an upload is due (only when a Drive folder is set).
  3. **`steer init` could take over an existing project.** A folder counts as its own half-made project only with exactly one commit, by SteerMe, "chore: start the project"; a folder already registered as a project is refused.
  4. **An approval that froze the Charter but could not move the store** can be repeated: the second `steer approve` finishes the move from the trusted record.
  5. **`$EDITOR` with a quoted path with spaces** now starts (Windows kept the quotes).
  6. **`gh.ready`** asks about the active account (`gh api user`), not `gh auth status`, which fails when any saved account is stale.
  Not looked at line by line: adapters, `prompt_factory.py`, `charter.py`, `recall.py`, `log.py`, `store.py` migrations. A review by a different vendor's AI in a fresh session is still the rule before merge.
- 2026-12-14: **PR 4 opened; the other-vendor review (Gemini 4 Neon, `careful-reviewer`, read-only, fresh clone) said block: two problems, both confirmed and fixed** (815 tests and ruff green, 5 more than before; each fix has a test that failed first):
  1. **A split lost by one failure.** "yes" was saved before the new changes were made, so a failure in between (origin not reachable) meant the next run never made them. `_split_off` now runs whenever a split is agreed and makes only the parts not yet made; `_split_text` no longer drops a missing part silently (`strict=True`).
  2. **A deleted approval record went unnoticed.** `freeze.problem` now refuses a Charter that says "approved" without its approval record.
  The 9 advisory points of the review are on the PR and not yet decided: `steer judge` overrides do not send the Charter back; warnings are lost when a stage parks; a failed first call is unrecorded when the backup cannot start; the split reply is not checked for secrets; dead code; no way to settle a gap from a rejection note; the backup state file grows; one test line is always true; two spec differences (30,000-character limit only in Antigravity, `steer form` after the Prompt Factory).
- 2026-12-14: **the 9 advice points of the PR 4 review: 7 fixed, 2 left to the owner** (826 tests and ruff green, 11 more than before; tests first; each new test failed before its fix):
  1. `steer judge --size/--risk/--clarity/--type` on a Charter that is written but not approved now sends the change back to the Charter, which is written again with the values (question 32, point 3: "the Charter is written again"); after the approval it is refused and points to `steer reject`. A sentence of only spaces is "nothing to set".
  2. Warnings (a backup was used, a secret was masked) are now printed also when the stage then parks or crashes.
  3. If the backup persona cannot even start (a refused prompt), the first attempt is still recorded and the change waits for the owner with both reasons.
  4. An unexpected answer to "Split it?" gets the same secret check as other answers.
  5. Dead code out: `_revision_text`'s `state`, `recall.OUTCOMES`, `backup.run_if_due(force=)`; the message said "more than twice" for a rule that asks at the 2nd rejection.
  6. Backup: the same problem is kept once in the state file; `steer backup key` on a PC without a key refuses when the Drive folder already holds a copy (a new key would not open it); `steer backup restore` on a new PC saves the recovery key it was given on that PC. A test line that was always true now checks something.
  7. The 30,000-character limit of question 28 now holds for every tool, in `adapters.run`, before the call (the Antigravity check stays). The message gives the total only, not the size of each part: the parts are not known at that level. Looked at again after the phase 4 lab run, as decided.
  **Open for the owner (a decision, so not changed silently):**
  - *Settling a gap from a rejection note.* The Charter lists a way for each gap (`project`, `asked` with a Q-n, `assumption` with an A-n). When the owner's rejection note settles a gap (it removes an assumption and says what to do), there is no honest way to write that. *Rec:* a fourth way `rejection` with the rejection number as its reference (R-1), checked by a script against the owner's notes.
  - *Fixing the form after the Prompt Factory* (question 32, point 3: "a wrong request is fixed in the form, and the change starts again from there"). Today `steer form` refuses a change past the Initial Prompt and points to `steer reject`, which edits the Charter only. *Rec:* let `steer form` reopen the form until the Charter is approved, send the change back to the Initial Prompt, and keep the owner's earlier answers only where their gap still exists.
- 2026-12-20: owner deferred the 2 open PR 4 review items and the drive-letter-free backup request to phase 4 ([phase-4-planitarium-to-assembler.md](phase-4-planitarium-to-assembler.md), questions 37–39) so nothing is lost. Updated `README.md` for the public repo and set phase 3 status to `review` in `docs/roadmap/README.md` ahead of merging PR 4.
- 2026-12-20: the owner merged pull request 4 (`acd6ec0`); phase 3 is done. (On 2026-12-23 the three deferred items moved to [phase 4a](phase-4a-live-harness.md), questions 10–12.)
