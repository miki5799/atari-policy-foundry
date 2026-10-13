"""Diagnostic-only Seaquest calibration against private execution truth.

The generic substrate and evaluated policy still receive only public object
observations and requested actions.  This experiment adapter reads detector
slots and cloned sticky RNG state solely to score tracking and action beliefs.
It deliberately lives outside deployment contracts and never restores a clone.
"""

from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import math
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean
from typing import Any, Mapping

import numpy as np

from experiments.agentic_learning.belief import BeliefStateBuilder
from experiments.agentic_learning.dynamics import motion_action
from experiments.agentic_learning.world_model import LocalWorldModel


PERSISTENT_SLOT_EXCLUSIONS = {
    "CollectedDiver",
    "EnemyMissile",
    "Lives",
    "OxygenBar",
    "OxygenBarDepleted",
    "PlayerMissile",
    "PlayerScore",
}


def _load_policy(path: Path):
    spec = importlib.util.spec_from_file_location("diagnostic_policy", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"could not load policy {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    factory = getattr(module, "make_policy", None)
    if not callable(factory):
        raise TypeError("diagnostic policy must export make_policy()")
    return factory


def _summarize_action(rows: list[Mapping[str, float]]) -> dict[str, float]:
    if not rows:
        return {"count": 0}
    return {
        "count": len(rows),
        "fraction_mae": mean(
            abs(row["actual_fraction"] - row["predicted_fraction"])
            for row in rows
        ),
        "execution_brier": mean(
            (
                float(row["actual_fraction"] >= 0.5)
                - row["requested_execution_probability"]
            )
            ** 2
            for row in rows
        ),
        "mean_execution_probability": mean(
            row["requested_execution_probability"] for row in rows
        ),
        "mean_blocked_probability": mean(
            row["blocked_probability"] for row in rows
        ),
        "mean_autonomous_probability": mean(
            row["autonomous_probability"] for row in rows
        ),
    }


def run_seed(seed: int, max_steps: int, policy_factory) -> dict[str, Any]:
    # These imports are intentionally adapter-local.  The external repository
    # is read-only historical/test infrastructure, not a package dependency.
    from seaquest_experiment.events import ManualGoalEvents
    from seaquest_experiment.infrastructure.environment_backend import (
        ACTION_IDS,
        ACTION_MEANINGS,
    )
    from seaquest_experiment.object_env import SearchEnvironment

    environment = SearchEnvironment(seed=seed)
    try:
        observation = environment.reset()
        builder = BeliefStateBuilder()
        policy = policy_factory()
        policy.reset()
        events = ManualGoalEvents()
        events.reset(observation)
        belief = builder.update(
            observation,
            None,
            action_meanings=environment.action_meanings,
        )
        world_model = LocalWorldModel()
        previous_requested_motion = "NOOP"
        previous_primary = None
        slot_state: dict[
            int,
            tuple[int, str, int, float, float, float, float, bool],
        ] = {}
        action_rows: list[dict[str, float]] = []
        switch_rows: list[dict[str, float]] = []
        blocked_rows: list[dict[str, float]] = []
        stable_continuities = 0
        stable_switches = 0
        short_reacquisitions = 0
        short_reacquisition_successes = 0
        velocity_squared_errors: list[float] = []
        prediction_squared_errors: list[float] = []
        blocked_prediction_squared_errors: list[float] = []
        high_velocity_tracks = 0
        maximum_track_speed = 0.0
        projectile_discontinuity_confidence: list[float] = []
        projectile_stable_confidence: list[float] = []
        projectile_discontinuity_separations = 0
        deliveries = 0
        total_reward = 0.0
        outcome = "guard"

        for step in range(1, max_steps + 1):
            action = policy.act(belief.to_dict())
            previous_belief = belief
            previous_model_primary = belief.primary()
            prediction = world_model.predict(belief, action)
            predicted_primary = next(
                (
                    track
                    for track in prediction.tracks
                    if track.category == builder.primary_category
                    and previous_model_primary is not None
                    and track.track_id == previous_model_primary.track_id
                ),
                None,
            )
            action_id = ACTION_IDS[str(action).upper()]
            private = environment.clone_state().backend_snapshot
            sticky_rng = np.random.default_rng()
            sticky_rng.bit_generator.state = copy.deepcopy(
                private.sticky_rng_state
            )
            prior_realized = private.previous_action
            realized = []
            for _ in range(environment.frameskip):
                if (
                    sticky_rng.random()
                    < environment.repeat_action_probability
                ):
                    realized_action = prior_realized
                else:
                    realized_action = action_id
                realized.append(realized_action)
                prior_realized = realized_action
            requested_motion = motion_action(str(action))
            actual_fraction = mean(
                motion_action(ACTION_MEANINGS[item]) == requested_motion
                for item in realized
            )

            transition = environment.step(action)
            total_reward += float(transition.reward)
            new_events = events.update(
                transition.observation,
                reward=float(transition.reward),
            )
            deliveries += sum(
                event.kind == "goal" and event.name == "diver_delivery"
                for event in new_events
            )
            belief = builder.update(
                transition.observation,
                action,
                reward=float(transition.reward),
                action_meanings=environment.action_meanings,
            )
            world_model.observe(
                previous_belief,
                belief,
                requested_action=action,
            )
            primary = belief.primary()
            current_primary = (
                None if primary is None else (primary.x, primary.y)
            )
            primary_displacement = (
                math.inf
                if previous_primary is None or current_primary is None
                else math.hypot(
                    current_primary[0] - previous_primary[0],
                    current_primary[1] - previous_primary[1],
                )
            )
            if (
                previous_model_primary is not None
                and predicted_primary is not None
                and primary is not None
                and primary.track_id == previous_model_primary.track_id
            ):
                prediction_error = (
                    predicted_primary.x - primary.x
                ) ** 2 + (predicted_primary.y - primary.y) ** 2
                prediction_squared_errors.append(prediction_error)
                if actual_fraction >= 0.5 and primary_displacement < 0.5:
                    blocked_prediction_squared_errors.append(prediction_error)
            row = {
                "actual_fraction": float(actual_fraction),
                "predicted_fraction": belief.action.executed_fraction_mean,
                "requested_execution_probability": (
                    getattr(
                        belief.action,
                        "requested_execution_probability",
                        belief.action.requested_effect_probability,
                    )
                ),
                "blocked_probability": belief.action.blocked_probability,
                "autonomous_probability": getattr(
                    belief.action, "autonomous_probability", 0.0
                ),
            }
            action_rows.append(row)
            if requested_motion != previous_requested_motion:
                switch_rows.append(row)
            if actual_fraction >= 0.5 and primary_displacement < 0.5:
                blocked_rows.append(row)
            previous_requested_motion = requested_motion
            previous_primary = current_primary

            visible_slots = {
                index: item
                for index, item in enumerate(environment._detector_objects)
                if item
            }
            visible_tracks = [
                track for track in belief.tracks if track.missed_steps == 0
            ]
            used_tracks: set[int] = set()
            for slot, item in visible_slots.items():
                category = str(item.category)
                candidates = [
                    track
                    for track in visible_tracks
                    if track.track_id not in used_tracks
                    and track.category == category
                ]
                if not candidates:
                    continue
                track = min(
                    candidates,
                    key=lambda candidate: math.hypot(
                        candidate.x - float(item.x),
                        candidate.y - float(item.y),
                    ),
                )
                if math.hypot(
                    track.x - float(item.x), track.y - float(item.y)
                ) > 0.1:
                    continue
                used_tracks.add(track.track_id)
                speed = math.hypot(track.vx, track.vy)
                maximum_track_speed = max(maximum_track_speed, speed)
                high_velocity_tracks += int(
                    not track.hud and speed > 25.0
                )
                old = slot_state.get(slot)
                next_dx = 0.0
                next_dy = 0.0
                has_motion = False
                if old is not None and old[1] == category:
                    gap = step - old[0]
                    dx = float(item.x) - old[3]
                    dy = float(item.y) - old[4]
                    observed_speed = math.hypot(dx, dy) / gap
                    if gap == 1:
                        next_dx = dx
                        next_dy = dy
                        has_motion = True
                        if (
                            old[7]
                            and category
                            in {"PlayerMissile", "EnemyMissile"}
                        ):
                            acceleration = math.hypot(
                                dx - old[5], dy - old[6]
                            )
                            if acceleration > 12.0:
                                projectile_discontinuity_confidence.append(
                                    track.identity_confidence
                                )
                                projectile_discontinuity_separations += int(
                                    old[2] != track.track_id
                                )
                            elif acceleration < 2.0:
                                projectile_stable_confidence.append(
                                    track.identity_confidence
                                )
                    if (
                        category not in PERSISTENT_SLOT_EXCLUSIONS
                        and gap <= 4
                        and observed_speed <= 10.0
                    ):
                        if gap == 1:
                            stable_continuities += 1
                            stable_switches += int(
                                old[2] != track.track_id
                            )
                            velocity_squared_errors.append(
                                (track.vx - dx) ** 2
                                + (track.vy - dy) ** 2
                            )
                        else:
                            short_reacquisitions += 1
                            short_reacquisition_successes += int(
                                old[2] == track.track_id
                            )
                slot_state[slot] = (
                    step,
                    category,
                    track.track_id,
                    float(item.x),
                    float(item.y),
                    next_dx,
                    next_dy,
                    has_motion,
                )

            if transition.terminated:
                outcome = "terminated"
                break
            if transition.truncated:
                outcome = "truncated"
                break

        return {
            "seed": seed,
            "steps": step,
            "outcome": outcome,
            "return": total_reward,
            "deliveries": deliveries,
            "action": _summarize_action(action_rows),
            "action_switches": _summarize_action(switch_rows),
            "blocked_execution": _summarize_action(blocked_rows),
            "tracking": {
                "tracks_created": builder.tracker._next_track_id - 1,
                "stable_slot_continuities": stable_continuities,
                "stable_slot_switches": stable_switches,
                "short_reacquisitions": short_reacquisitions,
                "short_reacquisition_successes": (
                    short_reacquisition_successes
                ),
                "velocity_rmse": math.sqrt(
                    mean(velocity_squared_errors)
                )
                if velocity_squared_errors
                else None,
                "high_velocity_tracks": high_velocity_tracks,
                "maximum_track_speed": maximum_track_speed,
                "projectile_discontinuities": len(
                    projectile_discontinuity_confidence
                ),
                "projectile_discontinuity_separations": (
                    projectile_discontinuity_separations
                ),
                "projectile_discontinuity_identity_confidence": mean(
                    projectile_discontinuity_confidence
                )
                if projectile_discontinuity_confidence
                else None,
                "projectile_stable_identity_confidence": mean(
                    projectile_stable_confidence
                )
                if projectile_stable_confidence
                else None,
            },
            "world_model": {
                "primary_prediction_rmse": math.sqrt(
                    mean(prediction_squared_errors)
                )
                if prediction_squared_errors
                else None,
                "blocked_primary_prediction_rmse": math.sqrt(
                    mean(blocked_prediction_squared_errors)
                )
                if blocked_prediction_squared_errors
                else None,
            },
        }
    finally:
        environment.close()


def aggregate(episodes: list[Mapping[str, Any]]) -> dict[str, Any]:
    return {
        "episodes": episodes,
        "return_median": float(np.median([item["return"] for item in episodes])),
        "deliveries": sum(item["deliveries"] for item in episodes),
        "action_fraction_mae": mean(
            item["action"]["fraction_mae"] for item in episodes
        ),
        "action_switch_fraction_mae": mean(
            item["action_switches"]["fraction_mae"] for item in episodes
        ),
        "action_execution_brier": mean(
            item["action"]["execution_brier"] for item in episodes
        ),
        "stable_slot_switches": sum(
            item["tracking"]["stable_slot_switches"] for item in episodes
        ),
        "stable_slot_continuities": sum(
            item["tracking"]["stable_slot_continuities"] for item in episodes
        ),
        "short_reacquisitions": sum(
            item["tracking"]["short_reacquisitions"] for item in episodes
        ),
        "short_reacquisition_successes": sum(
            item["tracking"]["short_reacquisition_successes"]
            for item in episodes
        ),
        "high_velocity_tracks": sum(
            item["tracking"]["high_velocity_tracks"] for item in episodes
        ),
        "maximum_track_speed": max(
            item["tracking"]["maximum_track_speed"] for item in episodes
        ),
        "projectile_discontinuities": sum(
            item["tracking"]["projectile_discontinuities"]
            for item in episodes
        ),
        "projectile_discontinuity_separations": sum(
            item["tracking"]["projectile_discontinuity_separations"]
            for item in episodes
        ),
        "projectile_discontinuity_identity_confidence": mean(
            item["tracking"][
                "projectile_discontinuity_identity_confidence"
            ]
            for item in episodes
        ),
        "projectile_stable_identity_confidence": mean(
            item["tracking"]["projectile_stable_identity_confidence"]
            for item in episodes
        ),
        "world_model_primary_prediction_rmse": mean(
            item["world_model"]["primary_prediction_rmse"]
            for item in episodes
        ),
        "world_model_blocked_prediction_rmse": mean(
            item["world_model"]["blocked_primary_prediction_rmse"]
            for item in episodes
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seaquest-root", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--seeds", required=True)
    parser.add_argument("--max-steps", type=int, default=500)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.seaquest_root.resolve()))
    policy_factory = _load_policy(args.policy.resolve())
    result = aggregate(
        [
            run_seed(seed, args.max_steps, policy_factory)
            for seed in (int(value) for value in args.seeds.split(","))
        ]
    )
    payload = json.dumps(result, indent=2) + "\n"
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload)
    print(payload, end="")


if __name__ == "__main__":
    main()
