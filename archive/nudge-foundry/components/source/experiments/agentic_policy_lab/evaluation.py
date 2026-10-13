"""Thin adapter from arbitrary policies and environments to typed evidence."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any, Generic, TypeVar

from .records import EpisodeResult, SeedPanels, SeedRole
from .registry import ExperimentRegistry
from .sketch import Sketch


PolicyT = TypeVar("PolicyT")
EpisodeFunction = Callable[[PolicyT, int, int | None], EpisodeResult]


@dataclass(frozen=True)
class EvaluationPanel:
    run_id: int
    config_hash: str
    seed_role: SeedRole
    stage: str
    episodes: tuple[EpisodeResult, ...]
    cache_hit: bool


class EvaluationRunner(Generic[PolicyT]):
    """Evaluate policies without teaching them seeds, roles, or optimizer state."""

    def __init__(
        self,
        registry: ExperimentRegistry,
        *,
        evaluator_id: str,
        episode_function: EpisodeFunction[PolicyT],
        target_dynamics: Mapping[str, Any],
        seed_panels: SeedPanels,
        max_workers: int = 1,
    ) -> None:
        if not evaluator_id.strip():
            raise ValueError("evaluator_id must not be empty")
        self.registry = registry
        self.evaluator_id = evaluator_id
        self.episode_function = episode_function
        self.target_dynamics = dict(target_dynamics)
        self.seed_panels = seed_panels
        if max_workers < 1:
            raise ValueError("max_workers must be positive")
        self.max_workers = max_workers

    def evaluate(
        self,
        sketch: Sketch[PolicyT],
        configuration: Mapping[str, Any],
        *,
        seeds: Sequence[int],
        seed_role: SeedRole,
        stage: str,
        max_steps: int | None,
        permit_validation: bool = False,
    ) -> EvaluationPanel:
        if seed_role is SeedRole.VALIDATION and not permit_validation:
            raise PermissionError(
                "validation evaluation requires explicit permit_validation=True"
            )
        self.seed_panels.require(seed_role, seeds)
        if not stage.strip():
            raise ValueError("evaluation stage must not be empty")
        config_hash = self.registry.register_configuration(sketch, configuration)
        run_id, complete = self.registry.get_or_create_run(
            config_hash=config_hash,
            evaluator_id=self.evaluator_id,
            seed_role=seed_role,
            stage=stage,
            seeds=seeds,
            max_steps=max_steps,
            target_dynamics=self.target_dynamics,
        )
        if complete:
            return EvaluationPanel(
                run_id=run_id,
                config_hash=config_hash,
                seed_role=seed_role,
                stage=stage,
                episodes=self.registry.load_episodes(run_id),
                cache_hit=True,
            )

        recorded = self.registry.recorded_seeds(run_id)
        missing = [int(seed) for seed in seeds if seed not in recorded]

        def run_one(seed: int) -> EpisodeResult:
            policy = sketch.materialize(configuration)
            return self.episode_function(policy, seed, max_steps)

        if self.max_workers == 1:
            completed = [run_one(seed) for seed in missing]
        else:
            with ThreadPoolExecutor(
                max_workers=min(self.max_workers, len(missing) or 1)
            ) as pool:
                completed = list(pool.map(run_one, missing))
        for seed, episode in zip(missing, completed, strict=True):
            if episode.seed != seed:
                raise ValueError(
                    f"evaluator returned seed {episode.seed}, expected {seed}"
                )
            self.registry.record_episode(run_id, episode)
        self.registry.finish_run(run_id, seeds)
        return EvaluationPanel(
            run_id=run_id,
            config_hash=config_hash,
            seed_role=seed_role,
            stage=stage,
            episodes=self.registry.load_episodes(run_id),
            cache_hit=False,
        )
