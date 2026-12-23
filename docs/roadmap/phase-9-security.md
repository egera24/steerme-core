# Phase 9: Security

**Status:** not started · **Depends on:** 5 · **Blocks:** secrets · CI and GitHub checks · what agents can reach

Numbered 9 so the other phases keep their numbers. Proposed order: after phase 5 and **before** the trial on a real
project.

## Goal

A leaked password or API key is blocked or caught before it does harm, and the limits on what agents can reach are
chosen on purpose.

## Already decided

- Security gets its own phase, including better secret checks in CI and built-in checks on GitHub (owner, 2026-12-08).
- No secrets in prompts, comments, logs or the database (RULES.md #7).

## Known today (2026-12-08)

- steerme-core and agent-delivery-lab are public, so anything pushed on any branch is published at once.
- GitHub push protection (blocks many pushed keys) is off on steerme-core and on for the lab.
- Neither repo has CI secrets or deployments; both CI files only run checks.
- The owner's `gh` login has the `repo` scope, which agents on this PC can reach.
- Agent session files hold everything an agent read and printed
  ([lifecycle report](../research/2026-12-08-session-lifecycle.md)).

## Discuss first

Start with a research pass: current tools and GitHub features, and what is free for public and private repos.

1. **GitHub's built-in checks:** which are switched on for every project SteerMe works on?
   *Rec:* secret scanning with push protection first; SteerMe says so before a run if it is off.
   Done ahead of this phase (2026-12-11, owner, from the [design-gaps research](../research/2026-12-10-design-gaps.md)):
   secret scanning + push protection on for `steerme-core` (it was off; `agent-delivery-lab` already had both), and
   `main` of `agent-delivery-lab` protected: PR required, the `ci` check must pass, admins included, no force push, no
   deletion. Still open here: the rule for every new project and SteerMe's check before a run.
   Answer: _open_
2. **Before the push:** should SteerMe scan for keys itself, since CI runs after the code is already public?
   *Rec:* yes, one scanner, run before every push and again in CI.
   Answer: _open_
3. **CI checks:** beyond secrets, dependency and code scanning?
   *Rec:* decide after the research pass.
   Answer: _open_
4. **A key leaked anyway:** what happens?
   *Rec:* a short written routine: replace the key first, then clean up.
   Answer: _open_
5. **What agents can read:** environment variables, `.env` files, stored logins, session files.
   *Rec:* give agent calls only the environment they need.
   From phase 3 (2026-12-11): both research lanes rank this first and cheapest (hours): an explicit allowlist at
   the one place agents start (`proc.run`), keeping the folders the CLI logins use, plus a test that a planted fake
   token never reaches an agent. Incidents: the Nx "s1ngularity" malware and Microsoft's Claude Code Action test
   ([design-gaps research](../research/2026-12-10-design-gaps.md)). The owner kept it here rather than in phase 3.
   Also from phase 3 (2026-12-11): agents keep the owner's full setup (plugins, skills, connected services), so they
   can reach every connected service. One lane proposed an isolated setup per call; that would also hide the files the
   CLI logins live in, so subscription logins need a plan first. The owner kept the full setup for now.
   Answer: _open_
6. **Agent access to GitHub and the PC:** a separate login, Windows user or container?
   *Rec:* needed once a project deploys on merge, uses real secrets or touches real data.
   From phase 2 (2026-12-09): the per-tool merge block matches how a command starts, so an unusually written command
   gets past it. Antigravity ran a forbidden force push despite its rule, and Codex has no per-call block
   ([results](../research/2026-12-09-read-only-agents.md#what-the-built-adapters-hold-2026-12-09)). Rerun that test
   after tool updates.
   Also from the phase 2 review: on Linux the time limit stops a process group, so a command that starts its own
   session survives it. Windows uses a job object, which was tested. Close this before agents run on Linux.
   From phase 3 (2026-12-11, moved here by the owner): both lanes of the
   [design-gaps research](../research/2026-12-10-design-gaps.md) say agents should hold **no GitHub credentials**:
   the runner, as plain code, pushes and opens PRs with a fine-grained token limited to one repo (no merge, no
   admin). Today the owner's `gh` login is a file any agent with commands can read, so this needs question 5 (the
   environment allowlist) or a sandbox. Sandbox options from the research: Docker Sandboxes (`sbx`, one small VM per
   agent, credentials added outside the VM; Claude Code, Codex and OpenCode, not Antigravity), or WSL2 for Claude
   Code plus Codex's own Windows sandbox. Reopens "no separate login" (DECISIONS, 2026-12-08). See [phase 4b](phase-4b-planitarium-to-assembler.md) question 20.
   From phase 2 (2026-12-12): the reviewer now runs on Gemini through Antigravity, which Docker Sandboxes doesn't offer, so
   check this choice against the reviewer first.
   Answer: _open_
7. **Hostile text:** web pages, repo files or issues that carry instructions for the agent.
   *Rec:* decide after the research pass.
   Answer: _open_

8. **Keeping agents away from `main`: a wider analysis** (asked by the owner, 2026-12-09, after the phase 2 review).
   Blocking command texts one by one is not enough: three Codex checks of pull request 3 each found another way.
   The latest, still open, is a plain `git push` while the folder is on `main`.
   To analyse: what actually stops an agent from merging, force pushing or pushing to `main`, across all four tools.
   Compare command rules, checks the runner makes itself, GitHub's branch protection and rules, a login with less
   access, and a separate Windows user or container. Say what each stops, what it costs and what remains open.
   *Rec:* run this before [phase 4b](phase-4b-planitarium-to-assembler.md) builds the first agent that can push, not only when phase 9 starts.
   Answer: _open_
9. **Protecting `main` on a new project** (added 2026-12-10 from phase 3, question 15): `steer init` (built in
   phase 3) creates the GitHub repo. Which protection does it switch on for `main` (required review and checks, no
   force push), and with which login?
   *Rec:* settle it together with question 8; `steer init` then applies the same rules to every new repo.
   Answer: _open_

10. **The PC freezes, or an agent does real damage** (idea from the owner, 2026-12-12; to discuss). With heavy work such as
    video editing, building a game or testing ComfyUI workflows, Windows can run out of resources and freeze until the
    owner loses all control. More widely: an autonomous system can cause severe damage and behave unpredictably.

    Known today:
    - The PC has 32 GB of memory and a 16 GB graphics card (knowledge base, 2026-12-06).
    - SteerMe limits time and stops everything a call started (phase 2). Nothing limits memory, graphics memory, processor
      or disk space; the watchdog only logs CPU ([phase 4a](phase-4a-live-harness.md), question 8).
    - A program that was already running, such as the ComfyUI server, isn't part of the call. Stopping the agent doesn't
      stop the job it gave that program.
    - On a frozen PC, SteerMe and its watchdog may freeze too, so a guard has to act before that point.

    To discuss:
    - **Prevent:** a check of free memory, graphics memory and disk before a heavy step; one heavy job at a time; lower
      priority and a memory limit for what an agent starts; some resources always kept free for the owner.
    - **Notice and stop:** at which level to warn, pause or stop; one emergency stop that also reaches outside programs.
    - **Recover:** after a forced restart, how SteerMe finds the last safe point, and that nothing restarts by itself.
    - **Damage beyond a freeze:** deleted or overwritten files outside the project, a full disk, changed system settings,
      runaway use of paid services. Which actions always need the owner's yes?
    - **Unpredictable results:** the same task can end differently each time. Which heavy steps need a small trial first?
    - **Where:** heavy projects on this PC, in a closed environment with fixed limits (question 6), or on another machine?

    *Rec:* discuss before the trial; until this is settled, the trial project is not one with heavy jobs. Start with a
    research pass on what Windows can really limit, graphics memory above all.
    Answer: _open_

Related questions that stay where they are: [phase 4b](phase-4b-planitarium-to-assembler.md) question 16 (secrets in notes) and [phase 4c](phase-4c-replanning-and-exam.md) question 9 (deleting session files).

## Build steps (draft)

Written after the questions are answered.

## Done when

On the lab project, a planted fake key is stopped before it reaches GitHub, and the owner can read which checks are on.

## Log

- 2026-12-08: drafted during phase 2.
- 2026-12-12: question 10 added (owner's idea): the PC freezing, and severe damage by an autonomous system.
