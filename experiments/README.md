# `experiments/` — Isolated Challenger Copies (ADR-0001)

Do **not** edit `submissions/team_bot.py` directly when testing an optimization hypothesis.

1. Copy the current Champion:
   ```bash
   cp submissions/team_bot.py experiments/<owner>_<idea>.py
   ```
2. Change **one** clear lever inside your copy (e.g., `c1_bundles.py`, `c2_auction.py`, `c3_recon_detour.py`, `d1_reposition.py`, `d2_relay.py`, `d3_fleet.py`).
3. Benchmark against the exact **Promotion Gate**:
   ```bash
   python3 run.py --bot experiments/<owner>_<idea>.py --check --all
   python3 tools/bench.py --bot experiments/<owner>_<idea>.py --tag <owner>_<idea> --suite all
   python3 tools/sweep.py --bot experiments/<owner>_<idea>.py --seeds 40 --base-seed 90000
   ```
4. Post exact numbers (`Public Final`, `Synthetic Final`, `Adversarial Final`, `n=40 Unseen Final / Min`, `cr/nfz/inv`, `max_cpu`) on your PR/branch. `M1` promotes winning levers one-by-one into `submissions/team_bot.py`.
