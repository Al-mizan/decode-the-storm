# Decode the Storm | Four-person technical sprint

**28 December 2026 · Dhaka time** · Select by **21:25** · Freeze at **22:00** · Finish upload by **22:50** · Deadline **23:00**

**Keep Champion `46cd17b`.** Only a reproduced safety or execution failure can justify a controller change. Both blind reservations stay sealed. Start all four briefs in parallel. Read [AGENTS.md](AGENTS.md) first and run commands from the repository root.

## Pick your brief

| Teammate | Start now | Deliver to the team by 21:20 |
|---|---|---|
| [M1 · Captain and scoring](docs/final-sprint-v2/M1.md) | Pin the source, audit score claims and confirm portal access. | Decision log with a proposed revision, evidence and any blockers. |
| [M2 · Playtests and packaging](docs/final-sprint-v2/M2.md) | Play four public maps, save each replay, then run official checks and the 17 fixed cases. | Fresh reports, stress results, incident counts and timing peaks. |
| [M3 · Controller safety](docs/final-sprint-v2/M3.md) | Trace emergency routing, energy and assignment decisions without editing the Champion. | A safety finding with a reproducible regression and minimal patch, or a clear no-change recommendation. |
| [M4 · Independent QA](docs/final-sprint-v2/M4.md) | Check recorded score and map identities, then inspect M2’s fresh replays. | Playback verdict, independent incident check and analysis of worst-case maps. |

## Handoffs and stop conditions

1. **Immediately** — M2 gives M4 each replay as it finishes. Send any failure to M3 and M1 with map bytes, controller hash, tick, drone, cargo, battery, action and preceding safe frame. Keep working on independent checks.
2. **By 21:10** — M2 and M4 distinguish an engine or controller failure, an in-game drone crash, a playback fault and a missed opportunity. For a suspected controller defect, M2 supplies a failing regression and M3 reproduces it twice before a minimal edit. Keep official files and all fixed input maps read-only.
3. **By 21:25** — M1 records one revision. A patch needs clean public checks, all 17 fixed maps, 30 published QA cases, the failing case and affected stress tests. M4 compares the same development and validation groups before acceptance. Flag any unresolved risk. Never pass off incomplete checks as a clean result.
4. **By 22:00** — M2 verifies and preserves the exact team-code package. M3 confirms source identity, M4 confirms report identity and M1 freezes the release. Drop optional work first if time runs short.
5. **By 22:50** — M1 handles the portal and retains a private receipt. M2 checks the uploaded controller bytes where supported. Reserve ten minutes for transfer recovery. The [recording notes](docs/FINAL_SPRINT_VIDEO_NOTES.md) are outside these four technical assignments.

**Status format** — Each teammate reports the revision and SHA-256, checks completed, evidence location, failures or missing checks, and the next person who needs the result.

## Shared stress tests

The Champion's lowest score came from the combined-hazard family in **7/7 development rounds and 9/10 validation rounds**, calculated from [scores.csv](runs/sprint/scores.csv) and [frozen memberships](scripts/sprint/cases.csv). A unique minimum carries 40% of its seven-map round while it stays lowest. These rounds deliberately include one map per family. The organizers' hidden distribution is unknown.

**M2 runs these checks in order.** M3 reviews the controller decisions and M4 checks the outcomes independently. Reuse existing scenarios first. Save targeted tests separately and label scripted engine probes. An intentionally induced failure in a probe tests the rule and must stay outside controller score summaries.

| Priority | Stress case | What must hold |
|---|---|---|
| P0 | Battery just below, exactly at and above the required drain | A drone that covers the drain and lands at zero survives. Insufficient energy causes a crash even at a hub. Reaching zero in the air also causes a crash. Include hover, loaded movement and airborne delivery. Keep headroom for rounded observations. |
| P0 | Two NFZs close around a returning Heavy during a storm surge and wind shift | Check segment intersections and boundary clipping. Inspect `escape`, `wait for gap` and `low battery` for a survivable next step. A move toward a hub alone proves no safe return. Test a shorter step or safe hold only if a trace exposes a failure. |
| P0 | One pad, five depleted drones, followed by overlapping outages | Verify lowest battery ratio then drone ID. During an outage, docking, loading and unloading work, charging does not. Preserve an unpowered emergency refuge. Separate real pad queues from docked standby. |
| P0 | Duplicate requests, expired or missing order, overweight pair, invalid coordinates and a crashed drone | One action per live drone, legal coordinates, live order IDs, valid payload and unique claims. Crashed drones receive no actions. Failed cargo cannot reenter the queue. |
| P1 | Late recon, perishable unload/reload and same-tick transfer | Use sensor range and remaining delivery time. Preserve the first load tick. Check unload-before-load in a separate engine drill. The Champion does not plan relays. |
| P1 | Lopsided clusters, nearly collinear depots, corner hubs, low demand and late heavy bursts | Vary IDs, pads, budgets and wind. Check one feasible delivery on sparse maps and safe standby when none exists. Zero deliveries earns zero fleet-safety points even without a crash. |

**Avoid fitting the test set.** Freeze layouts, seeds and group membership before seeing scores. Use development maps to diagnose, preserve the existing validation set for comparison and label any new stress cases separately. The validation scores have already been seen. Never tune on them or the blind maps. Report every failed map, the worst paired loss and results by family. Test both a feasible missed trip and a physically impossible one so an always-idle or always-launch policy cannot look successful.

## Which rules apply

| Decision | [Wave 2](docs/WAVE2_PROMPTS.md) | [Final sprint](FINAL_SPRINT_PLAN.md) | Decision for this window |
|---|---|---|---|
| Experiments | Six isolated copies, one idea per copy | Assignment and charging first | Retain isolation. Stop score promotion. C2 and D1 only partially address the proposed assignment and queue models. |
| Selection | Beat 528.63 on one 40-map aggregate | Average ten paired seven-map differences, require +5 on validation, then blind confirmation | Use 40 maps for diagnosis only. No eligible challenger. Keep blind inputs sealed. |
| Ownership | M1 integrates the Champion, M4 develops D variants | M3 owns controller changes, M4 evaluates | Follow [AGENTS.md](AGENTS.md). M1 decides, M3 edits, M2 verifies, M4 checks independently. |
| Timing | Well below 10,000 ms decision CPU | Below 5,000 ms decision CPU and 200 ms worst tick | Use the tighter targets for review. Official caps are 5,000 ms startup CPU, 30,000 ms decision CPU and 2,000 ms wall per tick. |

**Evidence.** [M4's paired report](runs/sprint/report.json) gives a Champion validation round mean of **529.821**, minimum map **435.69** and P10 **453.36**. The +5 threshold was **534.821**. C1 gained 0.701, C2 gained 0.099, C3 gained 1.625, D1 lost 1.854, D2 lost 0.133 and D3 lost 11.569. C3 won six rounds but lost 24.70 on its worst validation map. Keep M3's separate panel distinct. The 959 clean controller-map evaluations cover seven controllers across 137 inputs.

**Engineering shortcuts already available.** The integrated GitHub revision `6bd9d3d` matches the local Champion, engine, runner and fixed map trees. The [M4 branch at fa064d4](https://github.com/Al-mizan/decode-the-storm-JU_Token_Sesh/tree/fa064d4735f12b0c17c5700a3ea5f7afeaea3b76/runs/sprint) holds the replay files and comparison tools. For experiments, [wave2_compare.py](runs/wave2_compare.py) accepts a Git revision and source path. Keep release verification restricted to the submission path. [sprint_report.py](runs/sprint_report.py) verifies matched reports before charting. Use unique `--out` and `--output-dir` directories. Avoid overwriting `runs/qa` or comparing by filename alone.

## Optional research after the safety checks

The [Champion](submissions/team_bot.py) already implements the requested greedy-to-simulation sequence. Keep its budget enumeration, priority and freshness scoring, small-payload-first assignment, single and paired routes, wind-aware flight simulation, hazard forecasts, landing reserves, recon and per-tick replanning. Use the following as a research queue. **No score experiment enters tonight's release.** Skip research whenever a failure or release check needs attention.

1. **First choice, scarce Heavy relocation.** Only when an idle Heavy has no worthwhile local trip, check a bounded number of visible, unclaimed remote critical orders beyond Runner capacity. Simulate empty flight, pickup tick, loaded flight, delivery and safe return using the actual remaining battery. Compare weighted reward, deadlines, empty travel and lost local opportunities. Recheck every tick. A surplus exception must never bypass the energy or hazard checks.
2. **Second choice, charging and hub selection.** Compare the best immediate launch with a delayed one after a bounded pad estimate, visible blackout and forecast changes. Recompute expiration, freshness and safe return at the predicted departure. The 40-map sweep's 4,979 `standby_ticks` measure below-full docked time at offline hubs. Its 1,916 `pad_ticks` measure actual pad contention. Neither count alone proves a lost delivery.
3. **Third choice, feasible alternatives.** If six singles and six pairs yield no feasible route, test singles ranked 7–10. After a contested order is taken, reconsider the loser's available trips. Measure extra CPU and on-time value. Test these changes independently.
4. **Defer larger changes.** Separate early recon from two-obstacle routing before attributing C3's result. Keep fleet mix, adaptive demand, efficiency weighting, large bundles, relays and a pathfinding rewrite out of the time-critical work. D3 lost 104.47 on a freight case after drafting no Heavy.

For any future comparison, pin controller bytes, scenario hashes, suite and engine fingerprints, benchmark version and limits. Tabulate group gains, wins/ties/losses, mean, minimum, nearest-rank P10, safety and peak timings. Review delivery value, SLA, efficiency and empty flight alongside final score. Extra deliveries alone cannot establish a win.
