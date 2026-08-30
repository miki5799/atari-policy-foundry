"""Public contracts shared by artifacts, probes, and measurement.

These describe capabilities, not a controller design.  Nothing here presumes a
policy class, a planner, or a learning algorithm.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Mapping, Protocol, Sequence


@dataclass(frozen=True)
class ObjectObservation:
    """One RAM-grounded object.  Coordinates are exact screen pixels."""

    category: str
    x: float
    y: float
    width: float
    height: float
    hud: bool
    orientation: str | int | None = None
    value: float | int | None = None

    @property
    def box(self) -> tuple[float, float, float, float]:
        """Inclusive (left, top, right, bottom)."""
        return self.x, self.y, self.x + self.width, self.y + self.height

    def overlaps(self, other: ObjectObservation, pad: float = 0.0) -> bool:
        ax0, ay0, ax1, ay1 = self.box
        bx0, by0, bx1, by1 = other.box
        return (
            ax0 - pad <= bx1
            and bx0 <= ax1 + pad
            and ay0 - pad <= by1
            and by0 <= ay1 + pad
        )


@dataclass(frozen=True)
class PolicyObservation:
    """The complete environment-owned input available to a deployed policy."""

    objects: tuple[ObjectObservation, ...]
    episode_step: int

    def of(self, category: str) -> tuple[ObjectObservation, ...]:
        return tuple(o for o in self.objects if o.category == category)

    def first(self, category: str) -> ObjectObservation | None:
        for o in self.objects:
            if o.category == category:
                return o
        return None


@dataclass(frozen=True)
class StepTransition:
    observation: PolicyObservation
    reward: float
    terminated: bool
    truncated: bool

    @property
    def done(self) -> bool:
        return self.terminated or self.truncated


@dataclass(frozen=True)
class Telemetry:
    """Privileged per-step signals for measurement and forensics only.

    This never reaches a policy.  ``lives`` comes from the emulator rather than
    from a HUD object because HUD life counters routinely stop being drawn at
    zero, which silently undercounts deaths.
    """

    lives: int
    episode_step: int
    frame_number: int


@dataclass(frozen=True)
class RegimeLabel:
    """Required provenance for every aggregate result."""

    game: str
    clone_mode: str
    seed_role: str
    seeds: tuple[int, ...]
    frameskip: int
    repeat_action_probability: float
    grounding: str
    artifact_eligible: bool = False
    notes: str = ""

    def __post_init__(self) -> None:
        if self.clone_mode not in {"none", "diagnostic"}:
            raise ValueError(f"invalid clone_mode: {self.clone_mode}")
        if self.seed_role not in {"probe", "search", "held_out"}:
            raise ValueError(f"invalid seed_role: {self.seed_role}")
        if not self.seeds:
            raise ValueError("a regime label must list at least one seed")
        if self.artifact_eligible and self.clone_mode != "none":
            raise ValueError("only clone-free results may be artifact eligible")

    @property
    def n(self) -> int:
        return len(self.seeds)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self) | {"n": self.n}


class ArtifactPolicy(Protocol):
    """The deployable surface.  Objects and own memory; nothing else."""

    def reset(self) -> None: ...

    def act(self, observation: PolicyObservation) -> int | str: ...


class ExplainingPolicy(ArtifactPolicy, Protocol):
    """Optional.  Lets forensics attribute failures to the policy's own modes.

    ``explain`` is called after ``act`` and must not change behaviour.  Return
    whatever is decision-relevant: the chosen mode, the current target, the
    predicted-safe action set.  Forensics groups deaths by these keys, which is
    usually how a failure class becomes visible.
    """

    def explain(self) -> Mapping[str, Any]: ...
