"""Executable noisy-control pilot for the complete grounding loop.

This is a mechanics test, not an Atari result.  It deliberately contains sticky
actions, delayed targets, missed opportunities, and interacting mixed holes.
Replace only ``episode`` and ``build_sketch`` to attach a real environment.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

import numpy as np

from .evaluation import EvaluationRunner
from .evidence import build_evidence_packet
from .objective import RobustObjective
from .records import EpisodeEvent, EpisodeResult, Outcome, SeedPanels, SeedRole
from .registry import ExperimentRegistry
from .search import FidelityStage, Grounder
from .sketch import BoolHole, IntHole, RealHole, Sketch


@dataclass
class TrackingPolicy:
    gain: float
    deadband: float
    prediction_horizon: float
    commitment: int
    cautious: bool
    _remaining: int = 0
    _action: float = 0.0

    def act(self, player: float, target: float, velocity: float) -> float:
        if self._remaining > 0:
            self._remaining -= 1
            return self._action
        error = target + self.prediction_horizon * velocity - player
        if abs(error) <= self.deadband:
            action = 0.0
        else:
            limit = 0.55 if self.cautious else 1.0
            action = float(np.clip(self.gain * error, -limit, limit))
        self._action = action
        self._remaining = self.commitment - 1
        return action


def build_policy(values: Mapping[str, Any]) -> TrackingPolicy:
    return TrackingPolicy(
        gain=values["gain"],
        deadband=values["deadband"],
        prediction_horizon=values["prediction_horizon"],
        commitment=values["commitment"],
        cautious=values["cautious"],
    )


def build_sketch() -> Sketch[TrackingPolicy]:
    return Sketch(
        name="sticky_interception",
        revision="1",
        description="Track a moving target under sticky actions.",
        holes={
            "gain": RealHole(
                0.1, 1.5, 0.2, description="Correction magnitude per unit error."
            ),
            "deadband": RealHole(
                0.0, 3.0, 2.5, description="Error tolerated before correction."
            ),
            "prediction_horizon": RealHole(
                0.0, 3.0, 0.0, description="Target-velocity lookahead."
            ),
            "commitment": IntHole(
                1, 4, 4, description="Calls before reconsidering the command."
            ),
            "cautious": BoolHole(
                True, description="Restrict action magnitude to reduce overshoot."
            ),
        },
        build=build_policy,
    )


def episode(
    policy: TrackingPolicy, seed: int, max_steps: int | None
) -> EpisodeResult:
    rng = np.random.default_rng(seed)
    natural_horizon = 100
    horizon = min(max_steps or natural_horizon, natural_horizon)
    player = float(rng.uniform(-2.0, 2.0))
    target = float(rng.uniform(-3.0, 3.0))
    velocity = float(rng.choice((-0.65, -0.45, 0.45, 0.65)))
    previous_action = 0.0
    total = 0.0
    visited = set()
    events = []

    for step in range(horizon):
        if step and step % 17 == 0:
            velocity = float(rng.choice((-0.75, -0.5, 0.5, 0.75)))
        target += velocity
        if target > 8.0 or target < -8.0:
            target = float(np.clip(target, -8.0, 8.0))
            velocity *= -1.0

        requested = policy.act(player, target, velocity)
        applied = previous_action if rng.random() < 0.25 else requested
        previous_action = applied
        player += applied
        error = abs(target - player)
        visited.add(int(np.clip((player + 10.0) // 2.0, 0, 9)))
        total += 1.5 - 0.35 * error
        if step % 10 == 9:
            if error < 1.0:
                total += 8.0
            else:
                events.append(
                    EpisodeEvent(
                        "missed_intercept",
                        step,
                        failure=True,
                        value=error,
                        details={"target": target, "player": player},
                    )
                )
        if error > 6.0:
            total -= 4.0
            events.append(
                EpisodeEvent(
                    "tracking_loss",
                    step,
                    failure=True,
                    value=error,
                )
            )

    outcome = Outcome.TERMINATED if horizon == natural_horizon else Outcome.GUARD
    return EpisodeResult(
        seed=seed,
        episode_return=total,
        steps=horizon,
        outcome=outcome,
        metrics={"coverage": len(visited) / 10.0},
        events=tuple(events),
    )


def run_demo(
    output: Path, *, candidate_budget: int = 24, search_seed: int = 7
) -> dict[str, Any]:
    output.mkdir(parents=True, exist_ok=True)
    sketch = build_sketch()
    objective = RobustObjective(
        tail_quantile=0.25,
        tail_weight=0.45,
        catastrophe_floor=80.0,
        catastrophe_penalty=25.0,
    )
    with ExperimentRegistry(output / "runs.sqlite3") as registry:
        evaluator = EvaluationRunner(
            registry,
            evaluator_id="sticky-interception-v1",
            episode_function=episode,
            target_dynamics={"sticky_action_probability": 0.25, "horizon": 100},
            seed_panels=SeedPanels(
                search=(10, 11, 12, 13, 14, 15),
                diagnostic=(0, 1, 2),
                validation=(20, 21, 22, 23),
                regression=(30, 31),
            ),
        )
        search = Grounder(evaluator, objective=objective).run(
            sketch,
            stages=(
                FidelityStage(
                    "diagnostic-40",
                    seeds=(0, 1, 2),
                    max_steps=40,
                    keep_fraction=0.35,
                    seed_role=SeedRole.DIAGNOSTIC,
                ),
                FidelityStage(
                    "target-100",
                    seeds=(10, 11, 12, 13, 14, 15),
                    max_steps=None,
                ),
            ),
            candidate_budget=candidate_budget,
            seed=search_seed,
        )
        packet = build_evidence_packet(search, catastrophe_floor=80.0)
        json_path, markdown_path = packet.write(output)
        return {
            "baseline_search_utility": search.baseline.evaluations[0].summary.utility,
            "best_search_utility": max(
                candidate.evaluations[0].summary.utility for candidate in search.candidates
            ),
            "best_final_utility": search.best.latest.summary.utility,
            "best_configuration": search.best.configuration,
            "candidate_count": len(search.candidates),
            "finalist_count": len(search.finalists),
            "registry": registry.table_counts(),
            "evidence_json": str(json_path),
            "evidence_markdown": str(markdown_path),
        }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("out/agentic_policy_lab/demo"))
    parser.add_argument("--candidates", type=int, default=24)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()
    print(
        json.dumps(
            run_demo(args.output, candidate_budget=args.candidates, search_seed=args.seed),
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
