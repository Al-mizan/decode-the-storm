#!/usr/bin/env python3
"""Render video-ready comparison chart PNG from `runs/latest_*.json` bench outputs."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("[visualize] matplotlib not installed — skipping chart.", file=sys.stderr)
        return 0

    runs_dir = ROOT / "runs"
    files = sorted(runs_dir.glob("latest_*.json"))
    # Filter to Decode the Storm format (`final` key inside summary suites)
    runs: dict[str, dict] = {}
    for p in files:
        data = json.loads(p.read_text(encoding="utf-8"))
        summary = data.get("summary", {})
        if summary and any("final" in v for v in summary.values()):
            runs[data.get("tag", p.stem)] = data

    if not runs:
        print("[visualize] No Decode the Storm bench JSON files found in runs/.", file=sys.stderr)
        return 1

    suites = sorted({s for d in runs.values() for s in d["summary"]})
    tags = list(runs.keys())
    palette = ["#8c96a5", "#1f6feb", "#1a7f37", "#9a6700", "#8250df"]

    fig, ax = plt.subplots(figsize=(9.6, 5.0), dpi=160)
    bar_w = 0.72 / len(tags)
    xs = list(range(len(suites)))

    for i, tag in enumerate(tags):
        offsets = [x + (i - (len(tags) - 1) / 2) * bar_w for x in xs]
        finals = [runs[tag]["summary"].get(s, {}).get("final", 0.0) for s in suites]
        mins = [runs[tag]["summary"].get(s, {}).get("min", 0.0) for s in suites]
        bars = ax.bar(offsets, finals, width=bar_w, label=f"{tag} (0.7A+0.3M)", color=palette[i % len(palette)], edgecolor="white")
        ax.scatter(offsets, mins, color="#d1242f", zorder=5, s=30, label="Min scenario" if i == 0 else None)
        for rect, val in zip(bars, finals):
            ax.text(rect.get_x() + rect.get_width() / 2, val + 12, f"{val:.0f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    ax.set_xticks(xs)
    ax.set_xticklabels([s.upper() for s in suites], fontweight="bold")
    ax.set_ylabel("Score (0.70 × Avg + 0.30 × Min)")
    ax.set_title("Decode the Storm — Controller Comparison Across Public, Synthetic & Adversarial\n(red dots = worst-case single scenario score)")
    ax.set_ylim(0, max(1060.0, max(runs[t]["summary"][s]["final"] for t in tags for s in runs[t]["summary"]) + 100.0))
    ax.grid(axis="y", alpha=0.25)
    ax.legend(frameon=False, ncol=min(4, len(tags) + 1))
    fig.tight_layout()

    out_path = runs_dir / "comparison_chart.png"
    fig.savefig(out_path)
    plt.close(fig)
    print(f"[visualize] Saved comparison chart -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
