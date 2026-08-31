"""Bank Heist artifact: route through the town to the nearest bank.

The maze is not in the object stream -- the objects are the car, the banks,
the cops and the dynamite, and nothing else -- so the town was flood-filled
with clone/restore and is carried here.  It is a prior, not gospel: the four
towns of a level are near-identical but not equal, so an edge the car cannot
actually take is retired the moment a standing request stops producing
movement along its own axis.

The car steers like a maze game.  A direction is a standing request and the
car carries on to the next junction before it turns, so the controller
re-plans from the reported position every decision rather than following a
path it committed to.
"""

from __future__ import annotations

from collections import deque

MOVES = {"UP": (0, -2), "DOWN": (0, 2), "LEFT": (-2, 0), "RIGHT": (2, 0)}
OPPOSITE = {"UP": "DOWN", "DOWN": "UP", "LEFT": "RIGHT", "RIGHT": "LEFT"}

WIDTH = 160             # the town wraps on x, so distances are cyclic
STALL = 6               # decisions of a standing request that moves nothing
COP_NEAR = 24           # cells this close to a cop are refused by the planner
FUSE = 22               # a cop this close behind is worth a stick of dynamite
FORGET = 900            # a retired edge is retried after this long
NODES = 2500            # cap on one search, so a bad map cannot cost the frame
DILATE = 1              # treat cells touching the mapped town as open too
HUNT = 1                # with no bank on screen, go and blow up a cop
ADRIFT_BEARING = 0      # with no route at all, steer by bearing rather than flee
TOUCH = 10              # clearance kept from the cops that are not the target
RING_IN, RING_OUT = 12, 22   # the band around a cop worth waiting in to bomb it

# Town 1, flood-filled with clone/restore over three seeds and quantised to a
# 2px lattice.  One row of 80 bits per y from 46 to 166, low bit = x 0.
TOWN_ROWS = (
    "001fffffffffffffff0000100410004001040100001004100040010401000010041000400104010000100410004001040100"
    "001004100040010401000010041000400104010000100410004001040100001ffc1fffffff07ff0000010010400041001000"
    "0001001040004100100000010010400041001000000100104000410010000001001040004100100000010010400041001000"
    "00010010400041001000003ffff07fffc1ffffe0000101000404001010000001010004040010100000010100040400101000"
    "00010100040400101000000101000404001010000001010004040010100000010100040400101000001f01fffc07fff01f00"
    "0010010004040010010000100100040400100100001001000404001001000010010007fc0010010000100100040400100100"
    "0010010004040010010000100100040400100100007ffffffc07ffffffe00010000040004000010000100000400040000100"
    "0010000040004000010000100000400040000100001000004000400001000010000040004000010000100000400040000100"
    "00107fffffffffffc100001040400040004041000010404000400040410000104040004000404100001fc040004000407f00"
    "00004040004000404000000040400040004040000000404000400040400000004041fffff040400000004041004010404000"
    "0000404100401040400000004041004010404000001fc041004010407f000010004100401040010000100041004010400100"
    "001000410040104001000010004107fc10400100001000410404104001000010004104041040010000100041040410400100"
    "001ffffffc07ffffff00"
)
TOWN_Y0 = 46


def _town_cells():
    blob = "".join(TOWN_ROWS)
    cells = set()
    for row in range(len(blob) // 20):
        mask = int(blob[row * 20:(row + 1) * 20], 16)
        y = TOWN_Y0 + row * 2
        for index in range(80):
            if mask >> index & 1:
                cells.add((index * 2, y))
    return frozenset(cells)


TOWN = _town_cells()


def _dilate(cells):
    """The flood fill leaves single-cell gaps, and a one-cell gap in a maze of
    one-cell corridors disconnects the graph: the car is then stranded in a
    component with no bank in it, wanders, and the tank runs out.  Cells
    touching the map are treated as open and retired if they turn out not to
    be."""
    out = set(cells)
    for x, y in cells:
        for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
            out.add(((x + dx) % WIDTH, y + dy))
    return frozenset(out)


OPEN = _dilate(TOWN)


def cell_of(x, y):
    return (int(x) // 2 * 2 % WIDTH, int(y) // 2 * 2)


def _wrap(dx):
    if dx > WIDTH / 2:
        return dx - WIDTH
    if dx < -WIDTH / 2:
        return dx + WIDTH
    return dx



class Driver:
    def reset(self) -> None:
        self.request = "RIGHT"
        self.stalled = 0
        self.last = None
        self.blocked = {}
        self.step = 0
        self.mode = "start"
        self.heading = "RIGHT"

    # ------------------------------------------------------------ navigation
    def _passable(self, cell, danger):
        return cell in (OPEN if DILATE else TOWN) and cell not in danger

    def _route(self, start, goals, danger):
        if not goals:
            return None
        prev = {start: None}
        queue = deque([start])
        budget = NODES
        while queue and budget > 0:
            budget -= 1
            cell = queue.popleft()
            for action, (dx, dy) in MOVES.items():
                nxt = ((cell[0] + dx) % WIDTH, cell[1] + dy)
                if nxt in prev or self.blocked.get((cell, action), -FORGET) > self.step - FORGET:
                    continue
                if nxt not in goals and not self._passable(nxt, danger):
                    continue
                prev[nxt] = (cell, action)
                if nxt in goals:
                    node, move = nxt, action
                    while prev[node] is not None:
                        node, move = prev[node]
                    return move
                queue.append(nxt)
        return None

    def _danger(self, cops, radius=None):
        radius = COP_NEAR if radius is None else radius
        out = set()
        for cop in cops:
            cx, cy = cell_of(cop.x, cop.y)
            for dx in range(-radius, radius + 1, 2):
                for dy in range(-radius, radius + 1, 2):
                    if abs(dx) + abs(dy) <= radius:
                        out.add(((cx + dx) % WIDTH, cy + dy))
        return out

    # ------------------------------------------------------------------- act
    def act(self, observation) -> str:
        self.step += 1
        car = observation.first("Player")
        if car is None:
            self.mode = "no-car"
            return "NOOP"
        here = (car.x, car.y)
        dx, dy = MOVES.get(self.request, (0, 0))
        progressed = self.last is not None and (
            (dx and _wrap(car.x - self.last[0]) * dx > 0)
            or (dy and (car.y - self.last[1]) * dy > 0)
        )
        if progressed:
            self.heading = self.request
            self.stalled = 0
        elif self.last is not None:
            # Sliding on to the next junction is not progress, and neither is
            # being nudged sideways; only movement along the requested axis
            # clears the stall, or a walled turn is re-requested forever.
            self.stalled += 1
            if self.stalled >= STALL:
                self.blocked[(cell_of(*here), self.request)] = self.step
                self.stalled = 0
        self.last = here

        banks = observation.of("Bank")
        cops = [o for o in observation.objects if o.category == "Police"]
        bombs = [o for o in observation.objects if o.category == "Dynamite"]

        cell = cell_of(car.x, car.y)
        if banks:
            goals = {cell_of(b.x, b.y) for b in banks}
            action = self._route(cell, goals, self._danger(cops))
            if action is None:
                action = self._route(cell, goals, set())
                self.mode = "bank:through-cops" if action else "adrift"
            else:
                self.mode = "bank"
        elif HUNT and cops:
            # Every robbery puts another cop in the town and takes its bank
            # away, and the banks only come back when a cop is destroyed.  With
            # no bank on the screen there is nothing to drive at but a cop, and
            # driving away from them until the tank is empty was ending every
            # episode on the panel.
            #
            # The target is a ring around the cop rather than the cop itself:
            # a clearance that keeps the car off it also fences off every cell
            # the search would have to pass through to get near it, so the
            # route came back empty every time.
            target = min(cops, key=lambda c: abs(_wrap(c.x - car.x)) + abs(c.y - car.y))
            centre = cell_of(target.x, target.y)
            ring = {c for c in OPEN
                    if RING_IN <= abs(_wrap(c[0] - centre[0])) + abs(c[1] - centre[1]) <= RING_OUT}
            others = [c for c in cops if c is not target]
            action = self._route(cell, ring, self._danger(others, TOUCH))
            self.mode = "hunt" if action else "adrift"
        else:
            action = None
            self.mode = "adrift"
        if action is None:
            action = (self._bearing(car, banks, cops) if ADRIFT_BEARING
                      else self._flee(cell, cops))
        self.request = action

        if self._should_bomb(car, cops, bombs):
            self.mode = "bomb:" + self.mode
            return action + "FIRE"
        return action

    def _bearing(self, car, banks, cops):
        """No route on the carried map: steer by the bearing to the nearest
        bank and let the edge retirement deal with the walls.  Wandering away
        from the cops instead is how the tank ends up empty."""
        targets = list(banks) or list(cops)
        order = []
        if targets:
            aim = min(targets,
                      key=lambda o: abs(_wrap(o.x - car.x)) + abs(o.y - car.y))
            dx, dy = _wrap(aim.x - car.x), aim.y - car.y
            axes = []
            if abs(dx) > 2:
                axes.append(("RIGHT" if dx > 0 else "LEFT", abs(dx)))
            if abs(dy) > 2:
                axes.append(("DOWN" if dy > 0 else "UP", abs(dy)))
            axes.sort(key=lambda a: -a[1])
            order = [a for a, _ in axes]
        for action in ("UP", "RIGHT", "DOWN", "LEFT"):
            if action not in order:
                order.append(action)
        cell = cell_of(car.x, car.y)
        for action in order:
            if self.blocked.get((cell, action), -FORGET) <= self.step - FORGET:
                return action
        return order[0]

    def _flee(self, cell, cops):
        """No route anywhere: take the passable step that is furthest from the
        nearest cop, and failing that keep the heading."""
        best, best_score = None, -1.0
        for action, (dx, dy) in MOVES.items():
            nxt = ((cell[0] + dx) % WIDTH, cell[1] + dy)
            if nxt not in TOWN:
                continue
            score = min((abs(_wrap(c.x - nxt[0])) + abs(c.y - nxt[1]) for c in cops),
                        default=999.0)
            if score > best_score:
                best, best_score = action, score
        return best or self.heading

    def _should_bomb(self, car, cops, bombs):
        """Only with a cop close behind, and never with a stick already out."""
        if bombs:
            return False
        back = OPPOSITE.get(self.heading)
        if back is None:
            return False
        bx, by = MOVES[back]
        for cop in cops:
            dx, dy = _wrap(cop.x - car.x), cop.y - car.y
            if abs(dx) + abs(dy) > FUSE:
                continue
            if bx and dx * bx > 0 and abs(dy) < 8:
                return True
            if by and dy * by > 0 and abs(dx) < 8:
                return True
        return False

    def explain(self) -> dict:
        return {"mode": self.mode, "request": self.request, "heading": self.heading}


POLICY_MANIFEST = {"notes": "carried town map, online edge retirement, rear dynamite"}


def make_policy() -> Driver:
    policy = Driver()
    policy.reset()
    return policy
