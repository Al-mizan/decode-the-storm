# Controller decision log

**Selected: `46cd17b`.** See the [V2 decision and release evidence](#final-sprint-v2--28-december-2026-dhaka). It improved 13 of 17 fixed maps and 22 of 30 published QA maps over `c0e34b0`. The weakest synthetic score fell by 5.60.

## Comparable fixed results

Engine 2.1.0 at integrated checkout [`8a2c2b3`](https://github.com/Al-mizan/decode-the-storm-JU_Token_Sesh/commit/8a2c2b3a62442b2ed6740ace978f868290ceca92). M1 reran all four controllers on the same public and generated inputs using `tools/bench.py --suite all`. Each cell gives **Final** followed by mean and minimum. The official aggregate uses `0.70 × mean + 0.30 × minimum` before rounding.

| Source | Public · 4 | Synthetic · 10 | Adversarial · 3 |
|---|---:|---:|---:|
| Starter `bot.py` | **151.51** · 173.49 / 100.22 | **92.64** · 109.20 / 54.00 | **56.75** · 65.50 / 36.34 |
| `9099a35` | **574.20** · 606.50 / 498.83 | **514.44** · 558.86 / 410.79 | **480.34** · 488.25 / 461.90 |
| `c0e34b0` | **631.74** · 649.36 / 590.62 | **562.75** · 596.46 / 484.09 | **528.48** · 537.40 / 507.68 |
| `46cd17b` | **641.76** · 659.94 / 599.33 | **569.69** · 608.77 / 478.49 | **536.46** · 542.71 / 521.90 |

| Source | Crashes | NFZ hits | Invalid actions | Errors | Recon | Max decision CPU per map | Max wall per tick |
|---|---:|---:|---:|---:|---:|---:|---:|
| Starter | 131 | 92 | 0 | 0 | 14/18 | 11.97 ms | 0.188 ms |
| `9099a35` | 0 | 0 | 0 | 0 | 15/18 | 772.11 ms | 15.347 ms |
| `c0e34b0` | 0 | 0 | 0 | 0 | 18/18 | 683.62 ms | 10.737 ms |
| `46cd17b` | 0 | 0 | 0 | 0 | 18/18 | 647.95 ms | 12.933 ms |

Timings come from the comparison runs. They vary with machine load. A separate release run reproduced all 47 scores. The commit identifies the controller file only. Running the old branch's own harness would also change the scenarios.

### Why these changes stayed

- **`9099a35`** — Checking the loaded flight and landing before dispatch protected future capacity. The starter lost all 125 safety points on each public map. The first controller cleared all three initial targets.
- **`c0e34b0`** — Ordered pairs let one flight cover multiple orders. Demand-based repositioning and recovery gave idle or blocked aircraft other options. All three minima improved. Planned transfers stayed out.
- **`46cd17b`** — Returning to hubs missing a drone class and rechecking the previous detour improved all three suite Finals. These two changes shipped together. The comparison cannot attribute the gain to either one alone.

### Public results

| Map | Starter score | Starter deliveries | Starter crashes | Fallback score | Fallback deliveries | Fallback crashes |
|---|---:|---:|---:|---:|---:|---:|
| Valley Ops | 200.95 | 28/145 | 9 | 686.33 | 87/145 | 0 |
| Gale Corridor | 176.90 | 26/155 | 8 | 671.93 | 103/155 | 0 |
| Cold Chain Surge | 215.88 | 38/160 | 9 | 682.17 | 106/160 | 0 |
| Frontier Relay | 100.22 | 15/145 | 10 | 599.33 | 71/145 | 0 |

### What got worse

All four fixed losses versus `c0e34b0` were Hub Spoke Relay (−16.36), Hidden Recon Surge (−7.58), Relay Under Blackout (−5.60) and NFZ Corridor Wall (−0.50). The minimum on Relay Under Blackout fell from 484.09 to **478.49**, despite the synthetic mean rising 12.31. The controller delivered 68/182 orders there, 59 on time. Sequential Blackout Wave remained the weakest adversarial case at 521.90.

## Published QA cases

M1 reran both controller commits with `tools/sweep.py` at `8a2c2b3` on seeds 620000–620029. The generator varies layouts, pad counts, budgets, demand and weather. These cases were already public to the team. Reserve fresh inputs for the blind decision.

| Revision | Mean | Minimum | 10th percentile¹ | Final across 30 | Max CPU per map | Max wall per tick |
|---|---:|---:|---:|---:|---:|---:|
| `c0e34b0` | 540.46 | 482.60 | 498.92 | 523.10 | 878.13 ms | 12.981 ms |
| `46cd17b` | 553.19 | 490.57 | 503.78 | 534.40 | 746.16 ms | 13.176 ms |

¹ Nearest rank, the third-lowest of 30 map scores. Both runs scanned 30/30 zones with zero crashes, NFZ hits, invalid actions, failed maps or same-tick transfers. M4's [saved report](../runs/qa/sweep.json) matches the earlier controller's scores. Older five- and ten-seed spot checks used different inputs and are excluded.

**Seven-map sensitivity.** Across all 2,035,800 subsets of seven distinct cases, the average Final went from 528.19 to 538.98. The new controller won 1,764,279 groups, tied 58 and lost 271,463. The mean paired change was **+10.79**, with a 10th percentile of **−1.35**. Groups share maps. These are descriptive comparisons on 30 cases, so they cannot establish a private win probability.

To reproduce, pair scores by seed and enumerate each seven-element subset once. Use integer cents. For each controller compute `sum(seven scores) + 3 × min(seven scores)` in cents and divide by 1,000 for the group Final in points. Compare before rounding.

### Highest-priority failure for M3

On Mountain Frontier, seed 620007, the score fell 23.57 to **490.57**. Scout D08_S spent ticks 37–76 docked at unpowered J, starting with 8.2% battery. D05_S spent ticks 93–132 at unpowered A49, starting with 11.1%. Across all 30 maps, pad waits fell from 2,490 to 1,812 drone-ticks while standby at offline hubs rose from 2,190 to 3,391. Some waits can be intentional.

| Diagnostic rerun on 620007 | Delivered | Score | Difference |
|---|---:|---:|---:|
| Original | 55/145 | 490.57 | — |
| Remove no-fly zones | 58/145 | 492.15 | +1.58 |
| Remove blackouts | 60/145 | 548.21 | +57.64 |
| Remove storms | 59/145 | 487.79 | −2.78 |
| Remove all three hazards | 66/145 | 571.61 | +81.04 |

The reruns use temporary copies through `--ablate-worst` and stay outside the score tables. The effects interact. Removing blackouts measures sensitivity to the environment. An improved charging policy may recover only a fraction of that gap.

**Look before the pickup.** D08_S delivered O128 at tick 21 with 39.4 battery, headed to J under a blackout warning at 22, loaded O101 during the outage at 30 and delivered it on time at 34 with 11.7 battery left. The nearest powered dock was then about 242 distance units away after allowing for docking radius. Even granting 50 units per tick, the trip needed at least five moves and about `5 × 0.9 + 242 × 0.035 = 12.97` battery. Actual speed was bounded by `42 + 0.35 × 13.42 < 47` on this map. A powered diversion at tick 35 was already infeasible. Compare the tick 22 landing choice and the value of O101 against the subsequent wait. A late routing change alone cannot recover that time.

## Rejected experiments and historical suite

On the earlier 4 + 8 + 3 suite, planned transfers reduced Public Final by 37.00 and the Frontier Relay score from 591.68 to 518.09. Both proxy Finals also fell. **Reject planned transfers.** Keep `UNLOAD` for recovery. The engine permits same-tick handoffs, but a receiving drone must give up its own choice of work.

<details>
<summary>Earlier M3 development runs, grouped separately because the proxy maps changed</summary>

Tags below identify local experimental runs on the earlier `165b7e2` map set. Some intermediate implementations were never committed. Each score cell gives Final / mean / minimum. Every row recorded zero crashes, NFZ hits, invalid actions and errors.

| Trial | Public · 4 | Synthetic · 8 | Adversarial · 3 | Max CPU / tick wall (ms) | Decision |
|---|---|---|---|---:|---|
| `m3_v1` | 574.20 / 606.50 / 498.83 | 594.21 / 608.60 / 560.62 | 495.70 / 502.20 / 480.54 | 625.43 / 9.714 | Keep route simulation |
| `m3_pairs` | 583.75 / 621.91 / 494.71 | 605.72 / 617.26 / 578.78 | 513.59 / 516.61 / 506.55 | 855.86 / 18.529 | Retain pairs for testing |
| `m3_seek` | 585.44 / 614.77 / 517.00 | 584.94 / 594.28 / 563.17 | 493.66 / 499.03 / 481.12 | 1178.74 / 20.791 | Revise repositioning |
| `m3_balance` | 614.57 / 638.19 / 559.46 | 579.97 / 595.57 / 543.56 | 502.27 / 504.51 / 497.04 | 1319.42 / 19.492 | Synthetic floor still lower |
| `m3_v2` | 622.63 / 638.00 / 586.77 | 601.23 / 613.90 / 571.68 | 504.75 / 511.08 / 489.97 | 1097.30 / 21.649 | Recon dispatch still inactive |
| `m3_scans` | 603.28 / 625.49 / 551.47 | 601.77 / 614.66 / 571.68 | 504.75 / 511.08 / 489.97 | 1092.01 / 17.705 | Revisit dispatch cost |
| `m3_reserve` | 633.37 / 651.24 / 591.68 | 622.31 / 633.27 / 596.74 | 515.49 / 517.12 / 511.68 | 1872.18 / 28.939 | Reference for relay test |
| `m3_relay` | 596.37 / 629.92 / 518.09 | 615.52 / 628.34 / 585.63 | 505.78 / 508.48 / 499.48 | 1264.00 / 22.966 | Reject |
| `m3_fast` | 631.74 / 649.36 / 590.62 | 625.09 / 635.34 / 601.18 | 515.01 / 518.67 / 506.45 | 822.48 / 15.386 | Keep faster search |
| `m3_coverage` | 640.44 / 657.30 / 601.10 | 629.35 / 641.66 / 600.63 | 527.02 / 528.19 / 524.30 | 846.74 / 13.731 | Retain class coverage |
| `46cd17b` | 641.76 / 659.94 / 599.33 | 630.43 / 641.78 / 603.96 | 527.19 / 528.43 / 524.30 | 703.04 / 13.546 | Recheck previous detour |

</details>

## Final sprint V2 · 28 December 2026, Dhaka

**M1 selected Champion `46cd17bcf27ee469ed27984479261ddfa8e820a6` at 21:17 and confirmed the choice with M3/M4 evidence at 21:23.** No patch or score promotion. Both blind reservations remain sealed. The local release is frozen; portal submission is pending.

- **M2 artifact:** `dist/DD-2026-E1056459.py` (local only), 29,719 bytes, SHA-256 `7bd88112c118b5d1b16d69b2166f94109e0dca4d6770b0651f30eb91e661d9f9`. The [source](../submissions/team_bot.py), release snapshot, package and separate fallback (`dist/fallback/46cd17b/DD-2026-E1056459.py`) match byte for byte. Upload only the team-code file, not the evidence.
- **Harness:** `8343c4354ffa62459720f1ab766ef5629ab331aa`, engine 2.1.0, Windows Python 3.14.5. Maps `a6891fb6cb0309453c0c91650c933f9c6f4fdea4`: public tree `18a33cc841db23dbabf87b42a2f999ea83d7420f`, proxy tree `54f6518c4ad8d39b3dc8a0103788f289f6c14a71`. Runner and engine trees match the frozen report.
- **Byte accounting:** Git/M3/M4 used LF (29,074 bytes, SHA-256 `33c10d8f5376b6df26fcbc02e4e560cf736b046df2191347b774fe8886ee91cb`). A separate clean LF verification (`lf-cross-check/release-lf.log`) reproduced that exact package, engine, benchmark, suite fingerprint and all 47 scores. Expanding LF to CRLF in memory gave the selected Windows bytes exactly, matching the [previous Windows receipt](../scripts/sprint/fallback.json). See local `identity.json`. Do not convert the upload.

### M2 playtests and incident report

Skill parity, sandbox, AST, fleet draft, timing and repeated public determinism passed. All 17 unique source rows matched the verifier snapshot and fresh packaged-file rows on every non-timing field. Published QA used **only** seeds 620000–620029. Every row below had **0 crashes, 0 NFZ hits, 0 invalid actions and 0 errors**. No team timing flags. Peaks are per suite in ms: startup CPU / total decision CPU per map / single-tick wall. Fixed timings are from the first source run; the separate verifier's 17-map peaks were 31.25 / 1609.38 / 55.465.

| Set | Final | Mean | Min | Worst case | Peaks (ms) |
|---|---:|---:|---:|---|---:|
| Public · 4 | 641.76 | 659.94 | 599.33 | Frontier Relay | 46.88 / 1234.38 / 31.103 |
| Synthetic · 10 | 569.69 | 608.77 | 478.49 | Relay Under Blackout | 31.25 / 2312.50 / 46.394 |
| Adversarial · 3 | 536.46 | 542.71 | 521.90 | Sequential Blackout Wave | 31.25 / 1796.88 / 35.925 |
| Published QA · 30 | 534.40 | 553.19 | 490.57 | Mountain Frontier · 620007 | 46.88 / 2343.75 / 71.199 |

All Finals match the reference. [Portable 47-row report](../scripts/sprint/release_v2.csv) lists input hashes, incidents and all three timings per map. Fixed rows use the Windows source run; QA hashes use the sweep's deterministic JSON serialization. The [round generator](../scripts/sprint_cases.py) last changed at `002dab7`, [stress generator](../tools/stress_gen.py) at `3332dce`. The [frozen manifests](../scripts/sprint/rounds.json) pin both file digests.

[M4 handoff](../scripts/sprint/M4-public-handoff.zip): the four original public replays, `latest_champion.json` with only the bot path made repository-relative, and a manifest with revisions and digests. All four timelines cover ticks 0–239 and end at 686.33, 671.93, 682.17 and 599.33 respectively. Frontier Relay's frames, events, fleet and score match [M4's saved replay](../runs/sprint/final_pub04.json), including decisions at 41, 45, 51 and 67.

Local evidence (ignored by Git): `dist/evidence/v2-8343c43-kxq7g883/` contains `release.log`, `latest_release_7bd88112c118_kxq7g883.json`, `sweep.json`, `latest_champion.json`, `latest_package.json`, `local-verification.json` and the supporting checks named here.

**Post-sync package check, 21:43.** The original Windows package and fallback inherited a private staging directory's permissions. Both were readable by the build account but not by the desktop account. Preserved those copies locally. The [packager](../tools/pack.py) now stages beside the destination, including on rollback ([regression](../scripts/test_m2_final.py)). Rebuilt at `e800d258be52f954532d200bc21bd98776ba3d57` after integrating `b8ec752`. The desktop account read both new files, with the same 29,719 bytes and hash as above. No controller change.

The fresh release check, official source and package checks, 17 fixed cases and 30 published QA cases passed with unchanged scores and no incidents or team timing flags. Fixed source peaks: 46.88 / 3140.62 / 121.192 ms; packaged file: 46.88 / 2515.62 / 64.075 ms; QA: 46.88 / 3218.75 / 169.776 ms. Local recheck reports: `dist/evidence/v2-e800d25-diql56oz/` contains `release.log`, `latest_release_7bd88112c118_diql56oz.json`, `sweep.json`, both benchmarks, test logs and `local-verification.json`.

**Stress checks, separate from scored maps.** All 42 script tests (including [seven new V2 tests](../scripts/test_sprint_v2.py)) and all 15 tests under `runs/` passed after sync (eight before sync). Scripted probes intentionally induce invalid commands and depletion; those are not Champion incidents. Twelve ±0.0004/exact drain cases exercise loaded landing, flight, hover and airborne delivery. Exact-zero landing survived; insufficient energy or airborne zero crashed. A loaded Heavy escaped two closing zones during a surge and wind change, clipped at the map edge, then docked at tick 13 with 64.56 battery. A separate one-tick gap allowed a safe wait and landing; the low-battery guard was checked directly. Also checked five-way pad priority, overlapping outages, unpowered refuge, competing claims, failed cargo, expiry, late recon, sparse/corner/cluster layouts, a late Heavy burst and impossible last-tick demand. The scripted perishable handoff preserved first load; it does not demonstrate Champion relay planning.

**Missed opportunity versus infeasibility.** On development 1210019, D01_H stood by at tick 8. The surplus gate required 2.474 aircraft at the origin versus 2 present. The scripted probe (`probe.json`) loaded O086 at 25, delivered at 30 before deadline 38 and returned at 37 with 44.713 battery. This proves feasibility, not policy gain. On 1210049 at tick 104, NFZ-2 covered D01_H through 135. Even allowing 29.663 units/tick and docking radius, a clean departure at 136 requires at least 12 moves to B521: earliest pickup 148, after O060's deadline 139. The earlier choice was open: M3 demonstrated a powered C904 alternative at tick 40. The 72 pad-wait drone-ticks are distinct from outage standby.

### M1 paired scoring audit

Rebuilt only the two exposed pools; both manifest hashes, all 120 [memberships and map hashes](../scripts/sprint/cases.csv) and the [frozen Champion results](../scripts/sprint/rounds.json) matched. Recomputed **119** seven-map Finals from [individual scores](../runs/sprint/scores.csv) with the official aggregator (70% mean + 30% minimum, rounded per round), then averaged paired differences against the Champion. The [paired report](../runs/sprint/report.json) agrees. Development: seven rounds, mean **531.470**, min 445.39, P10 469.97. The extra development case 1210049 (412.26) is excluded from scored statistics but included in safety and timing; the regression test injects an invalid action there to verify this. Recorded safety summaries across 7 × (17 + 50 + 70) = 959 evaluations are clean; this was an audit, not 959 new simulations.

| Validation · 10 rounds | Mean Final | Gain | W/T/L | Map min | P10 | Worst round Δ | Worst map Δ |
|---|---:|---:|---:|---:|---:|---:|---:|
| Champion | 529.821 | — | — | 435.69 | 453.36 | — | — |
| C1 | 530.522 | +0.701 | 7/0/3 | 436.76 | 455.25 | −0.48 | −7.48 |
| C2 | 529.920 | +0.099 | 6/0/4 | 435.71 | 459.44 | −6.34 | −17.20 |
| C3 | 531.446 | +1.625 | 6/0/4 | 435.69 | 473.31 | −2.27 | −24.70 |
| D1 | 527.967 | −1.854 | 3/0/7 | 419.23 | 461.95 | −10.57 | −26.83 |
| D2 | 529.688 | −0.133 | 0/9/1 | 435.69 | 453.36 | −1.33 | −3.31 |
| D3 | 518.252 | −11.569 | 1/0/9 | 386.05 | 460.93 | −31.86 | −76.00 |

**No challenger reached 534.821 (+5).** C3 lost 24.70 on 1310051 combined despite its better P10. Combined hazards set the Champion minimum in 7/7 development and 9/10 validation rounds; each unique minimum carries 40% while lowest. The older 528.63 is one aggregate over 40 maps, not a paired round mean. [M3's separate panel](https://github.com/Al-mizan/decode-the-storm-JU_Token_Sesh/commit/c96fcafa29b57f4f7e5197066effbdd3ce987b6e) mixed 30 layout variants and 40 unseen cases (C3 −0.341); it cannot replace these frozen rounds. C1–C3 are from that commit, D1–D3 are identified by recorded snapshot hashes only. Neither exposed panel predicts the hidden distribution.

Champion mean score by family on the [frozen cases](../scripts/sprint/cases.csv), from the [individual scores](../runs/sprint/scores.csv). The ungrouped diagnostic is excluded.

| Pool | Cold chain | Combined | Corridor | Freight | Isolated | Late recon | Relay |
|---|---:|---:|---:|---:|---:|---:|---:|
| Development | 569.720 | 464.686 | 601.190 | 562.220 | 526.196 | 614.036 | 582.597 |
| Validation | 564.200 | 463.085 | 606.927 | 555.524 | 534.597 | 613.666 | 575.870 |

**M3/M4 handoff received, 21:23 (three minutes after the handoff target, before selection closed).** [Independent safety audit at 6ec216a](../runs/safety_v2/README.md): both owners recommend no change. M3 checked 260,640 commands across 137 maps. M4 reported 170 distinct incident-free inputs, including three separate layout probes. Verified both CSV digests against [their checks](../runs/safety_v2/checks.json), the 167 shared scores and scenario hashes (LF fixed inputs), and all four **byte-identical** replay hashes. M4 used independent exports on `2378e7d`, not our ZIP. The relevant engine, inputs, source and tools have no Git diff from our harness. The local Viewer check (`viewer-smoke.json`) also matched 960 scrubbed public scores and 240 Frontier starter/Champion pairs, plus play and pause. No evidence proves safe recovery from every possible trap.

**Submission pending.** M1/captain is the assigned uploader for team DD-2026-E1056459. The [organizer requirements](../README.md#event-format-and-deliverables) call for one UTF-8 team-code Python file plus a 3–5 minute video with own voice or captions, no AI voiceover. The guide refers to the announcement for the URL and file limits. No portal link or authenticated access was available. The [90-second clip](../runs/sprint/frontier.mp4) is only one segment, not a finished video. No upload, downloaded-byte check or private receipt is claimed. Follow the [captain checklist](CAPTAIN_HANDOFF.md) by 22:50; deadline 23:00 Dhaka.

## Post-review decision

**Keep `46cd17b`.** The [original experiment results](../runs/sprint/report.json) still stand. The [new comparison](../runs/review/report.json) records a fresh run of the Champion and three isolated changes on the frozen `a6891fb` suite and open sprint pools. None reached the required +5 mean gain. These validation maps were previously seen. Both blind sets remain sealed.

Each validation round uses 70% of the seven-map average plus 30% of its minimum. The table gives the mean of ten rounds, with the minimum and nearest-rank 10th percentile across the 70 maps. The seven development rounds exclude one extra diagnostic from scoring. Safety checks include it.

| Controller | Development mean | Validation mean | Gain | Round wins / ties / losses | Validation min / P10 | Worst paired map loss |
|---|---:|---:|---:|---:|---:|---:|
| Champion | 531.470 | 529.821 | — | — | 435.69 / 453.36 | — |
| E1 · Heavy dispatch | 532.510 | 530.614 | +0.793 | 3 / 3 / 4 | 435.69 / 479.37 | −25.60 |
| E2 · Pad forecast | 529.411 | 530.643 | +0.822 | 6 / 0 / 4 | 425.58 / 467.39 | −31.29 |
| E3 · More candidates | 530.667 | 529.787 | −0.034 | 0 / 9 / 1 | 435.69 / 453.36 | −1.35 |

| Controller | Public Final | Synthetic Final | Adversarial Final | 30 published QA Final / min | Peak init CPU / decision CPU / tick wall (ms) |
|---|---:|---:|---:|---:|---:|
| Champion | 641.76 | 569.69 | 536.46 | 534.40 / 490.57 | 15.13 / 1044.58 / 23.624 |
| E1 | 641.76 | 566.06 | 536.46 | 533.13 / 490.57 | 17.52 / 850.40 / 14.871 |
| E2 | 639.22 | 570.21 | 517.35 | 533.86 / 488.97 | 14.87 / 1059.37 / 25.064 |
| E3 | 641.76 | 569.69 | 536.46 | 534.40 / 490.57 | 33.79 / 1316.46 / 30.627 |

- [E1](../experiments/e1_heavy.py) checks whether a lone Heavy can reach a remote critical parcel, deliver on time and reach safety. On development seed 1210019 it delivered O086 at tick 27 and raised the score from 445.39 to 457.25. The earlier scripted probe delivered at 30. These are separate runs. Across the synthetic suite the minimum fell 15.51.
- [E2](../experiments/e2_charge.py) compares a ready job with a delayed departure using up to 16 ticks of pad contention and visible outages. Other drones can still change plans. Pad waits fell from 1,812 to 1,764 on published QA, but the adversarial minimum fell from 521.90 to 493.29.
- [E3](../experiments/e3_expand.py) tries singles ranked 7–10 only when the shortlisted singles and pairs all fail. It delivered the seventh order in the blocked-route drill. It won no validation rounds.

All three exclude crashed drones from hub coverage. The [engine drills](../runs/test_dispatch.py) exercise that case separately. Across four controllers × (17 fixed + 50 development + 70 validation + 30 published QA), all **668 evaluations** finished with zero crashes, NFZ violations, invalid actions or execution errors. This comparison repeats earlier inputs. Keep its count separate from the 959 evaluations in the [recording pack](RECORDING_PACK.md).

See the [per-map scores](../runs/review/scores.csv), [QA summaries](../runs/review/qa.json) and [reproduction commands](../experiments/VALIDATION.md). The original D1–D3 source files now match their published hashes in the repository.

AI coding agents assisted controller implementation, tooling, debugging, documentation and analysis. The submitter owns the final selection and verification.
