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
   Answer: _open_
6. **Agent access to GitHub and the PC:** a separate login, Windows user or container?
   *Rec:* needed once a project deploys on merge, uses real secrets or touches real data.
   From phase 2 (2026-12-09): the per-tool merge block matches how a command starts, so an unusually written command
   gets past it. Antigravity ran a forbidden force push despite its rule, and Codex has no per-call block
   ([results](../research/2026-12-09-read-only-agents.md#what-the-built-adapters-hold-2026-12-09)). Rerun that test
   after tool updates.
   Also from the phase 2 review: on Linux the time limit stops a process group, so a command that starts its own
   session survives it. Windows uses a job object, which was tested. Close this before agents run on Linux.
   Answer: _open_
7. **Hostile text:** web pages, repo files or issues that carry instructions for the agent.
   *Rec:* decide after the research pass.
   Answer: _open_

Related questions that stay where they are: phase 4 question 16 (secrets in notes) and 19 (deleting session files).

## Build steps (draft)

Written after the questions are answered.

## Done when

On the lab project, a planted fake key is stopped before it reaches GitHub, and the owner can read which checks are on.

## Log

- 2026-12-08: drafted during phase 2.
