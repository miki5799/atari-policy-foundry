from __future__ import annotations

from typing import Any, Mapping

import pytest

from experiments.agentic_policy_lab import (
    BoolHole,
    ChoiceHole,
    EpisodeEvent,
    EpisodeResult,
    EvaluationRunner,
    ExperimentRegistry,
    FidelityStage,
    Grounder,
    IntHole,
    Outcome,
    RealHole,
    RobustObjective,
    SeedPanels,
    SeedRole,
    Sketch,
    build_evidence_packet,
)


def make_sketch(build=lambda values: dict(values)):
    return Sketch(
        "test_policy",
        {
            "gain": RealHole(0.0, 1.0, 0.1),
            "memory": IntHole(1, 4, 4),
            "mode": ChoiceHole(("safe", "fast"), "safe"),
            "enabled": BoolHole(True),
        },
        build,
        revision="test-1",
    )


def test_typed_sketch_is_canonical_and_strict():
    first = make_sketch()
    second = Sketch(
        "test_policy",
        dict(reversed(list(first.holes.items()))),
        lambda values: values,
        revision="test-1",
    )

    assert first.sketch_hash == second.sketch_hash
    assert first.decode_unit([1.0, 0.0, 0.99, 0.0]) == second.decode_unit(
        [1.0, 0.0, 0.99, 0.0]
    )
    assert first.configuration_hash(first.defaults) == first.configuration_hash(
        dict(reversed(list(first.defaults.items())))
    )
    assert first.decode_unit([1.0, 0.0, 0.99, 0.0]) == {
        "enabled": True,
        "gain": 0.0,
        "memory": 4,
        "mode": "safe",
    }
    with pytest.raises(ValueError, match="missing"):
        first.materialize({"gain": 0.5})
    with pytest.raises(TypeError):
        first.materialize({**first.defaults, "memory": 2.0})
    with pytest.raises(ValueError):
        RealHole(1.0, 1.0, 1.0)


def test_policy_builder_receives_only_declared_values():
    received = []

    def build(values: Mapping[str, Any]):
        received.append(dict(values))
        return object()

    sketch = make_sketch(build)
    sketch.materialize(sketch.defaults)

    assert received == [sketch.defaults]
    assert "seed" not in received[0]
    assert "seed_role" not in received[0]


def test_registry_and_runner_are_idempotent_and_validation_is_gated(tmp_path):
    calls = []
    sketch = make_sketch()

    def episode(policy, seed, max_steps):
        calls.append((seed, max_steps, policy["gain"]))
        return EpisodeResult(
            seed=seed,
            episode_return=seed + policy["gain"],
            steps=max_steps or 5,
            outcome=Outcome.GUARD if max_steps else Outcome.TERMINATED,
            metrics={"coverage": 0.5},
            events=(EpisodeEvent("collision", 2, failure=True),),
        )

    with ExperimentRegistry(tmp_path / "runs.sqlite3") as registry:
        runner = EvaluationRunner(
            registry,
            evaluator_id="unit-evaluator-v1",
            episode_function=episode,
            target_dynamics={"sticky": 0.25},
            seed_panels=SeedPanels(
                search=(1, 2), validation=(99,), regression=(100,)
            ),
        )
        first = runner.evaluate(
            sketch,
            sketch.defaults,
            seeds=(1, 2),
            seed_role=SeedRole.SEARCH,
            stage="short",
            max_steps=3,
        )
        second = runner.evaluate(
            sketch,
            sketch.defaults,
            seeds=(1, 2),
            seed_role=SeedRole.SEARCH,
            stage="short",
            max_steps=3,
        )
        assert first.cache_hit is False
        assert second.cache_hit is True
        assert calls == [(1, 3, 0.1), (2, 3, 0.1)]
        assert registry.table_counts() == {
            "sketches": 1,
            "configurations": 1,
            "runs": 1,
            "episodes": 2,
            "events": 2,
        }
        with pytest.raises(PermissionError):
            runner.evaluate(
                sketch,
                sketch.defaults,
                seeds=(99,),
                seed_role=SeedRole.VALIDATION,
                stage="held-out",
                max_steps=None,
            )


def test_grounder_improves_a_noisy_mixed_sketch_and_writes_evidence(tmp_path):
    def build(values):
        return dict(values)

    sketch = Sketch(
        "noisy_bowl",
        {
            "x": RealHole(0.0, 1.0, 0.0),
            "steps": IntHole(1, 4, 4),
            "use_offset": BoolHole(False),
        },
        build,
    )

    def episode(policy, seed, max_steps):
        offset = 0.1 if policy["use_offset"] else 0.0
        score = (
            20.0
            - 80.0 * (policy["x"] + offset - 0.72) ** 2
            - 2.0 * abs(policy["steps"] - 2)
            + (seed % 3 - 1) * 0.2
        )
        failure = score < 5.0
        return EpisodeResult(
            seed=seed,
            episode_return=score,
            steps=max_steps or 10,
            outcome=Outcome.TERMINATED,
            metrics={"coverage": min(1.0, policy["x"] + 0.2)},
            events=(
                (EpisodeEvent("miss", 4, failure=True),) if failure else ()
            ),
        )

    objective = RobustObjective(
        tail_quantile=0.25,
        tail_weight=0.5,
        catastrophe_floor=5.0,
        catastrophe_penalty=5.0,
    )
    with ExperimentRegistry(tmp_path / "search.sqlite3") as registry:
        runner = EvaluationRunner(
            registry,
            evaluator_id="noisy-bowl-v1",
            episode_function=episode,
            target_dynamics={"noise": "seeded"},
            seed_panels=SeedPanels(search=(0, 1, 10, 11, 12, 13)),
        )
        search = Grounder(runner, objective=objective).run(
            sketch,
            stages=(
                FidelityStage("cheap", (0, 1), 5, keep_fraction=0.4),
                FidelityStage("full", (10, 11, 12, 13), None),
            ),
            candidate_budget=12,
            seed=4,
        )
        packet = build_evidence_packet(search, catastrophe_floor=5.0)
        json_path, markdown_path = packet.write(tmp_path / "packet")

    baseline = search.baseline.evaluations[0].summary.utility
    best_common = max(
        candidate.evaluations[0].summary.utility for candidate in search.candidates
    )
    assert best_common > baseline + 10.0
    assert len(search.candidates) == 12
    assert 1 <= len(search.finalists) < len(search.candidates)
    assert search.baseline in search.finalists
    assert search.best.latest.summary.episode_count == 4
    assert json_path.is_file()
    assert "Structural revision contract" in markdown_path.read_text()
    assert set(packet.frontiers) == {"robust", "safety", "coverage", "opportunity"}


def test_grounding_rejects_validation_and_regression_stages():
    with pytest.raises(ValueError, match="only search or diagnostic"):
        FidelityStage("invalid", (1,), None, seed_role=SeedRole.VALIDATION)
    with pytest.raises(ValueError, match="only search or diagnostic"):
        FidelityStage("invalid", (1,), None, seed_role=SeedRole.REGRESSION)
    with pytest.raises(ValueError, match="both search and validation"):
        SeedPanels(search=(1,), validation=(1,))


def test_persistent_failure_and_flat_grounding_trigger_structural_revision(tmp_path):
    sketch = Sketch(
        "saturated",
        {"irrelevant_threshold": RealHole(0.0, 1.0, 0.5)},
        lambda values: dict(values),
    )

    def episode(_policy, seed, max_steps):
        return EpisodeResult(
            seed=seed,
            episode_return=0.0,
            steps=max_steps or 1,
            outcome=Outcome.TERMINATED,
            events=(EpisodeEvent("unavoidable_collision", 0, failure=True),),
        )

    with ExperimentRegistry(tmp_path / "plateau.sqlite3") as registry:
        runner = EvaluationRunner(
            registry,
            evaluator_id="saturated-v1",
            episode_function=episode,
            target_dynamics={},
            seed_panels=SeedPanels(search=(1, 2)),
        )
        search = Grounder(runner, objective=RobustObjective()).run(
            sketch,
            stages=(FidelityStage("full", (1, 2), None),),
            candidate_budget=8,
            seed=3,
        )
    packet = build_evidence_packet(search, catastrophe_floor=None)

    assert packet.plateau.plateau is True
    assert "new sketch revision" in packet.plateau.recommendation
    assert packet.failure_clusters[0].signature == "event:unavoidable_collision"


def test_evidence_rejects_a_nonpredictive_cheap_fidelity(tmp_path):
    sketch = Sketch(
        "horizon_trap",
        {"aggression": RealHole(0.0, 1.0, 0.5)},
        lambda values: dict(values),
    )

    def episode(policy, seed, max_steps):
        early = max_steps is not None
        score = 10.0 * policy["aggression"] * (1.0 if early else -1.0)
        return EpisodeResult(
            seed=seed,
            episode_return=score,
            steps=max_steps or 10,
            outcome=Outcome.GUARD if early else Outcome.TERMINATED,
        )

    with ExperimentRegistry(tmp_path / "fidelity.sqlite3") as registry:
        runner = EvaluationRunner(
            registry,
            evaluator_id="horizon-trap-v1",
            episode_function=episode,
            target_dynamics={},
            seed_panels=SeedPanels(diagnostic=(1, 2), search=(3, 4)),
        )
        search = Grounder(runner, objective=RobustObjective()).run(
            sketch,
            stages=(
                FidelityStage(
                    "early",
                    (1, 2),
                    5,
                    keep_fraction=0.5,
                    seed_role=SeedRole.DIAGNOSTIC,
                ),
                FidelityStage("complete", (3, 4), None),
            ),
            candidate_budget=8,
            seed=5,
        )
    packet = build_evidence_packet(search, catastrophe_floor=None)

    transfer = packet.fidelity_transfer[0]
    assert transfer.utility_rank_correlation == pytest.approx(-1.0)
    assert transfer.reliable is False
    assert "Do not spend more search budget" in packet.plateau.recommendation
