"""Kangaroo: route to the child over the platform graph, punching en route.

Screen 1 is four full-width rows joined by tall ladders.  Screen 2 (and 3) are
staircases of 8px-high, 20-32px-wide "logs" with 8px gaps, joined by 4px-high
ladder stubs.  One graph covers both:

  node  a Platform segment; standing on it puts the player's top edge 24px
        above its own top edge
  edge  a Ladder whose centre sits in the 24px band directly above a segment
        (climb), or a segment one or two 8px steps up/level whose x-span is
        within a leap of this one (hop)

Route = BFS from the segment under the player to the segment the Child rests
on.  A ladder hop is "walk to its column, hold UP"; a step hop is "hold UP plus
the direction", which is the manual's Super Leap.

Hazards are row-local: monkeys and thrown coconuts are bottom-aligned on the
row they threaten, so a same-row test plus a 12px reach decides a punch (200
for a monkey, 100 for a coconut, and the hazard is gone).  A falling coconut
drops down a fixed column through every platform and cannot be punched; the
only answer measured was stepping out of its column.
"""

from __future__ import annotations

from collections import deque

PLAYER_H = 24.0

LADDER_TOL = 3.0
PUNCH_NEAR = 7.0
PUNCH_FAR = 12.0
# decisions the fist is out, then decisions before the next throw
PULSE = 3
REFRACTORY = 10
ROW_TOL = 7.0
DODGE_X = 10.0
DODGE_HYST = 6.0
DODGE_Y = 72.0
# how far apart two segments may be in x and still be one Super Leap
LEAP_GAP = 12.0
# Refuse Super Leaps that must clear an actual gap.  Their launch window is one
# or two pixels wide and it moves between logs, so a miss is a death; the
# overlapping-step hops that build screen 2's lower staircase are not affected.
SAFE_ONLY = True
# monkeys parked at or beyond this x are in the off-screen holding pen
PEN_X = 148.0
# a launched Super Leap is held until the player is settled again; this caps it
JUMP_CAP = 30
# a full ladder is 48px at 8px per two decisions, plus the mount
CLIMB_CAP = 40
# how much of the target's span must sit above us before a straight UP is safe
STRADDLE = 12.0
# Where a Super Leap is launched from, relative to the log's near edge.  The
# window is asymmetric and only a couple of pixels wide: rightward leaps want
# the player flush with the right edge, leftward ones want it 2px inside.
RIGHT_EDGE = 0.0
LEFT_EDGE = 2.0
# px of log under the 8px-wide player before it counts as standing.  Too small
# and a jump arc's apex over a neighbouring log reads as a landing.
MIN_FOOTING = 5.0
# consecutive decisions the target row must be under our feet before the hold
# is released
ARRIVE = 2
# where on a log to wait for monkeys when the screen cannot be climbed
FARM_INSET = 10.0
# room a sidestep needs on the log, and clearance it needs from a row monkey
ESCAPE_ROOM = 14.0
ESCAPE_CLEAR = 26.0
# decisions of standing still owed after a landing before the next jump lifts
COOLDOWN = 8


def _segments(observation):
    return tuple(p for p in observation.of("Platform") if not p.hud)


def _span(p):
    return (p.x, p.x + p.width)


def _gap(a, b):
    a0, a1 = _span(a)
    b0, b1 = _span(b)
    if a1 < b0:
        return b0 - a1
    if b1 < a0:
        return a0 - b1
    return 0.0


def _ladder_center(lad):
    return (lad.x + lad.width / 2, lad.y + lad.height / 2)


def _build_graph(observation):
    segs = _segments(observation)
    ladders = tuple(observation.of("Ladder"))
    edges = {i: [] for i in range(len(segs))}
    for i, a in enumerate(segs):
        a0, a1 = _span(a)
        for lad in ladders:
            lx, ly = _ladder_center(lad)
            if not (a0 - 2 <= lx <= a1 + 2):
                continue
            if not (a.y - 26 <= ly <= a.y + 2):
                continue
            above = [
                (j, b) for j, b in enumerate(segs)
                if b.y < a.y and b.x - 2 <= lx <= b.x + b.width + 2
            ]
            if above:
                j, _ = max(above, key=lambda jb: jb[1].y)
                edges[i].append((j, "ladder", lad))
        for j, b in enumerate(segs):
            if j == i:
                continue
            dy = a.y - b.y
            gap = _gap(a, b)
            # a Super Leap gains exactly one 8px step: from a stand row s a
            # held jump peaks at s-16 but only ever *rests* at s or s-8
            if dy in (8.0, 0.0) and gap <= LEAP_GAP:
                edges[i].append((j, "hop", None))
        # gap hops are the fragile ones -- see _leap
        if SAFE_ONLY:
            edges[i] = [
                e for e in edges[i]
                if e[1] == "ladder" or _gap(a, segs[e[0]]) == 0.0
            ]
    return segs, edges


def _bfs(edges, start, goal):
    if start is None or goal is None:
        return None
    prev = {start: None}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        if node == goal:
            path = []
            while node is not None:
                path.append(node)
                node = prev[node]
            return list(reversed(path))
        for j, kind, ref in edges[node]:
            if j not in prev:
                prev[j] = node
                queue.append(j)
    return None


class RouterPolicy:
    def reset(self) -> None:
        self.mode = "start"
        self.hop = "-"
        self.last = "NOOP"
        self.leaping = 0
        self.target = None
        self.hits = 0
        self.launch_y = None
        self.cooldown = 0
        self.punch = 0
        self.yhist = []

    def _landed(self, observation, player):
        """A held leap chains: keep holding the diagonal and the player hops
        log after log until it hops into a gap.  The leap is over the moment
        the log we aimed at is under our feet."""
        if player is None:
            return False
        # A jump takes ~5 decisions to lift.  Until the feet have left the log
        # the launch position itself looks like a perfectly settled landing.
        if self.launch_y is not None:
            if player.y == self.launch_y:
                return False
            self.launch_y = None
        segs = _segments(observation)
        here = self._standing(segs, player)
        if here is not None and self.target is not None:
            s = segs[here]
            if (s.y, s.x, s.width) == self.target:
                # ... and stay there.  At a ladder's top the player is only
                # half mounted for a few decisions; a sideways step there
                # slides it straight back down the ladder.
                self.hits += 1
                return self.hits >= ARRIVE
            self.hits = 0
        return self._settled(observation, player)

    def _settled(self, observation, player):
        """A jump arc plateaus for up to two decisions at heights that are
        real stand rows elsewhere on the screen.  Only three still decisions
        with ground actually under the feet mean the leap is over."""
        if player is None or len(self.yhist) < 3 or len(set(self.yhist)) != 1:
            return False
        return self._standing(_segments(observation), player) is not None

    # ----------------------------------------------------------- perception
    def _standing(self, segs, player):
        """Only a segment actually under our feet counts.  A jump arc passes
        through the y of rows it is not standing on, and treating one of those
        as ground re-plans mid-leap and cancels the leap."""
        best, best_overlap = None, MIN_FOOTING
        p0, p1 = player.x, player.x + player.width
        for i, p in enumerate(segs):
            if abs(p.y - (player.y + PLAYER_H)) > 2:
                continue
            overlap = min(p1, p.x + p.width) - max(p0, p.x)
            if overlap >= best_overlap:
                best, best_overlap = i, overlap
        return best

    def _highest_reachable(self, segs, edges, here):
        seen = {here}
        queue = deque([here])
        while queue:
            node = queue.popleft()
            for j, _kind, _ref in edges[node]:
                if j not in seen:
                    seen.add(j)
                    queue.append(j)
        return min(seen, key=lambda i: (segs[i].y, -segs[i].width))

    def _fruit_here(self, observation, player, seg):
        """Fruit resting on, or one jump above, the log we are standing on."""
        for f in observation.of("Fruit"):
            if f.hud:
                continue
            if not (seg.x - 4 <= f.x <= seg.x + seg.width + 4):
                continue
            if player.y - 20 <= f.y <= player.y + PLAYER_H:
                return f
        return None

    def _goal(self, segs, child):
        if child is None:
            return None
        base = child.y + child.height
        for i, p in enumerate(segs):
            if 0 <= p.y - base <= 3 and p.x - 4 <= child.x <= p.x + p.width + 4:
                return i
        return None

    def _on_ladder(self, observation, player):
        cx = player.x + player.width / 2
        for lad in observation.of("Ladder"):
            if lad.x - 3 <= cx <= lad.x + lad.width + 3:
                if lad.y - 52 <= player.y <= lad.y + lad.height + 4:
                    return lad
        return None

    def _same_row(self, obj, player):
        return abs((obj.y + obj.height) - (player.y + PLAYER_H)) <= ROW_TOL

    def _punchable(self, observation, player):
        """The punch has a reach and a wind-up, so it has a *band*, not a
        threshold.  Measured against a monkey walking in along the row:
        throwing at 10-14px away kills it and the next one behind it; holding
        FIRE from 16-20px away, or waiting until 4-6px, is a death."""
        for m in observation.of("Monkey"):
            if m.x >= PEN_X:
                continue
            if self._same_row(m, player) and PUNCH_NEAR <= abs(m.x - player.x) <= PUNCH_FAR:
                return m
        for c in observation.of("ThrownCoconut"):
            if c.x >= PEN_X:
                continue
            if self._same_row(c, player) and abs(c.x - player.x) <= PUNCH_FAR:
                return c
        return None

    def _escape(self, observation, player, seg, threat):
        """Step out of the coconut's column -- but not into a monkey.

        Sidestepping blind is how the farming station died: the coconut is
        above, the monkey is beside, and the free-looking direction is the one
        with the monkey in it."""
        cx = player.x + player.width / 2
        away = "LEFT" if threat.x >= cx else "RIGHT"
        other = "RIGHT" if away == "LEFT" else "LEFT"
        for option in (away, other):
            sign = -1.0 if option == "LEFT" else 1.0
            room = (cx - seg.x) if sign < 0 else (seg.x + seg.width - cx)
            if room < ESCAPE_ROOM:
                continue
            if any(
                0.0 <= (m.x + m.width / 2 - cx) * sign <= ESCAPE_CLEAR
                for m in observation.of("Monkey")
                if m.x < PEN_X and self._same_row(m, player)
            ):
                continue
            return option
        return "FIRE"

    def _falling(self, observation, player, already):
        """Hysteresis: once we are running from a column, keep running until
        clear of it.  Flip-flopping on the boundary burned the decisions the
        punch timing needs."""
        width = DODGE_X + (DODGE_HYST if already else 0.0)
        cx = player.x + player.width / 2
        for c in observation.of("FallingCoconut"):
            if abs(c.x - cx) <= width and player.y - DODGE_Y <= c.y <= player.y + 8:
                return c
        return None

    # ------------------------------------------------------------------ act
    def act(self, observation) -> str:
        player = observation.first("Player")
        self.yhist.append(player.y if player is not None else None)
        del self.yhist[:-3]
        if self.leaping > 0:
            self.leaping -= 1
            if not self._landed(observation, player):
                self.mode = "leaping"
                return self.last
            self.leaping = 0
            self.target = None
            self.hits = 0
            self.cooldown = COOLDOWN
        if self.cooldown > 0:
            self.cooldown -= 1
        action = self._act(observation)
        self.last = action
        return action

    def _act(self, observation) -> str:
        player = observation.first("Player")
        if player is None:
            self.mode = "no-player"
            return "NOOP"

        segs, edges = _build_graph(observation)
        here = self._standing(segs, player)
        if here is None:
            if self._on_ladder(observation, player) is not None:
                self.mode = "climbing"
                self.last = "UP"
                return "UP"
            # mid-leap: hold what launched it.  The manual's "continue to hold
            # the diagonal for a higher leap" is literal.
            self.mode = "airborne"
            return self.last

        # Dodging outranks punching.  A falling coconut aims at the column the
        # player is standing in, so a farmer that answers the monkey in front
        # of it instead of the coconut above it dies on schedule.
        threat = self._falling(observation, player, self.mode == "dodge")
        if threat is not None:
            self.mode = "dodge"
            return self._escape(observation, player, segs[here], threat)

        if self.punch > 0:
            self.punch -= 1
            self.mode = "punching"
            return "FIRE" if self.punch >= REFRACTORY else "NOOP"
        target = self._punchable(observation, player)
        if target is not None:
            # A punch goes where she is facing.  Coming out of a sidestep she
            # is facing the wrong way, and the throw misses the monkey that is
            # about to walk into her.
            facing = "E" if target.x >= player.x else "W"
            if player.orientation in ("E", "W") and player.orientation != facing:
                self.mode = "turn"
                return "RIGHT" if facing == "E" else "LEFT"
            self.mode = "punch"
            self.punch = PULSE + REFRACTORY - 1
            return "FIRE"

        goal = self._goal(segs, observation.first("Child"))
        path = _bfs(edges, here, goal)
        if path is None:
            # No route to the child.  Climb as high as the safe hops reach --
            # that is where the fruit and the monkeys are -- and settle there.
            goal = self._highest_reachable(segs, edges, here)
            path = _bfs(edges, here, goal) if goal != here else None
        if path is None:
            # No route to the child from here.  Standing still is fatal --
            # coconuts fall down fixed columns -- and monkeys walk in from the
            # right, so hold station near the right end of this log and punch:
            # 200 a monkey is the only income left on a screen we cannot climb.
            self.mode = "farm"
            a = segs[here]
            fruit = self._fruit_here(observation, player, a)
            if fruit is not None:
                return self._toward(player, fruit.x - player.width / 2)
            post = a.x + a.width - player.width - FARM_INSET
            if player.x < post - 1:
                return "RIGHT"
            if player.x > post + 1:
                return "LEFT"
            return "FIRE"
        if len(path) == 1:
            child = observation.first("Child")
            if child is None:
                self.mode = "idle"
                return "NOOP"
            self.mode = "to-child"
            return self._toward(player, child.x)

        nxt = path[1]
        kind, ref = next(
            ((k, r) for j, k, r in edges[here] if j == nxt), ("hop", None)
        )
        self.hop = f"{here}->{nxt}:{kind}"
        if kind == "ladder":
            self.mode = "to-ladder"
            goal_x = ref.x + ref.width / 2 - player.width / 2
            if abs(player.x - goal_x) <= LADDER_TOL:
                self.mode = "climb"
                return "UP"
            return self._toward(player, goal_x)

        self.mode = "leap"
        action = self._leap(player, segs[here], segs[nxt])
        if action.startswith("UP"):
            b = segs[nxt]
            self.target = (b.y, b.x, b.width)
            self.launch_y = player.y
            self.hits = 0
            self.leaping = JUMP_CAP
        return action

    def _leap(self, player, a, b) -> str:
        """Two shapes of hop.

        If enough of the target sits directly above us, stand under its middle
        and jump straight up.  Otherwise run to the edge of this segment
        nearest the target and hold the diagonal: a held leap carries about
        12px sideways, which is exactly one 8px gap plus a margin.  Landing
        short is not a fall back onto the row below -- it is a death."""
        w = player.width
        a0, a1 = _span(a)
        b0, b1 = _span(b)
        over0, over1 = max(a0, b0), min(a1, b1)
        if over1 - over0 >= STRADDLE:
            target = (over0 + over1) / 2 - w / 2
            if abs(player.x - target) > 2:
                return self._toward(player, target)
            return "UP"
        # Launch position is the whole trick, and the window is a few pixels
        # wide.  On the 100-row log (x 56..76) a held UPRIGHT lands on the next
        # log from x=69, 70 or 71 and dies in the gap from x=67; on the 108-row
        # log (x 16..48) it lands from x=38 and x=40 and dies from x=36.  Both
        # windows sit at the far edge, so walk right up to it -- landing short
        # is a death, not a fall back to the row below.
        direction = "RIGHT" if (b0 + b1) > (a0 + a1) else "LEFT"
        if direction == "RIGHT":
            if player.x < a1 - w + RIGHT_EDGE:
                return "RIGHT"
        elif player.x > a0 + LEFT_EDGE:
            return "LEFT"
        if self.cooldown:
            # A jump requested too soon after the last landing does not lift:
            # the player just keeps walking, straight off the end of the log.
            return "NOOP"
        return "UP" + direction

    def _toward(self, player, goal) -> str:
        if player.x < goal - 1:
            return "RIGHT"
        if player.x > goal + 1:
            return "LEFT"
        return "NOOP"

    def explain(self) -> dict:
        return {"mode": self.mode, "hop": self.hop}


def make_policy() -> RouterPolicy:
    return RouterPolicy()
