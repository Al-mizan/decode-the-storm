# M4 final sprint · 28 December 2026

**Recommendation for M1 — retain `46cd17b`.** The best challenger, C3, gained 1.625 points per validation round. It won six rounds and improved P10 by 19.95, but fell short of the +5 threshold and lost 24.70 on one combined-hazard map. No challenger qualified for blind testing. M1 owns selection.

[Paired results and timings](report.json) · [Individual scores and map hashes](scores.csv) · [Fixed comparison chart](comparison_chart.png) · [90-second Viewer segment](frontier.mp4)

## Recording cues for M1

Use [starter A](base_pub04.json) and [fallback B](final_pub04.json) in [Viewer v2](../../viewer/index.html) on Frontier Relay. Enable Compare Mode, then press V and L. The clip is silent 1080p H.264 at 30 fps for the team's own narration. Place it at 1:00–2:30 in the proposed four-minute video. It includes holds on decisions and accelerated playback near the end. Both replays span ticks 0–239. All 205 pairs of scores displayed during capture matched the replay frames.

| Clip time | Tick | Drone and visible label in B | What to show |
|---|---|---|---|
| 0:09 | 41 | D08_S · `scan R1` | Eight orders appear. A's D01_R already scanned at 40. The difference comes after the scan. |
| 0:16 | 45 | D08_S · `pair CRITICAL` | One Scout loads HO004 and HO007 at H3, then shows `deliver` at 53 and 56. A uses two aircraft and delivers each nine ticks later, still on time. |
| 0:27 | 51 | D06_R · `pair CRITICAL` | Follow HO001 and HO003. B shows `deliver` at 64 and 67, beating deadlines 66 and 70. A drops at 70 and 79 for half value and no on-time credit. |

At 1:24, A finishes with 15 deliveries, 10 crashes and 100.22 points. B finishes with 71 deliveries, 64 on time, zero crashes and 599.33 points. The total difference reflects the whole run. These pickups illustrate batching. Only the rejected D2 experiment below demonstrates deliberate relays.

## Evidence and scope

The fallback is Git `46cd17b`, SHA-256 `33c10d8f5376b6df26fcbc02e4e560cf736b046df2191347b774fe8886ee91cb`. The fixed suite is `a6891fb` with 4 public, 10 synthetic and 3 adversarial maps. The engine and evaluation checkout are 2.1.0 and `480fa23`. C1–C3 are separate files at `c96fcaf`. D1–D3 are local snapshots identified by their SHA-256 in the report. Only these six experiments were available. C2 and D1 test related assignment and charging ideas. Results apply to the measured files, with no combined candidate tested.

The report reuses the matched fallback and C runs. The fresh fallback run reproduced all 17 scores. The chart uses only the 17 matching starter and fallback inputs. Each pairing checks the engine, benchmark, sandbox, limits, scenario hashes and [preassigned groups](../../scripts/sprint/cases.csv). The seven controllers passed repeated public checks. Across **959 controller-map evaluations** including the development diagnostic there were **zero crashes, NFZ hits, invalid actions, errors or team timing misses**. This count excludes the starter. Initialization CPU peaked at 55.77 ms. The report gives fixed and pool safety counts and timing peaks separately.

M2's [blind commitment](../../scripts/sprint/rounds.json) remains unscored. Its private files were unavailable locally. A separate reserve of 70 maps in ten groups was generated in private temporary storage outside Git and left unscored. Its manifest SHA-256 is `0819d03c32a60e4b4577451fb579622e0b91f43b6f9eabe2b0137f14777275f6`. All 190 local seeds and hub layouts were distinct. Neither blind set informed any decision.

### Validation · ten rounds of seven

Each round uses the engine's 70% mean plus 30% minimum. Gain averages the ten paired differences against the fallback. W/T/L counts rounds. P10 is the seventh-lowest map score. Times are peak total decision CPU per map and peak wall time per tick, in milliseconds.

| Controller | Round mean | Gain | W/T/L | Map mean | Min | P10 | CPU / wall |
|---|---:|---:|---:|---:|---:|---:|---:|
| Fallback | 529.821 | — | — | 559.12 | 435.69 | 453.36 | 1670 / 37.5 |
| C1 bundles | 530.522 | +0.701 | 7/0/3 | 559.93 | 436.76 | 455.25 | 2086 / 58.0 |
| C2 auction | 529.920 | +0.099 | 6/0/4 | 559.36 | 435.71 | 459.44 | 1852 / 35.2 |
| C3 recon and detour | 531.446 | +1.625 | 6/0/4 | 560.81 | 435.69 | 473.31 | 2012 / 65.9 |
| D1 standby and charging | 527.967 | −1.854 | 3/0/7 | 556.94 | 419.23 | 461.95 | 882 / 16.4 |
| D2 relay | 529.688 | −0.133 | 0/9/1 | 559.08 | 435.69 | 453.36 | 938 / 16.5 |
| D3 fleet | 518.252 | −11.569 | 1/0/9 | 549.11 | 386.05 | 460.93 | 898 / 15.7 |

### Development · seven rounds of seven

The 50th case, `round_1210049_combined`, only enters safety, timing and diagnostic results. P10 is the fifth-lowest grouped score.

| Controller | Round mean | Gain | W/T/L | Map mean | Min | P10 | CPU / wall |
|---|---:|---:|---:|---:|---:|---:|---:|
| Fallback | 531.470 | — | — | 560.09 | 445.39 | 469.97 | 1742 / 41.7 |
| C1 | 531.866 | +0.396 | 5/1/1 | 560.66 | 445.39 | 469.97 | 1919 / 39.5 |
| C2 | 531.774 | +0.304 | 5/0/2 | 560.91 | 440.34 | 469.97 | 1722 / 25.6 |
| C3 | 532.297 | +0.827 | 4/0/3 | 560.29 | 445.39 | 476.15 | 1730 / 35.6 |
| D1 | 531.430 | −0.040 | 5/0/2 | 558.56 | 453.50 | 472.57 | 1010 / 21.5 |
| D2 | 531.473 | +0.003 | 1/4/2 | 560.34 | 445.39 | 469.82 | 1136 / 25.3 |
| D3 | 524.353 | −7.117 | 2/0/5 | 551.36 | 438.35 | 469.82 | 816 / 17.0 |

### Fixed scores · Final / minimum

| Controller | Public | Synthetic | Adversarial |
|---|---:|---:|---:|
| Fallback | 641.76 / 599.33 | 569.69 / 478.49 | 536.46 / 521.90 |
| C1 | 641.76 / 599.33 | 571.36 / 480.94 | 537.04 / 522.97 |
| C2 | 643.54 / 604.16 | 571.79 / 478.48 | 536.10 / 521.21 |
| C3 | 641.76 / 599.33 | 572.45 / 478.49 | 537.10 / 521.90 |
| D1 | 646.09 / 604.63 | 563.70 / 458.09 | 525.15 / 503.46 |
| D2 | 641.76 / 599.33 | 569.69 / 478.49 | 536.46 / 521.90 |
| D3 | 634.99 / 586.44 | 550.19 / 453.03 | 526.09 / 519.59 |

D1 improved public Final by 4.33 but lost 20.40 and 18.44 at the two proxy minima. C2 also lowered both proxy minima. D3 lowered all three. Full round scores and paired differences are in each controller's `finals` and `vs_base.differences` arrays in [report.json](report.json).

## First consequential differences on the worst paired losses

Both sides were replayed to the recorded score. These are the earliest observed changes in assignment, movement or fleet and their subsequent outcomes. Later decisions also contribute to the score. A seed identifies one exact map in [scores.csv](scores.csv).

| Trial | Development seed / loss | Decision and outcome |
|---|---|---|
| C1 | 1210024 relay / −4.56 | At 194 D01_H charges instead of pairing O013 and O141. D02_R waits for a pad. O011 arrives late at 233 instead of 224. |
| C2 | 1210001 corridor / −22.86 | At 39 D05_R stays on standby. The fallback loads O093 and delivers at 48. C2 never delivers it. |
| C3 | 1210001 corridor / −21.01 | At 35 D06_S scans R1 nine ticks earlier. HO006 arrives at 41 instead of 57, but D06_S drops O103 at 65 instead of 51. On-time deliveries fall from 93 to 88. |
| D1 | 1210003 relay / −31.28 | At 50 D07_S leaves for C822. It delivers O139 earlier but O053 slips from 81 to 125, late. Fleet pad waits rise from 23 to 85 drone-ticks. |
| D2 | 1210032 combined / −3.91 | At 194 D01_H turns toward J489 with O116. D05_S takes it at 200 and delivers five ticks earlier. O135, delivered at 225 by the fallback, goes unserved. |
| D3 | 1210036 freight / −104.47 | At draft the only Heavy disappears. No aircraft can carry 8.6 kg O107. The fallback's D01_H loads it at 0 and delivers at 11. D03_R spends ticks 114–239 on standby. |

| Trial | Validation seed / loss | Decision and outcome |
|---|---|---|
| C1 | 1310019 late recon / −7.48 | At 45 D01_H puts O082 ahead of O009 and O033. O009 slips from 57 to 59 and O033 from 63 to 64. Total drops rise from 109 to 112 while delivery value falls from 243.01 to 238.38. |
| C2 | 1310068 corridor / −17.20 | At 72 D06_R takes O080 from D08_S's plan. O080 still arrives at 75. O118 now goes to D03_R and slips from 77 to 79. Fleet pad waits rise from 46 to 62. |
| C3 | 1310051 combined / −24.70 | At 116 D06_S scans R2 seven ticks earlier. HO019 arrives ten ticks earlier, but O074 slips from 130 to 136 and O071 from 139 to 151. On-time drops fall from 60 to 56. |
| D1 | 1310052 corridor / −26.83 | At 7 D07_S stays instead of moving to A631. It takes O023 at 9 and misses the fallback's O128 + O037 pickup at 24. O037 goes undelivered. Fleet pad waits rise from 2 to 67. |
| D2 | 1310045 combined / −3.31 | At 198 D01_H diverts with O092 to J670. D03_R takes it at 204 and saves two ticks, but misses O118. The fallback delivered O118 on time at 233. |
| D3 | 1310013 cold chain / −76.00 | The draft cuts Runners from four to two. D06_S takes O023 at 0 instead of D08_S. At 5, fallback D04_R loads 7.3 kg O042. D3 has a Scout in that slot and never delivers O042. |

**Idle, queued and infeasible are distinct.** On validation 1310013, D3's D09_S spent 105 ticks on standby (73–177) while the whole fleet waited only four drone-ticks for pads. On 1310052, D1's D07_S actually reported `WAITING_PAD` at A631 from 226 through 239. Only the D3 freight draft rules out O107 by payload across the entire fleet. For an independently demonstrated feasible missed trip and a time-constrained counterexample, see [M2's development probes](../../scripts/sprint/README.md#m3--two-decisions-on-development-maps).

## Reproduce without touching the stored evidence

Run from the repository root. Use the exact D files only when their SHA-256 matches the report. These local experiments may be absent from another checkout. The C files come from Git. Each output directory must be new. The report command exports the chart and JSON pair. The edited video is a separate Viewer capture.

```bash
work=$(mktemp -d)
python3 scripts/sprint_cases.py prepare --out "$work/pools"
python3 tools/bench.py --bot bot.py --suite all --tag starter --output-dir "$work"
python3 runs/wave2_compare.py 46cd17b submissions/team_bot.py --pools "$work/pools" --out "$work/reports/base"
for src in c1_bundles c2_auction c3_recon_detour; do
    python3 runs/wave2_compare.py c96fcaf "experiments/$src.py" --pools "$work/pools" --out "$work/reports/${src%%_*}"
done
for src in d1_standby_charge d2_relay d3_fleet; do
    python3 runs/wave2_compare.py WORKTREE "experiments/$src.py" --pools "$work/pools" --out "$work/reports/${src%%_*}"
done
python3 runs/sprint_report.py --pools "$work/pools" --reports "$work/reports" --starter "$work/latest_starter.json" --out "$work/kit"
python3 -m unittest discover -s runs -p 'test_m4.py' -v
```
