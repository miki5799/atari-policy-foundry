"""Ground pursuit-aware choices in the visual Bank Heist controller."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, Mapping

import numpy as np

from .evaluation import EvaluationRunner
from .evidence import build_evidence_packet
from .objective import RobustObjective
from .records import EpisodeEvent, EpisodeResult, Outcome, SeedPanels, SeedRole
from .registry import ExperimentRegistry
from .search import FidelityStage, Grounder
from .sketch import ChoiceHole, IntHole, RealHole, Sketch


DEFAULT_WORKSPACE = Path(
    "/Users/mikaelhailu/dev/atari_discovery_suite_new_envs/bank_heist"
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


class BankHeistAdapter:
    """Bind a typed sketch to an unchanged, RGB-only discovery workspace."""

    def __init__(self, workspace: Path) -> None:
        self.workspace = workspace.resolve()
        policy_path = self.workspace / "policy.py"
        environment_path = self.workspace / "environment.py"
        if not policy_path.is_file() or not environment_path.is_file():
            raise FileNotFoundError(
                f"Bank Heist workspace lacks policy.py or environment.py: {workspace}"
            )
        suffix = _source_digest((policy_path, environment_path))[:12]
        self.policy_module = _load_module(f"bank_heist_policy_{suffix}", policy_path)
        self.environment_module = _load_module(
            f"bank_heist_environment_{suffix}", environment_path
        )
        self.source_digest = suffix

    def sketch(self) -> Sketch[Any]:
        source_policy = self.policy_module.BankHeistPolicy

        class GroundedBankHeistPolicy(source_policy):
            """Thin semantic variant; all observations remain policy-visible RGB."""

            def __init__(self, values: Mapping[str, Any]) -> None:
                self.strategy = str(values["strategy"])
                self.frontier_activation_banks = int(
                    values["frontier_activation_banks"]
                )
                self.police_distance_scale = float(values["police_distance_scale"])
                self.escape_probe_distance = int(values["escape_probe_distance"])
                self.evasion_preference = str(values["evasion_preference"])
                super().__init__(
                    fire_interval=int(values["fire_interval"]),
                    frontier_mode=self.strategy == "pursuit_aware",
                )

            def act(self, pixels: np.ndarray, reward: float = 0.0) -> str:
                # The source frontier normally starts after bank two. Delaying it
                # is a real option boundary, not a seed-conditioned exception.
                configured_mode = self.frontier_mode
                if self.banks_robbed < self.frontier_activation_banks:
                    self.frontier_mode = False
                try:
                    return super().act(pixels, reward)
                finally:
                    self.frontier_mode = configured_mode

            def _distance_field(
                self, sources: list[tuple[float, float]]
            ) -> np.ndarray:
                distance = super()._distance_field(sources)
                if self.police_distance_scale == 1.0:
                    return distance
                scaled = distance.copy()
                reachable = scaled >= 0
                scaled[reachable] = np.rint(
                    scaled[reachable].astype(float) * self.police_distance_scale
                ).astype(scaled.dtype)
                return scaled

            def _direction_clear(
                self,
                position: tuple[float, float],
                action: str,
                distance: int = 6,
            ) -> bool:
                # 24 is the source policy's mine-escape probe. Preserve other
                # geometry calls exactly if the source later starts using them.
                effective = (
                    self.escape_probe_distance if distance == 24 else distance
                )
                return super()._direction_clear(position, action, effective)

            def _choose_evasion_target(
                self,
                position: tuple[float, float],
                police: list[tuple[float, float]],
            ) -> tuple[int, int] | None:
                if self.evasion_preference == "source_balanced":
                    return super()._choose_evasion_target(position, police)
                if not police:
                    return super()._choose_evasion_target(position, police)
                assert self.free is not None
                from_car = self._distance_field([position])
                from_police = self._distance_field(police)
                best: tuple[float, tuple[int, int]] | None = None
                for y in range(40, 175, 3):
                    for x in range(9, 151, 3):
                        travel = int(from_car[y, x])
                        danger = int(from_police[y, x])
                        if travel < 20 or travel > 115 or danger < 0:
                            continue
                        if self.banks_robbed < 9 and y < 58 and x > 132:
                            continue
                        degree = sum(
                            0 <= ny < 210
                            and 0 <= nx < 160
                            and self.free[ny, nx]
                            for ny, nx in (
                                (y - 2, x),
                                (y + 2, x),
                                (y, x - 2),
                                (y, x + 2),
                            )
                        )
                        if degree < 2:
                            continue
                        if self.evasion_preference == "clearance_first":
                            score = danger * 8.0 - travel * 0.20 + degree * 3.0
                        else:  # short_escape: prefer attainable local safe havens.
                            score = danger * 3.0 - travel * 1.25 + degree * 5.0
                        if best is None or score > best[0]:
                            best = (score, (y, x))
                return best[1] if best is not None else None

        def build(values: Mapping[str, Any]) -> Any:
            return GroundedBankHeistPolicy(values)

        return Sketch(
            name="bank_heist_visual_pursuit_options",
            revision=f"source-{self.source_digest}",
            description=(
                "RGB maze controller with jointly grounded bank-versus-evasion "
                "option boundaries, route-risk preference, and mine safety."
            ),
            holes={
                "strategy": ChoiceHole(
                    ("greedy_banks", "pursuit_aware"),
                    "greedy_banks",
                    description="Use immediate bank plans or pursuit-aware options.",
                ),
                "frontier_activation_banks": IntHole(
                    2,
                    4,
                    2,
                    description="Banks collected before pursuit-aware mode may engage.",
                ),
                "evasion_preference": ChoiceHole(
                    ("source_balanced", "clearance_first", "short_escape"),
                    "source_balanced",
                    description="Causal objective used to choose an evasion route.",
                ),
                "police_distance_scale": RealHole(
                    0.65,
                    1.45,
                    1.0,
                    description="Calibration of visually inferred pursuit distance.",
                ),
                "escape_probe_distance": IntHole(
                    16,
                    34,
                    24,
                    description="Clear forward road required before dropping a mine.",
                ),
                "fire_interval": IntHole(
                    4,
                    10,
                    5,
                    description="Mine cadence inside an otherwise eligible escape run.",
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
        police_steps = 0
        close_pursuit_steps = 0
        stalled_steps = 0
        max_bank_chain = 0
        prior_banks = 0
        close_reported = False
        stall_reported = False
        premature_reset_reported = False
        outcome = Outcome.GUARD
        steps = 0

        with self.environment_module.BankHeistEnv(seed=seed) as environment:
            observation = environment.reset()
            reward = 0.0
            for steps in range(1, limit + 1):
                action = policy.act(observation.pixels, reward)
                current_banks = int(policy.banks_robbed)
                max_bank_chain = max(max_bank_chain, current_banks)
                if current_banks > prior_banks:
                    events.append(
                        EpisodeEvent(
                            "bank_progress",
                            steps,
                            value=float(current_banks),
                            details={"chain": current_banks},
                        )
                    )
                elif prior_banks > current_banks and prior_banks < 9:
                    if not premature_reset_reported:
                        events.append(
                            EpisodeEvent(
                                "bank_chain_reset_before_nine",
                                steps,
                                failure=True,
                                value=float(prior_banks),
                            )
                        )
                        premature_reset_reported = True
                prior_banks = current_banks

                police = policy._detect_police(observation.pixels)
                police_steps += int(bool(police))
                if police and policy.position is not None:
                    py, px = policy.position
                    closest = min(
                        abs(py - ey) + abs(px - ex) for ey, ex in police
                    )
                    if closest < 18.0:
                        close_pursuit_steps += 1
                        if not close_reported:
                            events.append(
                                EpisodeEvent(
                                    "close_pursuit",
                                    steps,
                                    failure=True,
                                    value=float(closest),
                                )
                            )
                            close_reported = True
                if policy.stuck_steps >= 8:
                    stalled_steps += 1
                    if not stall_reported:
                        events.append(
                            EpisodeEvent(
                                "navigation_stall",
                                steps,
                                failure=True,
                                value=float(policy.stuck_steps),
                            )
                        )
                        stall_reported = True

                transition = environment.step(action)
                reward = float(transition.reward)
                total_reward += reward
                if reward > 0.0:
                    positive_events += 1
                    events.append(
                        EpisodeEvent("positive_reward", steps, value=reward)
                    )
                observation = transition.observation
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
                    details={"max_bank_chain": max_bank_chain},
                )
            )
        return EpisodeResult(
            seed=seed,
            episode_return=total_reward,
            steps=steps,
            outcome=outcome,
            metrics={
                "coverage": min(max_bank_chain / 9.0, 1.0),
                "max_bank_chain": max_bank_chain,
                "positive_reward_events": positive_events,
                "police_visible_fraction": police_steps / max(steps, 1),
                "close_pursuit_fraction": close_pursuit_steps / max(steps, 1),
                "stalled_fraction": stalled_steps / max(steps, 1),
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
    adapter = BankHeistAdapter(workspace)
    sketch = adapter.sketch()
    output.mkdir(parents=True, exist_ok=True)
    objective = RobustObjective(
        tail_quantile=0.25,
        tail_weight=0.50,
        catastrophe_floor=100.0,
        catastrophe_penalty=40.0,
    )
    seed_panels = SeedPanels(
        diagnostic=(100, 101),
        search=(110, 111, 112),
        validation=(200, 201, 202, 203, 204),
        regression=(300, 301, 302, 303, 304),
    )
    with ExperimentRegistry(output / "runs.sqlite3") as registry:
        evaluator = EvaluationRunner(
            registry,
            evaluator_id=f"bank-heist-rgb-{adapter.source_digest}",
            episode_function=adapter.episode,
            target_dynamics={
                "environment": "ALE/BankHeist-v5",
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
                    "capability-1500",
                    seeds=(100, 101),
                    max_steps=1_500,
                    keep_fraction=0.375,
                    seed_role=SeedRole.DIAGNOSTIC,
                ),
                FidelityStage(
                    "complete-search",
                    seeds=(110, 111, 112),
                    max_steps=None,
                    seed_role=SeedRole.SEARCH,
                ),
            ),
            candidate_budget=candidate_budget,
            seed=search_seed,
        )
        packet = build_evidence_packet(
            search,
            catastrophe_floor=100.0,
            minimum_relative_improvement=0.08,
        )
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
            "fidelity_transfer": [
                transfer.as_dict() for transfer in packet.fidelity_transfer
            ],
            "registry": registry.table_counts(),
            "result": str(result_path),
            "evidence_json": str(evidence_json),
            "evidence_markdown": str(evidence_markdown),
        }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=DEFAULT_WORKSPACE)
    parser.add_argument(
        "--output", type=Path, default=Path("out/agentic_policy_lab/bank_heist_v1")
    )
    parser.add_argument("--candidates", type=int, default=16)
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
