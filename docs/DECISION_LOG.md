# DECISION_LOG.md — Decode the Storm Experiment Log (Feeds 30% Video)

> Record **every** iteration including reverted ones! Video rubric rewards Strategy & Trade-offs (`35%`) + Replay Walkthrough (`30%`) + Generalization (`20%`) + Honest Limitations (`15%`).

## 1. Version Scoreboard (`Final = 0.70 × Avg + 0.30 × Min`)

| # | Time | Version | Change & Plain-English Reason | `Public Final` (4 maps) | `Synthetic Final` (8 maps) | `Adversarial Final` (3 maps) | `Unseen Sweep` (`n=5`) | Crashes / NFZ / Inv (`pub`+`syn`+`adv`) | Max CPU / Wall | Keep? | Key Lesson / Failure Mode |
|---|---|---|---|---:|---:|---:|---:|---|---:|---|---|
| 0 | `18:37` | `v0` (`bot.py` starter, PR #5 `M2` suite) | Naive greedy 1-order, fixed `<40` charge, ignores storms/NFZs/wind/blackouts/recon/relays | **`151.51`** (`avg 173.49`, `min 100.22`) | **`98.55`** (`avg 117.64`, `min 54.00`) | **`56.75`** (`avg 65.50`, `min 36.34`) | **`87.14`** (`avg 92.12`, `min 75.52`) | `120 / 85 / 0` | `4.3 ms` / `0.178 ms` | Base | `fleet_safety = 0.0` on every map! `120` crashes & `85` NFZ hits throw away huge points immediately *(note: `M2` PR #5 hardened synthetic/adv maps)* |
| 1 | `<TIME>` | `v1` | Adaptive `HEAVY→RUNNER→SCOUT` draft, exact drain zero-crash shield, wind comp, tangent NFZ/storm detour, blackout/pad charge, priority/freshness scoring | `<FILL>` | `<FILL>` | `<FILL>` | `<FILL>` | `<FILL>` | `<FILL>` | Yes/No | `<FILL>` |
| 2 | `<TIME>` | `v2` | Multi-order batching + `SCOUT` edge-graze recon sweep + `HEAVY→RUNNER/SCOUT` 0-tick relay | `<FILL>` | `<FILL>` | `<FILL>` | `<FILL>` | `<FILL>` | `<FILL>` | Yes/No | `<FILL>` |
| 3 | `<TIME>` | `v3` | Worst-map (`Min`) hardening & ablation tuning (cut brittle rules) | `<FILL>` | `<FILL>` | `<FILL>` | `<FILL>` | `<FILL>` | `<FILL>` | Yes/No | `<FILL>` |

## 2. Public Baseline Per-Map Reference (`v0` = `bot.py`)
- `pub_01_valley_ops`: `200.95` (`deliv 28/145`, `crashes 9`, `safe 0.0`)
- `pub_02_gale_corridor`: `176.90` (`deliv 26/155`, `recon 1/1`, `crashes 8`, `safe 0.0`)
- `pub_03_cold_chain_surge`: `215.88` (`deliv 38/160`, `recon 1/1`, `crashes 9`, `safe 0.0`)
- `pub_04_frontier_relay`: `100.22` (`deliv 15/145`, `recon 1/1`, `crashes 10`, `safe 0.0`) ← **worst public map (`Min` = 30%!)**

## 3. Rejected / Reverted Ideas (Proves Judgment & Anti-Overfit!)
- `<LOG EVERY REJECTED EXPERIMENT: what you tried, why it looked promising, why synthetic Min rejected it>`

## 4. AI Workflow Disclosure (Final 30s of Video)
- **What AI accelerated:** Fork harness setup (`tools/{bench,stress_gen,sweep,visualize,pack}.py`), AST/physics reference extraction, debugging tangent/wind math, chart generation.
- **What the team designed, verified & can explain:** `<fill as v1/v2 land — e.g., zero-crash invariant, draft-order 0-tick relay insight, batching trade-offs, worst-map ablations>`
