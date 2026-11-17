"""Public-observation Ms. Pac-Man controller.

The policy reconstructs walkable sprite-centre pixels from the observed wall
rectangles, then searches for the closest remaining reward while treating live
ghosts as temporary obstacles.  It is deliberately self-contained for the
isolated final runner.
"""

from collections import deque


class Policy:
    ACTION = {(0, -1): 2, (1, 0): 3, (-1, 0): 4, (0, 1): 5}
    DIRS = ((0, -1), (1, 0), (-1, 0), (0, 1))
    DANGEROUS = {"Blinky", "Pinky", "Inky", "Sue"}
    EDIBLE = {"BlueGhost", "WhiteGhost"}
    BONUS = {"Cherry", "Strawberry", "Orange", "Pretzel", "Apple", "Pear", "Banana"}

    def __init__(self):
        self.reset()

    def reset(self):
        self.wall_key = None
        self.walkable = None
        self.last_player = None
        self.last_action = 3
        self.known_power = set()
        self.last_score = 0
        self.last_lives = None
        self.mode = "pellet"
        self.previous_ghosts = {}
        self.stuck_steps = 0

    @staticmethod
    def _center(obj):
        return (obj["x"] + obj["width"] // 2,
                obj["y"] + obj["height"] // 2)

    def _make_walkable(self, walls):
        # Valid centre positions for a 10x10 player envelope.  Touching a wall
        # edge is allowed; overlap is not.
        result = set()
        for y in range(5, 172):
            for x in range(5, 156):
                blocked = False
                for wx, wy, ww, wh in walls:
                    if x - 5 < wx + ww and x + 5 > wx and y - 5 < wy + wh and y + 5 > wy:
                        blocked = True
                        break
                if not blocked:
                    result.add((x, y))
        return result

    def _search(self, start, goals, dangerous, radius):
        if not goals or not self.walkable:
            return None
        if start not in self.walkable:
            # Semantic wall boxes are not guaranteed collision geometry.  Snap
            # only for planning when an observed position sits just off it.
            nearby = [(abs(x - start[0]) + abs(y - start[1]), (x, y))
                      for x, y in self.walkable
                      if abs(x - start[0]) <= 3 and abs(y - start[1]) <= 3]
            if not nearby:
                return None
            start = min(nearby)[1]

        danger2 = radius * radius

        def nearest_d2(point):
            x, y = point
            return min(((x - gx) ** 2 + (y - gy) ** 2 for gx, gy in dangerous),
                       default=10 ** 9)

        start_d2 = nearest_d2(start)

        def safe(point):
            distance = nearest_d2(point)
            # If danger is already close, permit paths that do not get still
            # closer.  Otherwise the hard exclusion ring disconnects the
            # start from every possible escape route.
            return distance >= danger2 or (start_d2 < danger2 and distance >= start_d2)

        queue = deque([start])
        first = {start: None}
        while queue:
            point = queue.popleft()
            # Reward sprites need only overlap the player; a small tolerance
            # also handles even/odd centre-coordinate differences.
            if any(abs(point[0] - gx) <= 4 and abs(point[1] - gy) <= 4
                   for gx, gy in goals):
                self.search_goal = point
                return first[point]
            for direction in self.DIRS:
                nxt = (point[0] + direction[0], point[1] + direction[1])
                if nxt in first or nxt not in self.walkable:
                    continue
                if nxt != start and not safe(nxt):
                    continue
                first[nxt] = direction if point == start else first[point]
                queue.append(nxt)
        return None

    def act(self, observation):
        self.search_goal = None
        objects = observation.get("objects", ())
        players = [o for o in objects if o["category"] == "Player"]
        if not players:
            return self.last_action
        player = self._center(players[0])
        if self.last_player == player:
            self.stuck_steps += 1
        else:
            self.stuck_steps = 0

        walls = tuple(sorted((o["x"], o["y"], o["width"], o["height"])
                             for o in objects if o["category"] == "Wall"))
        if walls and walls != self.wall_key:
            self.wall_key = walls
            self.walkable = self._make_walkable(walls)
            self.known_power.clear()

        score = next((o["value"] for o in objects if o["category"] == "PlayerScore"), self.last_score)
        lives = next((o["value"] for o in objects if o["category"] == "Lives"), self.last_lives)
        if self.last_lives is not None and lives is not None and lives < self.last_lives:
            self.last_player = None
        score_gain = score - self.last_score
        self.last_score, self.last_lives = score, lives

        pellets = {self._center(o) for o in objects if o["category"] == "Pellet"}
        visible_power = {self._center(o) for o in objects if o["category"] == "PowerPellet"}
        self.known_power.update(visible_power)
        if score_gain >= 50 and self.known_power:
            nearest_power = min(self.known_power,
                                key=lambda p: (p[0] - player[0]) ** 2 + (p[1] - player[1]) ** 2)
            if (nearest_power[0] - player[0]) ** 2 + (nearest_power[1] - player[1]) ** 2 <= 24 ** 2:
                self.known_power.discard(nearest_power)
        # Remove a remembered blinking pill once the score/motion indicates we
        # have actually traversed its location.
        self.known_power = {p for p in self.known_power
                            if abs(p[0] - player[0]) > 6 or abs(p[1] - player[1]) > 6 or p in visible_power}

        current_ghosts = {o["category"]: self._center(o) for o in objects
                          if o["category"] in self.DANGEROUS}
        dangerous = list(current_ghosts.values())
        self.previous_ghosts = current_ghosts
        edible = [self._center(o) for o in objects if o["category"] in self.EDIBLE]

        direction = None
        if edible:
            self.mode = "edible"
            direction = self._search(player, edible, dangerous, 13)
        if direction is None:
            self.mode = "pellet"
            goals = pellets | visible_power | self.known_power
            direction = self._search(player, goals, dangerous, 35)
        if direction is None:
            # Relax avoidance if a ghost blocks the only corridor.
            direction = self._search(player, pellets | visible_power | self.known_power, dangerous, 18)
        if direction is None:
            # Keep momentum; blocked inputs naturally preserve the native
            # corridor direction, and reversal is preferable to idling.
            direction = {2: (0, -1), 3: (1, 0), 4: (-1, 0), 5: (0, 1)}.get(self.last_action, (1, 0))

        # A semantic-wall route can request a native-blocked turn forever.
        # Detect actual lack of motion, then try other locally walkable exits.
        if self.stuck_steps >= 2 and self.walkable:
            exits = []
            for candidate in self.DIRS:
                if candidate == direction:
                    continue
                if all((player[0] + candidate[0] * n,
                        player[1] + candidate[1] * n) in self.walkable
                       for n in range(1, 5)):
                    safety = min(((player[0] + candidate[0] * 4 - gx) ** 2 +
                                  (player[1] + candidate[1] * 4 - gy) ** 2
                                  for gx, gy in dangerous), default=10 ** 9)
                    exits.append((safety, candidate))
            if exits:
                exits.sort(reverse=True)
                direction = exits[(self.stuck_steps - 2) % len(exits)][1]

        # Pellet disappearance and four-frame motion can make the nearest goal
        # jump from one side of the sprite to the other.  Do not turn that
        # sensor timing into a one-decision U-turn when the corridor ahead is
        # still open.  Perpendicular choices remain buffered by the game.
        if self.last_player is not None:
            dx = player[0] - self.last_player[0]
            dy = player[1] - self.last_player[1]
            motion = None
            if abs(dx) > abs(dy) and dx:
                motion = (1 if dx > 0 else -1, 0)
            elif dy:
                motion = (0, 1 if dy > 0 else -1)
            if motion is not None and direction == (-motion[0], -motion[1]):
                clear = all((player[0] + motion[0] * n,
                             player[1] + motion[1] * n) in self.walkable
                            for n in range(1, 7))
                nearest = min((((player[0] - gx) ** 2 + (player[1] - gy) ** 2) ** 0.5
                               for gx, gy in dangerous), default=999)
                if clear and nearest > 15:
                    direction = motion

        action = self.ACTION[direction]
        self.last_player = player
        self.last_action = action
        return action

    def explain(self):
        return {"mode": self.mode, "action": self.last_action,
                "search_goal": self.search_goal,
                "known_power": sorted(self.known_power)}
