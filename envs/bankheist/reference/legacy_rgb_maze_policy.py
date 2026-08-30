"""Visual-only Bank Heist policy with maze planning and lightweight memory."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

import numpy as np


WALL = np.array([162, 162, 42], dtype=np.uint8)
BANK = np.array([142, 142, 142], dtype=np.uint8)
CAR = np.array([162, 98, 33], dtype=np.uint8)
POLICE = np.array([24, 26, 167], dtype=np.uint8)

DIRECTION_ACTION = {
    (-1, 0): "UP",
    (1, 0): "DOWN",
    (0, -1): "LEFT",
    (0, 1): "RIGHT",
}
FIRE_ACTION = {
    "UP": "UPFIRE",
    "DOWN": "DOWNFIRE",
    "LEFT": "LEFTFIRE",
    "RIGHT": "RIGHTFIRE",
}
OPPOSITE = {"UP": "DOWN", "DOWN": "UP", "LEFT": "RIGHT", "RIGHT": "LEFT"}


def components(mask: np.ndarray) -> list[tuple[int, tuple[int, int, int, int], tuple[float, float]]]:
    """Return (area, bbox x0/y0/x1/y1, centroid y/x) for 4-connected pixels."""
    height, width = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    result = []
    for y, x in np.argwhere(mask):
        if seen[y, x]:
            continue
        stack = [(int(y), int(x))]
        seen[y, x] = True
        points = []
        while stack:
            py, px = stack.pop()
            points.append((py, px))
            for ny, nx in ((py - 1, px), (py + 1, px), (py, px - 1), (py, px + 1)):
                if 0 <= ny < height and 0 <= nx < width and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
        ys = [point[0] for point in points]
        xs = [point[1] for point in points]
        result.append(
            (
                len(points),
                (min(xs), min(ys), max(xs), max(ys)),
                (float(sum(ys)) / len(ys), float(sum(xs)) / len(xs)),
            )
        )
    return result


@dataclass
class Route:
    target: tuple[int, int]
    path: list[tuple[int, int]]


class BankHeistPolicy:
    """Plans over visible road pixels and tracks only policy-visible history."""

    def __init__(self, fire_interval: int = 5, frontier_mode: bool = False) -> None:
        self.step = 0
        self.wall_mask: np.ndarray | None = None
        self.free: np.ndarray | None = None
        self.map_signature: np.ndarray | None = None
        self.position: tuple[float, float] | None = None
        self.previous_position: tuple[float, float] | None = None
        self.last_action = "RIGHT"
        self.motion_action: str | None = None
        self.same_direction_steps = 0
        self.stuck_steps = 0
        self.route: Route | None = None
        self.bank_target: tuple[int, int] | None = None
        self.visible_banks: list[tuple[int, int]] = []
        self.banks_robbed = 0
        self.last_reward = 0.0
        self.patrol_index = 0
        self.last_fire_step = -100
        self.last_bank_step = -100
        self.last_police_seen_step = -100
        self.last_police_kill_step = -100
        self.recovery_action: str | None = None
        self.recovery_until = -1
        self.pursuit_action: str | None = None
        self.pursuit_until = -1
        self.fire_interval = fire_interval
        self.frontier_mode = frontier_mode
        self.evasion_target: tuple[int, int] | None = None
        self.cached_police_distance: np.ndarray | None = None

    @staticmethod
    def _pixel_mask(pixels: np.ndarray, color: np.ndarray) -> np.ndarray:
        return np.all(pixels == color, axis=2)

    def _refresh_map(self, pixels: np.ndarray) -> None:
        wall = self._pixel_mask(pixels, WALL)
        signature = wall[38:177].copy()
        changed = self.map_signature is None or np.count_nonzero(signature != self.map_signature) > 180
        if not changed:
            return
        self.wall_mask = wall
        self.map_signature = signature
        blocked = wall.copy()
        # Approximate the car footprint while leaving enough tolerance for the
        # game's permissive corridor-edge collision box.
        dilated = np.zeros_like(blocked)
        for dy in range(-2, 3):
            for dx in range(-3, 4):
                shifted = np.zeros_like(blocked)
                y0, y1 = max(0, dy), min(blocked.shape[0], blocked.shape[0] + dy)
                x0, x1 = max(0, dx), min(blocked.shape[1], blocked.shape[1] + dx)
                shifted[y0:y1, x0:x1] = blocked[y0 - dy : y1 - dy, x0 - dx : x1 - dx]
                dilated |= shifted
        self.free = ~dilated
        self.free[:38] = False
        self.free[177:] = False
        self.free[:, :7] = False
        self.free[:, 153:] = False
        self.route = None
        self.bank_target = None
        self.visible_banks = []
        self.banks_robbed = 0
        self.patrol_index = 0
        self.evasion_target = None
        self.cached_police_distance = None

    def _detect_banks(self, pixels: np.ndarray) -> list[tuple[int, int]]:
        mask = self._pixel_mask(pixels, BANK)
        mask[:38] = False
        mask[177:] = False
        banks = []
        for area, bbox, centroid in components(mask):
            x0, y0, x1, y1 = bbox
            if 18 <= area <= 60 and 4 <= x1 - x0 <= 11 and 4 <= y1 - y0 <= 9:
                banks.append((round(centroid[0]), round(centroid[1])))
        return banks

    def _detect_car(self, pixels: np.ndarray) -> tuple[float, float] | None:
        mask = self._pixel_mask(pixels, CAR)
        mask[:38] = False
        mask[177:] = False
        candidates = []
        for area, bbox, centroid in components(mask):
            x0, y0, x1, y1 = bbox
            if 5 <= area <= 55 and x1 - x0 <= 11 and y1 - y0 <= 9:
                candidates.append((area, centroid))
        if not candidates:
            return None
        reference = self.position
        if reference is None:
            # The initial getaway car enters through the left passage.
            return min(candidates, key=lambda item: item[1][1])[1]
        nearby = [item for item in candidates if (item[1][0] - reference[0]) ** 2 + (item[1][1] - reference[1]) ** 2 <= 14**2]
        if nearby:
            # Sprite pixels can split into two components while overlapping a
            # bank. Weight all nearby pieces to recover the full centroid.
            total = sum(item[0] for item in nearby)
            return (
                sum(item[0] * item[1][0] for item in nearby) / total,
                sum(item[0] * item[1][1] for item in nearby) / total,
            )
        return min(candidates, key=lambda item: (item[1][0] - reference[0]) ** 2 + (item[1][1] - reference[1]) ** 2)[1]

    def _detect_police(self, pixels: np.ndarray) -> list[tuple[float, float]]:
        mask = self._pixel_mask(pixels, POLICE)
        mask[:38] = False
        mask[177:] = False
        result = []
        for area, bbox, centroid in components(mask):
            x0, y0, x1, y1 = bbox
            if 6 <= area <= 35 and x1 - x0 <= 11 and y1 - y0 <= 9:
                result.append(centroid)
        return result

    def _nearest_free(self, point: tuple[float, float]) -> tuple[int, int] | None:
        assert self.free is not None
        cy, cx = round(point[0]), round(point[1])
        for radius in range(0, 9):
            options = []
            for y in range(max(38, cy - radius), min(177, cy + radius + 1)):
                for x in range(max(7, cx - radius), min(153, cx + radius + 1)):
                    if self.free[y, x]:
                        options.append((abs(y - cy) + abs(x - cx), y, x))
            if options:
                _, y, x = min(options)
                return y, x
        return None

    def _plan(self, start_float: tuple[float, float], goals: list[tuple[int, int]]) -> Route | None:
        assert self.free is not None
        start = self._nearest_free(start_float)
        goal_cells = [(goal, self._nearest_free(goal)) for goal in goals]
        goal_cells = [(goal, cell) for goal, cell in goal_cells if cell is not None]
        if start is None or not goal_cells:
            return None
        queue = deque([start])
        previous: dict[tuple[int, int], tuple[int, int] | None] = {start: None}
        destination = None
        chosen_goal = None
        while queue:
            point = queue.popleft()
            for goal, cell in goal_cells:
                assert cell is not None
                if abs(point[0] - cell[0]) + abs(point[1] - cell[1]) <= 4:
                    destination, chosen_goal = point, goal
                    queue.clear()
                    break
            if destination is not None:
                break
            y, x = point
            for nxt in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                ny, nx = nxt
                if 38 <= ny < 177 and 7 <= nx < 153 and self.free[ny, nx] and nxt not in previous:
                    previous[nxt] = point
                    queue.append(nxt)
        if destination is None or chosen_goal is None:
            return None
        path = []
        point: tuple[int, int] | None = destination
        while point is not None:
            path.append(point)
            point = previous[point]
        return Route(chosen_goal, list(reversed(path)))

    @staticmethod
    def _route_direction(path: list[tuple[int, int]]) -> tuple[int, int] | None:
        if len(path) < 2:
            return None
        runs: list[tuple[tuple[int, int], int]] = []
        current = None
        length = 0
        for first, second in zip(path, path[1:]):
            direction = (second[0] - first[0], second[1] - first[1])
            if direction == current:
                length += 1
            else:
                if current is not None:
                    runs.append((current, length))
                current, length = direction, 1
            if sum(run_length for _, run_length in runs) + length >= 16:
                break
        if current is not None:
            runs.append((current, length))
        # Tiny first runs are center-alignment artifacts, not real turns.
        for direction, run_length in runs:
            if run_length >= 7:
                return direction
        return runs[0][0] if runs else None

    @staticmethod
    def _first_run(path: list[tuple[int, int]]) -> tuple[tuple[int, int] | None, int]:
        if len(path) < 2:
            return None, 0
        direction = (path[1][0] - path[0][0], path[1][1] - path[0][1])
        length = 0
        for first, second in zip(path, path[1:]):
            current = (second[0] - first[0], second[1] - first[1])
            if current != direction:
                break
            length += 1
        return direction, length

    def _patrol_goals(self) -> list[tuple[int, int]]:
        assert self.free is not None
        candidates = [(65, 135), (170, 140), (170, 15), (65, 20), (112, 140), (112, 15)]
        goals = []
        for point in candidates:
            cell = self._nearest_free(point)
            if cell is not None:
                goals.append(cell)
        if not goals:
            ys, xs = np.where(self.free)
            if len(ys):
                goals.append((int(ys[len(ys) // 2]), int(xs[len(xs) // 2])))
        return goals

    def _distance_field(self, sources: list[tuple[float, float]]) -> np.ndarray:
        assert self.free is not None
        distance = np.full(self.free.shape, -1, dtype=np.int16)
        queue: deque[tuple[int, int]] = deque()
        for source in sources:
            cell = self._nearest_free(source)
            if cell is not None and distance[cell] < 0:
                distance[cell] = 0
                queue.append(cell)
        while queue:
            y, x = queue.popleft()
            for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 38 <= ny < 177 and 7 <= nx < 153 and self.free[ny, nx] and distance[ny, nx] < 0:
                    distance[ny, nx] = distance[y, x] + 1
                    queue.append((ny, nx))
        return distance

    def _bank_is_safe(self, bank: tuple[int, int], police: list[tuple[float, float]]) -> bool:
        if not police:
            return True
        police_distance = self._distance_field(police)
        cell = self._nearest_free(bank)
        return cell is not None and (police_distance[cell] < 0 or police_distance[cell] > 78)

    def _choose_evasion_target(
        self, position: tuple[float, float], police: list[tuple[float, float]]
    ) -> tuple[int, int] | None:
        assert self.free is not None
        if not police:
            patrol = self._patrol_goals()
            return patrol[self.patrol_index % len(patrol)] if patrol else None
        from_car = self._distance_field([position])
        from_police = self._distance_field(police)
        best: tuple[float, tuple[int, int]] | None = None
        for y in range(40, 175, 3):
            for x in range(9, 151, 3):
                travel = int(from_car[y, x])
                danger = int(from_police[y, x])
                if travel < 28 or travel > 105 or danger < 0:
                    continue
                if self.banks_robbed < 9 and y < 58 and x > 132:
                    continue
                degree = sum(
                    0 <= ny < 210 and 0 <= nx < 160 and self.free[ny, nx]
                    for ny, nx in ((y - 2, x), (y + 2, x), (y, x - 2), (y, x + 2))
                )
                if degree < 2:
                    continue
                score = danger * 5.0 + min(travel, 70) - abs(travel - 55) * 0.15
                if best is None or score > best[0]:
                    best = (score, (y, x))
        return best[1] if best is not None else None

    def _direction_clear(self, position: tuple[float, float], action: str, distance: int = 6) -> bool:
        if self.free is None:
            return True
        delta = {"UP": (-1, 0), "DOWN": (1, 0), "LEFT": (0, -1), "RIGHT": (0, 1)}[action]
        y = round(position[0] + delta[0] * distance)
        x = round(position[1] + delta[1] * distance)
        return 0 <= y < self.free.shape[0] and 0 <= x < self.free.shape[1] and bool(self.free[y, x])

    def _wall_follow(self, position: tuple[float, float], fallback: str) -> str:
        if self.step <= self.pursuit_until and self.pursuit_action is not None:
            return self.pursuit_action
        heading = self.motion_action or fallback
        right = {"UP": "RIGHT", "RIGHT": "DOWN", "DOWN": "LEFT", "LEFT": "UP"}[heading]
        left = {"UP": "LEFT", "LEFT": "DOWN", "DOWN": "RIGHT", "RIGHT": "UP"}[heading]
        reverse = OPPOSITE[heading]
        if self._direction_clear(position, right, 7):
            chosen = right
        elif self._direction_clear(position, heading, 9):
            chosen = heading
        elif self._direction_clear(position, left, 7):
            chosen = left
        else:
            chosen = reverse
        if chosen != heading:
            self.pursuit_action = chosen
            self.pursuit_until = self.step + 3
        return chosen

    @staticmethod
    def _police_ahead(
        position: tuple[float, float], action: str, police: list[tuple[float, float]], distance: float = 36
    ) -> bool:
        py, px = position
        for ey, ex in police:
            if action == "RIGHT" and 0 < ex - px < distance and abs(py - ey) < 8:
                return True
            if action == "LEFT" and 0 < px - ex < distance and abs(py - ey) < 8:
                return True
            if action == "DOWN" and 0 < ey - py < distance and abs(px - ex) < 8:
                return True
            if action == "UP" and 0 < py - ey < distance and abs(px - ex) < 8:
                return True
        return False

    def act(self, pixels: np.ndarray, reward: float = 0.0) -> str:
        self.step += 1
        self.last_reward = reward
        self._refresh_map(pixels)
        banks_now = self._detect_banks(pixels)
        gray_count = int(np.count_nonzero(self._pixel_mask(pixels, BANK)))
        # The game periodically flashes most of the playfield gray. That is a
        # policy-visible animation frame, not the disappearance of every bank.
        if gray_count < 1_000:
            self.visible_banks = banks_now
        banks = self.visible_banks
        police = self._detect_police(pixels)
        if police:
            self.last_police_seen_step = self.step
        else:
            self.cached_police_distance = None
        detected = self._detect_car(pixels)
        if detected is None:
            if reward > 0:
                self.last_police_kill_step = self.step
            self.stuck_steps += 1
            return "NOOP"

        self.previous_position, old_position = self.position, self.position
        self.position = detected
        if old_position is not None:
            dy, dx = detected[0] - old_position[0], detected[1] - old_position[1]
            if abs(dx) >= 0.8 and abs(dx) >= abs(dy):
                self.motion_action = "RIGHT" if dx > 0 else "LEFT"
            elif abs(dy) >= 0.8:
                self.motion_action = "DOWN" if dy > 0 else "UP"
        if old_position is not None and abs(detected[0] - old_position[0]) + abs(detected[1] - old_position[1]) < 0.6:
            self.stuck_steps += 1
        else:
            self.stuck_steps = 0

        collected_bank = False
        if self.bank_target is not None and reward > 0:
            if abs(detected[0] - self.bank_target[0]) + abs(detected[1] - self.bank_target[1]) < 14:
                self.banks_robbed += 1
                self.last_bank_step = self.step
                self.bank_target = None
                self.route = None
                collected_bank = True
        if reward > 0 and not collected_bank:
            self.last_police_kill_step = self.step
        if gray_count < 1_000 and self.bank_target is not None and self.bank_target not in banks:
            self.bank_target = None

        goals: list[tuple[int, int]]
        active_banks = banks
        if self.frontier_mode and self.banks_robbed >= 2:
            if self.step - self.last_bank_step < 45:
                active_banks = []
            elif police:
                if self.cached_police_distance is None or self.step % 6 == 0:
                    self.cached_police_distance = self._distance_field(police)
                police_distance = self.cached_police_distance
                safe = []
                for bank in banks:
                    cell = self._nearest_free(bank)
                    if cell is not None and (police_distance[cell] < 0 or police_distance[cell] > 78):
                        safe.append(bank)
                active_banks = safe
        bank_cooldown = bool(self.frontier_mode and banks and not active_banks)
        if self.banks_robbed >= 9:
            # The upper-right opening is the irreversible next-town passage.
            goals = [(49, 149)]
        elif active_banks and not bank_cooldown:
            goals = active_banks
        else:
            if self.frontier_mode:
                if self.evasion_target is None or self.step % 30 == 0:
                    self.evasion_target = self._choose_evasion_target(detected, police)
                goals = [self.evasion_target] if self.evasion_target is not None else []
            else:
                patrol = self._patrol_goals()
                goals = [patrol[self.patrol_index % len(patrol)]] if patrol else []

        need_plan = self.route is None or self.route.target not in goals or self.step % 3 == 0
        if need_plan and goals:
            planned = self._plan(detected, goals)
            if planned is not None:
                if not self.frontier_mode and (not banks or bank_cooldown) and self.route is not None and len(planned.path) < 7:
                    self.patrol_index += 1
                    patrol = self._patrol_goals()
                    planned = self._plan(detected, [patrol[self.patrol_index % len(patrol)]]) if patrol else None
                self.route = planned
                if active_banks and not bank_cooldown and planned is not None:
                    self.bank_target = planned.target

        direction = self._route_direction(self.route.path) if self.route is not None else None
        if self.route is not None and len(self.route.path) >= 2 and self.stuck_steps >= 2:
            first, second = self.route.path[0], self.route.path[1]
            direction = (second[0] - first[0], second[1] - first[1])
        if direction is None:
            self.patrol_index += 1
            direction = (0, 1)
        action = DIRECTION_ACTION[direction]

        # Do not leak into the irreversible upper-right passage before the
        # nine-bank fuel refill/bonus condition. The same passage remains the
        # explicit goal once the counter reaches nine.
        if self.banks_robbed < 9 and detected[0] < 58 and detected[1] > 132 and action == "RIGHT":
            action = "DOWN"

        # Avoid rapid U-turns caused by one-pixel route corrections. Besides
        # being poor pursuit driving, those reversals can run over our own mine.
        if self.motion_action is not None and action == OPPOSITE[self.motion_action] and self.stuck_steps < 5:
            action = self.motion_action
        if self.stuck_steps >= 4:
            if self.motion_action in ("RIGHT", "LEFT"):
                recovery = ("UP", "DOWN", self.motion_action, OPPOSITE[self.motion_action])
            elif self.motion_action in ("UP", "DOWN"):
                recovery = ("RIGHT", "LEFT", self.motion_action, OPPOSITE[self.motion_action])
            else:
                recovery = ("RIGHT", "UP", "LEFT", "DOWN")
            action = recovery[((self.stuck_steps - 4) // 3) % len(recovery)]

        if action == self.last_action:
            self.same_direction_steps += 1
        else:
            self.same_direction_steps = 0
        self.last_action = action

        aligned_behind = False
        py, px = detected
        for ey, ex in police:
            if action == "RIGHT" and 6 < px - ex < 45 and abs(py - ey) < 7:
                aligned_behind = True
            elif action == "LEFT" and 6 < ex - px < 45 and abs(py - ey) < 7:
                aligned_behind = True
            elif action == "DOWN" and 6 < py - ey < 45 and abs(px - ex) < 7:
                aligned_behind = True
            elif action == "UP" and 6 < ey - py < 45 and abs(px - ex) < 7:
                aligned_behind = True

        # Drop immediately into a pursuer's line; otherwise leave sparse mines
        # on long straight runs so the three pursuit cars can create new banks.
        route_direction, route_run = self._first_run(self.route.path) if self.route is not None else (None, 0)
        action_direction = {"UP": (-1, 0), "DOWN": (1, 0), "LEFT": (0, -1), "RIGHT": (0, 1)}[action]
        escape_room = not self.frontier_mode or self._direction_clear(detected, action, distance=24) or (
            route_direction == action_direction and route_run >= 18
        )
        should_fire = self.stuck_steps == 0 and escape_room and (aligned_behind or (
            self.banks_robbed > 0 and self.same_direction_steps >= 3 and self.step % self.fire_interval == 0
        ))
        if should_fire and self.step - self.last_fire_step >= 5:
            self.last_fire_step = self.step
            return FIRE_ACTION[action]
        return action


def make_policy(fire_interval: int = 5, frontier_mode: bool = False) -> BankHeistPolicy:
    return BankHeistPolicy(fire_interval=fire_interval, frontier_mode=frontier_mode)
