"""Check measured source and package bytes. Write a portable local M1/M4 receipt."""
import argparse
from pathlib import Path

from m2_common import ROOT, bench, matched, read, write
from sprint_check import check_fixed_inputs, check_identity, git, revision, safety, verify
from tools import stress_gen

TEAM_CODE = "DD-2026-E1056459"
FALLBACK = ROOT / "dist" / "fallback" / "46cd17b" / (TEAM_CODE + ".py")


def receipt(ref, source, package, source_report, package_report):
    if package.name != TEAM_CODE + ".py" or package.resolve() == source.resolve():
        raise ValueError("Expected separate team-code package")
    if package.read_bytes() != source.read_bytes():
        raise ValueError("Source and package differ")
    trees = check_fixed_inputs()
    backup = FALLBACK.read_bytes()
    if backup.replace(b"\r\n", b"\n") != git("show", "46cd17b:submissions/team_bot.py"):
        raise ValueError("Fallback archive differs from the pinned revision")
    pairs = matched(source_report, package_report)
    for left, right in pairs:
        keys = set(left) | set(right)
        if any(left.get(k) != right.get(k) for k in keys if not k.endswith("_ms")):
            raise ValueError("Non-timing results differ on " + left["scenario"])
    checks = {}
    for slot, bot, fixed in (("source", source, source_report), ("package", package, package_report)):
        commit = check_identity(bot, ref, fixed)
        if Path(fixed["bot"]).resolve() != bot.resolve() or fixed["cache_hits"]:
            raise ValueError(f"Require a fresh fixed benchmark of the {slot} path")
        status = safety(fixed["results"])
        if status["issues"]:
            raise ValueError(f"{slot} safety failures: {status['issues']}")
        official = verify(bot, fixed)
        if not official["passed"]:
            raise ValueError("Official verification or public score mismatch")
        checks[slot] = dict(filename=bot.name, sha256=fixed["controller_sha256"], safety=status,
                            official=official)
    data = package.read_bytes()
    if (source.read_bytes() != data or bench.digest(data) != checks["package"]["sha256"]
            or backup != FALLBACK.read_bytes()):
        raise ValueError("Artifact changed during verification")
    maps = []
    for suite, path in bench.list_suite_paths("all", complete=True):
        stats = stress_gen.validate(read(path), proxy=suite != "public")
        maps.append(dict(suite=suite, scenario=path.stem, scenario_hash=bench.digest(path.read_bytes()), **stats))
    if bench.suite_hash(maps) != package_report["suite_fingerprint"]:
        raise ValueError("Inputs changed during verification")
    return dict(team=TEAM_CODE, controller=commit, checkout=revision("HEAD"),
                suite_revision=revision("a6891fb"), trees=trees, size=len(data),
                git_lf_sha256=bench.digest(git("show", commit + ":submissions/team_bot.py")),
                engine_fingerprint=bench.ENGINE, benchmark_version=bench.VERSION,
                fallback_sha256=bench.digest(backup), checks=checks,
                suite_fingerprint=package_report["suite_fingerprint"], maps=maps,
                summary={name: bench.summarize_suite([r for _, r in pairs if r["suite"] == name])
                         for name in ("public", "synthetic", "adversarial")})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", required=True)
    parser.add_argument("--source", type=Path, default=ROOT / "submissions/team_bot.py")
    parser.add_argument("--package", type=Path, default=ROOT / "dist" / (TEAM_CODE + ".py"))
    parser.add_argument("--source-report", required=True, type=Path)
    parser.add_argument("--package-report", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    result = receipt(args.ref, args.source, args.package, read(args.source_report), read(args.package_report))
    write(args.out, result)
    print("Verified", result["controller"], result["checks"]["package"])


if __name__ == "__main__":
    main()
