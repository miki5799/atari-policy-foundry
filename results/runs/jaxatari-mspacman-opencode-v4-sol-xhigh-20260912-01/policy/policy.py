"""Observation-only Ms. Pac-Man controller."""

import heapq


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.last_pos = None
        self.direction = 3
        self.stuck = 0
        self.turn_clockwise = False
        self.nav_signature = None
        self.nav_legal = set()
        self.powers = set()
        self.powers_seen = False
        self.was_frightened = False
        self.previous_pellets = 0

    @staticmethod
    def _objects(observation, categories):
        return [o for o in observation.get("objects", ())
                if o.get("category") in categories and not o.get("hud")]

    @staticmethod
    def _intersects(x, y, width, height, wall):
        return not (x + width <= wall[0] or wall[0] + wall[2] <= x
                    or y + height <= wall[1] or wall[1] + wall[3] <= y)

    def _navigate(self, observation, player, targets, dangerous):
        walls = [(o["x"], o["y"], o["width"], o["height"])
                 for o in observation.get("objects", ()) if o["category"] == "Wall"]
        if not walls:
            return None
        width = player["width"]
        height = player["height"]
        max_y = max(w[1] + w[3] for w in walls) - height
        signature = tuple(walls)
        if signature != self.nav_signature:
            self.nav_signature = signature
            self.nav_legal = {
                (x, y) for x in range(-width, 161) for y in range(3, max_y + 1)
                if not any(self._intersects(x, y, width, height, wall)
                           for wall in walls)
            }
        start = (int(player["x"]), int(player["y"]))
        self.nav_legal.add(start)

        def legal(x, y):
            return (x, y) in self.nav_legal

        goals = set()
        for target in targets:
            ideal_x = round(target["x"] + target["width"] / 2 - width / 2)
            ideal_y = round(target["y"] + target["height"] / 2 - height / 2)
            for dx in range(-4, 5):
                for dy in range(-4, 5):
                    gx, gy = ideal_x + dx, ideal_y + dy
                    if legal(gx, gy):
                        goals.add((gx, gy))
        goals.discard(start)
        if not goals:
            return self.direction

        danger = [(o["x"] + o["width"] / 2, o["y"] + o["height"] / 2)
                  for o in dangerous]

        queue = [(0.0, 0, start[0], start[1], 0)]
        best = {start: 0.0}
        serial = 0
        vectors = ((2, 0, -1), (3, 1, 0), (4, -1, 0), (5, 0, 1))
        while queue:
            cost, _, x, y, first = heapq.heappop(queue)
            if cost != best.get((x, y)):
                continue
            if (x, y) in goals:
                return first or self.direction
            for action, dx, dy in vectors:
                nx, ny = x + dx, y + dy
                if not legal(nx, ny):
                    continue
                step_cost = 1.0
                for gx, gy in danger:
                    distance = abs(gx - nx - width / 2) + abs(gy - ny - height / 2)
                    if distance < 14:
                        step_cost += 80
                    elif distance < 30:
                        step_cost += (30 - distance) * 2
                new_cost = cost + step_cost
                if new_cost >= best.get((nx, ny), 1e30):
                    continue
                best[(nx, ny)] = new_cost
                serial += 1
                heapq.heappush(queue, (new_cost, serial, nx, ny, first or action))

    def act(self, observation):
        players = self._objects(observation, {"Player"})
        if not players:
            return 0
        p = players[0]
        px = p["x"] + p["width"] / 2
        py = p["y"] + p["height"] / 2

        if self.last_pos is not None:
            dx, dy = px - self.last_pos[0], py - self.last_pos[1]
            if abs(dx) + abs(dy) < 0.5:
                self.stuck += 1
            else:
                self.stuck = 0
                if abs(dx) > abs(dy):
                    self.direction = 3 if dx > 0 else 4
                elif abs(dy) > 0:
                    self.direction = 5 if dy > 0 else 2
        self.last_pos = (px, py)

        pellets = self._objects(observation, {"Pellet", "PowerPellet"})
        ghosts = self._objects(observation, {"Blinky", "Pinky", "Inky", "Sue"})
        frightened = self._objects(observation, {"BlueGhost", "WhiteGhost"})
        power_objects = self._objects(observation, {"PowerPellet"})
        pellet_count = len(pellets)
        if self.previous_pellets and pellet_count > self.previous_pellets + 100:
            self.powers.clear()
            self.powers_seen = False
        self.previous_pellets = pellet_count
        for power in power_objects:
            self.powers.add((
                power["x"] + power["width"] / 2,
                power["y"] + power["height"] / 2,
            ))
        if power_objects:
            self.powers_seen = True
        if frightened and not self.was_frightened and self.powers:
            eaten = min(
                self.powers,
                key=lambda point: abs(point[0] - px) + abs(point[1] - py),
            )
            self.powers.discard(eaten)
        self.was_frightened = bool(frightened)
        if ghosts and self.powers and not frightened:
            power = min(
                self.powers,
                key=lambda point: abs(point[0] - px) + abs(point[1] - py),
            )
            power_distance = abs(power[0] - px) + abs(power[1] - py)
            if power_distance < 22:
                ghost_distance = min(
                    abs(ghost["x"] + ghost["width"] / 2 - px)
                    + abs(ghost["y"] + ghost["height"] / 2 - py)
                    for ghost in ghosts
                )
                if ghost_distance > 65:
                    return 5 if power[1] < 80 else 2

        route_action = (self._navigate(observation, p, pellets, ghosts)
                        if self.powers_seen and not self.powers and not frightened
                        else None)
        # Chase edible ghosts when one is close enough to reach before power ends.
        targets = frightened if frightened else pellets
        if targets:
            target = min(targets, key=lambda o:
                         abs(o["x"] + o["width"] / 2 - px) +
                         abs(o["y"] + o["height"] / 2 - py))
            tx = target["x"] + target["width"] / 2
            ty = target["y"] + target["height"] / 2
        else:
            tx, ty = 80, 88

        vectors = {2: (0, -1), 3: (1, 0), 4: (-1, 0), 5: (0, 1)}
        opposite = {2: 5, 5: 2, 3: 4, 4: 3}
        scores = {}
        for action, (vx, vy) in vectors.items():
            nx, ny = px + vx * 12, py + vy * 12
            score = -abs(tx - nx) - abs(ty - ny)
            if action == self.direction:
                score += 5
            if action == opposite[self.direction]:
                score -= 10
            for ghost in ghosts:
                gx = ghost["x"] + ghost["width"] / 2
                gy = ghost["y"] + ghost["height"] / 2
                before = abs(gx - px) + abs(gy - py)
                after = abs(gx - nx) + abs(gy - ny)
                if before < 55:
                    score += (after - before) * (4 if before < 30 else 1.5)
                if abs(gx - nx) < 10 and abs(gy - ny) < 10:
                    score -= 500
            scores[action] = score

        if (self.stuck >= 2 and ghosts
                and min(abs(o["x"] + o["width"] / 2 - px)
                        + abs(o["y"] + o["height"] / 2 - py) for o in ghosts) < 30):
            walls = [
                (o["x"], o["y"], o["width"], o["height"])
                for o in observation.get("objects", ()) if o["category"] == "Wall"
            ]
            for action, (vx, vy) in vectors.items():
                top_x = p["x"] + vx
                top_y = p["y"] + vy
                blocked = any(
                    not (top_x + p["width"] < wx or wx + ww < top_x
                         or top_y + p["height"] < wy or wy + wh < top_y)
                    for wx, wy, ww, wh in walls)
                if blocked:
                    scores[action] -= 1000
        if route_action is not None:
            scores[route_action] += 150
        if self.stuck >= 2:
            scores[self.direction] -= 100
        return max(scores, key=scores.get)
