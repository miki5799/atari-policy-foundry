"""Clone-free object/history Bank Heist pursuit policy.

Imported from the historical temporal parent.  The old temporal wrapper handed
the policy dictionaries for currently visible tracks, but the controller never
used tracker velocity or hidden action effects.  This port reads the equivalent
fields directly from `PolicyObservation` and keeps its own position history.
"""

from __future__ import annotations

import math
from collections import deque
from typing import Any


POLICY_MANIFEST = {"explicit_exceptions": 4}


MOTION = {
    "UP": (0, -1),
    "RIGHT": (1, 0),
    "LEFT": (-1, 0),
    "DOWN": (0, 1),
    "UPRIGHT": (1, -1),
    "UPLEFT": (-1, -1),
    "DOWNRIGHT": (1, 1),
    "DOWNLEFT": (-1, 1),
}


class TemporalParentPolicy:
    """Goal seeking with short memory for stalls, threats, and fire safety."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.positions: deque[tuple[float, float]] = deque(maxlen=7)
        self.recovery_action = "NOOP"
        self.recovery_left = 0
        self.last_motion = "RIGHT"
        self.fire_cooldown = 0
        self.step = 0

    def act(self, observation: Any) -> str:
        self.step += 1
        current = [
            obj for obj in observation.objects if not obj.hud
        ]
        player = next((obj for obj in current if obj.category == "Player"), None)
        if player is None:
            return self.last_motion
        px = _cx(player)
        py = _cy(player)
        self.positions.append((px, py))
        self.fire_cooldown = max(0, self.fire_cooldown - 1)

        banks = [obj for obj in current if obj.category == "Bank"]
        police = [obj for obj in current if obj.category == "Police"]
        if banks:
            target = min(
                banks,
                key=lambda item: abs(_cx(item) - px) + abs(_cy(item) - py),
            )
            desired = _direction(_cx(target) - px, _cy(target) - py)
        else:
            desired = _direction(151.0 - px, 45.0 - py)

        nearest_police = min(
            police,
            key=lambda item: math.hypot(_cx(item) - px, _cy(item) - py),
            default=None,
        )
        police_distance = (
            math.inf
            if nearest_police is None
            else math.hypot(_cx(nearest_police) - px, _cy(nearest_police) - py)
        )

        # A close pursuer is a more urgent target than the next bank.  Move away
        # while keeping one axis of goal progress so the behavior does not orbit.
        if nearest_police is not None and police_distance < 28.0:
            away_x = px - _cx(nearest_police)
            away_y = py - _cy(nearest_police)
            if abs(away_x) > abs(away_y):
                desired = "RIGHT" if away_x > 0 else "LEFT"
            else:
                desired = "DOWN" if away_y > 0 else "UP"

        stalled = (
            len(self.positions) == self.positions.maxlen
            and math.hypot(
                self.positions[-1][0] - self.positions[0][0],
                self.positions[-1][1] - self.positions[0][1],
            ) < 2.0
        )
        if stalled and self.recovery_left == 0:
            self.recovery_action = _rotate(self.last_motion, clockwise=(self.step // 13) % 2 == 0)
            self.recovery_left = 10
        if self.recovery_left:
            desired = self.recovery_action
            self.recovery_left -= 1

        motion = desired.replace("FIRE", "")
        if motion != "NOOP":
            self.last_motion = motion

        # Fire only with a nearby pursuer and after several stable movement
        # decisions. Sparse fire preserves fuel and avoids dense self-mines.
        if police_distance < 48.0 and self.fire_cooldown == 0 and self.recovery_left == 0:
            self.fire_cooldown = 18
            return motion + "FIRE" if motion != "NOOP" else "FIRE"
        return motion


def _cx(obj: Any) -> float:
    return float(obj.x) + float(obj.width) / 2.0


def _cy(obj: Any) -> float:
    return float(obj.y) + float(obj.height) / 2.0


def _direction(dx: float, dy: float) -> str:
    # Prefer a cardinal action near alignment; diagonal motion is otherwise a
    # useful hedge against sticky actions.
    horizontal = "RIGHT" if dx > 3.0 else "LEFT" if dx < -3.0 else ""
    vertical = "DOWN" if dy > 3.0 else "UP" if dy < -3.0 else ""
    return vertical + horizontal if vertical or horizontal else "NOOP"


def _rotate(action: str, *, clockwise: bool) -> str:
    vectors = {
        "UP": (0, -1), "RIGHT": (1, 0), "DOWN": (0, 1), "LEFT": (-1, 0),
        "UPRIGHT": (1, -1), "DOWNRIGHT": (1, 1),
        "DOWNLEFT": (-1, 1), "UPLEFT": (-1, -1),
    }
    x, y = vectors.get(action, (1, 0))
    rx, ry = (-y, x) if clockwise else (y, -x)
    return {
        (0, -1): "UP", (1, 0): "RIGHT", (0, 1): "DOWN", (-1, 0): "LEFT",
        (1, -1): "UPRIGHT", (1, 1): "DOWNRIGHT",
        (-1, 1): "DOWNLEFT", (-1, -1): "UPLEFT",
    }[(rx, ry)]


def make_policy() -> TemporalParentPolicy:
    return TemporalParentPolicy()
