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
        self._previous_primary_track = None
        self._previous_tracks = {}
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
        if (
            self._previous_primary is None
            or self._previous_primary_track is None
            or primary is None
            or primary.track_id != self._previous_primary_track.track_id
        ):
            dx = dy = None
        else:
            dx = self.tracker.displacement(
                current_primary[0], self._previous_primary[0]
            )
            dy = current_primary[1] - self._previous_primary[1]
        transport_dx, transport_dy, motion_regime, transport_confidence = (
            self._transport_motion(primary, tracks)
        )
        motion_confidence = 0.0 if primary is None else (
            primary.confidence * primary.identity_confidence
        )
        action_belief = self.action_estimator.infer(
            dx=None if dx is None else dx - transport_dx,
            dy=None if dy is None else dy - transport_dy,
            requested_action=requested,
            previous_action=self._previous_requested,
            motion_confidence=motion_confidence * transport_confidence,
            observed_dx=dx,
            observed_dy=dy,
            transport_dx=transport_dx,
            transport_dy=transport_dy,
            motion_regime=motion_regime,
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
        self._previous_primary_track = primary
        self._previous_tracks = {track.track_id: track for track in tracks}
        if requested is not None:
            self._previous_requested = requested
        return belief

    def _transport_motion(self, primary, tracks):
        """Estimate motion inherited from a supporting object.

        Contact is inferred relationally from bounding boxes, with no category
        list.  This separates controllable displacement from moving-platform
        transport while leaving unsupported motion untouched.
        """
        previous_primary = self._previous_primary_track
        if primary is None or previous_primary is None:
            return 0.0, 0.0, "unobserved", 1.0
        if primary.track_id != previous_primary.track_id:
            return 0.0, 0.0, "reacquired", 1.0
        candidates = []
        for track in tracks:
            if track.track_id == primary.track_id or track.hud or track.missed_steps:
                continue
            previous = self._previous_tracks.get(track.track_id)
            if previous is None or previous.missed_steps:
                continue
            vertical_gap = abs(previous.y - (previous_primary.y + previous_primary.height))
            horizontal_overlap = self.tracker.horizontal_overlap(
                previous_primary.x,
                previous_primary.width,
                previous.x,
                previous.width,
            )
            if vertical_gap > 6.0 or horizontal_overlap <= 0.0:
                continue
            dx = self.tracker.displacement(track.x, previous.x)
            dy = track.y - previous.y
            confidence = min(
                previous.confidence,
                track.confidence,
                previous.identity_confidence,
                track.identity_confidence,
            )
            candidates.append((vertical_gap, -horizontal_overlap, dx, dy, confidence))
        if not candidates:
            return 0.0, 0.0, "unsupported", 1.0
        _, _, dx, dy, confidence = min(candidates)
        return dx, dy, "supported", max(0.2, confidence)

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
