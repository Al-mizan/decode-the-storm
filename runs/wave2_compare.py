"""Measure an isolated Git controller on M2's frozen development and validation rounds.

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


def measure(bot, ref, source, pools, out):
    trees = check_fixed_inputs()
    commitments = read(ROOT / "scripts/sprint/rounds.json")
    manifests = {name: inventory(pools / name, commitments[name]["manifest"])
                 for name in ("development", "validation")}
    fixed = bench.evaluate(bot, bench.list_suite_paths("all", complete=True), bot.stem)
    status = verify(bot, fixed)
    if not status["passed"]:
        raise ValueError("Official checks or public score agreement failed")
    write(out / "fixed.json", fixed)
    fixed_min = {suite: values["min"] for suite, values in fixed["summary"].items()}
    for name, manifest in manifests.items():
        items = [(name, pools / name / (m["scenario"] + ".json")) for m in manifest["maps"]]
        report = bench.evaluate(bot, items, name)
        if report["controller_sha256"] != fixed["controller_sha256"]:
            raise ValueError("Controller changed between suites")
        report.update(commit=ref, source=source, harness=revision("HEAD"), trees=trees,
                      fixed_fingerprint=fixed["suite_fingerprint"], fixed_min=fixed_min,
                      manifest=commitments[name]["manifest"], official=status,
                      fixed_safety=safety(fixed["results"]), rounds=rounds(manifest, report))
        write(out / (name + ".json"), report)
        print(source, name, report["rounds"], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ref", help="Git revision, or WORKTREE for a local experiment pinned by SHA-256")
    parser.add_argument("source", help="Repository-relative controller path")
    parser.add_argument("--pools", type=Path, required=True, help="sprint_cases.py prepare output")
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
        measure(bot, ref, path.as_posix(), args.pools, args.out)


if __name__ == "__main__":
    main()
