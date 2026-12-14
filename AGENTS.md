# AGENTS.md: working on steerme-core

steerme-core is being rebuilt **phase by phase**. Before any work in this repo:

1. Read [`docs/roadmap/README.md`](docs/roadmap/README.md): the phase status table and the **session protocol**.
2. Read [`docs/roadmap/DECISIONS.md`](docs/roadmap/DECISIONS.md): what the owner has already decided.
3. Open the phase file the owner named ("start phase N" / "continue phase N") and follow the protocol:
   discuss its open questions one at a time (recommendation first) → record the answers → refine the build steps →
   hold the whiteboard session ("whiteboard phase N") → build on `phase/<N>-<slug>` with tests first → prove it with a lab run → log it.

The owner is a non-coder. Explain in plain words and keep answers short.

The project whiteboard is a private claude.ai artifact. Claude agents read and edit it with the artifact tools, not the
link or a browser; the how-to is at the top of `docs/roadmap/README.md`. Check its text fit with `scripts/check_whiteboard.py`.

## Hard rules

- Never merge, never push to `main`, and commit or open a PR only when the owner asks (see [RULES.md](RULES.md)).
- Don't build ahead into a later phase. Write the idea into that phase's file instead.
- Don't change a recorded decision silently. Reopen it with the owner and log the change with a date.
- No secrets in prompts, logs, the store or the docs.

## Develop

- Windows: run from an environment **outside** this folder (low-integrity folder issue, see README):
  `$env:UV_PROJECT_ENVIRONMENT = "$env:LOCALAPPDATA\steerme-runtime\venv"`.
- `uv run pytest` and `uv run ruff check .` must stay green. Tests use a real git repo and fake agents.
- Every PR is reviewed by a different vendor's AI in a fresh session before the owner merges (session protocol).
- The lab project for real runs is `egera24/agent-delivery-lab` (local clone `C:/Python Projects/AI Coding/agent-delivery-lab`).
