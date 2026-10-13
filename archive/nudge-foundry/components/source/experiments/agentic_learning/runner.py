"""Environment-neutral instrumented episode runner."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Iterable, Mapping, Protocol, Sequence

from .belief import BeliefStateBuilder
from .failures import FailureEvidence, FailureMiner
from .store import ExperienceStore
from .types import BeliefState, Event, action_name
from .world_model import LocalWorldModel


class Environment(Protocol):
    action_meanings: Sequence[str]

    def reset(self, seed: int | None = None) -> Any: ...

    def step(self, action: int | str) -> Any: ...


class Policy(Protocol):
    def reset(self) -> None: ...

    def act(self, belief: Mapping[str, Any]) -> int | str: ...


class EventExtractor(Protocol):
    def reset(self, observation: Any) -> None: ...

    def update(self, observation: Any, *, reward: float) -> Iterable[Any]: ...


@dataclass(frozen=True)
class RunResult:
    episode_id: str
    episode_return: float
    steps: int
    outcome: str
    failures: tuple[FailureEvidence, ...]
    final_belief: BeliefState
    world_model: Mapping[str, Any]


class InstrumentedRunner:
    """Record every public belief and mine failures without constraining policy design."""

    def __init__(
        self,
        *,
        environment_name: str,
        store: ExperienceStore,
        belief_builder_factory: Callable[[], BeliefStateBuilder] = BeliefStateBuilder,
        failure_miner_factory: Callable[[], FailureMiner] = FailureMiner,
        event_extractor_factory: Callable[[], EventExtractor] | None = None,
        world_model_factory: Callable[[], LocalWorldModel] = LocalWorldModel,
    ) -> None:
        self.environment_name = environment_name
        self.store = store
        self.belief_builder_factory = belief_builder_factory
        self.failure_miner_factory = failure_miner_factory
        self.event_extractor_factory = event_extractor_factory
        self.world_model_factory = world_model_factory

    def run_episode(
        self,
        *,
        environment: Environment,
        policy: Policy,
        policy_revision: str,
        seed_role: str,
        seed: int | None,
        max_steps: int,
        regime: Mapping[str, Any] | None = None,
        active_skill: Callable[[], str | None] | None = None,
        stop_condition: Callable[[BeliefState], str | None] | None = None,
    ) -> RunResult:
        if max_steps < 1:
            raise ValueError("max_steps must be positive")
        observation = environment.reset(seed=seed)
        builder = self.belief_builder_factory()
        builder.reset()
        miner = self.failure_miner_factory()
        miner.reset()
        world_model = self.world_model_factory()
        extractor = None if self.event_extractor_factory is None else self.event_extractor_factory()
        if extractor is not None:
            extractor.reset(observation)
        policy.reset()
        effective_regime = dict(regime or {})
        effective_regime.setdefault("decision_limit", max_steps)
        effective_regime.setdefault("frameskip", getattr(environment, "frameskip", None))
        effective_regime.setdefault(
            "repeat_action_probability",
            getattr(environment, "repeat_action_probability", None),
        )
        episode_id = self.store.start_episode(
            environment=self.environment_name,
            seed_role=seed_role,
            seed=seed,
            policy_revision=policy_revision,
            regime=effective_regime,
        )
        action_meanings = tuple(getattr(environment, "action_meanings", ())) or None
        belief = builder.update(observation, None, action_meanings=action_meanings)
        total_reward = 0.0
        failures: list[FailureEvidence] = []
        outcome = "guard"
        for decision in range(1, max_steps + 1):
            action = policy.act(belief.to_dict())
            transition = environment.step(action)
            total_reward += float(transition.reward)
            events = [] if extractor is None else [
                _coerce_event(event) for event in extractor.update(
                    transition.observation,
                    reward=float(transition.reward),
                )
            ]
            skill_name = None if active_skill is None else active_skill()
            next_belief = builder.update(
                transition.observation,
                action,
                reward=float(transition.reward),
                events=events,
                active_skill=skill_name,
                action_meanings=action_meanings,
            )
            world_model.observe(
                belief,
                next_belief,
                requested_action=action_name(action, action_meanings),
                events=events,
            )
            if transition.terminated:
                outcome = "terminated"
            elif transition.truncated:
                outcome = "truncated"
            new_failures = miner.observe(
                episode_id=episode_id,
                belief=next_belief,
                events=events,
                policy_revision=policy_revision,
                done=bool(transition.terminated or transition.truncated),
                outcome=outcome,
            )
            self.store.append_step(
                episode_id,
                next_belief,
                requested_action=action,
                reward=float(transition.reward),
                terminated=bool(transition.terminated),
                truncated=bool(transition.truncated),
                events=events,
            )
            for failure in new_failures:
                self.store.add_counterexample(
                    episode_id=episode_id,
                    step=failure.step,
                    kind=failure.kind,
                    signature=failure.signature,
                    policy_revision=policy_revision,
                    evidence=failure.to_dict(),
                    cluster_id=failure.cluster_id,
                )
            failures.extend(new_failures)
            belief = next_belief
            if transition.terminated or transition.truncated:
                break
            if stop_condition is not None:
                stop_reason = stop_condition(belief)
                if stop_reason:
                    outcome = f"stopped:{stop_reason}"
                    break
        self.store.end_episode(
            episode_id,
            outcome=outcome,
            episode_return=total_reward,
            steps=decision,
        )
        self.store.record_model(
            episode_id=episode_id,
            model_name="local_world_model",
            model=world_model.snapshot(),
        )
        # Recluster the cumulative evidence so recurring failures from different
        # seeds become one repair target instead of episode-local anecdotes.
        self.store.recluster_counterexamples()
        return RunResult(
            episode_id=episode_id,
            episode_return=total_reward,
            steps=decision,
            outcome=outcome,
            failures=tuple(failures),
            final_belief=belief,
            world_model=world_model.snapshot(),
        )


def _coerce_event(event: Any) -> Event:
    return Event(
        kind=str(event.kind),
        name=str(event.name),
        step=int(event.step),
        value=float(getattr(event, "value", 1.0)),
        details=dict(getattr(event, "details", {})),
    )
