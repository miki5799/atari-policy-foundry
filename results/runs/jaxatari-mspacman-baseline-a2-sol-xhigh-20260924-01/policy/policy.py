"""Object based Ms. Pac-Man controller.

The maze supplied in the observation is converted to a small navigation graph.
The controller continually routes to remaining food, adding a large traversal
cost near dangerous ghosts.  Keeping the implementation deterministic makes
development scores comparable while the emulator still supplies stochastic
action repeats.
"""

from heapq import heappop, heappush


DIR_ACTION = {(0, -1): 2, (1, 0): 3, (-1, 0): 4, (0, 1): 5}
ACTION_DIR = {2: (0, -1), 3: (1, 0), 4: (-1, 0), 5: (0, 1)}
DANGEROUS = {"Blinky", "Pinky", "Inky", "Sue"}
FOOD = {
    "Pellet": 1,
    "PowerPellet": 10,
    "Cherry": 20,
    "Strawberry": 30,
    "Orange": 45,
    "Pretzel": 55,
    "Apple": 70,
    "Pear": 90,
    "Banana": 120,
    "BlueGhost": 30,
}


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.xs = []
        self.ys = []
        self.nodes = set()
        self.graph = {}
        self.wall_signature = None
        self.last_pos = None
        self.last_action = 4
        self.heading = (-1, 0)
        self.target = None
        self.last_pellets = 10000
        self.last_lives = None
        self.still = 0
        self.reverse_lock = 0
        self.tick = 0

    @staticmethod
    def _center(o):
        return (o["x"] + o["width"] / 2.0,
                o["y"] + o["height"] / 2.0)

    @staticmethod
    def _inside(x, y, w):
        return (w["x"] <= x < w["x"] + w["width"] and
                w["y"] <= y < w["y"] + w["height"])

    @staticmethod
    def _segment_blocked(a, b, walls):
        x1, y1 = a
        x2, y2 = b
        if y1 == y2:
            lo, hi = sorted((x1, x2))
            for w in walls:
                if (w["y"] <= y1 < w["y"] + w["height"] and
                        w["x"] < hi and w["x"] + w["width"] > lo):
                    return True
        else:
            lo, hi = sorted((y1, y2))
            for w in walls:
                if (w["x"] <= x1 < w["x"] + w["width"] and
                        w["y"] < hi and w["y"] + w["height"] > lo):
                    return True
        return False

    def _build_graph(self, objects):
        walls = [o for o in objects if o["category"] == "Wall"]
        dots = [o for o in objects
                if o["category"] in ("Pellet", "PowerPellet")]
        # Four power pills can be in their blink-off phase.  Ordinary pellets
        # elsewhere still reveal every row and column of the maze lattice.
        xs = sorted({int(o["x"] + o["width"] // 2) for o in dots})
        ys = sorted({int(o["y"] + o["height"] // 2) for o in dots})
        if len(xs) < 8 or len(ys) < 8:
            return
        self.xs, self.ys = xs, ys
        nodes = set()
        for x in xs:
            for y in ys:
                if not any(self._inside(x, y, w) for w in walls):
                    nodes.add((x, y))
        graph = {p: [] for p in nodes}
        for ix, x in enumerate(xs):
            for iy, y in enumerate(ys):
                p = (x, y)
                if p not in nodes:
                    continue
                for q in ((xs[ix + 1], y),) if ix + 1 < len(xs) else ():
                    if q in nodes and not self._segment_blocked(p, q, walls):
                        graph[p].append(q)
                        graph[q].append(p)
                for q in ((x, ys[iy + 1]),) if iy + 1 < len(ys) else ():
                    if q in nodes and not self._segment_blocked(p, q, walls):
                        graph[p].append(q)
                        graph[q].append(p)
        # The displayed side openings are wrap tunnels.  A clear segment from
        # a lattice endpoint to the screen edge identifies each one.
        for y in ys:
            left, right = (xs[0], y), (xs[-1], y)
            if left in nodes and right in nodes:
                left_clear = not any(w["y"] <= y < w["y"] + w["height"] and
                                     w["x"] < xs[0] for w in walls)
                right_clear = not any(w["y"] <= y < w["y"] + w["height"] and
                                      w["x"] + w["width"] > xs[-1]
                                      for w in walls)
                if left_clear and right_clear:
                    graph[left].append(right)
                    graph[right].append(left)
        self.nodes, self.graph = nodes, graph
        self.wall_signature = tuple(sorted((w["x"], w["y"], w["width"],
                                            w["height"]) for w in walls))
        self.target = None

    def _nearest_node(self, pos):
        if not self.nodes:
            return None
        x, y = pos
        return min(self.nodes, key=lambda p: (p[0] - x) ** 2 +
                                              (p[1] - y) ** 2)

    def _travel_node(self, pos):
        """Return the next lattice point in the direction of travel.

        Merely rounding to the nearest point is unreliable halfway between
        junctions: it can plan a turn at the point Pac-Man just left.  Planning
        from the approaching point also sends a turn slightly early, which is
        useful joystick buffering.
        """
        x, y = pos
        hx, hy = self.heading
        if hx:
            row = min(self.ys, key=lambda v: abs(v - y)) if self.ys else y
            candidates = [p for p in self.nodes if p[1] == row and
                          ((hx > 0 and p[0] >= x - 0.5) or
                           (hx < 0 and p[0] <= x + 0.5))]
            if candidates:
                return min(candidates, key=lambda p: abs(p[0] - x))
        elif hy:
            col = min(self.xs, key=lambda v: abs(v - x)) if self.xs else x
            candidates = [p for p in self.nodes if p[0] == col and
                          ((hy > 0 and p[1] >= y - 0.5) or
                           (hy < 0 and p[1] <= y + 0.5))]
            if candidates:
                return min(candidates, key=lambda p: abs(p[1] - y))
        return self._nearest_node(pos)

    def _object_node(self, obj, exact=False):
        center = self._center(obj)
        node = self._nearest_node(center)
        if exact and (node is None or
                      abs(node[0] - center[0]) + abs(node[1] - center[1]) > 2):
            return None
        return node

    def _ghost_penalty(self, node, ghosts):
        """Cost for entering a node near a dangerous ghost.

        Screen distance is deliberately used rather than graph distance: it
        also protects against a ghost approaching from the far side of the
        next junction, while walls keep the very largest penalties local.
        """
        x, y = node
        penalty = 0.0
        for gx, gy in ghosts:
            dx = abs(x - gx)
            # The two screen edges touch through tunnels.
            dx = min(dx, 160.0 - dx)
            dy = abs(y - gy)
            d = dx + 0.75 * dy
            if d < 11:
                penalty += 500.0
            elif d < 20:
                penalty += 90.0 * (20.0 - d) / 9.0
            elif d < 34:
                penalty += 18.0 * (34.0 - d) / 14.0
            elif d < 48:
                penalty += 3.0 * (48.0 - d) / 14.0
        return penalty

    def _route(self, start, targets, ghosts):
        if start is None or not targets:
            return None, None
        # Weighted shortest paths.  The first direction is retained so a
        # target can be chosen without reconstructing every route.
        dist = {start: 0.0}
        first = {start: None}
        heap = [(0.0, start)]
        reached = []
        best_food_cost = None
        while heap:
            cost, p = heappop(heap)
            if cost != dist.get(p):
                continue
            if p in targets:
                value, is_fruit = targets[p]
                # Fruit value matters, but a distant fruit should not abandon
                # an entire safe corridor of dots.
                score = cost - (min(value, 120) * (0.16 if is_fruit else .015))
                reached.append((score, cost, p))
                if best_food_cost is None:
                    best_food_cost = cost
                if cost > best_food_cost + 28:
                    break
            for q in self.graph.get(p, ()):
                step = 1.0 + self._ghost_penalty(q, ghosts)
                # Continuing forward avoids jitter between equally close dots.
                dx = q[0] - p[0]
                dy = q[1] - p[1]
                if abs(dx) > 100:  # tunnel wrap
                    dx = -1 if dx > 0 else 1
                direction = ((dx > 0) - (dx < 0), (dy > 0) - (dy < 0))
                if p == start and direction == self.heading:
                    step -= 0.22
                nd = cost + step
                if nd < dist.get(q, 1e100):
                    dist[q] = nd
                    first[q] = q if p == start else first[p]
                    heappush(heap, (nd, q))
        if not reached:
            return None, None
        _, _, target = min(reached)
        return first[target], target

    def act(self, observation):
        self.tick += 1
        objects = observation.get("objects", ())
        player_obj = next((o for o in objects if o["category"] == "Player"),
                          None)
        if player_obj is None:
            # During the short death/maze animation, preserve the intended
            # direction; FIRE is ignored in play and is therefore unnecessary.
            return self.last_action

        walls = [o for o in objects if o["category"] == "Wall"]
        signature = tuple(sorted((w["x"], w["y"], w["width"], w["height"])
                                 for w in walls))
        pellet_count = sum(o["category"] in ("Pellet", "PowerPellet")
                           for o in objects)
        if (not self.graph or signature != self.wall_signature or
                pellet_count > self.last_pellets + 40):
            self._build_graph(objects)
        self.last_pellets = pellet_count

        pos = self._center(player_obj)
        lives_obj = next((o for o in objects if o["category"] == "Lives"), None)
        lives = None if lives_obj is None else lives_obj.get("value")
        if (self.last_lives is not None and lives is not None and
                lives < self.last_lives):
            # Every life starts moving left from the central horizontal lane.
            self.heading = (-1, 0)
            self.last_action = 4
            self.last_pos = None
            self.target = None
        self.last_lives = lives
        if self.last_pos is not None:
            dx, dy = pos[0] - self.last_pos[0], pos[1] - self.last_pos[1]
            # Correct the apparent displacement on a tunnel warp.
            if abs(dx) < 40 and abs(dx) + abs(dy) > 0.4:
                old_heading = self.heading
                if abs(dx) >= abs(dy):
                    new_heading = ((dx > .2) - (dx < -.2), 0)
                else:
                    new_heading = (0, (dy > .2) - (dy < -.2))
                if (new_heading[0] == -old_heading[0] and
                        new_heading[1] == -old_heading[1]):
                    self.reverse_lock = 3
                self.heading = new_heading
                self.still = 0
            else:
                self.still += 1
        self.last_pos = pos
        start = self._travel_node(pos)
        if start is None:
            return self.last_action

        targets = {}
        for o in objects:
            cat = o["category"]
            if cat not in FOOD:
                continue
            n = self._object_node(o, exact=(cat in ("Pellet", "PowerPellet")))
            if n is None or n not in self.nodes:
                continue
            is_fruit = cat not in ("Pellet", "PowerPellet")
            old = targets.get(n)
            val = FOOD[cat]
            if old is None or val > old[0]:
                targets[n] = (val, is_fruit)

        # The travel node is the junction being approached.  Its dot will be
        # collected on the way in; routing to it would return no first step and
        # fail to buffer the turn needed at that very junction.
        targets.pop(start, None)

        ghosts = [self._center(o) for o in objects if o["category"] in DANGEROUS]
        next_node, self.target = self._route(start, targets, ghosts)
        if next_node is None:
            # No food is visible during transitions.  If genuinely stuck,
            # reverse once to escape an imprecise wall/object boundary.
            if self.still > 4:
                d = ACTION_DIR.get(self.last_action, self.heading)
                self.last_action = DIR_ACTION.get((-d[0], -d[1]), 4)
                self.still = 0
            return self.last_action

        dx = next_node[0] - start[0]
        dy = next_node[1] - start[1]
        if abs(dx) > 100:
            dx = -1 if dx > 0 else 1
        direction = ((dx > 0) - (dx < 0), (dy > 0) - (dy < 0))
        action = DIR_ACTION.get(direction, self.last_action)
        proposed = ACTION_DIR.get(action)
        opposite = (-self.heading[0], -self.heading[1])
        if proposed == opposite:
            # A route planned from the upcoming junction can point back along
            # the edge currently being travelled.  Reversing immediately would
            # never reach that junction and often causes one-step oscillation.
            # Wait until the junction, except for a close head-on threat.
            hx, hy = self.heading
            emergency = False
            for gx, gy in ghosts:
                along = (gx - pos[0]) * hx + (gy - pos[1]) * hy
                across = abs((gx - pos[0]) * hy - (gy - pos[1]) * hx)
                if 0 < along < 22 and across < 8:
                    emergency = True
                    break
            distance_to_junction = (abs(start[0] - pos[0]) +
                                    abs(start[1] - pos[1]))
            if not emergency and (self.reverse_lock > 0 or
                                  distance_to_junction > 3.0):
                action = DIR_ACTION.get(self.heading, self.last_action)
        if self.reverse_lock > 0:
            self.reverse_lock -= 1
        # A blocked command leaves the native game moving in its old direction,
        # which naturally buffers turns until the player reaches the junction.
        self.last_action = action
        return action
