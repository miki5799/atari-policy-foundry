"""Interpretable object-only policy for the Private Eye learning capsule.

The controller is a phase machine over visibly carried objects and score deltas.
Its navigation primitives are closed-loop: jump near hazards, probe aligned
passages, and reverse when recent horizontal observations show a stall.
"""

from __future__ import annotations

from collections import deque
from typing import Any


class PrivateEyePolicy:
    """Runnable policy using only current/prior public object observations."""

    HAZARDS = frozenset(
        {
            "Mud",
            "Barrier",
            "RoadBlock",
            "Plant",
            "PottetPlant",
            "Pottet_Plant",
            "Brick",
            "Dove",
            "Lizard",
            "Badguy",
            "Badguy_Head",
            "Knife",
        }
    )
    POST_RETURN_PASSAGES = (False, True, True, True)

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.phase = "seek_gun"
        self.direction = "RIGHT"
        self.pulse = 0
        self.entry_steps = 0
        self.passage_cooldown = 0
        self.horizontal_positions: deque[float] = deque(maxlen=16)

        self.last_score: float | None = None
        self.last_gun = False
        self.last_bag = False
        self.seen_gun = False
        self.seen_bag = False

        self.post_gun_passages = 0
        self.bag_passages = 0
        self.post_return_passages = 0

    @staticmethod
    def _object(observation: Any, category: str) -> Any | None:
        return next(
            (obj for obj in observation.objects if obj.category == category),
            None,
        )

    @staticmethod
    def _center_x(obj: Any) -> float:
        return float(obj.x) + float(obj.width) / 2.0

    def _update_task_phase(self, observation: Any) -> None:
        categories = {obj.category for obj in observation.objects}
        gun = "Gun" in categories
        bag = "Money_Bag" in categories
        score_obj = self._object(observation, "Score")
        score = None if score_obj is None else float(score_obj.value)
        score_delta = 0.0
        if score is not None and self.last_score is not None:
            score_delta = score - self.last_score

        if gun and not self.seen_gun:
            self.seen_gun = True
            self.phase = "carry_gun"
            self.direction = "LEFT"
            self.horizontal_positions.clear()

        if self.last_gun and not gun:
            if score_delta >= 10_000:
                self.phase = "seek_bag"
                self.post_gun_passages = 0
            else:
                self.phase = "seek_gun"

        if bag and not self.seen_bag:
            self.seen_bag = True
            self.phase = "carry_bag"
            self.bag_passages = 0

        if self.last_bag and not bag:
            if score_delta >= 20_000:
                self.phase = "seek_fiend"
                self.direction = "LEFT"
                self.post_return_passages = 0
                self.horizontal_positions.clear()
            else:
                self.phase = "seek_bag"
                self.seen_bag = False

        if self.phase == "seek_fiend" and score_delta >= 25_000:
            self.phase = "carry_fiend"
            self.direction = "LEFT"
            self.horizontal_positions.clear()

        self.last_gun = gun
        self.last_bag = bag
        if score is not None:
            self.last_score = score

    def _passage_choice(self) -> bool:
        if self.phase == "seek_bag":
            take = self.post_gun_passages != 0
            self.post_gun_passages += 1
            return take
        if self.phase == "carry_bag":
            take = self.bag_passages == 0
            self.bag_passages += 1
            return take
        if self.phase == "seek_fiend":
            index = self.post_return_passages
            self.post_return_passages += 1
            if index < len(self.POST_RETURN_PASSAGES):
                return self.POST_RETURN_PASSAGES[index]
            return True
        return True

    def act(self, observation: Any) -> str:
        """Return one ALE action name for a public PolicyObservation."""

        self._update_task_phase(observation)
        player = self._object(observation, "Player")
        car = self._object(observation, "Car")
        if player is None or car is None:
            return "NOOP"

        self.pulse += 1
        self.passage_cooldown = max(0, self.passage_cooldown - 1)
        self.horizontal_positions.append(float(car.x))

        route_active = self.phase not in {"seek_gun", "carry_fiend"}
        if (
            route_active
            and self.entry_steps == 0
            and len(self.horizontal_positions) == self.horizontal_positions.maxlen
            and max(self.horizontal_positions) - min(self.horizontal_positions) < 8
        ):
            self.direction = "LEFT" if self.direction == "RIGHT" else "RIGHT"
            self.horizontal_positions.clear()

        passages = [
            obj
            for obj in observation.objects
            if not obj.hud and obj.category == "Passage"
        ]
        aligned = any(
            abs(self._center_x(passage) - self._center_x(car)) < 18
            for passage in passages
        )
        if (
            route_active
            and self.entry_steps == 0
            and self.passage_cooldown == 0
            and aligned
        ):
            if self._passage_choice():
                self.entry_steps = 35
                self.passage_cooldown = 140
            else:
                self.passage_cooldown = 80

        if self.phase == "carry_fiend":
            self.direction = "LEFT"
            self.entry_steps = 0
            return "LEFT"

        if self.entry_steps:
            self.entry_steps -= 1
            return "UP"

        nearby_hazard = any(
            not obj.hud
            and obj.category in self.HAZARDS
            and abs(self._center_x(obj) - self._center_x(player)) < 55
            for obj in observation.objects
        )
        jumping = float(player.y) < 149
        if nearby_hazard or jumping:
            return self.direction + "FIRE" if self.pulse % 2 else self.direction
        return self.direction

    def status(self) -> dict[str, Any]:
        """Small diagnostic state for evaluation; it is not a policy input."""

        return {
            "phase": self.phase,
            "direction": self.direction,
            "post_gun_passages": self.post_gun_passages,
            "bag_passages": self.bag_passages,
            "post_return_passages": self.post_return_passages,
        }

POLICY_MANIFEST = {"imported": True, "grounded": True}


def make_policy() -> PrivateEyePolicy:
    return PrivateEyePolicy()
