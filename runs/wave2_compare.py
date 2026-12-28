"""Check an isolated controller on the fixed maps and optionally on both open pools.

Run once per revision and path. Use scripts/sprint_check.py compare on the
generated pool reports. The release path stays untouched throughout.
"""

import argparse
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from sprint_check import (bench, check_fixed_inputs, git, inventory, read, revision,
                          rounds, safety, verify, write)


def save_checked(path, report, status):
    """Keep the failed evidence, then stop before evaluating any further pool."""
    write(path, report)
    if status["issues"]:
        raise ValueError(f"Safety or runtime failure in {path}: {status['issues']}")
    if status["target_misses"]:
        print(f"Review team timing targets in {path}: {status['target_misses']}", file=sys.stderr)


def measure(bot, ref, source, pools, out):
    trees = check_fixed_inputs()
    commitments = read(ROOT / "scripts/sprint/rounds.json")
    manifests = {name: inventory(pools / name, commitments[name]["manifest"])
                 for name in ("development", "validation")} if pools else {}
    fixed = bench.evaluate(bot, bench.list_suite_paths("all", complete=True), bot.stem)
    fixed_safety = safety(fixed["results"])
    fixed.update(commit=ref, source=source, harness=revision("HEAD"), trees=trees,
                 fixed_safety=fixed_safety)
    status = verify(bot, fixed)
    fixed["official"] = status
    save_checked(out / "fixed.json", fixed, fixed_safety)
    if not status["passed"]:
        raise ValueError("Official checks or public score agreement failed")
    print(source, "fixed PASS", fixed_safety, flush=True)
    fixed_min = {suite: values["min"] for suite, values in fixed["summary"].items()}
    for name, manifest in manifests.items():
        items = [(name, pools / name / (m["scenario"] + ".json")) for m in manifest["maps"]]
        report = bench.evaluate(bot, items, name)
        if report["controller_sha256"] != fixed["controller_sha256"]:
            raise ValueError("Controller changed between suites")
        report.update(commit=ref, source=source, harness=revision("HEAD"), trees=trees,
                      fixed_fingerprint=fixed["suite_fingerprint"], fixed_min=fixed_min,
                      manifest=commitments[name]["manifest"], official=status,
                      fixed_safety=fixed_safety, rounds=rounds(manifest, report))
        save_checked(out / (name + ".json"), report, report["rounds"]["safety"])
        print(source, name, report["rounds"], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ref", help="Git revision, or WORKTREE for a local experiment pinned by SHA-256")
    parser.add_argument("source", help="Repository-relative controller path")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--pools", type=Path, help="sprint_cases.py prepare output")
    mode.add_argument("--fixed-only", action="store_true", help="Stop after the 17 fixed maps and official checks")
    parser.add_argument("--out", type=Path, required=True, help="New evidence directory")
    args = parser.parse_args()
    path = Path(args.source)
    if path != Path("submissions/team_bot.py") and not (
            path.parent == Path("experiments") and path.suffix == ".py"):
        parser.error("Expected the submission or an isolated experiment")
    if args.ref == "WORKTREE" and path.parent == Path("experiments"):
        data = (ROOT / path).read_bytes()
        ref = "sha256:" + bench.digest(data)
    else:
        ref = revision(args.ref)
        data = git("show", ref + ":" + path.as_posix())
    args.out.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory() as tmp:
        bot = Path(tmp) / path.name
        bot.write_bytes(data)
        try:
            measure(bot, ref, path.as_posix(), args.pools, args.out)
        except ValueError as exc:
            sys.exit(str(exc))


if __name__ == "__main__":
    main()
