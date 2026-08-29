"""Small public contracts shared by artifacts, teachers, and evaluators.

The types deliberately describe capabilities rather than a controller design.
Policies may be programs, learned models, planners, hybrids, or something else.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Mapping, Protocol, Sequence


@dataclass(frozen=True)
class ObjectObservation:
    """One RAM-grounded OCAtari object with no raw RAM attached."""

    category: str
    x: float
    y: float
    width: float
    height: float
    hud: bool
    orientation: str | int | None = None
    value: float | int | None = None

    @property
    def center(self) -> tuple[float, float]:
        return self.x + self.width / 2.0, self.y + self.height / 2.0


@dataclass(frozen=True)
class PolicyObservation:
    """The complete environment-owned input available to a deployed policy."""

    objects: tuple[ObjectObservation, ...]
    episode_step: int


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
class RegimeLabel:
    """Required provenance label for every aggregate result."""

    clone_mode: str
    seed_role: str
    seeds: tuple[int, ...]
    frameskip: int = 4
    repeat_action_probability: float = 0.25
    grounding: str = "ocatari_ram_objects"
    artifact_eligible: bool = False
    notes: str = ""

    def __post_init__(self) -> None:
        if self.clone_mode not in {"none", "diagnostic", "online_teacher"}:
            raise ValueError(f"invalid clone_mode: {self.clone_mode}")
        if self.seed_role not in {"diagnostic", "search", "held_out"}:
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


@dataclass(frozen=True)
class CapabilityEvent:
    """Sparse policy-visible goal, failure, or diagnostic event."""

    kind: str
    step: int
    name: str
    value: float = 1.0
    details: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TeacherLabel:
    """A counterfactual teacher answer without prescribing how it was found."""

    action: int
    action_values: Mapping[int, float] = field(default_factory=dict)
    margin: float | None = None
    diagnostics: Mapping[str, Any] = field(default_factory=dict)


class ArtifactPolicy(Protocol):
    """Minimal clone-free deployment policy."""

    def reset(self) -> None: ...

    def act(
        self,
        observation: PolicyObservation,
        reward: float,
        terminated: bool,
        truncated: bool,
    ) -> int | str: ...


class BeliefPolicy(Protocol):
    """Optional policy interface for agents that use the supplied temporal layer."""

    def reset(self) -> None: ...

    def act(self, belief: Mapping[str, Any]) -> int | str: ...


class CloneTeacher(Protocol):
    """Search-only teacher; its labels may train or diagnose an artifact."""

    def label(self, belief: Mapping[str, Any], environment: Any) -> TeacherLabel: ...


def objects_by_category(
    objects: Sequence[ObjectObservation],
) -> dict[str, tuple[ObjectObservation, ...]]:
    grouped: dict[str, list[ObjectObservation]] = {}
    for obj in objects:
        grouped.setdefault(obj.category, []).append(obj)
    return {category: tuple(values) for category, values in grouped.items()}
