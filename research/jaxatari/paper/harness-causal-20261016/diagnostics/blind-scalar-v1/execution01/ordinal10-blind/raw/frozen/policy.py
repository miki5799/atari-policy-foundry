"""Observation-only King Kong controller.

Plan a route through the visible ladders, retaining a movement state across
decisions. All measurements and adaptation use public object boxes.
"""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.tick = 0
        self.previous = None
        self.last_action = 0
        self.walk_step = 2.0
        self.foot_offset = 0.0
        self.offset_samples = []
        self.jump_range = 28.0
        self.jump_time = 10.0
        self.jump = None
        self.climb = None
        self.goal = None
        self.floor = None
        self.stuck = 0
        self.bombs = []
        self.layout = None
        self.rows = []
        self.ladders = []
        self.blocked = {}
        self.bonus = None
        self.missing = 0

    @staticmethod
    def _box(obj):
        return (float(obj.get("x", 0)), float(obj.get("y", 0)),
                float(obj.get("width", 0)), float(obj.get("height", 0)))

    def _geometry(self, platforms, ladders):
        signature = (tuple(sorted(self._box(p) for p in platforms)),
                     tuple(sorted(self._box(l) for l in ladders)))
        if signature == self.layout:
            return
        self.layout = signature
        rows = []
        for x, y, w, h in signature[0]:
            if w <= 0 or h <= 0:
                continue
            row = next((r for r in rows if abs(r[0] - y) <= 3), None)
            if row is None:
                row = [y, []]
                rows.append(row)
            row[0] = min(row[0], y)
            row[1].append((x, x + w))
        rows.sort(key=lambda r: r[0])
        for row in rows:
            merged = []
            for left, right in sorted(row[1]):
                if merged and left <= merged[-1][1] + 1:
                    merged[-1] = (merged[-1][0], max(right, merged[-1][1]))
                else:
                    merged.append((left, right))
            row[1] = merged
        self.rows = rows
        edges = []
        for x, y, w, h in signature[1]:
            if w <= 0 or h <= 0 or len(rows) < 2:
                continue
            pairs = []
            for upper in range(len(rows) - 1):
                for lower in range(upper + 1, len(rows)):
                    uy, ly = rows[upper][0], rows[lower][0]
                    if uy - 10 <= y + h / 2 <= ly + 10:
                        error = abs(uy - y) + abs(ly - y - h)
                        pairs.append((error, upper, lower))
            if not pairs:
                continue
            error, upper, lower = min(pairs)
            if error > max(26, h * 0.9):
                continue
            center = x + w / 2
            key = (round(center, 1), round(rows[upper][0], 1),
                   round(rows[lower][0], 1))
            if not any(e["key"] == key for e in edges):
                edges.append({"x": center, "upper": upper, "lower": lower,
                              "key": key, "width": w})
        self.ladders = edges
        self.goal = None
        self.climb = None
        self.floor = None

    def _nearest_floor(self, x, feet):
        if not self.rows:
            return None
        adjusted = feet - self.foot_offset
        return min(range(len(self.rows)), key=lambda i:
                   abs(self.rows[i][0] - adjusted) +
                   (0 if any(a - 4 <= x <= b + 4
                             for a, b in self.rows[i][1]) else 6))

    def _gaps(self, floor, start, end):
        if floor is None:
            return []
        segments = self.rows[floor][1]
        lo, hi = sorted((start, end))
        return [(segments[i][1], segments[i + 1][0])
                for i in range(len(segments) - 1)
                if segments[i][1] < hi and segments[i + 1][0] > lo]

    def _walk_cost(self, floor, start, end):
        cost = abs(end - start)
        for a, b in self._gaps(floor, start, end):
            cost += 12 + 2 * (b - a)
            if b - a > max(20, self.jump_range - 5):
                cost += 1000
        return cost

    def _route(self, floor, x, princess_x):
        memo = {}

        def best(level, position):
            key = (level, position)
            if key in memo:
                return memo[key]
            # Prefer the highest reachable floor, then the shortest route.
            result = (level, self._walk_cost(level, position, princess_x), None)
            for edge in self.ladders:
                if edge["lower"] != level:
                    continue
                if self.blocked.get(edge["key"], 0) > self.tick:
                    continue
                final_level, onward, _ = best(edge["upper"], edge["x"])
                distance = self._walk_cost(level, position, edge["x"])
                distance += 1.8 * (self.rows[level][0] -
                                   self.rows[edge["upper"]][0])
                candidate = (final_level, distance + onward, edge)
                if candidate[:2] < result[:2]:
                    result = candidate
            memo[key] = result
            return result

        return best(floor, x)[2]

    def _track_bombs(self, objects):
        current = []
        used = set()
        for obj in objects:
            x, y, w, h = self._box(obj)
            cx, cy = x + w / 2, y + h / 2
            category = obj.get("category")
            matches = []
            for i, old in enumerate(self.bombs):
                if i in used or old["category"] != category:
                    continue
                error = (cx - old["x"] - old["vx"]) ** 2
                error += 0.7 * (cy - old["y"] - old["vy"]) ** 2
                if abs(cx - old["x"]) <= 22 and abs(cy - old["y"]) <= 30:
                    matches.append((error, i, old))
            vx, vy, known = 0.0, 0.0, False
            if matches:
                _, i, old = min(matches, key=lambda item: item[0])
                used.add(i)
                vx, vy = cx - old["x"], cy - old["y"]
                known = True
            current.append({"x": cx, "y": cy, "w": w, "h": h,
                            "vx": vx, "vy": vy, "known": known,
                            "category": category})
        self.bombs = current

    def _danger(self, x, feet, width, direction):
        velocity = direction * self.walk_step
        for bomb in self.bombs:
            # Rolling bombs at foot level, plus bombs about to drop onto us.
            bottom = bomb["y"] + bomb["h"] / 2
            projected = bottom + max(0, bomb["vy"]) * 2
            if bottom > feet + 9 or projected < feet - 19:
                continue
            dx = bomb["x"] - x
            bv = bomb["vx"]
            if not bomb["known"]:
                bv = -2.0 if dx > 0 else 2.0
            relative = bv - velocity
            closing = -relative if dx > 0 else relative
            contact = max(3.0, (width + bomb["w"]) / 2 - 2)
            distance = abs(dx) - contact
            # Two to three decisions of warning let the jump gain height.
            if closing > 0.2 and distance <= max(5.0, closing * 2.6):
                if distance >= -contact - 2:
                    return True
            if abs(dx) <= contact + 3 and bomb["vy"] > 0.5:
                return True
        return False

    def _start_jump(self, x, feet, direction, gap=None):
        # FIRE inherits the preceding walking direction; it cannot be combined
        # with a direction through the public action interface.
        inherited = 1 if self.last_action == 3 else -1 if self.last_action == 4 else 0
        self.jump = {"x": x, "feet": feet, "min_feet": feet, "age": 0,
                     "airborne": False, "direction": inherited,
                     "gap": gap, "requested": direction}
        return 1

    def _air_action(self, x, feet, dy):
        jump = self.jump
        jump["age"] += 1
        jump["min_feet"] = min(jump["min_feet"], feet)
        if feet < jump["feet"] - 2:
            jump["airborne"] = True
        floor = self._nearest_floor(x, feet)
        on_floor = (floor is not None and
                    abs(feet - self.foot_offset - self.rows[floor][0]) <= 4 and
                    any(a - 1 <= x <= b + 1 for a, b in self.rows[floor][1]))
        landed = (jump["airborne"] and jump["age"] >= 3 and
                  on_floor and dy >= -0.3)
        failed = not jump["airborne"] and jump["age"] >= 4
        if landed or failed or jump["age"] > 35:
            if landed and abs(feet - jump["feet"]) < 9:
                travel = abs(x - jump["x"])
                if jump["direction"] and travel > 8:
                    self.jump_range = 0.6 * self.jump_range + 0.4 * travel
                    self.jump_time = 0.6 * self.jump_time + 0.4 * jump["age"]
            self.jump = None
            self.floor = floor
            self.goal = None
            return None
        direction = jump["direction"]
        if x < 6 and direction < 0 or x > 154 and direction > 0:
            return 0
        return 3 if direction > 0 else 4 if direction < 0 else 0

    def _climb_action(self, x, feet, dy):
        climb = self.climb
        edge = climb["edge"]
        climb["age"] += 1
        if dy < -0.3:
            climb["moving"] = True
            climb["idle"] = 0
        else:
            climb["idle"] += 1
        target_y = self.rows[edge["upper"]][0] + self.foot_offset
        if climb["moving"] and feet <= target_y + 4:
            if climb["idle"] >= 1 or feet < target_y - 5:
                self.floor = self._nearest_floor(x, feet)
                self.goal = None
                self.climb = None
                return None
        if climb["moving"] and climb["idle"] < 5 and climb["age"] < 100:
            return 2
        if climb["moving"] and abs(feet - target_y) > 8:
            # A teleport or interrupted climb needs a fresh route.
            if climb["idle"] >= 8 or climb["age"] >= 100:
                self.climb = None
                self.goal = None
                self.floor = self._nearest_floor(x, feet)
                return None
            return 2
        offsets = (0, -2, 2, -4, 4, -6, 6, 0)
        if climb["idle"] >= 4:
            climb["attempt"] += 1
            climb["idle"] = 0
            self.stuck = 0
        if climb["attempt"] >= len(offsets):
            self.blocked[edge["key"]] = self.tick + 120
            self.goal = None
            self.climb = None
            return None
        target = edge["x"] + offsets[climb["attempt"]]
        error = target - x
        tolerance = max(1.0, self.walk_step * 0.52)
        if abs(error) > tolerance:
            if self.stuck >= 3:
                # The visible ladder center can lie beyond a sprite's travel
                # limit. Try UP at the reachable position before scanning.
                return 2
            # Alignment actions should not consume the four UP trials.
            climb["idle"] = 0
            return 3 if error > 0 else 4
        return 2

    def _choose(self, observation):
        objects = observation.get("objects", [])
        groups = {}
        for obj in objects:
            groups.setdefault(obj.get("category"), []).append(obj)
        self._geometry(groups.get("Platform", []), groups.get("Ladder", []))
        bombs = groups.get("Bomb", []) + groups.get("MagicBomb", [])
        self._track_bombs(bombs)
        if groups.get("BonusPoints"):
            bonus = groups["BonusPoints"][0].get("value")
            if isinstance(bonus, (int, float)):
                if self.bonus is not None and bonus > self.bonus + 100:
                    self.climb = self.jump = self.goal = None
                    self.floor = None
                    self.blocked.clear()
                self.bonus = bonus
        if not groups.get("Player"):
            self.missing += 1
            self.previous = None
            self.climb = self.jump = self.goal = None
            self.floor = None
            return 0
        self.missing = 0
        px, py, pw, ph = self._box(groups["Player"][0])
        x, feet = px + pw / 2, py + ph
        dx = dy = 0.0
        if self.previous is not None:
            dx = x - self.previous[0]
            dy = feet - self.previous[1]
            if abs(dx) > 45 or abs(dy) > 38:
                self.climb = self.jump = self.goal = None
                self.floor = None
                self.stuck = 0
            elif self.last_action in (2, 3, 4) and abs(dx) + abs(dy) < 0.5:
                self.stuck += 1
            else:
                self.stuck = 0
            if (self.last_action in (3, 4) and not self.jump and
                    not self.climb and abs(dy) < 0.5 and 0.3 < abs(dx) < 9):
                self.walk_step = 0.8 * self.walk_step + 0.2 * abs(dx)
        self.previous = (x, feet)
        if not self.rows:
            return 2
        if self.jump is not None:
            action = self._air_action(x, feet, dy)
            if action is not None:
                return action
        if self.climb is not None:
            action = self._climb_action(x, feet, dy)
            if action is not None:
                return action
        nearest = self._nearest_floor(x, feet)
        if (self.floor is None or
                abs(feet - self.foot_offset - self.rows[self.floor][0]) > 12):
            if self.floor != nearest:
                self.goal = None
            self.floor = nearest
        floor = self.floor
        row_y = self.rows[floor][0]
        if abs(dy) < 0.5 and abs(feet - row_y) <= 9:
            if any(a + 1 <= x <= b - 1 for a, b in self.rows[floor][1]):
                self.offset_samples.append(feet - row_y)
                self.offset_samples = self.offset_samples[-15:]
                self.foot_offset = sorted(self.offset_samples)[len(self.offset_samples) // 2]
        princess_x = 80.0
        if groups.get("Princess"):
            qx, qy, qw, qh = self._box(groups["Princess"][0])
            princess_x = qx + qw / 2
        if self.goal is None or self.goal["lower"] != floor:
            self.goal = self._route(floor, x, princess_x)
        goal = self.goal
        target = goal["x"] if goal else princess_x
        error = target - x
        tolerance = max(1.2, self.walk_step * 0.6)
        direction = 1 if error > tolerance else -1 if error < -tolerance else 0
        upward = any(e["lower"] == floor for e in self.ladders)
        top = min((e["upper"] for e in self.ladders), default=0)
        can_jump = floor > top
        if can_jump and self._danger(x, feet, pw, direction):
            return self._start_jump(x, feet, direction)
        if goal and (direction == 0 or self.stuck >= 4 and abs(error) <= 10):
            self.climb = {"edge": goal, "moving": False, "age": 0,
                          "idle": 0, "attempt": 0}
            return 2
        if direction and can_jump:
            gaps = self._gaps(floor, x, target)
            if direction < 0:
                gaps.reverse()
            if gaps:
                a, b = gaps[0]
                edge = a if direction > 0 else b
                distance = (edge - x) * direction
                lead = max(4.0, min(7.0, self.walk_step * 2.5))
                lead = min(lead, max(2.5, self.jump_range - (b - a) - 3))
                if distance <= lead:
                    if self.last_action == (3 if direction > 0 else 4):
                        return self._start_jump(x, feet, direction, (a, b))
                    if distance <= 1:
                        return self._start_jump(x, feet, direction, (a, b))
        if direction:
            if self.stuck >= 7 and can_jump:
                self.stuck = 0
                return self._start_jump(x, feet, direction)
            return 3 if direction > 0 else 4
        # UP both completes the final ladder and is harmless during transitions.
        if upward or floor <= top:
            return 2
        if self.tick % 16 < 8:
            return 2
        return 3 if x < 80 else 4

    def act(self, observation):
        self.tick += 1
        action = self._choose(observation)
        self.last_action = int(action)
        return self.last_action
