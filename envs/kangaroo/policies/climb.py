"""Kangaroo: climb to the child, punching what stands in the way.

The screen is a stack of Platform rows joined by Ladder objects.  Standing on a
platform puts the player's top edge 24px above the platform's top edge, so the
platform rows give a ladder of "stand heights"; the ladder that leaves a given
row is the one whose y-span contains that stand height.  The route is therefore
always: walk to the up-ladder of this row, hold UP, repeat, then walk into the
Child on the top row.

Monkeys and thrown coconuts share the row they threaten (all sprites are
bottom-aligned on the platform), so "on my row" is a y test and "in reach" is
an x test.  A punch that lands is worth 200 (monkey) or 100 (coconut) and
removes the hazard; walking into either is a death.
"""

from __future__ import annotations

PLAYER_H = 24.0

LADDER_TOL = 3.0
# a monkey this close in x, on my row, is punchable
PUNCH_X = 12.0
# rows are matched by the bottom-aligned offset of the sprite
ROW_TOL = 7.0
# a falling coconut this close in x, and above us, is a threat
DODGE_X = 10.0
DODGE_Y = 72.0


def _stand_rows(observation):
    return sorted({p.y - PLAYER_H for p in observation.of("Platform")})


class ClimbPolicy:
    def reset(self) -> None:
        self.mode = "start"

    # ------------------------------------------------------------------ util
    def _grounded(self, observation, player):
        return any(abs(r - player.y) <= 2 for r in _stand_rows(observation))

    def _on_ladder(self, observation, player):
        """A ladder whose column we are inside.  Mid-climb the player's y runs
        above the reported ladder box, so the y test is deliberately loose."""
        cx = player.x + player.width / 2
        for lad in observation.of("Ladder"):
            if lad.x - 3 <= cx <= lad.x + lad.width + 3:
                if lad.y - 52 <= player.y <= lad.y + lad.height:
                    return lad
        return None

    def _up_ladder(self, observation, player):
        for lad in observation.of("Ladder"):
            if lad.y - 4 <= player.y <= lad.y + lad.height:
                return lad
        return None

    def _same_row(self, obj, player):
        return abs((obj.y + obj.height) - (player.y + PLAYER_H)) <= ROW_TOL

    def _punchable(self, observation, player):
        cx = player.x + player.width / 2
        for m in observation.of("Monkey"):
            if m.x > 148:  # the off-screen holding pen on the right
                continue
            if self._same_row(m, player) and abs(m.x + m.width / 2 - cx) <= PUNCH_X:
                return m
        for c in observation.of("ThrownCoconut"):
            if self._same_row(c, player) and abs(c.x - cx) <= PUNCH_X:
                return c
        return None

    def _falling(self, observation, player):
        cx = player.x + player.width / 2
        for c in observation.of("FallingCoconut"):
            if abs(c.x - cx) <= DODGE_X and player.y - DODGE_Y <= c.y <= player.y + 8:
                return c
        return None

    # ------------------------------------------------------------------- act
    def act(self, observation) -> str:
        player = observation.first("Player")
        if player is None:
            self.mode = "no-player"
            return "NOOP"

        if not self._grounded(observation, player):
            if self._on_ladder(observation, player) is not None:
                self.mode = "climbing"
                return "UP"
            self.mode = "airborne"
            return "NOOP"

        if self._punchable(observation, player) is not None:
            self.mode = "punch"
            return "FIRE"

        threat = self._falling(observation, player)
        if threat is not None:
            self.mode = "dodge"
            return "LEFT" if threat.x >= player.x + player.width / 2 else "RIGHT"

        ladder = self._up_ladder(observation, player)
        if ladder is None:
            child = observation.first("Child")
            if child is None:
                self.mode = "idle"
                return "NOOP"
            self.mode = "to-child"
            return self._toward(player, child.x)

        self.mode = "to-ladder"
        goal = ladder.x + ladder.width / 2 - player.width / 2
        if abs(player.x - goal) <= LADDER_TOL:
            self.mode = "climb"
            return "UP"
        return self._toward(player, goal)

    def _toward(self, player, goal) -> str:
        if player.x < goal - 1:
            return "RIGHT"
        if player.x > goal + 1:
            return "LEFT"
        return "NOOP"

    def explain(self) -> dict:
        return {"mode": self.mode}


def make_policy() -> ClimbPolicy:
    return ClimbPolicy()
