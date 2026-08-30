"""A deliberately minimal example artifact: shows the required interface only.

It is not a good policy and is not meant to be a starting point for a
controller.  It exists so the harness has something to run end to end, and to
demonstrate `explain()`, which lets `arcade.forensics` group failures by the
policy's own modes.
"""

from __future__ import annotations

POLICY_MANIFEST = {"notes": "example only"}


class ReflexPolicy:
    def reset(self) -> None:
        self.mode = "start"
        self.step = 0

    def act(self, observation) -> str:
        self.step += 1
        player = observation.first("Player")
        if player is None:
            self.mode = "no-player"
            return "NOOP"
        others = [o for o in observation.objects if not o.hud and o.category != "Player"]
        if not others:
            self.mode = "idle"
            return "RIGHT" if (self.step // 30) % 2 else "LEFT"
        nearest = min(others, key=lambda o: abs(o.x - player.x) + abs(o.y - player.y))
        self.mode = f"toward:{nearest.category}"
        vertical = "DOWN" if nearest.y > player.y + 4 else ("UP" if nearest.y < player.y - 4 else "")
        horizontal = "RIGHT" if nearest.x > player.x else "LEFT"
        return (vertical + horizontal) + "FIRE"

    def explain(self) -> dict:
        return {"mode": self.mode}


def make_policy() -> ReflexPolicy:
    return ReflexPolicy()
