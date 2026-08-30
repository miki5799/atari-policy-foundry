"""Episode measurement with paired comparison and an honest noise floor.

Return alone is a poor accept/reject signal in ALE.  The game is deterministic;
across seeds only the sticky-action RNG differs, so panels are simultaneously
highly correlated and very high variance in outcome.  In the reference Seaquest
run per-seed returns spanned 67k-131k while nearly every parameter sweep landed
inside that spread.

What worked instead was pairing every comparison by seed and accepting local
repairs on a *targeted counter* -- "empty-hold surface deaths per episode" moved
26 -> 14 -> 6 legibly while returns stayed in the mud.  Register counters for
the failure you are actually repairing.
"""

from __future__ import annotations

import importlib.util
import math
import statistics
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from .contracts import PolicyObservation, RegimeLabel, Telemetry
from .games import load_game
from .life import DeathWatch
from .object_env import ArtifactEnvironment

Counter = Callable[[PolicyObservation, Any, Telemetry], float]


@dataclass
class EpisodeResult:
    seed: int
    episode_return: float
    steps: int
    outcome: str
    deaths: int
    counters: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "seed": self.seed,
            "return": self.episode_return,
            "steps": self.steps,
            "outcome": self.outcome,
            "deaths": self.deaths,
            "counters": dict(self.counters),
        }


def load_policy(path: str | Path):
    path = Path(path)
    spec = importlib.util.spec_from_file_location("artifact_under_test", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"could not load policy module {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    factory = getattr(module, "make_policy", None)
    if not callable(factory):
        raise TypeError("a policy module must export make_policy()")
    return module, factory


def run_episode(
    game: str,
    policy,
    seed: int,
    *,
    max_steps: int = 200_000,
    counters: Mapping[str, Counter] | None = None,
) -> EpisodeResult:
    counters = counters or {}
    totals = {name: 0.0 for name in counters}
    watch = DeathWatch()
    episode_return = 0.0
    outcome = "guard"
    step = 0
    with ArtifactEnvironment(game, seed=seed) as env:
        observation = env.reset(seed=seed)
        watch.reset(env.telemetry())
        policy.reset()
        for step in range(1, max_steps + 1):
            action = policy.act(observation)
            transition = env.step(action)
            telemetry = env.telemetry()
            watch.update(telemetry)
            episode_return += transition.reward
            for name, counter in counters.items():
                totals[name] += float(counter(observation, action, telemetry))
            observation = transition.observation
            if transition.terminated:
                outcome = "terminated"
                break
            if transition.truncated:
                outcome = "truncated"
                break
    return EpisodeResult(
        seed=seed,
        episode_return=episode_return,
        steps=step,
        outcome=outcome,
        deaths=len(watch.deaths),
        counters=totals,
    )


def interquartile_mean(values: Sequence[float]) -> float:
    ordered = sorted(float(v) for v in values)
    if not ordered:
        raise ValueError("cannot summarize an empty sample")
    if len(ordered) < 4:
        return statistics.fmean(ordered)
    trim = len(ordered) // 4
    return statistics.fmean(ordered[trim : len(ordered) - trim])


def quantile(values: Sequence[float], probability: float) -> float:
    ordered = sorted(float(v) for v in values)
    position = probability * (len(ordered) - 1)
    low, high = math.floor(position), math.ceil(position)
    if low == high:
        return ordered[low]
    fraction = position - low
    return ordered[low] * (1 - fraction) + ordered[high] * fraction


def summarize(results: Sequence[EpisodeResult], regime: RegimeLabel) -> dict[str, Any]:
    returns = [r.episode_return for r in results]
    counter_names = sorted({k for r in results for k in r.counters})
    return {
        "regime": regime.to_dict(),
        "return": {
            "values": returns,
            "median": statistics.median(returns),
            "iqm": interquartile_mean(returns),
            "mean": statistics.fmean(returns),
            "q10": quantile(returns, 0.10),
            "min": min(returns),
            "max": max(returns),
        },
        "deaths_per_episode": statistics.fmean([r.deaths for r in results]),
        "counters": {
            name: statistics.fmean([r.counters.get(name, 0.0) for r in results])
            for name in counter_names
        },
        "outcomes": {
            outcome: sum(r.outcome == outcome for r in results)
            for outcome in sorted({r.outcome for r in results})
        },
        "noise": noise_floor(returns),
        "episodes": [r.to_dict() for r in results],
    }


def noise_floor(values: Sequence[float]) -> dict[str, Any]:
    """State plainly what this panel can and cannot resolve."""
    if len(values) < 2:
        return {"detectable_effect": None, "note": "n < 2; nothing is resolvable"}
    spread = statistics.stdev(values)
    standard_error = spread / math.sqrt(len(values))
    return {
        "n": len(values),
        "stdev": spread,
        "standard_error": standard_error,
        "detectable_effect": 2.0 * standard_error,
        "note": (
            "Unpaired differences below detectable_effect are not evidence. "
            "Pair by seed, and prefer a targeted counter over return for "
            "accepting a local repair."
        ),
    }


def paired_compare(
    baseline: Sequence[EpisodeResult],
    candidate: Sequence[EpisodeResult],
    *,
    key: str = "return",
) -> dict[str, Any]:
    """Compare two runs seed by seed.  Unpaired panel means are near-useless."""
    base = {r.seed: r for r in baseline}
    cand = {r.seed: r for r in candidate}
    shared = sorted(set(base) & set(cand))
    if not shared:
        raise ValueError("paired comparison needs a shared seed panel")

    def value(record: EpisodeResult) -> float:
        return record.episode_return if key == "return" else record.counters.get(key, 0.0)

    diffs = [value(cand[s]) - value(base[s]) for s in shared]
    wins = sum(d > 0 for d in diffs)
    losses = sum(d < 0 for d in diffs)
    spread = statistics.stdev(diffs) if len(diffs) > 1 else 0.0
    standard_error = spread / math.sqrt(len(diffs)) if diffs else 0.0
    mean_diff = statistics.fmean(diffs)
    # A perfectly consistent shift has zero paired spread; that is the most
    # decisive result there is, not the least.
    decisive = (
        mean_diff != 0.0 if standard_error == 0.0
        else abs(mean_diff) > 2.0 * standard_error
    )
    return {
        "key": key,
        "seeds": shared,
        "per_seed_diff": dict(zip(shared, diffs)),
        "mean_diff": mean_diff,
        "median_diff": statistics.median(diffs),
        "wins": wins,
        "losses": losses,
        "ties": len(diffs) - wins - losses,
        "paired_standard_error": standard_error,
        "decisive": decisive,
        "verdict": (
            "decisive" if decisive
            else "inside the noise floor - keep only on mechanism evidence"
        ),
    }


def evaluate(
    game: str,
    policy_path: str | Path,
    seeds: Sequence[int],
    seed_role: str,
    *,
    counters: Mapping[str, Counter] | None = None,
    max_steps: int = 200_000,
) -> dict[str, Any]:
    config = load_game(game)
    panel = config.seed_panels.get(seed_role)
    if panel is None:
        raise ValueError(f"unknown seed role {seed_role!r}")
    unexpected = sorted(set(seeds) - set(panel))
    if unexpected:
        raise ValueError(f"seeds {unexpected} are not in the frozen {seed_role} panel")
    _, factory = load_policy(policy_path)
    results = [
        run_episode(game, factory(), seed, max_steps=max_steps, counters=counters)
        for seed in seeds
    ]
    regime = RegimeLabel(
        game=config.name,
        clone_mode="none",
        seed_role=seed_role,
        seeds=tuple(seeds),
        frameskip=config.frameskip,
        repeat_action_probability=config.repeat_action_probability,
        grounding=config.grounding,
        artifact_eligible=(seed_role == "held_out" and tuple(seeds) == panel),
        notes="clone-free; only the complete frozen held-out panel is eligible",
    )
    return summarize(results, regime)
