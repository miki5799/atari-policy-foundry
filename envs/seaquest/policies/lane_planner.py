"""Clone-free Seaquest artifact: lane/geometry model with a safety-filtered planner.

Mechanics established by diagnostic probes and complete traces (see ../MECHANICS.md):

* the player box is 16x11, moves exactly 4px per decision in x and/or y,
  x is clamped to [21, 134] and y to the grid 46 + 4k, bottom 141;
* enemy lanes are y = 69, 93, 117, 141; sub/diver boxes are 8x11 on the lane,
  sharks are 8x7 oscillating +-4 around it, enemy missiles are 6x4 at lane+4;
* a player torpedo is emitted at y = player_y + 7 and travels ~20px per step,
  and only one torpedo may be in flight;
* contact is an inclusive axis-aligned box overlap and is fatal;
* reaching y = 46 with 6 carried divers converts every remaining oxygen unit
  into points and then delivers all six -- this dominates the score;
* reaching y = 46 with 1..5 carried divers refills oxygen and costs one diver;
* surfacing is a restock: it refills oxygen and charges one carried diver,
  so reaching y = 46 with an empty hold is fatal exactly when oxygen is below
  its 64-unit maximum, and free when the tank is already full;
* every completed delivery speeds the wave up: sharks and submarines run at
  2px per decision at the start and 6px by the fifth delivery, which is faster
  than the player, so late evasion has to be vertical;
* a SurfaceSubmarine patrols y = 45 after the second delivery; its reported
  box is 8x11 but clone probes put its lethal rows at player y <= 51, so the
  planner models it as 6 tall;
* the sub is immobile for the whole restock: a plain restock refills oxygen at
  two units per step, and a delivery first converts oxygen at two units per
  step, then spends four steps per diver, then refills; either way the column
  it surfaces in must stay clear of the patrol for that long;
* oxygen does not drain while surfaced.
"""

from __future__ import annotations

POLICY_MANIFEST = {"explicit_exceptions": 9}

SURFACE_Y = 46.0
BOTTOM_Y = 141.0
MIN_X = 21.0
MAX_X = 134.0
PLAYER_W = 16.0
PLAYER_H = 11.0
STEP = 4.0
TORPEDO_DY = 7.0
LANES = (69.0, 93.0, 117.0, 141.0)

HOSTILE = ("Shark", "Submarine", "EnemyMissile", "SurfaceSubmarine")
# Reported height minus the rows that clone probes showed to be harmless.
HEIGHT_OVERRIDE = {"SurfaceSubmarine": 6.0}

MOVES = (
    ("NOOP", 0.0, 0.0),
    ("UP", 0.0, -1.0),
    ("DOWN", 0.0, 1.0),
    ("LEFT", -1.0, 0.0),
    ("RIGHT", 1.0, 0.0),
    ("UPLEFT", -1.0, -1.0),
    ("UPRIGHT", 1.0, -1.0),
    ("DOWNLEFT", -1.0, 1.0),
    ("DOWNRIGHT", 1.0, 1.0),
)

HORIZON = 7
MARGIN_X = 2.0
MARGIN_Y = 2.0
SHARK_PAD = 2.0
SHARK_SWING = 4.0
SPEED_CAP = {
    "Shark": 8.0,
    "Submarine": 8.0,
    "EnemyMissile": 12.0,
    "SurfaceSubmarine": 4.0,
}
SPEED_PRIOR_DECAY = 0.99
ADAPT_SPEED_PRIOR = True
DEFAULT_SPEED = {
    "Shark": 3.0,
    "Submarine": 3.0,
    "EnemyMissile": 5.0,
    "SurfaceSubmarine": 1.0,
}
CLEARANCE_CAP = 20.0
CLEARANCE_WEIGHT = 45.0
TORPEDO_RANGE = 130.0
REFILL_OXYGEN = 21.0
PANIC_OXYGEN = 9.0
CARGO_FULL = 6
FULL_OXYGEN = 64.0
WALL_MARGIN = 12.0
WALL_PENALTY = 8.0
SURFACE_FLOOR = 46.0
STICKY_UP_GUARD = 50.0
PATROL_RESPAWN_X = 160.0
PATROL_SPEED = 1.0
DELIVERY_HANDOFF = 24.0
REFILL_RATE = 2.0
PATROL_BLOCK = True
GUARD_ACCIDENTAL_SURFACE = True


def _clampx(x):
    return MIN_X if x < MIN_X else (MAX_X if x > MAX_X else x)


def _clampy(y):
    return SURFACE_Y if y < SURFACE_Y else (BOTTOM_Y if y > BOTTOM_Y else y)


class _Enemy:
    """One hostile with a category-aware motion model.

    The supplied temporal layer smooths velocity with an exponential filter,
    which lags newly spawned enemy torpedoes by several pixels per decision and
    occasionally reports large vertical drift for lane-locked objects.  A
    one-step difference plus per-category caps and the known lane geometry
    measured much lower prediction error, so the planner keeps its own.
    """

    __slots__ = ("x", "y", "w", "h", "vx", "cat", "lane_lo", "lane_hi")

    def __init__(self, obj, vx):
        self.x = obj.x
        self.y = obj.y
        self.w = obj.width
        self.cat = obj.category
        self.h = HEIGHT_OVERRIDE.get(self.cat, obj.height)
        self.vx = vx
        if self.cat == "Shark":
            lane = min(LANES, key=lambda value: abs(value - self.y))
            self.lane_lo = lane - SHARK_SWING
            self.lane_hi = lane + SHARK_SWING - 1.0
        else:
            self.lane_lo = self.y
            self.lane_hi = self.y

    def span_y(self, t):
        """Vertical extent this hostile can occupy at step t."""
        if self.cat == "Shark":
            low = self.lane_lo if self.y - t < self.lane_lo else self.y - t
            high = self.lane_hi if self.y + t > self.lane_hi else self.y + t
            return low, high + self.h
        return self.y, self.y + self.h

    def span_x(self, t):
        a = self.x + self.vx * (t - 1)
        b = self.x + self.vx * t
        return (a, b + self.w) if a <= b else (b, a + self.w)


class LanePlanner:
    """Greedy goal selection filtered by an explicit short-horizon safety model."""

    def reset(self):
        self.history = []
        self.pending = []
        self.claimed = set()
        self.speed_prior = dict(DEFAULT_SPEED)
        self.prev_dx = 0.0
        self.prev_dy = 0.0
        self.facing = 1
        self.target_id = None
        self.surfaced_steps = 0

    # ---------------------------------------------------------------- helpers
    @staticmethod
    def _overlap(ax, ay, aw, ah, bx, by, bw, bh):
        return ax <= bx + bw and bx <= ax + aw and ay <= by + bh and by <= ay + ah

    def _cell_blocked(self, t, x, y, enemies):
        """Would the player box at this grid cell touch an enemy during step t?"""
        lo_x = x - MARGIN_X
        hi_x = x + PLAYER_W + MARGIN_X
        lo_y = y - MARGIN_Y
        hi_y = y + PLAYER_H + MARGIN_Y
        for e in enemies:
            elo_x, ehi_x = e.span_x(t)
            if lo_x > ehi_x or elo_x > hi_x:
                continue
            elo_y, ehi_y = e.span_y(t)
            if lo_y <= ehi_y and elo_y <= hi_y:
                return True
        return False

    def _match(self, obj):
        """The same hostile one decision ago, or None.

        The old harness handed the policy a tracker's ids.  A deployed
        artifact has to associate for itself, so match inside a category using
        the motion that category is capable of: nothing travels further than
        its speed cap in one decision, and only a shark leaves its lane.
        """
        cat = obj.category
        reach = SPEED_CAP.get(cat, 5.0)
        tolerance = SHARK_SWING + 1.0 if cat == "Shark" else 1.0
        best = None
        best_cost = None
        for index, previous in enumerate(self.history):
            if index in self.claimed or previous[0] != cat:
                continue
            if abs(previous[2] - obj.y) > tolerance:
                continue
            cost = abs(previous[1] - obj.x)
            if cost > reach:
                continue
            if best_cost is None or cost < best_cost:
                best, best_cost = index, cost
        if best is None:
            return None
        self.claimed.add(best)
        return self.history[best]

    def _velocity(self, obj, player_x):
        cat = obj.category
        cap = SPEED_CAP.get(cat, 5.0)
        previous = self._match(obj)
        if previous is not None:
            raw = obj.x - previous[1]
            if abs(raw) > cap:
                raw = cap if raw > 0 else -cap
            if abs(raw) < 0.25:
                raw = previous[3] if abs(previous[3]) > 0.25 else raw
            velocity = raw if abs(raw) >= abs(previous[3]) else (
                0.6 * raw + 0.4 * previous[3]
            )
        else:
            # A hostile is only visible from the moment it enters; assume the
            # fastest speed its class has recently shown, aimed the way it
            # must be travelling.  Every delivery speeds the wave up, so a
            # fixed prior under-predicts exactly in the late waves.
            speed = self.speed_prior.get(cat, 3.0)
            if cat == "EnemyMissile":
                velocity = speed if player_x >= obj.x else -speed
            else:
                velocity = speed if obj.x < 80.0 else -speed
        if ADAPT_SPEED_PRIOR:
            prior = self.speed_prior.get(cat, 3.0) * SPEED_PRIOR_DECAY
            self.speed_prior[cat] = max(
                prior, abs(velocity), DEFAULT_SPEED.get(cat, 3.0)
            )
        self.pending.append((cat, obj.x, obj.y, velocity))
        return velocity

    @staticmethod
    def _patrol_gap(x, patrol):
        """Decisions until the surface patrol's column overlaps this one."""
        speed = abs(patrol.vx) if abs(patrol.vx) > 0.2 else PATROL_SPEED
        left = x
        right = x + PLAYER_W
        if patrol.vx > 0.2:
            if patrol.x + patrol.w < left:
                return (left - patrol.x - patrol.w) / speed
            if patrol.x > right:
                return ((PATROL_RESPAWN_X - patrol.x) + left) / speed
            return 0.0
        if patrol.x > right:
            return (patrol.x - right) / speed
        if patrol.x + patrol.w < left:
            return (patrol.x + (PATROL_RESPAWN_X - right)) / speed
        return 0.0

    def _clearance(self, px, py, dx, dy, enemies, horizon):
        """Smallest box separation while holding this move; a soft fallback.

        When no primitive keeps a clear route the depth score is uninformative,
        and complete traces showed the goal term then steering straight into
        the nearest enemy.  Ranking the doomed set by separation keeps the
        least-committed option.
        """
        worst = CLEARANCE_CAP
        cx, cy = px, py
        for step in range(1, horizon + 1):
            nx = _clampx(cx + dx * STEP)
            ny = _clampy(cy + dy * STEP)
            lo_x = min(cx, nx)
            hi_x = max(cx, nx) + PLAYER_W
            lo_y = min(cy, ny)
            hi_y = max(cy, ny) + PLAYER_H
            for e in enemies:
                elo_x, ehi_x = e.span_x(step)
                elo_y, ehi_y = e.span_y(step)
                gap_x = max(elo_x - hi_x, lo_x - ehi_x)
                gap_y = max(elo_y - hi_y, lo_y - ehi_y)
                gap = max(gap_x, gap_y)
                if gap < worst:
                    worst = gap
                    if worst <= -CLEARANCE_CAP:
                        return -CLEARANCE_CAP
            cx, cy = nx, ny
        return worst

    def _survivable_depths(self, px, py, enemies, depth):
        """For every primitive move, how many steps a clear path can be kept.

        This is a breadth-first reachability search over the 4px movement
        grid.  It answers "does an escape route exist" rather than "does
        holding this direction work", which complete traces showed was the
        distinction that mattered inside dense shark waves.
        """
        cache = {}
        best = [0] * len(MOVES)
        frontier = {(px, py): 0}
        for t in range(1, depth + 1):
            nxt = {}
            for (x, y), mask in frontier.items():
                for index in range(len(MOVES)):
                    _name, dx, dy = MOVES[index]
                    nx = _clampx(x + dx * STEP)
                    ny = _clampy(y + dy * STEP)
                    key = (t, nx, ny)
                    hit = cache.get(key)
                    if hit is None:
                        hit = self._cell_blocked(t, nx, ny, enemies)
                        cache[key] = hit
                    if hit:
                        continue
                    bit = (1 << index) if t == 1 else mask
                    nxt[(nx, ny)] = nxt.get((nx, ny), 0) | bit
            if not nxt:
                break
            frontier = nxt
            reached = 0
            for mask in frontier.values():
                reached |= mask
            for index in range(len(MOVES)):
                if reached & (1 << index):
                    best[index] = t
        return best

    def _can_shoot(self, px, py, facing, enemies):
        line = py + TORPEDO_DY
        for e in enemies:
            if e.cat == "EnemyMissile":
                continue
            elo_y, ehi_y = e.span_y(1)
            if not (elo_y <= line <= ehi_y):
                continue
            gap = (e.x - (px + PLAYER_W)) if facing > 0 else (px - (e.x + e.w))
            if 0.0 <= gap <= TORPEDO_RANGE:
                return True
        return False

    # ------------------------------------------------------------------- act
    def act(self, observation):
        player = None
        for o in observation.objects:
            if o.category == "Player" and not o.hud:
                player = o
                break
        if player is None:
            self.prev_dx = self.prev_dy = 0.0
            return "NOOP"

        px, py = player.x, player.y
        if player.orientation == "W":
            self.facing = -1
        elif player.orientation == "E":
            self.facing = 1

        self.pending = []
        self.claimed = set()
        cargo = 0
        oxygen = 0.0
        divers = []
        enemies = []
        for o in observation.objects:
            cat = o.category
            if cat == "CollectedDiver":
                cargo += 1
            elif cat == "OxygenBar":
                oxygen = o.value or 0.0
            elif cat == "Diver" and not o.hud:
                divers.append(o)
            elif cat in HOSTILE and not o.hud:
                enemies.append(_Enemy(o, self._velocity(o, px)))

        # Surfacing restocks oxygen at the price of one diver; with an empty
        # hold that price can only be paid with a life.
        may_surface = cargo >= 1 or oxygen >= FULL_OXYGEN

        # ------------------------------------------------------------ goal
        # Ascending with an empty hold is fatal, so a surface goal always
        # requires cargo; a full hold is always worth converting immediately.
        want_surface = False
        if cargo >= CARGO_FULL:
            want_surface = True
        elif cargo >= 1 and oxygen <= REFILL_OXYGEN:
            want_surface = True

        self.history = self.pending
        patrol = None
        for e in enemies:
            if e.cat == "SurfaceSubmarine":
                patrol = e
                break

        goal_x, goal_y = px, py
        target = None
        block_surface = False
        if want_surface:
            goal_y = SURFACE_Y
            if patrol is not None:
                # Surfacing locks the sub in place for the whole restock, and
                # complete traces show the patrol simply driving over it.  Pick
                # the column whose patrol window outlasts the restock.
                if cargo >= CARGO_FULL:
                    lock = oxygen / REFILL_RATE + DELIVERY_HANDOFF + (
                        FULL_OXYGEN / REFILL_RATE)
                else:
                    lock = (FULL_OXYGEN - oxygen) / REFILL_RATE
                best_x, best_gap = px, self._patrol_gap(px, patrol)
                candidate = MIN_X
                while candidate <= MAX_X:
                    gap = self._patrol_gap(candidate, patrol)
                    if gap > best_gap or (
                        gap == best_gap and abs(candidate - px) < abs(best_x - px)
                    ):
                        best_x, best_gap = candidate, gap
                    candidate += 8.0
                goal_x = best_x
                if (
                    PATROL_BLOCK
                    and py > SURFACE_Y
                    and oxygen > PANIC_OXYGEN
                    and self._patrol_gap(px, patrol) < lock
                ):
                    block_surface = True
                    goal_y = STICKY_UP_GUARD + STEP
        elif divers:
            best = None
            for d in divers:
                dx = d.x - px
                dy = (d.y - TORPEDO_DY) - py
                cost = max(abs(dx), abs(dy)) / STEP
                # prefer divers drifting toward us
                cost += 0.25 * abs(dy) / STEP
                if best is None or cost < best[0]:
                    best = (cost, d)
            target = best[1]
            goal_x = target.x
            goal_y = target.y - TORPEDO_DY
        else:
            # No diver in sight: hold a shallow station where the wave is thin
            # and the ascent is short.  Oxygen is frozen at the surface, so a
            # loaded hold waits at 46 for free.
            # Free parking only exists with an empty hold and a full tank;
            # otherwise hold one row down rather than spend a diver on a
            # restock we do not need yet.
            if oxygen >= FULL_OXYGEN:
                goal_y = SURFACE_Y
            else:
                goal_y = STICKY_UP_GUARD + STEP
            goal_x = min(max(px, MIN_X + 30.0), MAX_X - 30.0)

        goal_y = _clampy(goal_y)
        goal_x = _clampx(goal_x)

        # ------------------------------------------------------- candidates
        near = [
            e for e in enemies
            if abs(e.x - px) < 110.0 and abs(e.y - py) < 60.0
        ]
        best_action = None
        best_score = None
        depths = self._survivable_depths(px, py, near, HORIZON)
        for index in range(len(MOVES)):
            name, dx, dy = MOVES[index]
            if py <= SURFACE_Y and dy < 0:
                dy = 0.0
            nx = _clampx(px + dx * STEP)
            ny = _clampy(py + dy * STEP)
            # Surfacing without the diver that pays for the restock is fatal,
            # and a sticky repeat of an upward request can carry the sub onto
            # the surface on its own: complete traces showed the planner idling
            # at y=48/52 with an empty hold and dying to a repeated UP.
            # Touching the surface always spends the restock: it costs a
            # carried diver, or a life with an empty hold, and freezes the sub
            # in the patrol's path for the whole refill.  Complete traces
            # showed both an unwanted restock and an empty-hold death arriving
            # through a sticky repeat of an upward request, so an unwanted
            # ascent is kept a full step away rather than one pixel.
            if GUARD_ACCIDENTAL_SURFACE and not (
                (want_surface and not block_surface) or oxygen >= FULL_OXYGEN
            ):
                if ny <= SURFACE_FLOOR:
                    continue
                if dy < 0.0 and py <= STICKY_UP_GUARD:
                    continue
            wall = 0.0
            if nx <= MIN_X + WALL_MARGIN or nx >= MAX_X - WALL_MARGIN:
                wall = WALL_PENALTY
            progress = -(abs(nx - goal_x) + 1.4 * abs(ny - goal_y)) - wall
            score = 1000.0 * depths[index] + progress
            if depths[index] < HORIZON:
                score += CLEARANCE_WEIGHT * self._clearance(
                    px, py, dx, dy, near, HORIZON)
            if dx == 0.0 and dy == 0.0:
                score -= 6.0
            if dx * self.prev_dx < 0 or dy * self.prev_dy < 0:
                score -= 2.0
            if best_score is None or score > best_score:
                best_score = score
                best_action = MOVES[index]
        if best_action is None:
            best_action = MOVES[0]

        name, dx, dy = best_action
        self.prev_dx, self.prev_dy = dx, dy
        facing = 1 if dx > 0 else (-1 if dx < 0 else self.facing)
        nx = _clampx(px + dx * STEP)
        ny = _clampy(py + dy * STEP)
        if self._can_shoot(nx, ny, facing, enemies):
            return "FIRE" if name == "NOOP" else name + "FIRE"
        return name


def make_policy():
    return LanePlanner()
