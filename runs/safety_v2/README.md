# M3 and M4 safety handoff · 28 December 2026

**Recommendation to M1 — retain Champion `46cd17b` unchanged.** The release check passed. No safety or execution defect reproduced on 170 distinct inputs. The two Heavy decisions expose scoring opportunities. Neither justifies a change under the [selection rule](../../FINAL_SPRINT_PLAN_V2.md). Both blind sets remain sealed.

**M2 package check.** The local [source](../../submissions/team_bot.py), Git blob and `dist/DD-2026-E1056459.py` match byte for byte. The tested file is 29,074 bytes with LF endings and SHA-256 `33c10d8f5376b6df26fcbc02e4e560cf736b046df2191347b774fe8886ee91cb`. The [older receipt](../../scripts/sprint/fallback.json) used CRLF. Converting the LF files to CRLF in memory reproduced its 29,719-byte digest, engine and benchmark fingerprints, and all 17 input hashes. Keep the tested LF package intact. M1 owns the selection and upload.

## M4 · Independent results

I generated fresh replays and reports locally on harness `2378e7d` because this checkout had no new M2 handoff. I checked the sandbox, official limits, source, engine, benchmark, suite fingerprints and map hashes. All 137 Champion scores matched [the saved rows](../sprint/scores.csv) and all 120 sprint memberships matched [the frozen inventory](../../scripts/sprint/cases.csv). An independent repeat of the 17 fixed maps and the release rerun of all 47 fixed and QA maps agreed on scores and incidents. Repeats count once.

| Inputs | Maps | Final or mean of round Finals | Lowest map | P10 of grouped maps |
|---|---:|---:|---|---:|
| Public | 4 | 641.76 | Frontier Relay · 599.33 | — |
| Synthetic | 10 | 569.69 | Relay Under Blackout · 478.49 | — |
| Adversarial | 3 | 536.46 | Sequential Blackout Wave · 521.90 | — |
| Development · 7 rounds | 49 | 531.470 | 1210019 · 445.39 | 469.97 |
| Development diagnostic | 1 | excluded | 1210049 · 412.26 | — |
| Validation · 10 rounds | 70 | 529.821 | 1310000 · 435.69 | 453.36 |
| Published QA · 620000–620029 | 30 | 534.40 | 620007 · 490.57 | — |
| Separate layout probes | 3 | excluded | Cluster · 472.16 | — |

**No exceptions, draft failures, crashes, NFZ hits, invalid actions or timeouts.** Startup CPU peaked at 16.79 ms. Decision CPU peaked at 1,014.46 ms per map and tick wall time at 22.927 ms, both on corridor 1210027. All runs met the team's tighter 5,000 ms decision and 200 ms tick targets. The separate cluster, near-line and corner layouts scored 472.16, 521.09 and 488.96. These small samples cannot predict the hidden distribution.

**Worst cases.** Combined hazards set the unique minimum in 7/7 development and 9/10 validation rounds. Freight 1310050 set the other minimum at 497.66. On the 17 grouped combined maps the fleet scanned all 34 zones, delivered 101 of 408 hidden orders and delivered 340 of 741 critical orders. It spent 954 drone-ticks waiting for a pad and 1,893 docked below full charge during an outage. None requested charging while offline. Standby time alone cannot establish that a useful trip was feasible.

### Viewer v2

Both score panes matched the corresponding replay frame at every tick from 0 through 239 on each map. Play, pause, scrubbing, backward seek and automatic stop at 8× passed in offline Chrome with zero page errors. Both final scores matched the benchmark records.

| Map | A · starter score | A · crashes | B · Champion score | B · crashes |
|---|---:|---:|---:|---:|
| Valley Ops | 200.95 | 9 | 686.33 | 0 |
| Gale Corridor | 176.90 | 8 | 671.93 | 0 |
| Cold Chain Surge | 215.88 | 9 | 682.17 | 0 |
| Frontier Relay | 100.22 | 10 | 599.33 | 0 |

The fresh Frontier replays matched the saved [starter A](../sprint/base_pub04.json) and [Champion B](../sprint/final_pub04.json) byte for byte. In B, D08_S revealed eight orders at tick 41, picked up HO004 and HO007 at 45 and delivered at 53 and 56. D06_R picked up HO001 and HO003 at 51 and delivered at 64 and 67. All four were on time.

## M3 · Flight and assignment audit

Across 32,880 ticks on the 137 fixed and sprint maps, the [action audit](../trace_safety.py) checked 260,640 commands, including 74,293 loaded moves and 10,813 airborne deliveries. Every live drone had one command. Coordinates, visible orders, load claims, payloads and cargo ownership passed. All 1,145 airborne idles were planned holds. The lowest airborne battery was 2.48061 on 1310038 at tick 237. D07_S docked with 1.41412 at 238 and charged at 239.

The [controller](../../submissions/team_bot.py) simulates the loaded trip and landing, adds a launch reserve, and updates the route every tick. Its 0.02-unit docking and delivery margins help absorb rounded observations. A powered hub can lose to a nearer offline refuge. Charging discounts still omit future contention. No full-map trace in the 137 used `escape`, `wait for gap` or `low battery`. If every predicted return fails, `escape` can still choose a direction by proximity or hover. Safe recovery from an arbitrary trap remains unproven.

**Unscored drills.** A scripted outbound leg put a loaded Heavy inside two warning circles during a surge. The Champion took over at tick 13, cleared both before activation at 15, handled the wind shift, and unloaded at the offline hub at 25 with 60.28 battery. [Seven tests](../test_safety_v2.py) also cover wind clipping, conflicting and expired claims, failed cargo, sparse demand, late recon, pad priority, outages and same-tick perishable transfer. The transfer is scripted. Eighteen energy probes varied loaded movement, hover and airborne delivery by ±0.001 and exact payment in calm and storm conditions. Exact payment survived only when landing. Deliberately forced crashes are excluded from Champion totals.

### Two Heavy decisions on development maps

Both original games reproduced twice with identical replay bytes. The alternatives below change only D01_H's orders after the stated prefix. Each completed without incident. Neither establishes a net score gain.

1. **1210019 · Feasible missed pickup.** At tick 8 the only Heavy was empty and fully charged at J716. The surplus check stopped relocation before route evaluation. Supply 2 was below the required 2.474. C956 had no Heavy but its total supply 2 also exceeded the destination threshold 1.026. The 12.8 kg critical O086 expired after tick 63. The [scripted pickup](../../scripts/sprint_probe.py) matched the first eight frames, loaded at 25, delivered at 30 against deadline 38 and returned by 37 with 44.713 battery. The original Heavy delivered O008 at 31, so the alternative has an opportunity cost.
2. **1210049 · Later departure blocked, earlier choice open.** At tick 40 D01_H had 72.221 battery. J698 was three steps away and offline through 89. Its capped outage penalty of 12 kept its estimated cost below powered C904, 16 steps away. Holding C904 as the preferred landing in a separate run matched the first 40 frames, reached the dock by 56 with 17.336 battery and charged that tick. The original waited at J698 for 47 ticks from 43 through 89. Those were separate from the fleet's 72 pad-wait ticks. NFZ-2 was first announced at 58 and covered the dock from 73 through 135. By the time O060 appeared at 104, even a full battery could not enable a legal departure before 136 and a delivery by 139.

**Research after freeze.** Test a bounded exception for remote Heavy-only critical jobs against lost local reward and a simulated safe return. Then compare queue and outage forecasts against immediate smaller trips. Finally, expand from six to ten singles only when none of the first six is feasible. Keep each change isolated, use development evidence, and preserve the blind reservations.

## Evidence and reproduction

[Checks, hashes, replay identities, scripted pickup and layout settings](checks.json) · [170 scenario measurements](measurements.csv) · [137 action summaries](actions.csv)

The QA sweep omits critical and hidden breakdowns. Blank cells mean unavailable. QA input digests were reconstructed with the sweep's deterministic JSON encoding. The extra layouts use `tools.stress_gen.build_scenario(**arguments)` with the saved arguments and sorted JSON keys followed by a newline.

Run from the repository root. The trace checks the pinned Champion only. Its instrumentation is excluded from benchmark timings.

```bash
set -e
work=$(mktemp -d)
python3 -m unittest discover -s runs -p 'test_*.py' -v
python3 scripts/test_sprint.py -v
python3 scripts/sprint_cases.py prepare --out "$work/pools"
python3 runs/trace_safety.py --pools "$work/pools" --out "$work/actions.csv"
cmp runs/safety_v2/actions.csv "$work/actions.csv"
python3 runs/wave2_compare.py 46cd17b submissions/team_bot.py --pools "$work/pools" --out "$work/recheck"
python3 .agents/skills/verify/release.py --revision 46cd17b
cmp submissions/team_bot.py dist/DD-2026-E1056459.py
```
