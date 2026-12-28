"""Regression checks for the saved M4 evidence and the QA tools."""
import csv
import hashlib
import json
import statistics
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from runs.qa_drill import drill
from runs.wave2_compare import safety, save_checked
from tools import bench, sweep, visualize
from skyfleet.scoring import aggregate_round_scores

RUNS = Path(__file__).resolve().parent


def read(name):
    return json.loads((RUNS / name).read_bytes())


class SweepTests(unittest.TestCase):
    def test_changing_block_reasons_and_gaps(self):
        frames = []
        for tick, status in enumerate(["WAITING_PAD", "NO_POWER", "DOCKED", "CHARGING",
                                       "DOCKED", "WAITING_PAD"]):
            frames.append(dict(tick=tick, hubs=[dict(id="H", power_status=(
                "OUTAGE" if tick in (1, 2) else "ONLINE"))],
                drones=[dict(id="D", x=0, y=0, battery=20, max_battery=100, status=status)]))
        spells = sweep.blocked_spells(dict(hubs=[dict(id="H", x=0, y=0)], frames=frames))
        self.assertEqual([(s["start"], s["status"]) for s in spells],
                         [(0, "WAITING_PAD"), (1, "NO_POWER"), (2, "OUTAGE_STANDBY"),
                          (5, "WAITING_PAD")])
        self.assertEqual(sweep.longest_block(spells), 3)

    def test_failure_counts_as_zero(self):
        result = sweep.summarize([
            dict(score=100, error="", seed=1, scenario="a"),
            dict(score=0, error="Tick timeout", seed=2, scenario="b")])
        self.assertEqual((result["errors"], result["worst_seed"], result["final_score"]), (1, 2, 35))

    def test_unsafe_report_is_kept_but_fails_check(self):
        rows = [dict(scenario="unsafe", total_score=500, error="", crashes=1, nfz=0, invalid=0,
                     init_cpu_ms=5, cpu_ms=100, max_wall_ms=2)]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "fixed.json"
            with self.assertRaisesRegex(ValueError, "unsafe"):
                save_checked(path, dict(results=rows), safety(rows))
            self.assertEqual(json.loads(path.read_bytes())["results"], rows)

    def test_sweep_refuses_to_overwrite_results(self):
        with tempfile.TemporaryDirectory() as folder:
            previous = Path(folder) / "sweep.csv"
            previous.write_text("saved")
            with patch("sys.argv", ["sweep", "--out", folder]), patch("sys.stderr"), self.assertRaises(SystemExit):
                sweep.main()
            self.assertEqual(previous.read_text(), "saved")

    def test_rebuild_summary_and_worst_map(self):
        for folder in ("qa/", "qa/baseline/"):
            report = read(folder + "sweep.json")
            rows = report["results"]
            self.assertEqual([r["seed"] for r in rows], list(range(620000, 620030)))
            self.assertEqual(sweep.summarize(rows), report["summary"])
            for n in (15, 25):
                self.assertEqual(sweep.summarize(rows[:n]), report["prefixes"][str(n)])
            self.assertEqual(sweep.make_unseen(report["summary"]["worst_seed"]),
                             read(folder + "worst_scenario.json"))

    def test_chart_rejects_mismatched_suites(self):
        series = read("qa/comparison.json")
        series["Baseline"]["public"].popitem()
        with self.assertRaisesRegex(ValueError, "different public maps"):
            visualize.compare(series)

    def test_chart_requires_current_bytes_and_harness(self):
        rows = [dict(suite=s, scenario=p.stem, scenario_hash=bench.digest(p.read_bytes()), total_score=1)
                for s, p in bench.list_suite_paths("all", complete=True)]
        report = dict(results=rows, suite_fingerprint=bench.suite_hash(rows),
                      engine_fingerprint=bench.ENGINE, benchmark_version=bench.VERSION,
                      limits_ms=bench.LIMITS, sandboxed=True)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "scores.json"
            path.write_text(json.dumps(report))
            self.assertEqual(len(visualize.read_series(path)["public"]), 4)
            for key in ("engine_fingerprint", "benchmark_version", "suite_fingerprint", "limits_ms", "sandboxed"):
                with self.subTest(key=key), self.assertRaises(ValueError):
                    path.write_text(json.dumps({**report, key: None}))
                    visualize.read_series(path)
            # A stale input remains invalid even if the report is internally consistent.
            for changed in (rows[:-1], [dict(rows[0], scenario_hash="0" * 64), *rows[1:]]):
                path.write_text(json.dumps(dict(report, results=changed, suite_fingerprint=bench.suite_hash(changed))))
                with self.assertRaises(ValueError):
                    visualize.read_series(path)


class SprintTests(unittest.TestCase):
    def test_saved_d_controllers_match_the_sprint(self):
        controllers = read("sprint/report.json")["controllers"]
        for key in ("d1", "d2", "d3"):
            data = controllers[key]
            source = RUNS.parent / data["source"]
            self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), data["sha256"])

    def test_frozen_rounds_and_paired_gains(self):
        for folder in ("sprint", "review"):
            with self.subTest(folder=folder):
                self.check_rounds(folder)

    def check_rounds(self, folder):
        report = read(f"{folder}/report.json")
        with (RUNS / folder / "scores.csv").open(encoding="utf-8") as stream:
            rows = list(csv.DictReader(stream))
        with (RUNS.parent / "scripts/sprint/cases.csv").open(encoding="utf-8-sig") as stream:
            frozen = list(csv.DictReader(stream))
        keys = ("suite", "group", "scenario", "scenario_hash")
        self.assertEqual([tuple(r[k] for k in keys) for r in rows[17:]],
                         [tuple(r[k] for k in keys) for r in frozen])
        for name, data in report["controllers"].items():
            if folder == "review":
                self.assertEqual(bench.digest((RUNS.parent / data["source"]).read_bytes()), data["sha256"])
                qa = read("review/qa.json")["controllers"][name]
                self.assertEqual(qa["sha256"], data["sha256"])
                self.assertEqual(qa["summary"]["count"], 30)
                for field in ("crashes", "nfz", "invalid", "errors"):
                    self.assertEqual(qa["summary"][field], 0)
            for suite, summary in data["fixed"].items():
                scores = [float(r[name]) for r in rows if r["suite"] == suite]
                self.assertEqual(aggregate_round_scores(scores)["final_score"], summary["final"])
            for suite, count in (("development", 7), ("validation", 10)):
                result = data[suite]
                groups = [[float(r[name]) for r in rows if r["suite"] == suite
                           and r["group"] == str(i)] for i in range(1, count + 1)]
                self.assertTrue(all(len(g) == 7 for g in groups))
                finals = [aggregate_round_scores(g)["final_score"] for g in groups]
                self.assertEqual(result["finals"], finals)
                self.assertAlmostEqual(result["mean"], statistics.mean(finals), places=6)
                self.assertEqual(result["p10"], sorted(x for g in groups for x in g)[(7*count-1)//10])
                if name != "base":
                    base = report["controllers"]["base"][suite]["finals"]
                    delta = [round(b-a, 2) for a, b in zip(base, finals)]
                    pair = result["vs_base"]
                    self.assertEqual(pair["differences"], delta)
                    self.assertEqual(pair["wins"], sum(x > 0 for x in delta))
                    self.assertAlmostEqual(pair["mean_gain"], statistics.mean(delta), places=6)

    def test_frontier_recording_cues(self):
        a, b = [read(f"sprint/{slot}_pub04.json") for slot in ("base", "final")]
        for key in ("scenario_id", "seed", "hubs", "engine_version"):
            self.assertEqual(a[key], b[key])
        for replay, scan, score in ((a, 40, 100.22), (b, 41, 599.33)):
            self.assertEqual([f["tick"] for f in replay["frames"]], list(range(240)))
            self.assertEqual(replay["final_score"]["total_score"], score)
            self.assertEqual([(e["tick"], e["revealed_count"]) for e in replay["events"]
                              if e["type"] == "RECON_SCAN"], [(scan, 8)])
        for tick, drone, cargo, team_times, starter_times in (
                (45, "D08_S", ["HO004", "HO007"], [53, 56], [62, 65]),
                (51, "D06_R", ["HO001", "HO003"], [64, 67], [70, 79])):
            pickup = next(d for d in b["frames"][tick]["drones"] if d["id"] == drone)
            self.assertEqual((pickup["debug_label"], pickup["cargo"]), ("pair CRITICAL", cargo))
            for replay, times in ((a, starter_times), (b, team_times)):
                drops = {e["order_id"]: e for e in replay["events"] if e["type"] == "DELIVERY"}
                self.assertEqual([drops[o]["tick"] for o in cargo], times)
                self.assertTrue(all(drops[o]["ontime"] == (replay is b or tick == 45) for o in cargo))
                if replay is b:
                    self.assertTrue(all(drops[o]["drone_id"] == drone for o in cargo))


class ReplayTests(unittest.TestCase):
    def test_comparisons_match_scores_and_timeline(self):
        series = read("qa/comparison.json")
        scores = {}
        for slot, name, folder in (("base", "Baseline", "qa/baseline/"),
                                   ("final", list(series)[-1], "qa/")):
            rows = read(folder + "sweep.json")["results"]
            scores[slot] = {r["scenario"]: r["score"] for r in rows}
            scores[slot].update(series[name]["public"])
        for tag in ("pub03", "pub04", "frontier", "worst", "recovery", "diversion"):
            with self.subTest(tag=tag):
                base = read(f"base_{tag}.json")
                team = read(f"final_{tag}.json")
                for key in ("seed", "scenario_id", "hubs", "max_ticks", "engine_version"):
                    self.assertEqual(base[key], team[key])
                for slot, replay in (("base", base), ("final", team)):
                    self.assertEqual([f["tick"] for f in replay["frames"]], list(range(240)))
                    self.assertEqual(replay["final_score"]["total_score"],
                                     scores[slot][replay["scenario_id"]])
                    self.assertIn(replay["team_name"], ("bot", "team_bot"))

    def test_drill_and_delayed_reassignment(self):
        fixture = read("qa/engine_drill.json")
        self.assertEqual(fixture["team_name"], "Scripted QA drill")
        expected = [dict(tick=16, order="O087", sender="D01_H", receiver="D02_R", hub="J")]
        self.assertEqual(sweep.handoffs(fixture), expected)
        self.assertEqual(sweep.handoffs(drill()), expected)
        delayed = read("final_recovery.json")
        self.assertFalse(sweep.handoffs(delayed))
        self.assertTrue(any(e["type"] == "UNLOAD" and "HO001" in e["order_ids"]
                            for e in delayed["events"]))
        self.assertTrue(any(e.get("order_id") == "HO001" and e["drone_id"] == "D02_R"
                            and e["type"] == "DELIVERY" for e in delayed["events"]))


if __name__ == "__main__":
    unittest.main()
