from __future__ import annotations

from experiments.agentic_learning.belief import BeliefStateBuilder
from experiments.agentic_learning.cegis import CEGISController
from experiments.agentic_learning.metrics import (
    collect_episode_metrics,
    compression_metrics,
    summarize_panel,
)
from experiments.agentic_learning.store import ExperienceStore
from experiments.agentic_learning.types import Event, ObjectObservation, PolicyObservation


def belief(step: int, reward: float = 0, events=()):
    builder = BeliefStateBuilder()
    builder.update(
        PolicyObservation((ObjectObservation("Player", 0, 0, 8, 8),), 0),
        None,
    )
    return builder.update(
        PolicyObservation((ObjectObservation("Player", 4, 0, 8, 8),), step),
        "RIGHT",
        reward=reward,
        events=events,
    )


def test_panel_metrics_and_counterexample_priority_close_the_loop(tmp_path) -> None:
    with ExperienceStore(tmp_path / "metrics.sqlite3") as store:
        store.register_policy("p0", representation="program", strategy_family="reactive")
        first = store.start_episode(
            environment="fake",
            seed_role="search",
            seed=1,
            policy_revision="p0",
            regime={"decision_limit": 100},
        )
        goal = Event("goal", "delivery", 50, value=1)
        state = belief(50, reward=10, events=(goal,))
        store.append_step(
            first,
            state,
            requested_action="RIGHT",
            reward=10,
            terminated=False,
            truncated=False,
            events=(goal,),
        )
        store.end_episode(first, outcome="guard", episode_return=10, steps=50)
        store.add_counterexample(
            episode_id=first,
            step=50,
            kind="stall",
            signature="stall:one",
            policy_revision="p0",
            evidence={},
        )

        second = store.start_episode(
            environment="fake",
            seed_role="held_out",
            seed=2,
            policy_revision="p0",
            regime={"decision_limit": 100},
        )
        state = belief(20)
        store.append_step(
            second,
            state,
            requested_action="RIGHT",
            reward=0,
            terminated=True,
            truncated=False,
        )
        store.end_episode(second, outcome="terminated", episode_return=0, steps=20)
        store.add_counterexample(
            episode_id=second,
            step=20,
            kind="death",
            signature="death:one",
            policy_revision="p0",
            evidence={},
        )
        store.recluster_counterexamples()

        rows = collect_episode_metrics(store, policy_revision="p0")
        panel = summarize_panel(rows)
        assert panel.n == 2
        assert panel.median_return == 5
        assert panel.lower_quantile_return == 0
        assert panel.catastrophe_rate == 0.5
        assert panel.goal_counts == {"delivery": 1}
        assert CEGISController(store=store).select_counterexample().kind == "death"
        goal_catastrophes = collect_episode_metrics(
            store,
            policy_revision="p0",
            required_goal_for_noncatastrophe="delivery",
        )
        assert [row.catastrophe for row in goal_catastrophes] == [False, True]


def test_teacher_labels_are_machine_readable_and_idempotent(tmp_path) -> None:
    with ExperienceStore(tmp_path / "teacher.sqlite3") as store:
        for _ in range(2):
            store.record_teacher_label(
                dataset_id="dagger-v1",
                seed=7,
                round_index=1,
                step=12,
                student_revision="p0",
                student_action="LEFT",
                teacher_action="RIGHT",
                margin=2.5,
                action_values={"LEFT": 1, "RIGHT": 3.5},
                belief={"scene_id": "room"},
                diagnostics={"cached": False},
            )
        rows = store.fetch_teacher_labels(dataset_id="dagger-v1")
        assert len(rows) == 1
        assert rows[0]["teacher_action"] == "RIGHT"
        assert rows[0]["action_values"]["RIGHT"] == 3.5


def test_compression_metrics_measure_marginal_concept_growth() -> None:
    metrics = compression_metrics(
        concepts=12,
        solved_regimes=8,
        explicit_exceptions=2,
        previous=(10, 4),
    )
    assert metrics.concepts_per_regime == 1.5
    assert metrics.exceptions_per_regime == 0.25
    assert metrics.marginal_concepts_per_regime == 0.5
