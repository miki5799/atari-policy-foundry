"""Frostbite ladder controller.

Rows are a ladder: shore at the top, four ice rows below.  A traversal of the
ladder is worth one iceblock per row whose ice is still white, so the policy
shuttles down and up, jumping only when a plate on the destination row will be
under the player at landing time.
"""

from __future__ import annotations

POLICY_MANIFEST = {
    "notes": "row ladder with predicted landing windows",
}

# Player standing y, top to bottom: shore, then the four ice rows.
ROW_Y = (56.0, 82.0, 108.0, 134.0, 160.0)
# The FloatingBlock y that belongs to each ice row.
PLATE_Y = (None, 96.0, 122.0, 148.0, 174.0)

JUMP_STEPS = 7          # decisions from pressing a jump to standing again
AIR_SPEED = 1.0         # px per decision of lateral steering while airborne
SCREEN_W = 160.0
PLAYER_W = 8.0

# A plate supports the player while player.x lies in
# [plate.x - SUPPORT_SLACK, plate.x + plate.width - SUPPORT_BITE].
SUPPORT_SLACK = 5.0
SUPPORT_BITE = 3.0
LANDING_MARGIN = 3.0    # px of window given up at each end when committing

HAZARDS = ("Bird", "Crab", "Clam")
HAZARD_CLEARANCE = 14.0

IGLOO_X = 124.0         # where to stand on the shore to enter a finished igloo


def _wrapped_delta(new: float, old: float) -> float:
    d = new - old
    while d > SCREEN_W / 2:
        d -= SCREEN_W
    while d < -SCREEN_W / 2:
        d += SCREEN_W
    return d


class LadderPolicy:
    def reset(self) -> None:
        self.step = 0
        self.descending = True
        self.prev_plates: dict[float, list[float]] = {}
        self.row_velocity: dict[float, float] = {}
        self.prev_hazards: dict[str, float] = {}
        self.hazard_velocity: dict[str, float] = {}
        self.mode = "start"
        self.target_row: int | None = None
        self.jump_step = -99

    # ------------------------------------------------------------ tracking
    def _track(self, observation) -> None:
        plates: dict[float, list[float]] = {}
        for o in observation.of("FloatingBlock"):
            plates.setdefault(o.y, []).append(o.x)
        for y, xs in plates.items():
            xs.sort()
            old = self.prev_plates.get(y)
            if old and len(old) == len(xs):
                deltas = sorted(_wrapped_delta(n, o) for n, o in zip(xs, old))
                v = deltas[len(deltas) // 2]
                if abs(v) <= 4.0:
                    prior = self.row_velocity.get(y)
                    self.row_velocity[y] = v if prior is None else 0.5 * prior + 0.5 * v
        self.prev_plates = plates

        hazards: dict[str, float] = {}
        for o in observation.objects:
            if o.category in HAZARDS or o.category == "GreenFish":
                key = f"{o.category}:{o.y}:{round(o.x / 32)}"
                hazards[key] = o.x
        for key, x in hazards.items():
            if key in self.prev_hazards:
                v = _wrapped_delta(x, self.prev_hazards[key])
                if abs(v) <= 4.0:
                    prior = self.hazard_velocity.get(key)
                    self.hazard_velocity[key] = v if prior is None else 0.5 * prior + 0.5 * v
        self.prev_hazards = hazards

    def _velocity(self, y: float) -> float:
        return self.row_velocity.get(y, 0.0)

    # ------------------------------------------------------------- geometry
    def _plates(self, observation, row: int):
        y = PLATE_Y[row]
        if y is None:
            return []
        return [o for o in observation.of("FloatingBlock") if o.y == y]

    def _window(self, plate, ahead: int, margin: float):
        """Where the player may stand on `plate` `ahead` decisions from now."""
        v = self._velocity(plate.y)
        x = plate.x + v * ahead
        return (x - SUPPORT_SLACK + margin, x + plate.width - SUPPORT_BITE - margin)

    def _supported(self, observation, row: int, px: float) -> bool:
        for plate in self._plates(observation, row):
            lo, hi = self._window(plate, 0, 0.0)
            if lo <= px <= hi:
                return True
        return False

    def _row_of(self, y: float) -> int | None:
        for index, row_y in enumerate(ROW_Y):
            if abs(y - row_y) < 1.5:
                return index
        return None

    def _threats(self, observation, row: int):
        y = ROW_Y[row]
        out = []
        for o in observation.objects:
            if o.category in HAZARDS and abs(o.y - y) < 6:
                key = f"{o.category}:{o.y}:{round(o.x / 32)}"
                out.append((o.x, self.hazard_velocity.get(key, 0.0)))
        return out

    def _fish(self, observation, row: int):
        y = ROW_Y[row]
        for o in observation.objects:
            if o.category == "GreenFish" and abs(o.y - y) < 6:
                key = f"GreenFish:{o.y}:{round(o.x / 32)}"
                return (o.x, self.hazard_velocity.get(key, 0.0))
        return None

    def _landing_ok(self, observation, row: int, px: float) -> bool:
        for x, v in self._threats(observation, row):
            if abs((x + v * JUMP_STEPS) - px) < HAZARD_CLEARANCE:
                return False
        return True

    # ---------------------------------------------------------------- policy
    def act(self, observation) -> str:
        self.step += 1
        self._track(observation)
        player = observation.first("Player")
        if player is None:
            self.mode = "absent"
            return "NOOP"
        px = player.x
        row = self._row_of(player.y)

        if row is None:                       # airborne
            self.mode = "air"
            return self._steer_air(observation, px)

        if row == 0:
            return self._on_shore(observation, px)
        return self._on_ice(observation, row, px)

    def _steer_air(self, observation, px: float) -> str:
        """Fall onto the plate we launched at; re-aim every decision."""
        target = self.target_row
        if target is None or target == 0:
            return "NOOP"
        ahead = max(0, JUMP_STEPS - (self.step - self.jump_step))
        best = None
        for plate in self._plates(observation, target):
            lo, hi = self._window(plate, ahead, LANDING_MARGIN)
            aim = min(max(px, lo), hi)
            reach = abs(aim - px)
            if reach > ahead * AIR_SPEED + 1.0:
                continue
            if not self._landing_ok(observation, target, aim):
                continue
            if best is None or reach < best[0]:
                best = (reach, aim)
        if best is None:
            return "NOOP"
        aim = best[1]
        if aim > px + 0.5:
            return "RIGHT"
        if aim < px - 0.5:
            return "LEFT"
        return "NOOP"

    # ------------------------------------------------------------- on shore
    def _on_shore(self, observation, px: float) -> str:
        self.descending = True
        if observation.first("Door") is not None:
            self.mode = "enter"
            if px < IGLOO_X - 2:
                return "RIGHT"
            if px > IGLOO_X + 2:
                return "LEFT"
            return "DOWN"
        self.mode = "launch"
        return self._jump_or_shuffle(observation, 0, px, 1)

    # --------------------------------------------------------------- on ice
    def _on_ice(self, observation, row: int, px: float) -> str:
        if row == 4:
            self.descending = False
        if row == 1 and not self.descending:
            target = 0
        else:
            target = row + 1 if self.descending else row - 1

        # A hazard about to reach us: leaving is the dodge.
        self.mode = f"row{row}{'d' if self.descending else 'u'}"
        return self._jump_or_shuffle(observation, row, px, target)

    # --------------------------------------------------------- the decision
    def _jump_or_shuffle(self, observation, row: int, px: float, target: int) -> str:
        down = target > row
        jump = "DOWN" if down else "UP"

        def commit(action: str) -> str:
            self.target_row = target
            self.jump_step = self.step
            return action

        if target == 0:                       # the shore always supports
            return commit(jump)

        reach_lo, reach_hi = px - 6.0, px + 7.0
        best = None
        for plate in self._plates(observation, target):
            lo, hi = self._window(plate, JUMP_STEPS, LANDING_MARGIN)
            a, b = max(lo, reach_lo), min(hi, reach_hi)
            if a > b:
                continue
            aim = min(max((lo + hi) / 2.0, a), b)
            if not self._landing_ok(observation, target, aim):
                continue
            cost = abs(aim - px)
            if best is None or cost < best[0]:
                best = (cost, aim)
        if best is not None:
            aim = best[1]
            if aim > px + 0.5:
                return commit("DOWNRIGHT" if down else "UPRIGHT")
            if aim < px - 0.5:
                return commit("DOWNLEFT" if down else "UPLEFT")
            return commit(jump)

        return self._shuffle(observation, row, px, target)

    def _safe_to_leave(self, observation, row: int, px: float) -> bool:
        return True

    def _shuffle(self, observation, row: int, px: float, target: int) -> str:
        """No plate reachable yet: reposition without walking into the sea."""
        want = None
        best = None
        for plate in self._plates(observation, target):
            lo, hi = self._window(plate, JUMP_STEPS, LANDING_MARGIN)
            centre = (lo + hi) / 2.0
            d = abs(centre - px)
            if best is None or d < best:
                best, want = d, centre
        if want is None:
            return "NOOP"

        direction = "RIGHT" if want > px else "LEFT"
        step = 2.0 if direction == "RIGHT" else -2.0
        if row == 0 or self._supported(observation, row, px + step):
            return direction
        return "NOOP"

    def explain(self) -> dict:
        return {"mode": self.mode, "descending": self.descending}


def make_policy() -> LadderPolicy:
    return LadderPolicy()
