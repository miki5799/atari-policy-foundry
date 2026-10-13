class Policy:
    """A compact stateful controller for Frostbite Bailey."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.vertical = 5
        self.last_progress = 0
        self.last_lives = None
        self.aim_row = 0
        self.previous_y = None
        self.target_anchor = None
        self.finishing = False
        self.hazard_previous = {}
        self.hazard_direction = {}

    def act(self, observation):
        objects = observation.get("objects", ())
        player = next((o for o in objects if o.get("category") == "Player"), None)
        values = {o.get("category"): o.get("value") for o in objects if o.get("hud")}
        progress = values.get("IglooProgress", self.last_progress) or 0
        lives = values.get("Lives", self.last_lives)

        # Estimate each hazard lane's direction.  Targeting where a goose or
        # crab will be at landing is much less wasteful than treating its whole
        # recent path as blocked.
        grouped = {}
        for obj in objects:
            if obj.get("category") in ("SnowGoose", "Crab", "Clam"):
                grouped.setdefault((obj["category"], obj["y"]), []).append(obj["x"])
        for key, positions in grouped.items():
            previous = self.hazard_previous.get(key, ())
            deltas = []
            for position in positions:
                if previous:
                    old = min(previous, key=lambda value: abs(value - position))
                    if abs(old - position) <= 4 and old != position:
                        deltas.append(position - old)
            if deltas:
                self.hazard_direction[key] = 1 if sum(deltas) > 0 else -1
            self.hazard_previous[key] = tuple(positions)

        if player is None:
            # During the score-counting animation the progress meter winds
            # down to zero.  Prepare the row sweep for the next level.
            if progress < self.last_progress:
                self.vertical = 5
                self.aim_row = 0
                self.target_anchor = None
                self.finishing = False
            self.last_progress = progress
            self.last_lives = lives
            return 0
        x, y = player["x"], player["y"]

        # A lost life restarts Bailey on shore, whatever phase the old jump
        # happened to be in.
        if self.last_lives is not None and lives is not None and lives < self.last_lives:
            self.vertical = 5
            self.aim_row = 0
            self.previous_y = None
            self.target_anchor = None

        self.last_progress = progress
        self.last_lives = lives

        # Once the igloo is complete, get back to shore one supported row at a
        # time, then jump through the door.  A blind diagonal across the water
        # is fast but needlessly spends a life when the gaps line up badly.
        if progress >= 16:
            if x < 122:
                shore_action = 3
            elif x > 124:
                shore_action = 4
            else:
                shore_action = 2
            if y < 76:
                return shore_action

            if not self.finishing:
                row = min(range(4), key=lambda i: abs(y - (84, 109, 134, 159)[i]))
                self.vertical = 2
                self.aim_row = row - 1
                self.target_anchor = None
                self.finishing = True
                self.previous_y = y

            if self.aim_row >= 0 and self.previous_y is not None:
                ly = (84, 109, 134, 159)[self.aim_row]
                if y >= ly and y >= self.previous_y and y <= ly + 2:
                    self.aim_row -= 1
                    self.target_anchor = None
            self.previous_y = y
            if self.aim_row < 0:
                return 2
        else:
            self.finishing = False

        # A row can already be blue and award no score.  Detect every landing
        # from the jump geometry so those transit rows still advance the
        # target.  On upward jumps, wait for the descending half of the arc;
        # the same y coordinate is crossed once before the actual landing.
        landing_y = (84, 109, 134, 159)
        if (not self.finishing and self.vertical == 5
                and y >= landing_y[self.aim_row]):
            if self.aim_row == 3:
                self.vertical = 2
                self.aim_row = 2
            else:
                self.aim_row += 1
            self.target_anchor = None
        elif (not self.finishing and self.vertical == 2 and self.previous_y is not None
              and y >= landing_y[self.aim_row]
              and y >= self.previous_y):
            if self.aim_row == 0:
                self.vertical = 5
                self.aim_row = 1
            else:
                self.aim_row -= 1
            self.target_anchor = None
        self.previous_y = y

        # Aim for the middle of a visible segment on the row that will be
        # landed on.  The two alternating row pairs drift in opposite
        # directions, so include a small lead while Bailey is airborne.
        target_y = (98, 122, 147, 172)[self.aim_row]
        ice = [o for o in objects
               if o.get("category") in ("IceWhite", "IceBlue")
               and o.get("y") == target_y and o.get("width", 0) >= 12]
        lead = -3 if self.aim_row in (0, 2) else 3

        hazards = [o for o in objects
                   if o.get("category") in ("SnowGoose", "Crab", "Clam")
                   and abs(o.get("y", 0) - (target_y - 15)) <= 4]

        # Pick a floe once per jump and keep following that moving floe.  This
        # prevents a late hazard observation from redirecting Bailey toward an
        # adjacent platform that is no longer reachable.
        if ice:
            if self.target_anchor is None:
                floe_choices = []
                for floe in ice:
                    lo = floe["x"] + 1
                    hi = floe["x"] + floe["width"] - player["width"] - 1
                    positions = (lo, (lo + hi) / 2 + lead, hi)
                    best = 999
                    for pos in positions:
                        dangerous = any(pos + player["width"] >= h["x"]
                                        + self.hazard_direction.get((h["category"], h["y"]), 0)
                                        * (6 if h["category"] == "SnowGoose" else 10) - 3
                                        and pos <= h["x"]
                                        + self.hazard_direction.get((h["category"], h["y"]), 0)
                                        * (6 if h["category"] == "SnowGoose" else 10)
                                        + h["width"] + 3
                                        for h in hazards)
                        best = min(best, abs(pos - x) + (80 if dangerous else 0))
                    floe_choices.append((best, floe))
                chosen = min(floe_choices, key=lambda item: item[0])[1]
            else:
                chosen = min(ice, key=lambda o: abs(
                    o["x"] + o["width"] / 2 - self.target_anchor))
            self.target_anchor = chosen["x"] + chosen["width"] / 2

            lo = chosen["x"] + 1
            hi = chosen["x"] + chosen["width"] - player["width"] - 1
            positions = (lo, (lo + hi) / 2 + lead, hi)
            rated = []
            for pos in positions:
                dangerous = any(pos + player["width"] >= h["x"]
                                + self.hazard_direction.get((h["category"], h["y"]), 0)
                                * (6 if h["category"] == "SnowGoose" else 10) - 3
                                and pos <= h["x"]
                                + self.hazard_direction.get((h["category"], h["y"]), 0)
                                * (6 if h["category"] == "SnowGoose" else 10)
                                + h["width"] + 3
                                for h in hazards)
                rated.append((abs(pos - x) + (80 if dangerous else 0), pos))
            desired = min(rated)[1]
        else:
            desired = 76

        if x < desired - 1:
            return 6 if self.vertical == 2 else 8
        if x > desired + 1:
            return 7 if self.vertical == 2 else 9
        return self.vertical
