"""Automatic online detection and offline clustering of learning failures."""

from __future__ import annotations

import hashlib
import json
import math
from collections import deque
from dataclasses import asdict, dataclass, field
from typing import Any, Iterable, Mapping

import numpy as np

from .dynamics import MOTION_VECTORS, motion_action
from .types import BeliefState, Event


@dataclass(frozen=True)
class FailureMinerConfig:
    stall_window: int = 48
    stall_path_length: float = 10.0
    action_mismatch_window: int = 8
    action_mismatch_probability: float = 0.25
    identity_confidence_threshold: float = 0.3
    churn_window: int = 12
    churn_fraction: float = 0.5


@dataclass(frozen=True)
class FailureEvidence:
    episode_id: str
    step: int
    kind: str
    signature: str
    scene_id: str
    policy_revision: str
    x: float | None = None
    y: float | None = None
    action_confidence: float = 0.0
    uncertainty: float = 1.0
    steps_since_progress: int = 0
    active_skill: str | None = None
    nearby_categories: tuple[str, ...] = ()
    details: Mapping[str, Any] = field(default_factory=dict)
    cluster_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class FailureMiner:
    """Detect deaths, stalls, action failures, and perception instability."""

    def __init__(self, config: FailureMinerConfig | None = None) -> None:
        self.config = config or FailureMinerConfig()
        self.reset()

    def reset(self) -> None:
        size = max(self.config.stall_window, self.config.churn_window)
        self._history: deque[BeliefState] = deque(maxlen=size)
        self._mismatch: deque[float] = deque(maxlen=self.config.action_mismatch_window)
        self._emitted: set[tuple[str, int, str]] = set()
        self._active_conditions: set[str] = set()

    def observe(
        self,
        *,
        episode_id: str,
        belief: BeliefState,
        events: Iterable[Event],
        policy_revision: str,
        done: bool = False,
        outcome: str | None = None,
    ) -> list[FailureEvidence]:
        self._history.append(belief)
        requested_motion = motion_action(belief.action.requested_action)
        if MOTION_VECTORS.get(requested_motion, (0.0, 0.0)) == (0.0, 0.0):
            self._mismatch.append(0.0)
        else:
            self._mismatch.append(
                min(
                    1.0,
                    belief.action.blocked_probability
                    + belief.action.previous_effect_probability,
                )
            )
        failures: list[FailureEvidence] = []
        event_list = list(events)
        for event in event_list:
            if event.kind == "failure":
                kind = "death" if event.name in {"life_loss", "death"} else event.name
                failures.append(self._make(episode_id, belief, policy_revision, kind, event.details))
            elif event.kind == "missed_opportunity":
                failures.append(
                    self._make(
                        episode_id,
                        belief,
                        policy_revision,
                        "missed_opportunity",
                        {"name": event.name, **dict(event.details)},
                    )
                )

        if self._rising("stall", self._is_stall()):
            failures.append(
                self._make(
                    episode_id,
                    belief,
                    policy_revision,
                    "stall",
                    {"window": self.config.stall_window},
                )
            )
        if self._rising("action_effect_mismatch", self._is_action_mismatch()):
            failures.append(
                self._make(
                    episode_id,
                    belief,
                    policy_revision,
                    "action_effect_mismatch",
                    {"window": self.config.action_mismatch_window},
                )
            )
        if self._rising("perception_identity", self._is_perception_failure(belief)):
            failures.append(
                self._make(
                    episode_id,
                    belief,
                    policy_revision,
                    "perception_identity",
                    {
                        "tracker_created": len(
                            [track for track in belief.tracks if track.age == 1]
                        )
                    },
                )
            )
        if done and outcome in {"terminated", "game_over"} and not any(
            item.kind == "death" for item in failures
        ):
            failures.append(
                self._make(episode_id, belief, policy_revision, "terminal_failure", {})
            )

        unique = []
        for failure in failures:
            key = (failure.kind, failure.step, failure.signature)
            if key in self._emitted:
                continue
            self._emitted.add(key)
            unique.append(failure)
        return unique

    def _rising(self, kind: str, active: bool) -> bool:
        if not active:
            self._active_conditions.discard(kind)
            return False
        if kind in self._active_conditions:
            return False
        self._active_conditions.add(kind)
        return True

    def _is_stall(self) -> bool:
        window = self.config.stall_window
        if len(self._history) < window:
            return False
        rows = list(self._history)[-window:]
        if rows[-1].steps_since_progress < window:
            return False
        positions = []
        for belief in rows:
            primary = belief.primary()
            if primary is not None:
                positions.append((primary.x, primary.y))
        if len(positions) < window * 0.75:
            return False
        path_length = sum(
            math.hypot(b[0] - a[0], b[1] - a[1])
            for a, b in zip(positions, positions[1:])
        )
        return path_length <= self.config.stall_path_length

    def _is_action_mismatch(self) -> bool:
        return (
            len(self._mismatch) == self.config.action_mismatch_window
            and sum(self._mismatch) / len(self._mismatch)
            >= 1.0 - self.config.action_mismatch_probability
        )

    def _is_perception_failure(self, belief: BeliefState) -> bool:
        visible = [track for track in belief.tracks if not track.hud and track.missed_steps == 0]
        if visible and min(track.identity_confidence for track in visible) < (
            self.config.identity_confidence_threshold
        ):
            return True
        if len(self._history) < self.config.churn_window:
            return False
        recent = list(self._history)[-self.config.churn_window:]
        created = sum(sum(track.age == 1 for track in row.tracks) for row in recent)
        typical = max(1, round(sum(len(row.tracks) for row in recent) / len(recent)))
        return created / (typical * self.config.churn_window) >= self.config.churn_fraction

    @staticmethod
    def _make(
        episode_id: str,
        belief: BeliefState,
        policy_revision: str,
        kind: str,
        details: Mapping[str, Any],
    ) -> FailureEvidence:
        primary = belief.primary()
        x = None if primary is None else primary.x
        y = None if primary is None else primary.y
        nearby = []
        if primary is not None:
            nearby = sorted({
                track.category
                for track in belief.tracks
                if not track.hud
                and track.track_id != primary.track_id
                and math.hypot(track.x - primary.x, track.y - primary.y) <= 32.0
            })
        signature_payload = {
            "kind": kind,
            "scene": belief.scene_id,
            "skill": belief.active_skill,
            "nearby": nearby,
            "x_bin": None if x is None else round(x / 16.0),
            "y_bin": None if y is None else round(y / 16.0),
        }
        digest = hashlib.sha1(_stable_json(signature_payload).encode()).hexdigest()[:10]
        return FailureEvidence(
            episode_id=episode_id,
            step=belief.episode_step,
            kind=kind,
            signature=f"{kind}:{digest}",
            scene_id=belief.scene_id,
            policy_revision=policy_revision,
            x=x,
            y=y,
            action_confidence=belief.action.confidence,
            uncertainty=belief.uncertainty,
            steps_since_progress=belief.steps_since_progress,
            active_skill=belief.active_skill,
            nearby_categories=tuple(nearby),
            details=dict(details),
        )


def cluster_failures(
    failures: Iterable[FailureEvidence],
    *,
    eps: float = 1.1,
    min_samples: int = 1,
) -> list[FailureEvidence]:
    """Cluster within semantic regimes, then attach stable cluster identifiers."""
    rows = list(failures)
    grouped: dict[tuple[str, str, str | None], list[int]] = {}
    for index, row in enumerate(rows):
        grouped.setdefault((row.kind, row.scene_id, row.active_skill), []).append(index)
    result = list(rows)
    for semantic_key, indices in grouped.items():
        matrix = np.array([
            [
                0.0 if rows[index].x is None else rows[index].x,
                0.0 if rows[index].y is None else rows[index].y,
                rows[index].action_confidence,
                rows[index].uncertainty,
                min(500, rows[index].steps_since_progress),
            ]
            for index in indices
        ], dtype=float)
        # Fixed physical scales preserve the meaning of a one-pixel difference;
        # fitting a scaler to a tiny failure group would exaggerate any nonzero
        # delta and split near-identical counterexamples.
        scaled = matrix / np.array([24.0, 24.0, 0.35, 0.35, 80.0])
        labels = _dbscan_labels(scaled, eps=eps, min_samples=min_samples)
        for index, label in zip(indices, labels):
            semantic = ":".join(str(value) for value in semantic_key)
            cluster_id = hashlib.sha1(f"{semantic}:{label}".encode()).hexdigest()[:12]
            result[index] = FailureEvidence(**(asdict(rows[index]) | {"cluster_id": cluster_id}))
    return result


def _stable_json(value: Mapping[str, Any]) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def _dbscan_labels(matrix: np.ndarray, *, eps: float, min_samples: int) -> list[int]:
    """Small dependency-free DBSCAN for failure evidence vectors."""
    count = len(matrix)
    if count == 0:
        return []
    distances = np.linalg.norm(matrix[:, None, :] - matrix[None, :, :], axis=2)
    neighbours = [np.flatnonzero(distances[index] <= eps).tolist() for index in range(count)]
    labels = [-99] * count
    cluster = 0
    for index in range(count):
        if labels[index] != -99:
            continue
        if len(neighbours[index]) < min_samples:
            labels[index] = -1
            continue
        labels[index] = cluster
        queue = list(neighbours[index])
        queued = set(queue)
        while queue:
            member = queue.pop(0)
            if labels[member] == -1:
                labels[member] = cluster
            if labels[member] != -99:
                continue
            labels[member] = cluster
            if len(neighbours[member]) >= min_samples:
                for neighbour in neighbours[member]:
                    if neighbour not in queued:
                        queue.append(neighbour)
                        queued.add(neighbour)
        cluster += 1
    return labels
