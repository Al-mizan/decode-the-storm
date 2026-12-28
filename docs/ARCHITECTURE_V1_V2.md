# SkyFleet controller design

This describes [`submissions/team_bot.py`](../submissions/team_bot.py) at `46cd17b`. The [original whiteboard proposal](https://github.com/Al-mizan/decode-the-storm-JU_Token_Sesh/blob/8a2c2b3a62442b2ed6740ace978f868290ceca92/docs/ARCHITECTURE_V1_V2.md) included planned transfers and multi-stop extensions. The [decision log](DECISION_LOG.md) records which ideas survived testing.

## Decision order

| Stage | What the controller does | Trade-off |
|---|---|---|
| Draft once | Enumerate affordable heavy and runner counts, fill remaining slots with scouts and score the mix. Place each class across hubs using existing coverage, pad count and scout distance to initial recon. | Preserves specialist capacity under tight budgets. The draft cannot see future demand. |
| Observe | Rebuild wind, storm and no-fly predictions from the current state. Count each newly visible order once at its origin. Estimate class coverage from projected landing hubs. | Replanning corrects stale forecasts. Predicted landings can change. |
| Handle loaded drones | Deliver the first order when in range and safe for the action. Otherwise simulate the remaining stops and landing. If blocked, unload at a dock or seek a landing. | Recovery can release orders for reassignment. The perishable clock keeps running. |
| Scan | Allow passing aircraft to reveal orders. If time permits, send at most one free volunteer per zone to sensor range and budget a return. | A scan consumes time that might serve a visible order. Any eligible drone can scan. |
| Dispatch | Process empty aircraft by increasing payload capacity, breaking ties by higher battery. At a hub, claim a feasible local trip, reposition toward unmet demand, charge or wait. In flight, continue toward a landing. | Small drones get first choice to preserve scarce heavy capacity. Local choices can block a better fleet-wide assignment. |

Only the next command is issued. The controller returns a plain list. The [engine](../skyfleet/engine.py) validates the tick's actions against the visible orders, then executes by **fleet draft order**. It resolves charging requests after movement and other actions, records the frame, advances the environment and activates arrivals and expiries. The controller's internal dispatch order affects claims, while the engine's order determines execution.

A scanned order becomes available with deadlines relative to the scan. It enters the next observation. A previously visible loaded order can be unloaded and picked up by a later drone in the same tick if both actions are valid. This controller uses `UNLOAD` for recovery and has no planned handoff stage.

## Ranking trips

`candidates` takes ten promising local orders and proposes at most six singles and six ordered pairs. `promising` uses an optimistic tailwind and ignores storms to discard some infeasible or low-value routes cheaply. `tour` evaluates survivors through the delivery ticks and landing.

For each order, start with `base_reward × priority`, using 4 / 2 / 1 for critical, urgent and standard. Apply remaining freshness from the first pickup, floored at 0.35. The [scorer](../skyfleet/scoring.py) awards full delivery value and SLA credit on time. Grace-period delivery earns half delivery value and zero SLA credit.

- An on-time order has a base coefficient of `450 + 250 = 700`. Eligible early orders add up to `60 × remaining deadline fraction`.
- A late order has a coefficient of `450 × 0.5 = 225`. The controller therefore weights it by `225 / 700`. Expired orders cannot be delivered.
- The trip rating is `sum(normalized rewards) / (duration + 3)^0.8`. Duration includes predicted flight, delivery, replenishment and hub penalties, capped by remaining time. Charging before departure incurs a further discount.
- With more than 38 ticks left, a minimum reward rate preserves capacity for future arrivals. Endgame dispatch relaxes that cutoff.

This rating approximates the delivery and timing terms. Energy influences feasibility, charge time and landing choice. Official efficiency also depends on total useful work per battery unit and coverage. Greedy trip ratings cannot optimize those global terms exactly.

## Flight and battery checks

- **Steering.** Aim near the arrival disk while accounting for `0.35 × wind` and map bounds. The engine scales speed at the start of a move and tests the entire resulting segment for hazard drain. Wind also moves storms by an additional `0.15 × wind` per tick.
- **Search.** Predict up to 72 ticks. Test direct flight, feasible turns on both sides of a blocking circle and the previous turn toward the same goal. Compare arrival time plus energy divided by six. Reject predicted no-fly crossings, including a two-tick buffer before activation. Storm crossings remain possible at increased drain. Beyond a known surge warning, hold the predicted peak until fresh observations arrive.
- **Energy.** The engine charges `base + 0.035 × actual distance + 0.12 × payload` for an ordinary move, multiplied by 2.4 on a storm intersection, plus 6 for an active no-fly intersection. The model budgets 0.3 for an airborne delivery before the storm multiplier. Departures normally reserve energy through landing plus `4 + 0.5 × max(0, end − 13)`, with `end` measured in ticks from now.
- **Landing.** Weigh time, energy, announced outages, pad pressure, duplicate class coverage and a low remaining reserve. A powerless hub can still provide a safe dock. Powered pads go to the lowest battery ratios first, then drone ID. The controller estimates this queue using previous occupancy and planned arrivals. It does not simulate every future request.
- **Exceptions.** With at most 14 ticks after the last stop, the controller may budget hovering through the end. If a landing route is blocked, `escape` tries 32 first-step headings. Its last resort may lack a complete path to a hub.

## Boundaries of the evidence

Multiple interacting hazards can defeat the short search. Unknown arrivals and blackout timing can make a locally good trip expensive. Zero incidents on the tested scenarios are a measured result. They give no guarantee on hidden maps. Use the [captain’s selection rules](CAPTAIN_HANDOFF.md#selection-at-2125) before replacing this revision.
