"""Test temporal threat grounding on the visual Beam Rider controller."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, Mapping, Sequence

import numpy as np

from .evaluation import EvaluationRunner
from .evidence import build_evidence_packet
from .objective import RobustObjective
from .records import EpisodeEvent, EpisodeResult, Outcome, SeedPanels, SeedRole
from .registry import ExperimentRegistry
from .search import FidelityStage, Grounder
from .sketch import BoolHole, IntHole, RealHole, Sketch


DEFAULT_WORKSPACE = Path(
    "/Users/mikaelhailu/dev/atari_discovery_suite_new_envs/beam_rider"
)


def _load_module(name: str, path: Path) -> ModuleType:
    specification = importlib.util.spec_from_file_location(name, path)
    if specification is None or specification.loader is None:
        raise ImportError(f"cannot load module from {path}")
    module = importlib.util.module_from_spec(specification)
    sys.modules[name] = module
    try:
        specification.loader.exec_module(module)
    except Exception:
        sys.modules.pop(name, None)
        raise
    return module


def _source_digest(paths: Sequence[Path]) -> str:
    digest = hashlib.sha256()
    for path in paths:
        digest.update(path.name.encode("utf-8"))
        digest.update(path.read_bytes())
    return digest.hexdigest()[:12]


class BeamRiderAdapter:
    """Bind a source controller to an RGB-only temporal policy sketch."""

    def __init__(self, workspace: Path) -> None:
        self.workspace = workspace.resolve()
        policy_path = self.workspace / "policy.py"
        environment_path = self.workspace / "environment.py"
        if not policy_path.is_file() or not environment_path.is_file():
            raise FileNotFoundError(
                f"Beam Rider workspace lacks policy.py or environment.py: {workspace}"
            )
        self.source_digest = _source_digest((policy_path, environment_path))
        self.policy_module = _load_module(
            f"beam_rider_policy_{self.source_digest}", policy_path
        )
        self.environment_module = _load_module(
            f"beam_rider_environment_{self.source_digest}", environment_path
        )
        self.policy_type = self._make_policy_type()

    def _make_policy_type(self) -> type[Any]:
        source_type = self.policy_module.BeamRiderPolicy

        class TemporalBeamRiderPolicy(source_type):
            """Add a minimal velocity belief without replacing current-frame safety."""

            def __init__(
                self,
                *,
                prediction_horizon: int,
                track_distance: int,
                minimum_descent: int,
                prediction_weight: float,
                rejuvenator_min_y: int,
                catch_rejuvenators: bool,
            ) -> None:
                self.prediction_horizon = prediction_horizon
                self.track_distance = track_distance
                self.minimum_descent = minimum_descent
                self.prediction_weight = prediction_weight
                self.rejuvenator_min_y = rejuvenator_min_y
                self.temporal_matches = 0
                self.temporal_predictions = 0
                self.rejuvenator_visible_steps = 0
                super().__init__(
                    avoid_y=90,
                    move_every=4,
                    targeting=True,
                    catch_rejuvenators=catch_rejuvenators,
                    emergency_torpedoes=True,
                    emergency_threshold=400.0,
                    danger_radius=13.0,
                )

            def reset(self) -> None:
                super().reset()
                self._previous_components: tuple[Any, ...] = ()
                self._current_components: tuple[Any, ...] = ()
                self.temporal_matches = 0
                self.temporal_predictions = 0
                self.rejuvenator_visible_steps = 0

            def _components(self, pixels: np.ndarray) -> list[Any]:
                components = super()._components(pixels)
                self._previous_components = self._current_components
                self._current_components = tuple(components)
                return components

            def _rejuvenator(self, components: list[Any]) -> Any | None:
                rejuvenator = super()._rejuvenator(components)
                if rejuvenator is None:
                    return None
                self.rejuvenator_visible_steps += 1
                if rejuvenator.y1 < self.rejuvenator_min_y:
                    return None
                return rejuvenator

            def _match_previous(self, component: Any) -> Any | None:
                best = None
                best_distance = float("inf")
                for previous in self._previous_components:
                    if previous.color != component.color:
                        continue
                    distance = abs(previous.x - component.x) + abs(
                        previous.y1 - component.y1
                    )
                    if distance <= self.track_distance and distance < best_distance:
                        best = previous
                        best_distance = distance
                return best

            def _lane_danger(
                self, pixels: np.ndarray, components: list[Any] | None = None
            ) -> np.ndarray:
                components = (
                    list(self._current_components)
                    if components is None
                    else components
                )
                danger = super()._lane_danger(pixels, components)
                if self.prediction_horizon == 0 or not self._previous_components:
                    return danger

                for component in components:
                    if component.size > 300:
                        continue
                    previous = self._match_previous(component)
                    if previous is None:
                        continue
                    self.temporal_matches += 1
                    delta_y = component.y1 - previous.y1
                    if delta_y < self.minimum_descent:
                        continue
                    delta_x = component.x - previous.x
                    projected_x = component.x + self.prediction_horizon * delta_x
                    projected_y = component.y1 + self.prediction_horizon * delta_y
                    if projected_y < self.avoid_y:
                        continue
                    self.temporal_predictions += 1
                    proximity = max(1.0, projected_y - self.avoid_y + 1.0)
                    swept_left = min(component.x, projected_x)
                    swept_right = max(component.x, projected_x)
                    for lane_index, lane_x in enumerate(self.policy_lanes):
                        horizontal = max(
                            swept_left - float(lane_x),
                            float(lane_x) - swept_right,
                            0.0,
                        )
                        if horizontal <= self.danger_radius:
                            danger[lane_index] += self.prediction_weight * (
                                proximity * proximity + component.size
                            )
                return danger

            @property
            def policy_lanes(self) -> np.ndarray:
                return self._policy_lanes

        TemporalBeamRiderPolicy._policy_lanes = self.policy_module.LANES
        TemporalBeamRiderPolicy.__name__ = "TemporalBeamRiderPolicy"
        return TemporalBeamRiderPolicy

    def sketch(self) -> Sketch[Any]:
        def build(values: Mapping[str, Any]) -> Any:
            return self.policy_type(**values)

        return Sketch(
            name="beam_rider_temporal_threat_and_rejuvenator",
            revision=f"source-{self.source_digest}",
            description=(
                "Visual Beam Rider controller with a bounded velocity projection and "
                "an explicit rejuvenator commitment threshold."
            ),
            holes={
                "prediction_horizon": IntHole(
                    0,
                    6,
                    0,
                    description=(
                        "Policy decisions projected ahead; zero exactly recovers the "
                        "single-frame incumbent."
                    ),
                ),
                "track_distance": IntHole(
                    8,
                    28,
                    16,
                    description="Maximum RGB-component displacement for temporal matching.",
                ),
                "minimum_descent": IntHole(
                    0,
                    6,
                    1,
                    description="Minimum downward displacement before extrapolation.",
                ),
                "prediction_weight": RealHole(
                    0.25,
                    2.0,
                    1.0,
                    description="Strength of projected danger relative to visible danger.",
                ),
                "rejuvenator_min_y": IntHole(
                    70,
                    135,
                    70,
                    description="Do not commit laterally until a rejuvenator reaches this y.",
                ),
                "catch_rejuvenators": BoolHole(
                    True,
                    description="Enable the incumbent's conservative rejuvenator option.",
                ),
            },
            build=build,
        )

    def episode(
        self, policy: Any, seed: int, max_steps: int | None
    ) -> EpisodeResult:
        limit = max_steps or int(self.environment_module.TARGET_MAX_POLICY_STEPS)
        events: list[EpisodeEvent] = []
        total_reward = 0.0
        deaths = 0
        reward_events = 0
        sector_transitions = 0
        previous_sector = policy.sector
        was_exploding = False
        outcome = Outcome.GUARD
        steps = 0

        with self.environment_module.BeamRiderEnv(seed=seed) as environment:
            observation = environment.reset()
            reward = 0.0
            terminated = False
            truncated = False
            for steps in range(1, limit + 1):
                action = policy.act(
                    observation.pixels, reward, terminated, truncated
                )
                if policy.sector != previous_sector:
                    sector_transitions += 1
                    events.append(
                        EpisodeEvent(
                            "sector_transition",
                            steps,
                            value=float(policy.sector),
                        )
                    )
                    previous_sector = policy.sector
                transition = environment.step(action)
                observation = transition.observation
                reward = float(transition.reward)
                terminated = bool(transition.terminated)
                truncated = bool(transition.truncated)
                total_reward += reward
                if reward > 0.0:
                    reward_events += 1
                red_pixels = int(
                    np.all(
                        observation.pixels[155:200] == (200, 72, 72), axis=2
                    ).sum()
                )
                exploding = red_pixels > 20
                if exploding and not was_exploding:
                    deaths += 1
                    events.append(
                        EpisodeEvent(
                            "ship_death",
                            steps,
                            failure=True,
                            details={"sector": policy.sector},
                        )
                    )
                was_exploding = exploding
                if terminated:
                    outcome = Outcome.TERMINATED
                    break
                if truncated:
                    outcome = Outcome.TRUNCATED
                    break

        if outcome is Outcome.TERMINATED:
            events.append(
                EpisodeEvent(
                    "episode_terminated",
                    steps,
                    failure=True,
                    details={"sector": policy.sector, "deaths": deaths},
                )
            )
        elif outcome is Outcome.GUARD:
            events.append(EpisodeEvent("diagnostic_guard", steps))

        return EpisodeResult(
            seed=seed,
            episode_return=total_reward,
            steps=steps,
            outcome=outcome,
            metrics={
                "coverage": min(float(policy.sector) / 15.0, 1.0),
                "sector_reached": float(policy.sector),
                "sector_transitions": float(sector_transitions),
                "deaths": float(deaths),
                "reward_events": float(reward_events),
                "rejuvenator_visible_steps": float(
                    policy.rejuvenator_visible_steps
                ),
                "temporal_matches": float(policy.temporal_matches),
                "temporal_predictions": float(policy.temporal_predictions),
            },
            events=tuple(events),
        )


def run_pipeline(
    *,
    workspace: Path,
    output: Path,
    candidate_budget: int,
    search_seed: int,
    workers: int,
) -> dict[str, Any]:
    adapter = BeamRiderAdapter(workspace)
    sketch = adapter.sketch()
    output.mkdir(parents=True, exist_ok=True)
    seed_panels = SeedPanels(
        diagnostic=(300, 301),
        search=(310, 311, 312),
        validation=(400, 401, 402, 403, 404),
        regression=(0, 1, 2, 3, 4, 5, 6, 7),
    )
    objective = RobustObjective(
        tail_quantile=0.25,
        tail_weight=0.45,
        catastrophe_floor=3_000.0,
        catastrophe_penalty=1_000.0,
        guard_penalty=0.0,
    )
    with ExperimentRegistry(output / "runs.sqlite3") as registry:
        evaluator = EvaluationRunner(
            registry,
            evaluator_id=f"beam-rider-rgb-temporal-{adapter.source_digest}",
            episode_function=adapter.episode,
            target_dynamics={
                "environment": "ALE/BeamRider-v5",
                "frameskip": 4,
                "repeat_action_probability": 0.25,
                "policy_source_digest": adapter.source_digest,
                "observation": "RGB and policy-constructed history only",
            },
            seed_panels=seed_panels,
            max_workers=workers,
        )
        search = Grounder(evaluator, objective=objective).run(
            sketch,
            stages=(
                FidelityStage(
                    "early-4000",
                    seeds=seed_panels.diagnostic,
                    max_steps=4_000,
                    keep_fraction=0.36,
                    seed_role=SeedRole.DIAGNOSTIC,
                ),
                FidelityStage(
                    "complete-search",
                    seeds=seed_panels.search,
                    max_steps=None,
                    seed_role=SeedRole.SEARCH,
                ),
            ),
            candidate_budget=candidate_budget,
            seed=search_seed,
        )
        incumbent_panel = evaluator.evaluate(
            sketch,
            sketch.defaults,
            seeds=seed_panels.search,
            seed_role=SeedRole.SEARCH,
            # Reuse the mandatory common-panel baseline from the current Grounder;
            # this is also safe when resuming evidence produced by the pre-fix code.
            stage="complete-search",
            max_steps=None,
        )
        incumbent_summary = objective.summarize(incumbent_panel.episodes)
        packet = build_evidence_packet(search, catastrophe_floor=3_000.0)
        evidence_json, evidence_markdown = packet.write(output)
        result_path = output / "result.json"
        result_path.write_text(
            json.dumps(search.as_dict(), indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        comparison_path = output / "incumbent_comparison.json"
        comparison_path.write_text(
            json.dumps(
                {
                    "incumbent_config_hash": incumbent_panel.config_hash,
                    "incumbent": incumbent_summary.as_dict(),
                    "incumbent_episodes": [
                        episode.as_dict() for episode in incumbent_panel.episodes
                    ],
                    "candidate_config_hash": search.best.config_hash,
                    "candidate": search.best.latest.summary.as_dict(),
                    "candidate_episodes": [
                        episode.as_dict()
                        for episode in search.best.latest.panel.episodes
                    ],
                },
                indent=2,
                sort_keys=True,
            )
            + "\n",
            encoding="utf-8",
        )
        return {
            "sketch_hash": sketch.sketch_hash,
            "source_digest": adapter.source_digest,
            "candidate_count": len(search.candidates),
            "finalist_count": len(search.finalists),
            "baseline_early": search.baseline.evaluations[0].summary.as_dict(),
            "best_configuration": search.best.configuration,
            "best_complete_search": search.best.latest.summary.as_dict(),
            "incumbent_complete_search": incumbent_summary.as_dict(),
            "plateau": packet.plateau.as_dict(),
            "fidelity_transfer": [
                transfer.as_dict() for transfer in packet.fidelity_transfer
            ],
            "registry": registry.table_counts(),
            "result": str(result_path),
            "incumbent_comparison": str(comparison_path),
            "evidence_json": str(evidence_json),
            "evidence_markdown": str(evidence_markdown),
        }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=DEFAULT_WORKSPACE)
    parser.add_argument(
        "--output", type=Path, default=Path("out/agentic_policy_lab/beam_rider_v1")
    )
    parser.add_argument("--candidates", type=int, default=14)
    parser.add_argument("--seed", type=int, default=20260829)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    print(
        json.dumps(
            run_pipeline(
                workspace=args.workspace,
                output=args.output,
                candidate_budget=args.candidates,
                search_seed=args.seed,
                workers=args.workers,
            ),
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
