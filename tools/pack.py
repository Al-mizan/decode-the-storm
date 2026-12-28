#!/usr/bin/env python3
"""Single-file submission packager & official sandbox verifier for Decode the Storm.

Copies `submissions/team_bot.py` -> `dist/<team_code>.py`, validates AST security
against `skyfleet/security.py`, and runs `run.py --bot ... --check --all`.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skyfleet.security import validate_bot_source  # noqa: E402
from tools.bench import public_maps  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Package & verify single-file SkyFleet submission.")
    parser.add_argument("--bot", default="submissions/team_bot.py", help="Source controller .py file.")
    parser.add_argument("--team-code", default="TEAM_CODE", help="Assigned team code filename prefix.")
    parser.add_argument("--verify", action="store_true", help="Run official AST + --check --all gate.")
    args = parser.parse_args()

    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.team_code):
        parser.error("--team-code must contain only letters, digits, underscores or hyphens")
    src_path = (ROOT / args.bot).resolve()
    if not src_path.is_file():
        print(f"[pack] ERROR: Bot file not found: {src_path}", file=sys.stderr)
        return 1

    data = src_path.read_bytes()
    try:
        source = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        print("[pack] Source must be UTF-8.", file=sys.stderr)
        return 1
    ok, errors = validate_bot_source(source)
    if not ok:
        print("[pack] FAILED AST security validation:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    print("[pack] AST security validation PASSED.", flush=True)

    if args.verify:
        # run.py --all accepts any nonempty set, even an incomplete checkout.
        try:
            public_maps(ROOT)
        except ValueError as exc:
            print(f"[pack] {exc}", file=sys.stderr)
            return 1

    dist_dir = ROOT / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)
    out_path = dist_dir / f"{args.team_code}.py"
    if out_path.resolve() != out_path or out_path == src_path:
        parser.error("Output must be a separate file inside dist/")

    # Verify the actual submission path and preserve a previous good package on failure.
    previous = out_path.read_bytes() if out_path.exists() else None
    success = False
    try:
        out_path.write_bytes(data)
        print(f"[pack] Copied {src_path.name} -> {out_path.relative_to(ROOT)} ({len(data)} bytes)", flush=True)
        if args.verify:
            proc = subprocess.run(
                [sys.executable, str(ROOT / "run.py"), "--bot", str(out_path), "--check", "--all"],
                cwd=ROOT,
                check=False,
            )
            if proc.returncode:
                print(f"[pack] FAILED official checks (exit {proc.returncode}).", file=sys.stderr)
                return proc.returncode
        success = True
    finally:
        if not success:
            if previous is None:
                out_path.unlink(missing_ok=True)
            else:
                out_path.write_bytes(previous)

    if args.team_code == "TEAM_CODE":
        print("[pack] TEAM_CODE is a placeholder. Supply --team-code with your assigned code before upload.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
