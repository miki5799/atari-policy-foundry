"""Object-based Frostbite controller."""


class Policy:
    def __init__(self):
        self.vertical = 1              # 1 toward lower rows, -1 toward shore
        self.last_action = 0
        self.last_target = None
        self.complete_count = 0
        self.row = 0
        self.phase = 0
        self.had_player = False
        self.last_lives = None
        self.prev_ice = {}
        self.ice_velocity = {}
        self.prev_hazards = {}
        self.hazard_velocity = {}
        self.fire_used = False
        self.wait_count = 0

    def reset(self):
        self.vertical = 1
        self.last_action = 0
        self.last_target = None
        self.complete_count = 0
        self.row = 0
        self.phase = 0
        self.had_player = False
        self.last_lives = None
        self.prev_ice = {}
        self.ice_velocity = {}
        self.prev_hazards = {}
        self.hazard_velocity = {}
        self.fire_used = False
        self.wait_count = 0

    @staticmethod
    def _objects(observation, category):
        return [o for o in observation.get("objects", ())
                if o.get("category") == category]

    @staticmethod
    def _median(values):
        values = sorted(values)
        return values[len(values) // 2]

    def _update_motion(self, observation):
        current_ice = {}
        current_hazards = {}
        for obj in observation.get("objects", ()):
            category = obj.get("category")
            if category in ("IceWhite", "IceBlue") and obj.get("width", 0) >= 8:
                current_ice.setdefault(obj["y"], []).append(
                    obj["x"] + obj["width"] / 2)
            elif category in ("SnowGoose", "Crab", "Clam"):
                key = (category, obj["y"])
                current_hazards.setdefault(key, []).append(
                    obj["x"] + obj["width"] / 2)

        for y, positions in current_ice.items():
            previous = self.prev_ice.get(y, ())
            differences = []
            for x in positions:
                if previous:
                    dx = min((x - old for old in previous), key=lambda d: abs(d))
                    if abs(dx) <= 3:
                        differences.append(dx)
            if differences:
                velocity = self._median(differences)
                if velocity:
                    self.ice_velocity[y] = velocity

        for key, positions in current_hazards.items():
            previous = self.prev_hazards.get(key, ())
            differences = []
            for x in positions:
                if previous:
                    dx = min((x - old for old in previous), key=lambda d: abs(d))
                    if abs(dx) <= 4:
                        differences.append(dx)
            if differences:
                velocity = self._median(differences)
                if velocity:
                    self.hazard_velocity[key] = velocity

        self.prev_ice = current_ice
        self.prev_hazards = current_hazards

    def act(self, observation):
        players = self._objects(observation, "Player")
        if not players:
            self.had_player = False
            self.last_action = 0
            return 0

        player = players[0]
        px = player["x"] + player["width"] / 2
        py = player["y"]

        lives = None
        for obj in observation.get("objects", ()):
            if obj.get("category") == "Lives":
                lives = obj.get("value")
                break

        # A jump lasts eight decisions at the public action repeat.  Track its
        # destination explicitly: the visual arc crosses other rows' y values
        # well before Bailey has actually landed there.
        if (not self.had_player or
                (lives != self.last_lives and py <= 57)):
            self.row = 0
            self.phase = 0
            self.vertical = 1
            self.prev_ice = {}
            self.prev_hazards = {}
            self.fire_used = False
            self.wait_count = 0
        elif self.phase >= 8:
            self.row += self.vertical
            self.phase = 0
            if self.row >= 4:
                self.row = 4
                self.vertical = -1
            elif self.row <= 0:
                self.row = 0
                self.vertical = 1
        self.had_player = True
        self.last_lives = lives
        self._update_motion(observation)

        progress = 0
        for obj in observation.get("objects", ()):
            if obj.get("category") == "IglooProgress":
                progress = obj.get("value", 0)
                break

        # Once the door exists, finish the trip to the upper shore, walk to
        # the doorway on its right side, and jump in.
        finishing = progress >= 16
        if finishing:
            # A top-row launch from the left cannot reach the doorway in one
            # arc and gives the bear time to catch Bailey.  Take another
            # circuit so the finishing bias can move the launch point right.
            if self.phase == 0:
                self.vertical = 1 if self.row == 1 and px < 96 else -1
            repositioning = self.row == 1 and self.vertical > 0
            if self.row <= 1 and not repositioning:
                self.last_target = (126, 56)
                if px < 126:
                    self.last_action = 6
                elif px > 126:
                    self.last_action = 7
                else:
                    self.last_action = 2
                self.complete_count += 1
                if self.row == 1 or self.last_action == 2:
                    self.phase += 1
                return self.last_action
        self.complete_count = 0

        if self.vertical > 0:
            action_mid, action_right, action_left = 5, 8, 9
        else:
            action_mid, action_right, action_left = 2, 6, 7
        next_row = self.row + self.vertical
        target_y = (None, 98, 122, 147, 172)[next_row]

        target_x = px
        need_fire = False
        if target_y is not None:
            ice = [o for o in observation.get("objects", ())
                   if o.get("category") in ("IceWhite", "IceBlue")
                   and o.get("y") == target_y]
            hazards = [o for o in observation.get("objects", ())
                       if o.get("category") in ("SnowGoose", "Crab", "Clam")
                       and abs((o.get("y", 0) + o.get("height", 0) / 2)
                               - (target_y - 11)) < 9]
            next_y = None
            next_ice = []
            next_hazards = []
            future_row = self.row + 2 * self.vertical
            if 1 <= future_row <= 4:
                next_y = (None, 98, 122, 147, 172)[future_row]
                next_ice = [o for o in observation.get("objects", ())
                            if o.get("category") in ("IceWhite", "IceBlue")
                            and o.get("y") == next_y and o.get("width", 0) >= 8]
                next_hazards = [o for o in observation.get("objects", ())
                                if o.get("category") in ("SnowGoose", "Crab", "Clam")
                                and abs((o.get("y", 0) + o.get("height", 0) / 2)
                                        - (next_y - 11)) < 9]
            candidates = []
            remaining = max(1, 8 - self.phase)
            floe_velocity = self.ice_velocity.get(target_y, 0)
            for floe in ice:
                if floe["width"] < 8:
                    continue
                left = floe["x"] + 4
                right = floe["x"] + floe["width"] - 4
                if right < left:
                    left = right = floe["x"] + floe["width"] / 2
                points = (left, (left + right) / 2, right)
                for point in points:
                    projected = point + floe_velocity * remaining
                    distance = abs(projected - px)
                    excess = max(0, distance - 2.2 * remaining)
                    risk = 0
                    for hazard in hazards:
                        key = (hazard["category"], hazard["y"])
                        velocity = self.hazard_velocity.get(key, 0)
                        hx = (hazard["x"] + hazard["width"] / 2 +
                              velocity * remaining)
                        separation = abs(projected - hx)
                        if separation < 9:
                            risk += 500 + (9 - separation) * 250

                    lookahead = 0
                    if next_ice:
                        horizon = remaining + 8
                        next_velocity = self.ice_velocity.get(next_y, 0)
                        best_next = None
                        for later in next_ice:
                            lo = later["x"] + 4
                            hi = later["x"] + later["width"] - 4
                            for later_point in (lo, (lo + hi) / 2, hi):
                                later_projected = later_point + next_velocity * horizon
                                gap = abs(later_projected - projected)
                                later_risk = 0
                                for hazard in next_hazards:
                                    key = (hazard["category"], hazard["y"])
                                    velocity = self.hazard_velocity.get(key, 0)
                                    hx = (hazard["x"] + hazard["width"] / 2 +
                                          velocity * horizon)
                                    separation = abs(later_projected - hx)
                                    if separation < 9:
                                        later_risk += 500 + (9 - separation) * 250
                                later_excess = max(0, gap - 17.6)
                                value = (later_excess * later_excess * 50 +
                                         later_risk + gap * .1)
                                if best_next is None or value < best_next:
                                    best_next = value
                        if best_next is not None:
                            lookahead = best_next
                    if finishing:
                        desired = 105 + (4 - self.row) * 7
                        local_cost = abs(projected - desired) * 2
                    else:
                        local_cost = distance
                    score = local_cost + excess * excess * 50 + risk + lookahead
                    candidates.append((score, distance, projected, excess, risk))
            if candidates:
                candidates.sort()
                target_x = candidates[0][2]
                need_fire = (self.phase == 0 and
                             (candidates[0][3] > 4 or candidates[0][4] > 0))

        self.last_target = (target_x, target_y)
        # When the adjacent row has no reachable landing, stay aboard the
        # current floe until another one approaches.  A brief correction every
        # four decisions approximately matches the floe's half-pixel drift.
        if self.phase != 0:
            self.wait_count = 0
        if need_fire and self.phase == 0 and self.row > 0 and self.wait_count < 32:
            current_y = (None, 98, 122, 147, 172)[self.row]
            drift = self.ice_velocity.get(current_y, 0)
            self.wait_count += 1
            action = (3 if drift > 0 else 4) if self.wait_count % 4 == 1 else 0
            self.last_action = action
            return action
        if not need_fire:
            self.wait_count = 0
        if target_x > px + 1.5:
            action = action_right
        elif target_x < px - 1.5:
            action = action_left
        else:
            action = action_mid
        if need_fire and not self.fire_used:
            action = {2: 10, 6: 14, 7: 15, 5: 13, 8: 16, 9: 17}[action]
            self.fire_used = True
            self.last_action = action
            return action
        self.fire_used = False
        self.last_action = action
        self.phase += 1
        return action

    def explain(self):
        return {"vertical": self.vertical, "target": self.last_target,
                "action": self.last_action}
