# Controller decision log

**Keep `46cd17b` as the fallback.** It improved 13 of 17 fixed maps and 22 of 30 published QA maps over `c0e34b0`. The weakest synthetic score fell by 5.60. The [selection and release checklist](CAPTAIN_HANDOFF.md) describes what would justify replacing it.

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
