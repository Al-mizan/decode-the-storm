# WAVE2_PROMPTS.md — Locked Parallel Optimization Prompts (`19:45 – 22:00`)

> **Historical prompts.** The [final plan](../FINAL_SPRINT_PLAN_V2.md#which-rules-apply) supersedes the promotion instructions below. The 40-map result is a diagnostic. Use the [paired checks](../experiments/VALIDATION.md) for research. The release stays on `46cd17b`, and both blind sets stay sealed.

> **Architecture (ADR-0001):** `submissions/team_bot.py` is the **Champion** (merged by `M1` only). Everyone experiments in isolated **Challenger** copies under `experiments/<owner>_<idea>.py`.
> **Frozen Promotion Gate (`n=40`, `base_seed=90000`):**
> - Current Champion **`v1` baseline:** **`FINAL = 528.63`** (`Avg = 548.35`, `Min = 482.64`, worst = `unseen_90035_urban_night`)
> - Diagnostics: **`crashes = 0` · `nfz = 0` · `invalid = 0` · `recon = 39/39` · `handoffs = 0` · `pad_ticks = 1,916` · `standby_ticks = 4,979` (`blocked_max = 63`) · `max_cpu = 949 ms`**
> - Every **Challenger** MUST keep **`0 / 0 / 0` crashes/NFZ/invalid** on all `17` maps + `n=40` unseen seeds, beat **`528.63`**, and stay well under `10,000 ms` CPU (`30,000 ms` cap).

---

## `M1` — Track A (Champion Integrator & Cut-Line)
```text
You are M1 (Captain / Integrator) on branch `main` (or `feat/m1-wave2`).
Read AGENTS.md, GLOSSARY.md, docs/adr/0001-isolated-challenger-promotion.md, and docs/DECISION_LOG.md.

Owned files: `docs/**`, `GLOSSARY.md`, and promotion-only merges into `submissions/team_bot.py`.
DO NOT touch `experiments/**`, `tools/**`, `synthetic_scenarios/**`, `skyfleet/**`, or `scenarios/**`.

Tasks:
1. Promote winning Challenger levers from `experiments/*.py` ONE AT A TIME into `submissions/team_bot.py` only after verifying:
   - `python3 run.py --bot submissions/team_bot.py --check --all` (PASS, deterministic)
   - `python3 tools/bench.py --bot submissions/team_bot.py --tag v2_check --suite all` (`0/0/0`)
   - `python3 tools/sweep.py --bot submissions/team_bot.py --seeds 40 --base-seed 90000` (`> 528.63`, `0/0/0`)
2. Log every promoted AND rejected Challenger row in `docs/DECISION_LOG.md`.
3. Enforce hard cut-line at `20:55`: cut `d2_relay.py` if `< +10` pts on `n=40` unseen or if it drops `Min`.
4. Freeze code at `22:00` and run `python3 tools/pack.py --bot submissions/team_bot.py --team-code DD-2026-E1056459 --verify`.
```

---

## `M2` — Track B (Diagnostics, Worst-Case Maps & Anti-Overfit Stability)
```text
You are M2 (Diagnostics & Robustness) on branch `feat/m2-wave2`.
Read AGENTS.md, GLOSSARY.md, and docs/adr/0001-isolated-challenger-promotion.md.

Owned files: `tools/**`, `synthetic_scenarios/**`, `scripts/**`.
DO NOT touch `submissions/team_bot.py`, `experiments/**`, `docs/**`, `skyfleet/**`, or `scenarios/**`.

Tasks:
1. Build `tools/profile_bot.py` inspecting `runs/qa/worst_scenario.json` (`unseen_90035_urban_night`, score `482.64`) and the 17-map suite: pinpoint WHY `standby_ticks = 4,979` (`blocked_max = 63`!) and `pad_ticks = 1,916` (`pad_max = 15`!) happen (outage-locked drones? battery < launch margin? no reachable local orders?).
2. Add a `--perturb` / parameter-sensitivity script (`tools/sensitivity.py`) verifying `±20%` tweaks on key constants (`MIN_RATE`, `HORIZON`, `LAUNCH_MARGIN`, `ENDGAME`) do not collapse `n=40` unseen score (anti-overfit gate).
3. Add 2–3 new synthetic maps mirroring the worst unseen archetypes (`unseen_90035_urban_night`, `unseen_90029_urban_night`, `unseen_90021_mountain_frontier`).
Verify: `PYTHONPATH=. python3 -m unittest scripts.test_m2 && python3 tools/bench.py --bot submissions/team_bot.py --suite all`.
```

---

## `M3` — Track C (Core P1 Algorithm Challengers in `experiments/`)
```text
You are M3 (Algorithm Challengers) on branch `exp/m3-wave2`.
Read AGENTS.md, GLOSSARY.md, docs/adr/0001-isolated-challenger-promotion.md, and submissions/team_bot.py.

Owned files: `experiments/c1_bundles.py`, `experiments/c2_auction.py`, `experiments/c3_recon_detour.py`.
DO NOT edit `submissions/team_bot.py`, `tools/**`, `docs/**`, `skyfleet/**`, or `scenarios/**`.

Start each Challenger from `cp submissions/team_bot.py experiments/<name>.py` and change ONE lever per file:
- **`c1_bundles.py`:** Extend `candidates()` from singles/pairs to 3–4 stop sector bundles (especially for `HEAVY` 16 kg / `RUNNER` 7.5 kg) with compact stop-order check (deadline/nearest-neighbor + 2-opt for <=4 stops).
- **`c2_auction.py`:** Replace single-pass greedy `decide()` assignment (`SCOUT -> RUNNER -> HEAVY`) with a Global Value Auction across all free drones & candidate routes (preventing fast drones from stealing close orders or stranding CRITICAL cargo).
- **`c3_recon_detour.py`:** Remove blind `active_tick + 12` recon wait when a `SCOUT` is free (or pre-position idle `SCOUT` before activation), plus add 2-depth storm/NFZ tangent detour in `Airspace.flight()`.

Benchmark EVERY Challenger identically and post the exact table:
```bash
python3 run.py --bot experiments/<name>.py --check --all
python3 tools/bench.py --bot experiments/<name>.py --tag <name> --suite all
python3 tools/sweep.py --bot experiments/<name>.py --seeds 40 --base-seed 90000
```
Promotion bar: `0/0/0` crashes/NFZ/invalid AND `FINAL > 528.63` on `n=40` unseen.
```

---

## `M4` — Track D (Specialists: Blackout/Standby Fix, Relay & Fleet)
```text
You are M4 (Specialists & QA) on branch `exp/m4-wave2`.
Read AGENTS.md, GLOSSARY.md, docs/adr/0001-isolated-challenger-promotion.md, and submissions/team_bot.py.

Owned files: `experiments/d1_standby_charge.py`, `experiments/d2_relay.py`, `experiments/d3_fleet.py`, `runs/**`.
DO NOT edit `submissions/team_bot.py`, `tools/**`, `docs/**`, `skyfleet/**`, or `scenarios/**`.

Biggest signal from `n=40` baseline: `standby_ticks = 4,979` (`blocked_max = 63`!), `pad_ticks = 1,916` (`pad_max = 15`!), `handoffs = 0`!

Start each Challenger from `cp submissions/team_bot.py experiments/<name>.py` and change ONE lever per file:
- **`d1_standby_charge.py` (HIGHEST ROI RIGHT NOW!):** Fix standby/pad starvation:
  1. Evacuate/reposition drones off `OUTAGE` hubs even below `85%` battery when a powered hub with spare pads is safely reachable.
  2. Base `reposition()` on live `AVAILABLE` **weighted value** (not lifetime arrival count) and penalize `charge_pads` congestion.
  3. Stop over-charging to `100%` when a `CRITICAL` order is launchable now or hub blackout starts soon (`blackout_in <= 12`).
- **`d2_relay.py` (time-boxed! Cut at `20:55` if `< +10` pts on `n=40`):** Selective 0-tick `HEAVY -> RUNNER/SCOUT` Relay Handoff (`UNLOAD` at closer powered forward hub while keeping `first_loaded_tick` freshness viable).
- **`d3_fleet.py`:** Principled `select_fleet()` ablation across `n=40` unseen (pad capacity, wind/storm intensity, hub count, budget tiers — never public-only!).

Benchmark EVERY Challenger identically:
```bash
python3 run.py --bot experiments/<name>.py --check --all
python3 tools/bench.py --bot experiments/<name>.py --tag <name> --suite all
python3 tools/sweep.py --bot experiments/<name>.py --seeds 40 --base-seed 90000
```
Promotion bar: `0/0/0` crashes/NFZ/invalid AND `FINAL > 528.63` on `n=40` unseen.
```
