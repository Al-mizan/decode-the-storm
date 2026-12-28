# M2 sprint handoff · 28 December 2026

**V2: M1 selected `46cd17b` unchanged.** See the [decision](../../docs/DECISION_LOG.md#final-sprint-v2--28-december-2026-dhaka), [47-case report](release_v2.csv) and [M4 public replays and benchmark](M4-public-handoff.zip). The package has not been submitted. The earlier fallback checks follow.

[Fixed map manifest and package checks](fallback.json) · [Grouped results and commitments](rounds.json) · [Development and validation inventory](cases.csv)

## M1 · Package identity

| Item | Verified value |
|---|---|
| Controller | `46cd17bcf27ee469ed27984479261ddfa8e820a6` |
| Integrated checkout | `e226de6423075d0ccce373cf754143363415988f` |
| Fixed map revision | `a6891fb6cb0309453c0c91650c933f9c6f4fdea4` |
| Public tree | `18a33cc841db23dbabf87b42a2f999ea83d7420f` |
| Proxy tree | `54f6518c4ad8d39b3dc8a0103788f289f6c14a71` |
| Local release file | `dist/DD-2026-E1056459.py` |
| Separate fallback | `dist/fallback/46cd17b/DD-2026-E1056459.py` |
| Source, package and fallback | Identical, 29,719 bytes, SHA-256 `7bd88112c118b5d1b16d69b2166f94109e0dca4d6770b0651f30eb91e661d9f9` |
| Git LF content | 29,074 bytes, SHA-256 `33c10d8f5376b6df26fcbc02e4e560cf736b046df2191347b774fe8886ee91cb` |

The two hashes differ only because this Windows checkout uses CRLF. Both `submissions/team_bot.py` and the team-code file passed the official AST, draft, timing and repeated-run checks. All 17 non-timing result rows matched exactly across fresh source and package runs. The package peaked at 15.62 ms initialization CPU, 765.62 ms decision CPU per map and 23.105 ms wall time per tick.

| Fixed suite | Maps | Mean | Minimum | Final | Weakest map |
|---|---:|---:|---:|---:|---|
| Public | 4 | 659.94 | 599.33 | **641.76** | Frontier Relay |
| Synthetic | 10 | 608.77 | 478.49 | **569.69** | Relay Under Blackout |
| Adversarial | 3 | 542.71 | 521.90 | **536.46** | Sequential Blackout Wave |

The separate 14-map smoke check starting at 410000 scored 527.17. The package also reproduced the published 30-map result of 534.40, mean 553.19 and minimum 490.57. Neither sweep enters the grouped results.

## M4 · Frozen comparisons

| Pool | Maps | Seven-map rounds | Mean round Final | Individual minimum | Individual P10 | Peak decision CPU / tick wall |
|---|---:|---:|---:|---:|---:|---|
| Development | 49 + 1 diagnostic | 7 | 531.47 | 445.39 | 469.97 | 1,640.62 / 37.64 ms |
| Validation | 70 | 10 | 529.821 | 435.69 | 453.36 | 1,281.25 / 22.829 ms |
| Blind | 70 | 10 | Reserved | Unscored | Unscored | Unmeasured |

Every round contains one isolated-depot, freight, corridor, cold-chain, relay, late-recon and combined-hazard case. Family order was shuffled before scoring. The development diagnostic was predetermined and scored 412.26. Safety checks include that case. All 120 development and validation layouts are distinct. All 120 passed with zero crashes, NFZ hits, invalid actions, failures and team timing misses.

Compute `0.70 × mean + 0.30 × minimum` separately for each round using the official aggregator. Compare candidate minus fallback on the same round. The P10 uses the nearest rank, the seventh-lowest score out of 70. A +5 validation threshold requires a candidate group mean of at least **534.821** on this exact validation set. Review safety, runtime, fixed minima and material individual losses separately.

**Historical comparison only.** On the frozen development rounds, `46cd17b` beat `c0e34b0` in six rounds and lost one. Mean paired gain +15.11, worst group −1.51, individual P10 change +20.69. The largest map loss was −44.28 on `round_1210041_relay` (582.61 → 538.33). The fixed synthetic minimum also fell 5.60. Both revisions passed safety. These results do not evaluate experiments A or B.

The blind reservation uses independent random seeds and separate per-user storage. Only the manifest hash is shared. M4 should privately verify the existing manifest against `rounds.json` with `sprint_cases.inventory(directory, commitment)`. Use the recorded group numbers and exact file bytes for the one authorized blind comparison after nomination. The M2 measurement command refuses blind inputs. Keep the set unused if no candidate qualifies.

## M3 · Two decisions on development maps

**Feasible missed trip, seed 1210019.** At tick 8, D01_H was empty with 155 battery and chose `standby`. O086, a 12.8 kg critical parcel, was available at C956. It expired after tick 63 in the fallback replay. A scripted probe reproduced the fallback's first eight frames exactly. It then sent just D01_H to C956, picked up at 25, delivered at 30 against deadline 38 and returned to the depot by tick 37 with 44.713 battery. Other drones continued taking fallback actions. The probe had zero crashes, NFZ hits and invalid actions. This establishes trip feasibility. It does not measure the net gain of a general reassignment policy. Test whether the surplus-drone check suppresses useful relocation when only one Heavy exists.

**Constrained standby, seed 1210049.** D01_H was fully charged at (475.8, 494.1) at tick 104 when O060 appeared. The 12.6 kg critical parcel had deadline 139. NFZ-2, centered at (504.5, 500.0) with radius 94.7, covered the drone through tick 135 inclusive. Any departure during that interval would intersect the active zone. The earliest clean departure was 136, over 330 units from the pickup depot B521. Even at 22 units per tick plus the maximum tailwind, a pickup and drop by 139 were impossible from that state. Investigate the earlier landing decision. D01_H had already waited at offline J698 from 43 through 89. This map recorded 72 pad-wait drone-ticks and no deliveries among 13 heavy critical orders.

## Reproduction

Use the integrated repository root. These commands create a fresh workspace for shareable maps. The scenario filenames, round membership, seeds and hashes are in `cases.csv`. The complete fixed inventory is in `fallback.json`. Keep existing evidence folders unchanged.

```powershell
$E = Join-Path ([IO.Path]::GetTempPath()) ("storm-" + [guid]::NewGuid())
python scripts/sprint_cases.py prepare --out "$E/pools"
python scripts/test_sprint.py -v
$meta = Get-Content scripts/sprint/rounds.json -Raw | ConvertFrom-Json
$hash = $meta.development.manifest
$B = 'dist/fallback/46cd17b/DD-2026-E1056459.py'
python tools/bench.py --bot $B --suite all --tag fallback --output-dir $E
python scripts/sprint_check.py "$E/pools/development" $hash --out "$E/fallback.json" measure --bot $B --ref 46cd17b --fixed "$E/latest_fallback.json"
$case = "$E/pools/development/round_1210019_combined.json"
python run.py --bot $B --scenario $case --save-replay "$E/control.json" --no-snapshots
python scripts/sprint_probe.py $case "$E/control.json" 8 D01_H O086 --out "$E/probe.json"
```

On a new checkout with the fallback source, use `python tools/pack.py --team-code DD-2026-E1056459 --output-dir dist/fallback/46cd17b --verify` to create the separate archive first. Repeat the fixed and pool measurements for a supplied challenger with its own revision, source and output names. Compare two reports with `python scripts/sprint_check.py "$E/pools/development" $hash --out "$E/pair.json" compare "$E/fallback.json" "$E/challenger.json"`. For validation, change both the directory and manifest hash. An exact-byte fingerprint mismatch requires rerunning both sides on the same checkout.

After M1 locks the controller, run the following with the selected Git revision in `$Revision`. The packager protects different existing bytes. Preserve the fallback and obtain approval before replacing a different release. Keep the local receipt separate from any upload confirmation.

```powershell
python scripts/sync_skills.py --check
python run.py --bot submissions/team_bot.py --check --all
python tools/bench.py --bot submissions/team_bot.py --suite all --tag source --output-dir $E
python tools/pack.py --team-code DD-2026-E1056459 --verify
python tools/bench.py --bot dist/DD-2026-E1056459.py --suite all --tag package --output-dir $E
python scripts/sprint_receipt.py --ref $Revision --source-report "$E/latest_source.json" --package-report "$E/latest_package.json" --out "$E/receipt.json"
```
