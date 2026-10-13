"""Object-observation controller for Atari 2600 Donkey Kong.

The controller follows verified intact ladders on the barrel screen, times the
two dangerous upper ladders around the observable barrel stream, and snakes
across the four rivet floors while jumping continuously over gaps/fireballs.
"""


def _objects(observation, category):
    return [obj for obj in observation.get("objects", ()) if obj.get("category") == category]


def _player(observation):
    rows = _objects(observation, "Player")
    return rows[0] if rows else None


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.barrel_phase = "start"
        self.barrel_round = 0
        self.rivet_phase = "bottom"
        self.last_screen = None
        self.last_action = "NOOP"
        self.fireball_previous = {}
        self.fireball_motion = {}

    def _air_move(self, p, target, ground_y, left_action="LEFTFIRE", right_action="RIGHTFIRE"):
        """Move/jump toward target, then shed momentum and align on the ground."""
        x, y = p["x"], p["y"]
        if x < target - 1:
            return right_action
        if x > target + 1:
            return left_action
        if y < ground_y - 1:
            return "NOOP"
        if x < target:
            return "RIGHT"
        if x > target:
            return "LEFT"
        return None

    def _rivet(self, observation, p):
        rivets = _objects(observation, "Rivet")
        x, y = p["x"], p["y"]
        phase = self.rivet_phase

        # A new Mario starts at the lower-left corner.  Rivets may have been
        # restored or retained; traversing the full snake is safe either way.
        if y >= 150 and x < 35:
            self.rivet_phase = "bottom"
            phase = "bottom"

        if not rivets:
            return "FIRE"

        def safe_to_climb(side, upper_y):
            candidates = [f for f in _objects(observation, "Fireball") if abs(f["y"] - upper_y) <= 2]
            if not candidates:
                return True
            fireball = min(candidates, key=lambda f: abs(f["y"] - upper_y))
            dx = self.fireball_motion.get(fireball["y"], 0)
            if side == "left":
                return fireball["x"] <= 55 and dx > 0
            if side == "top_right":
                # The top fireball reverses well before the visible edge.
                # Enter behind it from the left side of its cycle.
                return fireball["x"] <= 55 and dx > 0
            if side == "later_left":
                return fireball["x"] >= 90 and dx > 0
            if side == "third_left":
                return fireball["x"] >= 95 and dx < 0
            if side == "late_right":
                return fireball["x"] <= 45 and dx < 0
            return fireball["x"] >= 98 and dx < 0

        if phase == "bottom":
            if y < 155:
                return "NOOP"
            if x < 38:
                return "RIGHT"
            if x > 40:
                return "LEFT"
            self.rivet_phase = "wait_r1"
            return "FIRE"

        if phase == "wait_r1":
            if y < 154:
                return "NOOP"
            if not safe_to_climb("left", 136):
                return "FIRE"
            self.rivet_phase = "ladder_r1"
            return "UP"

        if phase == "ladder_r1":
            if y > 127:
                return "UP"
            self.rivet_phase = "r1_move"
            phase = "r1_move"

        if phase == "r1_move":
            if x < 115:
                return "RIGHTFIRE"
            self.rivet_phase = "r1_settle"
            return "NOOP"

        if phase == "r1_settle":
            if y < 126:
                return "NOOP"
            if x < 114:
                return "RIGHT"
            if x > 116:
                return "LEFT"
            self.rivet_phase = "wait_r2"
            return "FIRE"

        if phase == "wait_r2":
            if y < 126:
                return "NOOP"
            side = "late_right" if self.barrel_round >= 5 else "right"
            if not safe_to_climb(side, 108):
                return "FIRE"
            self.rivet_phase = "ladder_r2"
            return "UP"

        if phase == "ladder_r2":
            if y > 99:
                return "UP"
            self.rivet_phase = "r2_move"
            phase = "r2_move"

        if phase == "r2_move":
            if self.barrel_round >= 3:
                # After three clears the leftmost rivets remain absent, so the
                # usable ladder on this floor is the next one over at x=59.
                # Reverse before the gap, jump back onto its lip, then coast to
                # the exact ladder coordinate.
                if x > 49:
                    return "LEFTFIRE"
                self.rivet_phase = "r2_turn"
                return "RIGHTFIRE"
            if x > 39:
                return "LEFTFIRE"
            self.rivet_phase = "r2_settle"
            return "NOOP"

        if phase == "r2_turn":
            if x < 57:
                return "RIGHTFIRE"
            self.rivet_phase = "r2_coast"
            return "NOOP"

        if phase == "r2_coast":
            if y < 98:
                return "NOOP"
            if x < 58:
                return "RIGHT"
            if x > 60:
                return "LEFT"
            self.rivet_phase = "ladder_r3"
            return "UP"

        if phase == "r2_settle":
            if y < 98:
                return "NOOP"
            if x < 39:
                return "RIGHT"
            if x > 39:
                return "LEFT"
            self.rivet_phase = "wait_r3"
            return "FIRE"

        if phase == "wait_r3":
            if y < 98:
                return "NOOP"
            if self.barrel_round >= 2:
                side = "third_left"
            elif self.barrel_round == 1:
                side = "later_left"
            else:
                side = "left"
            if not safe_to_climb(side, 80):
                return "FIRE"
            self.rivet_phase = "ladder_r3"
            return "UP"

        if phase == "ladder_r3":
            if y > 71:
                return "UP"
            if self.barrel_round >= 3:
                self.rivet_phase = "r3_left"
                phase = "r3_left"
            else:
                self.rivet_phase = "r3_move"
                phase = "r3_move"

        if phase == "r3_left":
            # The x=59 entrance is to the right of the left rivet.  Pick it up
            # before resuming the usual rightward sweep of this floor.
            if x > 51:
                return "LEFTFIRE"
            if self.barrel_round >= 6:
                self.rivet_phase = "r3_wait"
                return "FIRE"
            self.rivet_phase = "r3_move"
            return "RIGHTFIRE"

        if phase == "r3_wait":
            # Boards without a fresh hammer require entering behind the middle
            # fireball rather than meeting it head-on near x=82.
            if not safe_to_climb("left", 80):
                return "FIRE"
            self.rivet_phase = "r3_move"
            return "RIGHTFIRE"

        if phase == "r3_move":
            if x < 115:
                return "RIGHTFIRE"
            self.rivet_phase = "r3_settle"
            return "NOOP"

        if phase == "r3_settle":
            if y < 70:
                return "NOOP"
            if x < 114:
                return "RIGHT"
            if x > 116:
                return "LEFT"
            self.rivet_phase = "wait_r4"
            return "FIRE"

        if phase == "wait_r4":
            if y < 70:
                return "NOOP"
            if not safe_to_climb("top_right", 52):
                return "FIRE"
            self.rivet_phase = "ladder_r4"
            return "UP"

        if phase == "ladder_r4":
            # The rightmost top ladder releases Mario at y=45; unlike the
            # corresponding barrel-screen ladder it never reports y=43.
            if y > 45:
                return "UP"
            self.rivet_phase = "r4_move"
            phase = "r4_move"

        if phase == "r4_move":
            return "LEFTFIRE" if x > 31 else "FIRE"

        return "FIRE"

    def _barrel(self, observation, p):
        x, y = p["x"], p["y"]
        barrels = _objects(observation, "Barrel")

        # A death/new-Mario arrival always reconstructs the route state.
        if y >= 170 and x < 60:
            self.barrel_phase = "start"

        phase = self.barrel_phase
        if phase == "start":
            if y < 176:
                return "NOOP"
            if x < 105:
                return "RIGHT"
            if x > 105:
                return "LEFT"
            self.barrel_phase = "ladder0"
            return "UP"

        if phase == "ladder0":
            if y > 154:
                return "UP"
            self.barrel_phase = "floor1"
            phase = "floor1"

        if phase == "floor1":
            if x > 77:
                return "LEFT"
            if x < 77:
                return "RIGHT"
            self.barrel_phase = "ladder1"
            return "UP"

        if phase == "ladder1":
            if y > 123:
                return "UP"
            self.barrel_phase = "floor2"
            phase = "floor2"

        if phase == "floor2":
            if x < 105:
                return "RIGHT"
            if x > 105:
                return "LEFT"
            self.barrel_phase = "ladder2"
            return "UP"

        if phase == "ladder2":
            if y > 98:
                return "UP"
            self.barrel_phase = "floor3"
            phase = "floor3"

        if phase == "floor3":
            if x > 65:
                return "LEFTFIRE"
            self.barrel_phase = "settle3"
            return "NOOP"

        if phase == "settle3":
            # Jump an approaching barrel, then use the brief opening after it
            # has crossed the ladder (x > 68) to start climbing.
            same_floor = any(98 <= b["y"] <= 112 and 35 < b["x"] <= 68 for b in barrels)
            if same_floor:
                return "FIRE"
            if y < 94:
                return "NOOP"
            if x < 65:
                return "RIGHT"
            if x > 65:
                return "LEFT"
            # Include barrels visibly descending from the upper conveyor; one
            # can reach this ladder during the climb even while still at y=53.
            upper_limit = 45 if self.barrel_round else 70
            crossing = any(upper_limit <= b["y"] <= 90 and 52 < b["x"] < 95 for b in barrels)
            if crossing:
                return "NOOP"
            self.barrel_phase = "ladder3"
            return "UP"

        if phase == "ladder3":
            if y > 68:
                return "UP"
            self.barrel_phase = "floor4"
            phase = "floor4"

        if phase == "floor4":
            if x < 105:
                return "RIGHTFIRE"
            self.barrel_phase = "settle4"
            return "NOOP"

        if phase == "settle4":
            if y < 64:
                return "NOOP"
            if x < 105:
                return "RIGHT"
            if x > 105:
                return "LEFT"
            # At this arrival a barrel is normally traversing the platform
            # above.  Retreat while jumping; approaching immediately loses the
            # race between the barrel and the ladder climb.
            top_before = any(45 <= b["y"] <= 70 and b["x"] < 118 for b in barrels)
            if top_before:
                self.barrel_phase = "retreat4"
                return "LEFTFIRE"
            self.barrel_phase = "ladder4"
            return "UP"

        if phase == "retreat4":
            if x > 80:
                return "LEFTFIRE"
            self.barrel_phase = "shelter4"
            return "NOOP"

        if phase == "shelter4":
            top_barrel = any(45 <= b["y"] <= 70 for b in barrels)
            if y < 64 or top_barrel:
                return "NOOP"
            self.barrel_phase = "approach4"
            return "RIGHTFIRE"

        if phase == "approach4":
            if x < 105:
                return "RIGHTFIRE"
            self.barrel_phase = "settle4"
            return "NOOP"

        if phase == "ladder4":
            near = any(45 <= b["y"] <= 70 and abs(b["x"] - 105) < 28 for b in barrels)
            if near and y < 65:
                return "DOWN"
            if near:
                return "NOOP"
            if y > 43:
                return "UP"
            self.barrel_phase = "floor5"
            phase = "floor5"

        if phase == "floor5":
            if x > 75:
                return "LEFTFIRE"
            self.barrel_phase = "settle5"
            return "NOOP"

        if phase == "settle5":
            dangerous = any(45 <= b["y"] <= 70 and b["x"] < 95 for b in barrels)
            if dangerous:
                self.barrel_phase = "wait5"
                return "FIRE"
            if y < 42:
                return "NOOP"
            if x < 75:
                return "RIGHT"
            if x > 75:
                return "LEFT"
            self.barrel_phase = "ladder5"
            return "UP"

        if phase == "wait5":
            dangerous = any(45 <= b["y"] <= 70 and b["x"] < 95 for b in barrels)
            if dangerous:
                return "FIRE"
            if y < 42:
                return "NOOP"
            if x < 75:
                return "RIGHT"
            if x > 75:
                return "LEFT"
            self.barrel_phase = "ladder5"
            return "UP"

        # Continue into the screen-clear animation; the screen detector will
        # switch to the rivet controller as soon as Fireballs/Rivets appear.
        return "UP"

    def act(self, observation):
        p = _player(observation)
        rivets = _objects(observation, "Rivet")
        fireballs = _objects(observation, "Fireball")

        if rivets or fireballs:
            self.last_screen = "rivet"
            current_fireballs = {f["y"]: f["x"] for f in fireballs}
            self.fireball_motion = {
                row: x - self.fireball_previous.get(row, x)
                for row, x in current_fireballs.items()
            }
            self.fireball_previous = current_fireballs
            if not _objects(observation, "BonusPoints"):
                action = "FIRE"
            else:
                action = self._rivet(observation, p) if p is not None else "FIRE"
        else:
            if self.last_screen == "rivet":
                self.barrel_round += 1
                self.barrel_phase = "start"
            self.last_screen = "barrel"
            bonus = _objects(observation, "BonusPoints")
            if p is None or not bonus:
                action = "FIRE"
            else:
                action = self._barrel(observation, p)

        self.last_action = action
        return action


def make_policy():
    return Policy()
