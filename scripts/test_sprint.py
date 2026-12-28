"""M2 sprint regressions. No blind inputs are accessed."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from m2_common import bench, final
from sprint_cases import encode, freeze, inventory, make_case, check_profile, FAMILIES
from sprint_check import paired, rounds, safety
from sprint_receipt import receipt


class SprintTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.path = Path(cls.tmp.name) / "dev"
        cls.digest = freeze(cls.path, "development")
        cls.data = inventory(cls.path, cls.digest)

    def report(self, data, score):
        rows = [dict(m, total_score=score, crashes=0, nfz=0, invalid=0, error="",
                     max_wall_ms=15, cpu_ms=500, init_cpu_ms=10) for m in data["maps"]]
        return dict(suite_fingerprint=data["suite_fingerprint"], results=rows,
                    engine_fingerprint=bench.ENGINE, benchmark_version=bench.VERSION,
                    sandboxed=True, limits_ms=bench.LIMITS, commit="unit-test",
                    manifest=self.digest, fixed_fingerprint="same", trees={}, official={"passed": True},
                    fixed_min={"synthetic": 480}, fixed_safety=safety(rows))

    def test_reproducible_and_varied(self):
        other = self.path.parent / "copy"
        self.assertEqual(freeze(other, "development"), self.digest)
        self.assertEqual(len(self.data["maps"]), 50)
        self.assertEqual(sum(m["group"] is None for m in self.data["maps"]), 1)
        with self.assertRaises(FileExistsError):
            freeze(other, "development")
        for family in FAMILIES:
            a, b = make_case(41, family), make_case(42, family)
            check_profile(a, family)
            self.assertNotEqual([(h["x"], h["y"]) for h in a["hubs"]],
                                [(h["x"], h["y"]) for h in b["hubs"]])

    def test_group_tampering(self):
        other = self.path.parent / "modified"
        other.mkdir()
        manifest = copy.deepcopy(self.data)
        manifest["maps"][0]["group"] = 2
        (other / "manifest.json").write_bytes(encode(manifest))
        with self.assertRaisesRegex(ValueError, "Manifest"):
            inventory(other, self.digest)

    def test_map_tampering(self):
        other = self.path.parent / "changed"
        sha = freeze(other, "development")
        (other / (self.data["maps"][0]["scenario"] + ".json")).write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "Map bytes"):
            inventory(other, sha)

    def test_rounds_exclude_diagnostic_from_score_only(self):
        rep = self.report(self.data, 600)
        rep["results"][0]["total_score"] = 400
        rep["results"][-1].update(total_score=5, invalid=1)
        result = rounds(self.data, rep)
        self.assertEqual(result["finals"], [520] + [600]*6)
        self.assertEqual(result["mean"], round(4120/7, 6))
        self.assertNotEqual(result["mean"], final([r["total_score"] for r in rep["results"]]))
        self.assertEqual(result["minimum"], 400)
        self.assertEqual(result["safety"]["invalid"], 1)

    def test_incidents_and_official_limits_block_promotion(self):
        row = self.report(self.data, 600)["results"][0]
        for field, value in (("crashes", 1), ("nfz", 1), ("invalid", 1), ("error", "failed"),
                             ("init_cpu_ms", 5001), ("cpu_ms", 30001), ("max_wall_ms", 2001),
                             ("max_wall_ms", -1), ("cpu_ms", float("nan")), ("init_cpu_ms", None)):
            with self.subTest(field=field, value=value):
                self.assertEqual(safety([{**row, field: value}])["issues"], [row["scenario"]])
        limit = safety([dict(row, init_cpu_ms=5000, cpu_ms=30000, max_wall_ms=2000)])
        self.assertEqual(limit["issues"], [])
        self.assertEqual(limit["target_misses"], [row["scenario"]])

    def test_pairing_by_identity_and_seventh_lowest(self):
        folder = self.path.parent / "val"
        sha = freeze(folder, "validation")
        data = inventory(folder, sha)
        a, b = self.report(data, 0), self.report(data, 0)
        for i in range(70):
            a["results"][i]["total_score"] = 500+i
            b["results"][i]["total_score"] = 505+i
        a["manifest"] = b["manifest"] = sha
        b["results"].reverse()
        b["results"][0]["cpu_ms"] = 5000
        b["fixed_min"]["synthetic"] -= 0.01
        out = paired(data, sha, a, b)
        self.assertEqual(out["fallback"]["p10"], 506)
        self.assertEqual(out["differences"], [5]*10)
        self.assertTrue(out["validation_gain_met"])
        self.assertTrue(out["timing_review"])
        self.assertEqual(out["fixed_minimum_regressions"], ["synthetic"])
        b["results"][0]["nfz"] = 1
        self.assertTrue(paired(data, sha, a, b)["unsafe"])
        b["results"].pop()
        with self.assertRaises(ValueError):
            paired(data, sha, a, b)

    def test_mismatched_package_is_rejected(self):
        source = self.path.parent / "source.py"
        package = self.path.parent / "DD-2026-E1056459.py"
        source.write_bytes(b"a")
        package.write_bytes(b"b")
        with self.assertRaisesRegex(ValueError, "Source and package differ"):
            receipt("46cd17b", source, package, {}, {})


if __name__ == "__main__":
    unittest.main()
