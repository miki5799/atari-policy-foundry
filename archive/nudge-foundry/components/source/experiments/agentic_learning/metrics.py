"""Robust behavioral and policy-compression metrics for exploratory panels."""

from __future__ import annotations

import json
import math
import statistics
from collections import Counter
from dataclasses import asdict, dataclass
from typing import Any, Iterable, Mapping, Sequence

from .cegis import Evaluation
from .store import ExperienceStore


@dataclass(frozen=True)
class EpisodeMetrics:
    episode_id: str
    seed_role: str
    episode_return: float
    steps: int
    decision_limit: int
    survival_fraction: float
    survival_adjusted_reward_rate: float
    catastrophe: bool
    goals: Mapping[str, float]
    failure_kinds: tuple[str, ...]


@dataclass(frozen=True)
class PanelMetrics:
    n: int
    median_return: float
    iqm_return: float
    lower_quantile_return: float
    catastrophe_rate: float
    median_survival_adjusted_reward_rate: float
    goal_counts: Mapping[str, float]
    seed_roles: Mapping[str, int]

    def to_evaluation(
        self,
        *,
        capabilities: Iterable[str] = (),
        complexity: float = 0.0,
    ) -> Evaluation:
        return Evaluation(
            median_return=self.median_return,
            iqm_return=self.iqm_return,
            catastrophe_rate=self.catastrophe_rate,
            capabilities=frozenset(capabilities),
            complexity=complexity,
            metrics=asdict(self),
        )


@dataclass(frozen=True)
class CompressionMetrics:
    concepts: int
    solved_regimes: int
    explicit_exceptions: int
    concepts_per_regime: float
    exceptions_per_regime: float
    marginal_concepts_per_regime: float | None


def collect_episode_metrics(
    store: ExperienceStore,
    *,
    policy_revision: str,
    seed_role: str | None = None,
    required_goal_for_noncatastrophe: str | None = None,
) -> list[EpisodeMetrics]:
    conditions = ["e.policy_revision=?", "e.ended_at IS NOT NULL"]
    values: list[Any] = [policy_revision]
    if seed_role is not None:
        conditions.append("e.seed_role=?")
        values.append(seed_role)
    rows = store.connection.execute(
        f"""
        SELECT e.*,
               GROUP_CONCAT(DISTINCT c.kind) AS failure_kinds
        FROM episodes e
        LEFT JOIN counterexamples c ON c.episode_id=e.episode_id
        WHERE {' AND '.join(conditions)}
        GROUP BY e.episode_id
        ORDER BY e.started_at
        """,
        values,
    ).fetchall()
    result = []
    for row in rows:
        regime = json.loads(row["regime_json"])
        steps = int(row["steps"] or 0)
        decision_limit = max(1, int(regime.get("decision_limit") or steps or 1))
        survival_fraction = min(1.0, steps / decision_limit)
        episode_return = float(row["episode_return"] or 0.0)
        reward_rate = (episode_return / max(1, steps)) * survival_fraction
        event_rows = store.connection.execute(
            """
            SELECT name, SUM(value) AS total FROM events
            WHERE episode_id=? AND kind='goal' GROUP BY name
            """,
            (row["episode_id"],),
        ).fetchall()
        goals = {str(item["name"]): float(item["total"]) for item in event_rows}
        failure_kinds = tuple(
            sorted(filter(None, str(row["failure_kinds"] or "").split(",")))
        )
        if required_goal_for_noncatastrophe is None:
            catastrophe = any(
                kind in {"death", "terminal_failure", "game_over"}
                for kind in failure_kinds
            )
        else:
            catastrophe = goals.get(required_goal_for_noncatastrophe, 0.0) <= 0.0
        result.append(
            EpisodeMetrics(
                episode_id=str(row["episode_id"]),
                seed_role=str(row["seed_role"]),
                episode_return=episode_return,
                steps=steps,
                decision_limit=decision_limit,
                survival_fraction=survival_fraction,
                survival_adjusted_reward_rate=reward_rate,
                catastrophe=catastrophe,
                goals=goals,
                failure_kinds=failure_kinds,
            )
        )
    return result


def summarize_panel(rows: Sequence[EpisodeMetrics]) -> PanelMetrics:
    if not rows:
        raise ValueError("panel needs at least one completed episode")
    returns = [row.episode_return for row in rows]
    rates = [row.survival_adjusted_reward_rate for row in rows]
    goals: Counter[str] = Counter()
    roles: Counter[str] = Counter()
    for row in rows:
        goals.update(row.goals)
        roles[row.seed_role] += 1
    return PanelMetrics(
        n=len(rows),
        median_return=float(statistics.median(returns)),
        iqm_return=_interquartile_mean(returns),
        lower_quantile_return=_nearest_rank(returns, 0.1),
        catastrophe_rate=sum(row.catastrophe for row in rows) / len(rows),
        median_survival_adjusted_reward_rate=float(statistics.median(rates)),
        goal_counts=dict(sorted(goals.items())),
        seed_roles=dict(sorted(roles.items())),
    )


def compression_metrics(
    *,
    concepts: int,
    solved_regimes: int,
    explicit_exceptions: int,
    previous: tuple[int, int] | None = None,
) -> CompressionMetrics:
    if min(concepts, solved_regimes, explicit_exceptions) < 0:
        raise ValueError("compression counts cannot be negative")
    denominator = max(1, solved_regimes)
    marginal = None
    if previous is not None:
        previous_concepts, previous_regimes = previous
        added_regimes = solved_regimes - previous_regimes
        if added_regimes > 0:
            marginal = (concepts - previous_concepts) / added_regimes
    return CompressionMetrics(
        concepts=concepts,
        solved_regimes=solved_regimes,
        explicit_exceptions=explicit_exceptions,
        concepts_per_regime=concepts / denominator,
        exceptions_per_regime=explicit_exceptions / denominator,
        marginal_concepts_per_regime=marginal,
    )


def _interquartile_mean(values: Sequence[float]) -> float:
    ordered = sorted(float(value) for value in values)
    if len(ordered) < 4:
        return float(statistics.mean(ordered))
    trim = int(math.floor(len(ordered) * 0.25))
    middle = ordered[trim : len(ordered) - trim]
    return float(statistics.mean(middle or ordered))


def _nearest_rank(values: Sequence[float], quantile: float) -> float:
    ordered = sorted(float(value) for value in values)
    rank = max(1, math.ceil(quantile * len(ordered)))
    return ordered[rank - 1]
