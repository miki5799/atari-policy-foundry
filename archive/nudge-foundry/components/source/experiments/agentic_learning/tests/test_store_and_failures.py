from __future__ import annotations

from experiments.agentic_learning.belief import BeliefStateBuilder
from experiments.agentic_learning.failures import (
    FailureEvidence,
    FailureMiner,
    FailureMinerConfig,
    cluster_failures,
)
from experiments.agentic_learning.store import ExperienceStore
from experiments.agentic_learning.types import Event, ObjectObservation, PolicyObservation


def observation(step: int, x: float = 20) -> PolicyObservation:
    return PolicyObservation((ObjectObservation("Player", x, 40, 8, 8),), step)


def test_store_round_trip_retains_structured_belief_and_events(tmp_path) -> None:
    with ExperienceStore(tmp_path / "experience.sqlite3") as store:
        store.register_policy("p0", representation="program", strategy_family="reactive")
        episode_id = store.start_episode(
            environment="synthetic",
            seed_role="search",
            seed=3,
            policy_revision="p0",
            regime={"sticky": 0.25},
        )
        builder = BeliefStateBuilder()
        builder.update(observation(0), None)
        event = Event("goal", "pickup", 1)
        belief = builder.update(observation(1, 24), "RIGHT", reward=1, events=(event,))
        store.append_step(
            episode_id,
            belief,
            requested_action="RIGHT",
            reward=1,
            terminated=False,
            truncated=False,
            events=(event,),
        )
        store.end_episode(episode_id, outcome="guard", episode_return=1, steps=1)
        episode = store.fetch_episode(episode_id)
        assert episode["episode"]["episode_return"] == 1
        assert episode["steps"][0]["belief"]["task_memory"]["goal:pickup"] == 1
        assert episode["events"][0]["name"] == "pickup"


def test_failure_miner_detects_stall_death_and_mismatch() -> None:
    config = FailureMinerConfig(stall_window=4, stall_path_length=1, action_mismatch_window=3)
    miner = FailureMiner(config)
    builder = BeliefStateBuilder()
    belief = builder.update(observation(0), None)
    kinds = []
    for step in range(1, 6):
        belief = builder.update(observation(step), "RIGHT")
        events = (Event("failure", "life_loss", step),) if step == 5 else ()
        failures = miner.observe(
            episode_id="episode",
            belief=belief,
            events=events,
            policy_revision="p0",
        )
        kinds.extend(item.kind for item in failures)
    assert "stall" in kinds
    assert "death" in kinds
    assert "action_effect_mismatch" in kinds


def test_failure_clustering_separates_semantic_regimes() -> None:
    rows = [
        FailureEvidence("e1", 1, "death", "a", "room", "p", x=10, y=10),
        FailureEvidence("e2", 2, "death", "b", "room", "p", x=11, y=10),
        FailureEvidence("e3", 3, "stall", "c", "room", "p", x=10, y=10),
    ]
    clustered = cluster_failures(rows)
    assert clustered[0].cluster_id == clustered[1].cluster_id
    assert clustered[0].cluster_id != clustered[2].cluster_id
