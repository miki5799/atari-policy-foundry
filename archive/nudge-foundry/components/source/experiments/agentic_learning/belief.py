"""Belief-state construction from public object observations and intent."""

from __future__ import annotations

import hashlib
import math
from collections import Counter
from typing import Callable, Iterable, Sequence

from .dynamics import StickyActionEstimator
from .tracking import MultiObjectTracker
from .types import BeliefState, Event, action_name, coerce_observation


class BeliefStateBuilder:
    """Combine tracking, sticky-action inference, scene state, and task memory."""

    def __init__(
        self,
        *,
        primary_category: str = "Player",
        frameskip: int = 4,
        repeat_action_probability: float = 0.25,
        tracker: MultiObjectTracker | None = None,
        action_estimator: StickyActionEstimator | None = None,
        scene_encoder: Callable[[tuple], str] | None = None,
        scene_confirmation_steps: int = 3,
    ) -> None:
        self.primary_category = primary_category
        self.tracker = tracker or MultiObjectTracker()
        self.action_estimator = action_estimator or StickyActionEstimator(
            frameskip=frameskip,
            repeat_action_probability=repeat_action_probability,
        )
        if scene_confirmation_steps < 1:
            raise ValueError("scene_confirmation_steps must be positive")
        self.scene_encoder = scene_encoder
        self.scene_confirmation_steps = scene_confirmation_steps
        self.reset()

    def reset(self) -> None:
        self.tracker.reset()
        self.action_estimator.reset()
        self._previous_primary: tuple[float, float] | None = None
        self._previous_requested: str | None = None
        self._cumulative_reward = 0.0
        self._task_memory: Counter[str] = Counter()
        self._steps_since_progress = 0
        self._stable_scene: str | None = None
        self._scene_candidate: str | None = None
        self._scene_candidate_age = 0

    def update(
        self,
        observation: object,
        requested_action: int | str | None,
        *,
        reward: float = 0.0,
        events: Iterable[Event] = (),
        active_skill: str | None = None,
        action_meanings: Sequence[str] | None = None,
    ) -> BeliefState:
        public = coerce_observation(observation)
        requested = action_name(requested_action, action_meanings)
        tracks = self.tracker.update(public.objects)
        primary = self._select_primary(tracks)
        current_primary = None if primary is None else (primary.x, primary.y)
        if self._previous_primary is None or current_primary is None:
            dx = dy = None
        else:
            dx = current_primary[0] - self._previous_primary[0]
            dy = current_primary[1] - self._previous_primary[1]
        motion_confidence = 0.0 if primary is None else (
            primary.confidence * primary.identity_confidence
        )
        action_belief = self.action_estimator.infer(
            dx=dx,
            dy=dy,
            requested_action=requested,
            previous_action=self._previous_requested,
            motion_confidence=motion_confidence,
        )
        event_list = list(events)
        made_progress = reward != 0.0 or any(event.kind == "goal" for event in event_list)
        self._steps_since_progress = 0 if made_progress else self._steps_since_progress + 1
        self._cumulative_reward += float(reward)
        for event in event_list:
            self._task_memory[f"{event.kind}:{event.name}"] += float(event.value)
        scene_id = self._scene_id(tracks)
        uncertainty_terms = [1.0 - track.confidence for track in tracks if not track.hud]
        uncertainty_terms.extend(
            1.0 - track.identity_confidence for track in tracks if not track.hud
        )
        uncertainty_terms.append(1.0 - action_belief.confidence)
        uncertainty = sum(uncertainty_terms) / max(1, len(uncertainty_terms))
        belief = BeliefState(
            episode_step=public.episode_step,
            scene_id=scene_id,
            tracks=tracks,
            action=action_belief,
            reward=float(reward),
            cumulative_reward=self._cumulative_reward,
            task_memory=dict(self._task_memory),
            active_skill=active_skill,
            steps_since_progress=self._steps_since_progress,
            uncertainty=max(0.0, min(1.0, uncertainty)),
        )
        self._previous_primary = current_primary
        if requested is not None:
            self._previous_requested = requested
        return belief

    def _select_primary(self, tracks):
        candidates = [
            track
            for track in tracks
            if track.category == self.primary_category and track.missed_steps == 0
        ]
        return max(
            candidates,
            key=lambda item: item.confidence * item.identity_confidence,
            default=None,
        )

    def _scene_id(self, tracks) -> str:
        """Return a hysteretic location signature from persistent static anchors.

        Dynamic object counts are deliberately excluded: treating a newly
        spawned enemy as a new room makes a location graph unusable.  A game
        adapter can inject a stronger public scene encoder when available.
        """
        track_tuple = tuple(tracks)
        if self.scene_encoder is not None:
            candidate = str(self.scene_encoder(track_tuple))
            return self._confirm_scene(candidate)

        anchors = []
        for track in tracks:
            if (
                track.hud
                or track.category == self.primary_category
                or track.missed_steps > 0
                or track.age < 3
                or math.hypot(track.vx, track.vy) > 0.75
            ):
                continue
            coarse_w = max(1, round(track.width / 8.0))
            coarse_h = max(1, round(track.height / 8.0))
            anchors.append(
                (
                    track.category,
                    round(track.x / 24.0),
                    round(track.y / 24.0),
                    coarse_w,
                    coarse_h,
                )
            )
        payload = repr(sorted(anchors) or [("open",)]).encode("utf-8")
        return self._confirm_scene(hashlib.sha1(payload).hexdigest()[:12])

    def _confirm_scene(self, candidate: str) -> str:
        if self._stable_scene is None:
            self._stable_scene = candidate
            self._scene_candidate = candidate
            self._scene_candidate_age = 0
            return candidate
        if candidate == self._stable_scene:
            self._scene_candidate = candidate
            self._scene_candidate_age = 0
            return self._stable_scene
        if candidate != self._scene_candidate:
            self._scene_candidate = candidate
            self._scene_candidate_age = 1
        else:
            self._scene_candidate_age += 1
        if self._scene_candidate_age >= self.scene_confirmation_steps:
            self._stable_scene = candidate
            self._scene_candidate_age = 0
        return self._stable_scene
