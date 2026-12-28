# DECISION_LOG.md — Decode the Storm Experiment Log (Feeds 30% Video)

> Record **every** iteration including reverted ones! Rubric rewards Strategy & Trade-offs (`35%`) + Generalization (`20%`) + Honest Limitations (`15%`).

| # | Time | Version | Change & Plain-English Reason | `Public Final` (`0.7A+0.3M`) | `Synthetic Final` (`0.7A+0.3M`) | Crashes / NFZ / Inv | `max_wall` / `cpu` | Keep? | Key Lesson / Failure Mode |
|---|---|---|---|---:|---:|---|---:|---|---|
| 0 | `18:12` | `v0` (starter `bot.py`) | Naive greedy 1-order, fixed `<40` charge, ignores storms/NFZs/wind/blackouts/recon/relays | `151.51` (`avg 173.49`, `min 100.22`) | `<RUN BENCH>` | `36 / 0 / 0` (public total) | `0.60 ms` / `7.0 ms` | Base | `fleet_safety = 0.0` on all 4 maps! Loses `125` pts immediately + wastes battery in storms |
| 1 | `<TIME>` | `v1` | Zero-crash exact drain shield + wind comp + NFZ/storm tangent + blackout-aware charge + priority/freshness | `<FILL>` | `<FILL>` | `<FILL>` | `<FILL>` | Yes/No | `<FILL>` |
| 2 | `<TIME>` | `v2` | Multi-order batching + `SCOUT` recon sweep + `HEAVY->RUNNER/SCOUT` 0-tick relay | `<FILL>` | `<FILL>` | `<FILL>` | `<FILL>` | Yes/No | `<FILL>` |
| 3 | `<TIME>` | `v3` | `<REFINEMENT / ABLATION>` | `<FILL>` | `<FILL>` | `<FILL>` | `<FILL>` | Yes/No | `<FILL>` |

## AI Workflow Disclosure (For Final 30s of Video)
- **What AI accelerated:** `<e.g., boilerplate engine harness, synthetic private-proxy generator, debugging tangent math, chart scripts>`
- **What the team designed, verified & can explain:** `<e.g., zero-crash invariant, draft order relay insight, trade-off between delivery value vs energy efficiency, rejected ideas>`
