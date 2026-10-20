"""Budgeted case selection and coverage search; no game-specific representation."""
import copy
import json
import math
from collections import Counter

from .instruments import Report, _integer


def select_cases(candidates, *, max_cases, max_estimated_steps):
    """Greedy diverse utility/cost selection. Estimates are declarations, not oracles."""
    _integer(max_cases, 1)
    _integer(max_estimated_steps, 1)
    pool, names = [], set()
    for candidate in candidates:
        name = candidate["name"]
        if not isinstance(name, str) or not name or name in names:
            raise ValueError("candidate names must be nonempty and unique")
        names.add(name)
        cost = candidate["estimated_steps"]
        _integer(cost, 1)
        weights = [candidate[key] for key in ("relevance", "repairability", "novelty")]
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
               or not 0 <= v <= 1 for v in weights):
            raise ValueError("relevance, repairability and novelty must be in [0, 1]")
        hypotheses = candidate["hypotheses"]
        if not isinstance(hypotheses, dict):
            raise ValueError("hypotheses maps model names to predicted outcome categories")
        counts = Counter(json.dumps(v, sort_keys=True, allow_nan=False) for v in hypotheses.values())
        n = len(hypotheses)
        disagreement = 1 - sum(v * (v - 1) for v in counts.values()) / (n * (n - 1)) if n > 1 else 0
        relevance, repairability, novelty = weights
        utility = relevance * repairability * (disagreement + novelty)
        group = candidate.get("group", name)
        if not isinstance(group, str):
            raise ValueError("group must be a string")
        pool.append(dict(candidate=copy.deepcopy(candidate), disagreement=disagreement,
                         utility=utility, priority=utility/cost, group=group))
    selected, groups, remaining = [], Counter(), max_estimated_steps
    while len(selected) < max_cases:
        eligible = [r for r in pool if r["candidate"]["estimated_steps"] <= remaining and r["utility"] > 0]
        if not eligible:
            break
        chosen = max(eligible, key=lambda r: r["priority"] / (1 + groups[r["group"]]))
        pool.remove(chosen)
        chosen["selection_priority"] = chosen["priority"] / (1 + groups[chosen["group"]])
        selected.append(chosen)
        groups[chosen["group"]] += 1
        remaining -= chosen["candidate"]["estimated_steps"]
    return Report(summary=dict(selected=len(selected), unselected=len(pool),
                               estimated_steps=max_estimated_steps-remaining),
                  selected=selected, unselected=pool,
                  rule="relevance*repairability*(pairwise_disagreement+novelty)/cost/(1+selected_in_group)",
                  remaining_estimated_steps=remaining)


def explore(env, factories, *, seed, versions, describe, representation_version,
            coverage, max_steps, max_features=256, max_candidates=64):
    """Equal total step allocation across competing drivers from one public seed.

    describe(observation) returns a stable abstract state string. coverage is an
    ordinary JSON dict {version: ..., states: ...}; callers persist it themselves.
    Returned arrivals can be passed to repair.record_case(history=arrival.history).
    """
    _integer(max_steps, 1)
    _integer(max_features, 1)
    _integer(max_candidates, 1)
    if not factories or set(versions) != set(factories) or not all(versions.values()):
        raise ValueError("declare a source version for each strategy")
    if max_steps < len(factories) or not all(callable(f) for f in factories.values()) or not callable(describe):
        raise ValueError("provide factories, a descriptor and at least one step per strategy")
    if not representation_version or coverage.get("version") != representation_version:
        raise ValueError("coverage representation version mismatch")
    states = coverage["states"]
    if not isinstance(states, dict) or len(states) > max_features:
        raise ValueError("coverage must fit the declared feature bound")
    candidates, trials, omitted, untracked = [], [], 0, 0
    def observe(strategy, total_return, reward):
        nonlocal omitted, untracked
        feature = describe(copy.deepcopy(env.observation))
        if not isinstance(feature, str) or not feature:
            raise ValueError("descriptor must return a stable nonempty string")
        novel = feature not in states
        if novel and len(states) == max_features:
            untracked += 1
            return
        previous = states.get(feature, {"visits": 0, "best_return": total_return})
        improved = total_return > previous["best_return"]
        states[feature] = dict(visits=previous["visits"]+1,
                               best_return=max(previous["best_return"], total_return))
        if novel or improved or reward > 0:
            arrival = dict(seed=seed, history=env.history_id, feature=feature, strategy=strategy,
                           strategy_version=versions[strategy], novel=novel, improved=improved,
                           cumulative_return=total_return, reward=reward)
            if len(candidates) < max_candidates:
                candidates.append(arrival)
            else:
                omitted += 1
    share, extra = divmod(max_steps, len(factories))
    for index, (name, factory) in enumerate(factories.items()):
        policy = factory()
        if hasattr(policy, "reset"):
            policy.reset()
        env.reset(seed)
        total_return, frames, steps = 0, 0, 0
        observe(name, 0, 0)
        for row in env.rollout(policy, max_steps=share + (index < extra)):
            steps += 1
            frames += row["native_frames"]
            total_return += row["reward"]
            observe(name, total_return, row["reward"])
        trials.append(dict(name=name, steps=steps, native_frames=frames, **{"return": total_return},
                           history=env.history_id, terminated=env.terminated, truncated=env.truncated))
    return Report(summary=dict(steps=sum(t["steps"] for t in trials), features=len(states),
                               candidates=len(candidates), candidates_omitted=omitted,
                               untracked_observations=untracked),
                  representation_version=representation_version, trials=trials, candidates=candidates,
                  coverage=copy.deepcopy(coverage), allocation="equal steps; unused terminal allowance not reassigned")
