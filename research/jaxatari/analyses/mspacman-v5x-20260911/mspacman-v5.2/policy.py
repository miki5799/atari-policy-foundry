"""Public-observation Ms. Pac-Man controller.

The policy builds a conservative pixel navigation mask from the visible wall
rectangles, then repeatedly takes a shortest safe step toward food.  It keeps
all state on the instance so checkpoint copying and isolated evaluation work.
"""

from collections import deque


class Policy:
    ACTION = {(0, -1): 2, (1, 0): 3, (-1, 0): 4, (0, 1): 5}
    DIR = {2: (0, -1), 3: (1, 0), 4: (-1, 0), 5: (0, 1)}
    DANGEROUS = {"Blinky", "Pinky", "Inky", "Sue"}
    FRUIT = {"Cherry", "Strawberry", "Orange", "Pretzel", "Apple", "Pear", "Banana"}

    def __init__(self):
        self.reset()

    def reset(self):
        self.wall_key = None
        self.free = None
        self.last_pos = None
        self.last_action = 4
        self.last_lives = None
        self.still = 0
        self.blocked_edges = set()
        self.motion_action = None
        self.seen_blue = False

    @staticmethod
    def _groups(observation):
        groups = {}
        for obj in observation.get("objects", ()):
            groups.setdefault(obj.get("category"), []).append(obj)
        return groups

    def _make_map(self, walls):
        key = tuple(sorted((w["x"], w["y"], w["width"], w["height"]) for w in walls))
        if key == self.wall_key:
            return
        self.wall_key = key
        self.blocked_edges = set()
        # A 10x10 player sprite can move through the narrowest 12-pixel lanes.
        # Radius four is conservative without sealing those lanes.
        blocked = set()
        for w in walls:
            x0, y0 = w["x"] - 4, w["y"] - 4
            x1 = w["x"] + w["width"] + 3
            y1 = w["y"] + w["height"] + 3
            for y in range(max(4, y0), min(172, y1 + 1)):
                for x in range(max(4, x0), min(156, x1 + 1)):
                    blocked.add((x, y))
        self.free = {(x, y) for y in range(5, 171) for x in range(5, 155)
                     if (x, y) not in blocked}

    @staticmethod
    def _center(obj):
        return (obj["x"] + max(1, obj["width"]) // 2,
                obj["y"] + max(1, obj["height"]) // 2)

    def _nearest_free(self, point):
        if point in self.free:
            return point
        x, y = point
        best = None
        best_d = 999
        for r in range(1, 8):
            for dx in range(-r, r + 1):
                for dy in (-r, r):
                    q = (x + dx, y + dy)
                    if q in self.free and abs(dx) + abs(dy) < best_d:
                        best, best_d = q, abs(dx) + abs(dy)
            for dy in range(-r + 1, r):
                for dx in (-r, r):
                    q = (x + dx, y + dy)
                    if q in self.free and abs(dx) + abs(dy) < best_d:
                        best, best_d = q, abs(dx) + abs(dy)
            if best is not None:
                return best
        return None

    def _escape(self, start, threats):
        choices = []
        for action, (dx, dy) in self.DIR.items():
            q = (start[0] + dx, start[1] + dy)
            if q not in self.free or frozenset((start, q)) in self.blocked_edges:
                continue
            distance = min(abs(q[0] - gx) + abs(q[1] - gy) for gx, gy in threats)
            reverse = action + self.last_action in (7, 7, 7)  # overwritten below for clarity
            reverse = ((action, self.last_action) in ((2, 5), (5, 2), (3, 4), (4, 3)))
            choices.append((distance, not reverse, action))
        if choices:
            return max(choices)[2]
        return self.last_action

    def _bfs(self, start, targets, threats, hazard_radius):
        if not targets:
            return None
        target_set = set(targets)
        if start in target_set:
            target_set.remove(start)
            if not target_set:
                return None
        queue = deque([start])
        seen = {start}
        first = {start: None}
        while queue:
            p = queue.popleft()
            if p in target_set:
                return first[p]
            # Keep current heading first to reduce needless reversals and make
            # four-frame actions turn cleanly at junctions.
            ordered = [self.last_action] + [a for a in (2, 3, 4, 5) if a != self.last_action]
            for action in ordered:
                dx, dy = self.DIR[action]
                q = (p[0] + dx, p[1] + dy)
                if q in seen or q not in self.free:
                    continue
                if frozenset((p, q)) in self.blocked_edges:
                    continue
                if threats and q != start:
                    gd = min(abs(q[0] - gx) + abs(q[1] - gy) for gx, gy in threats)
                    if gd <= hazard_radius:
                        continue
                seen.add(q)
                first[q] = action if p == start else first[p]
                queue.append(q)
        return None

    def act(self, observation):
        g = self._groups(observation)
        players = g.get("Player", ())
        if not players:
            return self.last_action
        self._make_map(g.get("Wall", ()))
        pos = self._center(players[0])
        if self.free is None:
            return self.last_action
        start = self._nearest_free(pos)
        if start is None:
            return self.last_action

        lives = g.get("Lives", ())
        lives_value = lives[0].get("value") if lives else None
        died = self.last_lives is not None and lives_value is not None and lives_value < self.last_lives
        if died:
            self.last_pos = None
            self.still = 0
        self.last_lives = lives_value
        previous_pos = self.last_pos
        if pos == previous_pos:
            self.still += 1
            if not died and self.last_action in self.DIR:
                dx, dy = self.DIR[self.last_action]
                q = (start[0] + dx, start[1] + dy)
                self.blocked_edges.add(frozenset((start, q)))
        else:
            self.still = 0
            if previous_pos is not None:
                mx, my = pos[0] - previous_pos[0], pos[1] - previous_pos[1]
                if abs(mx) >= abs(my) and mx:
                    self.motion_action = 3 if mx > 0 else 4
                elif my:
                    self.motion_action = 5 if my > 0 else 2
        self.last_pos = pos

        threats = [self._center(o) for name in self.DANGEROUS for o in g.get(name, ())]
        nearest_threat = min((abs(pos[0] - x) + abs(pos[1] - y) for x, y in threats), default=999)

        # Blue ghosts are unusually valuable.  Chase only solid blue sprites;
        # flashing white is too close to expiry to justify a long approach.
        blue_objects = list(g.get("BlueGhost", ())) + list(g.get("WhiteGhost", ()))
        blue = [self._nearest_free(self._center(o)) for o in blue_objects]
        blue = [p for p in blue if p is not None]
        if blue:
            self.seen_blue = True
        fruit = [self._nearest_free(self._center(o)) for name in self.FRUIT for o in g.get(name, ())]
        fruit = [p for p in fruit if p is not None]
        food_objects = list(g.get("Pellet", ())) + list(g.get("PowerPellet", ()))
        # Some semantic wall rectangles enclose decorative gaps.  Conversely,
        # pellet boxes lying inside a solid conservative wall mask are not safe
        # navigation evidence.  Keep only exact, reachable-looking centers;
        # snapping them to a wall edge creates attractive but false goals.
        food = [self._center(o) for o in food_objects]
        food = [p for p in food if p in self.free]
        powers = [self._center(o) for o in g.get("PowerPellet", ())]
        powers = [p for p in powers if p in self.free]

        # Immediate separation is more reliable than long-range planning when
        # sprites are already within roughly two action repeats.
        reverse = {2: 5, 5: 2, 3: 4, 4: 3}
        head_on = False
        if self.motion_action in self.DIR:
            mdx, mdy = self.DIR[self.motion_action]
            for gx, gy in threats:
                along = (gx - pos[0]) * mdx + (gy - pos[1]) * mdy
                across = abs((gx - pos[0]) * mdy - (gy - pos[1]) * mdx)
                if 0 < along <= 48 and across <= 10:
                    head_on = True
                    break
        if head_on:
            action = reverse[self.motion_action]
        elif threats and nearest_threat <= 17:
            action = self._escape(start, threats)
        else:
            goals = blue if blue else (powers if self.seen_blue and powers else
                                       (fruit if fruit and nearest_threat > 24 else food))
            radius = 12 if nearest_threat < 42 else 9
            action = self._bfs(start, goals, threats, radius)
            if action is None:
                # Hazard masks can disconnect a narrow corridor; relax them,
                # then use local escape if the player is genuinely boxed in.
                action = self._bfs(start, goals, (), 0)
            if action is None:
                action = self._escape(start, threats) if threats else (3 if self.last_action == 4 else 4)
        self.last_action = action
        return action
