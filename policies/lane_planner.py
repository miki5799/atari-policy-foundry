"""Clone-free Seaquest artifact: lane/geometry model with a safety-filtered planner.

Mechanics established by diagnostic probes and complete traces (see MEMORY.md):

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
* a SurfaceSubmarine patrols y = 45 after the second delivery;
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

HORIZON = 6
MARGIN_X = 3.0
MARGIN_Y = 3.0
SHARK_PAD = 4.0
TORPEDO_RANGE = 130.0
REFILL_OXYGEN = 21.0
PANIC_OXYGEN = 9.0
CARGO_FULL = 6
FULL_OXYGEN = 64.0
WALL_MARGIN = 12.0


def _clampx(x):
    return MIN_X if x < MIN_X else (MAX_X if x > MAX_X else x)


def _clampy(y):
    return SURFACE_Y if y < SURFACE_Y else (BOTTOM_Y if y > BOTTOM_Y else y)


class _Enemy:
    __slots__ = ("x", "y", "w", "h", "vx", "vy", "cat")

    def __init__(self, t):
        self.x = t["x"]
        self.y = t["y"]
        self.w = t["width"]
        self.h = t["height"]
        self.vx = t["vx"]
        self.vy = t["vy"]
        self.cat = t["category"]


class LanePlanner:
    """Greedy goal selection filtered by an explicit short-horizon safety model."""

    def reset(self):
        self.prev_dx = 0.0
        self.prev_dy = 0.0
        self.facing = 1
        self.target_id = None
        self.surfaced_steps = 0

    # ---------------------------------------------------------------- helpers
    @staticmethod
    def _overlap(ax, ay, aw, ah, bx, by, bw, bh):
        return ax <= bx + bw and bx <= ax + aw and ay <= by + bh and by <= ay + ah

    def _first_hit(self, px, py, dx, dy, enemies, horizon):
        """Earliest step index in 1..horizon at which the swept boxes overlap."""
        cx, cy = px, py
        for step in range(1, horizon + 1):
            nx = _clampx(cx + dx * STEP)
            ny = _clampy(cy + dy * STEP)
            # swept player box over this step, padded for sticky-action slip
            lo_x = min(cx, nx) - MARGIN_X
            hi_x = max(cx, nx) + PLAYER_W + MARGIN_X
            lo_y = min(cy, ny) - MARGIN_Y
            hi_y = max(cy, ny) + PLAYER_H + MARGIN_Y
            for e in enemies:
                ex0 = e.x + e.vx * (step - 1)
                ex1 = e.x + e.vx * step
                ey0 = e.y + e.vy * (step - 1)
                ey1 = e.y + e.vy * step
                pad = SHARK_PAD if e.cat == "Shark" else 0.0
                elo_x = min(ex0, ex1)
                ehi_x = max(ex0, ex1) + e.w
                elo_y = min(ey0, ey1) - pad
                ehi_y = max(ey0, ey1) + e.h + pad
                if lo_x <= ehi_x and elo_x <= hi_x and lo_y <= ehi_y and elo_y <= hi_y:
                    return step
            cx, cy = nx, ny
        return horizon + 1

    def _can_shoot(self, px, py, facing, enemies):
        line = py + TORPEDO_DY
        for e in enemies:
            if e.cat == "EnemyMissile":
                continue
            pad = SHARK_PAD if e.cat == "Shark" else 0.0
            if not (e.y - pad <= line <= e.y + e.h + pad):
                continue
            gap = (e.x - (px + PLAYER_W)) if facing > 0 else (px - (e.x + e.w))
            if 0.0 <= gap <= TORPEDO_RANGE:
                return True
        return False

    # ------------------------------------------------------------------- act
    def act(self, belief):
        tracks = [t for t in belief["tracks"] if t["missed_steps"] == 0]
        player = None
        for t in tracks:
            if t["category"] == "Player" and not t["hud"]:
                player = t
                break
        if player is None:
            self.prev_dx = self.prev_dy = 0.0
            return "NOOP"

        px, py = player["x"], player["y"]
        if player["orientation"] == "W":
            self.facing = -1
        elif player["orientation"] == "E":
            self.facing = 1

        cargo = 0
        oxygen = 0.0
        divers = []
        enemies = []
        for t in tracks:
            cat = t["category"]
            if cat == "CollectedDiver":
                cargo += 1
            elif cat == "OxygenBar":
                oxygen = t["value"] or 0.0
            elif cat == "Diver" and not t["hud"]:
                divers.append(t)
            elif cat in HOSTILE and not t["hud"]:
                enemies.append(_Enemy(t))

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

        goal_x, goal_y = px, py
        target = None
        if want_surface:
            goal_y = SURFACE_Y
        elif divers:
            best = None
            for d in divers:
                dx = d["x"] - px
                dy = (d["y"] - TORPEDO_DY) - py
                cost = max(abs(dx), abs(dy)) / STEP
                # prefer divers drifting toward us
                cost += 0.25 * abs(dy) / STEP
                if best is None or cost < best[0]:
                    best = (cost, d)
            target = best[1]
            goal_x = target["x"]
            goal_y = target["y"] - TORPEDO_DY
        else:
            # No diver in sight: hold a shallow station where the wave is thin
            # and the ascent is short.  Oxygen is frozen at the surface, so a
            # loaded hold waits at 46 for free.
            # Free parking only exists with an empty hold and a full tank;
            # otherwise hold one row down rather than spend a diver on a
            # restock we do not need yet.
            if cargo == 0 and oxygen >= FULL_OXYGEN:
                goal_y = SURFACE_Y
            else:
                goal_y = SURFACE_Y + STEP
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
        for name, dx, dy in MOVES:
            if py <= SURFACE_Y and dy < 0:
                dy = 0.0
            hit = self._first_hit(px, py, dx, dy, near, HORIZON)
            nx = _clampx(px + dx * STEP)
            ny = _clampy(py + dy * STEP)
            # surfacing with an empty hold is fatal
            if ny <= SURFACE_Y < py and not may_surface:
                continue
            wall = 0.0
            if nx <= MIN_X + WALL_MARGIN or nx >= MAX_X - WALL_MARGIN:
                wall = 8.0
            progress = -(abs(nx - goal_x) + 1.4 * abs(ny - goal_y)) - wall
            score = 1000.0 * min(hit, HORIZON + 1) + progress
            if dx == 0.0 and dy == 0.0:
                score -= 6.0
            if dx * self.prev_dx < 0 or dy * self.prev_dy < 0:
                score -= 2.0
            if best_score is None or score > best_score:
                best_score = score
                best_action = (name, dx, dy)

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
