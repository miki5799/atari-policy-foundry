"""A compact RGB-only Venture policy.

The controller deliberately uses only exact pixels from the current public RGB
observation plus its own action/reward history.  Its first robust capability is
to repeatedly enter the lower-left chamber, collect its treasure, and convert
the otherwise awkward post-treasure state into a quick reset by sacrificing a
life.  This is a conservative starting point for later multi-room routing.
"""

from __future__ import annotations

from collections import deque

import numpy as np


MAGENTA = np.array((168, 48, 143), dtype=np.uint8)


def _small_magenta_centers(frame: np.ndarray) -> list[tuple[float, float]]:
    """Return centers of tiny magenta components below the HUD."""
    mask = np.all(frame == MAGENTA, axis=2)
    seen = np.zeros(mask.shape, dtype=bool)
    centers: list[tuple[float, float]] = []
    height, width = mask.shape
    for y, x in zip(*np.nonzero(mask)):
        if y < 25 or seen[y, x]:
            continue
        queue = deque([(int(y), int(x))])
        seen[y, x] = True
        points: list[tuple[int, int]] = []
        while queue:
            cy, cx = queue.popleft()
            points.append((cy, cx))
            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                ny, nx = cy + dy, cx + dx
                if 0 <= ny < height and 0 <= nx < width and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    queue.append((ny, nx))
        if len(points) <= 4:
            centers.append((sum(p[1] for p in points) / len(points), sum(p[0] for p in points) / len(points)))
    return centers


class VenturePolicy:
    """State machine learned from visible doorway and reward transitions."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.mode = "unknown"
        self.room_steps = 0
        self.got_treasure = False
        self.hall_background: np.ndarray | None = None

    def _hall_winky(self, frame: np.ndarray) -> tuple[float, float] | None:
        current = np.all(frame == MAGENTA, axis=2)
        if self.hall_background is None:
            self.hall_background = current.copy()
        # Static magenta pixels can be temporarily occluded by moving monsters,
        # splitting a wall into tiny components.  Only magenta newly drawn over
        # the reset background is evidence for the moving Winky dot.
        added = current & ~self.hall_background
        ys, xs = np.nonzero(added & (np.indices(added.shape)[0] >= 25))
        if len(xs):
            # Winky contributes two vertically adjacent pixels at one x.
            values, counts = np.unique(xs, return_counts=True)
            x = float(values[np.argmax(counts)])
            selected_y = ys[xs == round(x)]
            if len(selected_y):
                return x, float(selected_y.mean())
        # The reset dot itself is part of the background and therefore needs a
        # narrow explicit fallback.  This is visual-template matching, not a
        # hidden state assumption.
        if current[177:179, 67].any():
            return 67.0, 177.5
        return None

    def act(self, frame: np.ndarray, reward: float = 0.0) -> str:
        magenta_count = int(np.count_nonzero(np.all(frame == MAGENTA, axis=2)))
        visible_mode = "hall" if magenta_count > 4000 else "room"

        if visible_mode != self.mode:
            self.mode = visible_mode
            if visible_mode == "room":
                self.room_steps = 0
                self.got_treasure = False

        if reward > 0 and self.mode == "room":
            self.got_treasure = True

        if self.mode == "room":
            self.room_steps += 1
            # Chamber entry has a visible 20-decision settling interval.
            if self.room_steps <= 20:
                return "NOOP"
            if not self.got_treasure:
                # Follow the safe outer corridor while firing.  The diagonal is
                # clipped by its walls and reaches the 200-point treasure.
                return "DOWNLEFTFIRE"
            # A short upward route reliably meets a chamber monster and returns
            # to the hall much faster than waiting for the hallmonster timeout.
            return "UP"

        center = self._hall_winky(frame)
        if center is not None:
            _, y = center
            if y > 152:
                return "UP"
            if y < 147:
                return "DOWN"
            return "LEFT"
        # During brief flicker or collision frames, retain pressure toward the
        # nearby doorway; a later visible frame will correct vertical alignment.
        return "LEFT"


class VentureFrontierPolicy(VenturePolicy):
    """Capability branch that exits chamber one alive and reaches chamber two.

    The second chamber action is configurable only for bounded discovery probes;
    deployment uses the default conservative no-op while that room is unsolved.
    """

    def __init__(self, second_room_action: str = "NOOP") -> None:
        self.second_room_action = second_room_action
        super().__init__()

    def reset(self) -> None:
        super().reset()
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
        self.previous_visible_mode = "unknown"

    def act(self, frame: np.ndarray, reward: float = 0.0) -> str:
        magenta_count = int(np.count_nonzero(np.all(frame == MAGENTA, axis=2)))
        visible_mode = "hall" if magenta_count > 4000 else "room"
        if self.mode == "room" and visible_mode == "hall" and self.first_reward:
            if self.third_reward:
                # A full three-life HUD at this point distinguishes the clean
                # doorway return from a death/reset without hidden metadata.
                if magenta_count > 4560:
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
            self.room_steps += 1
            if self.completed_first:
                if self.completed_second:
                    if self.completed_third:
                        return "NOOP" if self.room_steps <= 20 else self.second_room_action
                    if self.room_steps <= 20:
                        return "NOOP"
                    positions = _small_magenta_centers(frame)
                    position = positions[-1] if positions else None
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
                positions = _small_magenta_centers(frame)
                position = positions[-1] if positions else None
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
            positions = _small_magenta_centers(frame)
            position = positions[-1] if positions else None
            if self.exit_phase == 0 and position and position[0] >= 134:
                self.exit_phase = 1
            if self.exit_phase == 1 and position and position[1] <= 152:
                self.exit_phase = 2
            return ("RIGHT", "UP", "RIGHT")[self.exit_phase]

        position = self._hall_winky(frame)
        if not self.completed_first:
            y = position[1] if position else 178.0
            if y > 152:
                return "UP"
            if y < 147:
                return "DOWN"
            return "LEFT"

        if self.completed_second:
            if self.completed_third:
                # Leave the just-closed upper-right doorway via the open top
                # edge, cross above both upper rooms, then descend to the
                # upper-left room's visible right-edge doorway.
                if position:
                    x, y = position
                    if self.fourth_hall_phase == 0 and y <= 26:
                        self.fourth_hall_phase = 1
                    if self.fourth_hall_phase == 1 and x <= 10:
                        self.fourth_hall_phase = 2
                    if self.fourth_hall_phase == 2 and y >= 58:
                        self.fourth_hall_phase = 3
                return ("UP", "LEFT", "DOWN", "RIGHT")[self.fourth_hall_phase]
            # From the clean Wall Room exit, go straight up the far-right hall
            # edge. After a chamber-three sacrifice, first cross the open bottom
            # edge from the reset pocket, then take the same ascent.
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
