"""Sparse Seaquest goal events derived only from manual-described concepts."""

from __future__ import annotations

from .contracts import CapabilityEvent, PolicyObservation


def _count(observation: PolicyObservation, category: str) -> int:
    return sum(obj.category == category for obj in observation.objects)


def _value(observation: PolicyObservation, category: str) -> float | None:
    values = [
        float(obj.value)
        for obj in observation.objects
        if obj.category == category and obj.value is not None
    ]
    return values[0] if values else None


class ManualGoalEvents:
    """Counts pickups, full groups, deliveries, and displayed life losses.

    These categories follow directly from the public game instructions. The
    tracker does not add a strategy, shape reward, or expose events to a policy.
    """

    def __init__(self) -> None:
        self.previous_divers = 0
        self.previous_lives: float | None = None

    def reset(self, observation: PolicyObservation) -> None:
        self.previous_divers = _count(observation, "CollectedDiver")
        self.previous_lives = _value(observation, "Lives")

    def update(
        self,
        observation: PolicyObservation,
        *,
        reward: float,
    ) -> list[CapabilityEvent]:
        step = observation.episode_step
        divers = _count(observation, "CollectedDiver")
        lives = _value(observation, "Lives")
        events: list[CapabilityEvent] = []
        if divers > self.previous_divers:
            for _ in range(divers - self.previous_divers):
                events.append(CapabilityEvent("goal", step, "diver_pickup"))
        if self.previous_divers < 6 <= divers:
            events.append(CapabilityEvent("goal", step, "full_group_ready"))
        if self.previous_divers >= 6 and divers < self.previous_divers and reward > 0:
            events.append(CapabilityEvent("goal", step, "diver_delivery"))
        if (
            lives is not None
            and self.previous_lives is not None
            and lives < self.previous_lives
        ):
            events.append(
                CapabilityEvent(
                    "failure",
                    step,
                    "life_loss",
                    value=self.previous_lives - lives,
                )
            )
        self.previous_divers = divers
        self.previous_lives = lives
        return events
