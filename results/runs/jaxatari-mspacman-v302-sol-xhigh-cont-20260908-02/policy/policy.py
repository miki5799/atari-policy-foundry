"""Observation-only Ms. Pac-Man controller.

The controller builds a fine navigation lattice from each observed maze, routes
towards remaining food, and treats ordinary ghosts as moving exclusion zones.
It deliberately requests turns shortly before junctions: the Atari game buffers
the direction until the turn is legal.
"""

from heapq import heappop, heappush


DIRS = ((0, -2, 2), (2, 0, 3), (-2, 0, 4), (0, 2, 5))
ACTION_FOR_DELTA = {(0, -2): 2, (2, 0): 3, (-2, 0): 4, (0, 2): 5}
OPPOSITE = {2: 5, 5: 2, 3: 4, 4: 3}
FRUIT_VALUE = {
    "Cherry": 100, "Strawberry": 200, "Orange": 500,
    "Pretzel": 700, "Apple": 1000, "Pear": 2000, "Banana": 5000,
}
NORMAL_GHOSTS = {"Blinky", "Pinky", "Inky", "Sue"}


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.maze_key = None
        self.nodes = set()
        self.neighbors = {}
        self.prev_player = None
        self.motion = None
        self.last_action = 4
        self.last_lives = None
        self.power_sites = set()
        self.decisions = 0
        self.previous_danger = None
        self.prev_ghosts = {}
        self.awaiting_respawn = False
        self.death_position = None

    @staticmethod
    def _center(obj):
        return (obj["x"] + obj["width"] // 2,
                obj["y"] + obj["height"] // 2)

    @staticmethod
    def _intersects(x, y, wall):
        # Navigation sprite is nominally 10x10.  Touching a wall edge is safe.
        return (x < wall[0] + wall[2] and x + 10 > wall[0] and
                y < wall[1] + wall[3] and y + 10 > wall[1])

    def _build_maze(self, walls):
        key = tuple(sorted(walls))
        if key == self.maze_key:
            return
        self.maze_key = key
        self.power_sites = set()
        nodes = set()
        # Object top-left positions have odd parity.  Include a narrow margin
        # for side tunnels; clipped sprites there are handled by fallback logic.
        for y in range(1, 168, 2):
            for x in range(-9, 160, 2):
                if not any(self._intersects(x, y, w) for w in walls):
                    nodes.add((x, y))
        neighbors = {}
        for x, y in nodes:
            ns = []
            for dx, dy, action in DIRS:
                q = (x + dx, y + dy)
                if q in nodes:
                    ns.append((q, action))
            neighbors[(x, y)] = ns
        self.nodes = nodes
        self.neighbors = neighbors

    def _nearest_node(self, p):
        if p in self.nodes:
            return p
        # Clipping at tunnel edges and half-frame effects can shift a reported
        # envelope.  Snap only a small distance to a public free-space node.
        best = None
        best_d = 99
        px, py = p
        for y in range(py - 4, py + 5):
            for x in range(px - 4, px + 5):
                if (x, y) in self.nodes:
                    d = abs(x - px) + abs(y - py)
                    if d < best_d:
                        best, best_d = (x, y), d
        return best

    @staticmethod
    def _manhattan(a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    def _ghost_penalty(self, node, ghosts):
        """Large local penalties; distance is in screen pixels."""
        if not ghosts:
            return 0
        d = min(self._manhattan(node, g) for g in ghosts)
        if d <= 11:
            return 5000
        if d <= 21:
            return 900
        if d <= 29:
            return 120
        if d <= 39:
            return 28
        if d <= 51:
            return 6
        return 0

    def _route(self, start, goals, ghosts):
        """Reverse multi-source Dijkstra and return several forward nodes."""
        if not goals:
            return []
        dist = {}
        heap = []
        for node, initial in goals:
            node = self._nearest_node(node)
            if node is not None and initial < dist.get(node, 10**30):
                dist[node] = initial
                heappush(heap, (initial, node))
        # Usually the first food is close.  Stop once start is settled.
        while heap:
            cost, node = heappop(heap)
            if cost != dist.get(node):
                continue
            if node == start:
                break
            for previous, _action in self.neighbors.get(node, ()):
                nc = cost + 2 + self._ghost_penalty(previous, ghosts)
                if nc < dist.get(previous, 10**30):
                    dist[previous] = nc
                    heappush(heap, (nc, previous))
        if start not in dist:
            return []

        path = [start]
        current = start
        # Eight pixels of lookahead is enough to buffer a junction turn.
        for _ in range(7):
            choices = []
            for nxt, action in self.neighbors.get(current, ()):
                edge = 2 + self._ghost_penalty(current, ghosts)
                if nxt in dist:
                    choices.append((dist[nxt] + edge, action, nxt))
            if not choices:
                break
            _v, _a, nxt = min(choices)
            if dist.get(nxt, 10**30) >= dist.get(current, 10**30):
                break
            path.append(nxt)
            current = nxt
            if dist[current] < 1:
                break
        return path

    def _ray_endpoint(self, start, action, steps=6):
        dx, dy = next((dx, dy) for dx, dy, a in DIRS if a == action)
        p = start
        travelled = 0
        for _ in range(steps):
            q = (p[0] + dx, p[1] + dy)
            if q not in self.nodes:
                break
            p = q
            travelled += 2
        return p, travelled

    def _flee(self, start, ghosts):
        """Choose a concrete short ray maximizing present ghost clearance."""
        candidates = {a for _q, a in self.neighbors.get(start, ())}
        if self.motion:
            candidates.add(self.motion)
            candidates.add(OPPOSITE[self.motion])
        best = (-10**9, self.last_action)
        for action in candidates:
            endpoint, travelled = self._ray_endpoint(start, action, 7)
            if not travelled:
                continue
            c0 = min(self._manhattan(start, g) for g in ghosts)
            c1 = min(self._manhattan(endpoint, g) for g in ghosts)
            # Prefer increasing clearance now; avoid indecisive perpendicular
            # wall nudges and preserve momentum on ties.
            score = 3 * c1 + (c1 - c0) + travelled
            if action == self.motion:
                score += 3
            if score > best[0]:
                best = (score, action)
        return best[1]

    def _simulate_request(self, start, requested, steps=18):
        """Approximate Atari's buffered-turn behavior on the public lattice."""
        p = start
        motion = self.motion or requested
        path = []
        for _ in range(steps):
            by_action = {a: q for q, a in self.neighbors.get(p, ())}
            if requested in by_action:
                motion = requested
            if motion not in by_action:
                break
            p = by_action[motion]
            path.append(p)
        if not path:
            path.append(start)
        while len(path) < steps:
            path.append(path[-1])
        return path

    def _ghost_reach(self, point, motion, steps=18):
        start = self._nearest_node(point)
        if start is None:
            return [{point}] * steps
        states = {(start, motion)}
        result = []
        for _ in range(steps):
            new = set()
            for node, heading in states:
                options = list(self.neighbors.get(node, ()))
                if heading:
                    nonreverse = [(q, a) for q, a in options
                                  if a != OPPOSITE.get(heading)]
                    if nonreverse:
                        options = nonreverse
                for q, action in options:
                    new.add((q, action))
            states = new or states
            # Cap pathological open-area branching while retaining positions
            # nearest the player is handled later through the full small set.
            result.append({q for q, _a in states})
        return result

    def _safe_override(self, intended, start, ghost_states):
        """Reject a direction with a short-horizon possible interception."""
        if not ghost_states:
            return intended
        reaches = [self._ghost_reach(g, heading) for g, heading in ghost_states]

        def score(action):
            path = self._simulate_request(start, action)
            closest = 999
            end_clear = 999
            for t, p in enumerate(path):
                here = 999
                for reach in reaches:
                    if t < len(reach):
                        here = min(here, min(max(abs(p[0] - q[0]), abs(p[1] - q[1]))
                                             for q in reach[t]))
                closest = min(closest, here)
                if t == len(path) - 1:
                    end_clear = here
            value = 100 * min(closest, 20) + min(end_clear, 40)
            if action == intended:
                value += 4
            if action == self.motion:
                value += 2
            return value, closest

        intended_score, intended_close = score(intended)
        if intended_close >= 13:
            return intended
        best_action, best_score = intended, intended_score
        for action in (2, 3, 4, 5):
            value, _close = score(action)
            if value > best_score:
                best_action, best_score = action, value
        return best_action

    def act(self, observation):
        self.decisions += 1
        objects = observation.get("objects", ())
        player = next((o for o in objects if o["category"] == "Player"), None)
        if player is None:
            self.prev_player = None
            return self.last_action

        walls = [(o["x"], o["y"], o["width"], o["height"])
                 for o in objects if o["category"] == "Wall"]
        self._build_maze(walls)
        p = (player["x"], player["y"])
        start = self._nearest_node(p)

        lives_obj = next((o for o in objects if o["category"] == "Lives"), None)
        lives = lives_obj["value"] if lives_obj is not None else None
        if (lives is not None and self.last_lives is not None and
                lives < self.last_lives):
            self.awaiting_respawn = True
            self.death_position = p
            self.prev_player = None
            self.motion = None
            self.prev_ghosts = {}
        self.last_lives = lives
        if self.awaiting_respawn:
            if (self.death_position is not None and
                    self._manhattan(p, self.death_position) > 16):
                self.awaiting_respawn = False
                self.prev_player = None
                self.motion = None
                self.prev_ghosts = {}
            else:
                return self.last_action

        # Infer current movement from observations; identity is unnecessary.
        if self.prev_player is not None:
            dx, dy = p[0] - self.prev_player[0], p[1] - self.prev_player[1]
            if abs(dx) > abs(dy) and dx:
                self.motion = 3 if dx > 0 else 4
            elif dy:
                self.motion = 5 if dy > 0 else 2
        self.prev_player = p

        if start is None:
            # Most likely a clipped tunnel sprite: continue through it.
            return self.motion or self.last_action

        dangerous = []
        current_ghosts = {}
        ghost_states = []
        edible = []
        goals = []
        for o in objects:
            cat = o["category"]
            if cat in NORMAL_GHOSTS:
                gp = (o["x"], o["y"])
                dangerous.append(gp)
                current_ghosts[cat] = gp
                old = self.prev_ghosts.get(cat)
                heading = None
                if old is not None:
                    vx = max(-4, min(4, gp[0] - old[0]))
                    vy = max(-4, min(4, gp[1] - old[1]))
                    if abs(vx) > abs(vy) and vx:
                        heading = 3 if vx > 0 else 4
                    elif vy:
                        heading = 5 if vy > 0 else 2
                ghost_states.append((gp, heading))
            elif cat == "BlueGhost":
                edible.append((o["x"], o["y"]))
            elif cat == "WhiteGhost":
                dangerous.append((o["x"], o["y"]))
            elif cat in ("Pellet", "PowerPellet"):
                site = (o["x"] - 3, o["y"] - 4)
                goals.append((site, -80 if cat == "PowerPellet" else 0))
                if cat == "PowerPellet":
                    self.power_sites.add(site)
            elif cat in FRUIT_VALUE:
                # A visible fruit is fleeting and worth a purposeful detour.
                bonus = min(120, FRUIT_VALUE[cat] // 8)
                goals.append(((o["x"], o["y"]), -bonus))

        self.prev_ghosts = current_ghosts
        nearest = 999
        if dangerous:
            nearest = min(self._manhattan(start, g) for g in dangerous)

        # Frightened ghosts are valuable; favor them while reasonably close.
        for g in edible:
            d = self._manhattan(start, g)
            if d < 45:
                goals.append((g, -max(15, 55 - d)))

        # Do not make food immediately beside a dangerous ghost a destination;
        # routing around it is more valuable than the single pellet.
        if dangerous:
            goals = [(g, c) for g, c in goals
                     if c < 0 or min(self._manhattan(g, h) for h in dangerous) > 23]

        path = self._route(start, goals, dangerous)
        if len(path) >= 2:
            first_delta = (path[1][0] - path[0][0], path[1][1] - path[0][1])
            action = ACTION_FOR_DELTA[first_delta]
            # Request an upcoming turn early.  The game keeps current movement
            # until it reaches the corresponding legal junction.
            for i in range(2, len(path)):
                delta = (path[i][0] - path[i-1][0], path[i][1] - path[i-1][1])
                upcoming = ACTION_FOR_DELTA[delta]
                if upcoming != action:
                    if i <= 4:
                        action = upcoming
                    break

            # With no immediate threat, finish sweeping a corridor instead of
            # reversing whenever the identity of the nearest pellet changes.
            if (self.motion and action == OPPOSITE.get(self.motion) and
                    nearest > 19):
                _endpoint, forward_space = self._ray_endpoint(start, self.motion, 5)
                if forward_space >= 8:
                    action = self.motion
            action = self._safe_override(action, start, ghost_states)
            self.last_action = action
            return action

        # No food may be visible during a transition/flash. Keep moving.
        action = self.motion or self.last_action
        action = self._safe_override(action, start, ghost_states)
        self.last_action = action
        return action

    def explain(self):
        return {"action": self.last_action, "motion": self.motion,
                "maze_nodes": len(self.nodes)}
