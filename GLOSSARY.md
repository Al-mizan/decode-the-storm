# Decode the Storm — Domain & Optimization Glossary

Shared vocabulary for our four-member team (`M1–M4`) optimizing the single-file `SkyFleetController` (`DD-2026-E1056459.py`) under the **Decode the Storm** Engine `2.1.0` rules.

## Simulation & Scoring

**Draft Order**:
The exact index order returned by `select_fleet`, which fixes drone tick-execution order (`D01_*`, `D02_*`, ...). Placing `HEAVY` before `RUNNER` and `SCOUT` permits a same-tick **Relay Handoff**.
_Avoid_: Spawn order, fleet list order

**Origin Hub**:
The immutable hub (`origin_hub_id`) where an order spawned. `energy_efficiency` always measures useful work from the **Origin Hub** to the drop point, even after a **Relay Handoff**.
_Avoid_: Pickup hub, current hub

**First Loaded Tick**:
The immutable tick (`first_loaded_tick`) when a perishable order was first loaded onto any drone. Freshness decay continues uninterrupted across unloads and **Relay Handoffs**.
_Avoid_: Last pickup tick, transit start

**Grace Window**:
The interval strictly after `deadline_tick` and at or before `expire_tick`. Delivering inside the **Grace Window** awards 50% of freshness-adjusted `delivery_value`, zero `ontime_sla`, and zero `early_bonus`.
_Avoid_: Late window, overtime

**Early Bonus**:
The uncapped score component (up to `+60.0` above `1000`) earned by delivering `CRITICAL` or `URGENT` orders before `deadline_tick`.
_Avoid_: Speed bonus

**Recon Zone**:
A map zone holding hidden orders whose value already counts in the scoring denominator. Triggering a scan depends on the drone's `sensor_radius` (not the zone's display radius).
_Avoid_: Fog zone, radar zone

**Zero-Crash Invariant**:
The mandatory safety rule forbidding any committed `MOVE` or airborne `DELIVER` unless battery covers the exact simulated drain plus a verified return leg to a reachable hub (including the anti-kamikaze airborne delivery check).
_Avoid_: Battery buffer

## Wave 2 Parallel Optimization

**Champion**:
The single verified, always-green controller stored in `submissions/team_bot.py` (`0` crashes, `0` NFZ violations, `0` invalid actions).
_Avoid_: Main bot, prod bot

**Challenger**:
An isolated experimental controller copy stored in `experiments/<name>.py` implementing one testable optimization hypothesis without editing the **Champion**.
_Avoid_: Fork bot, scratch bot

**Promotion Gate**:
The hard acceptance bar required before copying a **Challenger** change into the **Champion**: `0/0/0` crashes/NFZ/invalid across all `17` benchmark maps plus the frozen `n=40` unseen-seed panel, a strict lift in unseen `0.70 × Avg + 0.30 × Min`, and CPU safely inside judging limits.
_Avoid_: Vibe check, public-score check

**Global Value Auction**:
Assigning `(drone, multi-stop route)` pairs simultaneously across all free drones by expected value margin, instead of greedy one-drone-at-a-time turn-taking.
_Avoid_: Greedy dispatch

**Relay Handoff**:
A `HEAVY` drone unloading a cluster of orders at a closer powered forward hub so a faster `RUNNER` or `SCOUT` (ordered later in **Draft Order**) loads and delivers them on the same tick without resetting **First Loaded Tick**.
_Avoid_: Drop-off transfer, mid-route swap
