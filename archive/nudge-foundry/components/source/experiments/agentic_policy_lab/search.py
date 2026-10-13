"""Adaptive grounding and common-seed multi-fidelity racing."""

from __future__ import annotations

import math
import warnings
from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

import numpy as np

from .evaluation import EvaluationPanel, EvaluationRunner
from .objective import ObjectiveSummary, RobustObjective
from .records import SeedRole
from .sketch import IntHole, RealHole, Sketch


@dataclass(frozen=True)
class FidelityStage:
    name: str
    seeds: tuple[int, ...]
    max_steps: int | None
    keep_fraction: float = 0.5
    seed_role: SeedRole = SeedRole.SEARCH

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("fidelity stage name must not be empty")
        if not self.seeds or len(set(self.seeds)) != len(self.seeds):
            raise ValueError("fidelity stage seeds must be non-empty and unique")
        if self.max_steps is not None and self.max_steps < 1:
            raise ValueError("fidelity max_steps must be positive or None")
        if not 0.0 < self.keep_fraction <= 1.0:
            raise ValueError("keep_fraction must be in (0, 1]")
        if self.seed_role in (SeedRole.VALIDATION, SeedRole.REGRESSION):
            raise ValueError("grounding may use only search or diagnostic seeds")


@dataclass(frozen=True)
class StageEvaluation:
    stage: FidelityStage
    panel: EvaluationPanel
    summary: ObjectiveSummary

    def as_dict(self) -> dict[str, Any]:
        return {
            "stage": self.stage.name,
            "run_id": self.panel.run_id,
            "cache_hit": self.panel.cache_hit,
            "summary": self.summary.as_dict(),
            "episodes": [episode.as_dict() for episode in self.panel.episodes],
        }


@dataclass
class CandidateResult:
    ordinal: int
    configuration: dict[str, Any]
    config_hash: str
    evaluations: list[StageEvaluation] = field(default_factory=list)

    @property
    def latest(self) -> StageEvaluation:
        if not self.evaluations:
            raise RuntimeError("candidate has not been evaluated")
        return self.evaluations[-1]

    def as_dict(self) -> dict[str, Any]:
        return {
            "ordinal": self.ordinal,
            "config_hash": self.config_hash,
            "configuration": self.configuration,
            "evaluations": [evaluation.as_dict() for evaluation in self.evaluations],
        }


@dataclass(frozen=True)
class SearchResult:
    sketch_name: str
    sketch_hash: str
    candidates: tuple[CandidateResult, ...]
    stages: tuple[FidelityStage, ...]

    @property
    def finalists(self) -> tuple[CandidateResult, ...]:
        last_name = self.stages[-1].name
        return tuple(
            candidate
            for candidate in self.candidates
            if candidate.latest.stage.name == last_name
        )

    @property
    def best(self) -> CandidateResult:
        pool = self.finalists or self.candidates
        return max(pool, key=lambda candidate: candidate.latest.summary.utility)

    @property
    def baseline(self) -> CandidateResult:
        return min(self.candidates, key=lambda candidate: candidate.ordinal)

    def as_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "agentic-policy-search-v1",
            "sketch_name": self.sketch_name,
            "sketch_hash": self.sketch_hash,
            "stages": [
                {
                    "name": stage.name,
                    "seeds": list(stage.seeds),
                    "max_steps": stage.max_steps,
                    "keep_fraction": stage.keep_fraction,
                    "seed_role": stage.seed_role.value,
                }
                for stage in self.stages
            ],
            "candidates": [candidate.as_dict() for candidate in self.candidates],
            "best_config_hash": self.best.config_hash,
        }


class AdaptiveProposer:
    """Sobol exploration followed by a small GP or tree-surrogate search."""

    def __init__(
        self,
        sketch: Sketch[Any],
        *,
        seed: int,
        warmup: int | None = None,
        acquisition_pool: int = 512,
    ) -> None:
        self.sketch = sketch
        self.seed = seed
        self.dimension = len(sketch.holes)
        self.warmup = warmup or max(6, 2 * self.dimension)
        self.acquisition_pool = max(64, acquisition_pool)
        self.rng = np.random.default_rng(seed)
        self._sequence = self._sobol_points(max(2048, self.acquisition_pool * 4))
        self._cursor = 0

    def _sobol_points(self, count: int) -> np.ndarray:
        try:
            from scipy.stats import qmc

            exponent = math.ceil(math.log2(count))
            return qmc.Sobol(
                d=self.dimension, scramble=True, seed=self.seed
            ).random_base2(exponent)
        except ImportError:
            return self.rng.random((count, self.dimension))

    def propose(
        self,
        observations: Sequence[tuple[Mapping[str, Any], float]],
        seen_hashes: set[str],
    ) -> dict[str, Any]:
        if len(observations) < self.warmup:
            return self._next_unseen(seen_hashes)

        pool_units, pool_configs = self._candidate_pool(seen_hashes)
        if not pool_configs:
            raise StopIteration("typed search space is exhausted")
        x = np.asarray(
            [self.sketch.encode_unit(configuration) for configuration, _ in observations],
            dtype=float,
        )
        y = np.asarray([utility for _, utility in observations], dtype=float)
        try:
            mean, uncertainty = self._predict(x, y, pool_units)
            scale = max(float(np.std(y)), 1e-9)
            acquisition = mean + 0.6 * uncertainty + 0.05 * scale * self.rng.random(
                len(mean)
            )
            return pool_configs[int(np.argmax(acquisition))]
        except (ImportError, ValueError, np.linalg.LinAlgError):
            return pool_configs[0]

    def _next_unseen(self, seen_hashes: set[str]) -> dict[str, Any]:
        for _ in range(len(self._sequence) * 2):
            if self._cursor >= len(self._sequence):
                self._sequence = self.rng.random((2048, self.dimension))
                self._cursor = 0
            unit = self._sequence[self._cursor]
            self._cursor += 1
            configuration = self.sketch.decode_unit(unit)
            if self.sketch.configuration_hash(configuration) not in seen_hashes:
                return configuration
        raise StopIteration("unable to find another configuration")

    def _candidate_pool(
        self, seen_hashes: set[str]
    ) -> tuple[np.ndarray, list[dict[str, Any]]]:
        units = self.rng.random((self.acquisition_pool, self.dimension))
        selected_units = []
        configurations = []
        local_seen = set(seen_hashes)
        for unit in units:
            configuration = self.sketch.decode_unit(unit)
            config_hash = self.sketch.configuration_hash(configuration)
            if config_hash in local_seen:
                continue
            local_seen.add(config_hash)
            selected_units.append(self.sketch.encode_unit(configuration))
            configurations.append(configuration)
        return np.asarray(selected_units, dtype=float), configurations

    def _predict(
        self, x: np.ndarray, y: np.ndarray, candidate_x: np.ndarray
    ) -> tuple[np.ndarray, np.ndarray]:
        all_numeric = all(
            isinstance(hole, (RealHole, IntHole)) for hole in self.sketch.holes.values()
        )
        if all_numeric:
            from sklearn.gaussian_process import GaussianProcessRegressor
            from sklearn.gaussian_process.kernels import Matern, WhiteKernel

            kernel = Matern(length_scale=np.ones(self.dimension), nu=2.5) + WhiteKernel(
                noise_level=1e-3
            )
            model = GaussianProcessRegressor(
                kernel=kernel,
                alpha=1e-6,
                normalize_y=True,
                random_state=self.seed,
                n_restarts_optimizer=0,
            )
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                model.fit(x, y)
            mean, std = model.predict(candidate_x, return_std=True)
            return np.asarray(mean), np.asarray(std)

        from sklearn.ensemble import ExtraTreesRegressor

        model = ExtraTreesRegressor(
            n_estimators=96,
            min_samples_leaf=2,
            max_features=1.0,
            random_state=self.seed,
            n_jobs=1,
        )
        model.fit(x, y)
        predictions = np.asarray(
            [tree.predict(candidate_x) for tree in model.estimators_], dtype=float
        )
        return predictions.mean(axis=0), predictions.std(axis=0)


class Grounder:
    """Fit a fixed sketch, escalating structure only after measured saturation."""

    def __init__(
        self,
        evaluator: EvaluationRunner[Any],
        *,
        objective: RobustObjective,
    ) -> None:
        self.evaluator = evaluator
        self.objective = objective

    def run(
        self,
        sketch: Sketch[Any],
        *,
        stages: Sequence[FidelityStage],
        candidate_budget: int,
        seed: int,
    ) -> SearchResult:
        stages = tuple(stages)
        if not stages:
            raise ValueError("grounding requires at least one fidelity stage")
        if len({stage.name for stage in stages}) != len(stages):
            raise ValueError("fidelity stage names must be unique")
        if candidate_budget < 1:
            raise ValueError("candidate_budget must be positive")

        proposer = AdaptiveProposer(sketch, seed=seed)
        candidates: list[CandidateResult] = []
        observations: list[tuple[Mapping[str, Any], float]] = []
        seen_hashes: set[str] = set()
        first_stage = stages[0]

        for ordinal in range(candidate_budget):
            if ordinal == 0:
                configuration = sketch.defaults
            else:
                try:
                    configuration = proposer.propose(observations, seen_hashes)
                except StopIteration:
                    break
            config_hash = sketch.configuration_hash(configuration)
            if config_hash in seen_hashes:
                continue
            seen_hashes.add(config_hash)
            candidate = CandidateResult(
                ordinal=ordinal,
                configuration=configuration,
                config_hash=config_hash,
            )
            self._evaluate(candidate, sketch, first_stage)
            candidates.append(candidate)
            observations.append((configuration, candidate.latest.summary.utility))

        if not candidates:
            raise RuntimeError("grounder produced no candidates")

        survivors = candidates
        for stage_index, stage in enumerate(stages[1:], start=1):
            previous_stage = stages[stage_index - 1]
            survivors = self._promote(survivors, previous_stage.keep_fraction)
            for candidate in survivors:
                self._evaluate(candidate, sketch, stage)

        return SearchResult(
            sketch_name=sketch.name,
            sketch_hash=sketch.sketch_hash,
            candidates=tuple(candidates),
            stages=stages,
        )

    def _evaluate(
        self,
        candidate: CandidateResult,
        sketch: Sketch[Any],
        stage: FidelityStage,
    ) -> None:
        panel = self.evaluator.evaluate(
            sketch,
            candidate.configuration,
            seeds=stage.seeds,
            seed_role=stage.seed_role,
            stage=stage.name,
            max_steps=stage.max_steps,
        )
        candidate.evaluations.append(
            StageEvaluation(
                stage=stage,
                panel=panel,
                summary=self.objective.summarize(panel.episodes),
            )
        )

    @staticmethod
    def _promote(
        candidates: Sequence[CandidateResult], keep_fraction: float
    ) -> list[CandidateResult]:
        count = max(1, math.ceil(len(candidates) * keep_fraction))
        ranked = sorted(
            candidates,
            key=lambda candidate: candidate.latest.summary.utility,
            reverse=True,
        )
        baseline = min(candidates, key=lambda candidate: candidate.ordinal)
        selected = [baseline]
        # A final common-panel incumbent is mandatory before claiming improvement.
        if len(selected) < count and ranked[0] not in selected:
            selected.append(ranked[0])
        # Preserve lower-tail and coverage specialists when the budget permits.
        specialists = (
            max(candidates, key=lambda candidate: candidate.latest.summary.lower_quantile),
            max(candidates, key=lambda candidate: candidate.latest.summary.coverage),
        )
        for specialist in specialists:
            if len(selected) < count and specialist not in selected:
                selected.append(specialist)
        for candidate in ranked:
            if len(selected) >= count:
                break
            if candidate not in selected:
                selected.append(candidate)
        return sorted(selected, key=lambda candidate: candidate.ordinal)
