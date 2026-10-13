"""A small observation-driven Ms. Pac-Man policy."""

from collections import deque
import math


class Policy:
    STEP = 2
    NX = 81
    NY = 89
    N = NX * NY
    ACTIONS = (2, 3, 5, 4)  # up, right, down, left

    def reset(self):
        self.signature = None
        self.blocked = None
        self.adj = None
        self.food_nodes = {}
        self.prev_xy = None
        self.prev_action = 3
        self.stuck = 0
        self.bad_edges = set()

    def __init__(self):
        self.reset()

    def _make_map(self, walls):
        signature = tuple(sorted((w["x"], w["y"], w["width"], w["height"])
                                 for w in walls))
        if signature == self.signature and self.adj is not None:
            return
        self.signature = signature
        self.food_nodes = {}
        self.bad_edges = set()
        blocked = bytearray(self.N)
        margin = 0
        for w in walls:
            x0 = max(0, (w["x"] - margin + 1) // 2)
            x1 = min(self.NX - 1, (w["x"] + w["width"] + margin) // 2)
            y0 = max(0, (w["y"] - margin + 1) // 2)
            y1 = min(self.NY - 1, (w["y"] + w["height"] + margin) // 2)
            for gy in range(y0, y1 + 1):
                off = gy * self.NX
                for gx in range(x0, x1 + 1):
                    blocked[off + gx] = 1
        for gy in range(self.NY):
            y = gy * 2
            for gx in range(self.NX):
                x = gx * 2
                if x < 4 or x > 156 or y < 4 or y > 172:
                    blocked[gy * self.NX + gx] = 1
        tunnel_rows = []
        for gy in range(self.NY):
            y = gy * 2
            left_closed = any(w["x"] <= 0 < w["x"] + w["width"] and
                              w["y"] <= y < w["y"] + w["height"] for w in walls)
            right_closed = any(w["x"] <= 159 < w["x"] + w["width"] and
                               w["y"] <= y < w["y"] + w["height"] for w in walls)
            li = gy * self.NX + 2
            ri = gy * self.NX + 78
            if not left_closed and not right_closed and not blocked[li] and not blocked[ri]:
                tunnel_rows.append(gy)
        adj = [None] * self.N
        for gy in range(self.NY):
            for gx in range(self.NX):
                n = gy * self.NX + gx
                if blocked[n]:
                    adj[n] = ()
                    continue
                ns = []
                if gy and not blocked[n - self.NX]:
                    ns.append((n - self.NX, 0))
                if gx + 1 < self.NX and not blocked[n + 1]:
                    ns.append((n + 1, 1))
                if gy + 1 < self.NY and not blocked[n + self.NX]:
                    ns.append((n + self.NX, 2))
                if gx and not blocked[n - 1]:
                    ns.append((n - 1, 3))
                adj[n] = tuple(ns)
        for gy in tunnel_rows:
            left = gy * self.NX + 2
            right = gy * self.NX + 78
            adj[left] = adj[left] + ((right, 3),)
            adj[right] = adj[right] + ((left, 1),)
        self.blocked = blocked
        self.adj = adj

    def _nearest_open(self, x, y, radius=8):
        gx = max(0, min(self.NX - 1, int(round(x / 2))))
        gy = max(0, min(self.NY - 1, int(round(y / 2))))
        for r in range(radius + 1):
            best = None
            for yy in range(max(0, gy - r), min(self.NY, gy + r + 1)):
                rem = r - abs(yy - gy)
                xs = (gx - rem, gx + rem) if rem else (gx,)
                for xx in xs:
                    if 0 <= xx < self.NX:
                        n = yy * self.NX + xx
                        if not self.blocked[n]:
                            best = n
                            break
                if best is not None:
                    break
            if best is not None:
                return best
        return None

    def _food_node(self, x, y):
        key = (x, y)
        if key not in self.food_nodes:
            self.food_nodes[key] = self._nearest_open(x, y, 8)
        return self.food_nodes[key]

    def _search(self, start):
        dist = [-1] * self.N
        first = [-1] * self.N
        q = deque([start])
        dist[start] = 0
        while q:
            n = q.popleft()
            nd = dist[n] + 1
            for m, direction in self.adj[n]:
                if (n, direction) in self.bad_edges:
                    continue
                if dist[m] < 0:
                    dist[m] = nd
                    first[m] = direction if n == start else first[n]
                    q.append(m)
        return dist, first

    def _ghost_escape(self, start, ghosts):
        enemies = [(g["x"] + g["width"] / 2.0,
                    g["y"] + g["height"] / 2.0)
                   for g in ghosts if g["category"] in
                   ("Blinky", "Pinky", "Inky", "Sue")]
        if not enemies:
            return None
        x, y = (start % self.NX) * 2, (start // self.NX) * 2
        close = min(math.hypot(x - gx, y - gy) for gx, gy in enemies)
        if close > 30:
            return None
        best_dir, best_score = None, -1e9
        for m, direction in self.adj[start]:
            if (start, direction) in self.bad_edges:
                continue
            mx, my = (m % self.NX) * 2, (m // self.NX) * 2
            nearest = min(math.hypot(mx - gx, my - gy) for gx, gy in enemies)
            room = sum(1 for q, _ in self.adj[m] if q != start)
            score = nearest + 1.5 * room
            if score > best_score:
                best_dir, best_score = direction, score
        if best_dir is not None:
            return self.ACTIONS[best_dir]
        return None

    def act(self, observation):
        objects = observation.get("objects", ())
        walls = [o for o in objects if o.get("category") == "Wall"]
        self._make_map(walls)
        player = next((o for o in objects if o.get("category") == "Player"), None)
        if player is None:
            return self.prev_action
        px = player["x"] + player["width"] // 2
        py = player["y"] + player["height"] // 2
        pos = (px, py)
        if self.prev_xy is not None:
            if pos == self.prev_xy:
                self.stuck += 1
            else:
                self.stuck = 0
        self.prev_xy = pos
        start = self._nearest_open(px, py)
        if start is None:
            return self.prev_action
        if self.stuck >= 4 and self.prev_action in self.ACTIONS:
            self.bad_edges.add((start, self.ACTIONS.index(self.prev_action)))
        dist, first = self._search(start)

        ghosts = [o for o in objects if o.get("category") in
                  ("Blinky", "Pinky", "Inky", "Sue", "BlueGhost", "WhiteGhost")]
        vulnerable = any(g["category"] in ("BlueGhost", "WhiteGhost") for g in ghosts)
        if not vulnerable:
            escape = self._ghost_escape(start, ghosts)
            if escape is not None:
                self.prev_action = escape
                return escape

        targets = []
        fruit_values = {"Cherry": 100, "Strawberry": 200, "Orange": 500,
                        "Pretzel": 700, "Apple": 1000, "Pear": 2000,
                        "Banana": 5000}
        for o in objects:
            cat = o.get("category")
            if cat == "Pellet":
                value = 10.0
            elif cat == "PowerPellet":
                value = 180.0
            elif cat in fruit_values:
                value = float(fruit_values[cat])
            elif cat in ("BlueGhost", "WhiteGhost"):
                value = 700.0
            else:
                continue
            tx = o["x"] + o["width"] // 2
            ty = o["y"] + o["height"] // 2
            node = self._food_node(tx, ty)
            if node is None or dist[node] < 0:
                continue
            cost = dist[node] * 2.0
            utility = value / (cost + 8.0)
            targets.append((utility, dist[node], node))

        if targets:
            _, _, goal = max(targets, key=lambda item: (item[0], -item[1]))
            if dist[goal] > 0:
                direction = first[goal]
                if direction >= 0:
                    action = self.ACTIONS[direction]
                    self.prev_action = action
                    return action

        options = [item for item in self.adj[start]
                   if (start, item[1]) not in self.bad_edges]
        if options:
            direction = max(options, key=lambda item: len(self.adj[item[0]]))[1]
            action = self.ACTIONS[direction]
            self.prev_action = action
            return action
        return self.prev_action
