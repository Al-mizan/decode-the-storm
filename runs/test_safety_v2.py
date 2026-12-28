"""Unscored engine drills. Scripted inputs are separate from full-map benchmarks."""
import math
import unittest
from collections import Counter
from pathlib import Path

import run
from runs.trace_safety import check_actions
from skyfleet.engine import SimulationEngine
from skyfleet.helpers import (DIST_DRAIN_COEFF, DRONE_SPECS, HOVER_DRAIN, HUB_DOCK_RADIUS,
                              STORM_BATTERY_MULT, WEIGHT_DRAIN_COEFF)


def fixture(fleet=("HEAVY",), **options):
    hub = dict(id="home", x=100, y=500, charge_pads=1)
    parcel = dict(id="box", hub_id="home", x=900, y=500, weight=4, priority="CRITICAL",
                  spawn_tick=0, deadline_tick=18, expire_tick=38, base_reward=100,
                  perishable=True, decay_rate=0.01)
    scenario = dict(id="drill", hubs=[hub], orders=[parcel])
    scenario.update(options)
    draft = [dict(drone_class=kind, home_hub="home") for kind in fleet]
    return SimulationEngine(scenario, record_replay=False, fleet_draft=draft)


def command(drone, kind, **fields):
    return dict(drone_id=drone["id"], type=kind, **fields)


def transfer(drone, kind):
    return command(drone, kind, hub_id="home", order_ids=["box"])


def controller(game):
    path = Path(__file__).resolve().parents[1] / "submissions/team_bot.py"
    cls, *_ = run._load_controller_class(path, sandboxed=True, suppress_output=True)
    return cls(game.get_init_config())


class SafetyDrills(unittest.TestCase):
    def test_battery_boundaries(self):
        # Position a loaded Heavy one unit beyond the dock, then pay exactly
        # the computed drain, or one observation unit less or more.
        for kind in ("MOVE", "IDLE", "DELIVER"):
            for storm in (False, True):
                for delta in (-0.001, 0, 0.001):
                    with self.subTest(kind=kind, storm=storm, delta=delta):
                        g = fixture(storms=[dict(id="s", x=126, y=500, radius=50)] if storm else [])
                        d = g.drones[0]
                        self.assertFalse(g.step([transfer(d, "LOAD")]))
                        edge = g.hubs[0]["x"] + HUB_DOCK_RADIUS
                        d["x"] = g._order_map["box"]["x"] = edge + 1
                        move = d["base_drain"] + DIST_DRAIN_COEFF + WEIGHT_DRAIN_COEFF * d["payload_weight"]
                        drain = {"MOVE": move, "IDLE": HOVER_DRAIN, "DELIVER": 0.3}[kind]
                        d["battery"] = drain * (STORM_BATTERY_MULT if storm else 1) + delta
                        fields = {"MOVE": dict(x=edge, y=d["y"]), "IDLE": {},
                                  "DELIVER": dict(order_id="box")}[kind]
                        self.assertFalse(g.step([command(d, kind, **fields)]))
                        self.assertEqual(d["crashed"], delta < 0 or (delta == 0 and kind != "MOVE"))
                        if delta < 0:
                            self.assertEqual(g._order_map["box"]["status"], "FAILED")
                            self.assertEqual(g.get_observation()["orders"], [])
                            self.assertEqual(controller(g).decide(g.get_observation()), [])

    def test_closing_zones_loaded_return(self):
        # Script the outbound leg, then hand a loaded Heavy to the Champion
        # two ticks before the overlapping zones activate during a surge.
        zones = [dict(id=str(y), x=312, y=y, radius=45, warn_tick=0, start_tick=15, end_tick=40)
                 for y in (456, 544)]
        surge = dict(warn_tick=0, start_tick=10, end_tick=28, surge_radius=72)
        g = fixture(no_fly_zones=zones, storms=[dict(id="s", x=310, y=500, radius=32, surges=[surge])],
                    wind_schedule=[dict(tick=t, vx=v, vy=0) for t, v in [(0, 0), (12, -10), (16, 5)]],
                    hub_blackouts=[dict(id="b", hub_id="home", warn_tick=0, start_tick=15, end_tick=40)])
        d = g.drones[0]
        bot = controller(g)
        while g.tick < 13:
            bot.decide(g.get_observation())  # Retain the visible warning history.
            action = transfer(d, "LOAD") if not g.tick else command(d, "MOVE", x=310, y=500)
            self.assertFalse(g.step([action]))
        self.assertTrue(all(math.hypot(d["x"] - z["x"], d["y"] - z["y"]) < z["radius"] for z in zones))
        while d["cargo"] and g.tick < 38:
            state = g.get_observation()
            actions = bot.decide(state)
            if g.tick == 13:
                self.assertEqual(actions[0]["debug_label"], "escape")
            self.assertFalse(g.step(actions))
            self.assertFalse(d["crashed"] or g.nfz_violations)
        self.assertEqual(g._order_map["box"]["status"], "AVAILABLE")
        self.assertEqual(state["hubs"][0]["power_status"], "OUTAGE")
        self.assertIsNotNone(g._is_at_hub(d))
        self.assertGreater(d["battery"], 0)

    def test_wind_shift_at_boundary(self):
        g = fixture(wind_schedule=[dict(tick=0, vx=0, vy=-14), dict(tick=1, vx=0, vy=12)])
        g.hubs[0]["y"] = 0
        d = g.drones[0]
        d.update(x=300.0004, y=0.0004)  # Engine positions carry more precision than observations.
        bot = controller(g)
        for tick in (0, 1):
            state = g.get_observation()
            actions = bot.decide(state)
            obs = state["drones"][0]
            leg = bot.air.flight(DRONE_SPECS["HEAVY"], obs["x"], obs["y"], 0,
                                 state["hubs"][0], HUB_DOCK_RADIUS - 0.02, 0)
            x, y, drain, _ = leg[4]
            self.assertEqual((actions[0]["x"], actions[0]["y"]), (x, y))
            battery = d["battery"]
            self.assertFalse(g.step(actions))
            self.assertAlmostEqual(battery - d["battery"], drain, delta=0.001)
            self.assertEqual(d["y"] == 0, tick == 0)

    def test_competing_claims_and_expiry(self):
        parcel = dict(hub_id="home", x=180, y=500, weight=12, spawn_tick=0,
                      priority="CRITICAL", base_reward=100)
        orders = [dict(parcel, id=name, deadline_tick=end, expire_tick=end)
                  for name, end in [("expired", 0), ("first", 20), ("second", 21)]]
        g = fixture(("HEAVY", "HEAVY"), orders=orders)
        self.assertFalse(g.step([]))
        actions = controller(g).decide(g.get_observation())
        self.assertIs(type(actions), list)
        self.assertCountEqual([a["drone_id"] for a in actions], [d["id"] for d in g.drones])
        self.assertCountEqual([a["order_ids"] for a in actions], [["first"], ["second"]])
        self.assertFalse(g.step(actions))

    def test_audit_rejects_invalid_commands(self):
        g = fixture(("HEAVY", "HEAVY"))
        a, b = g.drones
        state = g.get_observation()
        idle = command(b, "IDLE")
        for actions in ([idle, idle], [transfer(a, "LOAD"), transfer(b, "LOAD")],
                        [command(a, "MOVE", x=-1, y=500), idle],
                        [command(a, "DELIVER", order_id="missing"), idle]):
            with self.subTest(actions=actions), self.assertRaises(ValueError):
                check_actions(state, actions, Counter())

    def test_sparse_work_and_late_recon(self):
        parcel = dict(hub_id="home", y=500, weight=2, priority="URGENT", base_reward=100)
        g = fixture(("SCOUT",), orders=[dict(parcel, id="only", x=176, spawn_tick=0,
                                             deadline_tick=14, expire_tick=18)],
                    recon_zones=[dict(id="late", x=900, y=500, radius=60, active_tick=229, expire_tick=239)],
                    hidden_orders=[dict(parcel, id="last", x=830, recon_zone_id="late")])
        bot = controller(g)
        for tick in range(g.max_ticks):
            actions = bot.decide(g.get_observation())
            if tick >= 229:
                self.assertEqual(actions[0]["type"], "IDLE")
            self.assertFalse(g.step(actions))
        self.assertEqual(g.get_score()["stats"]["ontime_orders"], 1)
        self.assertFalse(g.drones[0]["crashed"])

    def test_pad_priority_outage_and_relay(self):
        g = fixture(("HEAVY", "RUNNER", "SCOUT", "HEAVY", "RUNNER"), hub_blackouts=[
            dict(id=str(t), hub_id="home", warn_tick=0, start_tick=t, end_tick=t + 2) for t in (1, 2)])
        for d, fraction in zip(g.drones, (0.5, 0.25, 0.375, 0.25, 0.5)):
            d["battery"] = d["max_battery"] * fraction
        # Reverse request order. The Runner beats a lower absolute battery
        # on ratio and the second Heavy on ID.
        charge = [command(d, "CHARGE", hub_id="home") for d in reversed(g.drones)]
        self.assertFalse(g.step(charge))
        self.assertEqual([d["status"] for d in g.drones],
                         ["WAITING_PAD", "CHARGING", "WAITING_PAD", "WAITING_PAD", "WAITING_PAD"])
        before = [d["battery"] for d in g.drones]
        self.assertFalse(g.step(charge))
        self.assertTrue(all(d["status"] == "NO_POWER" for d in g.drones))
        self.assertEqual(before, [d["battery"] for d in g.drones])
        heavy, runner = g.drones[:2]
        self.assertFalse(g.step([transfer(heavy, "LOAD")]))
        self.assertFalse(g.step([transfer(runner, "LOAD"), transfer(heavy, "UNLOAD")]))
        self.assertEqual(runner["cargo"], ["box"])
        self.assertEqual(g._order_map["box"]["first_loaded_tick"], 2)
        self.assertAlmostEqual(g._live_freshness(g._order_map["box"]), 0.98)
