"""A minimal, game-agnostic temporal layer over object observations.

It estimates tracks and physical action effects. It never receives the actual
sticky action selected inside the environment wrapper.
"""

from __future__ import annotations

import copy
import math
from dataclasses import asdict, dataclass
from typing import Any, Iterable, Mapping

from .contracts import ObjectObservation, PolicyObservation


ACTION_VECTORS: dict[str, tuple[float, float]] = {
    "NOOP": (0.0, 0.0),
    "FIRE": (0.0, 0.0),
    "UP": (0.0, -1.0),
    "RIGHT": (1.0, 0.0),
    "LEFT": (-1.0, 0.0),
    "DOWN": (0.0, 1.0),
    "UPRIGHT": (1.0, -1.0),
    "UPLEFT": (-1.0, -1.0),
    "DOWNRIGHT": (1.0, 1.0),
    "DOWNLEFT": (-1.0, 1.0),
}


def motion_name(action: str) -> str:
    return action.upper().replace("FIRE", "") or "NOOP"


@dataclass
class ObjectTrack:
    track_id: int
    category: str
    x: float
    y: float
    width: float
    height: float
    vx: float = 0.0
    vy: float = 0.0
    age: int = 1
    missed_steps: int = 0
    confidence: float = 0.6
    hud: bool = False
    orientation: str | int | None = None
    value: float | int | None = None

    @property
    def center(self) -> tuple[float, float]:
        return self.x + self.width / 2.0, self.y + self.height / 2.0


class TemporalStateBuilder:
    """Greedy category-aware tracking plus an observed action-effect belief."""

    def __init__(
        self,
        *,
        primary_category: str = "Player",
        association_radius: float = 32.0,
        velocity_alpha: float = 0.65,
        max_missed_steps: int = 2,
    ) -> None:
        self.primary_category = primary_category
        self.association_radius = association_radius
        self.velocity_alpha = velocity_alpha
        self.max_missed_steps = max_missed_steps
        self._tracks: dict[int, ObjectTrack] = {}
        self._next_track_id = 1
        self._previous_requested_action = "NOOP"
        self._last_effect_belief: dict[str, float] = {"ambiguous": 1.0}

    def reset(self) -> None:
        self._tracks.clear()
        self._next_track_id = 1
        self._previous_requested_action = "NOOP"
        self._last_effect_belief = {"ambiguous": 1.0}

    def clone(self) -> TemporalStateBuilder:
        return copy.deepcopy(self)

    def update(
        self,
        observation: PolicyObservation,
        requested_action: int | str | None,
        *,
        action_meanings: tuple[str, ...] | None = None,
    ) -> dict[str, Any]:
        previous_player = self._primary_track()
        previous_player_xy = (
            None if previous_player is None else (previous_player.x, previous_player.y)
        )
        self._associate(observation.objects)
        current_player = self._primary_track()

        requested_name = self._action_name(requested_action, action_meanings)
        previous_requested_name = self._previous_requested_action
        if previous_player_xy is not None and current_player is not None:
            dx = current_player.x - previous_player_xy[0]
            dy = current_player.y - previous_player_xy[1]
            self._last_effect_belief = self._effect_posterior(
                dx,
                dy,
                requested_name,
                previous_requested_name,
            )
        else:
            self._last_effect_belief = {"ambiguous": 1.0}
        if requested_name is not None:
            self._previous_requested_action = requested_name

        return {
            "episode_step": observation.episode_step,
            "tracks": [asdict(track) for track in sorted(
                self._tracks.values(), key=lambda item: item.track_id
            )],
            "requested_action": requested_name,
            "previous_requested_action": previous_requested_name,
            "action_effect_belief": dict(self._last_effect_belief),
        }

    def _associate(self, objects: Iterable[ObjectObservation]) -> None:
        observations = list(objects)
        unmatched_tracks = set(self._tracks)
        unmatched_objects = set(range(len(observations)))
        candidates: list[tuple[float, int, int]] = []
        for track_id, track in self._tracks.items():
            predicted_x = track.x + track.vx
            predicted_y = track.y + track.vy
            for object_index, obj in enumerate(observations):
                if obj.category != track.category:
                    continue
                distance = math.hypot(obj.x - predicted_x, obj.y - predicted_y)
                if distance <= self.association_radius:
                    candidates.append((distance, track_id, object_index))

        for _, track_id, object_index in sorted(candidates):
            if track_id not in unmatched_tracks or object_index not in unmatched_objects:
                continue
            track = self._tracks[track_id]
            obj = observations[object_index]
            raw_vx = obj.x - track.x
            raw_vy = obj.y - track.y
            track.vx = self.velocity_alpha * raw_vx + (1.0 - self.velocity_alpha) * track.vx
            track.vy = self.velocity_alpha * raw_vy + (1.0 - self.velocity_alpha) * track.vy
            track.x, track.y = obj.x, obj.y
            track.width, track.height = obj.width, obj.height
            track.age += 1
            track.missed_steps = 0
            track.confidence = min(1.0, track.confidence + 0.15)
            track.hud = obj.hud
            track.orientation = obj.orientation
            track.value = obj.value
            unmatched_tracks.remove(track_id)
            unmatched_objects.remove(object_index)

        for track_id in unmatched_tracks:
            track = self._tracks[track_id]
            track.x += track.vx
            track.y += track.vy
            track.missed_steps += 1
            track.confidence *= 0.55

        self._tracks = {
            track_id: track
            for track_id, track in self._tracks.items()
            if track.missed_steps <= self.max_missed_steps
        }
        for object_index in sorted(unmatched_objects):
            obj = observations[object_index]
            track_id = self._next_track_id
            self._next_track_id += 1
            self._tracks[track_id] = ObjectTrack(
                track_id=track_id,
                category=obj.category,
                x=obj.x,
                y=obj.y,
                width=obj.width,
                height=obj.height,
                hud=obj.hud,
                orientation=obj.orientation,
                value=obj.value,
            )

    def _primary_track(self) -> ObjectTrack | None:
        candidates = [
            track for track in self._tracks.values()
            if track.category == self.primary_category and track.missed_steps == 0
        ]
        return min(candidates, key=lambda track: track.track_id, default=None)

    @staticmethod
    def _action_name(
        requested_action: int | str | None,
        action_meanings: tuple[str, ...] | None,
    ) -> str | None:
        if requested_action is None:
            return None
        if isinstance(requested_action, str):
            return requested_action.upper()
        if action_meanings is None:
            raise ValueError("action_meanings are required for integer actions")
        return action_meanings[int(requested_action)]

    @staticmethod
    def _effect_posterior(
        dx: float,
        dy: float,
        requested_action: str | None,
        previous_action: str,
    ) -> dict[str, float]:
        magnitude = math.hypot(dx, dy)
        if magnitude < 0.5:
            return {
                "requested_effect": 0.1,
                "previous_effect": 0.1,
                "blocked_or_ambiguous": 0.8,
            }

        observed = (dx / magnitude, dy / magnitude)

        def alignment(action: str | None) -> float:
            if action is None:
                return 0.0
            vector = ACTION_VECTORS.get(motion_name(action), (0.0, 0.0))
            vector_magnitude = math.hypot(*vector)
            if vector_magnitude == 0:
                return 0.0
            cosine = (
                observed[0] * vector[0] + observed[1] * vector[1]
            ) / vector_magnitude
            return math.exp(3.0 * cosine)

        scores = {
            "requested_effect": 0.65 * alignment(requested_action),
            "previous_effect": 0.25 * alignment(previous_action),
            "blocked_or_ambiguous": 0.1,
        }
        total = sum(scores.values())
        return {name: value / total for name, value in scores.items()}
