class Policy:
    def __init__(self):
        self.direction = 1
        self.last_lives = None
        self.row = 0
        self.prev_y = None
        self.at_shore = True
        self.complete = False
        self.aim_row = None
        self.aim_x = None

    def reset(self):
        self.direction = 1
        self.last_lives = None
        self.row = 0
        self.prev_y = None
        self.at_shore = True
        self.complete = False
        self.aim_row = None
        self.aim_x = None

    def act(self, observation):
        objects = observation.get("objects", ())
        player = next((o for o in objects if o.get("category") == "Player"), None)
        if player is None:
            return 0

        lives = next((o.get("value") for o in objects if o.get("category") == "Lives"), None)
        progress = next((o.get("value") for o in objects if o.get("category") == "IglooProgress"), None)
        x, y = player["x"], player["y"]
        if progress is not None:
            if progress >= 16:
                self.complete = True
            elif self.complete:
                self.complete = False
        if self.last_lives is not None and lives is not None and lives < self.last_lives:
            self.direction = 1
            self.row = 0
            self.prev_y = None
            self.at_shore = True
            self.aim_row = None
            self.aim_x = None
        target_row = self.row + self.direction
        if (1 <= target_row <= 4 and self.prev_y is not None
                and self.prev_y < y and y >= 59 + 25 * target_row):
            self.row = target_row
        self.last_lives = lives
        self.prev_y = y

        if self.row == 4 and y >= 157:
            self.direction = -1
        elif y <= 57:
            if self.direction < 0:
                self.at_shore = True
            self.direction = 1
            self.row = 0

        if self.complete:
            if y <= 57:
                self.row = 0
                self.direction = -1
                self.at_shore = False
                if x < 121:
                    return 3
                if x > 123:
                    return 4
                return 2
            self.direction = -1

        # The three upper geese share a moving column.  Starting a crossing
        # while that column occupies the middle creates unavoidable landings.
        # Shore is safe, so wait for the column to move beyond the lanes.
        temperature = next((o.get("value") for o in objects
                            if o.get("category") == "Temperature"), 45)
        upper_hazards = [o["x"] for o in objects
                         if o.get("category") in ("SnowGoose", "Crab", "Clam")
                         and 78 <= o.get("y", 0) <= 137]
        if self.row == 0 and self.at_shore:
            safe_phase = not upper_hazards or all(h <= 20 or h >= 112 for h in upper_hazards)
            if y != 56 or (not safe_phase and temperature > 8):
                return 0
            first_ice = [o for o in objects
                         if o.get("category") in ("IceWhite", "IceBlue")
                         and o.get("y") == 98 and o.get("width", 0) >= 12]
            if first_ice and temperature > 8:
                first_hazards = [o["x"] + o.get("width", 0) / 2 for o in objects
                                 if o.get("category") in ("SnowGoose", "Crab", "Clam")
                                 and 78 <= o.get("y", 0) <= 87]
                first_centers = [o["x"] + o["width"] / 2 - 4 for o in first_ice]
                def first_cost(c):
                    danger = min((abs(c - h) for h in first_hazards), default=99)
                    return abs(c - 88) + (1000 if danger < 22 else 0)
                first_target = min(first_centers, key=first_cost)
                if x + 4 < first_target - 3:
                    return 3
                if x + 4 > first_target + 3:
                    return 4
                self.aim_row = 1
                self.aim_x = first_target
            self.at_shore = False

        target_row = self.row + self.direction
        target_x = 68
        if 1 <= target_row <= 4:
            target_y = (98, 122, 147, 172)[target_row - 1]
            pieces = [o for o in objects
                      if o.get("category") in ("IceWhite", "IceBlue")
                      and o.get("y") == target_y and o.get("width", 0) >= 12]
            if pieces:
                drift = -4 if target_row in (1, 3) else 4
                centers = [o["x"] + o["width"] / 2 + drift for o in pieces
                           if 10 <= o["x"] + o["width"] / 2 + drift <= 150]
                if centers:
                    hazards = [o["x"] + o.get("width", 0) / 2 for o in objects
                               if o.get("category") in ("SnowGoose", "Crab", "Clam")
                               and abs(o.get("y", -99) - (target_y - 15)) <= 5]
                    def cost(c):
                        danger = min((abs(c - h) for h in hazards), default=99)
                        return abs(c - 88) + (1000 if danger < 22 else 0)
                    if self.aim_row != target_row or self.aim_x is None:
                        safe = [c for c in centers
                                if min((abs(c - h) for h in hazards), default=99) >= 18]
                        reachable = [c for c in safe if abs(c - (x + 4)) <= 18]
                        if not reachable and y in (84, 109, 134, 159) and temperature > 6:
                            self.aim_row = None
                            self.aim_x = None
                            return 0
                        target_x = min(reachable or safe or centers,
                                       key=cost if (reachable or safe) else lambda c: abs(c - (x + 4)))
                    else:
                        candidate = min(centers, key=lambda c: abs(c - self.aim_x))
                        # A clipped floe may become too narrow to be reported
                        # just before landing. Do not suddenly redirect across
                        # the screen; its last visible edge remains landable.
                        target_x = (self.aim_x if abs(candidate - self.aim_x) > 20
                                    else candidate)
                    self.aim_row = target_row
                    self.aim_x = target_x

        # Aim at the middle of a visible destination floe. Horizontal input is
        # combined with vertical input so every decision continues the arc.
        if x + 4 < target_x - 2:
            return 8 if self.direction > 0 else 6
        if x + 4 > target_x + 2:
            return 9 if self.direction > 0 else 7
        return 5 if self.direction > 0 else 2
