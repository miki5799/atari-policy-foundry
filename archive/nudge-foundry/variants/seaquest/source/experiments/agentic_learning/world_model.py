"""Learned local object dynamics and short-horizon trajectory planning."""

from __future__ import annotations

import itertools
import math
from collections import Counter
from dataclasses import dataclass
from typing import Callable, Iterable, Mapping, Sequence

from .dynamics import EffectStats, motion_action
from .types import BeliefState, Event, TrackBelief


@dataclass(frozen=True)
class PredictedTrack:
    track_id: int
    category: str
    x: float
    y: float
    vx: float
    vy: float
    position_variance: float
    confidence: float
    hud: bool = False


@dataclass(frozen=True)
class WorldPrediction:
    horizon: int
    tracks: tuple[PredictedTrack, ...]
    collision_risk: float
    scene_transition_probability: float


@dataclass
class _BetaRisk:
    safe: float = 1.0
    failure: float = 1.0

    @property
    def probability(self) -> float:
        return self.failure / (self.safe + self.failure)


class LocalWorldModel:
    """Empirical action/object motion plus category-relative collision risk."""

    def __init__(
        self,
        *,
        primary_category: str = "Player",
        distance_bin: float = 8.0,
        motion_cell_size: float = 24.0,
    ) -> None:
        self.primary_category = primary_category
        self.distance_bin = distance_bin
        if motion_cell_size <= 0.0:
            raise ValueError("motion_cell_size must be positive")
        self.motion_cell_size = motion_cell_size
        self.motion: dict[tuple[str, str], EffectStats] = {}
        self.context_motion: dict[tuple[str, str, int, int], EffectStats] = {}
        self.risk: dict[tuple[str, int], _BetaRisk] = {}
        self.transitions: Counter[tuple[str, str]] = Counter()
        self.scene_exposures: Counter[str] = Counter()

    def observe(
        self,
        previous: BeliefState,
        current: BeliefState,
        *,
        requested_action: int | str,
        events: Iterable[Event] = (),
    ) -> None:
        action = motion_action(str(requested_action))
        before = {track.track_id: track for track in previous.tracks}
        for track in current.tracks:
            old = before.get(track.track_id)
            if old is None or old.category != track.category:
                continue
            weight = min(old.confidence, track.confidence) * min(
                old.identity_confidence, track.identity_confidence
            )
            dx = track.x - old.x
            dy = track.y - old.y
            if track.category != self.primary_category:
                self.motion.setdefault(
                    (track.category, "AUTONOMOUS"), EffectStats()
                ).update(dx, dy, weight=weight)
                continue

            # Attribute primary motion to the inferred visible source, not to
            # the requested command unconditionally.  In particular, an UP
            # command that executed at a boundary but was blocked must not
            # teach the planner that UP normally has zero displacement.
            requested_weight = weight * current.action.requested_effect_probability
            if requested_weight > 0.0:
                self.motion.setdefault(
                    (track.category, action), EffectStats()
                ).update(dx, dy, weight=requested_weight)
            execution_weight = (
                weight * current.action.requested_execution_probability
            )
            if execution_weight > 0.0:
                context_key = self._motion_context(old, action)
                self.context_motion.setdefault(
                    context_key, EffectStats()
                ).update(dx, dy, weight=execution_weight)
            previous_action = motion_action(current.action.previous_action)
            previous_weight = weight * current.action.previous_effect_probability
            if previous_weight > 0.0:
                self.motion.setdefault(
                    (track.category, previous_action), EffectStats()
                ).update(dx, dy, weight=previous_weight)
            autonomous_weight = weight * current.action.autonomous_probability
            if autonomous_weight > 0.0:
                self.motion.setdefault(
                    (track.category, "AUTONOMOUS"), EffectStats()
                ).update(dx, dy, weight=autonomous_weight)

        failed = any(
            event.kind == "failure" and event.name in {"life_loss", "death", "collision"}
            for event in events
        )
        player = current.primary(self.primary_category)
        if player is not None:
            for track in current.tracks:
                if track.hud or track.track_id == player.track_id or track.missed_steps > 0:
                    continue
                distance = math.hypot(track.x - player.x, track.y - player.y)
                distance_index = int(distance // self.distance_bin)
                cell = self.risk.setdefault((track.category, distance_index), _BetaRisk())
                if failed and distance <= 3.0 * self.distance_bin:
                    cell.failure += 1.0
                else:
                    cell.safe += 1.0
        self.scene_exposures[previous.scene_id] += 1
        if previous.scene_id != current.scene_id:
            self.transitions[(previous.scene_id, current.scene_id)] += 1

    def predict(
        self,
        belief: BeliefState,
        action: int | str,
        *,
        horizon: int = 1,
    ) -> WorldPrediction:
        if horizon < 1:
            raise ValueError("horizon must be positive")
        predictions = tuple(
            PredictedTrack(
                track_id=track.track_id,
                category=track.category,
                x=track.x,
                y=track.y,
                vx=track.vx,
                vy=track.vy,
                position_variance=track.position_variance,
                confidence=track.confidence,
                hud=track.hud,
            )
            for track in belief.tracks
        )
        for _ in range(horizon):
            predictions = self._advance(predictions, action)
        return self._prediction(belief.scene_id, horizon, predictions)

    def rollout(
        self,
        belief: BeliefState,
        actions: Sequence[int | str],
    ) -> tuple[WorldPrediction, ...]:
        """Roll a varying action sequence through successive predicted states."""
        predictions = tuple(
            PredictedTrack(
                track_id=track.track_id,
                category=track.category,
                x=track.x,
                y=track.y,
                vx=track.vx,
                vy=track.vy,
                position_variance=track.position_variance,
                confidence=track.confidence,
                hud=track.hud,
            )
            for track in belief.tracks
        )
        result = []
        for horizon, action in enumerate(actions, start=1):
            predictions = self._advance(predictions, action)
            result.append(self._prediction(belief.scene_id, horizon, predictions))
        return tuple(result)

    def _advance(
        self,
        tracks: Sequence[PredictedTrack],
        action: int | str,
    ) -> tuple[PredictedTrack, ...]:
        action_name = motion_action(str(action))
        predictions = []
        for track in tracks:
            model_action = (
                action_name if track.category == self.primary_category else "AUTONOMOUS"
            )
            stats = self.motion.get((track.category, model_action))
            context_stats = self.context_motion.get(
                self._motion_context(track, model_action)
            )
            # Count is confidence-weighted evidence, not an integer sample
            # count.  A few high-quality transitions can therefore legitimately
            # sum to less than one while still being more informative than the
            # last raw track velocity (especially immediately after a reversal).
            if stats is None or stats.count <= 1e-6:
                mean_x, mean_y = track.vx, track.vy
                variance = max(1.0, track.position_variance * 0.25)
            else:
                mean_x, mean_y = stats.mean_x, stats.mean_y
                variance = stats.variance_x + stats.variance_y
            if context_stats is not None and context_stats.count > 0.25:
                context_confidence = min(1.0, context_stats.count / 4.0)
                mean_x = (
                    context_confidence * context_stats.mean_x
                    + (1.0 - context_confidence) * mean_x
                )
                mean_y = (
                    context_confidence * context_stats.mean_y
                    + (1.0 - context_confidence) * mean_y
                )
                context_variance = (
                    context_stats.variance_x + context_stats.variance_y
                )
                variance = (
                    context_confidence * context_variance
                    + (1.0 - context_confidence) * variance
                )
            predictions.append(
                PredictedTrack(
                    track_id=track.track_id,
                    category=track.category,
                    x=track.x + mean_x,
                    y=track.y + mean_y,
                    vx=mean_x,
                    vy=mean_y,
                    position_variance=track.position_variance + variance,
                    confidence=track.confidence * 0.96,
                    hud=track.hud,
                )
            )
        return tuple(predictions)

    def _motion_context(
        self,
        track: TrackBelief | PredictedTrack,
        action: str,
    ) -> tuple[str, str, int, int]:
        return (
            track.category,
            action,
            int(math.floor(track.x / self.motion_cell_size)),
            int(math.floor(track.y / self.motion_cell_size)),
        )

    def _prediction(
        self,
        scene_id: str,
        horizon: int,
        tracks: tuple[PredictedTrack, ...],
    ) -> WorldPrediction:
        collision_risk = self._collision_risk(tracks)
        transitions = sum(
            count for (source, _), count in self.transitions.items() if source == scene_id
        )
        one_step_probability = transitions / max(1, self.scene_exposures[scene_id])
        scene_probability = 1.0 - (1.0 - min(1.0, one_step_probability)) ** horizon
        return WorldPrediction(
            horizon=horizon,
            tracks=tracks,
            collision_risk=collision_risk,
            scene_transition_probability=min(1.0, scene_probability),
        )

    def _collision_risk(self, tracks: Sequence[PredictedTrack]) -> float:
        players = [track for track in tracks if track.category == self.primary_category]
        if not players:
            return 1.0
        player = max(players, key=lambda track: track.confidence)
        survival = 1.0
        for track in tracks:
            if track.hud or track.track_id == player.track_id:
                continue
            distance = math.hypot(track.x - player.x, track.y - player.y)
            distance_index = int(distance // self.distance_bin)
            candidates = [
                cell.probability
                for (category, index), cell in self.risk.items()
                if category == track.category and abs(index - distance_index) <= 1
            ]
            empirical = max(candidates, default=0.05 * math.exp(-distance / 16.0))
            uncertainty = math.sqrt(
                max(0.0, player.position_variance + track.position_variance)
            )
            proximity = math.exp(-distance / max(4.0, 4.0 + uncertainty))
            risk = min(1.0, max(empirical, proximity * (1.0 - track.confidence * 0.5)))
            survival *= 1.0 - risk
        return 1.0 - survival

    def snapshot(self) -> dict:
        return {
            "motion": {
                f"{category}|{action}": {
                    "count": stats.count,
                    "mean_x": stats.mean_x,
                    "mean_y": stats.mean_y,
                    "variance_x": stats.variance_x,
                    "variance_y": stats.variance_y,
                }
                for (category, action), stats in sorted(self.motion.items())
            },
            "context_motion": {
                f"{category}|{action}|{x_bin}|{y_bin}": {
                    "count": stats.count,
                    "mean_x": stats.mean_x,
                    "mean_y": stats.mean_y,
                    "variance_x": stats.variance_x,
                    "variance_y": stats.variance_y,
                }
                for (
                    category,
                    action,
                    x_bin,
                    y_bin,
                ), stats in sorted(self.context_motion.items())
            },
            "collision_risk": {
                f"{category}|{distance_bin}": cell.probability
                for (category, distance_bin), cell in sorted(self.risk.items())
            },
            "scene_transitions": {
                f"{source}|{target}": count
                for (source, target), count in sorted(self.transitions.items())
            },
        }


class TrajectoryPlanner:
    """Enumerate short public-action sequences against the learned local model."""

    def __init__(
        self,
        world_model: LocalWorldModel,
        *,
        horizon: int = 3,
        risk_weight: float = 100.0,
        change_penalty: float = 0.1,
    ) -> None:
        self.world_model = world_model
        self.horizon = horizon
        self.risk_weight = risk_weight
        self.change_penalty = change_penalty

    def choose(
        self,
        belief: BeliefState,
        actions: Sequence[int | str],
        objective: Callable[[WorldPrediction], float],
    ) -> tuple[int | str, dict[str, float]]:
        if not actions:
            raise ValueError("planner needs at least one action")
        best_sequence = None
        best_value = -math.inf
        evaluated = 0
        for sequence in itertools.product(actions, repeat=self.horizon):
            value = 0.0
            previous = None
            predictions = self.world_model.rollout(belief, sequence)
            for action, prediction in zip(sequence, predictions):
                value += objective(prediction)
                value -= self.risk_weight * prediction.collision_risk
                if previous is not None and action != previous:
                    value -= self.change_penalty
                previous = action
            evaluated += 1
            if value > best_value:
                best_value = value
                best_sequence = sequence
        assert best_sequence is not None
        return best_sequence[0], {
            "value": best_value,
            "evaluated_sequences": float(evaluated),
            "horizon": float(self.horizon),
        }
