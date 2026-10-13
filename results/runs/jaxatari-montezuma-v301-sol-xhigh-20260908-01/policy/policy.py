"""Feedback policy for the publicly observable Montezuma start chamber.

The development build's centre conveyor has an observed absorbing left stop.
This controller therefore keeps testing the ladder/conveyor boundary while
avoiding a fast unconditional ride into that stop.  It uses only the supplied
object observation and instance-local memory.
"""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.steps = 0
        self.last_lives = None
        self.boundary_phase = 0

    @staticmethod
    def _object(observation, category):
        for obj in observation.get("objects", ()):
            if obj.get("category") == category and not obj.get("hud", False):
                return obj
        return None

    @staticmethod
    def _value(observation, category, default=0):
        for obj in observation.get("objects", ()):
            if obj.get("category") == category and obj.get("hud", False):
                return obj.get("value", default)
        return default

    def act(self, observation):
        self.steps += 1
        lives = self._value(observation, "Lives", 0)
        if self.last_lives is None or lives != self.last_lives:
            self.boundary_phase = 0
            self.last_lives = lives

        player = self._object(observation, "Player")
        if player is None:
            return 1  # FIRE: also starts a new game on the original console.

        x, y = player["x"], player["y"]
        categories = {o.get("category") for o in observation.get("objects", ())
                      if not o.get("hud", False)}

        # Recognize the observed start chamber by its distinctive conveyor and
        # three ladders.  Other chambers fall through to a generic explorer.
        start_room = "Conveyor" in categories and "Key" in categories and sum(
            1 for o in observation.get("objects", ())
            if o.get("category") == "Ladder" and not o.get("hud", False)) >= 3

        if start_room:
            # On the upper floor, align over the centre ladder.
            if y <= 27:
                if x < 74:
                    return 3  # RIGHT
                if x > 82:
                    return 4  # LEFT
                return 13  # DOWNFIRE descends, then jumps at the lower lip.

            # Continue down the centre ladder.  DOWNFIRE was the only tested
            # input that reached its foot without committing immediately to
            # the conveyor's absorbing x=54 stop.
            if x >= 70 and y < 64:
                return 13

            if x >= 70 and y <= 65:
                # Exercise both diagonal jump-off hypotheses at the boundary,
                # separated by a cardinal input to vary sticky-frame timing.
                pattern = (16, 3, 17, 4, 13, 0)
                action = pattern[self.boundary_phase % len(pattern)]
                self.boundary_phase += 1
                return action

            # If a final evaluator's continuation does put Joe on the belt,
            # repeatedly attempt a leftward jump before the known stop.
            if y <= 68 and x > 54:
                return 12  # LEFTFIRE
            if y <= 68 and x <= 54:
                # All tested actions were observationally absorbed here; cycle
                # plausible escape controls rather than relying on wall time.
                pattern = (12, 4, 15, 2, 11, 3, 13, 0)
                action = pattern[self.boundary_phase % len(pattern)]
                self.boundary_phase += 1
                return action


        # Generic object-driven fallback for any newly reached chamber.
        # Prefer nearby tools/rewards horizontally, jump while travelling, and
        # use ladders to continue downward when aligned.
        targets = [o for o in observation.get("objects", ())
                   if o.get("category") in {"Key", "Gem", "Amulet", "Sword", "Torch"}
                   and not o.get("hud", False)]
        if targets:
            target = min(targets, key=lambda o: abs(o["x"] - x) + abs(o["y"] - y))
            if target["x"] + target.get("width", 0) < x:
                return 12
            if target["x"] > x + player.get("width", 0):
                return 11
            if target["y"] < y:
                return 10

        ladders = [o for o in observation.get("objects", ())
                   if o.get("category") == "Ladder" and not o.get("hud", False)]
        for ladder in ladders:
            if ladder["x"] - 3 <= x <= ladder["x"] + ladder.get("width", 0):
                return 5

        # Jump right by default; reverse near the playfield edge.
        return 12 if x > 120 else 11
