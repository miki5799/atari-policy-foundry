"""Interpretable object-only policy for Montezuma's Revenge.

The policy is a closed-loop skill graph using only public object observations
plus its own requested-action history.  Clone state is never available here.
"""

from __future__ import annotations


def _one(observation, category):
    return next((obj for obj in observation.objects if obj.category == category), None)


class MontezumaPolicy:
    """Closed-loop first-room key-and-door policy."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.stage = "descend_center"
        self.last_lives = None
        self.recovering = False
        self.floor_phase = None
        self.previous_skull_x = None
        self.stage_steps = 0

    def _change(self, stage):
        if stage != self.stage:
            self.stage = stage
            self.stage_steps = 0
            self.floor_phase = None

    def _cross_floor(self, observation, direction):
        """Cross the skull using a velocity-conditioned tap-jump model."""
        player = _one(observation, "Player")
        skull = _one(observation, "Skull")
        walk = "LEFT" if direction < 0 else "RIGHT"
        jump = "LEFTFIRE" if direction < 0 else "RIGHTFIRE"

        if self.floor_phase == "close":
            if skull is not None:
                if direction < 0:
                    gap_after_release = player.x - (skull.x + skull.width)
                else:
                    gap_after_release = skull.x - (player.x + player.width)
                # Sticky carry-over can turn the requested release into a
                # partial walk.  Observe that effect and omit the planned
                # closing step when the collision intervals are already near.
                if gap_after_release <= 7.0:
                    self.floor_phase = "air"
                    return jump
            self.floor_phase = "tap"
            return walk
        if self.floor_phase == "tap":
            self.floor_phase = "air"
            return jump
        if self.floor_phase == "air":
            if player.y >= 158:
                self.floor_phase = None
            return walk

        if skull is None:
            return walk
        ahead = skull.x < player.x if direction < 0 else skull.x > player.x
        if not ahead:
            return walk

        velocity = 0.0
        if self.previous_skull_x is not None:
            velocity = max(-1.0, min(1.0, skull.x - self.previous_skull_x))
        if direction < 0:
            edge_gap = player.x - (skull.x + skull.width)
            closing_rate = 4.0 + velocity
        else:
            edge_gap = skull.x - (player.x + player.width)
            closing_rate = 4.0 - velocity

        # Release, close for one decision, tap fire once, then preserve full
        # horizontal speed with plain walking through the airborne arc.
        if edge_gap <= max(7.0, 2.0 * closing_rate + 1.0):
            self.floor_phase = "close"
            return "NOOP"
        return walk

    def act(self, observation):
        self.stage_steps += 1
        player = _one(observation, "Player")
        life = _one(observation, "Life")
        score_obj = _one(observation, "Score")
        skull_now = _one(observation, "Skull")
        score = int(score_obj.value or 0) if score_obj else 0
        lives = int(life.value) if life and life.value is not None else None

        if self.last_lives is not None and lives is not None and lives < self.last_lives:
            self.recovering = True
        self.last_lives = lives

        if player is None:
            return "NOOP"

        # A death does not erase collected score.  Recover at the public spawn
        # pose, then either replay the room or head directly to the opened route.
        if self.recovering:
            if abs(player.x - 76) <= 4 and abs(player.y - 73) <= 2:
                self.recovering = False
                self._change("top_runup" if score >= 100 else "descend_center")
            else:
                return "NOOP"

        # Stage-local watchdogs recover from a sticky-action stall by returning
        # to the nearest visually recognizable capability boundary.
        if self.stage_steps > 180 and score < 400:
            if player.y <= 75 and 68 <= player.x <= 88:
                self._change("top_runup" if score >= 100 else "descend_center")
            elif player.y >= 158:
                self._change("cross_right" if score >= 100 else "cross_left")
            else:
                self.recovering = True
                return "NOOP"

        if self.stage == "descend_center":
            if player.y < 114:
                return "DOWN"
            self._change("rope_jump_one")

        if self.stage == "rope_jump_one":
            if player.y >= 115 and player.x >= 90:
                self._change("rope_release_one")
                return "NOOP"
            return "RIGHTFIRE"

        if self.stage == "rope_release_one":
            self._change("rope_jump_two")
            return "RIGHTFIRE"

        if self.stage == "rope_jump_two":
            if player.x >= 106:
                self._change("rope_descend")
                return "DOWN"
            return "RIGHTFIRE"

        if self.stage == "rope_descend":
            if player.y >= 123:
                self._change("rope_release_right")
                return "NOOP"
            return "DOWN"

        if self.stage == "rope_release_right":
            self._change("rope_dismount_right")
            return "RIGHTFIRE"

        if self.stage == "rope_dismount_right":
            if player.y >= 115 and player.x >= 124:
                self._change("align_right_down")
                return "NOOP"
            return "RIGHTFIRE"

        if self.stage == "align_right_down":
            if player.y >= 158:
                self._change("release_floor_left")
                return "NOOP"
            elif player.x < 129:
                return "RIGHT"
            else:
                return "DOWN"

        if self.stage == "release_floor_left":
            self._change("cross_left")
            return "LEFT"

        if self.stage == "cross_left":
            if player.x <= 26 and player.y >= 158:
                self._change("climb_left")
            else:
                action = self._cross_floor(observation, -1)
                self.previous_skull_x = None if skull_now is None else skull_now.x
                return action

        if self.stage == "climb_left":
            if player.y <= 117:
                self._change("collect_key")
            elif player.x > 22:
                return "LEFT"
            elif player.x < 18:
                return "RIGHT"
            else:
                return "UP"

        if self.stage == "collect_key":
            if _one(observation, "Key") is None or score >= 100:
                self._change("descend_left")
                return "NOOP"
            return "LEFTFIRE"

        if self.stage == "descend_left":
            if player.y < 115:
                return "NOOP"
            if player.y >= 158:
                self._change("release_floor_right")
                return "NOOP"
            elif player.x < 19:
                return "RIGHT"
            else:
                return "DOWN"

        if self.stage == "release_floor_right":
            self._change("cross_right")
            return "RIGHT"

        if self.stage == "cross_right":
            if player.x >= 130 and player.y >= 158:
                self._change("climb_right")
            else:
                action = self._cross_floor(observation, 1)
                self.previous_skull_x = None if skull_now is None else skull_now.x
                return action

        if self.stage == "climb_right":
            if player.y <= 117:
                self._change("return_rope_release")
                return "NOOP"
            if player.x < 130:
                return "RIGHT"
            if player.x > 134:
                return "LEFT"
            return "UP"

        if self.stage == "return_rope_release":
            self._change("return_rope_jump")
            return "LEFTFIRE"

        if self.stage == "return_rope_jump":
            if player.x <= 114 and player.y >= 110:
                self._change("return_rope_capture")
                return "UP"
            return "LEFTFIRE"

        if self.stage == "return_rope_capture":
            if player.x <= 109:
                self._change("return_rope_down")
                return "DOWN"
            return "UP"

        if self.stage == "return_rope_down":
            if player.y >= 123:
                self._change("return_rope_release_left")
                return "NOOP"
            return "DOWN"

        if self.stage == "return_rope_release_left":
            self._change("return_center")
            return "LEFTFIRE"

        if self.stage == "return_center":
            if player.y >= 115 and player.x <= 77:
                self._change("climb_center")
                return "UP"
            return "LEFTFIRE"

        if self.stage == "climb_center":
            if player.y <= 74:
                self._change("top_runup")
            else:
                return "UP"

        if self.stage == "top_runup":
            if player.x >= 79:
                self._change("top_release")
                return "NOOP"
            return "RIGHT"

        if self.stage == "top_release":
            self._change("top_jump")
            return "RIGHTFIRE"

        if self.stage == "top_jump":
            if player.y <= 74 and player.x >= 103:
                self._change("open_right_door")
                return "RIGHT"
            return "RIGHTFIRE"

        if self.stage == "open_right_door":
            barriers = [obj for obj in observation.objects if obj.category == "Barrier"]
            if score >= 400 and not barriers and player.x < 20:
                self._change("hall_to_ladder")
                return "RIGHT"
            return "RIGHT"

        if self.stage == "hall_to_ladder":
            if _one(observation, "Sword") is not None:
                self._change("sword_descend")
                return "DOWN"
            if player.y <= 75 and player.x < 73:
                return "RIGHT"
            return "DOWN"

        if self.stage == "sword_descend":
            if player.y >= 72:
                self._change("sword_approach")
            else:
                return "DOWN"

        if self.stage == "sword_approach":
            if player.x <= 20:
                self._change("collect_sword")
                return "LEFTFIRE"
            return "LEFT"

        if self.stage == "collect_sword":
            if score >= 500 or _one(observation, "Sword") is None:
                self._change("sword_exit_left")
                return "NOOP"
            return "LEFTFIRE"

        if self.stage == "sword_exit_left":
            if _one(observation, "Torch") is not None and player.x > 140:
                self._change("torch_room_exit")
            return "NOOP"

        # The upper-right platform in the torch room is itself a passage.  The
        # previous policy mistook it for a dead end and never tried the visible
        # boundary.  Cross into the short ladder corridor and align by sight.
        if self.stage == "torch_room_exit":
            ladder = _one(observation, "Ladder")
            platforms = [obj for obj in observation.objects if obj.category == "Platform"]
            if (
                _one(observation, "Torch") is None
                and ladder is not None
                and ladder.y <= 55
                and any(platform.width >= 150 for platform in platforms)
            ):
                self._change("upper_corridor_ladder")
            else:
                return "RIGHT"

        if self.stage == "upper_corridor_ladder":
            ladder = _one(observation, "Ladder")
            if ladder is not None and ladder.height >= 90:
                self._change("skull_shaft_climb")
            elif player.x < 72:
                return "RIGHT"
            elif player.x > 80:
                return "LEFT"
            else:
                return "UP"

        # Climb into the skull chamber.  Remaining on the ladder at its public
        # endpoint makes the first skull contact the carried sword, yielding
        # 2,000 points.  Inventory disappearance is the observable cue to flee
        # left before the second skull arrives.
        if self.stage == "skull_shaft_climb":
            if player.y <= 73:
                self._change("skull_sword_wait")
            else:
                return "UP"

        if self.stage == "skull_sword_wait":
            if _one(observation, "Sword_HUD") is None or score >= 2500:
                self._change("skull_escape_left")
                return "LEFT"
            return "UP"

        if self.stage == "skull_escape_left":
            ladders = [obj for obj in observation.objects if obj.category == "Ladder"]
            if len(ladders) >= 3:
                self._change("frontier_hold")
                return "NOOP"
            return "LEFT"

        # The capability frontier is explicit: do not turn an unqualified room
        # into accidental deaths or repetitive reward farming.
        return "NOOP"

POLICY_MANIFEST = {"imported": True, "grounded": True}


def make_policy() -> MontezumaPolicy:
    return MontezumaPolicy()
