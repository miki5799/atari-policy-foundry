"""Transparent robust ranking of raw episode distributions."""

from __future__ import annotations

import math
import statistics
from dataclasses import dataclass
from typing import Iterable

import numpy as np

from .records import EpisodeResult, Outcome


@dataclass(frozen=True)
class ObjectiveSummary:
    utility: float
    mean_return: float
    median_return: float
    lower_quantile: float
    minimum_return: float
    maximum_return: float
    sample_sd: float
    catastrophe_rate: float
    guard_rate: float
    termination_rate: float
    coverage: float
    episode_count: int

    def as_dict(self) -> dict[str, float | int]:
        return {
            key: getattr(self, key)
            for key in self.__dataclass_fields__
        }


@dataclass(frozen=True)
class RobustObjective:
    """Mean/tail utility with explicit catastrophe and guard costs."""

    tail_quantile: float = 0.2
    tail_weight: float = 0.4
    catastrophe_floor: float | None = None
    catastrophe_penalty: float = 0.0
    guard_penalty: float = 0.0
    coverage_metric: str = "coverage"

    def __post_init__(self) -> None:
        if not 0.0 <= self.tail_quantile <= 0.5:
            raise ValueError("tail_quantile must be in [0, 0.5]")
        if not 0.0 <= self.tail_weight <= 1.0:
            raise ValueError("tail_weight must be in [0, 1]")
        if self.catastrophe_penalty < 0.0 or self.guard_penalty < 0.0:
            raise ValueError("objective penalties must be non-negative")

    def summarize(self, episodes: Iterable[EpisodeResult]) -> ObjectiveSummary:
        episodes = tuple(episodes)
        if not episodes:
            raise ValueError("cannot summarize an empty episode panel")
        returns = [float(episode.episode_return) for episode in episodes]
        lower = float(np.quantile(returns, self.tail_quantile))
        catastrophes = (
            0
            if self.catastrophe_floor is None
            else sum(value < self.catastrophe_floor for value in returns)
        )
        guards = sum(episode.outcome is Outcome.GUARD for episode in episodes)
        terminated = sum(
            episode.outcome is Outcome.TERMINATED for episode in episodes
        )
        coverage_values = [
            float(episode.metrics[self.coverage_metric])
            for episode in episodes
            if self.coverage_metric in episode.metrics
        ]
        catastrophe_rate = catastrophes / len(episodes)
        guard_rate = guards / len(episodes)
        utility = (
            (1.0 - self.tail_weight) * statistics.fmean(returns)
            + self.tail_weight * lower
            - self.catastrophe_penalty * catastrophe_rate
            - self.guard_penalty * guard_rate
        )
        if not math.isfinite(utility):
            raise ValueError("objective produced non-finite utility")
        return ObjectiveSummary(
            utility=utility,
            mean_return=statistics.fmean(returns),
            median_return=statistics.median(returns),
            lower_quantile=lower,
            minimum_return=min(returns),
            maximum_return=max(returns),
            sample_sd=statistics.stdev(returns) if len(returns) > 1 else 0.0,
            catastrophe_rate=catastrophe_rate,
            guard_rate=guard_rate,
            termination_rate=terminated / len(episodes),
            coverage=(statistics.fmean(coverage_values) if coverage_values else 0.0),
            episode_count=len(episodes),
        )
