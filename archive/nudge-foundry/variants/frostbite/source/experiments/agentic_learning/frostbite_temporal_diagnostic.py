"""Evaluate generic temporal beliefs against Frostbite diagnostic truth.

This module is deliberately experiment-only.  Stable OCAtari detector slots,
the sticky RNG, and realized actions are used solely as labels for measuring the
public-observation tracker and action posterior; they never enter the policy or
the belief builder.
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable

import numpy as np
from scipy.optimize import linear_sum_assignment

from .belief import BeliefStateBuilder
from .dynamics import EffectStats
from .tracking import MultiObjectTracker
from .types import ObjectObservation, PolicyObservation
from .world_model import LocalWorldModel


def _cyclic_delta(value: float, origin: float, period: float | None) -> float:
    delta = value - origin
    if period is None:
        return delta
    return (delta + period / 2.0) % period - period / 2.0


def _public_objects(detector_objects: Iterable[Any]) -> tuple[ObjectObservation, ...]:
    result = []
    for item in detector_objects:
        if not item:
            continue
        orientation = getattr(item, "orientation", None)
        if hasattr(orientation, "name"):
            orientation = orientation.name
        rgb = getattr(item, "rgb", None)
        fields = ObjectObservation.__dataclass_fields__
        values = {
            "category": str(item.category),
            "x": float(item.x),
            "y": float(item.y),
            "width": float(item.w),
            "height": float(item.h),
            "hud": bool(item.hud),
            "orientation": orientation,
            "value": getattr(item, "value", None),
        }
        if "rgb" in fields:
            values["rgb"] = None if rgb is None else tuple(int(value) for value in rgb)
        result.append(ObjectObservation(**values))
    return tuple(result)


def _visible_slots(detector_objects: Iterable[Any]) -> dict[int, ObjectObservation]:
    return {
        slot: _public_objects((item,))[0]
        for slot, item in enumerate(detector_objects)
        if item
    }


def _assign_tracks_to_slots(
    tracks: Iterable[Any],
    slots: dict[int, ObjectObservation],
    *,
    x_period: float | None,
) -> dict[int, int]:
    result: dict[int, int] = {}
    by_category_tracks: dict[str, list[Any]] = defaultdict(list)
    by_category_slots: dict[str, list[tuple[int, ObjectObservation]]] = defaultdict(list)
    for track in tracks:
        if track.missed_steps == 0:
            by_category_tracks[track.category].append(track)
    for slot, obj in slots.items():
        by_category_slots[obj.category].append((slot, obj))
    for category in by_category_tracks.keys() & by_category_slots.keys():
        category_tracks = by_category_tracks[category]
        category_slots = by_category_slots[category]
        cost = np.zeros((len(category_tracks), len(category_slots)), dtype=float)
        for row, track in enumerate(category_tracks):
            for column, (_, obj) in enumerate(category_slots):
                dx = _cyclic_delta(obj.x, track.x, x_period)
                cost[row, column] = math.hypot(dx, obj.y - track.y)
        rows, columns = linear_sum_assignment(cost)
        for row, column in zip(rows.tolist(), columns.tolist()):
            if cost[row, column] <= 1e-6:
                result[category_tracks[row].track_id] = category_slots[column][0]
    return result


def _realized_actions(environment: Any, requested: str) -> tuple[list[int], float]:
    """Replay the next private RNG draws without mutating the environment."""
    requested_id = environment.action_id(requested)
    previous = int(environment._previous_action)
    rng = np.random.default_rng()
    rng.bit_generator.state = copy.deepcopy(environment._sticky_rng.bit_generator.state)
    realized = []
    for _ in range(environment.frameskip):
        if rng.random() < environment.repeat_action_probability:
            action = previous
        else:
            action = requested_id
        realized.append(action)
        previous = action
    fraction = sum(action == requested_id for action in realized) / len(realized)
    return realized, fraction


class _VerticalDoorPolicy:
    """Historical clone-free controller, used only to visit real states."""

    def __init__(self) -> None:
        self.vertical = "DOWN"

    def act(self, belief: Any) -> str:
        visible = [track for track in belief.tracks if track.missed_steps == 0]
        player = next((track for track in visible if track.category == "Player"), None)
        door = next((track for track in visible if track.category == "Door"), None)
        if player is not None:
            if player.y >= 150.0:
                self.vertical = "UP"
            elif player.y <= 65.0:
                self.vertical = "DOWN"
        if player is not None and door is not None and player.y <= 65.0:
            if player.x < door.x - 3.0:
                return "RIGHT"
            return "UP"
        return self.vertical


class _NoopPolicy:
    def act(self, belief: Any) -> str:
        return "NOOP"


def run_diagnostic(
    *,
    frostbite_root: Path,
    seeds: tuple[int, ...],
    x_period: float | None,
    max_steps: int,
    policy_name: str = "vertical_door",
) -> dict[str, Any]:
    sys.path.insert(0, str(frostbite_root))
    from frostbite_experiment.infrastructure.environment_backend import FrostbiteEnv
    from ocatari.ram.extract_ram_info import detect_objects_ram, init_objects

    totals: dict[str, float] = defaultdict(float)
    regimes: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    episode_rows = []
    for seed in seeds:
        tracker_options = {} if x_period is None else {"cyclic_x_period": x_period}
        tracker = MultiObjectTracker(**tracker_options)
        builder = BeliefStateBuilder(tracker=tracker)
        policy = _NoopPolicy() if policy_name == "noop" else _VerticalDoorPolicy()
        world_model = LocalWorldModel()
        category_motion: dict[str, EffectStats] = {}
        previous_slots: dict[int, ObjectObservation] = {}
        track_slots: dict[int, tuple[int, int]] = {}
        slot_tracks: dict[int, tuple[int, int]] = {}
        identity_switches = 0
        fragmentations = 0
        switch_examples = []
        switches_by_step: Counter[int] = Counter()
        action_examples = []
        velocity_error = 0.0
        velocity_terms = 0
        detector_objects = init_objects("Frostbite", hud=True)
        with FrostbiteEnv(seed=seed) as environment:
            private = environment.reset()
            detect_objects_ram(detector_objects, private.ram, "Frostbite", True)
            public = PolicyObservation(_public_objects(detector_objects), 0)
            belief = builder.update(public, None)
            episode_return = 0.0
            for step in range(max_steps):
                slots = _visible_slots(detector_objects)
                assignment = _assign_tracks_to_slots(
                    belief.tracks, slots, x_period=x_period
                )
                for track_id, slot in assignment.items():
                    previous_track_slot = track_slots.get(track_id)
                    if (
                        previous_track_slot is not None
                        and step - previous_track_slot[1] <= tracker.max_missed_steps + 1
                        and previous_track_slot[0] != slot
                    ):
                        identity_switches += 1
                        switches_by_step[step] += 1
                        if len(switch_examples) < 12:
                            switch_examples.append(
                                {
                                    "step": step,
                                    "track_id": track_id,
                                    "category": slots[slot].category,
                                    "from_slot": previous_track_slot[0],
                                    "to_slot": slot,
                                    "x": slots[slot].x,
                                    "y": slots[slot].y,
                                }
                            )
                    track_slots[track_id] = (slot, step)
                    previous_slot_track = slot_tracks.get(slot)
                    if (
                        previous_slot_track is not None
                        and step - previous_slot_track[1] <= tracker.max_missed_steps + 1
                        and previous_slot_track[0] != track_id
                    ):
                        fragmentations += 1
                    slot_tracks[slot] = (track_id, step)
                    previous = previous_slots.get(slot)
                    track = next(item for item in belief.tracks if item.track_id == track_id)
                    if previous is not None:
                        truth_dx = _cyclic_delta(slots[slot].x, previous.x, x_period)
                        truth_dy = slots[slot].y - previous.y
                        velocity_error += math.hypot(track.vx - truth_dx, track.vy - truth_dy)
                        velocity_terms += 1
                previous_slots = slots

                action = policy.act(belief)
                world_prediction = world_model.predict(belief, action)
                prior_realized = environment.action_meanings[environment._previous_action]
                _, executed_fraction = _realized_actions(environment, action)
                transition = environment.step(action)
                episode_return += transition.reward
                detect_objects_ram(
                    detector_objects, transition.observation.ram, "Frostbite", True
                )
                public = PolicyObservation(
                    _public_objects(detector_objects), transition.observation.episode_step
                )
                previous_belief = belief
                belief = builder.update(public, action, reward=transition.reward)

                previous_by_id = {
                    track.track_id: track
                    for track in previous_belief.tracks
                    if track.missed_steps == 0
                }
                current_by_id = {
                    track.track_id: track
                    for track in belief.tracks
                    if track.missed_steps == 0
                }
                predicted_by_id = {
                    track.track_id: track for track in world_prediction.tracks
                }
                for track_id in previous_by_id.keys() & current_by_id.keys():
                    old = previous_by_id[track_id]
                    current = current_by_id[track_id]
                    if old.hud or old.category == "Player":
                        continue
                    predicted = predicted_by_id[track_id]
                    predicted_dx = _cyclic_delta(predicted.x, old.x, x_period)
                    predicted_dy = predicted.y - old.y
                    aggregate = category_motion.get(old.category)
                    if aggregate is None or aggregate.count <= 1e-6:
                        legacy_dx, legacy_dy = old.vx, old.vy
                    else:
                        legacy_dx, legacy_dy = aggregate.mean_x, aggregate.mean_y
                    if step >= 10:
                        totals["world_model_terms"] += 1
                        totals["regime_world_error"] += math.hypot(
                            predicted_dx - current.observed_dx,
                            predicted_dy - current.observed_dy,
                        )
                        totals["category_mean_world_error"] += math.hypot(
                            legacy_dx - current.observed_dx,
                            legacy_dy - current.observed_dy,
                        )
                    category_motion.setdefault(old.category, EffectStats()).update(
                        current.observed_dx,
                        current.observed_dy,
                        weight=min(old.confidence, current.confidence),
                    )
                world_model.observe(
                    previous_belief,
                    belief,
                    requested_action=action,
                )

                if action != prior_realized:
                    target = float(executed_fraction >= 0.5)
                    probability = belief.action.requested_execution_probability
                    absolute_error = abs(
                        belief.action.executed_fraction_mean - executed_fraction
                    )
                    brier = (probability - target) ** 2
                    player = belief.primary()
                    regime = "player_missing"
                    if player is not None:
                        supported = any(
                            item.category != "Player"
                            and not item.hud
                            and abs((player.y + player.height) - item.y) <= 5.0
                            and min(player.x + player.width, item.x + item.width)
                            > max(player.x, item.x)
                            for item in belief.tracks
                            if item.missed_steps == 0
                        )
                        regime = "supported" if supported else "unsupported"
                    for bucket in (totals, regimes[regime]):
                        bucket["action_terms"] += 1
                        bucket["fraction_absolute_error"] += absolute_error
                        bucket["execution_brier"] += brier
                        bucket["posterior_confidence"] += belief.action.confidence
                    if len(action_examples) < 24:
                        action_examples.append(
                            {
                                "step": step + 1,
                                "regime": regime,
                                "requested": action,
                                "prior_realized": prior_realized,
                                "actual_fraction": executed_fraction,
                                "posterior_fraction": belief.action.executed_fraction_mean,
                                "requested_execution_probability": probability,
                                "blocked_probability": belief.action.blocked_probability,
                                "observed_dx": belief.action.observed_dx,
                                "observed_dy": belief.action.observed_dy,
                                "transport_dx": belief.action.transport_dx,
                                "transport_dy": belief.action.transport_dy,
                            }
                        )
                totals["created"] += tracker.last_created
                totals["expired"] += tracker.last_expired
                if transition.done:
                    break
            episode_rows.append(
                {
                    "seed": seed,
                    "steps": step + 1,
                    "return": episode_return,
                    "identity_switches": identity_switches,
                    "continuous_fragmentations": fragmentations,
                    "identity_switch_examples": switch_examples,
                    "action_switch_examples": action_examples,
                    "bulk_discontinuity_switches": sum(
                        count for count in switches_by_step.values() if count >= 3
                    ),
                    "isolated_identity_switches": sum(
                        count for count in switches_by_step.values() if count < 3
                    ),
                }
            )
            totals["identity_switches"] += identity_switches
            totals["bulk_discontinuity_switches"] += episode_rows[-1][
                "bulk_discontinuity_switches"
            ]
            totals["isolated_identity_switches"] += episode_rows[-1][
                "isolated_identity_switches"
            ]
            totals["continuous_fragmentations"] += fragmentations
            totals["velocity_error"] += velocity_error
            totals["velocity_terms"] += velocity_terms

    def summarize(values: dict[str, float]) -> dict[str, float]:
        action_terms = max(1.0, values.get("action_terms", 0.0))
        velocity_terms_count = max(1.0, values.get("velocity_terms", 0.0))
        world_terms = max(1.0, values.get("world_model_terms", 0.0))
        return {
            "action_terms": int(values.get("action_terms", 0.0)),
            "executed_fraction_mae": values.get("fraction_absolute_error", 0.0)
            / action_terms,
            "requested_execution_brier": values.get("execution_brier", 0.0)
            / action_terms,
            "posterior_confidence_mean": values.get("posterior_confidence", 0.0)
            / action_terms,
            "velocity_mae": values.get("velocity_error", 0.0)
            / velocity_terms_count,
            "category_mean_world_mae": values.get(
                "category_mean_world_error", 0.0
            )
            / world_terms,
            "regime_world_mae": values.get("regime_world_error", 0.0)
            / world_terms,
            "world_model_terms": int(values.get("world_model_terms", 0.0)),
            "created_tracks": int(values.get("created", 0.0)),
            "expired_tracks": int(values.get("expired", 0.0)),
            "identity_switches": int(values.get("identity_switches", 0.0)),
            "bulk_discontinuity_switches": int(
                values.get("bulk_discontinuity_switches", 0.0)
            ),
            "isolated_identity_switches": int(
                values.get("isolated_identity_switches", 0.0)
            ),
            "continuous_fragmentations": int(
                values.get("continuous_fragmentations", 0.0)
            ),
        }

    return {
        "configuration": {
            "seeds": list(seeds),
            "x_period": x_period,
            "max_steps": max_steps,
            "policy": policy_name,
            "private_truth_policy_input": False,
            "sticky_actions": True,
        },
        "aggregate": summarize(totals),
        "action_regimes": {name: summarize(values) for name, values in regimes.items()},
        "episodes": episode_rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--frostbite-root", type=Path, required=True)
    parser.add_argument("--seeds", default="0")
    parser.add_argument("--x-period", type=float)
    parser.add_argument("--max-steps", type=int, default=900)
    parser.add_argument("--policy", choices=("vertical_door", "noop"), default="vertical_door")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run_diagnostic(
        frostbite_root=args.frostbite_root,
        seeds=tuple(int(seed) for seed in args.seeds.split(",")),
        x_period=args.x_period,
        max_steps=args.max_steps,
        policy_name=args.policy,
    )
    payload = json.dumps(result, indent=2) + "\n"
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload)
    print(payload, end="")


if __name__ == "__main__":
    main()
