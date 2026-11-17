"""Object-only Ms. Pac-Man controller for the public JAXAtari interface."""

from collections import deque


class Policy:
    DIRECTIONS = (2, 3, 5, 4)  # up, right, down, left
    VECTORS = {2: (0, -2), 3: (2, 0), 5: (0, 2), 4: (-2, 0)}
    REVERSE = {2: 5, 5: 2, 3: 4, 4: 3}
    DANGEROUS = {"Blinky", "Pinky", "Inky", "Sue", "WhiteGhost"}
    TREATS = {"Cherry", "Strawberry", "Orange", "Pretzel", "Apple", "Pear", "Banana"}

    def __init__(self):
        self.reset()

    def reset(self):
        self.last_pos = None
        self.direction = 4
        self.requested = 4
        self.last_lives = None
        self.still = 0
        self.steps = 0
        self.power_places = set()
        self.last_wall_signature = None
        self.ghost_history = {}
        self.danger_action = None
        self.danger_age = 0

    @staticmethod
    def _center(item):
        return (item["x"] + item["width"] // 2,
                item["y"] + item["height"] // 2)

    @staticmethod
    def _rectangles(objects):
        return tuple((item["x"], item["y"], item["x"] + item["width"],
                      item["y"] + item["height"])
                     for item in objects if item["category"] == "Wall")

    @staticmethod
    def _intersects(x, y, rectangle):
        left, top, right, bottom = rectangle
        return x < right and x + 10 > left and y < bottom and y + 10 > top

    def _allowed(self, x, y, walls, ghosts=()):
        if x < 1 or x > 149 or y < 4 or y > 162:
            return False
        if any(self._intersects(x, y, wall) for wall in walls):
            return False
        cx, cy = x + 5, y + 5
        for gx, gy in ghosts:
            dx = abs(cx - gx)
            dx = min(dx, 160 - dx)
            if dx + abs(cy - gy) < 17:
                return False
        return True

    def _goal_cells(self, goals, x_parity, y_parity, walls):
        cells = set()
        for gx, gy in goals:
            tx, ty = gx - 5, gy - 5
            for x in range(int(tx) - 5, int(tx) + 6):
                if x % 2 != x_parity:
                    continue
                for y in range(int(ty) - 5, int(ty) + 6):
                    if y % 2 == y_parity and self._allowed(x, y, walls):
                        cells.add((x, y))
        return cells

    def _route(self, start, goals, walls, ghosts):
        if not goals:
            return None
        sx, sy = int(round(start[0])), int(round(start[1]))
        targets = self._goal_cells(goals, sx % 2, sy % 2, walls)
        if not targets:
            return None
        queue = deque([(sx, sy)])
        first = {(sx, sy): None}
        # Nearby food should normally be found after only a few dozen nodes;
        # the cap bounds isolated-policy CPU cost when public wall boxes are an
        # imperfect collision approximation.
        while queue and len(first) < 12000:
            point = queue.popleft()
            if point in targets:
                return first[point]
            for action in self.DIRECTIONS:
                dx, dy = self.VECTORS[action]
                nxt = (point[0] + dx, point[1] + dy)
                if nxt in first:
                    continue
                if not self._allowed(nxt[0], nxt[1], walls, ghosts):
                    continue
                first[nxt] = action if first[point] is None else first[point]
                queue.append(nxt)
        return None

    def _flee_route(self, start, walls, ghosts, forbidden=None):
        sx, sy = int(round(start[0])), int(round(start[1]))
        queue = deque([((sx, sy), 0)])
        first = {(sx, sy): None}
        best = (-1, None)
        while queue:
            point, depth = queue.popleft()
            cx, cy = point[0] + 5, point[1] + 5
            separation = min((min(abs(cx - gx), 160 - abs(cx - gx)) + abs(cy - gy)
                              for gx, gy in ghosts), default=999)
            first_action = first[point]
            score = separation + depth * 0.15
            if first_action == self.direction:
                score += 1.5
            if first_action is not None and first_action != forbidden and score > best[0]:
                best = (score, first_action)
            if depth >= 14:
                continue
            for action in self.DIRECTIONS:
                dx, dy = self.VECTORS[action]
                nxt = (point[0] + dx, point[1] + dy)
                if nxt in first or not self._allowed(nxt[0], nxt[1], walls, ghosts):
                    continue
                first[nxt] = action if first_action is None else first_action
                queue.append((nxt, depth + 1))
        return best[1]

    def _danger_action(self, position, walls, ghosts):
        """Choose the direction with best predicted closest approach.

        Ghost velocity is the public one-step displacement for named colored
        ghosts.  Eight steps is long enough to reject the observed head-on
        corridor failures while remaining cautious about unknown future turns.
        """
        # The nearest pursuer dominates immediate collision risk. Including all
        # four equally was observed to reverse directly into the closest one.
        ghosts = sorted(ghosts,
                        key=lambda entry: min(abs(position[0] + 5 - entry[0][0]),
                                              160 - abs(position[0] + 5 - entry[0][0]))
                        + abs(position[1] + 5 - entry[0][1]))[:1]
        choices = []
        current_open = False
        cdx, cdy = self.VECTORS[self.direction]
        current_open = self._allowed(position[0] + cdx * 2,
                                     position[1] + cdy * 2, walls)
        for action in self.DIRECTIONS:
            if current_open and action == self.REVERSE[self.direction]:
                continue
            dx, dy = self.VECTORS[action]
            # A requested direction advances about four pixels per decision.
            if not self._allowed(position[0] + dx, position[1] + dy, walls):
                continue
            px, py = position
            closest = 999.0
            total = 0.0
            moved = 0
            for horizon in range(1, 9):
                nx, ny = px + dx * 2, py + dy * 2
                if self._allowed(nx, ny, walls):
                    px, py = nx, ny
                    moved += 1
                for point, velocity in ghosts:
                    gx = (point[0] + velocity[0] * horizon) % 160
                    gy = max(5, min(166, point[1] + velocity[1] * horizon))
                    xgap = min(abs(px + 5 - gx), 160 - abs(px + 5 - gx))
                    gap = xgap + abs(py + 5 - gy)
                    closest = min(closest, gap)
                    total += gap
            score = closest * 20 + total * 0.05 + moved
            if action == self.requested:
                score += 3
            if action == self.direction:
                score += 1
            choices.append((score, action))
        return max(choices)[1] if choices else self.REVERSE[self.direction]

    def act(self, observation):
        self.steps += 1
        objects = observation.get("objects", ())
        players = [item for item in objects if item["category"] == "Player"]
        life_items = [item for item in objects if item["category"] == "Lives"]
        lives = life_items[0].get("value") if life_items else self.last_lives
        if not players:
            self.last_pos = None
            return self.requested

        player = players[0]
        position = (player["x"], player["y"])
        if self.last_pos is not None:
            dx, dy = position[0] - self.last_pos[0], position[1] - self.last_pos[1]
            if dx > 80:
                dx -= 160
            elif dx < -80:
                dx += 160
            if abs(dx) > abs(dy) and dx:
                self.direction = 3 if dx > 0 else 4
                self.still = 0
            elif dy:
                self.direction = 5 if dy > 0 else 2
                self.still = 0
            else:
                self.still += 1
        if self.last_lives is not None and lives is not None and lives < self.last_lives:
            self.still = 0
            self.last_pos = None
        self.last_lives = lives
        self.last_pos = position

        walls = self._rectangles(objects)
        signature = walls
        if walls and signature != self.last_wall_signature:
            self.power_places.clear()
            self.last_wall_signature = signature

        dangerous = []
        new_ghost_history = {}
        for item in objects:
            category = item["category"]
            if category not in self.DANGEROUS:
                continue
            point = self._center(item)
            previous = self.ghost_history.get(category)
            if previous is None:
                velocity = (0, 0)
            else:
                vx = point[0] - previous[0]
                if vx > 80:
                    vx -= 160
                elif vx < -80:
                    vx += 160
                velocity = (vx, point[1] - previous[1])
            dangerous.append((point, velocity))
            new_ghost_history[category] = point
        self.ghost_history = new_ghost_history
        visible_power = [self._center(item) for item in objects if item["category"] == "PowerPellet"]
        self.power_places.update(visible_power)
        treats = [self._center(item) for item in objects if item["category"] in self.TREATS]
        pellets = [self._center(item) for item in objects if item["category"] == "Pellet"]

        pc = (position[0] + 5, position[1] + 5)
        def distance(point):
            dx = abs(pc[0] - point[0])
            return min(dx, 160 - dx) + abs(pc[1] - point[1])

        nearest_danger = min((distance(point) for point, velocity in dangerous), default=999)
        aligned_danger = []
        for point, velocity in dangerous:
            xgap = min(abs(pc[0] - point[0]), 160 - abs(pc[0] - point[0]))
            ygap = abs(pc[1] - point[1])
            if (xgap < 15 or ygap < 15) and xgap + ygap < 82:
                aligned_danger.append((point, velocity))
        blue = [self._center(item) for item in objects if item["category"] == "BlueGhost"]
        if aligned_danger:
            self.danger_action = self._danger_action(position, walls, aligned_danger)
            self.danger_age = 0
            self.requested = self.danger_action
            return self.danger_action
        self.danger_action = None
        self.danger_age = 0
        # The route planner first pursues ephemeral high-value objects when they
        # are realistically nearby, otherwise it clears the nearest reachable
        # dot/pill while keeping a safety bubble around dangerous ghosts.
        goals = []
        if blue and nearest_danger > 75:
            goals = [point for point in blue if distance(point) < 52]
        if not goals and treats:
            goals = [point for point in treats if distance(point) < 55]
        if not goals:
            goals = visible_power + pellets

        action = self._route(position, goals, walls, ())
        if action is None:
            # During pellet blink/death transitions retain motion; at a genuine
            # wall rotate after observing two unchanged positions.
            if self.still > 1:
                index = self.DIRECTIONS.index(self.requested) if self.requested in self.DIRECTIONS else 0
                action = self.DIRECTIONS[(index + 1) % 4]
            else:
                action = self.direction
        self.requested = action
        return action

    def explain(self):
        return {"direction": self.direction, "requested": self.requested,
                "still": self.still}
