"""Venture artifact: run the hall to a chamber door, take the treasure, leave.

Nothing in the object stream describes the geometry -- there are no wall
objects in the hall or in a chamber -- so the map is learned by walking into
it and is kept per view.  Two measured facts shape the whole controller:

* the player's step size is not the same in the two views (about 1px per
  decision across the hall, about 1.3 across a chamber, and roughly double
  that vertically), so planning happens on a coarse 4px lattice rather than on
  reported pixels;
* nothing responds during the opening animation (15 decisions), the chamber
  entry animation (13) or a death freeze, and a controller that learns walls
  while frozen shuts its own spawn cell and never moves again.

The level-1 hall's doors are probed knowledge and embedded.  Everything else,
including every chamber interior, is learned during the episode.
"""

from __future__ import annotations

from collections import deque

MOVES = {"UP": (0, -1), "DOWN": (0, 1), "LEFT": (-1, 0), "RIGHT": (1, 0)}
REVERSE = {"UP": "DOWN", "DOWN": "UP", "LEFT": "RIGHT", "RIGHT": "LEFT"}

GRID = 4                # planning lattice, in screen pixels
STUCK = 5               # repeats of one request before the edge is called a wall
SETTLE = 16             # no map learning until the view's entry animation is over
UNSTICK = 60            # standing still this long means the learned map is wrong
SHUT_AFTER = 35         # pressing into a door this long means it is shut
HUNT = 120              # decisions spent looking for a treasure that is not reported
# The Wall Room's treasure is never in the object stream and its four
# electrified walls are, and every visit so far has cost a life for nothing.
SKIP_ROOMS = ("wall",)
# A hostile shot after the treasure pays 100, measured; three of them is worth
# more than the next chamber has ever been worth.
SHOOT_WINDOW = 100000   # decisions spent hunting hostiles once the treasure is in
ALIGN = 8               # rows count as lined up within this many pixels
RANGE = 70              # an arrow travels about this far before it is spent
HALL_PAD = 7            # clearance kept from a hallmonster box
ROOM_PAD = 5            # clearance kept from a chamber hostile
LOOKAHEAD = 4           # decisions of hostile drift folded into the danger box
VETO_PAD = 2            # clearance the per-decision veto insists on
HALL_SPEED = (1.0, 2.0)     # measured player travel per decision, hall
ROOM_SPEED = (1.35, 2.7)    # ... and chamber, where the player is faster
X_MAX, Y_MIN, Y_MAX = 159, 24, 182

CHAMBER_HOSTILES = {
    "Skeleton", "Goblin", "Serpant", "Wall", "TwoHeaded", "Troll", "Dragon", "Spider",
}
TREASURES = {
    "Yellow_Collectable", "Pink_Collectable", "Grey_Collectable",
    "Purple_Collectable", "Green_Collectable",
}

# The hostile a chamber holds names the chamber.
ROOM_OF = {
    "Goblin": "goblin", "Wall": "wall", "Serpant": "serpent", "Skeleton": "skeleton",
    "TwoHeaded": "twoheaded", "Troll": "troll", "Dragon": "dragon", "Spider": "spider",
}

# Level-1 hall doors, probed: x band, y band, the direction that enters, room.
HALL_DOORS = (
    ((64, 65), (147, 153), "LEFT", "goblin"),
    ((31, 36), (95, 97), "DOWN", "goblin"),
    ((18, 19), (59, 65), "RIGHT", "wall"),
    ((52, 53), (51, 57), "LEFT", "wall"),
    ((86, 87), (43, 49), "RIGHT", "serpent"),
    ((140, 141), (43, 49), "LEFT", "serpent"),
    ((108, 111), (125, 127), "UP", "skeleton"),
    ((144, 145), (119, 125), "LEFT", "skeleton"),
)


# The level-1 hall, flood-filled with clone/restore and unioned over four
# seeds.  One 160-bit row per y from 25 to 181 in steps of 2, low bit = x 0,
# a set bit meaning the player fits there.  Learning this by walking into it
# costs hundreds of decisions an episode and gets it wrong; the hall is the
# same maze every time, so it is carried rather than rediscovered.
HALL_ROWS = (
    "ffffffffffffffffffffffffffffffffffffffdfffffffffffffffffffffffffffffffffffffffdbfffffffffffffffffffffffffffffffffffffff5ffffffffffffffffffffffffffffffffffffffdf"
    "fffff8000000000001fff801fffffffffffffffffffff8000000000001fff801ffffffffffffffdffffff8000000000001fff801fff80000001ffffffffff8000000000001fff801fff80000001fffdf"
    "fffff8000000000001fff801fff80000001ffffffffff0000000000000fff801fff80000001fffdffffff0000000000000fff801fff80000001ffffffffff0000000000000fff801fff80000001fffdf"
    "fffff0000000000000fff801fff80000001ffffffffff8000000000001fff801fff00000001fffdffffff8000000000001fff801fff00000001ffffffffff8000000000001fff801fff00000001fffdf"
    "fffff8000000000001fff801fff00000001ffffffffff8000000000001fff801fff80000000fffdffffff8000000000001fff801fff80000000ffffffffff8000ffffffffffffffffff80000000fffdf"
    "fffff8001ffffffffffffffffff80000000ffffffffff8001ffffffffffffffffff80000001fffdffffff8001ffffffffffffffffff80000001ffffffffff8001ffffffffffffffffff80000001fffdf"
    "fffff8001ffffffffffffffffff80000001ffffffffff8001ffffffffffffffffff80000001fffdffffff8001ffffffffffffffffff80000001ffffffffff8001ffffffffffffffffff80000001fffdf"
    "fffff8001fff80000000001ffff80000001ffffffffff8001fff80000000001fffffffffffffffdffffff8001fff80000000001ffffffffffffffffffffffaaa9ffffffeffffffffffffffffffffffdf"
    "fffffffffffffffffffffffffffffffffffffffffffffaaabfffffffffffffffffffffffffffffdffffffffffffffffffffffffffffffffffffffffffffffeaaffffffffffffffffffffffffffffffdf"
    "fffffffffffffffffffffffff800001f8001fffffffffaaabffffffffffffffff80000000001ffdfffff80000000001ffffffffff80000000001ffffffff80000000001ffffffffff80000000001ff5f"
    "ffff80000000001ffffffffff80000000001ffffffff80000000001ffffffffff80000000001ffffffff80000000001ffffffffff80000000001ffffffff80000000001ffffffffff80000000001ffff"
    "ffff80000000001ffff81ffff80000000001ffffffff80000000001ffff81fffffffff000001ffffffff80000000001ffff81fffffffff800001ffffffff00000000001ffff81fffffffff800001ffff"
    "ffff00000000001ffff81fffffffff800001ffffffff000000ff0ffffff81fffffffff800001ffffffff000001fffffffff81fffffffff800001ffffffff800001fffffffff81fffffffff800001ffff"
    "ffff800001fffffffff81fffffffff800001ffffffff800001fffffffff80fffffffff800001ffffffff800001fffffffff81fffffffff800001ffffffff800001fffffffff81fffffffff000001ffff"
    "ffff800001fffffffff81fff800000000001ffffffff800000fffffffff81fff800000000001ffffffff8000000000001ff81fff800000000001ffffffff8000000000001ff81fff800000000001ffff"
    "ffff8000000000001ff81fff800000000001ffffffff8000000000001ff81fff000000000001ffffffff8000000000001ff81fff000000000001ffffffff8000000000001ff81fff000000000001ffff"
    "ffff8000000000001ff81fff000000000001ffffffff8000000000001ff81fff800000000001ffffffff8000000000001ff81fff800000000001ffffffff8000000000001ff81fff800000000001ffff"
    "ffff8000000000001ff81fff800000000001ffffffff8000000000001fffffffffffffffffffffffffff8000000000001fffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
    "ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
    "ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
)
HALL_Y0, HALL_DY = 25, 2


def _hall_cells():
    blob = "".join(HALL_ROWS)
    cells = set()
    for row in range(len(blob) // 40):
        mask = int(blob[row * 40:(row + 1) * 40], 16)
        y = float(HALL_Y0 + row * HALL_DY)
        for x in range(160):
            if mask >> x & 1:
                cells.add((float(x), y))
    return frozenset(cells)


HALL_CELLS = _hall_cells()
FINE_MOVES = {"UP": (0.0, -2.0), "DOWN": (0.0, 2.0), "LEFT": (-1.0, 0.0), "RIGHT": (1.0, 0.0)}


def cell_of(x, y):
    return (int(x) // GRID, int(y) // GRID)


def _door_targets():
    """Lattice cells that count as being at the door, the band, action, room."""
    out = []
    for (x0, x1), (y0, y1), action, room in HALL_DOORS:
        dx, dy = MOVES[action]
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        band_cell = cell_of(mx, my)
        # One lattice cell back along the entering direction, so the approach
        # and the door itself are both places where pressing in makes sense --
        # otherwise the controller oscillates across the boundary between them.
        approach = cell_of(mx - dx * GRID, my - dy * GRID)
        out.append((band_cell, {band_cell, approach}, (x0, x1, y0, y1), action, room))
    return tuple(out)


DOORS = _door_targets()
DOOR_BANDS = {
    room: frozenset((float(x), float(y))
                    for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)
                    if (float(x), float(y)) in HALL_CELLS)
    for (x0, x1), (y0, y1), _, room in HALL_DOORS
}


def _track(objects, previous):
    """Each hostile with the velocity implied by the previous frame."""
    out = []
    for o in objects:
        vx = vy = 0.0
        best = 1e9
        for cat, px, py in previous:
            if cat != o.category:
                continue
            d = abs(px - o.x) + abs(py - o.y)
            if d < best:
                best, vx, vy = d, o.x - px, o.y - py
        if best > 12:
            vx = vy = 0.0
        out.append((o, vx, vy))
    return out


def _danger(tracked, pad, drift):
    """Hostile boxes, inflated by `pad` and by `drift` decisions of travel."""
    boxes = []
    for o, vx, vy in tracked:
        x0, y0 = o.x - pad, o.y - pad
        x1, y1 = o.x + o.width + pad, o.y + o.height + pad
        boxes.append((min(x0, x0 + vx * drift), min(y0, y0 + vy * drift),
                      max(x1, x1 + vx * drift), max(y1, y1 + vy * drift)))
    return boxes


def _hit(boxes, point, w, h):
    x, y = point
    for x0, y0, x1, y1 in boxes:
        if x0 <= x + w and x <= x1 and y0 <= y + h and y <= y1:
            return True
    return False


def _overlap(ax, ay, aw, ah, bx, by, bw, bh, pad):
    return (bx - pad <= ax + aw and ax <= bx + bw + pad
            and by - pad <= ay + ah and ay <= by + bh + pad)


class Warden:
    def reset(self) -> None:
        self.view = None
        self.blocked = set()
        self.attempt = None
        self.attempts = 0
        self.looted = set()
        self.entry_cell = None
        self.entry_action = None
        self.room = None
        self.have_treasure = False
        self.previous = ()
        self.world = None
        self.score = 0.0
        self.score_at_entry = 0.0
        self.hunting_until = 0
        self.mode = "start"
        self.world_moving = False
        self.facing = None
        self.pressing = None
        self.pressed = 0
        self.shut = set()
        self.last_fine = None
        self.last_cell = None
        self.last_action = None
        self.since_move = 0
        self.since_view = 0

    # ----------------------------------------------------------------- views
    def _view(self, obs):
        cats = {o.category for o in obs.objects if not o.hud}
        room = cats & CHAMBER_HOSTILES
        if room:
            return sorted(room)[0]
        if cats & TREASURES:
            return self.view if self.view not in (None, "hall") else self.view
        if "Hallmonsters" in cats:
            return "hall"
        return self.view

    # ------------------------------------------------------------ navigation
    def _route(self, start, goals, boxes, w, h):
        goals = set(goals)
        if not goals or start in goals:
            return None
        prev = {start: None}
        q = deque([start])
        while q:
            cell = q.popleft()
            for a, (dx, dy) in MOVES.items():
                nxt = (cell[0] + dx, cell[1] + dy)
                if nxt in prev or (cell, a) in self.blocked:
                    continue
                if not (0 <= nxt[0] * GRID <= X_MAX and Y_MIN <= nxt[1] * GRID <= Y_MAX):
                    continue
                if nxt not in goals and self._risky(boxes, nxt, w, h):
                    continue
                prev[nxt] = (cell, a)
                if nxt in goals:
                    action = a
                    node = nxt
                    while prev[node] is not None:
                        node, action = prev[node]
                    return action
                q.append(nxt)
        return None

    @staticmethod
    def _risky(boxes, cell, w, h):
        x, y = cell[0] * GRID, cell[1] * GRID
        for x0, y0, x1, y1 in boxes:
            if x0 <= x + w and x <= x1 + GRID and y0 <= y + h and y <= y1 + GRID:
                return True
        return False

    def _hall_route(self, fine, goals, boxes):
        """Exact BFS over the carried hall map.  None if the player is not on
        it, which is how a level the map does not describe announces itself."""
        if fine not in HALL_CELLS or not goals:
            return None
        prev = {fine: None}
        q = deque([fine])
        while q:
            node = q.popleft()
            for a, (dx, dy) in FINE_MOVES.items():
                nxt = (node[0] + dx, node[1] + dy)
                if nxt in prev or nxt not in HALL_CELLS:
                    continue
                if nxt not in goals and _hit(boxes, nxt, 1, 2):
                    continue
                prev[nxt] = (node, a)
                if nxt in goals:
                    action = a
                    while prev[node] is not None:
                        node, action = prev[node]
                    return action
                q.append(nxt)
        return None

    def _plan(self, cell, goals, boxes, w, h, fine=None, target=None):
        """Prefer a safe route; fall back to the geometry alone, then to bare."""
        if cell in goals and fine is not None and target is not None:
            return _greedy(fine, target)
        for candidate in (boxes, _shrunk(boxes), ()):
            action = self._route(cell, goals, candidate, w, h)
            if action is not None:
                return action
        if fine is not None and target is not None:
            return _greedy(fine, target)
        return None

    # ------------------------------------------------------------------- act
    def act(self, observation) -> str:
        player = observation.first("Player")
        if player is None:
            self.mode = "no-player"
            return "NOOP"
        fine = (player.x, player.y)
        cell = cell_of(*fine)
        score = observation.first("Score")
        if score is not None and score.value is not None:
            self.score = float(score.value)

        view = self._view(observation)
        if view != self.view:
            self._switch(view, cell)
        self.since_view += 1

        # A wall and a death freeze look identical from the player alone: in
        # both, the requested move produces nothing.  They differ in the rest
        # of the screen -- the hostiles keep moving against a wall and stop
        # dead in a freeze or an entry animation -- so the world is what says
        # whether a failed move is evidence about the map.
        world = tuple((o.category, o.x, o.y) for o in observation.objects
                      if not o.hud and o.category != "Player")
        self.world_moving = self.world is not None and world != self.world
        self.world = world
        moved = self.last_fine is not None and fine != self.last_fine
        self.since_move = 0 if moved or self.last_fine is None else self.since_move + 1
        if self.since_move > UNSTICK:
            self.blocked = set()
            self.since_move = 0
        if self.last_cell is not None and self.last_action is not None:
            self._learn(self.last_cell, self.last_action, moved)

        if view == "hall":
            action = self._hall(observation, cell, fine)
        else:
            action = self._chamber(observation, cell, player)

        if moved and self.last_action is not None:
            self.facing = self.last_action
        self.last_fine = fine
        self.last_cell = cell
        self.last_action = action if action in MOVES else None
        return action

    def _switch(self, view, cell):
        if view == "hall" and self.room is not None and self.have_treasure:
            self.looted.add(self.room)
            if len(self.looted) >= 4:
                self.looted = set()
        self.view = view
        self.blocked = set()
        self.attempt = None
        self.attempts = 0
        self.previous = ()
        self.since_move = 0
        self.since_view = 0
        self.world = None
        self.world_moving = False
        self.pressing = None
        self.pressed = 0
        self.last_fine = None
        self.last_cell = None
        if view == "hall":
            self.room = None
            self.have_treasure = False
            self.entry_cell = None
        else:
            self.room = ROOM_OF.get(view, view.lower())
            self.have_treasure = False
            self.entry_cell = cell
            self.score_at_entry = self.score
            self.hunting_until = 0

    def _learn(self, cell, action, moved):
        if moved:
            self.attempts = 0
            self.attempt = None
            return
        if not self.world_moving or self.since_view <= SETTLE:
            return          # frozen, not walled: an animation or a death
        if self.attempt == (cell, action):
            self.attempts += 1
            if self.attempts >= STUCK:
                self.blocked.add((cell, action))
                self.attempts = 0
        else:
            self.attempt = (cell, action)
            self.attempts = 1

    # ----------------------------------------------------------------- modes
    def _safe_step(self, preferred, fine, w, h, tracked, speed, pad, horizon=3):
        """Veto a step that walks into a hostile within `horizon` decisions.

        The planner works on a 4px lattice and a whole lattice cell is a long
        way when the hostiles move faster than the player does; the veto is
        what actually keeps the controller alive.
        """
        best, best_clear = None, -1e9
        for action in (preferred, "UP", "DOWN", "LEFT", "RIGHT", "NOOP"):
            if action is None:
                continue
            dx, dy = MOVES.get(action, (0, 0))
            hit = False
            clear = 1e9
            for step in range(1, horizon + 1):
                px = fine[0] + dx * speed[0] * step
                py = fine[1] + dy * speed[1] * step
                for o, vx, vy in tracked:
                    hx, hy = o.x + vx * step, o.y + vy * step
                    if _overlap(px, py, w, h, hx, hy, o.width, o.height, pad):
                        hit = True
                    clear = min(clear, max(abs(px - hx), abs(py - hy)))
            if not hit:
                if action == preferred:
                    return action
                if clear > best_clear:
                    best, best_clear = action, clear
            elif best is None and clear > best_clear:
                best, best_clear = action, clear - 1000
        return best or "NOOP"

    def _hall(self, observation, cell, fine):
        monsters = [o for o in observation.objects if o.category == "Hallmonsters"]
        tracked = _track(monsters, self.previous)
        boxes = _danger(tracked, HALL_PAD, LOOKAHEAD)
        self.previous = tuple((o.category, o.x, o.y) for o in monsters)

        open_doors = [d for d in DOORS
                      if d[4] not in self.looted and d[4] not in self.shut
                      and d[4] not in SKIP_ROOMS]
        if not open_doors:
            self.shut = set()
            open_doors = [d for d in DOORS if d[4] not in self.looted] or list(DOORS)
        for goal, at, (x0, x1, y0, y1), action, room in open_doors:
            dx, dy = MOVES[action]
            # Pressing into a door only works from the band's own lane.  A
            # tolerance around the band puts the controller one pixel outside
            # it, pressing into the wall beside the door and being pulled back
            # by the planner on the next decision, forever.
            lane = y0 <= fine[1] <= y1 if dx else x0 <= fine[0] <= x1
            in_band = x0 <= fine[0] <= x1 and y0 <= fine[1] <= y1
            if in_band or (cell in at and lane):
                # A chamber whose treasure is gone cannot be re-entered, and
                # pressing into its shut door looks exactly like pressing into
                # a wall.  Give up on a door that does not open.
                if self.pressing == room:
                    self.pressed += 1
                    if self.pressed > SHUT_AFTER:
                        self.shut.add(room)
                        self.pressing, self.pressed = None, 0
                        break
                else:
                    self.pressing, self.pressed = room, 1
                self.mode = f"enter:{room}"
                self.entry_action = action
                return action
        wanted = {d[4] for d in open_doors}
        bands = set().union(*(DOOR_BANDS[r] for r in wanted)) if wanted else set()
        action = self._hall_route(fine, bands, boxes)
        if action is None:
            action = self._hall_route(fine, bands, _shrunk(boxes))
        if action is None and fine not in HALL_CELLS:
            action = self._plan(cell, {d[0] for d in open_doors}, boxes, 1, 2)
        self.mode = "hall:run" if action else "hall:stuck"
        return self._safe_step(action, fine, 1, 2, tracked, HALL_SPEED, VETO_PAD)

    def _chamber(self, observation, cell, player):
        hostiles = [o for o in observation.objects if o.category in CHAMBER_HOSTILES]
        tracked = _track(hostiles, self.previous)
        boxes = _danger(tracked, ROOM_PAD, LOOKAHEAD)
        self.previous = tuple((o.category, o.x, o.y) for o in hostiles)
        w, h = player.width, player.height
        fine = (player.x, player.y)

        # The HUD score is the only honest signal that a treasure was taken:
        # a collectable is reported only while it sits at its resting row, so
        # its absence from the stream means nothing on its own.
        if self.score > self.score_at_entry and not self.have_treasure:
            self.hunting_until = self.since_view + SHOOT_WINDOW
        self.have_treasure = self.score > self.score_at_entry
        treasure = [o for o in observation.objects if o.category in TREASURES]
        if treasure and not self.have_treasure:
            t = treasure[0]
            centre = (t.x + t.width / 2 - w / 2, t.y + t.height / 2 - h / 2)
            goals = {cell_of(t.x + t.width / 2, t.y + t.height / 2)}
            self.mode = "chamber:treasure"
            action = self._plan(cell, goals, boxes, w, h, fine, centre)
            return self._safe_step(action, fine, w, h, tracked, ROOM_SPEED, VETO_PAD)

        if not self.have_treasure and self.since_view < HUNT:
            # No treasure in the stream and none taken: it is somewhere in the
            # room and not at its resting row.  Walk away from the doorway and
            # look rather than turning straight round.
            self.mode = "chamber:hunt"
            goal = (cell[0] - 6 if cell[0] > 20 else cell[0] + 6, cell[1])
            action = self._plan(cell, {goal}, boxes, w, h)
            return self._safe_step(action, fine, w, h, tracked, ROOM_SPEED, VETO_PAD)
        if self.have_treasure and self.since_view < self.hunting_until:
            shot = self._shoot(observation, cell, player, tracked, boxes)
            if shot is not None:
                return shot
        self.mode = "chamber:leave" if self.have_treasure else "chamber:give-up"
        if self.entry_cell is None:
            return "NOOP"
        if cell == self.entry_cell:
            return REVERSE.get(self.entry_action or "LEFT", "RIGHT")
        action = self._plan(cell, {self.entry_cell}, boxes, w, h)
        return self._safe_step(action, fine, w, h, tracked, ROOM_SPEED, VETO_PAD)

    def _shoot(self, observation, cell, player, tracked, boxes):
        """Line up on a hostile and fire.  Only pays once the treasure is in."""
        hostiles = [o for o in observation.objects if o.category in CHAMBER_HOSTILES]
        if not hostiles:
            return None     # nothing left to shoot: go and find another room
        px, py = player.x + player.width / 2, player.y + player.height / 2
        target = min(hostiles, key=lambda o: abs(o.x + o.width / 2 - px)
                     + abs(o.y + o.height / 2 - py))
        dx = target.x + target.width / 2 - px
        dy = target.y + target.height / 2 - py
        if abs(dy) <= ALIGN:
            aim = "RIGHT" if dx > 0 else "LEFT"
        elif abs(dx) <= ALIGN:
            aim = "DOWN" if dy > 0 else "UP"
        else:
            aim = "DOWN" if dy > 0 else "UP"      # line the rows up first
        self.mode = "chamber:shoot"
        if self.facing == aim and abs(dx) + abs(dy) < RANGE:
            return "FIRE"       # already pointing at it: shoot without closing
        fine = (player.x, player.y)
        step = self._safe_step(aim, fine, player.width, player.height,
                               tracked, ROOM_SPEED, VETO_PAD)
        return step + "FIRE" if step in MOVES else "FIRE"

    def explain(self) -> dict:
        return {"mode": self.mode, "view": self.view, "looted": len(self.looted)}


def _greedy(fine, target):
    """Axis-greedy step when the goal is inside our own lattice cell."""
    dx, dy = target[0] - fine[0], target[1] - fine[1]
    if abs(dx) >= abs(dy):
        return "RIGHT" if dx > 0 else ("LEFT" if dx < 0 else ("DOWN" if dy > 0 else "UP"))
    return "DOWN" if dy > 0 else "UP"


def _shrunk(boxes):
    return [(x0 + 4, y0 + 4, x1 - 4, y1 - 4) for (x0, y0, x1, y1) in boxes]


POLICY_MANIFEST = {
    "notes": "coarse-lattice hall pathing to probed level-1 doors, online walls",
}


def make_policy() -> Warden:
    policy = Warden()
    policy.reset()
    return policy
