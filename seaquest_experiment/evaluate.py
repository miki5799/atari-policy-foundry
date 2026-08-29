"""Clone-free end-to-end artifact evaluation with mandatory regime labels."""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
from typing import Any, Callable, Mapping, Protocol

from .contracts import RegimeLabel
from .events import ManualGoalEvents
from .metrics import EpisodeMetrics, summarize
from .object_env import ArtifactEnvironment
from .seeds import is_complete_panel, validate_seed_subset
from .temporal import TemporalStateBuilder


class BeliefArtifact(Protocol):
    def reset(self) -> None: ...

    def act(self, belief: Mapping[str, Any]) -> int | str: ...


def run_episode(
    policy: BeliefArtifact,
    *,
    seed: int,
    max_steps: int,
    policy_exceptions: int | None = None,
) -> EpisodeMetrics:
    events = []
    lives_lost = 0
    episode_return = 0.0
    outcome = "guard"
    with ArtifactEnvironment(seed=seed) as environment:
        observation = environment.reset()
        temporal = TemporalStateBuilder()
        temporal.reset()
        goal_events = ManualGoalEvents()
        goal_events.reset(observation)
        policy.reset()
        previous_action: int | str | None = None
        for step in range(1, max_steps + 1):
            belief = temporal.update(
                observation,
                previous_action,
                action_meanings=environment.action_meanings,
            )
            action = policy.act(belief)
            transition = environment.step(action)
            episode_return += transition.reward
            new_events = goal_events.update(
                transition.observation,
                reward=transition.reward,
            )
            events.extend(new_events)
            lives_lost += int(sum(
                event.value
                for event in new_events
                if event.kind == "failure" and event.name == "life_loss"
            ))
            observation = transition.observation
            previous_action = action
            if transition.terminated:
                outcome = "terminated"
                break
            if transition.truncated:
                outcome = "truncated"
                break
    deliveries = sum(
        event.kind == "goal" and event.name == "diver_delivery"
        for event in events
    )
    return EpisodeMetrics(
        seed=seed,
        episode_return=episode_return,
        steps=step,
        outcome=outcome,
        events=tuple(events),
        lives_lost=lives_lost,
        catastrophe=deliveries == 0,
        policy_exceptions=policy_exceptions,
    )


def evaluate(
    policy_factory: Callable[[], BeliefArtifact],
    *,
    seeds: tuple[int, ...],
    max_steps: int,
    seed_role: str,
    policy_exceptions: int | None = None,
) -> dict[str, Any]:
    validate_seed_subset(seed_role, seeds)
    episodes = [
        run_episode(
            policy_factory(),
            seed=seed,
            max_steps=max_steps,
            policy_exceptions=policy_exceptions,
        )
        for seed in seeds
    ]
    regime = RegimeLabel(
        clone_mode="none",
        seed_role=seed_role,
        seeds=seeds,
        artifact_eligible=(
            seed_role == "held_out" and is_complete_panel(seed_role, seeds)
        ),
        notes=(
            "artifact boundary; no clone capability is present; only the full "
            "frozen held-out panel is artifact eligible"
        ),
    )
    return summarize(episodes, regime)


def _load_policy(
    path: Path,
) -> tuple[Callable[[], BeliefArtifact], int | None]:
    spec = importlib.util.spec_from_file_location("seaquest_artifact", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"could not load policy module {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    factory = getattr(module, "make_policy", None)
    if not callable(factory):
        raise TypeError("policy module must export make_policy()")
    manifest = getattr(module, "POLICY_MANIFEST", {})
    exception_count = manifest.get("explicit_exceptions")
    if exception_count is not None:
        exception_count = int(exception_count)
    return factory, exception_count


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--seeds", required=True)
    parser.add_argument(
        "--seed-role", choices=("search", "held_out"), required=True
    )
    parser.add_argument("--max-steps", type=int, default=100_000)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    seeds = tuple(int(value) for value in args.seeds.split(","))
    factory, exception_count = _load_policy(args.policy)
    result = evaluate(
        factory,
        seeds=seeds,
        max_steps=args.max_steps,
        seed_role=args.seed_role,
        policy_exceptions=exception_count,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
