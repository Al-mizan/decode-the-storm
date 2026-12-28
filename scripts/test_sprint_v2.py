"""V2 stress checks. Injected states and scripted failures are not scored maps."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from skyfleet.engine import SimulationEngine
from skyfleet.helpers import (DIST_DRAIN_COEFF, HOVER_DRAIN, WEIGHT_DRAIN_COEFF,
                              segment_intersects_circle)
from skyfleet.validator import validate_fleet_draft
from submissions.team_bot import SkyFleetController


def hub(name="A", x=100, y=100, pads=1):
    return dict(id=name, x=x, y=y, charge_pads=pads)


def parcel(name="P", **changes):
    return dict(dict(id=name, hub_id="A", x=140, y=100, weight=4, priority="CRITICAL",
                     spawn_tick=0, deadline_tick=25, expire_tick=40, base_reward=120), **changes)


def engine(kinds=("HEAVY",), **changes):
    case = dict(id="probe", hubs=[hub()], orders=[parcel()])
    case.update(changes)
    draft = [dict(drone_class=k, home_hub=case["hubs"][0]["id"]) for k in kinds]
    return SimulationEngine(case, fleet_draft=draft)


def action(drone, kind, **params):
    return dict(drone_id=drone["id"], type=kind, **params)


def cargo(drone, *ids, kind="LOAD"):
    return action(drone, kind, hub_id="A", order_ids=list(ids))


class PriorityTests(unittest.TestCase):
    def step(self, sim, actions):
        self.assertEqual(sim.step(actions), [], (sim.tick, actions))

    def play(self, sim, bot):
        obs = sim.get_observation()
        choices = bot.decide(obs)
        self.assertIs(type(choices), list)
        live = {d["id"] for d in sim.drones if not d["crashed"]}
        self.assertCountEqual([a["drone_id"] for a in choices], live)
        claims = [oid for a in choices if a["type"] == "LOAD" for oid in a["order_ids"]]
        self.assertEqual(len(set(claims)), len(claims))
        self.assertTrue(set(claims) <= {o["id"] for o in obs["orders"] if o["status"] == "AVAILABLE"})
        self.step(sim, choices)
        self.assertFalse(sim.nfz_violations, (obs["tick"], choices))
        self.assertFalse(any(d["crashed"] for d in sim.drones if d["id"] in live),
                         (obs["drones"], choices))
        return choices

    def test_01_engine_energy_boundaries(self):
        for kind in ("landing", "flight", "hover", "deliver"):
            for delta in (-0.0004, 0, 0.0004):
                with self.subTest(kind=kind, delta=delta):
                    sim = engine()
                    d = sim.drones[0]
                    self.step(sim, [cargo(d, "P")])
                    d["x"] = 140.0
                    if kind in ("landing", "flight"):
                        cmd = action(d, "MOVE", x=120 if kind == "landing" else 160, y=100)
                        drain = d["base_drain"] + 20 * DIST_DRAIN_COEFF + 4 * WEIGHT_DRAIN_COEFF
                    elif kind == "hover":
                        cmd, drain = action(d, "IDLE"), HOVER_DRAIN
                    else:
                        cmd, drain = action(d, "DELIVER", order_id="P"), 0.3
                    d["battery"] = drain + delta
                    self.assertEqual(sim.get_observation()["drones"][0]["battery"], round(drain, 3))
                    self.step(sim, [cmd])
                    self.assertAlmostEqual(sim.total_battery_used, drain)
                    self.assertEqual(d["crashed"], delta < 0 or (delta == 0 and kind != "landing"))
                    if kind == "deliver":
                        self.assertEqual(sim._order_map["P"]["status"], "FAILED" if delta < 0 else "DELIVERED")
                    elif d["crashed"]:
                        self.assertEqual(sim._order_map["P"]["status"], "FAILED")
                        self.assertFalse(sim.get_observation()["orders"])

    def test_02_closing_zones_and_storm(self):
        # An injected returning Heavy: no direct or single-tangent route to the corner.
        zones = [dict(id=str(y), x=50, y=y, radius=10, warn_tick=0, start_tick=2, end_tick=10)
                 for y in (3, 20)]
        surge = dict(warn_tick=0, start_tick=1, end_tick=12, surge_radius=70)
        sim = engine(hubs=[hub(x=0, y=0)], no_fly_zones=zones,
                     orders=[parcel(x=900, y=900, deadline_tick=2, expire_tick=14)],
                     storms=[dict(id="S", x=85, y=2, radius=32, surges=[surge])],
                     wind_schedule=[dict(tick=0, vx=4, vy=0), dict(tick=2, vx=-8, vy=-6)])
        d = sim.drones[0]
        bot = SkyFleetController(sim.get_init_config())
        self.step(sim, [cargo(d, "P")])
        d.update(x=85, y=2, battery=130)
        self.assertTrue(segment_intersects_circle(85, 2, 0, 0, 50, 3, 10))
        trace = []
        while not sim._is_at_hub(d) and sim.tick < 24:
            start = d["x"], d["y"]
            active = sim._active_nfzs()
            cmd, = self.play(sim, bot)
            trace.append((cmd["debug_label"], d["x"], d["y"], d["battery"]))
            for z in active:
                self.assertFalse(segment_intersects_circle(*start, d["x"], d["y"],
                                                           z["x"], z["y"], z["radius"]))
        self.assertTrue(sim._is_at_hub(d), trace)
        self.assertTrue(any(t[0] == "escape" for t in trace), trace)
        self.assertTrue(any(t[2] == 0 for t in trace), trace)
        self.assertGreater(sim.frames[2]["storms"][0]["radius"], 32)
        self.assertEqual(sim.frames[2]["wind"]["vx"], -8)

    def test_03_wait_and_rounded_move_guard(self):
        sim = engine(orders=[], no_fly_zones=[dict(id="Z", x=100, y=100, radius=26,
                                                 warn_tick=0, start_tick=0, end_tick=0)])
        d = sim.drones[0]
        d.update(x=127, battery=2.3104)
        bot = SkyFleetController(sim.get_init_config())
        observed = sim.get_observation()["drones"][0]
        guard = bot.move(observed, (105, 100, 2.30, None), "probe")
        self.assertEqual((guard["type"], guard["debug_label"]), ("IDLE", "low battery"))
        self.assertEqual(self.play(sim, bot)[0]["debug_label"], "wait for gap")
        self.assertAlmostEqual(d["battery"], 2.3104 - HOVER_DRAIN)
        self.play(sim, bot)
        self.assertTrue(sim._is_at_hub(d))

    def test_04_pad_outages_and_transfer(self):
        outages = [dict(id=h, hub_id=h, warn_tick=0, start_tick=t, end_tick=t + 4)
                   for h, t in (("A", 2), ("B", 3))]
        sim = engine(["HEAVY", "RUNNER", "SCOUT", "SCOUT", "SCOUT"],
                     hubs=[hub(), hub("B", 700)], hub_blackouts=outages,
                     orders=[parcel(perishable=True, decay_rate=0.05)])
        # Heavy wins the ratio tie despite having more absolute battery than the Runner.
        for d, ratio in zip(sim.drones, (0.25, 0.25, 0.30, 0.5, 0.5)):
            d["battery"] = ratio * d["max_battery"]
        sender, receiver, charger, standby, returning = sim.drones
        requests = [action(x, "CHARGE", hub_id="A") for x in reversed(sim.drones)]
        self.step(sim, requests)
        self.assertEqual([x["status"] for x in sim.drones], ["CHARGING"] + ["WAITING_PAD"] * 4)
        self.step(sim, requests)
        self.assertEqual([x["status"] for x in sim.drones],
                         ["WAITING_PAD", "CHARGING"] + ["WAITING_PAD"] * 3)
        self.step(sim, [cargo(sender, "P")])
        self.assertTrue(all(h["power_status"] == "OUTAGE" for h in sim.get_observation()["hubs"]))
        before = charger["battery"]
        self.step(sim, [cargo(receiver, "P"), cargo(sender, "P", kind="UNLOAD"),
                        action(charger, "CHARGE", hub_id="A")])
        self.assertEqual(receiver["cargo"], ["P"])
        self.assertEqual((charger["battery"], charger["status"]), (before, "NO_POWER"))
        self.assertEqual(sim._order_map["P"]["first_loaded_tick"], 2)
        self.assertAlmostEqual(sim._live_freshness(sim._order_map["P"]), 0.9)
        returning.update(x=132, battery=2.5)
        self.play(sim, SkyFleetController(sim.get_init_config()))
        self.assertTrue(sim._is_at_hub(returning))
        self.assertEqual(standby["status"], "DOCKED")
        self.assertEqual(sim.hubs[0]["occupied_pads"], 0)

    def test_05_engine_invalid_actions(self):
        sim = engine(["SCOUT"] * 3, orders=[parcel(), parcel("Q"), parcel("old", expire_tick=0)])
        a, b, c = sim.drones
        self.step(sim, [])
        self.assertEqual(sim._order_map["old"]["status"], "EXPIRED")
        for cmd in [cargo(a, "old"), cargo(a, "missing"), action(a, "MOVE", x=-1, y=0),
                    action(a, "MOVE", x=float("nan"), y=0)]:
            self.assertEqual(len(sim.step([cmd])), 1)
        errs = sim.step([cargo(a, "P", "Q"), cargo(b, "P"), action(c, "IDLE"), action(c, "IDLE")])
        self.assertEqual(len(errs), 3, errs)
        self.assertEqual((a["cargo"], b["cargo"]), (["P"], []))
        a.update(x=200, battery=0.1)
        self.step(sim, [])
        self.assertTrue(a["crashed"])
        self.assertEqual(sim._order_map["P"]["status"], "FAILED")
        self.play(sim, SkyFleetController(sim.get_init_config()))
        self.assertEqual(b["cargo"] + c["cargo"], ["Q"])
        self.assertEqual(sim._order_map["P"]["status"], "FAILED")

    def test_06_late_recon(self):
        for active, distance, scanned in [(209, 180, True), (235, 180, False), (235, 159, True)]:
            with self.subTest(active=active, distance=distance):
                zone = dict(id="R", x=100 + distance, y=100, radius=10, active_tick=active,
                            expire_tick=239)
                hidden = parcel(recon_zone_id="R", rel_deadline=8, rel_expire=16)
                sim = engine(["SCOUT"], orders=[], hidden_orders=[hidden], recon_zones=[zone])
                bot = SkyFleetController(sim.get_init_config())
                while sim.tick < active:
                    self.step(sim, [])
                self.assertFalse(sim.get_observation()["orders"])
                while sim.tick < sim.max_ticks:
                    self.play(sim, bot)
                self.assertEqual(sim.recon_zones[0]["scanned"], scanned)
                if scanned:
                    self.assertEqual(sim._order_map["P"]["status"], "DELIVERED")
                else:
                    self.assertTrue(all(f["drones"][0]["x"] == 100 for f in sim.frames))

    def test_07_sparse_and_late_burst(self):
        corners = [hub("west", 5, 5), hub("mid", 500, 499, 2), hub("east", 995, 995)]
        cluster = [hub("one", 40, 50, 3), hub("two", 110, 75), hub("far", 950, 850)]
        for hubs, budget, count, weight, spawn, wind in [
                (corners, 720, 1, 2, 0, -8), (cluster, 950, 5, 12, 205, 14),
                (corners, 680, 1, 12, 239, 6)]:
            with self.subTest(budget=budget):
                home = hubs[0]
                orders = [parcel(str(i), hub_id=home["id"], x=home["x"] + 65 + i, y=home["y"] + 10,
                                 weight=weight, spawn_tick=spawn, deadline_tick=239, expire_tick=239)
                          for i in range(count)]
                case = dict(id="sparse", hubs=hubs, fleet_budget=budget, orders=orders,
                            wind_schedule=[dict(tick=0, vx=wind, vy=-4)])
                config = SimulationEngine(case).get_init_config()
                draft = SkyFleetController(config).select_fleet(config)
                self.assertIs(type(draft), list)
                _, errors = validate_fleet_draft(draft, budget, config["max_fleet_size"],
                                                 {h["id"] for h in hubs})
                self.assertFalse(errors)
                sim = SimulationEngine(case, fleet_draft=draft)
                bot = SkyFleetController(sim.get_init_config())
                while sim.tick < sim.max_ticks:
                    choices = self.play(sim, bot)
                score = sim.get_score()
                if spawn == 239:
                    self.assertTrue(all(a["type"] == "IDLE" for a in choices))
                    self.assertEqual(score["components"]["fleet_safety"], 0)
                else:
                    self.assertGreaterEqual(score["stats"]["delivered_orders"], 1)
                    self.assertEqual(score["components"]["fleet_safety"], 125)


if __name__ == "__main__":
    unittest.main()
