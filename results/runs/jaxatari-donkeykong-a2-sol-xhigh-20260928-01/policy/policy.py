"""Object-based Donkey Kong controller."""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.stage = 0
        self.climbing = False
        self.last_lives = 2
        self.no_player = 0
        self.jump_cooldown = 0
        self.last_y = None
        self.still = 0
        self.rivet_stage = 0
        self.rivet_climbing = False
        self.was_rivets = False
        self.fire_prev = {}
        self.barrel_round = 0

    @staticmethod
    def _objects(observation, category):
        return [o for o in observation.get("objects", ())
                if o.get("category") == category]

    def act(self, observation):
        objects = observation.get("objects", ())
        players = [o for o in objects if o.get("category") == "Player"]
        bonus = [o for o in objects if o.get("category") == "BonusPoints"]
        rivets = [o for o in objects if o.get("category") == "Rivet"]
        life_objects = [o for o in objects if o.get("category") == "Lives"]
        lives = life_objects[0]["value"] if life_objects else self.last_lives

        if lives < self.last_lives:
            self.stage = 0
            self.climbing = False
            self.rivet_stage = 0
            self.rivet_climbing = False
            self.fire_prev = {}
        self.last_lives = lives

        if self.was_rivets and not rivets:
            self.was_rivets = False
            self.barrel_round += 1

        # The initial tableau (and each new-life tableau) is started by FIRE.
        if not bonus:
            return 1
        if not players:
            self.no_player += 1
            return 1 if self.no_player > 8 else 0
        self.no_player = 0

        p = players[0]
        x, y = p["x"], p["y"]
        if self.last_y == y:
            self.still += 1
        else:
            self.still = 0
        self.last_y = y

        if rivets:
            if not self.was_rivets:
                self.rivet_stage = 0
                self.rivet_climbing = False
            self.was_rivets = True
            return self._rivet_action(x, y, objects)
        return self._barrel_action(x, y, objects)

    def _barrel_action(self, x, y, objects):
        # Successive intact ladders and the y at which their upper platform is
        # reached.  Player x is two pixels left of the ladder renderer anchor.
        targets = (105, 45, 105, 45, 105, 75)
        tops = (154, 126, 98, 70, 43, 20)

        # Recover stage after a lost life or screen restart from the vertical
        # band. This also prevents a sticky input from undoing progress.
        inferred = 0
        if y <= 154:
            inferred = 1
        if y <= 126:
            inferred = 2
        if y <= 98:
            inferred = 3
        if y <= 70:
            inferred = 4
        if y <= 43:
            inferred = 5
        if inferred > self.stage:
            self.stage = inferred
            self.climbing = False
        if y >= 170 and self.stage:
            self.stage = 0
            self.climbing = False

        stage = min(self.stage, len(targets) - 1)
        target = targets[stage]
        top = tops[stage]

        if self.climbing:
            if y <= top:
                self.stage = min(stage + 1, len(targets) - 1)
                self.climbing = False
                stage = self.stage
                target = targets[stage]
            else:
                if x < target:
                    return 3
                if x > target + 1:
                    return 4
                return 2

        # Do not enter a ladder while a barrel is in or immediately above it.
        barrels = [o for o in objects if o.get("category") == "Barrel"]
        barrel_danger = any(abs(o["x"] - x) < 40 and
                            3 <= o["y"] - y <= 21 for o in barrels)
        occupied = any(abs(o["x"] - target) < 14 and
                       y - 35 < o["y"] < y + 18 for o in barrels)

        ladder_threat = any(abs(o["x"] - target) < 16 and
                            y - 45 < o["y"] < y + 18 for o in barrels)
        upper_barrel_threat = any(abs(o["y"] - (top + 8)) <= 7 and
                                  abs(o["x"] - target) < 50 for o in barrels)
        if (self.barrel_round and (ladder_threat or upper_barrel_threat)
                and not self.climbing):
            if target > 80:
                away = 4 if x > 78 else 0
            else:
                away = 3 if x < 72 else 0
            if barrel_danger:
                return 12 if away in (0, 4) else 11
            return away

        # On the second ascent barrels use the nearby broken ladder/chute and
        # then cross the mouth of Mario's ladder.  Retreat until that barrel
        # has rolled away; attempting to climb under it is invariably fatal.
        chute_threat = (stage == 1 and any(32 <= o["x"] <= 70 and
                                          95 <= o["y"] <= 158
                                          for o in barrels))
        if chute_threat:
            if x < 72:
                return 11 if barrel_danger else 3
            if barrel_danger:
                return 1
            return 0

        dx = target - x
        if abs(dx) <= 1:
            if occupied:
                # Wait on the safer side of a ladder mouth.
                return 3 if target < 70 and x < 62 else 0
            # Avoid trying to grab the ladder from mid-jump.
            grounded = self._grounded_y(self.stage, y)
            if grounded:
                self.climbing = True
                return 2
            return 0

        direction = 3 if dx > 0 else 4
        # A rolling barrel's box is roughly 8-13 px below Mario's top on the
        # same girder. Hold FIRE for the whole close pass so Mario does not land
        # on a barrel after a single hop.
        if barrel_danger:
            return 11 if direction == 3 else 12
        return direction

    @staticmethod
    def _grounded_y(stage, y):
        nominal = (176, 149, 121, 93, 65, 43)
        return y >= nominal[min(stage, 5)] - 1

    def _rivet_action(self, x, y, objects):
        # Sweep the two rivets on each platform, then use the outside ladder.
        # Ladder anchors are x=116 on rightward floors and x=40 on leftward
        # floors; the controllable player's aligned x is one pixel left.
        targets = (115, 39, 115, 39, 115)
        tops = (127, 99, 71, 43, 20)

        inferred = 0
        if y <= 127:
            inferred = 1
        if y <= 99:
            inferred = 2
        if y <= 71:
            inferred = 3
        if y <= 43:
            inferred = 4
        if inferred > self.rivet_stage:
            self.rivet_stage = inferred
            self.rivet_climbing = False

        stage = min(self.rivet_stage, 4)
        target = targets[stage]
        if self.rivet_climbing:
            if y <= tops[stage]:
                self.rivet_stage = min(stage + 1, 4)
                self.rivet_climbing = False
                stage = self.rivet_stage
                target = targets[stage]
            else:
                if x < target:
                    return 3
                if x > target + 1:
                    return 4
                return 2

        dx = target - x
        fireballs = [o for o in objects if o.get("category") == "Fireball"]
        old_fire = self.fire_prev
        self.fire_prev = {o["y"]: o["x"] for o in fireballs}
        current_danger = any(abs(o["x"] - x) < 38 and
                             3 <= o["y"] - y <= 19 for o in fireballs)

        if abs(dx) <= 1 and stage < 4:
            nominal = (155, 127, 99, 71, 43)
            if y >= nominal[stage] - 1:
                upper_y = tops[stage] + 9
                upper = min(fireballs, key=lambda o: abs(o["y"] - upper_y),
                            default=None)
                previous_x = old_fire.get(upper["y"]) if upper else None
                velocity = 0 if previous_x is None else upper["x"] - previous_x
                if self.barrel_round >= 2 and stage in (1, 3):
                    safe_entry = (upper is not None and velocity > 0 and
                                  upper["x"] <= 36)
                else:
                    safe_entry = (upper is not None and
                                  ((target > 80 and velocity < 0 and upper["x"] <= 110) or
                                   (target < 80 and velocity > 0 and upper["x"] >= 42)))
                if not safe_entry:
                    return 1 if current_danger else 0
                self.rivet_climbing = True
                return 2
            return 0

        direction = 3 if dx > 0 else 4
        # Fireballs on Mario's girder render about nine pixels below his top.
        # Keep FIRE held throughout a close pass: a single press can be lost to
        # sticky input, while held FIRE simply chains safe hops after landing.
        if current_danger:
            return 11 if direction == 3 else 12
        return direction
