"""Ground the RGB/history-only Pitfall capability frontier.

The source policy already contains a substantial visual state machine.  This
adapter deliberately searches only option boundaries that have a causal
interpretation across several obstacle regimes.  It never reads emulator state,
seed identity, source artifacts, or semantic environment information.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, Mapping

from .evaluation import EvaluationRunner
from .evidence import build_evidence_packet
from .objective import RobustObjective
from .records import EpisodeEvent, EpisodeResult, Outcome, SeedPanels, SeedRole
from .registry import ExperimentRegistry
from .search import FidelityStage, Grounder
from .sketch import ChoiceHole, IntHole, Sketch


DEFAULT_WORKSPACE = Path(
    "/Users/mikaelhailu/dev/atari_discovery_suite_new_envs/pitfall"
)


def _load_module(name: str, path: Path) -> ModuleType:
    specification = importlib.util.spec_from_file_location(name, path)
    if specification is None or specification.loader is None:
        raise ImportError(f"cannot load module from {path}")
    module = importlib.util.module_from_spec(specification)
    sys.modules[name] = module
    try:
        specification.loader.exec_module(module)
    except Exception:
        sys.modules.pop(name, None)
        raise
    return module


def _source_digest(paths: tuple[Path, ...]) -> str:
    digest = hashlib.sha256()
    for path in paths:
        digest.update(path.name.encode("utf-8"))
        digest.update(path.read_bytes())
    return digest.hexdigest()[:12]


class PitfallAdapter:
    """Bind the exact external controller to a compact semantic sketch."""

    def __init__(self, workspace: Path) -> None:
        self.workspace = workspace.resolve()
        policy_path = self.workspace / "policy.py"
        environment_path = self.workspace / "environment.py"
        if not policy_path.is_file() or not environment_path.is_file():
            raise FileNotFoundError(
                f"Pitfall workspace lacks policy.py or environment.py: {workspace}"
            )
        self.source_digest = _source_digest((policy_path, environment_path))
        self.policy_module = _load_module(
            f"pitfall_policy_{self.source_digest}", policy_path
        )
        self.environment_module = _load_module(
            f"pitfall_environment_{self.source_digest}", environment_path
        )

    def sketch(self) -> Sketch[Any]:
        def build(values: Mapping[str, Any]) -> Any:
            return self.policy_module.VisionPolicy(
                period=values["jump_period"],
                release_x=float(values["vine_release_x"]),
                wide_stage_x=float(values["vine_stage_x"]),
                wide_tip_x=values["vine_tip_x"],
                wide_hold_action=values["vine_cross_action"],
                blue_stage_x=float(values["croc_stage_x"]),
                croc_wait_limit=values["croc_wait_limit"],
                croc_pulse_period=values["croc_jump_period"],
            )

        return Sketch(
            name="pitfall_visual_option_boundaries",
            revision=f"source-{self.source_digest}-semantic-v1",
            description=(
                "RGB/history controller with jointly grounded locomotion, vine "
                "rendezvous/release, and no-vine crocodile-crossing options."
            ),
            holes={
                "jump_period": IntHole(
                    7,
                    10,
                    8,
                    description=(
                        "Fire-edge cadence used by locomotion and timed-pit crossing."
                    ),
                ),
                "vine_release_x": IntHole(
                    49,
                    53,
                    51,
                    description="Leftward swing position at which DOWNLEFT releases.",
                ),
                "vine_stage_x": IntHole(
                    115,
                    123,
                    119,
                    description="Visual rendezvous point before a vine-bearing gap.",
                ),
                "vine_tip_x": IntHole(
                    94,
                    106,
                    100,
                    description="Minimum visible vine-tip reach before launch.",
                ),
                "vine_cross_action": ChoiceHole(
                    ("LEFTFIRE", "LEFT"),
                    "LEFTFIRE",
                    description=(
                        "Sustain the catch jump or release fire while crossing a "
                        "vine-bearing gap."
                    ),
                ),
                "croc_stage_x": IntHole(
                    113,
                    119,
                    115,
                    description="Staging position for a no-vine blue pond.",
                ),
                "croc_wait_limit": IntHole(
                    40,
                    80,
                    60,
                    description="Maximum wait for a favorable crocodile phase.",
                ),
                "croc_jump_period": IntHole(
                    8,
                    10,
                    9,
                    description="Jump cadence during the committed crocodile option.",
                ),
            },
            build=build,
        )

    def episode(
        self, policy: Any, seed: int, max_steps: int | None
    ) -> EpisodeResult:
        limit = max_steps or int(self.environment_module.TARGET_MAX_POLICY_STEPS)
        policy.reset()
        total_reward = 0.0
        events: list[EpisodeEvent] = []
        outcome = Outcome.GUARD
        steps = 0
        reward = 0.0
        max_scene = 0
        prior_scene = 0
        prior_timed = 0
        prior_treasure_walk = 0
        positive_rewards = 0
        treasure_rewards = 0
        deductions = 0

        with self.environment_module.PitfallEnv(seed=seed) as environment:
            observation = environment.reset()
            for steps in range(1, limit + 1):
                action = policy.act(observation.pixels, reward)
                current_scene = int(policy.surface_scene)
                max_scene = max(max_scene, current_scene)
                if current_scene > prior_scene:
                    events.append(
                        EpisodeEvent(
                            "surface_scene_progress",
                            steps,
                            value=float(current_scene),
                        )
                    )
                    prior_scene = current_scene
                current_timed = int(policy.timed_pit_crossings)
                if current_timed > prior_timed:
                    events.append(
                        EpisodeEvent(
                            "timed_pit_crossing",
                            steps,
                            value=float(current_timed),
                        )
                    )
                    prior_timed = current_timed
                current_treasure_walk = int(policy.treasure_walk_steps)
                if current_treasure_walk > prior_treasure_walk:
                    events.append(EpisodeEvent("treasure_approach", steps))
                    prior_treasure_walk = current_treasure_walk

                transition = environment.step(action)
                reward = float(transition.reward)
                total_reward += reward
                if reward > 0.0:
                    positive_rewards += 1
                    # Pitfall's ordinary treasure values are thousands of points;
                    # keep this native reward observation separate from the score.
                    if reward >= 1_000.0:
                        treasure_rewards += 1
                        events.append(
                            EpisodeEvent("treasure_reward", steps, value=reward)
                        )
                    else:
                        events.append(
                            EpisodeEvent("positive_reward", steps, value=reward)
                        )
                elif reward < 0.0:
                    deductions += 1
                    events.append(
                        EpisodeEvent(
                            "score_deduction",
                            steps,
                            failure=True,
                            value=reward,
                            details={"surface_scene": current_scene},
                        )
                    )
                observation = transition.observation
                if transition.terminated:
                    outcome = Outcome.TERMINATED
                    break
                if transition.truncated:
                    outcome = Outcome.TRUNCATED
                    break

        max_scene = max(max_scene, int(policy.surface_scene))
        if outcome is Outcome.TERMINATED:
            events.append(
                EpisodeEvent(
                    "natural_death",
                    steps,
                    failure=True,
                    details={
                        "surface_scene": max_scene,
                        "timed_crossings": int(policy.timed_pit_crossings),
                    },
                )
            )
        return EpisodeResult(
            seed=seed,
            episode_return=total_reward,
            steps=steps,
            outcome=outcome,
            metrics={
                "coverage": min(max_scene, 60) / 60.0,
                "max_surface_scene": max_scene,
                "timed_pit_crossings": int(policy.timed_pit_crossings),
                "treasure_rewards": treasure_rewards,
                "treasure_approach_steps": int(policy.treasure_walk_steps),
                "vine_releases": int(policy.release_count),
                "gap_jumps": int(policy.gap_jumps),
                "wide_gap_jumps": int(policy.wide_gap_jumps),
                "positive_reward_events": positive_rewards,
                "deduction_events": deductions,
            },
            events=tuple(events),
        )


def _mean_metrics(episodes: tuple[EpisodeResult, ...]) -> dict[str, float]:
    names = sorted({name for episode in episodes for name in episode.metrics})
    return {
        name: sum(float(episode.metrics.get(name, 0.0)) for episode in episodes)
        / len(episodes)
        for name in names
    }


def run_pipeline(
    *,
    workspace: Path,
    output: Path,
    candidate_budget: int,
    search_seed: int,
    workers: int,
) -> dict[str, Any]:
    adapter = PitfallAdapter(workspace)
    sketch = adapter.sketch()
    output.mkdir(parents=True, exist_ok=True)
    panels = SeedPanels(
        diagnostic=(610, 611),
        search=(620, 621),
        validation=(720, 721, 722, 723, 724),
        regression=(820, 821, 822, 823, 824),
    )
    objective = RobustObjective(
        tail_quantile=0.25,
        tail_weight=0.50,
        catastrophe_floor=6_000.0,
        catastrophe_penalty=1_000.0,
        guard_penalty=100.0,
    )
    with ExperimentRegistry(output / "runs.sqlite3") as registry:
        evaluator = EvaluationRunner(
            registry,
            evaluator_id=f"pitfall-rgb-{adapter.source_digest}-semantic-v1",
            episode_function=adapter.episode,
            target_dynamics={
                "environment": "ALE/Pitfall-v5",
                "frameskip": 4,
                "repeat_action_probability": 0.25,
                "policy_source_digest": adapter.source_digest,
            },
            seed_panels=panels,
            max_workers=workers,
        )
        search = Grounder(evaluator, objective=objective).run(
            sketch,
            stages=(
                FidelityStage(
                    "route-prefix-3500",
                    seeds=panels.diagnostic,
                    max_steps=3_500,
                    keep_fraction=0.30,
                    seed_role=SeedRole.DIAGNOSTIC,
                ),
                FidelityStage(
                    "complete-search",
                    seeds=panels.search,
                    max_steps=None,
                    seed_role=SeedRole.SEARCH,
                ),
            ),
            candidate_budget=candidate_budget,
            seed=search_seed,
        )
        packet = build_evidence_packet(search, catastrophe_floor=6_000.0)
        evidence_json, evidence_markdown = packet.write(output)
        result_path = output / "result.json"
        result_path.write_text(
            json.dumps(search.as_dict(), indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

        # The winning Sobol point differs from the source frontier in only
        # three values.  Same-panel removals tell us whether this is an elegant
        # local grounding or an uninterpretable high-order coincidence.
        best_configuration = dict(search.best.configuration)
        ablation_configurations = {
            "croc_stage_only": {
                **sketch.defaults,
                "croc_stage_x": best_configuration["croc_stage_x"],
            },
            "vine_stage_only": {
                **sketch.defaults,
                "vine_stage_x": best_configuration["vine_stage_x"],
            },
            "wait_limit_only": {
                **sketch.defaults,
                "croc_wait_limit": best_configuration["croc_wait_limit"],
            },
            "both_stage_positions": {
                **sketch.defaults,
                "croc_stage_x": best_configuration["croc_stage_x"],
                "vine_stage_x": best_configuration["vine_stage_x"],
            },
        }
        ablations: dict[str, Any] = {}
        for name, configuration in ablation_configurations.items():
            panel = evaluator.evaluate(
                sketch,
                configuration,
                seeds=panels.search,
                seed_role=SeedRole.SEARCH,
                stage=f"complete-search-ablation-{name}",
                max_steps=None,
            )
            ablations[name] = {
                "configuration": configuration,
                "objective": objective.summarize(panel.episodes).as_dict(),
                "capabilities": _mean_metrics(panel.episodes),
                "episodes": [
                    {
                        "seed": episode.seed,
                        "return": episode.episode_return,
                        "steps": episode.steps,
                        "outcome": episode.outcome.value,
                        "metrics": dict(episode.metrics),
                    }
                    for episode in panel.episodes
                ],
            }

        baseline = search.baseline.latest
        best = search.best.latest
        summary = {
            "sketch_hash": sketch.sketch_hash,
            "source_digest": adapter.source_digest,
            "candidate_count": len(search.candidates),
            "finalist_count": len(search.finalists),
            "baseline_configuration": search.baseline.configuration,
            "baseline_complete_search": baseline.summary.as_dict(),
            "baseline_complete_capabilities": _mean_metrics(baseline.panel.episodes),
            "best_configuration": search.best.configuration,
            "best_complete_search": best.summary.as_dict(),
            "best_complete_capabilities": _mean_metrics(best.panel.episodes),
            "best_local_ablations": ablations,
            "plateau": packet.plateau.as_dict(),
            "fidelity_transfer": [
                transfer.as_dict() for transfer in packet.fidelity_transfer
            ],
            "seed_panels": panels.as_dict(),
            "validation_episodes": 0,
            "registry": registry.table_counts(),
            "result": str(result_path),
            "evidence_json": str(evidence_json),
            "evidence_markdown": str(evidence_markdown),
        }
        summary_path = output / "pipeline_summary.json"
        summary_path.write_text(
            json.dumps(summary, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        summary["summary"] = str(summary_path)
        return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=DEFAULT_WORKSPACE)
    parser.add_argument(
        "--output", type=Path, default=Path("out/agentic_policy_lab/pitfall_v1")
    )
    parser.add_argument("--candidates", type=int, default=18)
    parser.add_argument("--seed", type=int, default=20260830)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    print(
        json.dumps(
            run_pipeline(
                workspace=args.workspace,
                output=args.output,
                candidate_budget=args.candidates,
                search_seed=args.seed,
                workers=args.workers,
            ),
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
