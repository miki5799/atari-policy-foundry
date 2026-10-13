"""Observation driven Donkey Kong policy."""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.mode = None
        self.phase = 0
        self.tick = 0
        self.lives = None
        self.prev_fireball = None

    def next_phase(self):
        self.phase += 1
        self.tick = 0

    @staticmethod
    def steer(x, target, jump=False):
        if x < target:
            return 11 if jump else 3
        if x > target:
            return 12 if jump else 4
        return None

    def act(self, observation):
        objects = observation.get("objects", ())
        cats = {}
        for obj in objects:
            cats.setdefault(obj["category"], []).append(obj)
        player = cats.get("Player")
        if not player:
            return 1
        x, y = player[0]["x"], player[0]["y"]
        lives = cats.get("Lives", [{}])[0].get("value", 2)
        mode = "rivet" if any(q["x"] == 40 for q in cats.get("Ladder", ())) else "ramp"
        if mode != self.mode or (self.lives is not None and lives < self.lives):
            self.mode = mode
            self.phase = 0
            self.tick = 0
            self.prev_fireball = None
        self.lives = lives
        if "BonusPoints" not in cats:
            return 1
        if mode == "ramp":
            return self.ramp(x, y, cats)
        return self.rivet(x, y, cats)

    def ramp(self, x, y, cats):
        for _ in range(5):
            p = self.phase
            if p == 0:
                action = self.steer(x, 105)
                if action is not None:
                    return action
            elif p == 1:
                if y >= 175 and x not in (105, 106):
                    return self.steer(x, 105)
                if y > 154:
                    return 2
            elif p == 2:
                action = self.steer(x, 77)
                if action is not None:
                    return action
            elif p == 3:
                if y >= 151 and x != 77:
                    return self.steer(x, 77)
                if y > 123:
                    return 2
            elif p == 4:
                action = self.steer(x, 85)
                if action is not None:
                    return action
            elif p == 5:
                if y > 96:
                    return 2
            elif p == 6:
                action = self.steer(x, 65)
                if action is not None:
                    return action
            elif p == 7:
                if y >= 94 and x != 65:
                    return self.steer(x, 65)
                if y > 68:
                    return 2
            elif p == 8:
                if x < 105:
                    return 11
            elif p == 9:
                if self.tick < 22:
                    self.tick += 1
                    return 1
            elif p == 10:
                action = self.steer(x, 105)
                if action is not None:
                    return action
                if y < 63:
                    return 0
            elif p == 11:
                if y >= 64 and x != 105:
                    return self.steer(x, 105)
                if y > 43:
                    return 2
            elif p == 12:
                if x > 80:
                    return 12
            elif p == 13:
                if self.tick < 6:
                    self.tick += 1
                    return 0
            elif p == 14:
                action = self.steer(x, 75)
                if action is not None:
                    return action
                if y < 42:
                    return 0
            else:
                if y >= 42 and x not in (75, 76):
                    return self.steer(x, 75)
                return 2
            self.next_phase()
        return 0

    def rivet(self, x, y, cats):
        rivets = {(q["x"], q["y"]) for q in cats.get("Rivet", ())}
        for _ in range(5):
            p = self.phase
            if p == 0:
                action = self.steer(x, 39)
                if action is not None:
                    return action
                if y < 154:
                    return 0
            elif p == 1:
                if y > 127:
                    return 2
            elif p == 2:
                if x < 107:
                    return 11
            elif p == 3:
                if x > 103:
                    return 12
            elif p == 4:
                if self.tick < 6:
                    self.tick += 1
                    return 0
            elif p == 5:
                action = self.steer(x, 95)
                if action is not None:
                    return action
                if y < 126:
                    return 0
            elif p == 6:
                if y > 99:
                    return 2
            elif p == 7:
                if x < 107:
                    return 11
            elif p == 8:
                if x > 62:
                    return 12
            elif p == 9:
                if self.tick < 15:
                    self.tick += 1
                    return 1
            elif p == 10:
                if self.tick < 6:
                    self.tick += 1
                    return 12
            elif p == 11:
                if (52, 116) in rivets and self.tick < 15:
                    self.tick += 1
                    return 1
            elif p == 12:
                if x > 39:
                    return 12
            elif p == 13:
                if self.tick < 6:
                    self.tick += 1
                    return 0
            elif p == 14:
                action = self.steer(x, 39)
                if action is not None:
                    return action
                if y < 98:
                    return 0
            elif p == 15:
                if y > 71:
                    return 2
            elif p == 16:
                if x < 48:
                    return 11
            elif p == 17:
                if self.tick < 8:
                    self.tick += 1
                    return 1
            elif p == 18:
                if self.tick < 6:
                    self.tick += 1
                    return 12
            elif p == 19:
                if self.tick < 6:
                    self.tick += 1
                    return 1
            elif p == 20:
                action = self.steer(x, 39)
                if action is not None:
                    return action
            elif p == 21:
                fireballs = [q for q in cats.get("Fireball", ()) if 48 <= q["y"] <= 58]
                if fireballs:
                    xb = fireballs[0]["x"]
                    moving_right = self.prev_fireball is not None and xb > self.prev_fireball
                    self.prev_fireball = xb
                    if not (moving_right and xb >= 68) and self.tick < 60:
                        self.tick += 1
                        return 0
                elif self.tick < 40:
                    self.tick += 1
                    return 0
            elif p == 22:
                if y >= 70 and x not in (39, 40):
                    return self.steer(x, 39)
                if y > 43:
                    return 2
            elif p == 23:
                if x < 107:
                    return 11
            elif p == 24:
                if x < 115:
                    return 3
            elif p == 25:
                pass
            elif p == 26:
                action = self.steer(x, 115)
                if action is not None:
                    return action
            elif p == 27:
                if y < 71:
                    if x != 115:
                        return self.steer(x, 115)
                    return 5
                if self.tick < 5:
                    self.tick += 1
                    return 5
            else:
                return 12
            self.next_phase()
        return 0
