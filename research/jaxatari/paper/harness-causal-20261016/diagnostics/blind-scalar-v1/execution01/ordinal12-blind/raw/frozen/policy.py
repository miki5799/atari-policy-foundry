"""Observation-driven navigation for King Kong's platforms and ladders."""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.tick = 0
        self.previous_player = None
        self.previous_action = 0
        self.walk_speed = 2.0
        self.climb_speed = 2.0
        self.jump_duration = 8.0
        self.jump_ratio = 1.0
        self.jump_samples = 0
        self.calibration_attempted = False
        self.walk_streak = 0
        self.foot_offset = 0.0
        self.layout_key = None
        self.floors = []
        self.exits = []
        self.bombs = []
        self.goal_x = 80.0
        self.floor = None
        self.target = None
        self.climbing = False
        self.climb_stall = 0
        self.align_stage = 0
        self.align_stall = 0
        self.jump = None
        self.jump_cooldown = 0
        self.stop_then_jump = False

    @staticmethod
    def _center(obj):
        return (obj["x"] + obj["width"] * 0.5,
                obj["y"] + obj["height"] * 0.5)

    @staticmethod
    def _sign(value):
        return 1 if value > 0 else -1 if value < 0 else 0

    @staticmethod
    def _walk(direction):
        return 3 if direction > 0 else 4 if direction < 0 else 0

    def _clear_navigation(self):
        self.floor = None
        self.target = None
        self.climbing = False
        self.climb_stall = 0
        self.align_stage = 0
        self.align_stall = 0
        self.jump = None
        self.stop_then_jump = False

    def _layout(self, objects):
        platforms = [o for o in objects if o["category"] == "Platform"
                     and o["width"] > 2 and o["height"] > 0]
        ladders = [o for o in objects if o["category"] == "Ladder"
                   and o["width"] > 0 and o["height"] > 0]
        key = tuple(sorted((o["category"], o["x"], o["y"], o["width"], o["height"])
                           for o in platforms + ladders))
        if not key or key == self.layout_key:
            return
        self.layout_key = key
        groups = []
        for p in sorted(platforms, key=lambda o: o["y"]):
            if not groups or p["y"] - groups[-1][0] > 4:
                groups.append([p["y"], []])
            groups[-1][1].append((p["x"], p["x"] + p["width"]))
        floors = []
        for y, pieces in groups:
            intervals = []
            for left, right in sorted(pieces):
                if intervals and left <= intervals[-1][1] + 1:
                    intervals[-1] = (intervals[-1][0], max(right, intervals[-1][1]))
                else:
                    intervals.append((left, right))
            floors.append((float(y), intervals))
        self.floors = floors
        self.exits = [[] for _ in floors]
        if not floors:
            return

        # Merge collinear rung boxes, if a ladder is described in pieces.
        columns = []
        for ladder in sorted(ladders, key=lambda o: o["x"] + o["width"] * 0.5):
            x = ladder["x"] + ladder["width"] * 0.5
            if not columns or abs(x - columns[-1][0]) > 3:
                columns.append([x, []])
            columns[-1][1].append((ladder["y"], ladder["y"] + ladder["height"]))
        for x, rungs in columns:
            spans = []
            for top, bottom in sorted(rungs):
                if spans and top <= spans[-1][1] + 6:
                    spans[-1] = (spans[-1][0], max(bottom, spans[-1][1]))
                else:
                    spans.append((top, bottom))
            for top, bottom in spans:
                upper = min(range(len(floors)), key=lambda i: abs(floors[i][0] - top))
                lower = min(range(len(floors)), key=lambda i: abs(floors[i][0] - bottom))
                for i in range(upper + 1, lower + 1):
                    self.exits[i].append((x, i - 1, i))
        self._clear_navigation()

    def _nearest_floor(self, feet):
        if not self.floors:
            return None, 1000.0
        index = min(range(len(self.floors)),
                    key=lambda i: abs(feet - self.floors[i][0] - self.foot_offset))
        return index, abs(feet - self.floors[index][0] - self.foot_offset)

    def _gaps(self, floor):
        segments = self.floors[floor][1]
        return [(segments[i][1], segments[i + 1][0])
                for i in range(len(segments) - 1)
                if segments[i + 1][0] - segments[i][1] > 1]

    def _supported(self, floor, x, margin=0.0):
        return any(left + margin <= x <= right - margin
                   for left, right in self.floors[floor][1])

    def _crossing_cost(self, floor, start, end):
        low, high = sorted((start, end))
        result = 0.0
        jump_range = self._jump_range()
        for left, right in self._gaps(floor):
            if low < right and high > left:
                result += 4.0 + max(0.0, right - left + 3 - jump_range) * 8.0
        return result

    def _jump_range(self):
        return self.walk_speed * self.jump_duration * self.jump_ratio

    def _route(self, floor, x):
        memo = {}

        def cost(i, origin):
            key = (i, origin)
            if key in memo:
                return memo[key]
            choices = self.exits[i]
            if not choices:
                value = i * 2000.0 + abs(origin - self.goal_x) / self.walk_speed
            else:
                value = min(
                    abs(origin - lx) / self.walk_speed
                    + self._crossing_cost(i, origin, lx)
                    + (self.floors[i][0] - self.floors[up][0]) / self.climb_speed
                    + cost(up, lx)
                    for lx, up, _ in choices)
            memo[key] = value
            return value

        if not self.exits[floor]:
            return None
        return min(self.exits[floor], key=lambda e:
                   abs(x - e[0]) / self.walk_speed
                   + self._crossing_cost(floor, x, e[0])
                   + (self.floors[floor][0] - self.floors[e[1]][0]) / self.climb_speed
                   + cost(e[1], e[0]))

    def _track_bombs(self, objects):
        current = []
        for obj in objects:
            if obj["category"] in ("Bomb", "MagicBomb"):
                bx, by = self._center(obj)
                current.append({"x": bx, "y": by, "w": obj["width"],
                                "h": obj["height"], "kind": obj["category"],
                                "vx": 0.0, "vy": 0.0, "age": 1})
        pairs = []
        for i, bomb in enumerate(current):
            for j, old in enumerate(self.bombs):
                if bomb["kind"] != old["kind"]:
                    continue
                dx = bomb["x"] - old["x"] - old["vx"]
                dy = bomb["y"] - old["y"] - old["vy"]
                distance = dx * dx + dy * dy
                if distance <= 24 * 24:
                    pairs.append((distance, i, j))
        used_new, used_old = set(), set()
        for _, i, j in sorted(pairs):
            if i in used_new or j in used_old:
                continue
            bomb, old = current[i], self.bombs[j]
            dx, dy = bomb["x"] - old["x"], bomb["y"] - old["y"]
            weight = 1.0 if old["age"] < 3 else 0.7
            bomb["vx"] = weight * dx + (1.0 - weight) * old["vx"]
            bomb["vy"] = weight * dy + (1.0 - weight) * old["vy"]
            bomb["age"] = old["age"] + 1
            used_new.add(i)
            used_old.add(j)
        self.bombs = current

    def _collision_time(self, x, feet, width, height, vx=0.0, vy=0.0,
                        horizon=4.0):
        earliest = 1000.0
        for bomb in self.bombs:
            bvx, bvy = bomb["vx"], bomb["vy"]
            if bomb["age"] == 1 and abs(bomb["y"] - feet) < height + 6:
                bvx = self._sign(x - bomb["x"]) * 1.0
            radius = (width + bomb["w"]) * 0.5 + 1.5
            for half_step in range(int(horizon * 2) + 1):
                t = half_step * 0.5
                px, bottom = x + vx * t, feet + vy * t
                bx, by = bomb["x"] + bvx * t, bomb["y"] + bvy * t
                if (abs(bx - px) <= radius
                        and by + bomb["h"] * 0.5 >= bottom - height - 1
                        and by - bomb["h"] * 0.5 <= bottom + 2):
                    earliest = min(earliest, t)
                    break
        return earliest

    def _gap_ahead(self, floor, x, direction, destination):
        candidates = []
        for left, right in self._gaps(floor):
            near, far = (left, right) if direction > 0 else (right, left)
            if direction * (far - x) >= -1 and direction * (destination - near) > 0:
                candidates.append((direction * (near - x), near, far))
        return min(candidates) if candidates else None

    def _begin_jump(self, direction, floor, x, feet, dx):
        # FIRE inherits the preceding walk; the 18-action fire diagonals do
        # not provide simultaneous horizontal input in this game.
        actual = 1 if self.previous_action == 3 else -1 if self.previous_action == 4 else 0
        if actual == 0 and abs(dx) > 0.5 and self.previous_action == 1:
            actual = self._sign(dx)
        self.jump = {"start": self.tick, "floor": floor, "x": x,
                     "feet": feet, "direction": actual, "air": False,
                     "min_feet": feet}
        self.stop_then_jump = False
        return 1

    def _continue_jump(self, x, feet, dy, nearest, distance):
        jump = self.jump
        age = self.tick - jump["start"]
        jump["min_feet"] = min(jump["min_feet"], feet)
        if feet < jump["feet"] - 2 or dy < -1:
            jump["air"] = True
        landed = (jump["air"] and age >= 3 and distance <= 3
                  and dy >= 0 and self._supported(nearest, x)
                  and feet >= self.floors[nearest][0] + self.foot_offset - 2)
        if landed or age > 40 or (age >= 4 and not jump["air"]):
            if landed and nearest == jump["floor"] and 4 <= age <= 24:
                weight = 1.0 if self.jump_samples == 0 else 0.35
                self.jump_duration = (1.0 - weight) * self.jump_duration + weight * age
                if jump["direction"] and 6 < x < 154:
                    ratio = abs(x - jump["x"]) / max(1.0, age * self.walk_speed)
                    if 0.4 <= ratio <= 2.0:
                        self.jump_ratio = (1.0 - weight) * self.jump_ratio + weight * ratio
                self.jump_samples += 1
            self.jump = None
            self.jump_cooldown = self.tick + 1
            if landed:
                self.floor = nearest
                if self.target is not None and self.target[2] != nearest:
                    self.target = None
            return None
        direction = jump["direction"]
        if x < 3 and direction < 0 or x > 157 and direction > 0:
            return 0
        return self._walk(direction)

    def _choose(self, observation):
        objects = observation.get("objects", [])
        self._layout(objects)
        princess = next((o for o in objects if o["category"] == "Princess"), None)
        if princess is not None:
            self.goal_x = self._center(princess)[0]
        player = next((o for o in objects if o["category"] == "Player"), None)
        if player is None:
            self.previous_player = None
            self.bombs = []
            self._clear_navigation()
            return 0

        x = player["x"] + player["width"] * 0.5
        feet = player["y"] + player["height"]
        width, height = player["width"], player["height"]
        previous = self.previous_player
        dx = x - previous[0] if previous is not None else 0.0
        dy = feet - previous[1] if previous is not None else 0.0
        self.previous_player = (x, feet)
        if previous is not None and (abs(dx) > 32 or abs(dy) > 50):
            self._clear_navigation()
            self.bombs = []
            dx = dy = 0.0
        if (self.jump is None and not self.climbing and abs(dy) < 1
                and self.previous_action in (3, 4) and 0.5 <= abs(dx) <= 8):
            self.walk_speed = 0.75 * self.walk_speed + 0.25 * abs(dx)
            self.walk_streak += 1
        else:
            self.walk_streak = 0
        if (self.jump is None and self.previous_action == 2
                and abs(dx) < 1 and -8 <= dy <= -0.5):
            self.climb_speed = 0.75 * self.climb_speed + 0.25 * -dy
        self._track_bombs(objects)
        nearest, distance = self._nearest_floor(feet)
        if nearest is None:
            return 2

        if previous is None and distance <= 10 and self._supported(nearest, x):
            self.foot_offset = feet - self.floors[nearest][0]
            nearest, distance = self._nearest_floor(feet)

        if (self.jump is None and not self.climbing and abs(dy) < 0.5
                and self.previous_action in (3, 4) and abs(dx) >= 0.5
                and self._supported(nearest, x)):
            measured = feet - self.floors[nearest][0]
            if abs(measured) <= 10:
                self.foot_offset = 0.7 * self.foot_offset + 0.3 * measured
                nearest, distance = self._nearest_floor(feet)

        if self.jump is not None:
            action = self._continue_jump(x, feet, dy, nearest, distance)
            if action is not None:
                return action

        # Commit to an active climb until the upper landing, even while the
        # closest platform changes halfway up the ladder.
        if (self.target is not None and self.previous_action == 2
                and dy < -0.4 and abs(dx) < 1.5):
            self.climbing = True
        if self.climbing and self.target is not None:
            upper = self.target[1]
            top = self.floors[upper][0] + self.foot_offset
            arrived = feet <= top + 5 and abs(dy) <= 0.5
            self.climb_stall = self.climb_stall + 1 if abs(dy) < 0.2 else 0
            if arrived:
                self.floor = upper
                self.target = None
                self.climbing = False
                self.align_stage = self.align_stall = 0
            elif self.climb_stall < 16:
                return 2
            else:
                self.climbing = False
                self.target = None

        grounded = distance <= 6 and abs(dy) <= 1.0
        if grounded or self.floor is None:
            if self.floor != nearest:
                self.floor = nearest
                self.target = None
                self.align_stage = self.align_stall = 0
        floor = self.floor
        if self.target is None:
            self.target = self._route(floor, x)
            self.align_stage = self.align_stall = 0
        if self.target is not None:
            offsets = (0, -1, 1, -2, 2, 0)
            target_x = self.target[0] + offsets[self.align_stage] * self.walk_speed
        else:
            target_x = self.goal_x
        error = target_x - x
        tolerance = max(1.1, self.walk_speed * 0.6)
        direction = self._sign(error) if abs(error) > tolerance else 0

        if self.stop_then_jump and grounded and self.tick >= self.jump_cooldown:
            return self._begin_jump(0, floor, x, feet, dx)
        self.stop_then_jump = False

        if not grounded:
            # Ordinary jumps and climbs have their own states. A fall can
            # sometimes still reach a nearby solid segment or ladder.
            return 2 if direction == 0 and self.target is not None else self._walk(direction)

        gap = self._gap_ahead(floor, x, direction, target_x) if direction else None
        jump_for_gap = False
        if gap is not None:
            distance_to_edge, near, far = gap
            gap_width = abs(far - near)
            spare = self._jump_range() - gap_width
            margin = min(4.0, max(1.5, spare * 0.4))
            margin = max(margin, min(4.0, self.walk_speed + 0.5))
            jump_for_gap = distance_to_edge <= margin

        planned_vx = direction * self.walk_speed
        collision = self._collision_time(x, feet, width, height, planned_vx)
        can_jump = floor > 0 and self.tick >= self.jump_cooldown

        if jump_for_gap and can_jump:
            # Establish running momentum before FIRE if we have just stopped.
            if self.previous_action != self._walk(direction):
                if (self.previous_action != self._walk(-direction)
                        and gap[0] < self.walk_speed + 0.5):
                    return self._walk(-direction)
                return self._walk(direction)
            return self._begin_jump(direction, floor, x, feet, dx)

        if direction == 0 and self.target is not None:
            # A short look ahead avoids entering a ladder directly beneath a
            # descending bomb. Moving up also normally escapes base-floor bombs.
            duration = max(1.0, (feet - self.floors[self.target[1]][0]) / self.climb_speed)
            climb_risk = self._collision_time(
                x, feet, width, height, vy=-self.climb_speed,
                horizon=min(10.0, duration))
            stationary_risk = self._collision_time(x, feet, width, height)
            if climb_risk < min(6.0, duration) and stationary_risk > 3.0:
                return 0
            if self.previous_action == 2 and abs(dy) < 0.2:
                self.align_stall += 1
            else:
                self.align_stall = 0
            if self.align_stall >= 3:
                self.align_stage = (self.align_stage + 1) % 6
                self.align_stall = 0
                return 0
            return 2

        if collision <= 3.0 and can_jump:
            actual_dir = (1 if self.previous_action == 3 else
                          -1 if self.previous_action == 4 else 0)
            landing = x + actual_dir * self._jump_range()
            if (actual_dir and not self._supported(floor, landing, 1)
                    and collision > 1.0):
                self.stop_then_jump = True
                return 0
            return self._begin_jump(direction, floor, x, feet, dx)

        if (can_jump and direction and not self.calibration_attempted
                and self.jump_samples == 0 and floor == len(self.floors) - 1
                and self.walk_streak >= 4):
            # Measure the arc once, while already travelling over a long solid
            # stretch. This needs no special observation or simulator access.
            clearance = max(28.0, self.walk_speed * 16.0)
            end = x + direction * clearance
            solid = any(left + 3 <= min(x, end) and max(x, end) <= right - 3
                        for left, right in self.floors[floor][1])
            calm = self._collision_time(x, feet, width, height, planned_vx,
                                        horizon=10.0) > 10.0
            if solid and calm and abs(error) > clearance:
                self.calibration_attempted = True
                return self._begin_jump(direction, floor, x, feet, dx)

        if direction:
            return self._walk(direction)
        # Reaching the top triggers the native rescue. UP also handles a
        # briefly omitted last ladder without needing an invented startup key.
        return 2

    def act(self, observation):
        self.tick += 1
        action = self._choose(observation)
        self.previous_action = action
        return int(action)
