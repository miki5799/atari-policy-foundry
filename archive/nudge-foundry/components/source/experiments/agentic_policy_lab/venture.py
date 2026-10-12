"""Ground a structural RGB-only Venture policy sketch.

The source controller has a valuable three-room capability frontier, but it
also contains a genuinely brittle timed doorway option and no successful
fourth-room option.  This adapter searches those uncertainties jointly without
changing, importing hidden state from, or writing to the source workspace.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from dataclasses import dataclass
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
    "/Users/mikaelhailu/dev/atari_discovery_suite_new_envs/venture"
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


@dataclass(frozen=True)
class VentureSketchConfig:
    """Uncertainties at option boundaries, not arbitrary cosmetic constants."""

    wall_pre_align_wait: int = 8
    wall_post_align_wait: int = 8
    third_room_clearance_x: int = 124
    fourth_route: str = "hold"
    fourth_phase_wait: int = 0
    fourth_leg_steps: int = 8


def _make_policy_class(policy_module: ModuleType) -> type[Any]:
    """Bind a configurable revision to the exact loaded source policy."""

    class VentureSketchPolicy(policy_module.VentureFrontierPolicy):
        def __init__(self, config: VentureSketchConfig) -> None:
            self.config = config
            super().__init__()

        def _fourth_action(self) -> str:
            elapsed = self.room_steps - 20
            if elapsed <= self.config.fourth_phase_wait:
                return "NOOP"
            elapsed -= self.config.fourth_phase_wait
            leg = self.config.fourth_leg_steps
            route = self.config.fourth_route
            if route == "hold":
                return "NOOP"
            if route == "direct_fire":
                return "RIGHTFIRE"
            if route == "upper_dogleg":
                if elapsed <= leg:
                    return "UP"
                if elapsed <= 3 * leg:
                    return "RIGHT"
                if elapsed <= 4 * leg:
                    return "DOWN"
                return "RIGHT"
            if route == "lower_dogleg":
                if elapsed <= leg:
                    return "DOWN"
                if elapsed <= 3 * leg:
                    return "RIGHT"
                if elapsed <= 4 * leg:
                    return "UP"
                return "RIGHT"
            if route == "weave_fire":
                return (
                    "UPRIGHTFIRE"
                    if ((elapsed - 1) // leg) % 2 == 0
                    else "DOWNRIGHTFIRE"
                )
            raise ValueError(f"unknown fourth-room route {route!r}")

        def act(self, frame: Any, reward: float = 0.0) -> str:
            # This is the source frontier controller with only the declared
            # option boundaries replaced by typed uncertainties.  Keeping the
            # complete state machine here makes its semantics inspectable and
            # prevents optimizer state from reaching the deployed policy.
            magenta_count = int(
                policy_module.np.count_nonzero(
                    policy_module.np.all(frame == policy_module.MAGENTA, axis=2)
                )
            )
            visible_mode = "hall" if magenta_count > 4000 else "room"
            if self.mode == "room" and visible_mode == "hall" and self.first_reward:
                if self.third_reward:
                    if magenta_count > 4560:
                        self.completed_third = True
                    self.third_reward = False
                    self.third_phase = 0
                elif self.second_reward:
                    self.completed_second = True
                else:
                    self.completed_first = True
            if visible_mode != self.mode:
                self.mode = visible_mode
                self.room_steps = 0
            if reward > 0 and self.mode == "room" and self.completed_second:
                self.third_reward = True
            elif reward > 0 and self.mode == "room" and not self.completed_first:
                self.first_reward = True
            elif reward > 0 and self.mode == "room" and self.completed_first:
                self.second_reward = True

            if self.mode == "room":
                self.room_steps += 1
                if self.completed_first:
                    if self.completed_second:
                        if self.completed_third:
                            return self._fourth_action()
                        if self.room_steps <= 20:
                            return "NOOP"
                        positions = policy_module._small_magenta_centers(frame)
                        position = positions[-1] if positions else None
                        if not self.third_reward:
                            if self.third_phase == 0 and position and position[0] <= 32:
                                self.third_phase = 1
                            if self.third_phase == 1 and position and position[1] >= 86:
                                self.third_phase = 2
                            if (
                                self.third_phase == 2
                                and position
                                and position[0] >= self.config.third_room_clearance_x
                            ):
                                self.third_phase = 3
                            return ("LEFT", "DOWN", "RIGHT", "DOWN")[self.third_phase]
                        if self.third_phase < 4:
                            self.third_phase = 4
                        if self.third_phase == 4 and position and position[1] <= 56:
                            self.third_phase = 5
                        return "UP" if self.third_phase == 4 else "RIGHT"
                    if self.room_steps <= 20:
                        return "NOOP"
                    positions = policy_module._small_magenta_centers(frame)
                    position = positions[-1] if positions else None
                    if not self.second_reward:
                        if self.second_phase == 0 and position and position[1] >= 167:
                            self.second_phase = 1
                        return ("DOWN", "LEFT")[self.second_phase]
                    if self.second_phase == 1:
                        self.second_phase = 2
                    if self.second_phase == 2 and position and position[0] >= 132:
                        self.second_phase = 3
                    if self.second_phase == 3 and position and position[1] <= 58:
                        self.second_phase = 4
                        self.settle_steps = 0
                    if self.second_phase == 2:
                        return "RIGHT"
                    if self.second_phase == 3:
                        return "UP"
                    if self.second_phase == 4:
                        self.settle_steps += 1
                        if self.settle_steps >= self.config.wall_pre_align_wait:
                            self.second_phase = 5
                        return "NOOP"
                    if self.second_phase == 5:
                        if position and position[1] > 53:
                            return "UP"
                        if position and position[1] < 50:
                            return "DOWN"
                        if position:
                            self.second_phase = 6
                            self.settle_steps = 0
                        return "NOOP"
                    if self.second_phase == 6:
                        self.settle_steps += 1
                        if self.settle_steps >= self.config.wall_post_align_wait:
                            self.second_phase = 7
                        return "NOOP"
                    return "RIGHT"
                if self.room_steps <= 20:
                    return "NOOP"
                if not self.first_reward:
                    return "DOWNLEFTFIRE"
                positions = policy_module._small_magenta_centers(frame)
                position = positions[-1] if positions else None
                if self.exit_phase == 0 and position and position[0] >= 134:
                    self.exit_phase = 1
                if self.exit_phase == 1 and position and position[1] <= 152:
                    self.exit_phase = 2
                return ("RIGHT", "UP", "RIGHT")[self.exit_phase]

            position = self._hall_winky(frame)
            if not self.completed_first:
                y = position[1] if position else 178.0
                if y > 152:
                    return "UP"
                if y < 147:
                    return "DOWN"
                return "LEFT"
            if self.completed_second:
                if self.completed_third:
                    if position:
                        x, y = position
                        if self.fourth_hall_phase == 0 and y <= 26:
                            self.fourth_hall_phase = 1
                        if self.fourth_hall_phase == 1 and x <= 10:
                            self.fourth_hall_phase = 2
                        if self.fourth_hall_phase == 2 and y >= 58:
                            self.fourth_hall_phase = 3
                    return ("UP", "LEFT", "DOWN", "RIGHT")[self.fourth_hall_phase]
                if position:
                    x, y = position
                    if y >= 170 and x < 148:
                        return "RIGHT"
                    if x >= 148 and y > 46:
                        return "UP"
                    if y <= 46:
                        return "LEFT"
                return "UP"
            if position:
                x, y = position
                if self.hall_phase == 0 and y >= 176:
                    self.hall_phase = 1
                if self.hall_phase == 1 and x >= 148:
                    self.hall_phase = 2
                if self.hall_phase == 2 and y <= 122:
                    self.hall_phase = 3
            return ("DOWN", "RIGHT", "UP", "LEFT")[self.hall_phase]

    return VentureSketchPolicy


class VentureAdapter:
    def __init__(self, workspace: Path) -> None:
        self.workspace = workspace.resolve()
        policy_path = self.workspace / "policy.py"
        environment_path = self.workspace / "environment.py"
        if not policy_path.is_file() or not environment_path.is_file():
            raise FileNotFoundError(
                f"Venture workspace lacks policy.py or environment.py: {workspace}"
            )
        self.source_digest = _source_digest((policy_path, environment_path))
        self.policy_module = _load_module(
            f"venture_policy_{self.source_digest}", policy_path
        )
        self.environment_module = _load_module(
            f"venture_environment_{self.source_digest}", environment_path
        )
        self.policy_class = _make_policy_class(self.policy_module)

    def sketch(self) -> Sketch[Any]:
        def build(values: Mapping[str, Any]) -> Any:
            return self.policy_class(VentureSketchConfig(**values))

        return Sketch(
            name="venture_timed_room_options",
            revision=f"source-{self.source_digest}-structural-v1",
            description=(
                "RGB three-room frontier with jointly grounded Wall Room timing, "
                "third-room clearance, and fourth-room macro-option structure."
            ),
            holes={
                "wall_pre_align_wait": IntHole(
                    6, 10, 8, description="Pause before vertical doorway alignment."
                ),
                "wall_post_align_wait": IntHole(
                    6, 10, 8, description="Pause after alignment before crossing."
                ),
                "third_room_clearance_x": IntHole(
                    122,
                    130,
                    124,
                    description="Inner-wall clearance before descending to treasure.",
                ),
                "fourth_route": ChoiceHole(
                    (
                        "hold",
                        "direct_fire",
                        "upper_dogleg",
                        "lower_dogleg",
                        "weave_fire",
                    ),
                    "hold",
                    description="Timed macro-option family used in chamber four.",
                ),
                "fourth_phase_wait": IntHole(
                    0, 24, 0, description="Extra barrier-phase delay before the option."
                ),
                "fourth_leg_steps": IntHole(
                    4, 16, 8, description="Duration of each route leg or weave pulse."
                ),
            },
            build=build,
        )

    def episode(
        self, policy: Any, seed: int, max_steps: int | None
    ) -> EpisodeResult:
        limit = max_steps or 27_000
        events: list[EpisodeEvent] = []
        total_reward = 0.0
        positive_events = 0
        room_entries = 0
        room_exits = 0
        failed_room_exits = 0
        previous_mode = "unknown"
        rewards_at_entry = 0
        outcome = Outcome.GUARD
        steps = 0
        reward = 0.0

        with self.environment_module.VentureEnv(seed=seed) as environment:
            observation = environment.reset()
            for steps in range(1, limit + 1):
                action = policy.act(observation.pixels, reward)
                if policy.mode == "room" and previous_mode != "room":
                    room_entries += 1
                    rewards_at_entry = positive_events
                    events.append(EpisodeEvent("room_entry", steps - 1))
                elif policy.mode == "hall" and previous_mode == "room":
                    room_exits += 1
                    failed = positive_events == rewards_at_entry
                    failed_room_exits += int(failed)
                    events.append(
                        EpisodeEvent(
                            "room_exit_without_reward" if failed else "room_exit",
                            steps - 1,
                            failure=failed,
                        )
                    )
                previous_mode = policy.mode
                transition = environment.step(action)
                reward = float(transition.reward)
                total_reward += reward
                if reward > 0.0:
                    positive_events += 1
                    events.append(EpisodeEvent("positive_reward", steps, value=reward))
                observation = transition.observation
                if transition.terminated:
                    outcome = Outcome.TERMINATED
                    break
                if transition.truncated:
                    outcome = Outcome.TRUNCATED
                    break

        completed_prefix = sum(
            bool(value)
            for value in (
                policy.completed_first,
                policy.completed_second,
                policy.completed_third,
            )
        )
        if outcome is Outcome.TERMINATED:
            events.append(
                EpisodeEvent(
                    "episode_terminated",
                    steps,
                    failure=True,
                    details={"completed_prefix_rooms": completed_prefix},
                )
            )
        return EpisodeResult(
            seed=seed,
            episode_return=total_reward,
            steps=steps,
            outcome=outcome,
            metrics={
                "coverage": min(positive_events, 4) / 4.0,
                "positive_reward_events": positive_events,
                "room_entries": room_entries,
                "room_exits": room_exits,
                "failed_room_exits": failed_room_exits,
                "completed_prefix_rooms": completed_prefix,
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
    adapter = VentureAdapter(workspace)
    sketch = adapter.sketch()
    output.mkdir(parents=True, exist_ok=True)
    panels = SeedPanels(
        diagnostic=(300, 301),
        search=(310, 311),
        validation=(400, 401, 402, 403, 404),
        regression=(500, 501, 502, 503, 504),
    )
    objective = RobustObjective(
        tail_quantile=0.25,
        tail_weight=0.50,
        catastrophe_floor=600.0,
        catastrophe_penalty=100.0,
    )
    with ExperimentRegistry(output / "runs.sqlite3") as registry:
        evaluator = EvaluationRunner(
            registry,
            evaluator_id=f"venture-rgb-{adapter.source_digest}-structural-v1",
            episode_function=adapter.episode,
            target_dynamics={
                "environment": "ALE/Venture-v5",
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
                    "three-room-prefix-1200",
                    seeds=panels.diagnostic,
                    max_steps=1_200,
                    keep_fraction=0.35,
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
        baseline_complete_panel = evaluator.evaluate(
            sketch,
            sketch.defaults,
            seeds=panels.search,
            seed_role=SeedRole.SEARCH,
            stage="complete-search-baseline",
            max_steps=None,
        )
        baseline_complete = objective.summarize(baseline_complete_panel.episodes)

        # A categorical branch is not retained merely because it co-occurs with
        # the best timings.  Hold every other grounding fixed and remove only
        # the proposed fourth-room option on the same search panel.
        hold_ablation_configuration = dict(search.best.configuration)
        hold_ablation_configuration["fourth_route"] = "hold"
        hold_ablation_panel = evaluator.evaluate(
            sketch,
            hold_ablation_configuration,
            seeds=panels.search,
            seed_role=SeedRole.SEARCH,
            stage="complete-search-hold-ablation",
            max_steps=None,
        )
        hold_ablation = objective.summarize(hold_ablation_panel.episodes)
        packet = build_evidence_packet(search, catastrophe_floor=600.0)
        evidence_json, evidence_markdown = packet.write(output)
        result_path = output / "result.json"
        result_path.write_text(
            json.dumps(search.as_dict(), indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        summary = {
            "sketch_hash": sketch.sketch_hash,
            "source_digest": adapter.source_digest,
            "candidate_count": len(search.candidates),
            "finalist_count": len(search.finalists),
            "baseline_prefix": search.baseline.evaluations[0].summary.as_dict(),
            "baseline_complete_search": baseline_complete.as_dict(),
            "best_configuration": search.best.configuration,
            "best_complete_search": search.best.latest.summary.as_dict(),
            "hold_ablation_complete_search": hold_ablation.as_dict(),
            "fourth_route_utility_delta": (
                search.best.latest.summary.utility - hold_ablation.utility
            ),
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
        "--output", type=Path, default=Path("out/agentic_policy_lab/venture_v1")
    )
    parser.add_argument("--candidates", type=int, default=14)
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
