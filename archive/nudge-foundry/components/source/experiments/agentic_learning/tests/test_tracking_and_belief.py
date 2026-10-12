from __future__ import annotations

import math

from experiments.agentic_learning.belief import BeliefStateBuilder
from experiments.agentic_learning.dynamics import ActionEffectModel, StickyActionEstimator
from experiments.agentic_learning.tracking import MultiObjectTracker
from experiments.agentic_learning.types import ObjectObservation, PolicyObservation


def obj(category: str, x: float, y: float = 50.0) -> ObjectObservation:
    return ObjectObservation(category, x, y, 8, 8)


def test_global_assignment_preserves_crossing_identities() -> None:
    tracker = MultiObjectTracker(association_radius=20)
    first = tracker.update((obj("Enemy", 10), obj("Enemy", 30)))
    left_id = min(first, key=lambda track: track.x).track_id
    right_id = max(first, key=lambda track: track.x).track_id
    tracker.update((obj("Enemy", 16), obj("Enemy", 24)))
    crossed = tracker.update((obj("Enemy", 22), obj("Enemy", 18)))
    by_id = {track.track_id: track for track in crossed}
    assert by_id[left_id].x == 22
    assert by_id[right_id].x == 18
    assert by_id[left_id].vx > 0
    assert by_id[right_id].vx < 0


def test_occluded_track_survives_with_falling_confidence() -> None:
    tracker = MultiObjectTracker(max_missed_steps=2)
    visible = tracker.update((obj("Player", 10),))[0]
    hidden = tracker.update(())
    assert hidden[0].track_id == visible.track_id
    assert hidden[0].missed_steps == 1
    assert hidden[0].confidence < visible.confidence
    recovered = tracker.update((obj("Player", 12),))[0]
    assert recovered.track_id == visible.track_id
    assert recovered.missed_steps == 0


def test_sticky_posterior_prefers_previous_action_when_motion_reverses_intent() -> None:
    model = ActionEffectModel()
    for _ in range(20):
        model.update("LEFT", -4, 0, weight=1)
        model.update("RIGHT", 4, 0, weight=1)
    estimator = StickyActionEstimator(dynamics=model)
    belief = estimator.infer(
        dx=-4,
        dy=0,
        requested_action="RIGHT",
        previous_action="LEFT",
        motion_confidence=1.0,
    )
    assert belief.previous_effect_probability > belief.requested_effect_probability
    assert belief.executed_fraction_mean < 0.5
    assert belief.confidence > 0


def test_belief_accumulates_motion_task_memory_and_stable_scene() -> None:
    builder = BeliefStateBuilder()
    first = PolicyObservation((obj("Player", 10), obj("Enemy", 100)), 0)
    b0 = builder.update(first, None)
    second = PolicyObservation((obj("Player", 14), obj("Enemy", 96)), 1)
    b1 = builder.update(second, "RIGHT", reward=5)
    assert b1.primary().vx > 0
    assert b1.cumulative_reward == 5
    assert b1.steps_since_progress == 0
    assert b0.scene_id == b1.scene_id
    assert math.isfinite(b1.uncertainty)


def test_scene_identity_ignores_dynamic_spawns_but_accepts_persistent_anchors() -> None:
    builder = BeliefStateBuilder(scene_confirmation_steps=3)
    initial = builder.update(PolicyObservation((obj("Player", 10),), 0), None)
    for step in range(1, 4):
        belief = builder.update(
            PolicyObservation(
                (obj("Player", 10 + step), obj("Enemy", 80 - 5 * step)),
                step,
            ),
            "RIGHT",
        )
        assert belief.scene_id == initial.scene_id

    for step in range(4, 10):
        belief = builder.update(
            PolicyObservation(
                (obj("Player", 10 + step), obj("Wall", 120)),
                step,
            ),
            "RIGHT",
        )
    assert belief.scene_id != initial.scene_id
