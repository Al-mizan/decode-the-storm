#!/usr/bin/env python3
"""Private-proxy scenario generator matching exact Decode the Storm v2.1 JSON schema.

Creates engine-valid scenarios under:
  - scenarios/synthetic/   (8 private-proxy archetypes mirroring PDF hints)
  - scenarios/adversarial/ (3 brutal edge-case stress maps)

Pure Python 3.12 stdlib. Never modifies scenarios/.
"""

from __future__ import annotations

import argparse
import json
import math
import random
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent


def _default_fleet(hubs: list[dict[str, Any]], budget: int, max_size: int = 14) -> list[dict[str, str]]:
    costs = {"SCOUT": 80, "RUNNER": 110, "HEAVY": 150}
    pattern = ["SCOUT", "RUNNER", "HEAVY"]
    out: list[dict[str, str]] = []
    spent = 0
    idx = 0
    while len(out) < max_size:
        dc = pattern[idx % 3]
        if spent + costs[dc] <= budget:
            out.append({"drone_class": dc, "home_hub": hubs[idx % len(hubs)]["id"]})
            spent += costs[dc]
            idx += 1
        elif spent + costs["SCOUT"] <= budget:
            out.append({"drone_class": "SCOUT", "home_hub": hubs[idx % len(hubs)]["id"]})
            spent += costs["SCOUT"]
            idx += 1
        else:
            break
    return out


def build_scenario(
    scen_id: str,
    name: str,
    biome: str,
    seed: int,
    *,
    budget: int = 950,
    max_fleet: int = 14,
    hub_specs: list[tuple[str, str, float, float, int]] | None = None,
    n_orders: int = 165,
    perish_prob: float = 0.35,
    heavy_prob: float = 0.25,
    crit_prob: float = 0.25,
    urgent_prob: float = 0.35,
    relay_prob: float = 0.15,
    max_wind: float = 14.0,
    n_storms: int = 1,
    n_surges: int = 1,
    n_nfzs: int = 1,
    blackout_plan: list[tuple[int, int, int]] | None = None,
    n_recon: int = 1,
    hidden_per_recon: int = 8,
    tight_deadline_mult: float = 1.0,
    late_recon: bool = False,
) -> dict[str, Any]:
    rng = random.Random(seed)
    if hub_specs is None:
        hub_specs = [
            ("H1", "North Hub", 190.0, 240.0, 2),
            ("H2", "East Hub", 800.0, 290.0, 2),
            ("H3", "South Hub", 490.0, 780.0, 2),
        ]
    hubs = [
        {"id": hid, "name": hname, "x": float(hx), "y": float(hy), "charge_pads": int(pads)}
        for hid, hname, hx, hy, pads in hub_specs
    ]

    # Wind schedule across 240 ticks
    wind_schedule = [{"tick": 0, "vx": round(rng.uniform(-max_wind * 0.7, max_wind * 0.7), 2), "vy": round(rng.uniform(-max_wind * 0.5, max_wind * 0.5), 2)}]
    for wt in (55, 110, 165):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        mag = rng.uniform(max_wind * 0.45, max_wind)
        wind_schedule.append({"tick": wt, "vx": round(math.cos(ang) * mag, 2), "vy": round(math.sin(ang) * mag, 2)})

    # Storms + surges
    storms: list[dict[str, Any]] = []
    for i in range(n_storms):
        sx = rng.uniform(280.0, 740.0)
        sy = rng.uniform(260.0, 740.0)
        vx = rng.uniform(-2.6, 2.6)
        vy = rng.uniform(-2.6, 2.6)
        if abs(vx) + abs(vy) < 1.2:
            vx = 2.0
        base_r = rng.uniform(62.0, 86.0)
        surges: list[dict[str, Any]] = []
        for j in range(n_surges):
            st = 50 + j * 70 + i * 15
            if st < 200:
                surges.append(
                    {
                        "warn_tick": max(0, st - 10),
                        "start_tick": st,
                        "end_tick": min(230, st + 48),
                        "surge_radius": round(base_r + rng.uniform(26.0, 44.0), 1),
                    }
                )
        storms.append(
            {
                "id": f"S{i+1}",
                "x": round(sx, 1),
                "y": round(sy, 1),
                "vx": round(vx, 2),
                "vy": round(vy, 2),
                "radius": round(base_r, 1),
                "surges": surges,
            }
        )

    # Dynamic NFZs (15-tick advance warning)
    nfzs: list[dict[str, Any]] = []
    for i in range(n_nfzs):
        st = 35 + i * 52
        if st > 200:
            break
        nfzs.append(
            {
                "id": f"NFZ-{i+1}",
                "x": round(rng.uniform(310.0, 690.0), 1),
                "y": round(rng.uniform(300.0, 700.0), 1),
                "radius": round(rng.uniform(68.0, 96.0), 1),
                "warn_tick": max(0, st - 15),
                "start_tick": st,
                "end_tick": min(235, st + 62),
            }
        )

    # Hub blackouts (15-tick advance warning)
    hub_blackouts: list[dict[str, Any]] = []
    if blackout_plan:
        for idx, (h_idx, st, dur) in enumerate(blackout_plan):
            hub_blackouts.append(
                {
                    "id": f"BO-{idx+1}",
                    "hub_id": hubs[h_idx % len(hubs)]["id"],
                    "warn_tick": max(0, st - 15),
                    "start_tick": st,
                    "end_tick": min(238, st + dur),
                }
            )

    # Recon zones & hidden orders
    recon_zones: list[dict[str, Any]] = []
    hidden_orders: list[dict[str, Any]] = []
    for i in range(n_recon):
        active_t = rng.randint(55, 95) if late_recon else rng.randint(12, 35)
        rz_id = f"R{i+1}"
        rz_x = round(rng.uniform(160.0, 860.0), 1)
        rz_y = round(rng.uniform(160.0, 860.0), 1)
        recon_zones.append(
            {
                "id": rz_id,
                "x": rz_x,
                "y": rz_y,
                "radius": round(rng.uniform(85.0, 125.0), 1),
                "active_tick": active_t,
                "expire_tick": min(225, active_t + 145),
            }
        )
        for j in range(hidden_per_recon):
            hub = rng.choice(hubs)
            prio = "CRITICAL" if j % 3 == 0 else ("URGENT" if j % 3 == 1 else "STANDARD")
            w = round(rng.uniform(1.4, 9.8), 1)
            ox = max(40.0, min(960.0, rz_x + rng.uniform(-160.0, 160.0)))
            oy = max(40.0, min(960.0, rz_y + rng.uniform(-160.0, 160.0)))
            rel_dl = max(18, int(round(rng.uniform(24, 46) * tight_deadline_mult)))
            perish = rng.random() < perish_prob
            hidden_orders.append(
                {
                    "id": f"HO{len(hidden_orders)+1:03d}",
                    "recon_zone_id": rz_id,
                    "x": round(ox, 1),
                    "y": round(oy, 1),
                    "hub_id": hub["id"],
                    "origin_hub_id": hub["id"],
                    "weight": w,
                    "priority": prio,
                    "rel_deadline": rel_dl,
                    "rel_expire": rel_dl + rng.randint(20, 35),
                    "base_reward": round(rng.uniform(115.0, 225.0), 1),
                    "perishable": perish,
                    "decay_rate": round(rng.uniform(0.018, 0.036), 4) if perish else 0.0,
                }
            )

    # Regular orders
    orders: list[dict[str, Any]] = []
    n_regular = max(40, n_orders - len(hidden_orders))
    for i in range(n_regular):
        ox = round(rng.uniform(45.0, 955.0), 1)
        oy = round(rng.uniform(45.0, 955.0), 1)
        closest = min(hubs, key=lambda h: math.hypot(ox - h["x"], oy - h["y"]))
        if rng.random() < relay_prob and len(hubs) >= 2:
            far_hubs = [h for h in hubs if h["id"] != closest["id"]]
            hub = max(far_hubs, key=lambda h: math.hypot(ox - h["x"], oy - h["y"]))
        else:
            hub = closest

        r = rng.random()
        if r < crit_prob:
            prio = "CRITICAL"
        elif r < crit_prob + urgent_prob:
            prio = "URGENT"
        else:
            prio = "STANDARD"

        if rng.random() < heavy_prob:
            weight = round(rng.uniform(7.6, 13.8), 1)
        else:
            weight = round(rng.uniform(1.0, 7.4), 1)

        spawn = rng.randint(0, 195)
        base_dl = rng.randint(28, 62)
        dl = max(spawn + 16, spawn + int(round(base_dl * tight_deadline_mult)))
        exp = dl + rng.randint(20, 38)
        perish = rng.random() < perish_prob
        reward = round(rng.uniform(86.0, 205.0) + (18.0 if weight > 7.5 else 0.0), 1)

        orders.append(
            {
                "id": f"O{i+1:03d}",
                "x": ox,
                "y": oy,
                "hub_id": hub["id"],
                "origin_hub_id": hub["id"],
                "weight": weight,
                "priority": prio,
                "spawn_tick": spawn,
                "deadline_tick": dl,
                "expire_tick": exp,
                "base_reward": reward,
                "perishable": perish,
                "decay_rate": round(rng.uniform(0.018, 0.038), 4) if perish else 0.0,
            }
        )

    return {
        "id": scen_id,
        "name": name,
        "biome": biome,
        "description": f"Synthetic private-proxy scenario: {name}",
        "seed": seed,
        "max_ticks": 240,
        "fleet_budget": budget,
        "max_fleet_size": max_fleet,
        "default_fleet": _default_fleet(hubs, budget, max_fleet),
        "hubs": hubs,
        "storms": storms,
        "wind_schedule": wind_schedule,
        "no_fly_zones": nfzs,
        "hub_blackouts": hub_blackouts,
        "recon_zones": recon_zones,
        "orders": orders,
        "hidden_orders": hidden_orders,
    }


def make_synthetic_suite(base_seed: int = 1000) -> list[dict[str, Any]]:
    """8 diverse private-proxy archetypes mirroring clues in Decode_the_Storm_Final_Round_Guide.pdf."""
    return [
        build_scenario("syn_01_tight_budget", "Tight Budget Valley", "valley", base_seed + 1, budget=720, n_orders=160, n_storms=1, n_nfzs=1, n_recon=1, hidden_per_recon=6),
        build_scenario("syn_02_heavy_cargo", "Heavy Cargo Freight", "mountain_frontier", base_seed + 2, budget=960, n_orders=155, heavy_prob=0.48, n_storms=1, n_nfzs=1, n_recon=1, hidden_per_recon=6),
        build_scenario("syn_03_pad_famine", "Pad Famine Urban", "urban_night", base_seed + 3, budget=950, hub_specs=[("H1", "Core", 480, 480, 1), ("H2", "West", 170, 310, 1), ("H3", "East", 820, 690, 2)], n_orders=170, n_storms=1, n_nfzs=2, blackout_plan=[(2, 85, 45)], n_recon=1, hidden_per_recon=6),
        build_scenario("syn_04_rotating_blackouts", "Rotating Blackouts", "urban_night", base_seed + 4, budget=950, hub_specs=[("H1", "Hub A", 200, 240, 2), ("H2", "Hub B", 790, 260, 2), ("H3", "Hub C", 500, 790, 2)], n_orders=175, blackout_plan=[(0, 50, 40), (1, 105, 40), (2, 160, 40)], n_storms=1, n_nfzs=1, n_recon=1, hidden_per_recon=8),
        build_scenario("syn_05_super_gale", "Super Gale Archipelago", "archipelago", base_seed + 5, budget=1000, hub_specs=[("H1", "Atoll N", 220, 200, 2), ("H2", "Atoll E", 820, 240, 2), ("H3", "Atoll W", 180, 780, 2), ("H4", "Atoll S", 810, 790, 2)], n_orders=170, max_wind=24.0, n_storms=2, n_surges=2, n_nfzs=2, n_recon=1, hidden_per_recon=6),
        build_scenario("syn_06_hub_spoke_relay", "Hub-Spoke Relay Frontier", "mountain_frontier", base_seed + 6, budget=1050, hub_specs=[("H1", "West Depot", 140, 280, 3), ("H2", "SW Depot", 160, 740, 2), ("H3", "Forward Relay", 560, 500, 2)], n_orders=165, relay_prob=0.55, n_storms=2, n_surges=1, n_nfzs=1, blackout_plan=[(2, 120, 35)], n_recon=1, hidden_per_recon=10),
        build_scenario("syn_07_cold_chain_blitz", "Cold Chain Blitz", "urban_night", base_seed + 7, budget=900, n_orders=185, perish_prob=0.68, crit_prob=0.40, urgent_prob=0.35, tight_deadline_mult=0.82, n_storms=1, n_nfzs=2, blackout_plan=[(0, 90, 40)], n_recon=1, hidden_per_recon=6),
        build_scenario("syn_08_hidden_recon_surge", "Late Hidden Recon Surge", "coastal_gale", base_seed + 8, budget=980, hub_specs=[("H1", "West", 200, 500, 3), ("H2", "North", 620, 200, 2), ("H3", "South", 660, 800, 2)], n_orders=180, max_wind=18.0, n_storms=2, n_surges=1, n_nfzs=1, n_recon=2, hidden_per_recon=8, late_recon=True),
    ]


def make_adversarial_suite(base_seed: int = 5000) -> list[dict[str, Any]]:
    """3 brutal worst-case edge maps stressing Min(private) (30% of Private Final!)."""
    return [
        build_scenario(
            "adv_01_min_budget_one_pad",
            "Minimal Budget 1-Pad Crunch",
            "urban_night",
            base_seed + 1,
            budget=560,
            hub_specs=[("H1", "West Pad", 220, 500, 1), ("H2", "East Pad", 780, 500, 1)],
            n_orders=160,
            heavy_prob=0.35,
            n_storms=2,
            n_surges=2,
            n_nfzs=2,
            blackout_plan=[(0, 80, 35)],
            n_recon=1,
            hidden_per_recon=8,
        ),
        build_scenario(
            "adv_02_nfz_corridor_wall",
            "NFZ Corridor Wall + Surge",
            "coastal_gale",
            base_seed + 2,
            budget=840,
            hub_specs=[("H1", "West", 160, 500, 2), ("H2", "East", 840, 500, 2)],
            n_orders=175,
            max_wind=22.0,
            n_storms=2,
            n_surges=2,
            n_nfzs=3,
            relay_prob=0.45,
            n_recon=2,
            hidden_per_recon=6,
        ),
        build_scenario(
            "adv_03_all_hubs_blackout_wave",
            "Sequential Blackout Wave",
            "archipelago",
            base_seed + 3,
            budget=820,
            hub_specs=[("H1", "Alpha", 200, 220, 2), ("H2", "Beta", 800, 240, 2), ("H3", "Gamma", 500, 780, 1)],
            n_orders=195,
            perish_prob=0.55,
            tight_deadline_mult=0.78,
            max_wind=20.0,
            n_storms=2,
            n_surges=2,
            n_nfzs=2,
            blackout_plan=[(0, 40, 45), (1, 88, 45), (2, 136, 45), (0, 180, 40)],
            n_recon=2,
            hidden_per_recon=8,
        ),
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate engine-valid synthetic & adversarial scenarios.")
    parser.add_argument("--seed", type=int, default=1000, help="Base seed for synthetic suite.")
    args = parser.parse_args()

    syn_dir = ROOT / "synthetic_scenarios" / "synthetic"
    adv_dir = ROOT / "synthetic_scenarios" / "adversarial"
    syn_dir.mkdir(parents=True, exist_ok=True)
    adv_dir.mkdir(parents=True, exist_ok=True)

    # Clear old placeholder toy scenarios so only engine-valid scenarios remain.
    for d in (syn_dir, adv_dir):
        for old in d.glob("*.json"):
            old.unlink()

    syn = make_synthetic_suite(args.seed)
    adv = make_adversarial_suite(args.seed + 4000)

    for sc in syn:
        (syn_dir / f"{sc['id']}.json").write_text(json.dumps(sc, indent=2) + "\n", encoding="utf-8")
    for sc in adv:
        (adv_dir / f"{sc['id']}.json").write_text(json.dumps(sc, indent=2) + "\n", encoding="utf-8")

    print(f"[stress_gen] Wrote {len(syn)} synthetic + {len(adv)} adversarial Decode the Storm scenarios.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
