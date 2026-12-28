"""Evaluate a pinned controller on a frozen sprint pool or compare two reports."""
import argparse
import math
import statistics
import subprocess
from pathlib import Path

from compare_bots import verify
from m2_common import ROOT, bench, delta, final, matched, read, write
from sprint_cases import inventory

LIMITS = {"cpu_ms": 5000, "max_wall_ms": 200}
OFFICIAL_LIMITS = dict(zip(("init_cpu_ms", "cpu_ms", "max_wall_ms"), bench.LIMITS))


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def revision(ref):
    return git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()


def check_fixed_inputs():
    baseline = revision("a6891fb")
    paths = ["scenarios", "synthetic_scenarios", "skyfleet", "run.py"]
    if git("diff", "--name-only", baseline, "--", *paths):
        raise ValueError("Fixed inputs or official engine differ from the sprint baseline")
    return {key: git("rev-parse", baseline + ":" + key).decode().strip() for key in paths}


def check_identity(bot, ref, fixed):
    commit = revision(ref)
    source = bot.read_bytes()
    if source.replace(b"\r\n", b"\n") != git("show", commit + ":submissions/team_bot.py"):
        raise ValueError("Controller does not match the declared Git revision")
    if bench.digest(source) != fixed["controller_sha256"]:
        raise ValueError("Fixed benchmark measured different bytes")
    if fixed["engine_fingerprint"] != bench.ENGINE or fixed["benchmark_version"] != bench.VERSION:
        raise ValueError("Rerun fixed benchmark on this harness and engine")
    expected = [dict(suite=s, scenario=p.stem, scenario_hash=bench.digest(p.read_bytes()))
                for s, p in bench.list_suite_paths("all", complete=True)]
    expected_hash = bench.suite_hash(expected)
    if (bench.suite_hash(fixed["results"]) != expected_hash
            or fixed["suite_fingerprint"] != expected_hash):
        raise ValueError("Fixed benchmark does not match the current 17 inputs")
    return commit


def safety(rows):
    summary = bench.summarize_suite(rows)

    def unsafe(row):
        if row["error"] != "" or any(row.get(k) != 0 for k in ("crashes", "nfz", "invalid")):
            return True
        return any(row.get(k) is None or not 0 <= row[k] <= limit
                   for k, limit in OFFICIAL_LIMITS.items())

    issues = [r["scenario"] for r in rows if unsafe(r)]
    target_misses = [r["scenario"] for r in rows if any(
        r.get(k) is None or r[k] >= limit for k, limit in LIMITS.items())]
    return dict(issues=issues, target_misses=target_misses,
                **{k: summary[k] for k in ("crashes", "nfz", "invalid", "errors",
                                          "max_cpu_ms", "max_init_cpu_ms", "max_wall_ms")})


def rounds(manifest, report):
    """The order and membership come from the commitment, never from the scores."""
    if (bench.suite_hash(report["results"]) != manifest["suite_fingerprint"]
            or report["suite_fingerprint"] != manifest["suite_fingerprint"]):
        raise ValueError("Scores do not cover the committed pool")
    lookup = {r["scenario"]: r for r in report["results"]}
    groups = {}
    diagnostic = []
    for m in manifest["maps"]:
        score = lookup[m["scenario"]]["total_score"]
        if not math.isfinite(score) or score < 0 or score > 1060:
            raise ValueError("Invalid score")
        if m["group"] is None:
            diagnostic.append(dict(scenario=m["scenario"], score=score))
        else:
            groups.setdefault(m["group"], []).append(score)
    if not groups or any(len(s) != 7 for s in groups.values()):
        raise ValueError("Incomplete seven-map round")
    finals = [final(groups[k]) for k in sorted(groups)]
    ordered = sorted(s for scores in groups.values() for s in scores)
    return dict(finals=finals, mean=round(statistics.mean(finals), 6), minimum=min(ordered),
                p10=ordered[math.ceil(len(ordered)/10)-1], worst_round=min(finals),
                diagnostic=diagnostic, safety=safety(report["results"]))


def measure(directory, commitment, bot, ref, fixed_path, output, cache=None):
    manifest = inventory(directory, commitment)
    pool = manifest["pool"]
    if pool == "blind":
        raise ValueError("Blind runs belong to M4's one-time evaluation")
    trees = check_fixed_inputs()
    fixed = read(fixed_path)
    commit = check_identity(bot, ref, fixed)
    status = verify(bot, fixed)
    if not status["passed"]:
        raise ValueError("Official verification or public score agreement failed")
    items = [(pool, directory / (m["scenario"] + ".json")) for m in manifest["maps"]]
    report = bench.evaluate(bot, items, pool, cache)
    if (report["controller_sha256"] != fixed["controller_sha256"]
            or bench.digest(bot.read_bytes()) != report["controller_sha256"]):
        raise ValueError("Controller changed during evaluation")
    report.update(commit=commit, harness=revision("HEAD"), trees=trees,
                  fixed_fingerprint=fixed["suite_fingerprint"], manifest=commitment,
                  official=status, fixed_safety=safety(fixed["results"]),
                  fixed_min={k: min(r["total_score"] for r in fixed["results"] if r["suite"] == k)
                             for k in ("public", "synthetic", "adversarial")})
    report["rounds"] = rounds(manifest, report)
    write(output, report)
    return report


def paired(manifest, commitment, base, candidate):
    pairs = matched(base, candidate)
    if any(r["manifest"] != commitment for r in (base, candidate)):
        raise ValueError("Different grouping commitments")
    for key in ("fixed_fingerprint", "trees"):
        if base[key] != candidate[key]:
            raise ValueError(f"Different {key}")
    a, b = [rounds(manifest, r) for r in (base, candidate)]
    changes = [delta(x, y) for x, y in zip(a["finals"], b["finals"])]
    mean = statistics.mean(changes)
    regressions = [k for k in base["fixed_min"] if base["fixed_min"][k] > candidate["fixed_min"][k]]
    unsafe = [r["commit"] for r, data in ((base, a), (candidate, b)) if not r["official"]["passed"]
              or r["fixed_safety"]["issues"] or data["safety"]["issues"]]
    missed = any(r["fixed_safety"]["target_misses"] or data["safety"]["target_misses"]
                 for r, data in ((base, a), (candidate, b)))
    grouped = {m["scenario"] for m in manifest["maps"] if m["group"] is not None}
    worst = min((delta(x["total_score"], y["total_score"]), x["scenario"])
                for x, y in pairs if x["scenario"] in grouped)
    return dict(pool=manifest["pool"], manifest=commitment,
                revisions=[base["commit"], candidate["commit"]], differences=changes,
                mean_gain=round(mean, 6), wins=sum(x > 0 for x in changes), ties=changes.count(0),
                losses=sum(x < 0 for x in changes), worst_group_delta=min(changes),
                worst_map_delta=list(worst), p10_delta=delta(a["p10"], b["p10"]),
                fixed_minimum_regressions=regressions, unsafe=unsafe, timing_review=missed,
                validation_gain_met=mean >= 5 if manifest["pool"] == "validation" else None,
                fallback=a, candidate=b)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("commitment", help="SHA-256 recorded before scoring")
    parser.add_argument("--out", required=True, type=Path)
    sub = parser.add_subparsers(dest="mode", required=True)
    run = sub.add_parser("measure")
    run.add_argument("--bot", type=Path, required=True)
    run.add_argument("--ref", required=True)
    run.add_argument("--fixed", type=Path, required=True)
    run.add_argument("--cache", type=Path)
    compare = sub.add_parser("compare")
    compare.add_argument("fallback", type=Path)
    compare.add_argument("candidate", type=Path)
    args = parser.parse_args()
    if args.mode == "measure":
        report = measure(args.directory, args.commitment, args.bot.resolve(), args.ref,
                         args.fixed, args.out, args.cache)
        print(report["commit"], report["rounds"])
        return int(bool(report["rounds"]["safety"]["issues"] or report["fixed_safety"]["issues"]))
    result = paired(inventory(args.directory, args.commitment), args.commitment,
                    read(args.fallback), read(args.candidate))
    write(args.out, result)
    print(result)
    return int(bool(result["unsafe"]))


if __name__ == "__main__":
    raise SystemExit(main())
