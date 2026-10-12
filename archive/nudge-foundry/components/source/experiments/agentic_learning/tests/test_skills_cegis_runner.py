from __future__ import annotations

import pytest

from experiments.agentic_learning.belief import BeliefStateBuilder
from experiments.agentic_learning.cegis import CEGISController, Candidate, Evaluation
from experiments.agentic_learning.regression import RegressionSuite, case_from_belief
from experiments.agentic_learning.runner import InstrumentedRunner
from experiments.agentic_learning.skills import (
    LocationGraph,
    OptionInducer,
    SkillExecution,
    SkillTraceStep,
)
from experiments.agentic_learning.store import ExperienceStore
from experiments.agentic_learning.types import Event, ObjectObservation, PolicyObservation, StepTransition
from experiments.agentic_learning.world_model import LocalWorldModel, TrajectoryPlanner


def observation(step: int, x: float, *, marker: bool = False) -> PolicyObservation:
    objects = [ObjectObservation("Player", x, 50, 8, 8)]
    if marker:
        objects.append(ObjectObservation("Marker", 100, 40, 8, 8))
    return PolicyObservation(tuple(objects), step)


def make_beliefs():
    builder = BeliefStateBuilder()
    return [
        builder.update(observation(0, 10), None),
        builder.update(observation(1, 20), "RIGHT"),
        builder.update(observation(2, 30), "RIGHT"),
        builder.update(observation(3, 40), "RIGHT"),
    ]


def test_macro_is_induced_as_visual_closed_loop_option() -> None:
    beliefs = make_beliefs()
    trace = [
        SkillTraceStep(belief, "LEFT" if index == 3 else "RIGHT", index / 3)
        for index, belief in enumerate(beliefs)
    ]
    option = OptionInducer(checkpoint_spacing=1, tolerance=6).induce("cross", [trace])
    assert option.checkpoints[-1].tolerance == 3
    controller = option.new_controller()
    assert controller.act(beliefs[0]) == "RIGHT"
    controller.act(beliefs[2])
    assert controller.index >= 2
    controller.act(beliefs[-1])
    assert controller.status(beliefs[-1]) == "succeeded"


def test_location_graph_prefers_observed_successful_route() -> None:
    graph = LocationGraph()
    graph.record(SkillExecution("a", 0, 10, "s0", "s1", True, "done", 1))
    graph.record(SkillExecution("b", 10, 20, "s1", "s2", True, "done", 1))
    graph.record(SkillExecution("risky", 0, 2, "s0", "s2", False, "death", 0))
    assert graph.plan("s0", "s2") == ["a", "b"]


def candidate(revision: str, *, family: str = "threshold", representation: str = "objects"):
    return Candidate(
        revision=revision,
        parent_revision=None,
        counterexample_signature="stall:x",
        strategy_family=family,
        representation=representation,
        hypothesis="This change restores progress.",
        predicted_effect="More goal events.",
        falsification="Reject if goal count does not rise.",
    )


def test_cegis_requires_structural_change_after_three_failed_variants() -> None:
    controller = CEGISController()
    failed = Evaluation(0, 0, 1)
    for index in range(3):
        item = candidate(f"p{index}")
        controller.propose(item)
        controller.observe(item, failed, improved=False)
    with pytest.raises(ValueError):
        controller.propose(candidate("p3"))
    controller.propose(candidate("p4", family="world_model"))


def test_cegis_escalation_survives_process_restart(tmp_path) -> None:
    with ExperienceStore(tmp_path / "cegis.sqlite3") as store:
        for index in range(3):
            item = candidate(f"stored-{index}")
            first_process = CEGISController(store=store)
            first_process.propose(item)
            first_process.observe(item, Evaluation(0, 0, 1), improved=False)
        restarted = CEGISController(store=store)
        with pytest.raises(ValueError):
            restarted.propose(candidate("still-local"))
        restarted.propose(candidate("structural", family="world_model"))


def test_four_archives_keep_different_useful_policies() -> None:
    controller = CEGISController()
    fast = candidate("fast", family="planner")
    safe = candidate("safe", family="option")
    controller.propose(fast)
    controller.observe(
        fast,
        Evaluation(100, 100, 0.5, frozenset({"door"}), 10),
        improved=True,
    )
    controller.propose(safe)
    controller.observe(
        safe,
        Evaluation(60, 60, 0.0, frozenset({"survive"}), 5),
        improved=True,
    )
    assert controller.archive.return_incumbent == "fast"
    assert controller.archive.safety_incumbent == "safe"
    assert controller.archive.capability_frontier == {"fast", "safe"}
    assert len(controller.archive.diversity) == 2


class FakeEnvironment:
    action_meanings = ("NOOP", "RIGHT")

    def reset(self, seed=None):
        self.step_index = 0
        return observation(0, 0)

    def step(self, action):
        self.step_index += 1
        return StepTransition(
            observation(self.step_index, 4 * self.step_index),
            reward=1 if self.step_index == 3 else 0,
            terminated=self.step_index == 4,
            truncated=False,
        )


class RightPolicy:
    def reset(self):
        pass

    def act(self, belief):
        return "RIGHT"


def test_instrumented_runner_and_regression_suite(tmp_path) -> None:
    with ExperienceStore(tmp_path / "run.sqlite3") as store:
        store.register_policy("p0", representation="program", strategy_family="closed_loop")
        runner = InstrumentedRunner(environment_name="fake", store=store)
        result = runner.run_episode(
            environment=FakeEnvironment(),
            policy=RightPolicy(),
            policy_revision="p0",
            seed_role="search",
            seed=1,
            max_steps=10,
        )
        assert result.episode_return == 1
        assert result.outcome == "terminated"
        assert len(store.fetch_episode(result.episode_id)["steps"]) == 4
        assert "local_world_model" in store.fetch_episode(result.episode_id)["models"]
        assert result.world_model["motion"]["Player|RIGHT"]["mean_x"] > 0
        suite = RegressionSuite([
            case_from_belief("move", result.final_belief, allowed_actions=("RIGHT",))
        ])
        assert suite.run(RightPolicy)[0].passed


def test_local_world_model_learns_motion_risk_and_supports_planning() -> None:
    builder = BeliefStateBuilder()

    def state(step, player_x, enemy_x, action=None):
        return builder.update(
            PolicyObservation(
                (
                    ObjectObservation("Player", player_x, 50, 8, 8),
                    ObjectObservation("Enemy", enemy_x, 50, 8, 8),
                    ObjectObservation("Score", player_x, 50, 8, 8, hud=True),
                ),
                step,
            ),
            action,
        )

    initial = state(0, 0, 24)
    moved_right = state(1, 4, 22, "RIGHT")
    near_failure = state(2, 8, 20, "RIGHT")
    moved_left = state(3, 4, 18, "LEFT")

    model = LocalWorldModel()
    model.observe(initial, moved_right, requested_action="RIGHT")
    model.observe(
        moved_right,
        near_failure,
        requested_action="RIGHT",
        events=(Event("failure", "collision", 2),),
    )
    model.observe(near_failure, moved_left, requested_action="LEFT")

    right = model.predict(moved_left, "RIGHT")
    assert right.tracks[0].vx > 0
    assert 0 < right.collision_risk < 1
    planner = TrajectoryPlanner(model, horizon=2, risk_weight=0)
    action, diagnostics = planner.choose(
        moved_left,
        ("LEFT", "RIGHT"),
        lambda prediction: prediction.tracks[0].x,
    )
    assert action == "RIGHT"
    assert diagnostics["evaluated_sequences"] == 4
