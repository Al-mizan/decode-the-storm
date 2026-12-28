# Captain’s release checklist

**Team DD-2026-E1056459 · All times in Dhaka · Selection 21:25 · Code freeze 22:00 · Deadline 23:00**

**V2 decision: retain `46cd17b` unchanged.** [M1's decision and M2's verification](DECISION_LOG.md#final-sprint-v2--28-december-2026-dhaka) supersede the earlier selection window below. M3 and M4 concur, and the [post-review comparisons](DECISION_LOG.md#post-review-decision) also fell short of the five-point threshold. Both blind sets remain sealed. The [recording pack](RECORDING_PACK.md) includes the timed script and final upload checks. **Not submitted.**

## Verified Windows release

| Item | Recorded value |
|---|---|
| Controller commit | `46cd17bcf27ee469ed27984479261ddfa8e820a6` |
| Integrated engine and harness | `8343c4354ffa62459720f1ab766ef5629ab331aa` · engine 2.1.0 · package rechecked at `e800d25` |
| Public scenario tree | `18a33cc841db23dbabf87b42a2f999ea83d7420f` |
| Synthetic and adversarial tree | `54f6518c4ad8d39b3dc8a0103788f289f6c14a71` |
| Local output (not tracked) | `dist/DD-2026-E1056459.py` · 29,719 bytes, identical to the Windows [source](../submissions/team_bot.py) and separate fallback |
| SHA-256 of this package | `7bd88112c118b5d1b16d69b2166f94109e0dca4d6770b0651f30eb91e661d9f9` |
| Official checks | Source and package passed AST, draft, timing and repeated-run determinism on all four public maps |
| Benchmark and QA | 17 fixed + 30 previously published cases, zero crashes, NFZ violations, invalid actions or failed cases |
| Fixed Finals | Public **641.76** · Synthetic **569.69** · Adversarial **536.46** |
| Published QA | Mean **553.19** · Minimum **490.57** · Final **534.40** |

The current hash is for the verified CRLF checkout. The earlier LF package is the same Git content, **not** the same bytes. Do not resave or convert the selected file. Keep the [four public replays and benchmark](../scripts/sprint/M4-public-handoff.zip) and [47-case report](../scripts/sprint/release_v2.csv) separate from the upload.

## Before 20:50

- **M1** keeps the fallback package separately from later builds. Confirm access to the organizer's portal and its latest instructions. Keep credentials and receipts private.
- **M2** pins the integrated revision and both input trees. Confirm the full 4 + 10 + 3 suites. Keep new cases separate. Provide map identities and the generator revision to M4.
- **M3** gives M1 and M4 a commit and SHA-256 for each candidate. Compare assignment and charging changes separately. Start with the [tick 22 decision](DECISION_LOG.md#highest-priority-failure-for-m3) on the exposed outage case.
- **M4** reserves separate development, validation and blind inputs. Budget 50 / 70 / 70 maps. Freeze the seven-map groups and matching scenario bytes before scoring. Keep blind inputs private until selection. Seeds 620000–620029 are already exposed.
- By **20:50** nominate at most one challenger. If no revision passes validation, use the fallback and conserve the blind cases.

## Selection at 21:25

1. **Check identity and safety first.** Require the same scenario bytes and engine on both sides. Reject crashes, NFZ hits, invalid actions, bad drafts, timeouts, exceptions, missing maps, failed sandbox checks or nondeterminism. Investigate a failure on the fallback too.
2. **Score each seven-map group separately.** Compute `0.70 × mean + 0.30 × minimum` with the official aggregator for each controller. For every group subtract fallback Final from challenger Final. Report the mean paired difference, group wins/ties/losses and the worst difference. In a group of seven, a unique minimum carries 40% of the score while it stays the minimum.
3. **Use the team's promotion threshold.** Require a validation mean gain of at least 5 points per group. On the one blind comparison, require a positive mean gain and no decrease in the 10th percentile of individual scores, using the seventh-lowest of 70. Examine every lower fixed minimum and the worst paired losses. An unexplained material loss or incomplete evidence favors the fallback. Keep blind results out of tuning.
4. **Review headroom.** Team targets are under 5,000 ms total decision CPU and 200 ms wall time per tick. Official limits are 5,000 ms combined load, draft and initialization CPU, 30,000 ms total decision CPU and 2,000 ms tick wall time.
5. **Record one choice.** M1 appends both revisions, suite and group identities, validation and blind results, incident counts, timing peaks, decision and reason to [the log](DECISION_LOG.md). Share the selected commit with M2–M4. Allow only critical fixes before 22:00 and repeat all checks after any change.

## Verify the chosen artifact

Run from the integrated checkout containing the selected controller. The example uses the fallback. For a challenger, replace the revision argument with its commit. Keep a copy of the verified fallback before packaging another controller because the upload name is shared.

```bash
git rev-parse HEAD HEAD:scenarios HEAD:synthetic_scenarios
python3 .agents/skills/verify/release.py --revision 46cd17b
```

The [release check](../.agents/skills/verify/release.py) uses the existing team tools, a snapshot of the selected controller, a unique benchmark tag and a separate temporary sweep directory. It checks actual incident counts even if a benchmark exits successfully. Review the printed report paths and preserve the hash. A successful check establishes measured safety and file identity. M4's paired evaluation determines whether the challenger earns selection.

**If a check fails**, stop packaging that candidate. An existing file in `dist/` may be from an earlier run. To rebuild the fallback without overwriting active work, use a separate checkout of the integrated M1 branch containing this checklist and the verified fallback source. Run the same command there and compare the published hash.

## Controller upload

- [x] M2 supplied the passing check output, SHA-256 and exact team-code file. M3 confirmed the source revision. M4's four replay digests and all 167 common results match.
- [x] M1 froze the selected controller locally before **22:00**. Keep the single Python file separate from test data, reports and tools.
- [ ] M1 follows the organizer's portal instructions. Aim to complete upload by **22:50**, leaving ten minutes to recover.
- [ ] M2 checks the downloaded controller against the verified file when the portal supports download. M1 confirms the submission status and saves the timestamp and receipt privately before **23:00**.

This checklist covers the controller. The [official deliverables](../README.md#event-format-and-deliverables) govern the complete competition submission.
