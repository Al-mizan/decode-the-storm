# Decode the Storm | Recording pack

**DD-2026-E1056459 · Engine 2.1.0 · Champion `46cd17b` · 4:00**

Open the [silent 4:00 visual track](../runs/recording/visuals_only.mp4) as one OBS media source. Record a teammate speaking English over it. **Only upload the finished video with your narration.** Keep this script on a second screen or phone.

### Revised plan · Dhaka time

| Time | Owner and action |
|---|---|
| By 21:25 | Captain confirms the controller against the [release log](../runs/recording/part1.log). Keep both blind sets sealed. |
| 21:25–22:00 | Narrator rehearses with the visual track and records a first take. M2 rechecks the package before the 22:00 code freeze. |
| 22:00–22:40 | Listen to the whole take, retake if needed, export and check the finished file. |
| 22:40–22:50 | Captain uploads both files and saves proof. Keep the last ten minutes for recovery. |

## Timed narration

**509 spoken words.** Read only the quoted lines. Aim for about 127 words per minute including brief pauses. Start each section at its timestamp. The labels, IDs and exact figures on screen let you keep your eyes on the action. Say “C three” and “D one” as written.

### 0:00–1:00 · Strategy and trade-offs · 35%

**0:00** [Fleet table]

> We start by asking how many hubs our fleet needs to cover.
> We try several mixes of Scouts, Runners and Heavies that fit our budget.
> Charging pad counts guide placement. We favor hubs near recon zones for Scouts.

**0:18** [Point to the two routes]

> At each dock, we compare single orders with pairs that fit one drone.
> We weigh each trip’s reward against travel and charging time.
> Perishable goods lose freshness on a detour. Urgent and critical orders can miss their early bonus.

**0:38** [Follow the return path]

> Imagine a high-paying delivery with a storm on the way home.
> Each tick, we simulate wind, storms and no-fly zones along the route.
> We estimate battery use through landing and keep a little extra in reserve.
> If the drone can’t afford the return, we skip that trip.

### 1:00–2:30 · Frontier Relay · 30%

**1:00** [Clip 0:00 · Compare A and B · Pause after the introduction]

> Here’s Frontier Relay. The starter is on the left, and our controller is on the right.

**1:09** [Clip 0:09 · Tick 41 · D08_S · `scan R1` · starter D01_R scanned at 40]

> At tick forty-one, our Scout reveals eight hidden orders. The starter scanned one tick earlier.

**1:16** [Clip 0:16 · Tick 45 · D08_S · `pair CRITICAL` · HO004 and HO007]

> Watch what happens next at hub H three.
> Our Scout takes two critical parcels on one flight and heads toward the right edge.

**1:27** [Clip 0:27 · Tick 51 · D06_R · `pair CRITICAL` · HO001 and HO003]

> At tick fifty-one, our Scout’s still flying. The Runner picks up another pair of critical orders.

**1:35** [Clip 0:35 · Scout deliveries]

> The Scout makes its drops at ticks fifty-three and fifty-six.
> The starter uses two drones and delivers each parcel nine ticks later.
> Both still arrive on time.

**1:48** [Clip 0:48 · Runner deliveries]

> Now follow our Runner on the right. Its deadlines are sixty-six and seventy.
> It delivers at sixty-four and sixty-seven, beating both deadlines.

**1:58** [Clip 0:58 · Starter deliveries]

> The starter delivers the same orders at seventy and seventy-nine.
> Both are late, so they earn half value and no on-time credit.

**2:08** [Clip 1:08 · Replay accelerates]

> As the replay speeds up, watch how many drones are still flying on each side.
> The starter finishes with fifteen deliveries and ten crashes.
> We finish with seventy-one deliveries, sixty-four on time, and no crashes.

**2:24** [Clip 1:24 · Final frame]

> That’s a hundred point two two versus five hundred ninety-nine point three three.

### 2:30–3:30 · Generalization and edge cases · 20%

**2:30** [Matched chart · blue starter, green Champion]

> We scored higher than the starter in all three groups across seventeen matched maps.
> Our original test covered seven controllers on a hundred thirty-seven maps.
> Across nine hundred fifty-nine runs, we saw no crashes, no-fly zone violations, invalid actions or errors.

**2:49** [Heavy cases · left 1210019 · O086 scripted probe, right 1210049 · no-fly zone]

> Our relocation rule kept the Heavy waiting at tick eight.
> A scripted flight delivered order eighty-six at thirty and returned by thirty-seven.
> On the right, an active no-fly zone put the deadline out of reach.

**3:05** [Results table · keep `46cd17b`]

> We kept the original controller.
> C three gained one point six two five per validation round, below our five-point target.
> It lost twenty-four point seven on one combined-hazard map.
> D one improved public scores but lowered the synthetic minimum.
> D two’s relays scored worse. D three lost over a hundred points after dropping the only Heavy.

### 3:30–4:00 · Limitations and team workflow · 15%

**3:30** [Recap · charging and planning]

> Charging times and pad waits are estimates.
> We haven’t seen the private maps.
> We replan each tick. We don’t optimize all two hundred forty ticks or plan relays.

**3:43** [Recap · team review]

> AI coding agents helped us build the test harness, comparison scripts, replay tools and debugging checks.
> Our team reviewed the trade-offs and rejected changes that missed our target.
> I’m recording this explanation in my own voice.

## OBS setup and screen layout

1. Use a quiet room. Set both OBS canvas and output to **1920 × 1080 at 30 fps**. Add the [visual track](../runs/recording/visuals_only.mp4) as a local Media Source. Fit it to the canvas. Turn looping off and enable restart when the source becomes active.
2. Select the teammate’s microphone. Mute desktop audio. Record a **10-second mic check** with the replay on screen. Listen in headphones for echo, clipping, fan noise and clear numbers. Use only the teammate’s live voice.
3. Set a hotkey to restart the Media Source. Start OBS recording, restart the track at zero, then begin speaking. Trim any lead-in or trailing black frames. Save the take as `raw_recording.mp4` in the project root. If you recorded MKV, use OBS **File → Remux Recordings** first.
4. Rehearse the handoffs at 1:00, 2:30 and 3:30. The track switches scenes automatically. Keep the replay at normal playback speed. It already contains pauses and faster sections.

| Video time | Full-screen picture | Narrator’s focus |
|---|---|---|
| 0:00–0:18 | Fleet table | Affordable mixes, hub count, pads and Scout placement |
| 0:18–0:38 | Single and paired routes | Reward, deadlines, freshness and trip time |
| 0:38–1:00 | Outbound and return diagram | Weather, restricted airspace and reserve |
| 1:00–2:30 | Full-screen [Frontier Relay](../runs/sprint/frontier.mp4) with two corrected captions in the visual track | Starter A left, Champion B right. Keep the lower labels visible. |
| 2:30–2:49 | [17-map comparison](../runs/sprint/comparison_chart.png) | Blue Baseline is the starter. Green Fallback is the Champion. Gold diamonds mark minima. |
| 2:49–3:05 | Side-by-side Heavy cases | 1210019 shows a scripted alternative. On 1210049, a later departure was blocked. |
| 3:05–3:30 | Results table | Compare the validation gain with the five-point target. |
| 3:30–4:00 | Three-bullet recap | Charging estimates, planning limits and team review with AI assistance |

### Figures for the operator

The [original clip](../runs/sprint/frontier.mp4) is unchanged. Its captions at **0:58–1:08** use B’s deadlines for A. The [starter replay](../runs/sprint/base_pub04.json) has deadlines 65 and 69. Arrivals at 70 and 79 were **five and ten ticks late**. The [Champion replay](../runs/sprint/final_pub04.json) has deadlines 66 and 70. The visual track corrects those captions at video **1:58–2:08**. At 2:24, A ends at **100.22** and B at **599.33**. The totals reflect the entire game.

| Matched suite | Starter Final | Champion Final | Champion minimum |
|---|---:|---:|---:|
| Public · 4 | 151.51 | 641.76 | 599.33 |
| Synthetic · 10 | 92.64 | 569.69 | 478.49 |
| Adversarial · 3 | 56.75 | 536.46 | 521.90 |

The [sprint report](../runs/sprint/report.json) identifies the starter by hash. Its totals in the [decision log](DECISION_LOG.md) agree with the saved starter benchmark and all 17 matched rows. The [sprint comparison](../runs/sprint/README.md) covers seven controllers on 137 inputs each, including one development diagnostic. The 959 evaluations exclude the starter and both blind sets. They give no guarantee on private maps.

| Test | Mean gain per validation round | Why we kept `46cd17b` |
|---|---:|---|
| C3 · Recon and detours | +1.625 | Below +5. Lost 24.70 on one combined-hazard validation map. |
| D1 · Charging | −1.854 | Public Final rose 4.33 while the synthetic minimum fell 20.40. |
| D2 · Planned relays | −0.133 | A faster handoff left another order unserved. The Champion does not plan relays. |
| D3 · Fleet mix | −11.569 | On one development freight map, the draft removed the only Heavy and the score fell 104.47. |

[Recording notes](FINAL_SPRINT_VIDEO_NOTES.md) and [controller source](../submissions/team_bot.py) support the strategy and Heavy examples. The 1210019 probe establishes feasibility for O086. It does not establish a higher overall score.

## Export and playback check

Run from the project root after recording. Preserve the original take. If an output already exists, keep the good copy and use a fresh working directory.

```bash
ffmpeg -i raw_recording.mp4 -vcodec libx264 -crf 23 -preset medium -acodec aac -b:a 128k -movflags +faststart DD-2026-E1056459_video.mp4
ffprobe -v error -show_entries format=duration,size -of default=noprint_wrappers=1 DD-2026-E1056459_video.mp4
```

Verify duration, stream formats, frame rate and complete decoding.

```bash
set -e
video=DD-2026-E1056459_video.mp4
ffprobe -v error -show_streams -show_format -of json "$video" | python3 -c '
import json, sys
from fractions import Fraction
p = json.load(sys.stdin)
t = float(p["format"]["duration"])
v = next(s for s in p["streams"] if s["codec_type"] == "video")
a = next(s for s in p["streams"] if s["codec_type"] == "audio")
if not (180 < t < 300):
    sys.exit("FAIL duration must be strictly between 180 and 300 seconds")
if (v["codec_name"], v["width"], v["height"], Fraction(v["avg_frame_rate"]), a["codec_name"]) != ("h264", 1920, 1080, 30, "aac"):
    sys.exit("FAIL check H.264, 1080p, 30 fps and AAC")
print("PASS", t, "seconds", p["format"]["size"], "bytes", "ideal length" if 225 <= t <= 255 else "outside ideal range")
'
ffmpeg -v error -xerror -i "$video" -map 0:v:0 -map 0:a:0 -f null -
```

Play the export from start to finish in headphones. Check that the voice is clear, both score panes are readable, the cue at 1:09 matches the scan and the last sentence is complete. Stream presence alone cannot verify audible narration.

## Final receipt · 22:40–22:50 Dhaka

- [ ] Confirm the portal team code **DD-2026-E1056459** and the 22:00 code freeze.
- [ ] Upload [DD-2026-E1056459.py](../dist/DD-2026-E1056459.py) only as the controller. Verified **29,074 bytes**, SHA-256 `33c10d8f5376b6df26fcbc02e4e560cf736b046df2191347b774fe8886ee91cb`.
- [ ] Upload **DD-2026-E1056459_video.mp4** with the teammate’s own English narration. Log duration, file size and upload time.
- [ ] Re-download the video and check playback and audio. Compare the downloaded controller with the verified file if the portal permits.
- [ ] Confirm both submissions show as received. Save a timestamped portal screenshot privately before **23:00**.
