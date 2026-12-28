"""Freeze disjoint seven-map rounds for the final sprint, before any scoring.

Run 'prepare' for shareable pools. M4 can run 'reserve' separately in private
storage. Only the blind commitment belongs in a shared handoff.
"""
import argparse
import json
import math
import random
import secrets
from pathlib import Path

from m2_common import ROOT, bench
from tools import stress_gen

COUNTS = {"development": 50, "validation": 70, "blind": 70}
STARTS = {"development": 1210000, "validation": 1310000}
FAMILIES = ("isolated", "freight", "corridor", "cold_chain", "relay", "late_recon", "combined")
BIOMES = ("archipelago", "valley", "coastal_gale", "urban_night",
          "mountain_frontier", "archipelago", "mountain_frontier")


def encode(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def make_case(seed, family):
    rng = random.Random(seed)
    relay = family in ("relay", "combined")
    tight = family in ("isolated", "combined")
    count = rng.choice((3, 4))
    hubs = []
    if relay:
        hubs.append(("J" + str(rng.randrange(100, 999)), "Transfer", 500, 500, 1))
    phase = rng.random() * math.tau
    for i in range(count):
        angle = phase + math.tau*i/count + rng.uniform(-0.16, 0.16)
        radius = rng.randint(350 if tight else 285, 395)
        code = chr(65 + i) + str(rng.randrange(100, 999))
        pads = 1 if tight or i == 0 else rng.choice((1, 2, 3))
        hubs.append((code, "Depot " + code, round(500 + radius*math.cos(angle)),
                     round(500 + radius*math.sin(angle)), pads))

    # Adjacent outages overlap, but the same hub never has two simultaneous outages.
    first = rng.randint(25, 42)
    gap = rng.randint(37, 43)
    outages = [(i % len(hubs), first + gap*i, rng.randint(46, 58)) for i in range(4)]
    gale = family in ("corridor", "combined", "isolated")
    late = family in ("late_recon", "combined")
    cold = family == "cold_chain"
    return stress_gen.build_scenario(
        f"round_{seed}_{family}", "Sprint " + family, BIOMES[FAMILIES.index(family)], seed,
        hub_specs=hubs, budget=rng.randint(680, 765) if tight else rng.randint(760, 1000),
        n_orders=rng.randint(145, 205), heavy_bursts=family in ("freight", "combined", "isolated"),
        heavy_prob=0.44 if family == "freight" else 0.24,
        perish_prob=0.72 if cold else rng.uniform(0.25, 0.5), crit_prob=0.4 if cold else 0.25,
        tight_deadline_mult=0.8 if cold else 1.0, relay_prob=0.53 if relay else 0.12,
        spoke_relay=relay, max_wind=rng.randint(20, 24) if gale else rng.randint(12, 19),
        n_storms=3 if gale else 2, n_surges=2, n_nfzs=3 if gale else 2,
        overlap_nfzs=gale, n_recon=2 if late else int(family != "isolated"),
        late_recon=late, hidden_per_recon=12 if late else 8,
        blackout_plan=outages if family not in ("freight", "late_recon") else outages[:1])


def check_profile(sc, family):
    """Verify the hazards themselves, independent of the observed controller score."""
    if family in ("isolated", "combined"):
        if any(h["charge_pads"] != 1 for h in sc["hubs"]):
            raise ValueError("Expected single-pad depots")
    if family in ("freight", "isolated", "combined"):
        for t in (25, 90, 155):
            if sum(o["weight"] > 7.5 and t <= o["spawn_tick"] <= t+4 for o in sc["orders"]) < 8:
                raise ValueError("Missing heavy burst")
    if family in ("late_recon", "combined"):
        if len(sc["hidden_orders"]) != 24 or min(z["active_tick"] for z in sc["recon_zones"]) < 105:
            raise ValueError("Expected late recon")
    if family in ("corridor", "combined", "isolated"):
        zones = sc["no_fly_zones"]
        for a, b in zip(zones, zones[1:]):
            if (a["end_tick"] < b["start_tick"] or
                    math.hypot(a["x"]-b["x"], a["y"]-b["y"]) >= a["radius"] + b["radius"]):
                raise ValueError("Missing overlapping NFZs")
    if family == "combined":
        # Require a real common tick with active NFZs, a surge and simultaneous outages.
        def active(items, tick):
            return sum(item["start_tick"] <= tick <= item["end_tick"] for item in items)
        surges = [u for storm in sc["storms"] for u in storm["surges"]]
        if not any(active(sc["no_fly_zones"], t) >= 2 and active(sc["hub_blackouts"], t) >= 2
                   and active(surges, t) for t in range(sc["max_ticks"])):
            raise ValueError("Hazard windows do not intersect")


def freeze(directory, pool):
    start = STARTS.get(pool)
    if pool == "blind":
        start = 1000000000 + secrets.randbelow(1000000000)
    directory.mkdir(parents=True, exist_ok=False)
    order = random.Random(start)
    rows = []
    layouts = set()
    for index in range(COUNTS[pool]):
        if index % 7 == 0:
            families = list(FAMILIES)
            order.shuffle(families)
        diagnostic = pool == "development" and index == 49
        family = "combined" if diagnostic else families[index % 7]
        sc = make_case(start+index, family)
        check_profile(sc, family)
        stats = stress_gen.validate(sc)
        raw = encode(sc)
        layouts.add(tuple((h["x"], h["y"]) for h in sc["hubs"]))
        (directory / (sc["id"] + ".json")).write_bytes(raw)
        rows.append(dict(scenario=sc["id"], suite=pool, seed=sc["seed"], family=family,
                         group=None if diagnostic else index//7+1, scenario_hash=bench.digest(raw),
                         budget=stats["budget"], orders=stats["orders"], pads=stats["pads"]))
    if len(layouts) != len(rows):
        raise ValueError("Repeated hub geometry")
    manifest = dict(pool=pool, maps=rows, suite_fingerprint=bench.suite_hash(rows),
                    generator=bench.digest(Path(__file__).read_bytes().replace(b"\r\n", b"\n")),
                    stress_gen=bench.digest(Path(stress_gen.__file__).read_bytes().replace(b"\r\n", b"\n")))
    data = encode(manifest)
    (directory / "manifest.json").write_bytes(data)
    return bench.digest(data)


def inventory(directory, commitment):
    raw = (directory / "manifest.json").read_bytes()
    if bench.digest(raw) != commitment:
        raise ValueError("Manifest or grouping changed after freeze")
    manifest = json.loads(raw)
    pool, rows = manifest["pool"], manifest["maps"]
    if (len(rows) != COUNTS[pool] or len({r["seed"] for r in rows}) != len(rows)
            or len({r["scenario"] for r in rows}) != len(rows)
            or bench.suite_hash(rows) != manifest["suite_fingerprint"]):
        raise ValueError("Invalid scenario inventory")
    for index, row in enumerate(rows):
        group = None if index == 49 and pool == "development" else index//7+1
        if row["suite"] != pool or row["group"] != group:
            raise ValueError("Invalid group assignment")
        if row["scenario"] != f"round_{row['seed']}_{row['family']}" or row["family"] not in FAMILIES:
            raise ValueError("Invalid scenario identity")
        path = directory / (row["scenario"] + ".json")
        if path.is_symlink() or bench.digest(path.read_bytes()) != row["scenario_hash"]:
            raise ValueError("Map bytes differ from frozen manifest")
    for i in range(0, len(rows)-6, 7):
        if {r["family"] for r in rows[i:i+7]} != set(FAMILIES):
            raise ValueError("Unbalanced round")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "reserve"))
    parser.add_argument("--out", type=Path, required=True, help="Fresh root outside the Git checkout")
    args = parser.parse_args()
    if args.out.resolve().is_relative_to(ROOT):
        parser.error("Keep generated sprint inputs outside the checkout")
    for pool in (("blind",) if args.action == "reserve" else STARTS):
        directory = args.out / pool
        commitment = freeze(directory, pool)
        inventory(directory, commitment)
        print(pool, COUNTS[pool], "maps", COUNTS[pool]//7, "rounds", "manifest SHA-256", commitment)


if __name__ == "__main__":
    main()
