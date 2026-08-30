from __future__ import annotations

from pathlib import Path

import pytest

from seaquest_experiment.audit_artifact import audit
from seaquest_experiment.contracts import (
    ObjectObservation,
    PolicyObservation,
    RegimeLabel,
)
from seaquest_experiment.counterexamples import (
    Counterexample,
    CounterexampleStore,
)
from seaquest_experiment.metrics import (
    EpisodeMetrics,
    distillation_retention,
    qualify_teacher,
    summarize,
)
from seaquest_experiment.object_env import (
    ArtifactEnvironment,
    SearchEnvironment,
)
from seaquest_experiment.seeds import (
    is_complete_panel,
    validate_seed_subset,
)
from seaquest_experiment.temporal import (
    TemporalStateBuilder,
)


def observation(step: int, player_x: float) -> PolicyObservation:
    return PolicyObservation(
        objects=(
            ObjectObservation("Player", player_x, 50, 16, 11, False),
            ObjectObservation("Diver", 120, 70, 8, 11, False),
        ),
        episode_step=step,
    )


def test_temporal_layer_tracks_velocity_and_infers_effect() -> None:
    tracker = TemporalStateBuilder()
    tracker.update(observation(0, 50), None)
    belief = tracker.update(observation(1, 58), "RIGHT")
    player = next(
        track for track in belief["tracks"] if track["category"] == "Player"
    )
    assert player["vx"] > 0
    assert (
        belief["action_effect_belief"]["requested_effect"]
        > belief["action_effect_belief"]["previous_effect"]
    )


def test_artifact_class_has_no_clone_capability() -> None:
    assert not hasattr(ArtifactEnvironment, "clone_state")
    assert not hasattr(ArtifactEnvironment, "restore_state")
    assert hasattr(SearchEnvironment, "clone_state")
    assert hasattr(SearchEnvironment, "restore_state")


def test_regime_rejects_clone_eligible_claim() -> None:
    with pytest.raises(ValueError):
        RegimeLabel(
            clone_mode="online_teacher",
            seed_role="held_out",
            seeds=(1,),
            artifact_eligible=True,
        )


def test_metrics_require_exact_regime_seeds() -> None:
    episodes = [
        EpisodeMetrics(1, 10, 100, "terminated"),
        EpisodeMetrics(2, 30, 200, "terminated", catastrophe=True),
    ]
    summary = summarize(
        episodes,
        RegimeLabel("none", "held_out", (1, 2), artifact_eligible=True),
    )
    assert summary["return"]["median"] == 20
    assert summary["catastrophe_rate"] == 0.5


def test_retention_reports_absolute_and_relative_gap() -> None:
    result = distillation_retention(100, 2100, 600)
    assert result["teacher_artifact_loss"] == 1500
    assert result["artifact_gain"] == 500
    assert result["retained_fraction"] == 0.25


def result_panel(
    *,
    clone_mode: str,
    returns: tuple[float, float],
    deliveries: int,
    catastrophe_rate: float,
    outcomes: dict[str, int] | None = None,
) -> dict:
    return {
        "regime": {
            "clone_mode": clone_mode,
            "seed_role": "search",
            "seeds": [10, 11],
        },
        "return": {"iqm": sum(returns) / len(returns)},
        "goal_counts": {"task_goal": deliveries},
        "catastrophe_rate": catastrophe_rate,
        "outcomes": outcomes or {"terminated": 2},
    }


def test_teacher_qualification_requires_gain_and_capability() -> None:
    parent = result_panel(
        clone_mode="none",
        returns=(100, 120),
        deliveries=2,
        catastrophe_rate=0.5,
    )
    weak_teacher = result_panel(
        clone_mode="online_teacher",
        returns=(80, 100),
        deliveries=1,
        catastrophe_rate=0.75,
    )
    strong_teacher = result_panel(
        clone_mode="online_teacher",
        returns=(300, 400),
        deliveries=5,
        catastrophe_rate=0.0,
    )
    assert not qualify_teacher(parent, weak_teacher)["qualified"]
    assert qualify_teacher(
        parent,
        strong_teacher,
        minimum_primary_gain=100,
    )["qualified"]


def test_teacher_qualification_rejects_censored_panel() -> None:
    parent = result_panel(
        clone_mode="none",
        returns=(100, 120),
        deliveries=2,
        catastrophe_rate=0.5,
    )
    censored_teacher = result_panel(
        clone_mode="online_teacher",
        returns=(300, 400),
        deliveries=5,
        catastrophe_rate=0.0,
        outcomes={"guard": 2},
    )
    qualification = qualify_teacher(parent, censored_teacher)
    assert not qualification["qualified"]
    assert qualification["unexpected_outcomes"] == ["guard"]


def test_counterexample_escalation_after_three_attempts(tmp_path: Path) -> None:
    with CounterexampleStore(tmp_path / "evidence.sqlite3") as store:
        store.add(Counterexample("episode", 10, "stall", "post_goal_stall", "r0", {}))
        for index in range(3):
            store.record_attempt(
                revision=f"r{index + 1}",
                parent_revision=f"r{index}",
                signature="post_goal_stall",
                operator="structural_repair",
                hypothesis="bounded test",
                predicted_change="resume goal progress",
                result={"improved": False},
            )
        assert store.should_escalate("post_goal_stall")


def test_artifact_audit_detects_forbidden_capability(tmp_path: Path) -> None:
    safe = tmp_path / "safe.py"
    safe.write_text("def act(state):\n    return 0\n")
    unsafe = tmp_path / "unsafe.py"
    unsafe.write_text("def act(env):\n    return env.clone_state()\n")
    assert audit(safe) == []
    assert "forbidden attribute clone_state" in audit(unsafe)[0]


def test_seed_roles_are_frozen() -> None:
    validate_seed_subset("search", (10, 12))
    assert not is_complete_panel("held_out", (100,))
    assert is_complete_panel("held_out", tuple(range(1000, 1020)))
    with pytest.raises(ValueError):
        validate_seed_subset("search", (100,))
    with pytest.raises(ValueError):
        validate_seed_subset("held_out", (100,))
