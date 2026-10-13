"""Public, serializable contracts for the generic learning substrate."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Mapping, Sequence


@dataclass(frozen=True)
class ObjectObservation:
    category: str
    x: float
    y: float
    width: float
    height: float
    hud: bool = False
    orientation: str | int | None = None
    value: float | int | None = None

    @property
    def center(self) -> tuple[float, float]:
        return self.x + self.width / 2.0, self.y + self.height / 2.0


@dataclass(frozen=True)
class PolicyObservation:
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
class TrackBelief:
    track_id: int
    category: str
    x: float
    y: float
    width: float
    height: float
    vx: float
    vy: float
    age: int
    missed_steps: int
    confidence: float
    identity_confidence: float
    position_variance: float
    velocity_variance: float
    hud: bool = False
    orientation: str | int | None = None
    value: float | int | None = None

    @property
    def center(self) -> tuple[float, float]:
        return self.x + self.width / 2.0, self.y + self.height / 2.0


@dataclass(frozen=True)
class ActionBelief:
    requested_action: str | None
    previous_action: str | None
    executed_fraction_mean: float
    executed_fraction_variance: float
    requested_effect_probability: float
    previous_effect_probability: float
    blocked_probability: float
    requested_execution_probability: float = 0.0
    previous_execution_probability: float = 0.0
    autonomous_probability: float = 0.0
    posterior: Mapping[str, float] = field(default_factory=dict)
    evidence: str = "no_primary_motion"
    confidence: float = 0.0


@dataclass(frozen=True)
class Event:
    kind: str
    name: str
    step: int
    value: float = 1.0
    details: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class BeliefState:
    episode_step: int
    scene_id: str
    tracks: tuple[TrackBelief, ...]
    action: ActionBelief
    reward: float = 0.0
    cumulative_reward: float = 0.0
    task_memory: Mapping[str, float] = field(default_factory=dict)
    active_skill: str | None = None
    steps_since_progress: int = 0
    uncertainty: float = 1.0

    def tracks_for(self, category: str) -> tuple[TrackBelief, ...]:
        return tuple(track for track in self.tracks if track.category == category)

    def primary(self, category: str = "Player") -> TrackBelief | None:
        tracks = self.tracks_for(category)
        visible = [track for track in tracks if track.missed_steps == 0]
        return max(visible or list(tracks), key=lambda item: item.confidence, default=None)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "BeliefState":
        action_value = dict(value["action"])
        # Beliefs written by the first substrate revision did not separate
        # execution from visible effect.  Preserve read compatibility while
        # making the ambiguity explicit for new beliefs.
        action_value.setdefault(
            "requested_execution_probability",
            action_value.get("requested_effect_probability", 0.0),
        )
        action_value.setdefault(
            "previous_execution_probability",
            action_value.get("previous_effect_probability", 0.0),
        )
        action_value.setdefault("autonomous_probability", 0.0)
        action = ActionBelief(**action_value)
        tracks = tuple(TrackBelief(**dict(track)) for track in value["tracks"])
        return cls(
            episode_step=int(value["episode_step"]),
            scene_id=str(value["scene_id"]),
            tracks=tracks,
            action=action,
            reward=float(value.get("reward", 0.0)),
            cumulative_reward=float(value.get("cumulative_reward", 0.0)),
            task_memory=dict(value.get("task_memory", {})),
            active_skill=value.get("active_skill"),
            steps_since_progress=int(value.get("steps_since_progress", 0)),
            uncertainty=float(value.get("uncertainty", 1.0)),
        )


def coerce_object(value: Any) -> ObjectObservation:
    """Copy any public object-shaped value without retaining its implementation."""
    return ObjectObservation(
        category=str(value.category),
        x=float(value.x),
        y=float(value.y),
        width=float(value.width),
        height=float(value.height),
        hud=bool(getattr(value, "hud", False)),
        orientation=getattr(value, "orientation", None),
        value=getattr(value, "value", None),
    )


def coerce_observation(value: Any) -> PolicyObservation:
    return PolicyObservation(
        objects=tuple(coerce_object(item) for item in value.objects),
        episode_step=int(value.episode_step),
    )


def action_name(
    action: int | str | None,
    action_meanings: Sequence[str] | None = None,
) -> str | None:
    if action is None:
        return None
    if isinstance(action, str):
        return action.upper()
    if action_meanings is None:
        raise ValueError("action_meanings are required for integer actions")
    return str(action_meanings[int(action)]).upper()
