"""Object based Ms. Pac-Man controller.

The maze is reconstructed from the public wall rectangles.  Planning happens
in player-sprite coordinates, which avoids depending on a particular maze.
"""

from collections import deque
from heapq import heappop, heappush


class Policy:
    W = 151
    H = 167
    DIRS = ((-1, 0, 4), (1, 0, 3), (0, -1, 2), (0, 1, 5))
    BAD = frozenset(("Blinky", "Pinky", "Inky", "Sue", "WhiteGhost"))
    FRUIT = frozenset(("Cherry", "Strawberry", "Orange", "Pretzel",
                       "Apple", "Pear", "Banana"))

    def __init__(self):
        self.reset()

    def reset(self):
        self.wall_key = None
        self.open = None
        self.neighbors = None
        self.last_pos = None
        self.motion = (0, 0)
        self.last_action = 4
        self.still = 0
        self.last_lives = None
        self.danger = None
        self.danger_step = -99
        self.escape_action = None
        self.escape_until = -1
        self.heading = (-1, 0)
        self.target = None
        self.target_age = 0
        self.best_target_dist = 9999
        self.bad_age = 0
        self.frightened_seen = False
        self.post_power = 0
        self.respawn_pending = False

    @staticmethod
    def _groups(obs):
        groups = {}
        for obj in obs.get("objects", ()):
            groups.setdefault(obj["category"], []).append(obj)
        return groups

    def _make_map(self, walls):
        key = tuple((o["x"], o["y"], o["width"], o["height"])
                    for o in walls)
        if key == self.wall_key:
            return
        self.wall_key = key

        # Integral image of displayed wall pixels.  A one-pixel safety border
        # around the 10x10 player matches the console's turning/collision lanes.
        pix = [[0] * 161 for _ in range(177)]
        for o in walls:
            x0 = max(0, o["x"])
            y0 = max(0, o["y"])
            x1 = min(160, x0 + o["width"])
            y1 = min(176, y0 + o["height"])
            for y in range(y0, y1):
                row = pix[y]
                for x in range(x0, x1):
                    row[x] = 1
        ii = [[0] * 161 for _ in range(177)]
        for y in range(176):
            run = 0
            dst = ii[y + 1]
            prev = ii[y]
            src = pix[y]
            for x in range(160):
                run += src[x]
                dst[x + 1] = prev[x + 1] + run

        opened = bytearray(self.W * self.H)
        for y in range(self.H):
            # Sprite plus margin: [x-1,x+10] x [y-1,y+10].
            ya = max(0, y - 1)
            yb = min(176, y + 11)
            for x in range(self.W):
                xa = max(0, x - 1)
                xb = min(160, x + 11)
                area = ii[yb][xb] - ii[ya][xb] - ii[yb][xa] + ii[ya][xa]
                if area == 0:
                    opened[y * self.W + x] = 1
        self.open = opened

        neighbors = [[] for _ in range(self.W * self.H)]
        for y in range(self.H):
            for x in range(self.W):
                n = y * self.W + x
                if not opened[n]:
                    continue
                if x and opened[n - 1]:
                    neighbors[n].append((n - 1, 4))
                if x + 1 < self.W and opened[n + 1]:
                    neighbors[n].append((n + 1, 3))
                if y and opened[n - self.W]:
                    neighbors[n].append((n - self.W, 2))
                if y + 1 < self.H and opened[n + self.W]:
                    neighbors[n].append((n + self.W, 5))
        self.neighbors = neighbors
        self.danger = None

    def _nearest_open(self, x, y, radius=9):
        x = min(self.W - 1, max(0, int(x)))
        y = min(self.H - 1, max(0, int(y)))
        best = None
        for r in range(radius + 1):
            for dy in range(-r, r + 1):
                dx = r - abs(dy)
                for xx in ({x - dx, x + dx} if dx else {x}):
                    yy = y + dy
                    if 0 <= xx < self.W and 0 <= yy < self.H:
                        n = yy * self.W + xx
                        if self.open[n]:
                            return n
        return best

    def _danger_map(self, ghosts):
        size = self.W * self.H
        dist = [-1] * size
        q = deque()
        for g in ghosts:
            n = self._nearest_open(g["x"], g["y"], 12)
            if n is not None and dist[n] < 0:
                dist[n] = 0
                q.append(n)
        while q:
            n = q.popleft()
            nd = dist[n] + 1
            for m, _ in self.neighbors[n]:
                if dist[m] < 0:
                    dist[m] = nd
                    q.append(m)
        self.danger = dist

    def _goals(self, objects, categories, radius=0):
        goals = bytearray(self.W * self.H)
        count = 0
        for cat in categories:
            for o in objects.get(cat, ()):
                # Align the center of the 10x10 player with the object center.
                x = o["x"] + o["width"] // 2 - 5
                y = o["y"] + o["height"] // 2 - 5
                # Real corridor objects align exactly (occasionally by one or
                # two pixels while blinking/moving).  A wider projection maps
                # pellets enclosed by a wall rectangle onto a nearby corridor
                # and creates phantom goals after that corridor is cleared.
                n = self._nearest_open(x, y, radius)
                if n is not None and not goals[n]:
                    goals[n] = 1
                    count += 1
        return goals, count

    def _plan(self, start, goals, use_danger=True):
        if start is None or not self.open[start]:
            return None
        danger = self.danger if use_danger else None
        inf = 10 ** 12
        best = {start: 0}
        heap = [(0, 0, start, 0)]
        serial = 0
        # Goals at the exact current pixel can remain visible until movement
        # crosses their center; do not let them turn into a permanent NOOP.
        skip_start = bool(goals[start])
        while heap:
            cost, _, n, first = heappop(heap)
            if cost != best.get(n):
                continue
            if goals[n] and (n != start or not skip_start):
                return first
            for m, action in self.neighbors[n]:
                step = 1
                if danger is not None:
                    d = danger[m]
                    if 0 <= d <= 8:
                        step += 800
                    elif d <= 15:
                        step += 80
                    elif d <= 25:
                        step += 15
                    elif d <= 38:
                        step += 3
                # Slightly prefer preserving momentum; it makes turns robust
                # under sticky actions without overwhelming safety costs.
                if n == start and action != self.last_action:
                    step += 1
                nc = cost + step
                if nc < best.get(m, inf):
                    best[m] = nc
                    serial += 1
                    heappush(heap, (nc, serial, m, action if n == start else first))
        return None

    def _escape(self, start):
        if start is None:
            return self.last_action
        candidates = []
        reverse = {2: 5, 5: 2, 3: 4, 4: 3}.get(self.last_action)
        for m, action in self.neighbors[start]:
            d = self.danger[m] if self.danger is not None else 999
            score = d * 20
            if action == self.last_action:
                score += 8
            if action == reverse:
                score -= 2
            candidates.append((score, action))
        return max(candidates)[1] if candidates else self.last_action

    def _escape_lookahead(self, start, horizon=48):
        """Choose the corridor branch with the best distant safe space."""
        if start is None or self.danger is None:
            return self._escape(start)
        choices = []
        for first_node, first_action in self.neighbors[start]:
            q = deque(((first_node, 1),))
            seen = {start: 0, first_node: 1}
            best_score = -10 ** 9
            while q:
                n, depth = q.popleft()
                gd = self.danger[n]
                if gd >= 0:
                    # Prefer genuinely remote endpoints and paths that retain
                    # more than one continuation (dead-end traps score poorly).
                    score = gd * 10 + min(depth, 36) + min(2, len(self.neighbors[n])) * 8
                    if depth >= 18 and score > best_score:
                        best_score = score
                if depth >= horizon or (0 <= gd <= 7):
                    continue
                for m, _ in self.neighbors[n]:
                    nd = depth + 1
                    if nd < seen.get(m, 10 ** 9):
                        seen[m] = nd
                        q.append((m, nd))
            if first_action == self.last_action:
                best_score += 5
            choices.append((best_score, first_action))
        return max(choices)[1] if choices else self.last_action

    @staticmethod
    def _center(obj):
        return (obj["x"] + obj["width"] / 2,
                obj["y"] + obj["height"] / 2)

    def act(self, observation):
        objects = self._groups(observation)
        players = objects.get("Player", ())
        if not players:
            return self.last_action
        p = players[0]
        pos = (p["x"], p["y"])
        x, y = self._center(p)
        self._make_map(objects.get("Wall", ()))
        lives_objects = objects.get("Lives", ())
        lives = lives_objects[0]["value"] if lives_objects else None
        if (self.last_lives is not None and lives is not None and
                lives < self.last_lives):
            self.respawn_pending = True
        self.last_lives = lives
        if self.last_pos is not None:
            dx, dy = pos[0] - self.last_pos[0], pos[1] - self.last_pos[1]
            if abs(dx) > 12 or abs(dy) > 12:
                if self.respawn_pending:
                    self.heading = (-1, 0)
                    self.target = None
                    self.respawn_pending = False
                elif not (abs(dx) > 100 and abs(dy) < 5):
                    self.target = None
                self.still = 0
            elif abs(dx) > abs(dy) and dx:
                self.heading = (1 if dx > 0 else -1, 0)
                self.still = 0
            elif dy:
                self.heading = (0, 1 if dy > 0 else -1)
                self.still = 0
            else:
                self.still += 1
        self.last_pos = pos

        bad = [g for cat in self.BAD for g in objects.get(cat, ())]
        blue = objects.get("BlueGhost", [])
        white = objects.get("WhiteGhost", [])
        powers = objects.get("PowerPellet", [])
        fruit = [o for cat in self.FRUIT for o in objects.get(cat, ())]
        pellets = objects.get("Pellet", [])
        if blue or white:
            self.frightened_seen = True
            self.post_power = 0
        elif self.frightened_seen:
            self.frightened_seen = False
            self.post_power = 12
        elif self.post_power:
            self.post_power -= 1
        start = self._nearest_open(pos[0], pos[1], 5)
        if bad:
            self._danger_map(bad)
        else:
            self.danger = None

        available = {tuple(self._center(o))
                     for o in pellets + powers + blue + fruit}
        if self.target not in available:
            self.target = None
        if self.target is not None:
            d = abs(self.target[0] - x) + abs(self.target[1] - y)
            self.target_age += 1
            if d + 2 < self.best_target_dist:
                self.best_target_dist = d
                self.bad_age = 0
            else:
                self.bad_age += 1
            if self.target_age > 45 or self.bad_age > 16:
                self.target = None

        euclid_danger = 999
        for ghost in bad:
            gx, gy = self._center(ghost)
            euclid_danger = min(euclid_danger, abs(gx - x) + abs(gy - y))
        preferred = None
        if blue:
            preferred = blue
        elif fruit:
            preferred = fruit
        elif powers and euclid_danger < 90:
            preferred = powers
        elif self.target is None:
            preferred = pellets + powers
        if preferred:
            self.target = min((self._center(o) for o in preferred),
                              key=lambda q: abs(q[0] - x) + abs(q[1] - y))
            self.target_age = self.bad_age = 0
            self.best_target_dist = (abs(self.target[0] - x) +
                                     abs(self.target[1] - y))

        graph_danger = (self.danger[start] if self.danger is not None and
                        start is not None else 999)
        step = observation.get("episode_step", 0)
        escape_radius = 31
        if 0 <= graph_danger < escape_radius:
            action = self._escape(start)
        else:
            tx, ty = self.target if self.target is not None else (80, 88)
            hx, hy = self.heading
            if hx:
                if abs(ty - y) > 3:
                    action = 5 if ty > y else 2
                else:
                    action = 3 if tx > x else 4
            else:
                if abs(tx - x) > 3:
                    action = 3 if tx > x else 4
                else:
                    action = 5 if ty > y else 2

        if self.still >= 3:
            action = {2: 3, 3: 5, 5: 4, 4: 2}.get(self.last_action, 4)
            if self.still >= 6:
                action = {2: 5, 5: 2, 3: 4, 4: 3}.get(self.last_action, 4)
            if self.still >= 8:
                self.still = 0
                self.target = None
        self.last_action = action
        return action
