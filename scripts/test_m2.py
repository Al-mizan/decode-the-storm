"""Run with python -m unittest scripts.test_m2 from the repository root."""

import io
import json
import math
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from skyfleet.engine import SimulationEngine
from skyfleet.validator import validate_fleet_draft
from tools import bench, pack, stress_gen


class ScenarioTests(unittest.TestCase):
    def test_seeded_suites(self):
        for seed in (1000, 12345):
            synthetic = stress_gen.make_synthetic_suite(seed)
            adversarial = stress_gen.make_adversarial_suite(seed + 4000)
            self.assertEqual(synthetic, stress_gen.make_synthetic_suite(seed))
            self.assertEqual(adversarial, stress_gen.make_adversarial_suite(seed + 4000))
            self.assertGreaterEqual(len(synthetic), 7)
            for scenario in synthetic + adversarial:
                with self.subTest(seed=seed, scenario=scenario["id"]):
                    engine = SimulationEngine(scenario, record_replay=False)
                    cfg = engine.get_init_config()
                    hubs = {h["id"] for h in cfg["hubs"]}
                    _, errors = validate_fleet_draft(
                        cfg["default_fleet"], cfg["fleet_budget"], cfg["max_fleet_size"], hubs
                    )
                    self.assertEqual(errors, [])
                    self.assertTrue(680 <= cfg["fleet_budget"] <= 1000)
                    self.assertIn(len(engine.storms), (2, 3))
                    self.assertTrue(all(s["surges"] for s in engine.storms))
                    orders = scenario["orders"] + scenario["hidden_orders"]
                    self.assertTrue(145 <= len(orders) <= 205)
                    self.assertEqual(len({o["id"] for o in orders}), len(orders))
                    self.assertTrue(all(o["origin_hub_id"] in hubs for o in orders))
                    self.assertEqual(sum(z["hidden_order_count"] for z in cfg["initial_recon_zones"]),
                                     len(scenario["hidden_orders"]))
                    self.assertEqual(engine.get_score(as_of_tick=239)["stats"]["spawned_orders"], len(orders))

    def test_stress_patterns(self):
        maps = {s["id"]: s for s in stress_gen.make_synthetic_suite() + stress_gen.make_adversarial_suite()}
        cargo = maps["syn_02_heavy_cargo"]["orders"]
        for start in (25, 90, 155):
            burst = [o for o in cargo if start <= o["spawn_tick"] <= start + 4 and o["weight"] > 7.5]
            self.assertGreaterEqual(len(burst), 8)
        zones = maps["adv_02_nfz_corridor_wall"]["no_fly_zones"]
        self.assertLess(max(z["start_tick"] for z in zones), min(z["end_tick"] for z in zones))
        for a, b in zip(zones, zones[1:]):
            self.assertLess(math.hypot(a["x"] - b["x"], a["y"] - b["y"]), a["radius"] + b["radius"])
        a, b = maps["syn_08_hidden_recon_surge"]["recon_zones"]
        self.assertGreater(math.hypot(a["x"] - b["x"], a["y"] - b["y"]), 320)
        self.assertGreater(min(a["active_tick"], b["active_tick"]), 100)


class HarnessTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.bot = self.root / "example.py"
        self.bot.write_bytes((bench.ROOT / "bot.py").read_bytes())

    def run_tool(self, tool, *args):
        with patch.object(tool, "ROOT", self.root), patch.object(sys, "argv", ["tool", "--bot", str(self.bot), *args]):
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                return tool.main()

    def test_incomplete_suite(self):
        with patch.object(bench, "ROOT", self.root):
            with self.assertRaises(ValueError):
                bench.list_suite_paths("synthetic")

    def test_timeout_counts_as_zero_and_remaining_maps_run(self):
        paths = bench.list_suite_paths("public")[:2]
        simulate = bench.official_run._run_single_scenario

        def timed_run(cls, path, **kwargs):
            result = simulate(cls, path, **kwargs)
            if path == paths[0][1]:
                result["max_tick_ms"] = bench.official_run.MAX_TICK_WALL_MS + 1
            return result

        with patch.object(bench, "list_suite_paths", return_value=paths), \
                patch.object(bench.official_run, "_run_single_scenario", side_effect=timed_run):
            self.assertEqual(self.run_tool(bench), 1)
        report = json.loads((self.root / "runs/latest_example.json").read_text(encoding="utf-8"))
        first, second = report["results"]
        self.assertEqual(first["total_score"], 0)
        self.assertIn("max_tick_ms", first["error"])
        self.assertGreater(second["total_score"], 0)
        self.assertEqual(report["summary"]["public"]["final"], round(0.70 * (second["total_score"] / 2), 2))

    def test_reject_disallowed_import_before_loading_or_packaging(self):
        self.bot.write_text("import os\n", encoding="utf-8")
        with patch.object(bench, "list_suite_paths", return_value=bench.list_suite_paths("public")), \
                patch.object(bench.official_run, "_load_controller_class") as load:
            self.assertEqual(self.run_tool(bench), 1)
            load.assert_not_called()
        self.assertEqual(self.run_tool(pack), 1)
        self.assertFalse((self.root / "dist/TEAM_CODE.py").exists())

    def test_failed_verification_preserves_previous_package(self):
        self.assertEqual(self.run_tool(pack, "--team-code", "TEST-1"), 0)
        package = self.root / "dist/TEST-1.py"
        original = self.bot.read_bytes()
        self.bot.write_bytes(original + b"\n# changed\n")
        with patch.object(pack.subprocess, "run") as verify:
            verify.return_value.returncode = 1
            self.assertEqual(self.run_tool(pack, "--team-code", "TEST-1", "--verify"), 1)
            self.assertEqual(verify.call_args.args[0][-4:], ["--bot", str(package), "--check", "--all"])
        self.assertEqual(package.read_bytes(), original)
