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
    with pytest.raises(ValueError):
        validate_seed_subset("search", (100,))
