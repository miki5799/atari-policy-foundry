"""Public-observation King Kong policy: direction-primed bomb farming."""


class Policy:
    NOOP = 0
    FIRE = 1
    RIGHT = 3
    LEFT = 4
    FLOORS = (212, 188, 164, 140, 116, 92, 68, 44, 24)

    def __init__(self):
        self.reset()

    def reset(self):
        self.previous_bombs = []
        self.velocity = {}
        self.direction = None
        self.stage = 0
        self.player_was_present = False

    def _track_bombs(self, objects):
        current = [(o["category"], o["x"], o["y"]) for o in objects
                   if o["category"] in ("Bomb", "MagicBomb")]
        unused = list(self.previous_bombs)
        velocity = {}
        for bomb in current:
            matches = [(abs(old[1] - bomb[1]) + 4 * abs(old[2] - bomb[2]), i, old)
                       for i, old in enumerate(unused)
                       if old[0] == bomb[0] and abs(old[2] - bomb[2]) <= 4]
            if matches:
                _, index, old = min(matches)
                velocity[bomb] = bomb[1] - old[1]
                unused.pop(index)
            else:
                velocity[bomb] = 0
        self.previous_bombs = current
        self.velocity = velocity

    def act(self, observation):
        objects = observation.get("objects", ())
        self._track_bombs(objects)
        player = next((o for o in objects if o["category"] == "Player"), None)
        if player is None:
            self.player_was_present = False
            self.direction = None
            self.stage = 0
            return self.NOOP

        x, y = player["x"], player["y"]
        if not self.player_was_present:
            self.direction = None
            self.stage = 0
        self.player_was_present = True
        floor = min(self.FLOORS, key=lambda fy: abs(fy - y))
        if abs(floor - y) > 1:
            # Horizontal jump motion is ballistic after FIRE.
            return self.NOOP

        hazards = []
        for bomb in objects:
            if bomb["category"] not in ("Bomb", "MagicBomb") or abs(bomb["y"] - (y + 2)) > 5:
                continue
            key = (bomb["category"], bomb["x"], bomb["y"])
            vx = self.velocity.get(key, 0)
            dx = bomb["x"] - x
            if (vx < 0 and dx > 0) or (vx > 0 and dx < 0):
                hazards.append((abs(dx), dx, vx))

        if hazards:
            _, dx, _ = min(hazards)
            desired = self.RIGHT if dx > 0 else self.LEFT
            if desired != self.direction:
                self.direction = desired
                self.stage = 1

            # Overshoot the waiting point, walk back in the desired direction,
            # then settle.  This makes facing robust to sticky actions.
            if self.stage == 1:
                if desired == self.RIGHT:
                    if x > 64:
                        return self.LEFT
                else:
                    if x < 76:
                        return self.RIGHT
                self.stage = 2
            if self.stage == 2:
                if desired == self.RIGHT:
                    if x < 68:
                        return self.RIGHT
                else:
                    if x > 72:
                        return self.LEFT
                self.stage = 3

            if self.stage == 3:
                if (desired == self.RIGHT and 18 <= dx <= 24) or \
                        (desired == self.LEFT and -12 <= dx <= -7):
                    return self.FIRE
                return self.NOOP

        # A passed/receding bomb ends the cycle.  Re-prime even when the next
        # approaching bomb comes from the same side.
        self.direction = None
        self.stage = 0

        if x < 68:
            return self.RIGHT
        if x > 72:
            return self.LEFT
        return self.NOOP
