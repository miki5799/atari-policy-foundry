"""Ground the visual River Raid policy from an external discovery workspace."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from dataclasses import asdict
from pathlib import Path
from types import ModuleType
from typing import Any, Mapping

from .evaluation import EvaluationRunner
from .evidence import build_evidence_packet
from .objective import RobustObjective
from .records import EpisodeEvent, EpisodeResult, Outcome, SeedPanels, SeedRole
from .registry import ExperimentRegistry
from .search import FidelityStage, Grounder
from .sketch import BoolHole, IntHole, RealHole, Sketch


DEFAULT_WORKSPACE = Path(
    "/Users/mikaelhailu/dev/atari_discovery_suite_new_envs/river_raid"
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
    return digest.hexdigest()


class RiverRaidAdapter:
    """Keep game-specific loading and event extraction outside the core lab."""

    def __init__(self, workspace: Path) -> None:
        self.workspace = workspace.resolve()
        policy_path = self.workspace / "policy.py"
        environment_path = self.workspace / "environment.py"
        if not policy_path.is_file() or not environment_path.is_file():
            raise FileNotFoundError(
                f"River Raid workspace lacks policy.py or environment.py: {workspace}"
            )
        suffix = _source_digest((policy_path, environment_path))[:12]
        self.policy_module = _load_module(f"river_policy_{suffix}", policy_path)
        self.environment_module = _load_module(
            f"river_environment_{suffix}", environment_path
        )
        self.source_digest = suffix
        self.default_config = asdict(self.policy_module.PolicyConfig())

    def sketch(self) -> Sketch[Any]:
        def build(values: Mapping[str, Any]) -> Any:
            configuration = dict(self.default_config)
            configuration.update(values)
            return self.policy_module.RiverRaidPolicy(
                self.policy_module.PolicyConfig(**configuration)
            )

        return Sketch(
            name="river_raid_visual_route_engagement",
            revision=f"source-{self.source_digest}",
            description=(
                "RGB river-route controller with jointly grounded engagement and "
                "evasion timing."
            ),
            holes={
                "life_start_slow_pulses": IntHole(
                    0,
                    4,
                    self.default_config["life_start_slow_pulses"],
                    description="Per-life DOWNFIRE pulses before normal cruise.",
                ),
                "engage_enemies": BoolHole(
                    self.default_config["engage_enemies"],
                    description="Aim at distant visible enemies before dodging.",
                ),
                "enemy_dodge_y": IntHole(
                    104,
                    148,
                    self.default_config["enemy_dodge_y"],
                    description="Vertical transition from engagement to evasion.",
                ),
                "enemy_threat_margin": IntHole(
                    8,
                    24,
                    self.default_config["enemy_threat_margin"],
                    description="Horizontal footprint treated as imminent threat.",
                ),
                "enemy_escape_margin": IntHole(
                    6,
                    24,
                    self.default_config["enemy_escape_margin"],
                    description="Desired clearance beyond a threatening craft.",
                ),
                "enemy_aim_max_deviation": RealHole(
                    12.0,
                    48.0,
                    self.default_config["enemy_aim_max_deviation"],
                    description="Maximum departure from the safe river route to aim.",
                ),
            },
            build=build,
        )

    def episode(
        self, policy: Any, seed: int, max_steps: int | None
    ) -> EpisodeResult:
        limit = max_steps or int(self.environment_module.TARGET_MAX_POLICY_STEPS)
        events: list[EpisodeEvent] = []
        total_reward = 0.0
        positive_events = 0
        disappearances = 0
        threat_steps = 0
        visited_x_bins: set[int] = set()
        previously_visible = False
        previous_threat = False
        outcome = Outcome.GUARD
        steps = 0

        with self.environment_module.RiverRaidEnv(seed=seed) as environment:
            observation = environment.reset()
            for steps in range(1, limit + 1):
                action = policy.act(observation.pixels)
                visible = bool(policy.player_visible)
                threat = bool(policy.enemy_threat_active)
                threat_steps += int(threat)
                if visible:
                    visited_x_bins.add(int(max(0, min(15, policy.player_x // 10))))
                if previously_visible and not visible:
                    disappearances += 1
                    events.append(
                        EpisodeEvent(
                            "player_disappearance",
                            steps - 1,
                            failure=True,
                            details={"threat_active_before": previous_threat},
                        )
                    )
                transition = environment.step(action)
                reward = float(transition.reward)
                total_reward += reward
                if reward > 0.0:
                    positive_events += 1
                    events.append(EpisodeEvent("positive_reward", steps, value=reward))
                policy.observe_transition(
                    reward, transition.terminated, transition.truncated
                )
                observation = transition.observation
                previously_visible = visible
                previous_threat = threat
                if transition.terminated:
                    outcome = Outcome.TERMINATED
                    break
                if transition.truncated:
                    outcome = Outcome.TRUNCATED
                    break

        if outcome is Outcome.TERMINATED:
            events.append(
                EpisodeEvent(
                    "episode_terminated",
                    steps,
                    failure=True,
                    details={"last_visible_threat": previous_threat},
                )
            )
        return EpisodeResult(
            seed=seed,
            episode_return=total_reward,
            steps=steps,
            outcome=outcome,
            metrics={
                "coverage": len(visited_x_bins) / 16.0,
                "positive_reward_events": positive_events,
                "player_disappearances": disappearances,
                "threat_fraction": threat_steps / max(steps, 1),
            },
            events=tuple(events),
        )


def run_pipeline(
    *,
    workspace: Path,
    output: Path,
    candidate_budget: int,
    search_seed: int,
    workers: int,
) -> dict[str, Any]:
    adapter = RiverRaidAdapter(workspace)
    sketch = adapter.sketch()
    output.mkdir(parents=True, exist_ok=True)
    objective = RobustObjective(
        tail_quantile=0.25,
        tail_weight=0.45,
        catastrophe_floor=1_200.0,
        catastrophe_penalty=400.0,
    )
    seed_panels = SeedPanels(
        diagnostic=(10, 11),
        search=(20, 21, 22),
        validation=(200, 201, 202, 203, 204),
        regression=(0, 1, 2, 3, 4),
    )
    with ExperimentRegistry(output / "runs.sqlite3") as registry:
        evaluator = EvaluationRunner(
            registry,
            evaluator_id=f"river-raid-rgb-{adapter.source_digest}",
            episode_function=adapter.episode,
            target_dynamics={
                "environment": "ALE/Riverraid-v5",
                "frameskip": 4,
                "repeat_action_probability": 0.25,
                "policy_source_digest": adapter.source_digest,
            },
            seed_panels=seed_panels,
            max_workers=workers,
        )
        search = Grounder(evaluator, objective=objective).run(
            sketch,
            stages=(
                FidelityStage(
                    "diagnostic-350",
                    seeds=(10, 11),
                    max_steps=350,
                    keep_fraction=0.30,
                    seed_role=SeedRole.DIAGNOSTIC,
                ),
                FidelityStage(
                    "complete-search",
                    seeds=(20, 21, 22),
                    max_steps=None,
                    seed_role=SeedRole.SEARCH,
                ),
            ),
            candidate_budget=candidate_budget,
            seed=search_seed,
        )
        packet = build_evidence_packet(search, catastrophe_floor=1_200.0)
        evidence_json, evidence_markdown = packet.write(output)
        result_path = output / "result.json"
        result_path.write_text(
            json.dumps(search.as_dict(), indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        return {
            "sketch_hash": sketch.sketch_hash,
            "source_digest": adapter.source_digest,
            "candidate_count": len(search.candidates),
            "finalist_count": len(search.finalists),
            "baseline_diagnostic": search.baseline.evaluations[0].summary.as_dict(),
            "best_configuration": search.best.configuration,
            "best_complete_search": search.best.latest.summary.as_dict(),
            "plateau": packet.plateau.as_dict(),
            "registry": registry.table_counts(),
            "result": str(result_path),
            "evidence_json": str(evidence_json),
            "evidence_markdown": str(evidence_markdown),
        }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=DEFAULT_WORKSPACE)
    parser.add_argument(
        "--output", type=Path, default=Path("out/agentic_policy_lab/river_raid_v1")
    )
    parser.add_argument("--candidates", type=int, default=14)
    parser.add_argument("--seed", type=int, default=20260829)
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
