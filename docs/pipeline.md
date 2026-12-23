# SteerMe pipeline description

What each block of the SteerMe pipeline is for, in the owner's own words from the 2026-12-08 planning session, plus
what was decided and what is still open. Read it to understand *why* a block exists before discussing or building
it.

- *Owner's words* are the owner's descriptions, lightly cleaned up for spelling.
- *Function* and *Use cases* say what the block does.
- *Decided* points to [DECISIONS.md](roadmap/DECISIONS.md). *Open* points to the phase file where the question will be
  discussed.
- Blocks marked **(added)** weren't in the owner's first list. They were proposed in the session as answers to the
  owner's question "Is there anything which is missing from this pipeline?" and are kept on the whiteboard in green.

Visual version: the whiteboard at https://claude.ai/artifact/ArmmTMxhPKdC14mPn73U8D

---

## 1. Why SteerMe exists

**Owner's words:**
- SteerMe is "an autonomous AI coding tool which handles coding, testing, review, CI/CD".
- It should use various agent toolkits: CLIs (Codex, Claude, Antigravity) and other ways like OpenCode, OpenRouter
  and API keys, plus the models configured in the owner's RouteMe hub.
- The earlier greenfield build "was getting more complex and overengineered". No single open-source tool covered
  everything, so a complex architecture of several tools seemed the only way.
- The owner wants the same goal "in a not that overengineered way": prompt and loop engineering, branching, multiple
  agents (lanes), version handling, automatic testing and reviewing.
- Later: "I want to have it more dynamic, furthermore I do not want to have everything on GitHub. I want it mostly
  locally". A SQLite or Postgres database for tracking, and progress shown "like a DAG graph in Airflow".
- It should also support a brand-new development from scratch, switching to another model, and an LLM council
  where two models plan and a reviewer merges them into a final plan.

**Who uses it:** the owner is a non-coder with some coding knowledge and can't do the coding themself. SteerMe has
to deliver working, tested changes with the owner deciding, not coding. The owner touches the pipeline at a few
approval points and otherwise watches its progress and its costs.

**Decided:** our own Python runner with a local SQLite store, not Prefect and not GitHub labels. GitHub is used
only for pull requests and CI. There's no code-size budget, but every phase must prove itself on a real run.

## 2. The pipeline at a glance

```
 1 Initial Prompt (you)               typed form per change type
 2 Prompt Factory         (added)    triage: looks at the code, judges clarity, size, risk, optional layers
 3 Prompt Factory                    context + fields → one unified prompt
 4 Agent Workshop         [opt]      parallel agents + you: ideas, sketches, recall
 5 Devil's Advocate       [opt]      one question at a time until gaps close
 6 Charter                (added)    goal, scope, acceptance criteria → you approve
 7 Planitarium  [council opt]        several planners + neutral judge → you approve
 8 Decomposer                        task groups: same/separate session, parallel/sequential
 9 Forge                             code per task group: own branch + session, unit/smoke tests
10 Guardian                          review per branch: independent AI reviewer, other model
11 Assembler              (added)    groups → one branch, full + end-to-end tests
12 Gatekeeper                        PR + CI: summary, risk flags, CI fix rounds
13 Gatekeeper (you merge)
14 Sage                   (added)    metrics + lessons → AIMEMS, tune prompts
```

The owner's own approval points are the Charter, the Planitarium plan and the merge, plus answering the optional
Agent Workshop and Devil's Advocate layers.

---

### Stage names

The owner's names for the pipeline stages (2026-12-08). Use them in the app, the store and the docs. The id is what
the store holds. The block names (the owner's first wording) appear only in this table and in the block headings
below; everywhere else, including the text of this file, uses the stage names (decided 2026-12-09).

| # | Block | Stage name | Id | Optional | Built in phase |
|---|---|---|---|---|---|
| 1 | Intake form | Initial Prompt | `initial-prompt` | | 3 |
| 2 | Triage | Prompt Factory (its own stage until 2026-12-13) | `prompt-factory` | | 3 |
| 3 | Enrich | Prompt Factory | `prompt-factory` | | 3 |
| 4 | Brainstorm workshop | Agent Workshop | `agent-workshop` | yes | 7 |
| 5 | Grill me | Devil's Advocate | `devils-advocate` | yes | 7 |
| 6 | Spec | Charter | `charter` | | 3 |
| 7 | Plan | Planitarium | `planitarium` | | 4 (council option: 7) |
| 8 | Split into task groups | Decomposer | `decomposer` | | 4 |
| 9 | Code per task group | Forge | `forge` | | 4 |
| 10 | Review per branch | Guardian | `guardian` | | 4 |
| 11 | Integrate | Assembler | `assembler` | | 4 |
| 12–13 | PR + CI, then your merge | Gatekeeper | `gatekeeper` | | 5 |
| 14 | Learn | Sage | `sage` | | 8 |
| — | Spike (separate node) | *to be named* | `spike` (working) | yes | 7 |

- A change shows **Forge** until every task group is coded and reviewed. Each group shows Forge or Guardian.

---

## 3. The blocks

### Block 1: Intake form (description) · stage **Initial Prompt**

**Owner's words:**
- "Every development (new feature, bug task) should optionally begin with the description": what we have today,
  what we want to achieve, the core functions to cover, and the possible edge cases or improvements to handle now
  or later.
- "Maybe there should be predefined fields where I can set these." The fields differ for a new feature, a bug, a
  design gap, "or even in the case if I do not know what actually I want".
- The templates or fields "can be processed into a unified prompt. So later on we even be able to optimize the
  initial prompt itself."

**Function:** captures the owner's intent in a structured, repeatable way, so that every change starts from the
same shape of input and that input can be measured and improved over time.

**Use cases:**
- **New feature:** goal, who it's for, what should happen, examples, acceptance ideas, out of scope.
- **Bug:** steps to reproduce, expected, actual, where/version, logs.
- **Design gap:** what it is today, what's wanted, why it matters.
- **Maintenance:** what to change and why, what must keep working.
- **Not sure yet:** free text. The later layers (Agent Workshop, Devil's Advocate) help shape it.
- **Tiny change:** the form can't be skipped, but a title and the required fields, one sentence each, are enough
  (changed 2026-12-13, owner; before, a short description could replace the form).

**Decided:**
- five types (maintenance added 2026-12-10: refactor, library update, docs, small tweak);
- the fields become one unified, versioned prompt;
- `steer new` writes `.steer/<id>/initial-prompt.md` from the type's template and opens the editor (2026-12-09);
- the fields per type, with about two required each (2026-12-10);
- no start from a GitHub issue for now (2026-12-10).

See [phase 3](roadmap/phase-3-initial-prompt-to-charter.md).

### Block 2: Triage (added) · stage **Prompt Factory**

**Merged 2026-12-13 (owner):** the Prompt Factory does the triage tasks in the same AI call that finds the files.

**Why added:** the owner made several layers optional (Agent Workshop, Devil's Advocate, Planitarium council).
Something has to decide which of them a given change needs, so that a small bug doesn't pay for a full workshop.

**Function:** reads the Initial Prompt, looks at the code and sets the type, clarity, size (S/M/L), risk, the gaps and which
optional layers to run. The owner can override it.

**Decided:** the AI judges, based on predefined definitions; no fixed rules for risk or size (2026-12-13). See [phase 3](roadmap/phase-3-initial-prompt-to-charter.md).

### Block 3: Preprocessing / enrichment → one prompt · stage **Prompt Factory**

**Owner's words:** "After that there should be a step or layer where the above information will be formatted into
a prompt. I can imagine maybe a preprocessing, enrichment. Maybe in this layer there will be multiple steps."

**Function:** does the triage (block 2), then turns the Initial Prompt fields into the single unified prompt
(`prompt-factory.md`) that every later layer reads. It adds the context an agent needs:
- a map of the repository;
- the project's own instructions;
- recalled knowledge from AIMEMS;
- similar earlier changes.

**Use cases:** the same prompt feeds the Agent Workshop, Devil's Advocate, Charter and Planitarium, so none of them
re-collects context. The Prompt Factory template is versioned, so its effect can be measured and the Initial Prompt
improved.

**Decided:** fields → one unified, optimizable prompt.
**Open:** which context sources and limits, and how AIMEMS is reached. See [phase 3](roadmap/phase-3-initial-prompt-to-charter.md).

### Block 4: Brainstorm workshop (optional) · stage **Agent Workshop**

**Owner's words:**
- "An optional brainstorming layer, where the prompt will be processed and analyzed by one or multiple AI agents or
  models. The main goal is to have ideas or sketches which can help me to think about the topic, the stack, the
  possibilities."
- "It is not just only a prompt in and output out layer, it should be a discussion layer, or a whiteboard-session-
  like workshop layer where I can ask questions, the LLM can give me data or information without asking."
- AIMEMS "already can contain data which can be useful but I do not recall it anymore, so this layer can make me
  remember."
- "It would be important to somehow store the content of this layer for later usage, maybe a summary of that, or
  store the ideas in AIMEMS or in some kind of files."
- "It would be useful if parallel multiple agents could run so multiple answers and outputs could come. Maybe a
  reviewer is also needed (not sure)?"

**Function:** an interactive thinking session before anything is fixed:
- several agents explore options in parallel;
- they bring forgotten knowledge back from AIMEMS;
- the owner asks and steers;
- the result is kept.

**Use cases:**
- a new project or feature where the stack or approach isn't clear;
- "not sure yet" Initial Prompts;
- recalling earlier decisions and lessons on the same topic;
- comparing several approaches side by side (like this session's whiteboard).

**Decided:** a **synthesizer** merges the parallel ideas into options and marks conflicts. The owner picks, and the
pick feeds the Devil's Advocate and the Charter. There's no gatekeeping reviewer. Outputs go to files, with a summary to AIMEMS.
**Open:** how many agents and which angles, rounds, whiteboard export. See
[phase 7](roadmap/phase-7-optional-layers.md).

### Block 5: Grill me (optional) · stage **Devil's Advocate**

**Owner's words:** "An optional grill-me layer, even before planning. Grill me like Matt Pocock's grill-me skill. I
think it makes sense to do that before the plan phase."

**Function:** an interviewer agent asks the owner one question at a time, each with a recommended answer, until
the gaps and hidden decisions are closed. The answers become decisions the Charter and Planitarium plan must
respect.

**Use cases:**
- vague or risky changes;
- changes where the owner hasn't decided trade-offs yet;
- this whole session was run this way (the open points, metrics and personas).

**Open:** relayed in the terminal vs an interactive CLI session, and the question cap. See
[phase 7](roadmap/phase-7-optional-layers.md).

### Block 6: Spec (added, from "spec-driven development") · stage **Charter**

**Owner's words:** "I think spec-driven development is needed."

**Function:** a short contract between the owner and the agents, made of:
- the goal;
- what's in and out of scope;
- numbered acceptance criteria, each naming its test level (unit / smoke / end-to-end);
- risks and open questions.

The owner approves it. Every later step is checked against it.

**Use cases:**
- it answers the owner's open point "how do we know or define when a test is needed?": the criterion says so;
- it lets a non-coder judge the result by criteria instead of by reading code.

**Decided:** criteria name their test level; the owner approves the Charter.
**Open:** format, approval UX, and merging Charter + plan approval for small changes. See
[phase 3](roadmap/phase-3-initial-prompt-to-charter.md).

### Block 7: Plan (with optional council) · stage **Planitarium**

**Owner's words:**
- "If everything is given, the plan phase can come. This is the part where the AI can do what in plan mode it
  should do."
- "There should be a council option where multiple models make the plan and an orchestrator reviews them (does not
  favor its own opinion) and gives me the final plan."
- "It is also an important question where the plans should be stored, in AIMEMS or in project folders."
- Earlier: "let 2 models create a plan and a reviewer would check it and create a final plan".

**Function:** turns the approved Charter into an implementation plan: approach, tasks, files likely touched, which
criteria each task covers, risks. With the council on, several planners from different vendors plan independently.
A neutral judge merges them without knowing which model wrote which plan, and lists the real disagreements for the
owner. The owner approves the plan.

**Decided:**
- plans are stored in the project folder (`.steer/<change-id>/`), committed with the change, with a summary and
  decisions to AIMEMS;
- the owner approves the plan;
- the council is optional (built in phase 7).

**Open:** plan format, hexagonal guidance, and when the council switches on. See
[phase 4b](roadmap/phase-4b-planitarium-to-assembler.md) and [phase 7](roadmap/phase-7-optional-layers.md).

### Block 8: Split into tasks and task groups · stage **Decomposer**

**Owner's words:**
- "A plan should be delegated into tasks. Of course there can be a possibility that the phase itself is one task."
- "The orchestrator should decide which tasks should be run in separate sessions or in the same session. So maybe
  it should define task groups, which contain the different tasks which shall be handled in the same session or
  run."
- "The tasks should be so qualified and written that every new session will have the minimum needed data (what
  are we doing, what should be done, which files are in first place directly affected, and so on) but without a
  too big focus (do not drop in it the whole repo)."
- "Maybe here should be multiple steps defined, so we need multiple phases for it in the pipeline."
- Agents may update "a status or context or handoff markdown file". "Two tasks shall be run parallel or only
  sequentially. I believe the orchestrator should decide it, so both options should be available."

**Function:** cuts the plan into tasks, and the tasks into **task groups** (one group = one session = one branch).
It decides which groups can run in parallel and which must wait for others. Each task gets a minimal context
packet:
- its acceptance criteria;
- the task text;
- the affected files;
- the rules;
- the previous task's result block (it replaces the handoff note, 2026-12-11).

**Use cases:**
- a one-task change (the whole plan is one group);
- a multi-part feature (several groups, some in parallel);
- long work spread over several sessions through result blocks.

**Decided:** task groups; parallel and sequential both possible (parallel built in phase 8); minimal-context
packets and result blocks in `.steer/<change-id>/`; the Decomposer is a separate call from the planner, with a fresh
context (owner, 2026-12-13).
**Open:** grouping rules, same session vs a fresh call per task. See
[phase 4b](roadmap/phase-4b-planitarium-to-assembler.md).

### Block 9: Code per task group · stage **Forge**

**Owner's words:** "If it is ready, the coding job should go. The question is, should every task be a separate
feature branch? I would say yes. At least every task group should be a separate feature branch."

**Function:** a builder agent (the only persona allowed to edit files) works through each task on the group's
branch in a bounded loop: code → unit and smoke tests + test-guard → feedback. Rounds are capped. A cap hit parks
the task with a reason, and it's never retried silently.

**Decided:**
- one branch per task group, cut from the change's integration branch;
- each task starts with the tests for its Charter criteria, then the code (owner, 2026-12-13);
- unit + smoke tests run every round;
- tests can't be weakened to pass;
- anti-slop rules apply;
- at most 3 rounds per task, and a watchdog script that warns or stops an agent that is stuck or going in circles (owner,
  2026-12-11);
- every task ends with a fixed result block: status, decided, questions, left. A coder with a question it can't answer from
  the Charter or the plan ends as "blocked", and the owner answers (owner, 2026-12-11).

**Open:** the remaining loop details. See [phase 4b](roadmap/phase-4b-planitarium-to-assembler.md).

### Block 10: Review per branch · stage **Guardian**

**Owner's words:** "Every feature branch should be reviewed by a review agent." Open point: "Is code diff review
needed by AI or human?"

**Function:** an independent reviewer on a different model than the coder (preferably another company's), with a fresh context. It checks the
group's diff against the Charter criteria and the anti-slop rules. A blocking finding needs evidence, and blocking
findings get one fix round. It also checks that the group hasn't drifted from the Charter's goal and scope, even when
all tests pass (owner, 2026-12-11), and raises "the owner should read this" flags. After its own review it gets the
coder's list of decisions and checks them against the Charter and the plan (owner, 2026-12-11). It also sees the test
results the runner measured itself, never the coder's claim (owner, 2026-12-13).

**Decided:** AI reviews every change. The owner reads a diff only when it's flagged:
- it touches sensitive paths (auth, secrets/config, migrations, CI, guard-protected files);
- it's larger than about 300 lines or about 10 files;
- the reviewer left a blocking finding unresolved, or the coder hit max rounds.

**Open:** see [phase 4b](roadmap/phase-4b-planitarium-to-assembler.md).

### Block 11: Integrate (added) · stage **Assembler**

**Why added:** with one branch per task group, the groups have to come together and be tested as a whole before a
single PR. This also answers the owner's open point "where do the unit, smoke and end-to-end tests happen?".

**Function:**
1. merges the group branches into the change's integration branch;
2. resolves conflicts once or parks;
3. runs the full suite plus end-to-end tests;
4. confirms every acceptance criterion has its test, passing.

**Decided:** end-to-end tests run here once; CI re-runs everything on the PR.
**Open:** merge method, conflicts, roll-back. See [phase 4b](roadmap/phase-4b-planitarium-to-assembler.md).

### Block 12: PR + CI · stage **Gatekeeper**

**Owner's words:** "PR should be opened. I am not sure the needed sub-process, we have to clarify it."

**Function:** opens one PR from the integration branch to `main`. The PR body is written for a non-coder:
1. what changed and why;
2. criteria ✓ with their tests;
3. read-this flags;
4. reviewer findings;
5. a demo script;
6. token stats.

The runner watches CI and gives the builder up to 2 fix rounds, then parks. The owner's comments on the PR send it
back for rework (only the owner's account may direct the builder).

**Decided:** the PR contents and the 2 CI fix rounds.
**Open:** body layout, docs and release handling, CI watching. See [phase 5](roadmap/phase-5-gatekeeper.md).

### Block 13: Merge to main · stage **Gatekeeper**

**Owner's words:** "The last step is the merge into main."

**Function:** the owner merges, and SteerMe never does. After the merge the runner cleans up the branches and
worktrees and marks the change merged. `main` is protected: PR required, green CI, no force push, no admin bypass.

### Block 14: Learn (added) · stage **Sage**

**Why added:** the owner wants prompts to be optimizable and wants statistics. Something must close the loop.

**Function:** after a merge, it writes a short summary, the decisions and any real lessons to AIMEMS as drafts.
`steer learn` reads the metrics, points at bottlenecks and drafts prompt or persona changes for the owner to
approve. Nothing changes by itself.

**Open:** see [phase 8](roadmap/phase-8-parallel-and-sage.md).

---

### Spike (separate node, added 2026-12-10) · stage *to be named*

**Owner's words:** "I think we need maybe for spike session another function or a different separated node in the
pipeline, … a time-boxed research activity, where we explore and research and prototyping. I can imagine a
whiteboard session with devils advocate or with an llm council." "We can keep the not sure yet, but the spike
situation should be planned separately."

**Function:** answers a question before any change is planned: is it possible, which option, what would it take.
Research lanes, a check of their claims, a whiteboard session with the owner, optionally a council and a throwaway
prototype. It ends in a decision note, never in merged code.

**Not the same as "not sure yet":** that type is for "I don't know *what* I want" and is shaped into a Charter. A
spike is for "I know what, but not whether or how".

**Open:** name, time box, order inside, prototypes, whiteboard, output. See
[phase 7](roadmap/phase-7-optional-layers.md).

## 4. Cross-cutting: applies to every block

### Personas, providers, models, effort, roles

**Owner's words:**
- "I can imagine that I can choose a provider (like CLI, OpenCode, OpenRouter, API key, or anything from RouteMe
  Hub), a model, an effort level and a role. I also want to have predefined personas, and behind them the above
  things are already defined."
- "There should be roles which can define if the given agent shall modify files or not."

**Function:** every stage runs as a **persona**: a tool, model, effort and role. The stage brings its own
prompt. Each stage has a default persona; a project can change it, the Initial Prompt can override it for one change,
and the owner can switch it at any stop for a stage that hasn't started.

**Decided:**
- **Permissions:** read-only / edit (own worktree, run tests) / git (commit and push own branch);
- **Effort:** low/medium/high/max, translated per provider;
- **Fallback:** one named fallback on a quota or outage error;
- **Starting personas:**
  - `fast-cheap`;
  - `deep-planner`;
  - `builder` (the only editor);
  - `careful-reviewer` (a different model from builder).

  Others are added with their layers. Plain role separation was chosen over personality-flavoured agents, because
  the research supports the first and hasn't proven the second.

**Open:** see [phase 2](roadmap/phase-2-personas.md).

### Anti-AI-slop rules

**Owner's words:** "There should also be skills or rules which help avoid AI slop."

**Function:** a short rules file included in every prompt, plus one UI rule for projects with a user interface. Each
rule says what a script checks and what the reviewer judges:
[the rules](research/2026-12-08-rule-checks.md).

See [phase 2](roadmap/phase-2-personas.md).

### Spec-driven and hexagonal development

**Owner's words:** "I think spec-driven development is needed. Furthermore I have read something about hexagon or
hex… something development."

**Function:**
- **Spec-driven:** the Charter (block 6) is the contract, and each criterion names its test.
- **Hexagonal ("ports and adapters"):** core logic is kept apart from files, network, UI and databases. Agents can
  then change and test small parts safely. It's a planner and coder guideline that the reviewer checks, not a hard
  gate.

See [phase 4b](roadmap/phase-4b-planitarium-to-assembler.md).

### Statistics

**Owner's words:**
- "It is also important to have statistics. Mostly I want token statistics (per turn, phase, session, project).
  Also interested in input, output and cached token quantity. I want to know how many human interventions were
  needed. How many retries were needed."
- "I am interested in token efficiency. Using AI tools costs tokens, and tokens cost money. I want to see the
  bottlenecks, where we spend most of the tokens."
- "Human minutes are also important, I am not sure how we should measure it. The first-pass success rate and the
  number of retries are also needed."
- "How many turns were needed, and which provider-model-effort-role combination was involved in the given turn.
  That way I can see the bottleneck, for example the given provider's agent takes 2× more turns to run the same
  task."
- "I also want to see the TPS, TTFT and total seconds of a run."

**Function:** one row per agent call, holding:
- the persona (provider, model, effort, role), the phase and the task;
- tokens: input, output, cache-read, cache-write;
- turns, time to first token, tokens per second and seconds;
- the outcome.

Everything rolls up per phase, session, change and project, and personas can be compared on the same kind of task.
Human interventions are counted by type, along with how long the pipeline waited for the owner.

**First-pass success:**
- a task: green tests and no blocking review finding in round 1;
- a change: merged with no parks and no CI fix rounds.

**Decided:** tokens only for now; money and subscription handling come later. See [phase 1](roadmap/phase-1-store.md),
[phase 2](roadmap/phase-2-personas.md) and [phase 6](roadmap/phase-6-progress-page.md).

### Tracking and progress view

**Owner's words:** "I do not want to have everything on GitHub. I want it mostly locally… a SQLite or Postgres DB
for tracking… I want to see the progress like a DAG graph in Airflow." Earlier: "I do not see the workflow at all.
I miss the whole workflow and the current progress."

**Function:**
- a local SQLite store holds every change, task, call and intervention;
- a local page shows each change as a graph of its stages, coloured by state, next to the metrics dashboard;
- `steer stats` gives quick totals in the terminal.

See [phase 1](roadmap/phase-1-store.md) and [phase 6](roadmap/phase-6-progress-page.md).

### Storage of artifacts

**Owner's words:** "It is also an important question where the plans should be stored, in AIMEMS or in project
folders." On the workshop: "maybe a summary of that, or store the ideas in AIMEMS or in some kind of files".

**Decided:** working artifacts live in the project repo, committed with the change:
- Initial Prompt, Prompt Factory (with triage), Agent Workshop, Devil's Advocate, Charter, Planitarium plan;
- tasks and result blocks.

Durable knowledge goes to AIMEMS after the merge: summaries, decisions and lessons.

---

## 5. Use cases the pipeline must cover

| Use case | How the pipeline handles it | Status |
|---|---|---|
| Small bug fix | Bug Initial Prompt → Prompt Factory (S, low risk) skips the Agent Workshop, Devil's Advocate and council → short Charter (you approve) → plan (you approve) → one task group → Gatekeeper | phase 3–5 |
| New feature in an existing project | Feature Initial Prompt → Prompt Factory → optional Devil's Advocate → Charter → Planitarium → several task groups → Assembler → Gatekeeper | phase 3–5 |
| "I don't know exactly what I want" | Not-sure-yet Initial Prompt → Agent Workshop → Devil's Advocate → Charter | phase 7 |
| Maintenance (refactor, library update, docs) | Maintenance Initial Prompt → Prompt Factory → Charter criteria say what must keep working | phase 3 |
| "I know what I want, but not whether or how" | Spike: research lanes → checked summary → whiteboard session with Devil's Advocate (or council) → optional prototype → decision note; a "go" starts a normal change | phase 7 |
| Design gap | Design-gap Initial Prompt → Prompt Factory decides the layers → Charter criteria describe the wanted behaviour | phase 3 |
| Big or risky change | The Prompt Factory sets size L / high risk → Planitarium council on → the owner reads the diff when it's flagged | phase 4b, 7 |
| Brand-new project from scratch | `steer init <name>` creates the folder, a private GitHub repo, a starter `.steer.yaml` and a first commit; the first `steer new` then asks the stack as a real gap. CI template in phase 5, protected `main` in phase 9 | phase 3, 5, 9 |
| A whole product from an idea (e.g. a 3D game) | An outer workflow turns the idea into an ordered list of changes; each one goes through this pipeline | phase 10 |
| Use another model or provider | Change the persona in `personas.yaml` or override it on the Initial Prompt; the metrics compare the result | phase 2 |
| LLM council plan | Two planners on different vendors + a neutral judge | phase 7 |
| Work over many sessions | Task groups + result blocks + the local store keep the state | phase 1, 4b |
| See progress and costs | Local DAG page + metrics dashboard + `steer stats` | phase 1, 6 |

## 6. Still open across the pipeline

- Money cost and subscription handling (deferred; raise in phase 6 with real token numbers).
- Starting a change from a GitHub issue (`steer new --from-issue 12`): not now (owner, 2026-12-10); no phase yet.
- Which further metrics are needed ("maybe we should discuss later what kind of metrics are needed").
- **A backlog across all projects** (owner, 2026-12-11): one place for every project's todos, ideas and bugs,
  maybe Jira-like. It would feed `steer new` and take Sage's follow-ups. No phase yet; raise it at the checkpoint
  or in phase 6. Vault idea: `ideas/a-backlog-across-all-projects-todos-ideas-and-bugs-in-one-place.md`.
- Every *Discuss first* question in the phase files.
