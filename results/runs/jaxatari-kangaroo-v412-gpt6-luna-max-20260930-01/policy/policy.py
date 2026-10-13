"""Observation-only return controller for Kangaroo."""


def _objects(obs, category):
    return [o for o in obs.get("objects", ()) if o.get("category") == category]


def _hud(obs, category, default=0):
    for o in obs.get("objects", ()):
        if o.get("category") == category and o.get("hud"):
            return o.get("value", default)
    return default


def _interval_gap(a0, a1, b0, b1):
    return max(0, b0 - a1, a0 - b1)


class Policy:
    def reset(self):
        self.climb = None
        self.jump = None
        self.last_lives = None
        self.last_projectiles = {}
        self.dodge_timer = 0
        self.dodge_action = None
        self.fire_next = True

    def _pulse(self, action):
        if self.fire_next:
            self.fire_next = False
            return action + "FIRE" if action != "NOOP" else "FIRE"
        self.fire_next = True
        return action

    def _floor_groups(self, platforms):
        groups = []
        for p in sorted(platforms, key=lambda q: q["y"]):
            if groups and abs(groups[-1]["y"] - p["y"]) <= 3:
                groups[-1]["parts"].append(p)
                groups[-1]["y"] = round(sum(x["y"] for x in groups[-1]["parts"]) / len(groups[-1]["parts"]))
            else:
                groups.append({"y": p["y"], "parts": [p]})
        return groups

    def _edge_graph(self, groups, ladders):
        edges = {i: [] for i in range(len(groups))}
        for lower_i in range(1, len(groups)):
            upper_i = lower_i - 1
            upper, lower = groups[upper_i], groups[lower_i]
            upper_y, lower_y = upper["y"], lower["y"]
            ladder_xs = []
            for ladder in ladders:
                ly = ladder["y"]
                ly2 = ly + ladder["height"]
                if ly < lower_y and ly2 > upper_y:
                    ladder_xs.append(ladder["x"] + ladder["width"] / 2)
            if ladder_xs:
                cx = min(ladder_xs, key=lambda x: abs(x - 80))
                edges[lower_i].append({"to": upper_i, "kind": "ladder", "x": cx})
                edges[upper_i].append({"to": lower_i, "kind": "ladder", "x": cx})
                continue
            if lower_y - upper_y > 32:
                continue
            pairs = []
            for src in lower["parts"]:
                for dst in upper["parts"]:
                    gap = _interval_gap(src["x"], src["x"] + src["width"],
                                        dst["x"], dst["x"] + dst["width"])
                    if gap <= 36:
                        pairs.append((src, dst, gap))
            if pairs:
                edges[lower_i].append({"to": upper_i, "kind": "jump", "pairs": pairs})
                edges[upper_i].append({"to": lower_i, "kind": "jump", "pairs": pairs})
        return edges

    def _distances(self, goal, edges):
        distance = {goal: 0}
        queue = [goal]
        for node in queue:
            for edge in edges.get(node, ()):
                nxt = edge["to"]
                if nxt not in distance:
                    distance[nxt] = distance[node] + 1
                    queue.append(nxt)
        return distance

    def _current_group(self, groups, player):
        feet = player["y"] + player["height"]
        px0, px1 = player["x"], player["x"] + player["width"]
        def score(i):
            group = groups[i]
            vertical = abs(group["y"] - feet)
            horizontal = min(_interval_gap(px0, px1, p["x"], p["x"] + p["width"])
                             for p in group["parts"])
            return vertical + min(horizontal, 24) * 0.20
        return min(range(len(groups)), key=score)

    def _jump_pair(self, edge, player):
        px0, px1 = player["x"], player["x"] + player["width"]
        choices = []
        for src, dst, gap in edge["pairs"]:
            source_distance = _interval_gap(px0, px1, src["x"], src["x"] + src["width"])
            choices.append((source_distance + gap, source_distance, src, dst))
        _, _, src, dst = min(choices, key=lambda row: (row[0], row[1]))
        return src, dst

    def _route_action(self, observation, player):
        platforms = [o for o in _objects(observation, "Platform") if o.get("width", 0) > 0]
        ladders = [o for o in _objects(observation, "Ladder") if o.get("height", 0) > 0]
        children = _objects(observation, "Child")
        px = player["x"] + player["width"] / 2
        feet = player["y"] + player["height"]

        if self.climb is not None:
            target_y = self.climb["target_y"]
            if abs(feet - target_y) <= 2:
                self.climb = None
            elif feet < target_y - 2:
                return "NOOP"
            else:
                return "UP"

        if self.jump is not None:
            j = self.jump
            tx0, tx1 = j["target_x"], j["target_x"] + j["target_width"]
            px0, px1 = player["x"], player["x"] + player["width"]
            overlap = px1 >= tx0 and px0 <= tx1
            if j["phase"] == "settle":
                if overlap and abs(feet - j["target_y"]) <= 2:
                    self.jump = None
                elif j["settle_steps"] < 14:
                    j["settle_steps"] += 1
                    return "NOOP"
                else:
                    self.jump = None
            elif overlap and abs(feet - j["target_y"]) <= 2:
                self.jump = None
            elif overlap and feet < j["target_y"] - 2:
                j["phase"] = "settle"
                j["settle_steps"] = 0
                return "NOOP"
            elif j["steps"] >= 48:
                j["phase"] = "settle"
                j["settle_steps"] = 0
                return "NOOP"
            else:
                j["steps"] += 1
                return "UPRIGHT" if j["direction"] > 0 else "UPLEFT" if j["direction"] < 0 else "UP"

        if not platforms:
            goal_x = children[0]["x"] + children[0]["width"] / 2 if children else 128
            return "RIGHT" if goal_x > px + 3 else "LEFT" if goal_x < px - 3 else "NOOP"

        groups = self._floor_groups(platforms)
        current = self._current_group(groups, player)
        child = children[0] if children else None
        goal_y = child["y"] + child["height"] if child else groups[0]["y"]
        goal = min(range(len(groups)), key=lambda i: abs(groups[i]["y"] - goal_y))
        goal_x = child["x"] + child["width"] / 2 if child else 128
        if current == goal:
            return "RIGHT" if goal_x > px + 3 else "LEFT" if goal_x < px - 3 else "NOOP"

        edges = self._edge_graph(groups, ladders)
        distances = self._distances(goal, edges)
        options = [edge for edge in edges.get(current, ())
                   if distances.get(edge["to"], 999) < distances.get(current, 999)]
        if not options:
            return "RIGHT" if goal_x > px else "LEFT" if goal_x < px else "UP"
        edge = min(options, key=lambda item: distances.get(item["to"], 999))

        if edge["kind"] == "ladder":
            cx = edge["x"]
            if abs(px - cx) <= 3:
                self.climb = {"target_y": groups[edge["to"]]["y"]}
                return "UP"
            return "RIGHT" if cx > px else "LEFT"

        source, target = self._jump_pair(edge, player)
        sx0, sx1 = source["x"], source["x"] + source["width"]
        tx0, tx1 = target["x"], target["x"] + target["width"]
        player_left = player["x"]
        player_right = player_left + player["width"]
        target_overlap = player_right > tx0 and player_left < tx1

        if tx0 >= sx1:
            direction = 1
        elif tx1 <= sx0:
            direction = -1
        elif target_overlap:
            target_center = (tx0 + tx1) / 2
            direction = 1 if target_center > px + 2 else -1 if target_center < px - 2 else 0
        else:
            direction = 1 if (tx0 + tx1) / 2 > px else -1

        source_overlap = player_right > sx0 and player_left < sx1
        if not source_overlap:
            if player_right <= sx0:
                return "RIGHT"
            if player_left >= sx1:
                return "LEFT"

        if not target_overlap and direction > 0:
            takeoff = sx1 - player["width"] + 1
            if player_left < takeoff:
                return "RIGHT"
        elif not target_overlap and direction < 0:
            takeoff = sx0 - 1
            if player_left > takeoff:
                return "LEFT"

        self.jump = {
            "target_y": groups[edge["to"]]["y"],
            "target_x": tx0,
            "target_width": target["width"],
            "direction": direction,
            "phase": "leap",
            "steps": 0,
            "settle_steps": 0,
        }
        return "UPRIGHT" if direction > 0 else "UPLEFT" if direction < 0 else "UP"

    def _projectile_danger(self, obs, player, route_dx):
        px, py = player["x"], player["y"]
        pw, ph = player["width"], player["height"]
        current = {}
        candidates = []
        for category in ("ThrownCoconut", "FallingCoconut"):
            objs = _objects(obs, category)
            old = self.last_projectiles.get(category, ())
            for obj in objs:
                x, y = obj["x"], obj["y"]
                old_x = None
                if old:
                    prior = min(old, key=lambda v: abs(v[0] - x) + abs(v[1] - y))
                    if abs(prior[0] - x) + abs(prior[1] - y) < 40:
                        old_x = prior[0]
                current.setdefault(category, []).append((x, y))
                if category == "ThrownCoconut":
                    vertical = y <= py + ph + 5 and y + obj["height"] >= py - 5
                    gap = max(0, x - (px + pw), px - (x + obj["width"]))
                    if vertical and gap <= 25:
                        candidates.append((gap, category, obj))
                else:
                    same_x = abs((x + obj["width"] / 2) - (px + pw / 2)) <= 15
                    near_y = py - 14 <= y + obj["height"] and y <= py + ph + 12
                    if same_x and near_y:
                        candidates.append((abs(x - px), category, obj))
        self.last_projectiles = current
        if not candidates:
            return None
        _, category, obj = min(candidates, key=lambda v: v[0])
        if route_dx:
            dodge_dx = route_dx
        elif obj["x"] + obj.get("width", 0) / 2 >= px + pw / 2:
            dodge_dx = -1
        else:
            dodge_dx = 1
        if category == "ThrownCoconut":
            if obj["y"] + obj.get("height", 0) > py + ph * 0.55:
                return "UPLEFT" if dodge_dx < 0 else "UPRIGHT"
            return "DOWNLEFT" if dodge_dx < 0 else "DOWNRIGHT"
        if obj["x"] + obj.get("width", 0) / 2 >= px + pw / 2:
            return "DOWNLEFT"
        return "DOWNRIGHT"

    def act(self, observation):
        players = _objects(observation, "Player")
        if not players:
            return self._pulse("NOOP")
        player = players[0]
        lives = _hud(observation, "Lives", 0)
        if self.last_lives is not None and lives < self.last_lives:
            self.climb = None
            self.jump = None
            self.dodge_timer = 0
            self.dodge_action = None
            self.last_projectiles = {}
        self.last_lives = lives

        action = self._route_action(observation, player)
        route_dx = -1 if "LEFT" in action else 1 if "RIGHT" in action else 0
        danger = self._projectile_danger(observation, player, route_dx)
        if danger is not None:
            self.dodge_timer = max(self.dodge_timer, 3)
            self.dodge_action = danger
            return danger
        if self.dodge_timer > 0:
            self.dodge_timer -= 1
            return self.dodge_action or ("UPLEFT" if route_dx < 0 else "UPRIGHT" if route_dx > 0 else "UP")
        self.dodge_action = None
        return self._pulse(action)


def make_policy():
    return Policy()
