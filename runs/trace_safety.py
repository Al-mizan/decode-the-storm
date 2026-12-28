"""Replay the frozen Champion and audit actions. This is not a timing benchmark."""
import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from m2_common import ROOT, bench, read
from skyfleet.engine import SimulationEngine
from sprint_cases import inventory
from sprint_check import check_fixed_inputs

BOT = ROOT / "submissions/team_bot.py"
SPRINT = ROOT / "runs/sprint"
COUNTS = ("actions", "pickups", "loaded_moves", "air_DELIVER", "air_IDLE", "hold",
          "escape", "wait for gap", "low battery", "pad", "outage_standby", "unpowered_charge")


def check_actions(state, actions, counts):
    live = {d["id"]: d for d in state["drones"] if not d["crashed"]}
    if (type(actions) is not list or len(actions) != len(live)
            or {a["drone_id"] for a in actions} != set(live)):
        raise ValueError("Expected one command per live drone")
    orders = {o["id"]: o for o in state["orders"]}
    claimed = set()
    counts["actions"] += len(actions)
    for a in actions:
        d = live[a["drone_id"]]
        label = a.get("debug_label")
        if label in ("hold", "escape", "wait for gap", "low battery"):
            counts[label] += 1
        if a["type"] == "MOVE":
            if not all(0 <= a[k] <= state["map_size"] for k in ("x", "y")):
                raise ValueError(a)
            counts["loaded_moves"] += bool(d["cargo"])
        elif a["type"] == "LOAD":
            payload = d["payload_weight"]
            for oid in a["order_ids"]:
                o = orders[oid]
                payload += o["weight"]
                if (oid in claimed or o["status"] != "AVAILABLE" or o["hub_id"] != a["hub_id"]
                        or o["expire_tick"] < state["tick"] or payload > d["max_payload"] + 1e-6):
                    raise ValueError(a)
                claimed.add(oid)
        elif a["type"] in ("DELIVER", "UNLOAD"):
            for oid in ([a["order_id"]] if a["type"] == "DELIVER" else a["order_ids"]):
                if (oid not in d["cargo"] or orders[oid]["status"] != "LOADED"
                        or orders[oid]["assigned_drone"] != d["id"]):
                    raise ValueError(a)
    counts["pickups"] += len(claimed)


def trace(scenario):
    cls, *_ = bench.official_run._load_controller_class(BOT, sandboxed=True, suppress_output=True)
    config = SimulationEngine(scenario, record_replay=False).get_init_config()
    draft = cls(config).select_fleet(config)
    game = SimulationEngine(scenario, record_replay=False, fleet_draft=draft)
    bot = cls(game.get_init_config())
    counts = Counter()
    lowest = None
    for tick in range(game.max_ticks):
        state = game.get_observation()
        offline = {h["id"] for h in state["hubs"] if h["power_status"] == "OUTAGE"}
        actions = bot.decide(state)
        try:
            check_actions(state, actions, counts)
            errors = game.step(actions)
            if errors or game.nfz_violations:
                raise ValueError(errors or game.events[-1])
        except (KeyError, ValueError) as exc:
            raise ValueError((game.scenario_id, tick, str(exc))) from exc
        for d in game.drones:
            if d["crashed"] or not 0 <= d["payload_weight"] <= d["max_payload"] + 1e-6:
                raise ValueError((game.scenario_id, tick, d))
            counts["pad"] += d["status"] == "WAITING_PAD"
            counts["unpowered_charge"] += d["status"] == "NO_POWER"
            hub = game._is_at_hub(d)
            if hub is None:
                counts["air_" + d["last_action"]] += 1
                if lowest is None or d["battery"] < lowest[0]:
                    lowest = (d["battery"], tick, d["id"], d["last_action"])
            elif d["status"] == "DOCKED" and hub["id"] in offline and d["battery"] < d["max_battery"]:
                counts["outage_standby"] += 1
    minimum = [round(lowest[0], 5), *lowest[1:]] if lowest else [""] * 4
    return [game.get_score()["total_score"], game.max_ticks, *(counts[k] for k in COUNTS), *minimum]


def audit(pools):
    report = read(SPRINT / "report.json")
    sha = report["controllers"]["base"]["sha256"]
    if (bench.digest(BOT.read_bytes()) != sha or report["engine"] != bench.ENGINE
            or report["benchmark"] != bench.VERSION or report["trees"] != check_fixed_inputs()):
        raise ValueError("Champion or environment differs from the saved report")
    paths = {p.stem: (p, suite, "") for suite, p in bench.list_suite_paths("all", complete=True)}
    commitments = read(ROOT / "scripts/sprint/rounds.json")
    for pool in ("development", "validation"):
        digest = commitments[pool]["manifest"]
        if digest != report["manifests"][pool]:
            raise ValueError(f"Changed {pool} commitment")
        manifest = inventory(pools / pool, digest)
        for case in manifest["maps"]:
            name = case["scenario"]
            paths[name] = (pools / pool / (name + ".json"), pool, str(case["group"] or ""))
    with (SPRINT / "scores.csv").open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != len(paths) or {r["scenario"] for r in rows} != set(paths):
        raise ValueError("Scenario inventory mismatch")
    result = []
    for row in rows:
        path, suite, group = paths[row["scenario"]]
        data = path.read_bytes()
        if ((row["suite"], row["group"]) != (suite, group)
                or bench.digest(data) != row["scenario_hash"]):
            raise ValueError(f"Changed input {path}")
        values = trace(json.loads(data))
        if values[0] != float(row["base"]):
            raise ValueError((path, values[0], row["base"]))
        result.append([row["suite"], row["group"], path.stem, *values])
    if bench.digest(BOT.read_bytes()) != sha:
        raise ValueError("Controller changed during audit")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pools", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rows = audit(args.pools)
    with args.out.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["suite", "group", "scenario", "score", "ticks", *COUNTS,
                         "min_air_battery", "tick", "drone", "action"])
        writer.writerows(rows)
