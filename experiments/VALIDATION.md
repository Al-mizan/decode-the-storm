# Checking isolated controllers

The [release decision](../docs/DECISION_LOG.md#post-review-decision) keeps `46cd17b`. D1–D3 reproduce the [original trials](../runs/sprint/report.json). E1–E3 are separate research copies. None belongs in the upload. The [final sprint plan](../FINAL_SPRINT_PLAN_V2.md#which-rules-apply) supersedes the earlier 40-map promotion rule.

## Quick safety check

From the repository root, check a file at a Git revision without replacing the submission. Use `WORKTREE` in place of `HEAD` to pin an uncommitted experiment by SHA-256.

```bash
work=$(mktemp -d)
python3 runs/wave2_compare.py HEAD experiments/e1_heavy.py --fixed-only --out "$work/fixed"
```

The command saves `fixed.json` and fails on incidents, errors, official time limits or failed official checks. Team timing targets trigger review. The standalone `bench.py` can collect diagnostic scores for the crash-prone starter. Its exit status alone cannot establish safety.

## Reproduce the dispatch comparison

Use a clean checkout with the experiment sources and Pillow installed. This uses the two open pools only. Validation has already been seen. Keep both blind reservations sealed.

```bash
set -e
work=$(mktemp -d)
echo "$work"
python3 scripts/sprint_cases.py prepare --out "$work/pools"
python3 tools/bench.py --bot bot.py --tag starter --suite all --output-dir "$work"
python3 runs/wave2_compare.py 46cd17b submissions/team_bot.py --pools "$work/pools" --out "$work/trials/base"
for trial in e1_heavy e2_charge e3_expand; do
    python3 runs/wave2_compare.py HEAD "experiments/$trial.py" --pools "$work/pools" --out "$work/trials/${trial%%_*}"
done
python3 runs/sprint_report.py --pools "$work/pools" --reports "$work/trials" \
    --starter "$work/latest_starter.json" --out "$work/comparison"
cmp runs/review/scores.csv "$work/comparison/scores.csv"
for bot in submissions/team_bot.py experiments/e1_heavy.py experiments/e2_charge.py experiments/e3_expand.py; do
    python3 tools/sweep.py --bot "$bot" --seeds 30 --base-seed 620000 --out "$work/qa/$(basename "$bot" .py)"
done
python3 -m unittest runs.test_dispatch runs.test_m4
```

Compare the [seven-map rounds](../runs/review/report.json) and [published QA summaries](../runs/review/qa.json) separately. The original E runs used SHA-256 snapshots before commit. Git labels and timings may differ. Match source hashes and map scores. The QA sweep reports long waits separately from crashes and action errors.

For the actual upload use the [captain’s release check](../docs/CAPTAIN_HANDOFF.md#verify-the-chosen-artifact). It verifies the selected submission and package independently of these experiments.
