"""Frostbite ladder controller.

The screen is a five-rung ladder: the shore on top, then four rows of drifting
ice.  Landing on a row whose ice is still white adds a block to the igloo, all
four rows turn white again once all four are blue, and a finished igloo is
entered from the shore.  So the policy shuttles down and up the ladder, and
almost all of its work is deciding *when* a jump is safe: a jump takes seven
decisions, the destination plate keeps drifting throughout, and standing still
next to a hostile is the one thing that is reliably fatal.
"""

from __future__ import annotations

POLICY_MANIFEST = {
    "notes": "row ladder; predicted landing windows, committed jumps, threat escape",
}

# --------------------------------------------------------------------- world
# Player standing y, top to bottom: shore, then the four ice rows.
ROW_Y = (56.0, 82.0, 108.0, 134.0, 160.0)
# The FloatingBlock y that belongs to each ice row.
PLATE_Y = (None, 96.0, 122.0, 148.0, 174.0)
SCREEN_W = 160.0

JUMP_STEPS = 7          # decisions from pressing a jump to standing again
AIR_SPEED = 1.0         # px per decision of lateral steering while airborne
WALK_SPEED = 2.0        # px per decision of walking, relative to the plate
REACH_BACK = 6.0        # measured lateral range of one jump, left and right
REACH_FORWARD = 7.0

# A plate supports the player while player.x lies in
# [plate.x - SUPPORT_SLACK, plate.x + plate.width - SUPPORT_BITE].  Measured by
# walking off both ends of a 24px plate: standing at -4 and +20, gone at -6
# and +22.
SUPPORT_SLACK = 5.0
SUPPORT_BITE = 3.0
LANDING_MARGIN = 3.0    # px of window given up at each end when committing
# Walking to the literal edge of the support window is what drowns the player:
# the walk is 2px a decision and the plate slides under him meanwhile.
EDGE_MARGIN = 6.0
DRIFT_LOOKAHEAD = 3
DEADBAND = 2.0
WAIT_HORIZON = 22       # decisions ahead the shuffle looks for an alignment
# A fish is 200 points -- twenty iceblocks at level 1 -- and the policy spends
# about five decisions a rung standing still anyway, so one within a short walk
# is nearly free.  Only chased while nothing hostile is closing.
FISH_REACH = 40.0

VELOCITY_WINDOW = 9     # decisions of phase history behind a speed estimate

# Player and hostile are both 8px wide; every fatal contact observed sat at
# |dx| <= 7 with the player standing on the row.
HAZARDS = ("Bird", "Crab", "Clam", "Bear")
HAZARD_CLEARANCE = 14.0
DANGER_RADIUS = 12.0
THREAT_HORIZON = 14
REACT_WITHIN = 10
WALK_MARGIN_STEPS = 4   # decisions of slack at the end of a planned walk

# Measured: UP enters the finished igloo for player.x in [Door.x-3, Door.x+4]
# and is a no-op everywhere else on the shore.  The band is 8px wide and a walk
# step is 2px, so stepping toward it cannot straddle it.
DOOR_LO = -3.0
DOOR_HI = 4.0

SHORE_LO, SHORE_HI = 0.0, 148.0
# Steve Cartwright's tip, and it holds: parked at x = 0 the player survives
# indefinitely with the bear 18px away, while x = 4 dies on the next decision.
# The bear's own leftmost reach stops just short of the screen edge.
HIDEOUT_X = 0.0


def _spacing(width: float) -> float:
    """Plates in a row repeat every `spacing` px; the width fixes which."""
    return 32.0 if width > 20.0 else 16.0


def _wrap(d: float, period: float) -> float:
    d %= period
    return d - period if d > period / 2 else d


class _Drift:
    """One horizontal speed per track, estimated from its repeating phase.

    Everything that drifts in Frostbite comes in evenly spaced copies that
    share a speed -- plates at base + k*spacing, hostiles at base and base+32 --
    so a track's position is one number, `x mod spacing`, and differencing that
    survives both the screen wrap and copies appearing and disappearing.
    Differencing individual objects survives neither.
    """

    def __init__(self) -> None:
        self.history: dict[object, list[float]] = {}
        self.speed: dict[object, float] = {}

    def update(self, key, xs, period: float) -> None:
        phase = min(xs) % period
        track = self.history.setdefault(key, [])
        if track and abs(_wrap(phase - track[-1], period)) > period / 2 - 1:
            track.clear()                     # ambiguous: half a period at once
        track.append(phase)
        del track[:-VELOCITY_WINDOW]
        if len(track) >= 3:
            total = sum(_wrap(b - a, period) for a, b in zip(track, track[1:]))
            self.speed[key] = total / (len(track) - 1)

    def known(self, key) -> bool:
        return key in self.speed

    def of(self, key) -> float:
        return self.speed.get(key, 0.0)


class LadderPolicy:
    # ------------------------------------------------------------- lifecycle
    def reset(self) -> None:
        self.step = 0
        self.descending = True
        self.plates = _Drift()
        self.hostiles = _Drift()
        self.mode = "start"
        self.target_row: int | None = None
        self.target_landing = 0.0    # predicted plate x at the moment of landing
        self.target_offset = 0.0     # where on that plate we mean to come down
        self.jump_step = -99

    def explain(self) -> dict:
        return {"mode": self.mode, "descending": self.descending}

    # -------------------------------------------------------------- tracking
    def _track(self, observation) -> None:
        rows: dict[float, list] = {}
        for o in observation.of("FloatingBlock"):
            rows.setdefault(o.y, []).append(o)
        for y, plates in rows.items():
            self.plates.update(y, [p.x for p in plates], _spacing(plates[0].width))

        hostiles: dict[tuple, list[float]] = {}
        for o in observation.objects:
            if o.category in HAZARDS or o.category == "GreenFish":
                hostiles.setdefault((o.category, o.y), []).append(o.x)
        for key, xs in hostiles.items():
            self.hostiles.update(key, xs, 32.0)

    # -------------------------------------------------------------- geometry
    def _row_plates(self, observation, row: int):
        y = PLATE_Y[row]
        if y is None:
            return []
        return [o for o in observation.of("FloatingBlock") if o.y == y]

    def _window(self, plate_x: float, width: float, margin: float):
        return (plate_x - SUPPORT_SLACK + margin,
                plate_x + width - SUPPORT_BITE - margin)

    def _future(self, plate, ahead: float) -> float:
        return plate.x + self.plates.of(plate.y) * ahead

    def _row_of(self, y: float) -> int | None:
        for index, row_y in enumerate(ROW_Y):
            if abs(y - row_y) < 1.5:
                return index
        return None

    def _footing(self, observation, row: int, px: float):
        """The plate we stand on, and how far along it we may safely walk."""
        for plate in self._row_plates(observation, row):
            lo, hi = self._window(plate.x, plate.width, 0.0)
            if lo <= px <= hi:
                drift = self._window(
                    self._future(plate, DRIFT_LOOKAHEAD), plate.width, 0.0
                )
                return (max(lo, drift[0]) + EDGE_MARGIN,
                        min(hi, drift[1]) - EDGE_MARGIN)
        return None

    # --------------------------------------------------------------- threats
    def _threats(self, observation, row: int):
        y = ROW_Y[row]
        return [
            (o.x, self.hostiles.of((o.category, o.y)))
            for o in observation.objects
            if o.category in HAZARDS and abs(o.y - y) < 6
        ]

    def _fish(self, observation, row: int, px: float):
        """A GreenFish on this row we can walk onto without leaving the plate.

        The walk is judged where it ends, and both ends move: the fish drifts
        at its own speed and the plate we are standing on carries the safe band
        along with it.  Comparing a meeting point against today's band rejects
        every chase worth making -- a plate is only 24px wide but it travels.
        """
        lo, hi = self._safe_band(observation, row, px)
        if lo is None:
            return None
        plate_v = self.plates.of(PLATE_Y[row]) if PLATE_Y[row] is not None else 0.0
        best = None
        for o in observation.objects:
            if o.category != "GreenFish" or abs(o.y - ROW_Y[row]) >= 6:
                continue
            v = self.hostiles.of((o.category, o.y))
            gap = o.x - px
            if abs(gap) > FISH_REACH or abs(gap) < DEADBAND:
                continue
            closing = WALK_SPEED - (v if gap > 0 else -v)
            if closing <= 0.2:                # it outruns us; not worth the walk
                continue
            when = abs(gap) / closing
            meet = o.x + v * when
            if not lo + plate_v * when <= meet <= hi + plate_v * when:
                continue
            if best is None or abs(gap) < abs(best - px):
                best = meet
        return best

    def _landing_ok(self, observation, row: int, px: float,
                    clearance: float, ahead: float) -> bool:
        for x, v in self._threats(observation, row):
            if abs((x + v * ahead) - px) < clearance:
                return False
        return True

    def _walk_safe(self, observation, row: int, px: float, goal: float) -> bool:
        """Could we walk from px to goal without a hostile meeting us there?

        The bear crosses the shore right to left at 1.5px a decision while the
        player walks at 2, so whether the run to the door is survivable is
        decided entirely by which side of us the bear is on when we start.
        """
        threats = self._threats(observation, row)
        if not threats:
            return True
        direction = WALK_SPEED if goal > px else -WALK_SPEED
        steps = int(abs(goal - px) / WALK_SPEED) + WALK_MARGIN_STEPS
        for t in range(steps + 1):
            x = px + direction * t
            x = min(x, goal) if direction > 0 else max(x, goal)
            for hx, hv in threats:
                if abs((hx + hv * t) - x) < HAZARD_CLEARANCE:
                    return False
        return True

    def _threat_in(self, observation, row: int, px: float) -> int:
        """Decisions until a hostile on this row is on top of us, standing."""
        threats = self._threats(observation, row)
        for t in range(THREAT_HORIZON + 1):
            for x, v in threats:
                if abs((x + v * t) - px) < DANGER_RADIUS:
                    return t
        return THREAT_HORIZON + 1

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
        if row is None:
            self.mode = "air"
            return self._steer_air(observation, px)
        if row == 0:
            return self._on_shore(observation, px)
        return self._on_ice(observation, row, px)

    # ------------------------------------------------------------- airborne
    def _steer_air(self, observation, px: float) -> str:
        """Ride the jump we committed to; re-aim only at the plate we chose.

        Re-picking the destination every decision looks harmless and is not:
        with the aim free to move, the fall settles onto whichever plate is
        nearest right now, which is how a jump vetted as clear of a Clam ends
        on top of one.
        """
        target = self.target_row
        if target is None or target == 0:
            return "NOOP"
        ahead = max(0, JUMP_STEPS - (self.step - self.jump_step))
        plates = self._row_plates(observation, target)
        if not plates:
            return "NOOP"
        chosen = min(plates, key=lambda p: abs(self._future(p, ahead) - self.target_landing))
        landing = self._future(chosen, ahead)
        lo, hi = self._window(landing, chosen.width, LANDING_MARGIN)
        aim = min(max(landing + self.target_offset, lo), hi)
        aim = min(max(aim, px - ahead * AIR_SPEED), px + ahead * AIR_SPEED)
        if aim > px + 0.5:
            return "RIGHT"
        if aim < px - 0.5:
            return "LEFT"
        return "NOOP"

    # --------------------------------------------------------------- on shore
    def _on_shore(self, observation, px: float) -> str:
        self.descending = True
        door = observation.first("Door")
        if door is not None:
            self.mode = "enter"
            if door.x + DOOR_LO <= px <= door.x + DOOR_HI:
                return "UP"
            goal = door.x + (DOOR_LO + DOOR_HI) / 2.0
            if self._walk_safe(observation, 0, px, goal):
                return "RIGHT" if goal > px else "LEFT"
            # The bear is in the way.  The ice is out of its reach, so drop off
            # the shore and come back up once it has walked past.
            self.mode = "enter^"
            jump = self._plan(observation, 0, px, 1, HAZARD_CLEARANCE)
            if jump is not None:
                return self._commit(0, 1, px, jump)
            self.mode = "enter?"
            return self._retreat(observation, px)

        self.mode = "launch"
        jump = self._plan(observation, 0, px, 1, HAZARD_CLEARANCE)
        if jump is not None:
            return self._commit(0, 1, px, jump)
        if self._threat_in(observation, 0, px) <= 4:
            jump = self._plan(observation, 0, px, 1, 0.0)
            if jump is not None:
                self.mode = "launch!!"
                return self._commit(0, 1, px, jump)
            self.mode = "launch?"
            return self._retreat(observation, px)
        if self._threat_in(observation, 0, px) <= REACT_WITHIN:
            self.mode = "launch~"
            return self._retreat(observation, px)
        return self._shuffle(observation, 0, px, 1)

    # ----------------------------------------------------------------- on ice
    def _on_ice(self, observation, row: int, px: float) -> str:
        door = observation.first("Door")
        if door is not None:
            self.descending = False
        elif row == 4:
            self.descending = False
        elif row == 1 and not self.descending:
            # Turn around at row 1, not on the shore.  All four rows turn white
            # again only once all four are blue, so a sweep is worth four
            # blocks however it is walked -- and the two jumps to the shore and
            # back are the only ones in the cycle that can never be worth one.
            self.descending = True
        preferred = row + 1 if self.descending else row - 1
        other = row - 1 if self.descending else row + 1
        self.mode = f"row{row}{'d' if self.descending else 'u'}"

        fish = self._fish(observation, row, px)
        if fish is not None and self._threat_in(observation, row, px) > REACT_WITHIN:
            self.mode += "f"
            return "RIGHT" if fish > px else "LEFT"

        # Standing on ice the model cannot see.  Only three plates per row are
        # reported, computed modulo the screen width, so a plate drifting off
        # the left edge leaves the object stream while the player is still on
        # it -- and it is about to be gone for real.  Idling here is fatal;
        # any jump beats it.
        if self._footing(observation, row, px) is None:
            for clearance in (HAZARD_CLEARANCE, 0.0):
                for target in (preferred, other):
                    jump = self._plan(observation, row, px, target, clearance)
                    if jump is not None:
                        self.mode += "^"
                        return self._commit(row, target, px, jump)

        # Climbing out at an arbitrary x means walking the length of the shore
        # past a bear that is faster to reach us than we are to reach the door.
        band = None

        jump = self._plan(observation, row, px, preferred, HAZARD_CLEARANCE, band)
        if jump is not None and door is not None and preferred == 0:
            goal = door.x + (DOOR_LO + DOOR_HI) / 2.0
            if not self._walk_safe(observation, 0, jump[0], goal):
                jump = None                   # wait on the ice for the bear
        if jump is not None:
            return self._commit(row, preferred, px, jump)

        threat = self._threat_in(observation, row, px)
        if threat <= REACT_WITHIN and 0 <= other <= 4:
            # Waiting beside a closing hostile is the one certainly fatal
            # option, so the wrong rung beats the right one here.
            jump = self._plan(observation, row, px, other, HAZARD_CLEARANCE)
            if jump is not None:
                self.mode += "!"
                return self._commit(row, other, px, jump)
        if threat <= 4:
            for target in (preferred, other):
                if not 0 <= target <= 4:
                    continue
                jump = self._plan(observation, row, px, target, 0.0)
                if jump is not None:
                    self.mode += "!!"
                    return self._commit(row, target, px, jump)
            self.mode += "?"
            return self._flee(observation, row, px)

        return self._shuffle(observation, row, px, preferred)

    # -------------------------------------------------------- jump machinery
    def _plan(self, observation, row: int, px: float, target: int,
              clearance: float, band=None):
        """(aim, landing_x, offset) for the best jump to `target`, or None."""
        if not 0 <= target <= 4:
            return None
        if target == 0:                       # the shore supports everywhere
            aim = px
            if band is not None:
                aim = min(max(px, band[0]), band[1])
                aim = min(max(aim, px - REACH_BACK), px + REACH_FORWARD)
                if not band[0] <= aim <= band[1]:
                    return None
            if not self._landing_ok(observation, 0, aim, clearance, JUMP_STEPS):
                return None
            return (aim, aim, 0.0)
        reach_lo, reach_hi = px - REACH_BACK, px + REACH_FORWARD
        best = None
        for plate in self._row_plates(observation, target):
            if not self.plates.known(plate.y):
                continue
            landing = self._future(plate, JUMP_STEPS)
            lo, hi = self._window(landing, plate.width, LANDING_MARGIN)
            centre = (lo + hi) / 2.0
            a, b = max(lo, reach_lo), min(hi, reach_hi)
            if a > b:
                continue
            aim = min(max(centre, a), b)
            if not self._landing_ok(observation, target, aim, clearance, JUMP_STEPS):
                continue
            cost = abs(aim - centre)
            if best is None or cost < best[0]:
                best = (cost, aim, landing)
        if best is None:
            return None
        return (best[1], best[2], best[1] - best[2])

    def _commit(self, row: int, target: int, px: float, jump) -> str:
        aim, landing, offset = jump
        self.target_row = target
        self.target_landing = landing
        self.target_offset = offset
        self.jump_step = self.step
        down = target > row
        if aim > px + 0.5:
            return "DOWNRIGHT" if down else "UPRIGHT"
        if aim < px - 0.5:
            return "DOWNLEFT" if down else "UPLEFT"
        return "DOWN" if down else "UP"

    # ------------------------------------------------------------- shuffling
    def _retreat(self, observation, px: float) -> str:
        """Get away from the bear on the shore, ideally into the hideout."""
        threats = self._threats(observation, 0)
        if not threats:
            return "NOOP"
        nearest = min(threats, key=lambda t: abs(t[0] - px))[0]
        if px <= HIDEOUT_X + 1.0:
            return "NOOP"                     # already in it; the bear cannot reach
        if nearest > px:
            return "LEFT"                     # the hideout is on our side
        return "RIGHT"

    def _flee(self, observation, row: int, px: float) -> str:
        threats = self._threats(observation, row)
        if not threats:
            return "NOOP"
        nearest = min(threats, key=lambda t: abs(t[0] - px))
        away = -WALK_SPEED if nearest[0] > px else WALK_SPEED
        lo, hi = self._safe_band(observation, row, px)
        if lo is None:
            return "NOOP"
        if lo <= px + away <= hi:
            return "RIGHT" if away > 0 else "LEFT"
        return "NOOP"

    def _safe_band(self, observation, row: int, px: float):
        if row == 0:
            return SHORE_LO, SHORE_HI
        footing = self._footing(observation, row, px)
        if footing is None or footing[0] > footing[1]:
            return None, None
        return footing

    def _walk_toward(self, observation, row: int, px: float, goal: float) -> str:
        lo, hi = self._safe_band(observation, row, px)
        if lo is None:
            return "NOOP"
        goal = min(max(goal, lo), hi)
        if abs(goal - px) < DEADBAND:
            return "NOOP"
        return "RIGHT" if goal > px else "LEFT"

    def _shuffle(self, observation, row: int, px: float, target: int) -> str:
        """No plate reachable yet: walk to meet one as early as we can.

        Walking toward wherever the nearest plate will be in seven decisions is
        a chase: the plate keeps moving while we walk.  Searching over the wait
        instead -- for each number of decisions we might wait, where could we
        be standing and where will each plate be -- picks the earliest jump
        that exists, which is also the one that spends the least temperature.
        """
        plates = self._row_plates(observation, target)
        if not plates:
            return "NOOP"
        lo, hi = self._safe_band(observation, row, px)
        if lo is None:
            return "NOOP"

        best = None
        for wait in range(1, WAIT_HORIZON + 1):
            span_lo = max(lo, px - WALK_SPEED * wait)
            span_hi = min(hi, px + WALK_SPEED * wait)
            for plate in plates:
                landing = self._future(plate, wait + JUMP_STEPS)
                a, b = self._window(landing, plate.width, LANDING_MARGIN)
                # Where we must stand at `wait` for that window to be in reach.
                need_lo = max(span_lo, a - REACH_FORWARD)
                need_hi = min(span_hi, b + REACH_BACK)
                if need_lo > need_hi:
                    continue
                stand = min(max(px, need_lo), need_hi)
                if not self._landing_ok(observation, target, stand,
                                        HAZARD_CLEARANCE, wait + JUMP_STEPS):
                    continue
                cost = (wait, abs(stand - px))
                if best is None or cost < best[0]:
                    best = (cost, stand)
            if best is not None:
                break
        if best is None:
            return "NOOP"
        goal = best[1]
        if abs(goal - px) < DEADBAND:
            return "NOOP"
        return "RIGHT" if goal > px else "LEFT"


def make_policy() -> LadderPolicy:
    return LadderPolicy()
