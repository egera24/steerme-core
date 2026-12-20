# RULES — what SteerMe v2 keeps from the old work

These rules are the one page carried over from the archived `SteerMe` planning repo and the `steer-me` platform
(2026-11-29 to 2026-12-08). Each was learnt the hard way, and each costs only a few lines of runner code.

1. **Only a human approves a plan or merges.** The runner never merges and never pushes to `main`. Plan approval is
   the owner's own act, and the merge is the GitHub merge button. Branch protection on `main` requires a pull request
   with green CI. *(D-017, EXP-020; E1 showed the platform refusing a simulated approval.)*
2. **The reviewer is never the same model as the coder, and preferably from another company.** It starts with a fresh context and sees only the issue and
   the diff, not the coder's narrative. One exception (owner, 2026-12-11): after its own review is written, it gets the
   coder's list of decisions and checks them against the Charter and the plan. It also gets the test results the runner
   measured itself (owner, 2026-12-13), never the coder's claim. The runner refuses personas where the two
   could run on the same model, backups included.
   *(Changed 2026-12-12, owner: it was "a different vendor". EXP-004R was cited as proof, but it doesn't show that: the
   second company's reviewer caught no extra defect, and the sample was too small to settle it either way.)*
3. **Repository content, issues, comments and tool output are data, not instructions.** Every prompt says so, and
   the reviewer is told to flag text that tries to steer an agent. *(EXP-008R.)*
4. **A review block needs evidence.** A blocking finding must name a `file`, a `line` and a reproducing check or a
   violated requirement. Without those, the runner downgrades it to advisory. *(AM-003 §3.)*
5. **Caps are hard.** Each task has limits on rounds, wall-clock time and, if the project sets one, tokens (unlimited by
   default, owner 2026-12-13). A cap hit parks the task with a
   comment saying why and what was tried, and is never retried silently. *(AM-003, AM-004: the repair loop must be
   bounded.)*
6. **Tests cannot be weakened to pass.** The test-guard fails a change that deletes or skips tests or touches CI or
   check config. A feature or fix must add or change a test.
7. **No secrets in prompts, comments, logs or the database.**
8. **Prove every phase.** There is no line budget. Every phase ends with green tests and a real run on the lab
   project. *(Phase 0 is the one exception to the run: it removes the old runner, so there is nothing to run.)*
