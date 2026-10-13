"""Object-observation controller for JAXAtari Donkey Kong.

The policy deliberately keeps all state on the instance so checkpoint copies and
the isolated evaluator see identical behaviour.
"""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.screen = None
        self.stage = 0
        self.climb_to = None
        self.climb_next = None
        self.climb_x = None
        self.climb_last_y = None
        self.climb_stall = 0
        self.jump_left = 0
        self.jump_direction = 0
        self.saw_upper_barrel = False
        self.top_wait = 0
        self.last_lives = None
        self.steps = 0
        self.r_stage = 0
        self.r_climb_to = None
        self.r_next = None
        self.r_jump_left = 0
        self.r_jump_direction = 0
        self.r_jump_fire = 0
        self.r_jumped = set()
        self.r_fire_x = {}
        self.r_fire_v = {}
        self.r_hammer_left = 0
        self.r_hammer_seen = False
        self.completed_rivet_boards = 0
        self.was_rivets = False

    @staticmethod
    def _objects(observation, category):
        return [o for o in observation.get("objects", ())
                if o.get("category") == category]

    @staticmethod
    def _hud(observation, category):
        for obj in observation.get("objects", ()):
            if obj.get("category") == category:
                return obj.get("value")
        return None

    def _new_life(self):
        self.screen = "ramps"
        self.stage = 0
        self.climb_to = None
        self.climb_next = None
        self.climb_x = None
        self.climb_last_y = None
        self.climb_stall = 0
        self.jump_left = 0
        self.jump_direction = 0
        self.saw_upper_barrel = False
        self.top_wait = 0

    def _move_to(self, x, target):
        if x < target:
            return 3
        if x > target:
            return 4
        return 0

    def _start_climb(self, ceiling, next_stage, ladder_x):
        self.climb_to = ceiling
        self.climb_next = next_stage
        self.climb_x = ladder_x
        self.climb_last_y = None
        self.climb_stall = 0
        return 2

    def _ramps(self, player, barrels):
        x, y = player["x"], player["y"]

        if self.climb_to is not None:
            if y <= self.climb_to:
                self.stage = self.climb_next
                self.climb_to = None
                self.climb_next = None
                self.climb_x = None
                self.climb_last_y = None
                self.climb_stall = 0
            else:
                # Sticky carry-over can displace the first UP frame by one
                # pixel.  Reacquire the public ladder alignment while still
                # on its lower platform instead of latching UP forever.
                if y == self.climb_last_y:
                    self.climb_stall += 1
                else:
                    self.climb_stall = 0
                    self.climb_last_y = y
                if (self.climb_stall >= 5 and
                        y >= self.climb_to + 18 and x != self.climb_x):
                    self.climb_stall = 0
                    return self._move_to(x, self.climb_x)
                return 2

        if self.jump_left:
            self.jump_left -= 1
            return self.jump_direction

        # Bottom: the x=70 ladder is broken.  The right ladder is entered at
        # player x=105; once entry is requested, UP must remain latched despite
        # sticky horizontal frames.
        if self.stage == 0:
            move = self._move_to(x, 105)
            return move or self._start_climb(154, 1, 105)

        # On the second ramp, wait at x=75 for the first barrel to drop onto
        # this ramp.  Crossing it late in the jump is fatal; a closing gap below
        # 18 px crosses near the jump apex and has survived construction seeds.
        if self.stage == 1:
            move = self._move_to(x, 74)
            if move:
                return move
            incoming = [b for b in barrels
                        if b["y"] >= 154 and b["x"] < x]
            if incoming and x - max(b["x"] for b in incoming) < 18:
                self.stage = 2
                self.jump_left = 8
                self.jump_direction = 4
                return 12                 # LEFTFIRE
            return 0

        # Use the unbroken far-left ladder after the barrel has passed.
        if self.stage == 2:
            move = self._move_to(x, 45)
            return move or self._start_climb(126, 3, 45)

        # Third ramp: head right.  Barrels on this ramp arrive from the right.
        # Jump toward them with the same empirically safe closing distance.
        if self.stage == 3:
            incoming = [b for b in barrels
                        if 124 <= b["y"] <= 145 and b["x"] > x]
            if incoming and min(b["x"] for b in incoming) - x < 18:
                self.jump_left = 8
                self.jump_direction = 3
                return 11                 # RIGHTFIRE
            move = self._move_to(x, 105)
            if move:
                return move
            return self._start_climb(99, 4, 105)

        # The remaining targets are provisional upper-ramp routes and are
        # refined from public full trajectories.  Reactive jumps are retained
        # while traversing each ramp.
        if self.stage == 4:
            incoming = [b for b in barrels
                        if 96 <= b["y"] <= 118 and b["x"] < x]
            if incoming and x - max(b["x"] for b in incoming) < 18:
                self.jump_left = 8
                self.jump_direction = 4
                return 12
            move = self._move_to(x, 65)
            return move or self._start_climb(68, 5, 65)

        if self.stage == 5:
            incoming = [b for b in barrels
                        if 68 <= b["y"] <= 90 and b["x"] > x]
            if incoming and min(b["x"] for b in incoming) - x < 18:
                self.jump_left = 8
                self.jump_direction = 3
                return 11
            upper = [b for b in barrels if 45 <= b["y"] <= 66]
            self.top_wait += 1
            if any(b["x"] >= 98 for b in upper):
                self.saw_upper_barrel = True
            # Standing at the ladder is safe only while the barrel remains on
            # the rail.  Later cycles drop it at x=106.  Wait left of that
            # drop, then enter the ladder after the upper object disappears.
            if upper:
                move = self._move_to(x, 90)
                if move:
                    return move
                if self.top_wait < 180:
                    return 0
            if not self.saw_upper_barrel and self.top_wait < 180:
                move = self._move_to(x, 90)
                return move or 0
            move = self._move_to(x, 105)
            if move:
                return move
            self.saw_upper_barrel = False
            self.top_wait = 0
            return self._start_climb(43, 6, 105)

        if self.stage == 6:
            incoming = [b for b in barrels
                        if 45 <= b["y"] <= 66 and b["x"] < x]
            if incoming and x - max(b["x"] for b in incoming) < 18:
                self.jump_left = 8
                self.jump_direction = 4
                return 12
            move = self._move_to(x, 75)
            return move or 2

        return 2

    def _start_rivets(self):
        self.screen = "rivets"
        self.r_stage = 0
        self.r_climb_to = None
        self.r_next = None
        self.r_jump_left = 0
        self.r_jump_direction = 0
        self.r_jump_fire = 0
        self.r_jumped = set()
        self.r_fire_x = {}
        self.r_fire_v = {}
        self.r_hammer_left = 0
        self.r_hammer_seen = False

    def _track_fireballs(self, fireballs):
        current = {}
        for fireball in fireballs:
            row = min((52, 80, 108, 136),
                      key=lambda value: abs(value - fireball["y"]))
            current[row] = fireball["x"]
        for row, x in current.items():
            previous = self.r_fire_x.get(row)
            self.r_fire_v[row] = 0 if previous is None else x - previous
        self.r_fire_x.update(current)

    def _rivet_traverse(self, x, y, direction, target, row, fireballs,
                        threat_distance=17):
        if self.r_jump_left:
            self.r_jump_left -= 1
            if self.r_jump_fire:
                self.r_jump_fire -= 1
                if self.r_jump_direction == 3:
                    return 11
                if self.r_jump_direction == 4:
                    return 12
                return 1
            return self.r_jump_direction

        # A removed rivet leaves a permanent gap.  Jump fixed crossings even
        # when the Rivet object is already absent.
        crossings = (52, 104) if direction == 3 else (104, 52)
        for gap in crossings:
            key = (row, gap)
            if key in self.r_jumped:
                continue
            trigger = (gap - 14 <= x <= gap - 5) if direction == 3 else (gap + 1 <= x <= gap + 12)
            if trigger:
                self.r_jumped.add(key)
                self.r_jump_left = 8
                self.r_jump_direction = direction
                self.r_jump_fire = 2
                return 11 if direction == 3 else 12

        threats = [f for f in fireballs
                   if abs(f["y"] - y) < 18 and
                   ((direction == 3 and x < f["x"] < x + threat_distance) or
                    (direction == 4 and x - threat_distance < f["x"] < x))]
        if threats:
            self.r_jump_left = 8
            self.r_jump_direction = direction
            self.r_jump_fire = 2
            return 11 if direction == 3 else 12
        return self._move_to(x, target)

    def _rivets(self, player, rivets, fireballs):
        # Four rows are covered in a single serpent.  Ladder target coordinates
        # are one pixel left of their public x=40/x=116 boxes.
        x, y = player["x"], player["y"]
        self._track_fireballs(fireballs)
        if self.r_hammer_left:
            self.r_hammer_left -= 1
        if (self.r_stage == 3 and not self.r_hammer_seen and
                68 <= x <= 84 and y <= 68):
            self.r_hammer_seen = True
            self.r_hammer_left = 170
        if self.r_climb_to is not None:
            if y <= self.r_climb_to:
                self.r_stage = self.r_next
                self.r_climb_to = None
                self.r_next = None
            else:
                return 2

        if self.r_stage == 0:
            move = self._move_to(x, 39)
            if move:
                return move
            self.r_climb_to, self.r_next = 127, 1
            return 2
        if self.r_stage == 1:
            was_jumping = self.r_jump_left > 0
            move = self._rivet_traverse(x, y, 3, 115, 1, fireballs)
            if move or was_jumping:
                return move
            if (self.completed_rivet_boards >= 2 and
                    not (self.r_fire_v.get(108, 0) < 0 and
                         self.r_fire_x.get(108, 120) <= 85)):
                return 0
            self.r_climb_to, self.r_next = 99, 2
            return 2
        if self.r_stage == 2:
            # Approach this ladder from the right.  Target x=40 so a sticky
            # final LEFT frame lands on the proven climbing alignment x=39.
            row_fire_x = self.r_fire_x.get(108)
            if (self.completed_rivet_boards >= 2 and
                    not self.r_jump_left and row_fire_x is not None and
                    x < row_fire_x < x + 18 and
                    self.r_fire_v.get(108, 0) < 0):
                self.r_jump_left = 8
                self.r_jump_direction = 0
                self.r_jump_fire = 2
                return 1
            was_jumping = self.r_jump_left > 0
            move = self._rivet_traverse(x, y, 4, 40, 2, fireballs)
            if move or was_jumping:
                return move
            current = [f for f in fireballs if 100 <= f["y"] <= 116]
            if any(abs(f["x"] - x) < 13 for f in current):
                self.r_jump_left = 8
                self.r_jump_direction = 0
                self.r_jump_fire = 2
                return 1
            upper_x = self.r_fire_x.get(80, 0)
            if not (self.r_fire_v.get(80, 0) > 0 and upper_x >= 60):
                return 0
            self.r_climb_to, self.r_next = 71, 3
            return 2
        if self.r_stage == 3:
            was_jumping = self.r_jump_left > 0
            move = self._rivet_traverse(x, y, 3, 115, 3, fireballs)
            if move or was_jumping:
                return move
            if self.r_hammer_left:
                return 0
            current = [f for f in fireballs if 73 <= f["y"] <= 90]
            if any(abs(f["x"] - x) < 13 for f in current):
                self.r_jump_left = 8
                self.r_jump_direction = 0
                self.r_jump_fire = 2
                return 1
            top_x = self.r_fire_x.get(52, 120)
            if not (self.r_fire_v.get(52, 0) < 0 and top_x <= 100):
                return 0
            self.r_climb_to, self.r_next = 43, 4
            return 2
        if self.r_stage == 4:
            # Top-row fireballs reverse close to the first fixed gap.  A
            # 16-pixel trigger can land exactly at the reversal; natural
            # arrivals instead survived when crossing at an 11-pixel gap.
            return self._rivet_traverse(
                x, y, 4, 32, 4, fireballs, threat_distance=12) or 4
        return 1

    def act(self, observation):
        self.steps += 1
        players = self._objects(observation, "Player")
        rivets = self._objects(observation, "Rivet")
        bonus = self._hud(observation, "BonusPoints")
        lives = self._hud(observation, "Lives")

        # Reset/death/inter-screen score display: FIRE starts the playable state.
        if not players or bonus is None:
            if lives != self.last_lives:
                self._new_life()
            self.last_lives = lives
            return 1

        self.last_lives = lives
        player = players[0]
        if rivets:
            self.was_rivets = True
            if self.screen != "rivets":
                self._start_rivets()
            return self._rivets(player, rivets,
                                self._objects(observation, "Fireball"))
        if self.was_rivets:
            self.completed_rivet_boards += 1
            self.was_rivets = False
        if self.screen != "ramps":
            self._new_life()
        return self._ramps(player, self._objects(observation, "Barrel"))

    def explain(self):
        return {"screen": self.screen, "stage": self.stage,
                "climb_to": self.climb_to, "jump_left": self.jump_left}
