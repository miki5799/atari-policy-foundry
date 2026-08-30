"""Grounded three-room Venture route mechanically ported to public objects.

The original RGB policy used magenta-pixel counts to distinguish hall and room,
a tiny player component for position, and public reward to mark treasure
events. This port uses Hallmonsters presence, the Player box center and Score
deltas. The phase program and searched thresholds are unchanged in spirit.

Original evidence was a 600-point three-room capability frontier. This object
port is not a reproduced result.
"""

from __future__ import annotations


POLICY_MANIFEST = {"imported": True, "grounded": True}


def _player_xy(observation):
    player = observation.first("Player")
    if player is None:
        return None
    return player.x + player.width / 2.0, player.y + player.height / 2.0


def _score(observation):
    score = observation.first("Score")
    return None if score is None or score.value is None else float(score.value)


def _mode(observation):
    return "hall" if observation.of("Hallmonsters") else "room"


class ThreeRoomRoute:
    def reset(self) -> None:
        self.mode = "unknown"
        self.room_steps = 0
        self.completed_first = False
        self.completed_second = False
        self.completed_third = False
        self.first_reward = False
        self.second_reward = False
        self.third_reward = False
        self.exit_phase = 0
        self.hall_phase = 0
        self.second_phase = 0
        self.third_phase = 0
        self.fourth_hall_phase = 0
        self.settle_steps = 0
        self.last_score = None

    def act(self, observation) -> str:
        visible_mode = _mode(observation)
        position = _player_xy(observation)
        score = _score(observation)
        reward = (
            0.0
            if score is None or self.last_score is None
            else max(0.0, score - self.last_score)
        )
        if score is not None:
            self.last_score = score

        if self.mode == "room" and visible_mode == "hall" and self.first_reward:
            if self.third_reward:
                self.completed_third = True
                self.third_reward = False
                self.third_phase = 0
            elif self.second_reward:
                self.completed_second = True
            else:
                self.completed_first = True

        if visible_mode != self.mode:
            self.mode = visible_mode
            self.room_steps = 0

        if reward > 0 and self.mode == "room" and self.completed_second:
            self.third_reward = True
        elif reward > 0 and self.mode == "room" and not self.completed_first:
            self.first_reward = True
        elif reward > 0 and self.mode == "room" and self.completed_first:
            self.second_reward = True

        if self.mode == "room":
            return self._room(position)
        return self._hall(position)

    def _room(self, position) -> str:
        self.room_steps += 1
        if self.completed_first:
            if self.completed_second:
                if self.completed_third:
                    return "NOOP"
                if self.room_steps <= 20:
                    return "NOOP"
                if not self.third_reward:
                    if self.third_phase == 0 and position and position[0] <= 32:
                        self.third_phase = 1
                    if self.third_phase == 1 and position and position[1] >= 86:
                        self.third_phase = 2
                    if self.third_phase == 2 and position and position[0] >= 124:
                        self.third_phase = 3
                    return ("LEFT", "DOWN", "RIGHT", "DOWN")[self.third_phase]
                if self.third_phase < 4:
                    self.third_phase = 4
                if self.third_phase == 4 and position and position[1] <= 56:
                    self.third_phase = 5
                return "UP" if self.third_phase == 4 else "RIGHT"

            if self.room_steps <= 20:
                return "NOOP"
            if not self.second_reward:
                if self.second_phase == 0 and position and position[1] >= 167:
                    self.second_phase = 1
                return ("DOWN", "LEFT")[self.second_phase]
            if self.second_phase == 1:
                self.second_phase = 2
            if self.second_phase == 2 and position and position[0] >= 132:
                self.second_phase = 3
            if self.second_phase == 3 and position and position[1] <= 58:
                self.second_phase = 4
                self.settle_steps = 0
            if self.second_phase == 2:
                return "RIGHT"
            if self.second_phase == 3:
                return "UP"
            if self.second_phase == 4:
                self.settle_steps += 1
                if self.settle_steps >= 8:
                    self.second_phase = 5
                return "NOOP"
            if self.second_phase == 5:
                if position and position[1] > 53:
                    return "UP"
                if position and position[1] < 50:
                    return "DOWN"
                if position:
                    self.second_phase = 6
                    self.settle_steps = 0
                return "NOOP"
            if self.second_phase == 6:
                self.settle_steps += 1
                if self.settle_steps >= 8:
                    self.second_phase = 7
                return "NOOP"
            return "RIGHT"

        if self.room_steps <= 20:
            return "NOOP"
        if not self.first_reward:
            return "DOWNLEFTFIRE"
        if self.exit_phase == 0 and position and position[0] >= 134:
            self.exit_phase = 1
        if self.exit_phase == 1 and position and position[1] <= 152:
            self.exit_phase = 2
        return ("RIGHT", "UP", "RIGHT")[self.exit_phase]

    def _hall(self, position) -> str:
        if not self.completed_first:
            y = position[1] if position else 178.0
            if y > 152:
                return "UP"
            if y < 147:
                return "DOWN"
            return "LEFT"

        if self.completed_second:
            if self.completed_third:
                if position:
                    x, y = position
                    if self.fourth_hall_phase == 0 and y <= 26:
                        self.fourth_hall_phase = 1
                    if self.fourth_hall_phase == 1 and x <= 10:
                        self.fourth_hall_phase = 2
                    if self.fourth_hall_phase == 2 and y >= 58:
                        self.fourth_hall_phase = 3
                return ("UP", "LEFT", "DOWN", "RIGHT")[self.fourth_hall_phase]
            if position:
                x, y = position
                if y >= 170 and x < 148:
                    return "RIGHT"
                if x >= 148 and y > 46:
                    return "UP"
                if y <= 46:
                    return "LEFT"
            return "UP"

        if position:
            x, y = position
            if self.hall_phase == 0 and y >= 176:
                self.hall_phase = 1
            if self.hall_phase == 1 and x >= 148:
                self.hall_phase = 2
            if self.hall_phase == 2 and y <= 122:
                self.hall_phase = 3
        return ("DOWN", "RIGHT", "UP", "LEFT")[self.hall_phase]


def make_policy() -> ThreeRoomRoute:
    policy = ThreeRoomRoute()
    policy.reset()
    return policy
