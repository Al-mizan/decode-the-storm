"""Online delivery scheduler. Compare trips in reward per flight + charging tick."""

from math import asin, atan2, ceil, cos, hypot, sin, sqrt

from skyfleet.helpers import (
    CHARGE_RATE_PER_TICK, DELIVERY_RADIUS, DIST_DRAIN_COEFF, DRONE_SPECS,
    HOVER_DRAIN, HUB_DOCK_RADIUS, STORM_BATTERY_MULT, STORM_SPEED_MULT,
    STORM_WIND_COUPLING, WEIGHT_DRAIN_COEFF, WIND_DRIFT_FACTOR,
    segment_intersects_circle,
)

PRIORITY = {"CRITICAL": 4, "URGENT": 2, "STANDARD": 1}
# Observations are rounded to 0.001, storm radii to 0.01.
DOCK = HUB_DOCK_RADIUS - 0.02
DROP = DELIVERY_RADIUS - 0.02
HORIZON = 72


def dist(a, b):
    return hypot(a["x"] - b["x"], a["y"] - b["y"])


def reward(order, tick, pickup):
    """In weighted reward units, with the 700 on-time points normalized to 1."""
    value = order["base_reward"] * PRIORITY.get(order["priority"], 1)
    if order["perishable"]:
        first = order["first_loaded_tick"]
        age = tick - (pickup if first is None else first)
        value *= max(0.35, 1 - age * order["decay_rate"])
    slack = order["deadline_tick"] - tick
    if slack < 0:
        return value * (225 / 700)
    if order["priority"] != "STANDARD":
        value *= 1 + (60 / 700) * slack / max(1, order["deadline_tick"] - order["spawn_tick"])
    return value


def inside(x, y, circles):
    for cx, cy, radius in circles:
        if (cx - x) ** 2 + (cy - y) ** 2 <= radius * radius:
            return True
    return False


def collision(x, y, nx, ny, circles):
    for circle in circles:
        cx, cy, r = circle
        if (min(x, nx) - r <= cx <= max(x, nx) + r
                and min(y, ny) - r <= cy <= max(y, ny) + r
                and segment_intersects_circle(x, y, nx, ny, cx, cy, r)):
            return circle
    return None


def reflect(x, v, size):
    if x < 0:
        return -x, abs(v)
    if x > size:
        return 2 * size - x, -abs(v)
    return x, v


class Airspace:
    """Relative tick forecasts shared by all drones and all trial itineraries."""

    def __init__(self, state, warnings):
        now = state["tick"]
        self.size = state["map_size"]
        self.left = state["max_ticks"] - now
        self.wind = []
        self.storms = [[] for _ in range(HORIZON + 1)]
        self.zones = [[] for _ in range(HORIZON + 1)]
        changes = {w["tick"]: w for w in state["wind_forecast"]}
        wind = state["wind"]
        for t in range(HORIZON + 1):
            wind = changes.get(now + t, wind)
            self.wind.append((wind["vx"] * WIND_DRIFT_FACTOR, wind["vy"] * WIND_DRIFT_FACTOR))
        for z in state["no_fly_zones"]:
            # Clear the zone before activation, including stationary delivery ticks.
            start = max(0, z["start_tick"] - now - 2)
            end = min(HORIZON, z["end_tick"] - now)
            for t in range(start, end + 1):
                self.zones[t].append((z["x"], z["y"], z["radius"] + 0.1))
        for s in state["storms"]:
            x, y, vx, vy = s["x"], s["y"], s["vx"], s["vy"]
            if s["surge_status"] == "WARNING":
                warnings.setdefault(s["id"], now + 10)
            elif s["surge_status"] == "CALM":
                warnings.pop(s["id"], None)
            start = warnings.get(s["id"], now - 5)
            for t in range(HORIZON + 1):
                if t:
                    wx, wy = self.wind[t]
                    coupling = STORM_WIND_COUPLING / WIND_DRIFT_FACTOR
                    x, vx = reflect(x + vx + coupling * wx, vx, self.size)
                    y, vy = reflect(y + vy + coupling * wy, vy, self.size)
                # Surge end isn't observable. Hold the peak until updated.
                ramp = min(1, max(0, (now + t - start) / 5))
                radius = s["base_radius"] + ramp * (s["target_radius"] - s["base_radius"])
                self.storms[t].append((x, y, (radius if t else s["radius"]) + 0.02))

    def trace(self, spec, x, y, t, goal, radius, weight, limit, obstacle=None, side=0):
        """Fly directly or follow one tangent around the blocking circle.

        Return (finish time, energy, x, y, first command) and the first hazard.
        Every step includes wind, map clipping and exact segment intersection.
        """
        tx, ty = goal["x"], goal["y"]
        speed = spec["max_speed"]
        base = spec["base_drain"] + WEIGHT_DRAIN_COEFF * weight
        first = hazard = None
        energy = 0
        while hypot(tx - x, ty - y) > radius:
            if t >= limit or t >= HORIZON:
                return None, hazard
            storms = self.storms[t]
            wx, wy = self.wind[t]
            v = speed * STORM_SPEED_MULT if inside(x, y, storms) else speed
            # Aim for the near edge of the arrival disk from the wind-shifted start.
            dx, dy = tx - x - wx, ty - y - wy
            distance = hypot(dx, dy)
            scale = min(v, max(0, distance - radius + 0.05)) / max(1e-9, distance)
            ax, ay = dx * scale, dy * scale
            if obstacle:
                cx, cy, r = obstacle
                if segment_intersects_circle(x, y, tx, ty, cx, cy, r + 1):
                    d = hypot(cx - x, cy - y)
                    angle = atan2(cy - y, cx - x) + side * asin(min(1, (r + 3) / max(0.01, d)))
                    ux, uy = cos(angle), sin(angle)
                    along = ux * wx + uy * wy
                    step = along + sqrt(max(0, v * v - (wx * uy - wy * ux) ** 2))
                    ax, ay = ux * step - wx, uy * step - wy
                else:
                    obstacle = None
            mx = max(0, min(self.size, x + ax))
            my = max(0, min(self.size, y + ay))
            nx = max(0, min(self.size, mx + wx))
            ny = max(0, min(self.size, my + wy))
            blocked = collision(x, y, nx, ny, self.zones[t])
            if blocked:
                return None, blocked
            storm = collision(x, y, nx, ny, storms)
            drain = base + DIST_DRAIN_COEFF * hypot(nx - x, ny - y)
            if storm:
                drain *= STORM_BATTERY_MULT
                if not hazard:
                    hazard = storm
            energy += drain
            if first is None:
                first = (mx, my, drain)
            x, y = nx, ny
            t += 1
        return (t, energy, x, y, first), hazard

    def flight(self, spec, x, y, t, goal, radius, weight, limit=HORIZON):
        args = spec, x, y, t, goal, radius, weight, limit
        best, hazard = self.trace(*args)
        if hazard:
            cx, cy, r = hazard
            if hypot(goal["x"] - cx, goal["y"] - cy) > r + 2 and hypot(x - cx, y - cy) > r:
                for side in (-1, 1):
                    alt, _ = self.trace(*args, hazard, side)
                    if alt and (not best or alt[0] + alt[1] / 6 < best[0] + best[1] / 6):
                        best = alt
        return best


class SkyFleetController:
    def __init__(self, config):
        self.warnings = {}
        self.destinations = {}
        self.scans = {}

    def select_fleet(self, config):
        hubs = config["hubs"]
        budget = config["fleet_budget"]
        limit = config["max_fleet_size"]
        # Enumerate the tiny integer knapsack. Value the first few specialists
        # highly, then favor the faster aircraft for throughput.
        best = 0
        fleet = []
        for heavy in range(min(limit, budget // 150) + 1):
            for runner in range(min(limit - heavy, (budget - heavy * 150) // 110) + 1):
                scout = min(limit - heavy - runner, (budget - heavy * 150 - runner * 110) // 80)
                merit = (0.85 * heavy + 1.1 * runner + 0.74 * scout
                         + 0.73 * min(heavy, 2) + 0.22 * min(runner, len(hubs))
                         + 0.23 * min(scout, len(hubs)))
                if merit > best:
                    best = merit
                    fleet = ["HEAVY"] * heavy + ["RUNNER"] * runner + ["SCOUT"] * scout
        draft = []
        counts = {h["id"]: 0 for h in hubs}
        zones = config["initial_recon_zones"]
        for kind in fleet:
            def placement(h):
                same = sum(d["drone_class"] == kind and d["home_hub"] == h["id"] for d in draft)
                recon = min((dist(h, z) for z in zones), default=0) if kind == "SCOUT" else 0
                return 2 * same + counts[h["id"]] / (1 + 0.15 * h["charge_pads"]) + recon / 1500
            hub = min(hubs, key=placement)
            counts[hub["id"]] += 1
            draft.append({"drone_class": kind, "home_hub": hub["id"]})
        return draft or None

    def dock(self, x, y):
        for h in self.hubs:
            if hypot(h["x"] - x, h["y"] - y) <= DOCK:
                return h
        return None

    def return_leg(self, spec, x, y, t, battery, weight=0, preferred=None):
        """Pick a landing, allowing unpowered docks as safe refuges."""
        best = None
        cost = 1e9
        for hub in sorted(self.hubs, key=lambda h: hypot(h["x"] - x, h["y"] - y)):
            hid = hub["id"]
            length = max(0, hypot(hub["x"] - x, hub["y"] - y) - DOCK)
            eta = length / spec["max_speed"]
            if eta * 0.85 > cost + 4 or length * DIST_DRAIN_COEFF > battery:
                continue
            leg = self.air.flight(spec, x, y, t, hub, DOCK, weight)
            if not leg or leg[1] + 0.1 > battery:
                continue
            end, energy, _, _, _ = leg
            wait = 0
            if hub["blackout_in"] is not None and hub["blackout_in"] <= end + 2:
                wait = max(0, hub["blackout_end"] - self.tick - end + 1)
            pads = max(1, hub["charge_pads"])
            queue = max(0, self.busy[hid] + hub["occupied_pads"] - pads) / pads
            penalty = min(12, wait) + 2 * queue
            if preferred == hid:
                penalty -= 5
            price = end - t + energy / 7 + penalty
            if price < cost:
                best = (leg, hid, penalty)
                cost = price
        return best

    def tour(self, d, route, pickup):
        """Simulate the entire loaded trip and reserve energy through landing."""
        spec = DRONE_SPECS[d["drone_class"]]
        t = int(pickup)
        x, y = d["x"], d["y"]
        weight = sum(o["weight"] for o in route)
        energy = value = 0
        command = None
        for order in route:
            limit = min(self.air.left - 1, order["expire_tick"] - self.tick, HORIZON - 1)
            leg = self.air.flight(spec, x, y, t, order, DROP, weight, limit)
            if not leg or leg[0] > limit:
                return None
            t, drain, x, y, move = leg
            if inside(x, y, self.air.zones[t]):
                return None
            if command is None:
                command = move
            energy += drain
            if not self.dock(x, y):
                energy += 0.3 * (STORM_BATTERY_MULT if inside(x, y, self.air.storms[t]) else 1)
            value += reward(order, self.tick + t, self.tick)
            weight -= order["weight"]
            t += 1
        capacity = d["max_battery"] if pickup else d["battery"]
        if energy >= capacity:
            return None
        # Near the end, hovering until the last frame can be cheaper than landing.
        hover = (self.air.left - t) * HOVER_DRAIN * STORM_BATTERY_MULT
        home = self.return_leg(spec, x, y, t, capacity - energy)
        if home:
            leg, hid, penalty = home
        if (not home or hover < leg[1]) and self.air.left - t <= 14 and not any(
                inside(x, y, zones) for zones in self.air.zones[t:]):
            energy += hover
            end, hid, penalty = t, None, 0
        elif home:
            energy += leg[1]
            end = leg[0]
        else:
            return None
        margin = 4 + 0.5 * max(0, end - 13) if pickup else 0.2
        if energy + margin > capacity:
            return None
        charge = energy / CHARGE_RATE_PER_TICK
        duration = min(self.air.left, end + charge + penalty)
        rating = value / (duration + 3) ** 0.9
        return rating, energy + margin, command, hid

    def local(self, d, hub):
        options = []
        for o in self.waiting[hub["id"]]:
            if o["id"] in self.claimed or o["weight"] > d["max_payload"]:
                continue
            travel = max(0, dist(d, o) - DROP) / d["max_speed"]
            if travel + 1 > min(o["expire_tick"] - self.tick, self.air.left - 1) * 1.4:
                continue
            rank = reward(o, self.tick + 1 + ceil(travel), self.tick) / (travel + 2) ** 0.8
            options.append((rank, o))
        options.sort(key=lambda p: -p[0])
        best = 0
        choice = None
        for _, o in options[:8]:
            plan = self.tour(d, [o], True)
            if not plan:
                continue
            rating, needed, _, hid = plan
            if needed > d["battery"]:
                if hub["power_status"] == "OUTAGE":
                    continue
                rating *= 0.9 ** ceil((needed - d["battery"]) / CHARGE_RATE_PER_TICK)
            if rating > best:
                choice = ([o], needed, hid)
                best = rating
        return choice

    def move(self, d, cmd, label):
        x, y, drain = cmd
        if d["battery"] < drain + 0.02:
            return {"type": "IDLE", "debug_label": "low battery"}
        return {"type": "MOVE", "x": x, "y": y, "debug_label": label}

    def land(self, d, preferred=None):
        spec = DRONE_SPECS[d["drone_class"]]
        home = self.return_leg(spec, d["x"], d["y"], 0, d["battery"], d["payload_weight"], preferred)
        if home:
            leg, hid, _ = home
            if leg[4] and (leg[0] < self.air.left or d["cargo"] or self.air.left > 14
                           or any(inside(d["x"], d["y"], z) for z in self.air.zones)):
                self.busy[hid] += 1
                return self.move(d, leg[4], "dock " + hid)
        return {"type": "IDLE", "debug_label": "hold"}

    def carry(self, d, hub):
        cargo = [self.orders[oid] for oid in d["cargo"]]
        target = cargo[0]
        if dist(d, target) <= DROP:
            drain = 0 if hub else 0.3 * (STORM_BATTERY_MULT if inside(
                d["x"], d["y"], self.air.storms[0]) else 1)
            if d["battery"] > drain + 0.02 and not inside(d["x"], d["y"], self.air.zones[0]):
                return {"type": "DELIVER", "order_id": target["id"], "debug_label": "deliver"}
        plan = self.tour(d, cargo, False)
        if plan and plan[2]:
            return self.move(d, plan[2], "drop " + target["id"])
        if hub:
            return {"type": "UNLOAD", "hub_id": hub["id"], "order_ids": d["cargo"], "debug_label": "recover"}
        return self.land(d)

    def decide(self, state):
        self.tick = state["tick"]
        self.air = Airspace(state, self.warnings)
        self.hubs = state["hubs"]
        self.busy = {h["id"]: 0 for h in self.hubs}
        self.claimed = set()
        self.waiting = {h["id"]: [] for h in self.hubs}
        self.orders = {o["id"]: o for o in state["orders"]}
        for o in state["orders"]:
            if o["status"] == "AVAILABLE":
                self.waiting[o["hub_id"]].append(o)
        actions = {}
        free = []
        for d in state["drones"]:
            if d["crashed"]:
                continue
            hub = self.dock(d["x"], d["y"])
            if d["cargo"]:
                actions[d["id"]] = self.carry(d, hub)
            else:
                free.append((d, hub))
        for d, hub in sorted(free, key=lambda p: (p[0]["max_payload"], -p[0]["battery"])):
            did = d["id"]
            if hub:
                self.destinations.pop(did, None)
                choice = self.local(d, hub)
                if choice and d["battery"] >= choice[1]:
                    route, _, hid = choice
                    ids = [o["id"] for o in route]
                    self.claimed.update(ids)
                    self.destinations[did] = hid
                    actions[did] = {"type": "LOAD", "hub_id": hub["id"], "order_ids": ids,
                                    "debug_label": "load " + route[0]["priority"]}
                elif hub["power_status"] != "OUTAGE" and d["battery"] < d["max_battery"]:
                    actions[did] = {"type": "CHARGE", "hub_id": hub["id"], "debug_label": "recharge"}
                else:
                    actions[did] = {"type": "IDLE", "debug_label": "standby"}
            else:
                actions[did] = self.land(d, self.destinations.get(did))
        return [dict(action, drone_id=did) for did, action in actions.items()]
