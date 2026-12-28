#!/usr/bin/env python3
"""Unseen-seed worst-case generalization sweep for Decode the Storm (M4 owns).

Generates fresh engine-valid scenarios from disjoint seeds, runs them through the
official sandboxed `skyfleet` engine, and reports `0.70*Avg + 0.30*Min` plus the
single worst map (remember Min counts 30% of Private Final!).
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import run as official_run  # noqa: E402
from skyfleet.scoring import aggregate_round_scores  # noqa: E402
from skyfleet.security import validate_bot_source  # noqa: E402
from tools.stress_gen import build_scenario  # noqa: E402


def _make_unseen(idx: int, seed: int) -> dict[str, Any]:
    archetypes = [
        dict(biome="valley", budget=780, n_orders=165, n_storms=1, n_nfzs=1, blackout_plan=[(0, 90, 40)], n_recon=1, hidden_per_recon=6),
        dict(biome="coastal_gale", budget=920, n_orders=175, max_wind=22.0, n_storms=2, n_surges=2, n_nfzs=2, n_recon=1, hidden_per_recon=8),
        dict(biome="urban_night", budget=860, n_orders=190, perish_prob=0.60, crit_prob=0.35, tight_deadline_mult=0.85, blackout_plan=[(0, 60, 40), (1, 130, 40)], n_storms=1, n_nfzs=2, n_recon=1, hidden_per_recon=6),
        dict(biome="mountain_frontier", budget=980, n_orders=160, heavy_prob=0.45, relay_prob=0.45, n_storms=2, n_surges=1, n_nfzs=1, blackout_plan=[(2, 100, 40)], n_recon=2, hidden_per_recon=6),
        dict(biome="archipelago", budget=700, n_orders=180, max_wind=24.0, n_storms=2, n_surges=1, n_nfzs=2, blackout_plan=[(0, 70, 40), (2, 140, 40)], n_recon=1, hidden_per_recon=8),
    ]
    cfg = archetypes[idx % len(archetypes)]
    return build_scenario(f"unseen_{idx+1:03d}_{cfg['biome']}", f"Unseen {idx+1}", seed=seed, **cfg)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run unseen-seed generalization sweep on official engine.")
    parser.add_argument("--bot", default="submissions/team_bot.py")
    parser.add_argument("--seeds", type=int, default=10)
    parser.add_argument("--base-seed", type=int, default=90000)
    args = parser.parse_args()

    bot_path = (ROOT / args.bot).resolve() if not Path(args.bot).is_absolute() else Path(args.bot).resolve()
    source = bot_path.read_text(encoding="utf-8-sig", errors="replace")
    ok, errs = validate_bot_source(source)
    if not ok:
        print("[sweep] FAILED AST security check:", errs, file=sys.stderr)
        return 1

    cls, _, bot_mod, load_cpu_ms = official_run._load_controller_class(
        bot_path, sandboxed=True, suppress_output=True
    )

    rows: list[tuple[str, float, int, int, int, float]] = []
    with tempfile.TemporaryDirectory() as tmp:
        tdir = Path(tmp)
        for i in range(max(1, args.seeds)):
            sc = _make_unseen(i, args.base_seed + i)
            p = tdir / f"{sc['id']}.json"
            p.write_text(json.dumps(sc), encoding="utf-8")
            res = official_run._run_single_scenario(
                cls, p, record_replay=False, team_name="sweep", bot_mod=bot_mod, load_cpu_ms=load_cpu_ms, suppress_output=True
            )
            st = res["score"]["stats"]
            rows.append((sc["id"], float(res["score"]["total_score"]), int(st["crashed_drones"]), int(st["nfz_violations"]), int(st["invalid_actions"]), float(res["cpu_total_ms"])))

    scores = [r[1] for r in rows]
    agg = aggregate_round_scores(scores)
    worst = min(rows, key=lambda r: r[1])
    print(f"\n=== UNSEEN SWEEP: {bot_path.name} (n={len(rows)}, base_seed={args.base_seed}) ===")
    print(f"  FINAL (0.70*Avg + 0.30*Min) = {agg['final_score']:.2f}  |  Avg = {agg['avg_score']:.2f}  |  Min = {agg['min_score']:.2f}")
    print(f"  Totals: crashes={sum(r[2] for r in rows)}  nfz={sum(r[3] for r in rows)}  invalid={sum(r[4] for r in rows)}  max_cpu={max(r[5] for r in rows):.1f} ms")
    print(f"  Worst map: {worst[0]} (score={worst[1]:.2f}, crashes={worst[2]}, nfz={worst[3]}, inv={worst[4]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
