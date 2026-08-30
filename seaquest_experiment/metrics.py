"""Regime-labelled episode records and distributional summaries."""

from __future__ import annotations

import math
import statistics
from collections import Counter
from dataclasses import asdict, dataclass, field
from typing import Any, Iterable, Mapping

from .contracts import CapabilityEvent, RegimeLabel


@dataclass(frozen=True)
class EpisodeMetrics:
    seed: int
    episode_return: float
    steps: int
    outcome: str
    events: tuple[CapabilityEvent, ...] = ()
    lives_lost: int = 0
    starting_lives: int = 4
    catastrophe: bool = False
    policy_exceptions: int | None = None

    @property
    def reward_rate(self) -> float:
        return 1000.0 * self.episode_return / max(1, self.steps)

    @property
    def survival_adjusted_reward_rate(self) -> float:
        survival_fraction = max(
            0.0, 1.0 - self.lives_lost / max(1, self.starting_lives)
        )
        return self.reward_rate * survival_fraction

    @property
    def goal_counts(self) -> Mapping[str, int]:
        return Counter(
            event.name for event in self.events if event.kind == "goal"
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self) | {
            "reward_rate": self.reward_rate,
            "survival_adjusted_reward_rate": self.survival_adjusted_reward_rate,
            "goal_counts": dict(self.goal_counts),
        }


def interquartile_mean(values: Iterable[float]) -> float:
    ordered = sorted(float(value) for value in values)
    if not ordered:
        raise ValueError("cannot summarize an empty sample")
    if len(ordered) < 4:
        return statistics.fmean(ordered)
    trim = len(ordered) // 4
    middle = ordered[trim:len(ordered) - trim]
    return statistics.fmean(middle)


def quantile(values: Iterable[float], probability: float) -> float:
    ordered = sorted(float(value) for value in values)
    if not ordered:
        raise ValueError("cannot summarize an empty sample")
    if not 0.0 <= probability <= 1.0:
        raise ValueError("probability must be in [0, 1]")
    position = probability * (len(ordered) - 1)
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    fraction = position - lower
    return ordered[lower] * (1.0 - fraction) + ordered[upper] * fraction


def summarize(
    episodes: Iterable[EpisodeMetrics], regime: RegimeLabel
) -> dict[str, Any]:
    rows = list(episodes)
    seeds = tuple(row.seed for row in rows)
    if seeds != regime.seeds:
        raise ValueError(
            f"episode seeds {seeds} do not match regime seeds {regime.seeds}"
        )
    returns = [row.episode_return for row in rows]
    rates = [row.survival_adjusted_reward_rate for row in rows]
    goal_totals: Counter[str] = Counter()
    for row in rows:
        goal_totals.update(row.goal_counts)
    exception_counts = {
        row.policy_exceptions
        for row in rows
        if row.policy_exceptions is not None
    }
    if len(exception_counts) > 1:
        raise ValueError("one result panel must use one policy complexity count")
    exception_count = next(iter(exception_counts), None)
    solved_goal_kinds = sum(count > 0 for count in goal_totals.values())
    return {
        "regime": regime.to_dict(),
        "return": {
            "values": returns,
            "median": statistics.median(returns),
            "iqm": interquartile_mean(returns),
            "mean": statistics.fmean(returns),
            "q10": quantile(returns, 0.10),
        },
        "survival_adjusted_reward_rate": {
            "values": rates,
            "median": statistics.median(rates),
            "iqm": interquartile_mean(rates),
        },
        "goal_counts": dict(goal_totals),
        "compression": {
            "declared_policy_exceptions": exception_count,
            "solved_goal_kinds": solved_goal_kinds,
            "exceptions_per_solved_goal_kind": (
                None
                if exception_count is None
                else exception_count / max(1, solved_goal_kinds)
            ),
        },
        "catastrophe_rate": statistics.fmean(
            float(row.catastrophe) for row in rows
        ),
        "outcomes": dict(Counter(row.outcome for row in rows)),
        "episodes": [row.to_dict() for row in rows],
    }


def distillation_retention(
    baseline: float, teacher: float, artifact: float
) -> dict[str, float | None]:
    gap = teacher - baseline
    return {
        "baseline": baseline,
        "teacher": teacher,
        "artifact": artifact,
        "teacher_artifact_loss": teacher - artifact,
        "artifact_gain": artifact - baseline,
        "retained_fraction": None if gap <= 0 else (artifact - baseline) / gap,
    }


def qualify_teacher(
    parent: Mapping[str, Any],
    teacher: Mapping[str, Any],
    *,
    primary_metric: str = "iqm",
    minimum_primary_gain: float = 0.0,
    accepted_outcomes: tuple[str, ...] = ("terminated",),
) -> dict[str, Any]:
    """Check whether a teacher supports a meaningful distillation experiment.

    The caller chooses and records the decision-relevant aggregate and minimum
    gain before qualification.  The substrate deliberately does not prescribe
    a planner, policy class, task-specific score threshold, or goal name.
    """
    parent_regime = parent["regime"]
    teacher_regime = teacher["regime"]
    parent_seeds = tuple(parent_regime["seeds"])
    teacher_seeds = tuple(teacher_regime["seeds"])
    if parent_seeds != teacher_seeds:
        raise ValueError("teacher qualification requires identical seed panels")
    if (
        parent_regime["seed_role"] != "search"
        or teacher_regime["seed_role"] != "search"
    ):
        raise ValueError("teacher qualification must use search panels")
    if parent_regime["clone_mode"] != "none":
        raise ValueError("the comparison parent must be clone-free")
    if teacher_regime["clone_mode"] != "online_teacher":
        raise ValueError("the candidate must be labelled as an online teacher")

    parent_value = float(parent["return"][primary_metric])
    teacher_value = float(teacher["return"][primary_metric])
    primary_gain = teacher_value - parent_value
    goal_names = sorted(set(parent["goal_counts"]) | set(teacher["goal_counts"]))
    improved_goals = {
        name: int(teacher["goal_counts"].get(name, 0))
        - int(parent["goal_counts"].get(name, 0))
        for name in goal_names
        if int(teacher["goal_counts"].get(name, 0))
        > int(parent["goal_counts"].get(name, 0))
    }
    catastrophe_gain = float(parent["catastrophe_rate"]) - float(
        teacher["catastrophe_rate"]
    )
    capability_evidence = bool(improved_goals) or catastrophe_gain > 0.0
    unexpected_outcomes = sorted(
        (set(parent["outcomes"]) | set(teacher["outcomes"]))
        - set(accepted_outcomes)
    )
    complete = not unexpected_outcomes
    qualified = (
        primary_gain > minimum_primary_gain
        and capability_evidence
        and complete
    )
    reasons = []
    if primary_gain <= minimum_primary_gain:
        reasons.append("insufficient_primary_gain")
    if not capability_evidence:
        reasons.append("no_additional_capability_evidence")
    if not complete:
        reasons.append("censored_or_unaccepted_outcome")
    return {
        "qualified": qualified,
        "primary_metric": primary_metric,
        "minimum_primary_gain": minimum_primary_gain,
        "parent": parent_value,
        "teacher": teacher_value,
        "primary_gain": primary_gain,
        "improved_goal_counts": improved_goals,
        "catastrophe_rate_gain": catastrophe_gain,
        "accepted_outcomes": list(accepted_outcomes),
        "unexpected_outcomes": unexpected_outcomes,
        "reasons": reasons,
    }
