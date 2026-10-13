"""Uncertainty-aware, category-constrained multi-object tracking."""

from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass
from typing import Iterable

import numpy as np
from scipy.optimize import linear_sum_assignment

from .types import ObjectObservation, TrackBelief


@dataclass
class _Track:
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
    confidence: float = 0.55
    identity_confidence: float = 0.55
    position_variance: float = 16.0
    velocity_variance: float = 16.0
    observed_dx: float = 0.0
    observed_dy: float = 0.0
    hud: bool = False
    rgb: tuple[int, int, int] | None = None
    orientation: str | int | None = None
    value: float | int | None = None

    def public(self) -> TrackBelief:
        return TrackBelief(**self.__dict__)


class MultiObjectTracker:
    """Global assignment tracker with explicit identity and motion confidence."""

    def __init__(
        self,
        *,
        association_radius: float = 30.0,
        velocity_alpha: float = 0.85,
        max_missed_steps: int = 3,
        size_weight: float = 0.2,
        appearance_weight: float = 1.0,
        cyclic_x_period: float | None = None,
    ) -> None:
        if association_radius <= 0:
            raise ValueError("association_radius must be positive")
        if not 0.0 < velocity_alpha <= 1.0:
            raise ValueError("velocity_alpha must be in (0, 1]")
        self.association_radius = association_radius
        self.velocity_alpha = velocity_alpha
        self.max_missed_steps = max_missed_steps
        self.size_weight = size_weight
        self.appearance_weight = appearance_weight
        if cyclic_x_period is not None and cyclic_x_period <= 0:
            raise ValueError("cyclic_x_period must be positive")
        self.cyclic_x_period = cyclic_x_period
        self.reset()

    def reset(self) -> None:
        self._tracks: dict[int, _Track] = {}
        self._next_track_id = 1
        self.last_created = 0
        self.last_expired = 0

    def update(self, objects: Iterable[ObjectObservation]) -> tuple[TrackBelief, ...]:
        observations = list(objects)
        self.last_created = 0
        self.last_expired = 0
        by_category_tracks: dict[str, list[_Track]] = defaultdict(list)
        by_category_objects: dict[str, list[ObjectObservation]] = defaultdict(list)
        for track in self._tracks.values():
            by_category_tracks[track.category].append(track)
        for obj in observations:
            by_category_objects[obj.category].append(obj)

        matched_ids: set[int] = set()
        matched_object_ids: set[int] = set()
        object_identity = {id(obj): obj for obj in observations}
        for category in sorted(set(by_category_tracks) | set(by_category_objects)):
            tracks = sorted(by_category_tracks[category], key=lambda item: item.track_id)
            items = by_category_objects[category]
            if not tracks or not items:
                continue
            cost = np.full((len(tracks), len(items)), 1e6, dtype=float)
            for row, track in enumerate(tracks):
                px, py = self._predict(track)
                gate = self.association_radius + math.hypot(track.vx, track.vy)
                gate += 6.0 * track.missed_steps
                for column, obj in enumerate(items):
                    distance = math.hypot(self._delta_x(obj.x, px), obj.y - py)
                    size_delta = abs(obj.width - track.width) + abs(obj.height - track.height)
                    if distance <= gate:
                        appearance_delta = self._appearance_delta(track, obj)
                        cost[row, column] = (
                            distance
                            + self.size_weight * size_delta
                            + self.appearance_weight * appearance_delta
                        )
            rows, columns = linear_sum_assignment(cost)
            for row, column in zip(rows.tolist(), columns.tolist()):
                if cost[row, column] >= 1e6:
                    continue
                track = tracks[row]
                obj = items[column]
                row_alternatives = np.delete(cost[row], column)
                column_alternatives = np.delete(cost[:, column], row)
                alternatives = np.concatenate((row_alternatives, column_alternatives))
                second = float(np.min(alternatives)) if alternatives.size else 1e6
                margin = max(0.0, second - float(cost[row, column]))
                gate = self.association_radius + math.hypot(track.vx, track.vy)
                distance_score = math.exp(-float(cost[row, column]) / max(1.0, gate))
                ambiguity_score = 1.0 if second >= 1e6 else 1.0 - math.exp(-margin / 8.0)
                identity = distance_score * (0.35 + 0.65 * ambiguity_score)
                self._update_track(track, obj, identity)
                matched_ids.add(track.track_id)
                matched_object_ids.add(id(obj))

        for track_id, track in list(self._tracks.items()):
            if track_id in matched_ids:
                continue
            track.x = self._wrap_x(track.x + track.vx)
            track.y += track.vy
            track.observed_dx = track.vx
            track.observed_dy = track.vy
            track.missed_steps += 1
            track.position_variance = min(10_000.0, track.position_variance * 1.8 + 4.0)
            track.velocity_variance = min(10_000.0, track.velocity_variance * 1.4 + 2.0)
            track.confidence *= 0.55
            track.identity_confidence *= 0.7
            if track.missed_steps > self.max_missed_steps:
                del self._tracks[track_id]
                self.last_expired += 1

        for object_id, obj in object_identity.items():
            if object_id in matched_object_ids:
                continue
            track = _Track(
                track_id=self._next_track_id,
                category=obj.category,
                x=obj.x,
                y=obj.y,
                width=obj.width,
                height=obj.height,
                hud=obj.hud,
                rgb=obj.rgb,
                orientation=obj.orientation,
                value=obj.value,
            )
            self._tracks[track.track_id] = track
            self._next_track_id += 1
            self.last_created += 1

        return tuple(
            track.public()
            for track in sorted(self._tracks.values(), key=lambda item: item.track_id)
        )

    def _update_track(
        self,
        track: _Track,
        obj: ObjectObservation,
        identity_confidence: float,
    ) -> None:
        raw_vx = self._delta_x(obj.x, track.x)
        raw_vy = obj.y - track.y
        residual_x = raw_vx - track.vx
        residual_y = raw_vy - track.vy
        alpha = self.velocity_alpha
        track.vx = alpha * raw_vx + (1.0 - alpha) * track.vx
        track.vy = alpha * raw_vy + (1.0 - alpha) * track.vy
        track.observed_dx = raw_vx
        track.observed_dy = raw_vy
        residual_sq = residual_x * residual_x + residual_y * residual_y
        track.velocity_variance = 0.8 * track.velocity_variance + 0.2 * residual_sq
        track.position_variance = max(0.25, 0.65 * track.position_variance)
        track.x, track.y = obj.x, obj.y
        track.width, track.height = obj.width, obj.height
        track.hud = obj.hud
        track.rgb = obj.rgb
        track.orientation = obj.orientation
        track.value = obj.value
        track.age += 1
        track.missed_steps = 0
        track.confidence = min(1.0, track.confidence + 0.12)
        track.identity_confidence = min(
            1.0,
            0.55 * track.identity_confidence + 0.45 * identity_confidence,
        )

    def displacement(self, value: float, origin: float) -> float:
        """Return a topology-aware x displacement for downstream dynamics."""
        return self._delta_x(value, origin)

    def horizontal_overlap(
        self,
        first_x: float,
        first_width: float,
        second_x: float,
        second_width: float,
    ) -> float:
        """Return interval overlap under the configured horizontal topology."""
        shifts = (0.0,)
        if self.cyclic_x_period is not None:
            shifts = (-self.cyclic_x_period, 0.0, self.cyclic_x_period)
        return max(
            0.0,
            max(
                min(first_x + first_width, second_x + shift + second_width)
                - max(first_x, second_x + shift)
                for shift in shifts
            ),
        )

    def _predict(self, track: _Track) -> tuple[float, float]:
        return self._wrap_x(track.x + track.vx), track.y + track.vy

    def _delta_x(self, value: float, origin: float) -> float:
        delta = value - origin
        if self.cyclic_x_period is None:
            return delta
        period = self.cyclic_x_period
        return (delta + period / 2.0) % period - period / 2.0

    def _wrap_x(self, value: float) -> float:
        if self.cyclic_x_period is None:
            return value
        return value % self.cyclic_x_period

    @staticmethod
    def _appearance_delta(track: _Track, obj: ObjectObservation) -> float:
        penalty = 0.0
        if track.hud != obj.hud:
            penalty += 20.0
        if (
            track.orientation is not None
            and obj.orientation is not None
            and track.orientation != obj.orientation
        ):
            penalty += 2.0
        if track.value is not None and obj.value is not None:
            penalty += min(4.0, abs(float(track.value) - float(obj.value)) / 8.0)
        if track.rgb is not None and obj.rgb is not None:
            colour_distance = math.sqrt(
                sum((left - right) ** 2 for left, right in zip(track.rgb, obj.rgb))
            )
            # Colour is weak evidence: persistent objects may legitimately
            # change state (for example, a collected or activated platform).
            penalty += min(3.0, colour_distance / 128.0)
        return penalty
