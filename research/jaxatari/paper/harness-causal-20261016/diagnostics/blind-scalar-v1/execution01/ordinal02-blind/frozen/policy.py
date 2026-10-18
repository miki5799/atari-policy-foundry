"""Observation-only navigation for King Kong's platforms, ladders and bombs."""

import heapq


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.t = 0
        self.previous = None
        self.action = 0
        self.speed = 4.0
        self.climb_speed = 3.0
        self.foot_offset = 0.0
        self.jump_range = 32.0
        self.jump_peak = 3.0
        self.jump_samples = 0
        self.mode = "ground"
        self.jump = None
        self.climb = None
        self.stable = 0
        self.signature = None
        self.floors = []
        self.ladders = []
        self.nodes = []
        self.edges = []
        self.distance = []
        self.next_node = []
        self.bombs = []
        self.alignment = {}
        self.failures = {}
        self.last_floor = None
        self.ground_y = None
        self.stuck = 0
        self.last_fire = -100
        self.goal_x = 80.0

    @staticmethod
    def _box(obj):
        x = float(obj.get("x", 0))
        y = float(obj.get("y", 0))
        return (x, y, x + float(obj.get("width", 0)),
                y + float(obj.get("height", 0)))

    def _geometry(self, platforms, ladders, princess):
        boxes = sorted(self._box(o) for o in platforms)
        rungs = sorted(self._box(o) for o in ladders)
        goal_x = self.goal_x
        if princess:
            a, b, c, d = self._box(princess)
            goal_x = (a + c) / 2
        signature = (tuple(boxes), tuple(rungs), round(goal_x))
        if signature == self.signature:
            return
        self.signature = signature
        self.goal_x = goal_x
        bands = []
        for x, y, right, bottom in sorted(boxes, key=lambda b: b[1]):
            if right <= x:
                continue
            if bands and y <= bands[-1][1] + 2 and y - bands[-1][0] <= 7:
                bands[-1][1] = max(bands[-1][1], bottom)
                bands[-1][2].append((x, right))
            else:
                bands.append([y, bottom, [(x, right)]])
        self.floors = []
        for y, bottom, intervals in bands:
            solid = []
            for left, right in sorted(intervals):
                if solid and left <= solid[-1][1] + 1:
                    solid[-1][1] = max(solid[-1][1], right)
                else:
                    solid.append([left, right])
            self.floors.append((y, solid))

        # Some renderers describe individual rungs; combine those into shafts.
        shafts = []
        for left, top, right, bottom in sorted(rungs, key=lambda b: (b[0], b[1])):
            center = (left + right) / 2
            match = None
            for shaft in shafts:
                if abs(center - shaft[0]) <= 3 and top <= shaft[2] + 9 and bottom >= shaft[1] - 9:
                    match = shaft
                    break
            if match is None:
                shafts.append([center, top, bottom])
            else:
                match[1] = min(match[1], top)
                match[2] = max(match[2], bottom)
        self.ladders = []
        for x, top, bottom in shafts:
            for upper in range(len(self.floors) - 1):
                lower = upper + 1
                uy = self.floors[upper][0]
                ly = self.floors[lower][0]
                if top <= uy + 12 and bottom >= ly - 12 and top < ly - 3 and bottom > uy + 3:
                    if self._on_floor(upper, x, 9) and self._on_floor(lower, x, 9):
                        entry = (x, upper, lower)
                        if entry not in self.ladders:
                            self.ladders.append(entry)
        self._routes()

    def _on_floor(self, floor, x, margin=0):
        return any(a - margin <= x <= b + margin for a, b in self.floors[floor][1])

    def _walk_cost(self, floor, start, end):
        lo, hi = sorted((start, end))
        penalty = 0.0
        solid = self.floors[floor][1]
        for (_, a), (b, _) in zip(solid, solid[1:]):
            if lo < b - 1 and hi > a + 1:
                width = b - a
                if width > max(20.0, self.jump_range - 5):
                    penalty += 500 + width * 10
                else:
                    penalty += 17 + width * 0.5
        return abs(end - start) + penalty

    def _routes(self):
        self.nodes = []
        self.edges = []
        for x, upper, lower in self.ladders:
            self.nodes.extend([(lower, x), (upper, x)])
        if not self.floors:
            self.distance = []
            self.next_node = []
            return
        goal = min((max(a + 3, min(b - 3, self.goal_x))
                    for a, b in self.floors[0][1]),
                   key=lambda x: abs(x - self.goal_x))
        self.nodes.append((0, goal))
        n = len(self.nodes)
        self.edges = [[] for _ in range(n)]
        for i, (fi, xi) in enumerate(self.nodes):
            for j in range(i):
                fj, xj = self.nodes[j]
                if fi == fj:
                    cost = self._walk_cost(fi, xi, xj)
                    self.edges[i].append((j, cost))
                    self.edges[j].append((i, cost))
        for k, (x, upper, lower) in enumerate(self.ladders):
            low, high = 2 * k, 2 * k + 1
            vertical = self.floors[lower][0] - self.floors[upper][0]
            cost = vertical * 1.35 + 4
            self.edges[low].append((high, cost))
            self.edges[high].append((low, cost + 32))
        reverse = [[] for _ in range(n)]
        for i, edges in enumerate(self.edges):
            for j, cost in edges:
                reverse[j].append((i, cost))
        self.distance = [float("inf")] * n
        self.next_node = [None] * n
        self.distance[-1] = 0
        queue = [(0.0, n - 1)]
        while queue:
            cost, node = heapq.heappop(queue)
            if cost != self.distance[node]:
                continue
            for other, weight in reverse[node]:
                candidate = cost + weight
                if candidate < self.distance[other]:
                    self.distance[other] = candidate
                    self.next_node[other] = node
                    heapq.heappush(queue, (candidate, other))

    def _target(self, floor, x):
        choices = []
        for i, (fi, xi) in enumerate(self.nodes):
            if fi == floor and self.distance[i] < float("inf"):
                failures = self.failures.get((round(xi), fi), 0)
                cost = self._walk_cost(floor, x, xi) + self.distance[i] + min(80, failures * 4)
                choices.append((cost, i))
        if choices:
            _, node = min(choices)
            seen = set()
            while self.next_node[node] is not None:
                following = self.next_node[node]
                if self.nodes[following][0] != floor or following in seen:
                    break
                seen.add(node)
                node = following
            target = self.nodes[node][1]
            following = self.next_node[node]
            dest = self.nodes[following][0] if following is not None else None
            return target, dest
        # A partial startup screen can omit a rung or a platform.
        candidates = [(abs(x - lx) + 2 * abs(self.floors[lo][0] - self.floors[floor][0]), lx, up)
                      for lx, up, lo in self.ladders if up < floor and lo >= floor]
        if candidates:
            _, target, dest = min(candidates)
            return target, dest
        return self.goal_x, None

    def _track_bombs(self, objects):
        current = []
        unused = set(range(len(self.bombs)))
        for obj in objects:
            category = obj.get("category")
            if category not in ("Bomb", "MagicBomb"):
                continue
            left, top, right, bottom = self._box(obj)
            cx = (left + right) / 2
            match = None
            best = 45.0
            for i in unused:
                old = self.bombs[i]
                if category != old[6]:
                    continue
                dx = cx - old[0]
                dy = bottom - old[1]
                metric = abs(dx) + 1.4 * abs(dy)
                if abs(dx) <= 18 and abs(dy) <= 24 and metric < best:
                    best, match = metric, i
            vx = vy = 0.0
            if match is not None:
                old = self.bombs[match]
                unused.remove(match)
                vx = cx - old[0]
                vy = bottom - old[1]
                # Keep abrupt direction changes at platform ends observable.
                if vx * old[4] > 0:
                    vx = 0.8 * vx + 0.2 * old[4]
                if abs(vy) <= 1:
                    vy = 0.0
            current.append((cx, bottom, max(2.0, (right - left) / 2),
                            max(2.0, bottom - top), vx, vy, category))
        self.bombs = current

    def _danger(self, x, top, foot, half_width, direction):
        earliest = 100.0
        velocity = direction * self.speed
        for bx, bottom, radius, height, vx, vy, category in self.bombs:
            relative = bx - x
            closing = (velocity - vx) * (1 if relative >= 0 else -1)
            clearance = abs(relative) - radius - half_width - 2
            if clearance <= 0:
                contact = 0.0
            elif closing > 0.15:
                contact = clearance / closing
            else:
                continue
            if contact > 4.5:
                continue
            predicted_bottom = bottom + vy * contact
            if predicted_bottom > top + 2 and predicted_bottom - height < foot + 3:
                earliest = min(earliest, contact)
        return earliest

    def _gap(self, floor, x, target, direction):
        solid = self.floors[floor][1]
        gaps = [(a, b) for (_, a), (b, _) in zip(solid, solid[1:])]
        if direction < 0:
            gaps.reverse()
        for a, b in gaps:
            if direction > 0 and target > a + 1 and x < b - 1:
                return a - x, b - a
            if direction < 0 and target < b - 1 and x > a + 1:
                return x - b, b - a
        return None

    def _ladder_blocked(self, x, foot, height, half_width, destination):
        upper_y = self.floors[destination][0]
        arrival = max(0.0, (foot - upper_y) / max(1.0, self.climb_speed))
        entry = max(0.0, (foot - upper_y - height + 3) / max(1.0, self.climb_speed))
        for bx, bottom, radius, bomb_height, vx, vy, category in self.bombs:
            if abs(bottom - upper_y) > 10 or abs(vy) > 2:
                continue
            start = bx + vx * entry
            end = bx + vx * (arrival + 1)
            clearance = radius + half_width + 3
            if min(start, end) - clearance <= x <= max(start, end) + clearance:
                return True
        return False

    def _fire(self, x, y, floor, direction):
        self.mode = "jump"
        self.jump = {"tick": self.t, "x": x, "y": y,
                     "floor": floor, "direction": direction,
                     "peak_y": y, "peak_age": 0,
                     "rose": False, "fell": False}
        self.climb = None
        self.last_fire = self.t
        return 1

    def _choose(self, observation):
        self.t += 1
        objects = observation.get("objects", ())
        player = None
        princess = None
        platforms = []
        ladders = []
        for obj in objects:
            category = obj.get("category")
            if category == "Player":
                player = obj
            elif category == "Princess":
                princess = obj
            elif category == "Platform":
                platforms.append(obj)
            elif category == "Ladder":
                ladders.append(obj)
        self._geometry(platforms, ladders, princess)
        self._track_bombs(objects)
        if player is None:
            self.previous = None
            self.mode = "ground"
            self.jump = self.climb = None
            self.stable = 0
            return 1 if self.t % 20 == 0 else 2
        left, y, right, bottom = self._box(player)
        x = (left + right) / 2
        half = max(2.0, (right - left) / 2)
        previous = self.previous
        dx = x - previous[0] if previous else 0.0
        dy = y - previous[1] if previous else 0.0
        self.previous = (x, y)
        if previous is None or abs(dx) > 28 or abs(dy) > 42:
            self.mode = "ground"
            self.jump = self.climb = None
            self.ground_y = None
            self.stable = 0
        self.stable = self.stable + 1 if abs(dy) < 1.1 else 0
        if not self.floors:
            return 2
        foot = bottom + self.foot_offset
        floor = min(range(len(self.floors)), key=lambda i: abs(self.floors[i][0] - foot))
        floor_y = self.floors[floor][0]
        near_floor = abs(floor_y - foot) <= 6
        if self.mode == "ground" and abs(dy) <= 1 and self.action in (3, 4) and 0.5 <= abs(dx) <= 10:
            self.speed = 0.7 * self.speed + 0.3 * abs(dx)
        if self.mode == "climb" and self.action in (2, 5) and 0.5 <= abs(dy) <= 10:
            self.climb_speed = 0.7 * self.climb_speed + 0.3 * abs(dy)
        if self.mode == "ground" and self.stable >= 2 and abs(floor_y - foot) <= 11 and self.action in (0, 3, 4):
            offset = floor_y - bottom
            if abs(offset) <= 11 and self._on_floor(floor, x, 2):
                self.foot_offset = offset
                foot = bottom + self.foot_offset
                near_floor = True

        if self.mode == "jump" and self.jump is not None:
            jump = self.jump
            age = self.t - jump["tick"]
            if y < jump["peak_y"]:
                jump["peak_y"] = y
                jump["peak_age"] = age
            jump["rose"] = jump["rose"] or y < jump["y"] - 2
            jump["fell"] = jump["fell"] or (jump["rose"] and dy > 0.5)
            promoted = floor < jump["floor"] and self.stable >= 2
            landed = (age >= 2 and near_floor and dy >= -0.5 and
                      (jump["fell"] or promoted or (age >= 4 and not jump["rose"])))
            if landed or (age > 36 and self.stable >= 2):
                travel = abs(x - jump["x"])
                if jump["rose"] and floor == jump["floor"] and 8 <= travel <= 90 and age <= 35:
                    if self.jump_samples == 0:
                        self.jump_range = travel
                    else:
                        self.jump_range = 0.8 * self.jump_range + 0.2 * travel
                    self.jump_peak = max(1.5, min(6.0, float(jump["peak_age"])))
                    self.jump_samples += 1
                    self._routes()
                self.mode = "ground"
                self.jump = None
            else:
                # Preserve the established running direction throughout the arc.
                return 3 if jump["direction"] > 0 else 4 if jump["direction"] < 0 else 0

        if self.mode == "climb" and self.climb is not None:
            climb = self.climb
            if (not climb["moved"] and near_floor and floor != 0 and
                    self.t - self.last_fire > 3 and
                    self._danger(x, y, bottom, half, 0) <= 2.2):
                return self._fire(x, y, floor, 0)
            target_floor = climb["dest"]
            if target_floor >= len(self.floors):
                self.mode = "ground"
                self.climb = None
            else:
                target_y = self.floors[target_floor][0]
                ascending = climb["dest"] < climb["source"]
                arrived = ((foot <= target_y + 1.5) if ascending else (foot >= target_y - 1.5))
                if arrived and (near_floor or self.stable >= 1):
                    self.mode = "ground"
                    self.climb = None
                    floor = target_floor
                    floor_y = target_y
                    self.last_floor = floor
                    self.ground_y = y
                else:
                    if abs(dy) >= 0.5:
                        climb["blocked"] = 0
                        climb["moved"] = True
                        key = round(climb["x"])
                        bias = max(-8.0, min(8.0, x - climb["x"]))
                        self.alignment[key] = bias
                        self.failures[(key, climb["source"])] = 0
                    else:
                        climb["blocked"] += 1
                    if climb["blocked"] <= 2 or climb["moved"] and climb["blocked"] <= 4:
                        return 2 if ascending else 5
                    key = (round(climb["x"]), climb["source"])
                    self.failures[key] = self.failures.get(key, 0) + 1
                    self.mode = "ground"
                    self.climb = None

        # A boost or a death can change floors without passing a ladder endpoint.
        if self.stable >= 1 and near_floor:
            self.last_floor = floor
            self.ground_y = y
        elif abs(dy) > 1 and not near_floor:
            # Do not interpret the middle of a jump or fall as a new floor.
            if self.action in (2, 5) and abs(dx) < 2:
                return self.action
            if self.last_floor is not None and self.last_floor < len(self.floors):
                floor = self.last_floor

        target, destination = self._target(floor, x)
        ladder_x = target
        if destination is not None:
            key = (round(ladder_x), floor)
            failed = self.failures.get(key, 0)
            # Search nearby reachable x positions when a narrow ladder did not engage.
            scan = (0.0, -self.speed, self.speed, -2 * self.speed, 2 * self.speed)
            correction = self.alignment.get(round(ladder_x), 0.0)
            if failed:
                correction += scan[failed % len(scan)]
            target += correction
        target = max(half + 1, min(159 - half, target))
        tolerance = max(1.6, self.speed * 0.51)
        distance = target - x
        direction = 1 if distance > tolerance else -1 if distance < -tolerance else 0
        previous_direction = 1 if self.action == 3 else -1 if self.action == 4 else 0
        danger = self._danger(x, y, bottom, half, direction)
        can_climb = destination is not None and direction == 0

        # The top floor disables jumping; finish the climb and approach the girl.
        if floor != 0 and near_floor and self.t - self.last_fire > 3:
            jump_time = max(1.8, min(3.4, self.jump_peak * 0.8))
            if danger <= jump_time and not (can_climb and danger > 1.4):
                return self._fire(x, y, floor, previous_direction)

        if can_climb:
            if destination < floor and self._ladder_blocked(x, foot, bottom - y, half, destination):
                return 0
            self.climb = {"source": floor, "dest": destination,
                          "x": ladder_x, "blocked": 0, "moved": False}
            self.mode = "climb"
            return 2 if destination < floor else 5
        if direction == 0:
            # Reaching the top usually advances the round; UP also handles a
            # final ladder whose upper semantic endpoint was omitted.
            return 2

        gap = self._gap(floor, x, target, direction)
        if gap is not None and floor != 0 and near_floor:
            to_edge, width = gap
            lead = max(self.speed + 1, min(10.0, (self.jump_range - width) * 0.55))
            if -half <= to_edge <= lead:
                if previous_direction == direction and dx * direction >= 0:
                    return self._fire(x, y, floor, direction)
                if to_edge <= self.speed + 1:
                    # Establish momentum using the last supported part of the run.
                    return 3 if direction > 0 else 4

        if previous and self.action in (3, 4) and abs(dx) < 0.5 and abs(dy) < 0.5:
            self.stuck += 1
        else:
            self.stuck = 0
        if self.stuck >= 6:
            self.stuck = 0
            return 2
        return 3 if direction > 0 else 4

    def act(self, observation):
        action = self._choose(observation)
        self.action = int(action)
        return self.action
