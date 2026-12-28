"""Run the captain's release checks using the existing official and team tools."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
SOURCE = Path("submissions/team_bot.py")
TEAM = "DD-2026-E1056459"
PACKAGE = Path("dist") / (TEAM + ".py")
FIXED = {"public": 4, "synthetic": 10, "adversarial": 3}
# Already published by M4. Never draw from the blind evaluation here.
START, COUNT = 620000, 30


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def run(*args):
    subprocess.run([sys.executable, *args], cwd=ROOT, check=True)


def check_rows(rows, expected, key):
    actual = [row[key] for row in rows]
    if len(actual) != len(expected) or set(actual) != expected:
        raise ValueError(f"Missing, extra or duplicate {key} in report")
    for row in rows:
        if row["error"] != "" or any(row[k] != 0 for k in ("crashes", "nfz", "invalid")):
            raise ValueError(f"Safety incident or failed map on {row[key]}. Inspect the report.")
        for field, limit in (("init_cpu_ms", 5000), ("cpu_ms", 30000), ("max_wall_ms", 2000)):
            value = row[field]
            if not math.isfinite(value) or not 0 <= value <= limit:
                raise ValueError(f"{row[key]} has {field}={value}")
        if row["cpu_ms"] >= 5000 or row["max_wall_ms"] >= 200:
            print(f"Review team timing target on {row[key]}", file=sys.stderr)


def check_inputs(head):
    git("diff", "--exit-code", "--quiet", head, "--", "skyfleet", "run.py", "scenarios",
        "synthetic_scenarios", "tools/bench.py", "tools/sweep.py", "tools/stress_gen.py",
        "tools/pack.py")
    expected = {}
    for suite, count in FIXED.items():
        directory = Path("scenarios") if suite == "public" else Path("synthetic_scenarios") / suite
        names = {p.stem for p in (ROOT / directory).glob("*.json")}
        if len(names) != count:
            raise ValueError(f"Expected {count} {suite} maps, found {len(names)}")
        expected[suite] = names
    return expected


def check_package(path, source):
    """Reject a conflicting upload before launching the expensive simulations."""
    if path.is_symlink() or path.resolve() != path.absolute():
        raise ValueError(f"Unsafe package path {path}")
    if path.exists() and path.read_bytes() != source:
        raise ValueError(f"Different package already exists at {path}. Preserve it before changing releases.")


def verify(revision):
    head = git("rev-parse", "HEAD").decode().strip()
    rev = git("rev-parse", "--verify", "--end-of-options", revision + "^{commit}").decode().strip()
    source = (ROOT / SOURCE).read_bytes()
    committed = git("show", f"{rev}:{SOURCE.as_posix()}")
    # Git may check text out as CRLF. The package must match the tested bytes exactly.
    if source.replace(b"\r\n", b"\n") != committed.replace(b"\r\n", b"\n"):
        raise ValueError(f"{SOURCE} differs from selected revision {rev}")
    check_package(ROOT / PACKAGE, source)
    digest = hashlib.sha256(source).hexdigest()
    inputs = check_inputs(head)
    run("scripts/sync_skills.py", "--check")
    work = Path(tempfile.mkdtemp(prefix="skyfleet-release-")).resolve()
    for directory in ("scenarios", "synthetic_scenarios"):
        tree = git("rev-parse", f"{head}:{directory}").decode().strip()
        print(f"{directory} tree {tree}")
    tag = f"release_{digest[:12]}_{work.name[-8:]}"
    report = ROOT / "runs" / f"latest_{tag}.json"
    print(f"Controller {rev}\nHarness {head}\nFixed {report}\nSweep {work}", flush=True)
    snapshot = work / SOURCE.name
    snapshot.write_bytes(source)
    run("run.py", "--bot", snapshot, "--check", "--all")
    run("tools/bench.py", "--bot", snapshot, "--suite", "all", "--tag", tag)
    fixed = json.loads(report.read_bytes())
    if fixed["tag"] != tag or Path(fixed["bot"]) != snapshot:
        raise ValueError("Benchmark used a different controller")
    rows = fixed["results"]
    if len(rows) != sum(FIXED.values()):
        raise ValueError("Unexpected benchmark size")
    for suite, names in inputs.items():
        check_rows([r for r in rows if r["suite"] == suite], names, "scenario")
    run("tools/sweep.py", "--bot", snapshot, "--seeds", str(COUNT), "--base-seed",
        str(START), "--out", work)
    sweep = json.loads((work / "sweep.json").read_bytes())
    if sweep["sha256"] != digest:
        raise ValueError("Sweep used a different controller")
    check_rows(sweep["results"], set(range(START, START + COUNT)), "seed")
    if source != snapshot.read_bytes() or source != (ROOT / SOURCE).read_bytes() or check_inputs(head) != inputs:
        raise ValueError("Controller or suite changed during verification")
    run("tools/pack.py", "--bot", snapshot, "--team-code", TEAM, "--verify")
    if (ROOT / PACKAGE).read_bytes() != source or (ROOT / SOURCE).read_bytes() != source:
        raise ValueError("Package bytes differ from tested source")
    print(f"PASS  {PACKAGE}  {len(source)} bytes  SHA-256 {digest}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True, help="Git commit containing the selected controller")
    try:
        verify(parser.parse_args().revision)
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        sys.exit(f"Release check failed. {error}")
