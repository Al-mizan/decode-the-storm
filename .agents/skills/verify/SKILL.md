---
name: verify
description: "Verify a SkyFleet controller release against a selected Git revision, the official sandbox, fixed suites, published QA cases and byte-for-byte packaging."
---

# Verify the selected controller

Run from the integrated repository root. [Captain handoff](../../../docs/CAPTAIN_HANDOFF.md) records the selection rule and fallback hash.

## At selection and code freeze

Use the selected controller commit for `--revision`. The example checks the current fallback. The checkout must contain that controller plus the integrated harness and fixed suites.

```bash
python3 .agents/skills/verify/release.py --revision 46cd17b
```

[The release check](release.py) runs the following steps in order and exits nonzero on failure.

1. Compare `submissions/team_bot.py` with the selected commit, allowing checkout line endings. Reject conflicting package bytes before simulation. Check the tracked engine, scenarios and harness against the integrated checkout and verify skill parity.
2. Test one snapshot using the official `run.py --check --all` sandbox and deterministic replay checks.
3. Run M2's benchmark on all 4 public, 10 synthetic and 3 adversarial maps. Require one result per map.
4. Repeat M4's 30 published cases in a separate temporary directory. Verify their seeds and the controller hash. Keep blind inputs separate and preserve `runs/qa`.
5. On both reports, require zero crashes, NFZ violations, invalid actions and errors. Enforce the official 5,000 ms initialization CPU, 30,000 ms total decision CPU and 2,000 ms tick wall limits. Flag the tighter team timing targets for review.
6. Package through `tools/pack.py --verify` and require the verified `dist/DD-2026-E1056459.py` to match the tested bytes. Record its SHA-256. Only use a package from a successful run.

The printed paths locate the unique fixed report and the temporary sweep report. An existing package can survive a failed check. A pass covers correctness and measured safety. Review averages, minima, waits and paired results separately before choosing a revision.

## During development

```bash
python3 scripts/sync_skills.py --check
python3 run.py --bot submissions/team_bot.py --check --all
python3 tools/bench.py --bot submissions/team_bot.py --suite all --tag development
```

Use a distinct tag per experiment. For an optional quick sweep, set a separate `--out` directory and use development seeds, for example `python3 tools/sweep.py --bot submissions/team_bot.py --seeds 15 --base-seed 620000 --out /tmp/skyfleet-dev`. Omitting `--out` creates a unique folder in `runs/sweeps/`. Existing sweep reports are protected.

Keep official sources read-only. Report each suite's Final, mean, minimum, safety counts, maximum total decision CPU and maximum tick wall time. Record rejected trials and any regression in [the decision log](../../../docs/DECISION_LOG.md).
