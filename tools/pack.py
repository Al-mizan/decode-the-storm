#!/usr/bin/env python3
"""Single-file submission packager & official sandbox verifier for Decode the Storm.

Copies `submissions/team_bot.py` -> `dist/<team_code>.py`, validates AST security
against `skyfleet/security.py`, and runs `run.py --bot ... --check --all`.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skyfleet.security import validate_bot_source  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Package & verify single-file SkyFleet submission.")
    parser.add_argument("--bot", default="submissions/team_bot.py", help="Source controller .py file.")
    parser.add_argument("--team-code", default="TEAM_CODE", help="Assigned team code filename prefix.")
    parser.add_argument("--verify", action="store_true", help="Run official AST + --check --all gate.")
    args = parser.parse_args()

    src_path = (ROOT / args.bot).resolve()
    if not src_path.is_file():
        print(f"[pack] ERROR: Bot file not found: {src_path}", file=sys.stderr)
        return 1

    dist_dir = ROOT / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)
    out_path = dist_dir / f"{args.team_code}.py"
    shutil.copy2(src_path, out_path)
    print(f"[pack] Copied {src_path.relative_to(ROOT)} -> {out_path.relative_to(ROOT)} ({out_path.stat().st_size} bytes)")

    source = out_path.read_text(encoding="utf-8-sig", errors="replace")
    ok, errors = validate_bot_source(source)
    if not ok:
        print("[pack] FAILED AST security validation:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    print("[pack] AST security validation PASSED.")

    if not args.verify:
        return 0

    proc = subprocess.run(
        [sys.executable, str(ROOT / "run.py"), "--bot", str(out_path), "--check", "--all"],
        cwd=ROOT,
        check=False,
    )
    if proc.returncode != 0:
        print(f"[pack] FAILED official run.py --check --all (exit {proc.returncode}).", file=sys.stderr)
        return proc.returncode

    print(f"[pack] Submission READY at {out_path} (rename only if organizers assign a different team_code).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
