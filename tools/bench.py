#!/usr/bin/env python3
"""Official-engine benchmark wrapper across public, synthetic, and adversarial suites.

Reuses the official sandbox loader, scenario runner and scoring functions.
The worker records a timestamp around decide() so a stuck bot can be stopped.
"""

from __future__ import annotations

import argparse
import csv
import json
import multiprocessing
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import run as official_run  # noqa: E402
from skyfleet.scoring import aggregate_round_scores  # noqa: E402
from skyfleet.security import validate_bot_source  # noqa: E402


def public_maps(root: Path) -> list[Path]:
    paths = sorted((root / "scenarios").glob("*.json"))
    if len(paths) != 4:
        raise ValueError(f"Expected 4 official public maps, found {len(paths)}.")
    return paths


def list_suite_paths(suite: str) -> list[tuple[str, Path]]:
    suites = ("public", "synthetic", "adversarial") if suite == "all" else (suite,)
    out: list[tuple[str, Path]] = []
    for s in suites:
        paths = public_maps(ROOT) if s == "public" else sorted((ROOT / "synthetic_scenarios" / s).glob("*.json"))
        if not paths or (s == "synthetic" and len(paths) < 7):
            raise ValueError(f"Incomplete {s} suite ({len(paths)} maps). Run tools/stress_gen.py.")
        out.extend((s, path) for path in paths)
    if suite == "all" and sum(s != "public" for s, _ in out) < 10:
        raise ValueError("Expected at least 10 private-proxy maps. Run tools/stress_gen.py.")
    return out


def timing_error(result: dict[str, Any]) -> str:
    limits = (
        ("init_cpu_ms", official_run.MAX_INIT_CPU_MS),
        ("cpu_total_ms", official_run.MAX_TOTAL_CPU_MS),
        ("max_tick_ms", official_run.MAX_TICK_WALL_MS),
    )
    return ", ".join(
        f"{key}={result[key]} exceeds {limit} ms"
        for key, limit in limits if result[key] > limit
    )


class TickTimeout(TimeoutError):
    def __init__(self, elapsed_ms: float):
        self.elapsed_ms = round(elapsed_ms, 3)
        super().__init__(f"max_tick_ms={self.elapsed_ms} exceeds {official_run.MAX_TICK_WALL_MS} ms")


def _run_map(snapshot, path, tag, tick_start, output):
    """Run one map in isolation. Only the official runner measures CPU and scores."""
    try:
        cls, _, module, load_ms = official_run._load_controller_class(
            snapshot, sandboxed=True, suppress_output=True
        )

        class WatchedController:
            def __init__(self, config):
                self.controller = cls(config)
                if hasattr(self.controller, "select_fleet"):
                    self.select_fleet = self.controller.select_fleet

            def decide(self, state):
                tick_start.value = time.perf_counter()
                try:
                    return self.controller.decide(state)
                finally:
                    tick_start.value = -1  # Between ticks, past initialization.

        result = official_run._run_single_scenario(
            WatchedController, path, record_replay=False, team_name=tag,
            bot_mod=module, load_cpu_ms=load_ms, suppress_output=True,
        )
        output.send(result)
    except Exception as exc:
        output.send(f"{type(exc).__name__}: {exc}")
    finally:
        output.close()


def run_map(snapshot: Path, path: Path, tag: str) -> dict[str, Any]:
    # The official runner only reports elapsed times after the last tick.
    # A separate process lets us stop even an infinite loop inside decide().
    ctx = multiprocessing.get_context("spawn")
    tick_start = ctx.RawValue("d", 0)
    reader, writer = ctx.Pipe(duplex=False)
    worker = ctx.Process(target=_run_map, args=(snapshot, path, tag, tick_start, writer))
    worker.start()
    writer.close()
    started = time.perf_counter()
    try:
        while not reader.poll(0.05):
            now = time.perf_counter()
            tick = tick_start.value
            if tick > 0 and (now - tick) * 1000 > official_run.MAX_TICK_WALL_MS:
                raise TickTimeout((now - tick) * 1000)
            # This local guard applies only before the first decision. The
            # official limits for startup and total decisions are CPU limits.
            if tick == 0 and now - started > 60:
                raise TimeoutError("benchmark worker stalled before its first tick for 60 seconds")
        result = reader.recv()
        if isinstance(result, str):
            raise RuntimeError(result)
        return result
    finally:
        reader.close()
        worker.join(0.1)
        if worker.is_alive():
            worker.terminate()
            worker.join()
        worker.close()


def summarize_suite(rows: list[dict[str, Any]]) -> dict[str, Any]:
    scores = [r["total_score"] for r in rows]
    agg = aggregate_round_scores(scores)
    return {
        "count": len(rows),
        "final": agg["final_score"],
        "avg": agg["avg_score"],
        "min": agg["min_score"],
        "crashes": sum(r["crashes"] for r in rows),
        "nfz": sum(r["nfz"] for r in rows),
        "invalid": sum(r["invalid"] for r in rows),
        "max_cpu_ms": round(max(r["cpu_ms"] for r in rows), 2),
        "max_wall_ms": round(max(r["max_wall_ms"] for r in rows), 3),
        "errors": sum(1 for r in rows if r["error"]),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark SkyFleetController on official engine.")
    parser.add_argument("--bot", default="submissions/team_bot.py", help="Path to single-file controller.")
    parser.add_argument("--tag", default="", help="Optional label for saved runs/latest_<tag>.json.")
    parser.add_argument("--suite", choices=("all", "public", "synthetic", "adversarial"), default="all")
    args = parser.parse_args()

    bot_path = (ROOT / args.bot).resolve()
    if not bot_path.is_file():
        print(f"[bench] ERROR: Bot file not found: {bot_path}", file=sys.stderr)
        return 1

    tag = args.tag or bot_path.stem
    if "/" in tag or "\\" in tag:
        parser.error("--tag must be a filename label")
    try:
        source = bot_path.read_text(encoding="utf-8-sig")
        items = list_suite_paths(args.suite)
    except (OSError, ValueError) as exc:
        print(f"[bench] {exc}", file=sys.stderr)
        return 1
    ok, errs = validate_bot_source(source)
    if not ok:
        print("[bench] FAILED AST security check:", file=sys.stderr)
        for e in errs:
            print(f"  - {e}", file=sys.stderr)
        return 1

    # A teammate may save a new controller while a benchmark is in progress.
    # Reload only the exact source that passed AST validation.
    with tempfile.TemporaryDirectory() as tmp:
        snapshot = Path(tmp) / bot_path.name
        snapshot.write_text(source, encoding="utf-8")
        return benchmark(bot_path, snapshot, items, tag, args.suite)


def benchmark(bot_path: Path, snapshot: Path, items: list[tuple[str, Path]], tag: str, suite: str) -> int:
    rows: list[dict[str, Any]] = []
    by_suite: dict[str, list[dict[str, Any]]] = {}

    print(f"\n=== BENCH: {bot_path.name} (tag={tag}, suite={suite}, n={len(items)}) ===")
    print(f"{'scenario':<30} {'suite':<11} {'score':>7} {'val':>6} {'sla':>5} {'eff':>5} {'safe':>5} {'earl':>5} {'dlv':>7} {'rcn':>4} {'cr':>2} {'nfz':>3} {'inv':>3} {'cpu':>6}")
    print("-" * 122)

    for suite_name, path in items:
        try:
            res = run_map(snapshot, path, tag)
            sc = res["score"]
            comp = sc["components"]
            st = sc["stats"]
            # The official runner reports times but does not zero the score.
            error = timing_error(res)
            row = {
                "scenario": path.stem,
                "suite": suite_name,
                "total_score": 0.0 if error else float(sc["total_score"]),
                "val": float(comp["delivery_value"]),
                "sla": float(comp["ontime_sla"]),
                "eff": float(comp["energy_efficiency"]),
                "safe": float(comp["fleet_safety"]),
                "early": float(comp["early_bonus"]),
                "delivered": int(st["delivered_orders"]),
                "total_orders": int(st["total_orders"]),
                "recon_scanned": int(st["recon_scanned"]),
                "recon_total": int(st["recon_total"]),
                "crashes": int(st["crashed_drones"]),
                "nfz": int(st["nfz_violations"]),
                "invalid": int(st["invalid_actions"]),
                "init_cpu_ms": float(res["init_cpu_ms"]),
                "cpu_ms": float(res["cpu_total_ms"]),
                "max_wall_ms": float(res["max_tick_ms"]),
                "error": error,
            }
        except Exception as exc:  # noqa: BLE001 — keep running remaining scenarios like official grader
            row = {
                "scenario": path.stem,
                "suite": suite_name,
                "total_score": 0.0,
                "val": 0.0,
                "sla": 0.0,
                "eff": 0.0,
                "safe": 0.0,
                "early": 0.0,
                "delivered": 0,
                "total_orders": 0,
                "recon_scanned": 0,
                "recon_total": 0,
                "crashes": 0,
                "nfz": 0,
                "invalid": 0,
                "init_cpu_ms": 0.0,
                "cpu_ms": 0.0,
                "max_wall_ms": exc.elapsed_ms if isinstance(exc, TickTimeout) else 0.0,
                "error": f"{type(exc).__name__}: {exc}",
            }
        rows.append(row)
        by_suite.setdefault(suite_name, []).append(row)
        dlv = f"{row['delivered']}/{row['total_orders']}"
        rcn = f"{row['recon_scanned']}/{row['recon_total']}"
        suffix = f"  ERR:{row['error']}" if row["error"] else ""
        print(
            f"{row['scenario']:<30} {suite_name:<11} {row['total_score']:>7.2f} "
            f"{row['val']:>6.1f} {row['sla']:>5.1f} {row['eff']:>5.1f} {row['safe']:>5.1f} {row['early']:>5.1f} "
            f"{dlv:>7} {rcn:>4} {row['crashes']:>2} {row['nfz']:>3} {row['invalid']:>3} {row['cpu_ms']:>6.1f}{suffix}"
        )

    summary = {s: summarize_suite(r) for s, r in sorted(by_suite.items())}
    print("\n--- SUITE SUMMARY (Final = 0.70 * Avg + 0.30 * Min) ---")
    print(f"{'suite':<12} {'n':>2} {'FINAL':>7} {'avg':>7} {'min':>7} {'cr':>3} {'nfz':>3} {'inv':>3} {'err':>3} {'max_cpu':>8} {'max_wall':>8}")
    for s, st in summary.items():
        print(
            f"{s:<12} {st['count']:>2} {st['final']:>7.2f} {st['avg']:>7.2f} {st['min']:>7.2f} "
            f"{st['crashes']:>3} {st['nfz']:>3} {st['invalid']:>3} {st['errors']:>3} {st['max_cpu_ms']:>8.1f} {st['max_wall_ms']:>8.3f}"
        )

    runs_dir = ROOT / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    out_json = runs_dir / f"latest_{tag}.json"
    out_json.write_text(
        json.dumps({"tag": tag, "bot": str(bot_path), "summary": summary, "results": rows}, indent=2) + "\n",
        encoding="utf-8",
    )
    with (runs_dir / f"latest_{tag}.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    return 1 if any(r["error"] for r in rows) else 0


if __name__ == "__main__":
    raise SystemExit(main())
