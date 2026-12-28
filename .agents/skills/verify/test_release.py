"""Regression checks for the release report rules. Run with unittest discovery."""

from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
import tempfile
import unittest

from release import check_package, check_rows


class ReleaseReports(unittest.TestCase):
    def setUp(self):
        self.row = dict(seed=1, crashes=0, nfz=0, invalid=0, error="",
                        init_cpu_ms=20, cpu_ms=500, max_wall_ms=15)

    def test_package_conflict_preserves_existing_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            package = Path(folder).resolve() / "team.py"
            check_package(package, b"selected")
            package.write_bytes(b"fallback")
            check_package(package, b"fallback")
            with self.assertRaisesRegex(ValueError, "Different package"):
                check_package(package, b"selected")
            self.assertEqual(package.read_bytes(), b"fallback")

    def test_reordered_complete_suite(self):
        check_rows([dict(self.row, seed=2), self.row], {1, 2}, "seed")

    def test_wrong_membership_or_count(self):
        for ids in ([1], [1, 1], [1, 3], [1, 2, 3]):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                check_rows([dict(self.row, seed=i) for i in ids], {1, 2}, "seed")

    def test_last_map_incident_blocks_release(self):
        for field, value in (("error", "timeout"), ("nfz", 1), ("invalid", 1), ("crashes", 1),
                             ("init_cpu_ms", 5001), ("cpu_ms", 30001), ("max_wall_ms", 2001),
                             ("max_wall_ms", float("nan")), ("cpu_ms", -1)):
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                bad = dict(self.row, seed=2)
                bad[field] = value
                check_rows([self.row, bad], {1, 2}, "seed")

    def test_team_target_is_a_warning_at_official_limit(self):
        row = dict(self.row, scenario="example", init_cpu_ms=5000, cpu_ms=30000, max_wall_ms=2000)
        with redirect_stderr(StringIO()) as notices:
            check_rows([row], {"example"}, "scenario")
        self.assertIn("example", notices.getvalue())
