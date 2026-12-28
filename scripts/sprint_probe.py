"""Replay-only feasibility probe for one idle drone and a visible order.

Run the unmodified fallback to the decision tick. In a separate engine run use
a direct pickup, delivery and return, with all other drones still controlled
by the fallback. No probe score is eligible as a controller benchmark.
"""
import argparse
import math
from pathlib import Path

from m2_common import bench, read, write
from skyfleet.helpers import DELIVERY_RADIUS, HUB_DOCK_RADIUS, WIND_DRIFT_FACTOR
from sprint_check import git
from sprint_receipt import FALLBACK


def probe(scenario, baseline, tick, drone_id, order_id):
    scenario_bytes = scenario.read_bytes()
    sc = read(scenario)
    if not 0 <= tick < sc["max_ticks"] or len(baseline["frames"]) != sc["max_ticks"]:
        raise ValueError("Invalid tick or incomplete replay")
    if (sc["id"], sc["seed"]) != (baseline["scenario_id"], baseline["seed"]):
        raise ValueError("Replay mismatch")
    if any(e.get("order_id") == order_id and e["type"] == "DELIVERY" for e in baseline["events"]):
        raise ValueError("Order already delivered by fallback")
    raw = FALLBACK.read_bytes()
    if raw.replace(b"\r\n", b"\n") != git("show", "46cd17b:submissions/team_bot.py"):
        raise ValueError("Fallback changed")
    bench.validate_source(raw)
    runner = bench.official_run
    controller, _, module, load = runner._load_controller_class(FALLBACK, sandboxed=True, suppress_output=True)
    trace = {}

    class Probe:
        def __init__(self, config):
            self.policy = controller(config)
            self.select_fleet = self.policy.select_fleet
            self.stage = "pickup"

        def decide(self, state):
            actions = self.policy.decide(state)
            now = state["tick"]
            if now < tick or self.stage == "done":
                return actions
            d = next(obj for obj in state["drones"] if obj["id"] == drone_id)
            if now == tick:
                original = next(a for a in actions if a["drone_id"] == drone_id)
                if original["type"] != "IDLE" or d["cargo"]:
                    raise ValueError("Expected idle, empty drone")
                self.order = next(o for o in state["orders"] if o["id"] == order_id and o["status"] == "AVAILABLE")
                self.hub = next(h for h in state["hubs"] if h["id"] == self.order["hub_id"])
                trace.update(original=original, order=order_id, start=now, battery=d["battery"],
                             origin=self.hub["id"], deadline=self.order["deadline_tick"])
            target = self.order if self.stage == "drop" else self.hub
            radius = DELIVERY_RADIUS if self.stage == "drop" else HUB_DOCK_RADIUS
            if math.hypot(target["x"]-d["x"], target["y"]-d["y"]) > radius-0.01:
                action = dict(type="MOVE", x=target["x"]-WIND_DRIFT_FACTOR*state["wind"]["vx"],
                              y=target["y"]-WIND_DRIFT_FACTOR*state["wind"]["vy"])
            elif self.stage == "pickup":
                self.stage = "drop"
                trace["load"] = now
                action = dict(type="LOAD", hub_id=self.hub["id"], order_ids=[order_id])
            elif self.stage == "drop":
                self.stage = "return"
                action = dict(type="DELIVER", order_id=order_id)
            else:
                self.stage = "done"
                trace.update(return_tick=now, remaining=d["battery"])
                return actions
            return [a for a in actions if a["drone_id"] != drone_id] + [dict(action, drone_id=drone_id)]

    result = runner._run_single_scenario(Probe, scenario, record_replay=True, bot_mod=module,
                                         team_name="Scripted feasibility probe", load_cpu_ms=load,
                                         suppress_output=True)
    replay = result["replay"]
    if (baseline["frames"][:tick] != replay["frames"][:tick] or FALLBACK.read_bytes() != raw
            or scenario.read_bytes() != scenario_bytes):
        raise ValueError("Prefix or inputs changed")
    delivery = next((e for e in replay["events"] if e["type"] == "DELIVERY"
                     and e["order_id"] == order_id and e["drone_id"] == drone_id), None)
    stats = result["score"]["stats"]
    trace.update(scenario=sc["id"], controller_sha256=bench.digest(raw), delivery=delivery,
                 safety={k: stats[k] for k in ("crashed_drones", "nfz_violations", "invalid_actions")})
    trace["demonstrated"] = bool(delivery and delivery["ontime"] and "return_tick" in trace
                                 and not any(trace["safety"].values()))
    return trace


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", type=Path)
    parser.add_argument("replay", type=Path)
    parser.add_argument("tick", type=int)
    parser.add_argument("drone")
    parser.add_argument("order")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = probe(args.scenario, read(args.replay), args.tick, args.drone, args.order)
    write(args.out, result)
    print(result)
