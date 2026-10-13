"""Two-jump object controller for JAXAtari Frostbite."""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.direction = 1
        self.target_row = 0
        self.last_progress = 0
        self.last_lives = None
        self.last_y = 56
        self.armed = False
        self.target_age = 0
        self.previous_motion = {}
        self.velocity = {}

    @staticmethod
    def _hud(objects, category, default=0):
        for obj in objects:
            if obj["category"] == category:
                return obj["value"]
        return default

    def _update_motion(self, objects):
        current = {}
        for obj in objects:
            category = obj["category"]
            if category in ("SnowGoose", "Crab", "Clam"):
                current.setdefault(("h", obj["y"]), []).append(
                    obj["x"] + obj["width"] / 2)
            elif category == "Fish":
                current.setdefault(("f", obj["y"]), []).append(
                    obj["x"] + obj["width"] / 2)
            elif category in ("IceWhite", "IceBlue") and obj["width"] >= 20:
                current.setdefault(("i", obj["y"]), []).append(
                    obj["x"] + obj["width"] / 2)
        for key, values in current.items():
            values.sort()
            old = self.previous_motion.get(key, ())
            changes = []
            for value in values:
                if old:
                    change = min((value - prior for prior in old), key=abs)
                    if abs(change) <= 3:
                        changes.append(change)
            if changes:
                change = sum(changes) / len(changes)
                previous = self.velocity.get(key, change)
                self.velocity[key] = 0.7 * previous + 0.3 * change
        self.previous_motion = current

    def _project(self, objects, row, horizon):
        row_y = (98, 122, 147, 172)[row]
        ice_speed = self.velocity.get(("i", row_y), 0)
        hazard_speed = self.velocity.get(("h", row_y - 15), 0)
        fish_speed = self.velocity.get(("f", row_y - 15), 0)
        points = []
        for obj in objects:
            if (obj["category"] in ("IceWhite", "IceBlue") and
                    obj["y"] == row_y and obj["width"] >= 16):
                center = obj["x"] + obj["width"] / 2
                offsets = (0,) if obj["width"] < 22 else (-6, 0, 6)
                for offset in offsets:
                    points.append((center + offset + ice_speed * horizon) % 160)
        hazards = []
        fish = []
        for obj in objects:
            if (obj["category"] in ("SnowGoose", "Crab", "Clam") and
                    abs(obj["y"] - (row_y - 15)) < 8):
                center = obj["x"] + obj["width"] / 2
                hazards.append((center + hazard_speed * horizon) % 160)
            elif obj["category"] == "Fish" and abs(obj["y"] - (row_y - 15)) < 8:
                center = obj["x"] + obj["width"] / 2
                fish.append((center + fish_speed * horizon) % 160)
        return points, hazards, fish

    @staticmethod
    def _clearance(point, hazards):
        return min((min(abs(point - hazard),
                        abs(point - hazard + 160),
                        abs(point - hazard - 160)) for hazard in hazards),
                   default=80)

    def act(self, observation):
        objects = observation["objects"]
        player = next((o for o in objects if o["category"] == "Player"), None)
        if player is None:
            return 0
        self._update_motion(objects)
        progress = self._hud(objects, "IglooProgress")
        lives = self._hud(objects, "Lives", 3)
        x, y = player["x"], player["y"]
        changed = False

        if progress < self.last_progress:
            self.direction, self.target_row, self.armed = 1, 0, False
            changed = True
        if self.last_lives is not None and lives < self.last_lives and y < 75:
            self.direction, self.target_row, self.armed = 1, 0, False
            changed = True

        if progress > self.last_progress:
            changed = True
            if self.direction > 0:
                if self.target_row == 3:
                    self.direction, self.target_row, self.armed = -1, 2, False
                else:
                    self.target_row += 1
            else:
                if self.target_row == 0:
                    if progress >= 16:
                        self.target_row = -1
                    else:
                        self.direction, self.target_row = 1, 1
                    self.armed = False
                else:
                    self.target_row -= 1

        # Blue-row landings after a lost life do not change the HUD.
        baselines = (84, 109, 134, 159)
        if self.target_row >= 0:
            base = baselines[self.target_row]
            if self.direction > 0:
                if y >= base - 1 and self.last_y < y and progress == self.last_progress:
                    changed = True
                    if self.target_row == 3:
                        self.direction, self.target_row, self.armed = -1, 2, False
                    else:
                        self.target_row += 1
            else:
                if y < base - 3:
                    self.armed = True
                if self.armed and y >= base - 1 and self.last_y < y and progress == self.last_progress:
                    changed = True
                    if self.target_row == 0:
                        if progress >= 16:
                            self.target_row = -1
                        else:
                            self.direction, self.target_row = 1, 1
                    else:
                        self.target_row -= 1
                    self.armed = False
        if changed:
            self.target_age = 0

        px = x + player["width"] / 2
        if self.target_row < 0:
            goal_x = 128
            vertical = -1
        else:
            eta = max(1, 8 - self.target_age)
            first_points, first_hazards, first_fish = self._project(
                objects, self.target_row, eta)
            if self.direction > 0:
                second_row = self.target_row + 1 if self.target_row < 3 else 2
            else:
                second_row = self.target_row - 1 if self.target_row > 0 else 1
            second_points, second_hazards, unused_fish = self._project(
                objects, second_row, eta + 8)
            routes = []
            for point in first_points:
                first_distance = abs(point - px)
                first_reach = max(0, first_distance - (1.75 * eta + 4))
                first_risk = max(0, 10 - self._clearance(point, first_hazards))
                if second_points:
                    second_cost = min(
                        max(0, abs(second - point) - 20) * 120 +
                        max(0, 10 - self._clearance(second, second_hazards)) * 80
                        for second in second_points)
                else:
                    second_cost = 0
                cost = first_reach * 160 + first_risk * 200 + second_cost
                cost += first_distance * 0.15
                if first_fish:
                    cost -= max(0, 12 - self._clearance(point, first_fish)) * 100
                routes.append((cost, point))
            goal_x = min(routes)[1] if routes else 80
            vertical = self.direction

        dx = goal_x - px
        if vertical > 0:
            action = 8 if dx > 2 else (9 if dx < -2 else 5)
        else:
            action = 6 if dx > 2 else (7 if dx < -2 else 2)

        self.last_progress = progress
        self.last_lives = lives
        self.last_y = y
        self.target_age += 1
        return action
