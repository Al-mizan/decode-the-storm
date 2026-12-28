# Isolate parallel optimizations as Challenger files with one Champion integrator

The final deliverable must be a single AST-validated Python file (`submissions/team_bot.py` → `DD-2026-E1056459.py`), and four teammates will optimize it concurrently during the remaining sprint. We decided to keep `submissions/team_bot.py` as the single **Champion** (merged by `M1` only) and run every optimization idea inside its own isolated **Challenger** copy (`experiments/<name>.py`), promoted one lever at a time only after passing the `0/0/0` safety and frozen `n=40` unseen-seed **Promotion Gate**.

## Considered Options
- **Direct parallel PRs against `submissions/team_bot.py`:** Rejected because 4 simultaneous edits inside one ~600-line file cause merge conflicts, hide per-lever ablation deltas, and risk breaking the `0/0/0` safety invariant.

## Consequences
- Every teammate works conflict-free and produces clean, reproducible ablation rows (promoted **and** rejected) in `docs/DECISION_LOG.md`.
- Once a **Challenger** passes the **Promotion Gate**, `M1` ports only the winning logic cleanly into `submissions/team_bot.py` and re-verifies `pack.py --verify`.
