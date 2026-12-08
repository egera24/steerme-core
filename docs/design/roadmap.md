# SteerMe v1 — roadmap

The approved plan is the source; this is the phase map the kit and the first project use. Estimates are revised at every gate.

## Stages

| Stage | SteerMe | PulseDeck (first project) | Gate |
|---|---|---|---|
| **S0 — kernel** (4 sessions) | D-079; schemas/templates/prompts; CLI; `steer-gate`; lane configs; dry run | Repo scaffold via `steer init`; sensor spikes (PDH/GPU/LHM Basic+Full, PresentMon, iGPU LUID) | A dry-run task traverses every state; the owner answers "what's next / blocked / needs me / cost" from one screen |
| **S1 — pilot** (~24 sessions) | Pilot on PulseDeck P0–P4; baseline 10 tasks; v0.2 | P0–P4: sensor inventory, Basic collector, shell/dashboard, processes, history v0.1 | v0.1 demo; first-pass ≥70%; owner minutes ≤15/task; no unredacted evidence |
| **S2 — reuse/security/cost** (~15 sessions) | Second project (Arrow); security/cost/SBOM; v0.5 | P5–P7: Full sensors/service hardening, FPS/sessions, overlay + compatibility | Second project needs no forked kit; security review no open blocker; overlay rows dated |
| **S3 — stable/release** (~10 sessions) | v1.0: migrations, runbook, regression; archive | P8–P9: customization/spike investigation, Drive/release v1.0 | Kit upgrade migrates a live project; clean-profile restore; release checklist |

**Session math:** ~4 kit + ~42 PulseDeck build/verify = ~46 build sessions; with reviews/planning/retros ≈ 100–130 agent sessions. At 2–3 sessions/week, roughly 12–20 weeks. The plan does not promise 37 sessions; the estimate is revised at every gate.

## PulseDeck phase map

| Phase | Goal | Key deliverables | Gate |
|---|---|---|---|
| P0 | Foundations + sensor spikes | Repo via `steer init`, CI, `packages.lock.json`, sensor inventory, PresentMon spike | Inventory committed; RX 7800 XT selected; FPS setup documented |
| P1 | Contracts + Collector Basic | Contracts, scheduler/ring buffer, PDH CPU/RAM/disk/net, GPU engines/memory, LHM GPU sensors, pipe, perf harness | 60 min soak: no leak, CPU ≤1%, values ±3% of Task Manager |
| P2 | Shell + Dashboard | Shell/theme/tray, cards, templates, DPI/HC | `wui` navigation; 100/150/200% DPI; no AI-slop findings |
| P3 | Processes | App grouping, details, signature cache, per-process GPU/VRAM | 400 processes, 60 fps scroll, CPU ≤1% added |
| P4 | History → v0.1 | Storage, rollups, retention, History, "what was running", portable ZIP | Kill -9: DB opens, ≤5 s lost; 24 h size within ±50% |
| P5 | Full sensors | Privileged sensor service, PawnIO consent, NVMe SMART, ETW per-process net/disk, Safe Gaming Mode | Basic↔Full without data loss; service security review; driver-state chip |
| P6 | FPS + Sessions | PresentMon source, game detection, sessions, 1%/0.1% lows, frame-time graph | Lows match reference on the same CSV; a real game produces a session |
| P7 | Overlay + compatibility | Compact HUD, profiles, hotkey, fullscreen detection, compatibility matrix | Rows for Siege/DBD/GTA V + one borderless title; N≥5 paired runs, ΔFPS ≤1%, Δ1% low ≤2% |
| P8 | Customization + spike investigation | Layout editor, color rules, formula builder, Sensors tree, context pane, event correlation | Owner builds a card/formula; 5 scripted spikes explained |
| P9 | Google Drive + release v1.0 | OAuth/Drive backup/restore, installer, docs, SmartScreen, a11y, SBOM/attestation | Clean-profile restore; installer upgrade; release checklist |

## Owner gates

Each gate produces a one-page decision packet: demo, pass/fail criteria, metrics delta, cost/sessions, risks, decision requested. The owner signs; the phase closes or is replanned. No phase skip.

## Links

- Approved plan: `../../../_review_2026-12-08/STEERME-PLAN-v2.md` (the narrative; this file is the kit's phase map).
- Architecture: `../architecture.md`.
- Disposition: `../adr/0001-disposition-of-existing-steerme.md`.
