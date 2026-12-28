"""Summarize M4's frozen rounds and export a matched starter/fallback recording kit."""
import argparse
import csv
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from sprint_check import check_fixed_inputs, check_identity, git, paired, revision, safety
from sprint_cases import inventory
from m2_common import ROOT, bench, matched, read, write
from runs.refresh_replays import export_pair
from tools import visualize


def build(pools, reports, starter_path, out):
    trees = check_fixed_inputs()
    commitments = read(ROOT / "scripts/sprint/rounds.json")
    manifests = {p: inventory(pools / p, commitments[p]["manifest"])
                 for p in ("development", "validation")}
    baseline = {p: read(reports / "base" / (p + ".json")) for p in manifests}
    fixed = read(reports / "base/fixed.json")
    controller = ROOT / "submissions/team_bot.py"
    check_identity(controller, baseline["validation"]["commit"], fixed)
    if not fixed["sandboxed"] or fixed["limits_ms"] != bench.LIMITS:
        raise ValueError("Expected sandboxed official timing limits")
    starter = read(starter_path)
    matched(fixed, starter)
    if starter["controller_sha256"] != bench.digest((ROOT / "bot.py").read_bytes()):
        raise ValueError("Unexpected starter controller")
    report = dict(suite_revision=revision("a6891fb"), trees=trees,
                  engine=bench.ENGINE, benchmark=bench.VERSION,
                  fixed_fingerprint=fixed["suite_fingerprint"],
                  manifests={p: commitments[p]["manifest"] for p in manifests},
                  starter_sha256=starter["controller_sha256"], controllers={})
    scores = {}

    def add_scores(label, rows, groups):
        for row in rows:
            key = (row["suite"], groups.get(row["scenario"]), row["scenario"], row["scenario_hash"])
            scores.setdefault(key, {})[label] = row["total_score"]

    add_scores("starter", starter["results"], {})
    for folder in sorted(reports.iterdir()):
        if not folder.is_dir():
            continue
        label = folder.name
        trial = read(folder / "fixed.json")
        matched(fixed, trial)
        add_scores(label, trial["results"], {})
        sha = trial["controller_sha256"]
        summaries = {s: bench.summarize_suite([r for r in trial["results"] if r["suite"] == s])
                     for s in visualize.SUITES}
        entry = dict(sha256=sha, fixed_safety=safety(trial["results"]), fixed=summaries)
        report["controllers"][label] = entry
        for pool, manifest in manifests.items():
            data = read(folder / (pool + ".json"))
            ref, src = data["commit"], data["source"]
            if ref.startswith("sha256:"):
                if ref != "sha256:" + sha:
                    raise ValueError(f"Wrong snapshot hash for {label}")
            elif bench.digest(git("show", ref + ":" + src)) != sha:
                raise ValueError(f"Wrong Git source for {label}")
            for key in ("source", "commit", "harness"):
                if entry.setdefault(key, data[key]) != data[key]:
                    raise ValueError(f"{label} changed {key} across pools")
            expected = dict(controller_sha256=sha, fixed_fingerprint=fixed["suite_fingerprint"],
                            fixed_safety=entry["fixed_safety"], trees=trees,
                            fixed_min={s: v["min"] for s, v in summaries.items()})
            if any(data[k] != v for k, v in expected.items()):
                raise ValueError(f"{label} has inconsistent fixed evidence")
            for key in ("engine_fingerprint", "benchmark_version", "limits_ms", "sandboxed"):
                if data[key] != fixed[key]:
                    raise ValueError(f"Incompatible {key} for {label}")
            pair = paired(manifest, report["manifests"][pool], baseline[pool], data)
            stats = pair.pop("candidate")
            pair.pop("fallback")
            groups = {m["scenario"]: m["group"] for m in manifest["maps"]}
            stats["map_mean"] = round(statistics.mean(
                r["total_score"] for r in data["results"] if groups[r["scenario"]] is not None), 6)
            stats["official_passed"] = data["official"]["passed"]
            if label != "base":
                stats["vs_base"] = pair
            entry[pool] = stats
            add_scores(label, data["results"], groups)

    base = report["controllers"]["base"]
    if base["fixed_safety"]["issues"] or any(
            base[p]["safety"]["issues"] or not base[p]["official_passed"] for p in manifests):
        raise ValueError("Unsafe fallback")
    out.mkdir(parents=True, exist_ok=False)
    write(out / "report.json", report)
    with (out / "scores.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        names = ["starter", *report["controllers"]]
        writer.writerow(["suite", "group", "scenario", "scenario_hash", *names])
        for key, row in scores.items():
            writer.writerow([*key, *(row.get(n) for n in names)])

    # Only these two fixed reports enter the chart. No discovery of latest_* files.
    series = {"Baseline": visualize.read_series(starter_path),
              "Fallback": visualize.read_series(reports / "base/fixed.json")}
    visualize.render(series, out / "comparison_chart.png")
    export_pair("pub04", next((ROOT / "scenarios").glob("pub_04_*.json")), out)
    for slot, name in (("base", "Baseline"), ("final", "Fallback")):
        replay = read(out / (slot + "_pub04.json"))
        if replay["final_score"]["total_score"] != series[name]["public"][replay["scenario_id"]]:
            raise ValueError(f"Replay score mismatch for {name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("pools", "reports", "starter", "out"):
        parser.add_argument("--" + arg, type=Path, required=True)
    args = parser.parse_args()
    build(args.pools, args.reports, args.starter, args.out)
