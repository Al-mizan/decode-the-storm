"""Unscored engine drills for the isolated dispatch experiments."""
import unittest
from pathlib import Path

import run
from skyfleet.engine import SimulationEngine

FREIGHT = dict(id="freight", hub_id="east", x=406, y=500, weight=12, priority="CRITICAL",
               spawn_tick=0, deadline_tick=24, expire_tick=38, base_reward=150)


def game(name, fleet, orders, **options):
    hubs = [dict(id=hub, x=x, y=500, charge_pads=1) for hub, x in (("west", 100), ("east", 320))]
    scenario = dict(id="dispatch", hubs=hubs, orders=orders, **options)
    draft = [dict(drone_class=kind, home_hub=hub) for kind, hub in fleet]
    engine = SimulationEngine(scenario, fleet_draft=draft, record_replay=False)
    path = Path(__file__).resolve().parents[1] / "experiments" / (name + ".py")
    cls, *_ = run._load_controller_class(path, sandboxed=True, suppress_output=True)
    return engine, cls(engine.get_init_config())


class DispatchDrills(unittest.TestCase):
    def test_remote_heavy_delivery_and_return(self):
        engine, bot = game("e1_heavy", [("HEAVY", "west")], [FREIGHT.copy()])
        for _ in range(25):
            engine.step(bot.decide(engine.get_observation()))
        parcel = engine._order_map["freight"]
        self.assertEqual(parcel["status"], "DELIVERED")
        self.assertLessEqual(parcel["delivered_tick"], parcel["deadline_tick"])
        self.assertIn(engine.drones[0]["status"], ("CHARGING", "DOCKED"))
        self.assertEqual((engine.invalid_actions, engine.nfz_violations), (0, 0))

    def test_remote_exception_requires_a_feasible_heavy_only_critical(self):
        for change in (dict(weight=6), dict(weight=17), dict(deadline_tick=1), dict(priority="URGENT")):
            with self.subTest(change=change):
                engine, bot = game("e1_heavy", [("HEAVY", "west")], [dict(FREIGHT, **change)])
                self.assertEqual(bot.decide(engine.get_observation())[0]["type"], "IDLE")
        engine, bot = game("e1_heavy", [("HEAVY", "west")], [FREIGHT.copy()])
        engine.drones[0]["battery"] = 10
        self.assertEqual(bot.decide(engine.get_observation())[0]["type"], "CHARGE")

    def test_crashed_heavy_no_longer_counts_as_coverage(self):
        for name in ("e1_heavy", "e2_charge", "e3_expand"):
            with self.subTest(name=name):
                fleet = [("HEAVY", "east"), ("SCOUT", "west"), ("RUNNER", "west")]
                engine, bot = game(name, fleet, [])
                engine.drones[0].update(crashed=True, status="CRASHED", battery=0)
                actions = bot.decide(engine.get_observation())
                self.assertCountEqual([a["drone_id"] for a in actions], ["D02_S", "D03_R"])
                scout = next(a for a in actions if a["drone_id"] == "D02_S")
                self.assertEqual(scout["type"], "MOVE")
                self.assertGreater(scout["x"], engine.drones[1]["x"])

    def test_pad_queue_and_outage_change_the_choice(self):
        for scouts, outage in ((0, False), (4, False), (0, True), (4, True)):
            with self.subTest(scouts=scouts, outage=outage):
                orders = [
                    dict(FREIGHT, id="long", hub_id="west", x=492, weight=6, deadline_tick=17,
                         expire_tick=20, base_reward=250),
                    dict(FREIGHT, id="short", hub_id="west", x=163, priority="URGENT", weight=3,
                         deadline_tick=16, expire_tick=25, base_reward=75),
                ]
                fleet = [("RUNNER", "west")] + [("SCOUT", "west")] * scouts
                warning = dict(id="b", hub_id="west", warn_tick=0, start_tick=1, end_tick=15)
                engine, bot = game("e2_charge", fleet, orders, hub_blackouts=[warning] if outage else [])
                for drone in engine.drones:
                    drone["battery"] = 20 if drone["drone_class"] == "RUNNER" else 1
                actions = bot.decide(engine.get_observation())
                runner = next(a for a in actions if a["drone_id"] == "D01_R")
                if scouts or outage:
                    self.assertEqual(runner["type"], "LOAD")
                    self.assertEqual(runner["order_ids"], ["short"])
                else:
                    self.assertEqual(runner["type"], "CHARGE")
                engine.step(actions)
                self.assertEqual(engine.invalid_actions, 0)

    def test_six_blocked_orders_leave_a_safe_seventh(self):
        blocked = [dict(FREIGHT, hub_id="west", id=str(i), x=238 + i, weight=6, base_reward=200)
                   for i in range(6)]
        clear = dict(FREIGHT, hub_id="west", id="clear", x=100, y=400, weight=6,
                     priority="URGENT", base_reward=70)
        zone = dict(id="restricted", x=240, y=500, radius=60, warn_tick=0, start_tick=0, end_tick=50)
        engine, bot = game("e3_expand", [("RUNNER", "west")], blocked + [clear], no_fly_zones=[zone])
        actions = bot.decide(engine.get_observation())
        self.assertEqual(actions[0].get("order_ids"), ["clear"])
        engine.step(actions)
        for _ in range(15):
            engine.step(bot.decide(engine.get_observation()))
        self.assertEqual(engine.get_score()["stats"]["ontime_orders"], 1)
        self.assertEqual((engine.invalid_actions, engine.nfz_violations), (0, 0))
