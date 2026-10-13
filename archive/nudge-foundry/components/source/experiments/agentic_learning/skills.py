"""Closed-loop options, automatic macro induction, and a learned place graph."""

from __future__ import annotations

import heapq
import math
import statistics
from collections import Counter
from dataclasses import asdict, dataclass, field
from typing import Any, Iterable, Mapping, Protocol

from .types import BeliefState


@dataclass(frozen=True)
class SkillTraceStep:
    belief: BeliefState
    action: int | str
    progress: float


@dataclass(frozen=True)
class Checkpoint:
    scene_id: str
    action: int | str
    progress: float
    player_x: float | None
    player_y: float | None
    tolerance: float
    player_vx: float | None = None
    player_vy: float | None = None
    velocity_tolerance: float = 4.0
    required_categories: tuple[str, ...] = ()

    def reached(self, belief: BeliefState) -> bool:
        if belief.scene_id != self.scene_id:
            return False
        visible_categories = {track.category for track in belief.tracks if track.missed_steps == 0}
        if not set(self.required_categories).issubset(visible_categories):
            return False
        if self.player_x is None or self.player_y is None:
            return True
        player = belief.primary()
        if player is None:
            return False
        if math.hypot(player.x - self.player_x, player.y - self.player_y) > self.tolerance:
            return False
        if self.player_vx is not None and abs(player.vx - self.player_vx) > self.velocity_tolerance:
            return False
        if self.player_vy is not None and abs(player.vy - self.player_vy) > self.velocity_tolerance:
            return False
        return True


@dataclass(frozen=True)
class InducedOption:
    name: str
    start_scene: str
    end_scene: str
    checkpoints: tuple[Checkpoint, ...]
    max_steps: int
    min_progress_delta: float = 0.01

    def new_controller(self) -> "OptionController":
        return OptionController(self)


class OptionController:
    def __init__(self, option: InducedOption) -> None:
        self.option = option
        self.reset()

    def reset(self) -> None:
        self.index = 0
        self.steps = 0
        self.best_progress = -math.inf
        self.last_progress_step = 0
        self.reason = "running"

    @property
    def name(self) -> str:
        return self.option.name

    def act(self, belief: BeliefState) -> int | str:
        self.steps += 1
        self._synchronize(belief)
        return self.option.checkpoints[self.index].action

    def _synchronize(self, belief: BeliefState) -> None:
        # Sticky actions may skip an intermediate checkpoint. Re-synchronise to
        # the furthest later checkpoint supported by the current observation.
        reached = [
            index
            for index in range(self.index + 1, len(self.option.checkpoints))
            if self.option.checkpoints[index].reached(belief)
        ]
        if reached:
            self.index = max(reached)
            checkpoint = self.option.checkpoints[self.index]
            self.best_progress = max(self.best_progress, checkpoint.progress)
            self.last_progress_step = self.steps

    def status(self, belief: BeliefState) -> str:
        # SkillRunner calls status after the environment transition.  Update
        # progress here as well so completion never requires emitting one extra
        # action merely to notice that the terminal checkpoint was reached.
        self._synchronize(belief)
        if belief.scene_id == self.option.end_scene and self.index >= len(self.option.checkpoints) - 1:
            self.reason = "termination_condition"
            return "succeeded"
        if self.steps >= self.option.max_steps:
            self.reason = "max_steps"
            return "failed"
        if self.steps - self.last_progress_step > max(8, self.option.max_steps // 3):
            self.reason = "no_visual_progress"
            return "failed"
        return "running"


class OptionInducer:
    """Turn a successful macro trace into re-synchronising visual checkpoints."""

    def __init__(
        self,
        *,
        checkpoint_spacing: int = 4,
        tolerance: float = 14.0,
        velocity_tolerance: float = 4.0,
    ) -> None:
        self.checkpoint_spacing = checkpoint_spacing
        self.tolerance = tolerance
        self.velocity_tolerance = velocity_tolerance

    def induce(self, name: str, traces: Iterable[Iterable[SkillTraceStep]]) -> InducedOption:
        successful = [list(trace) for trace in traces]
        if not successful or any(not trace for trace in successful):
            raise ValueError("at least one non-empty successful trace is required")
        reference = min(successful, key=lambda trace: (len(trace), repr(trace[0].action)))
        category_sets = [
            {
                track.category
                for track in item.belief.tracks
                if not track.hud and track.missed_steps == 0
            }
            for trace in successful
            for item in trace
        ]
        stable_categories = (
            tuple(sorted(set.intersection(*category_sets))) if category_sets else ()
        )
        selected = [0]
        for index in range(1, len(reference) - 1):
            action_changed = reference[index].action != reference[index - 1].action
            spaced = index - selected[-1] >= self.checkpoint_spacing
            scene_changed = reference[index].belief.scene_id != reference[index - 1].belief.scene_id
            if action_changed or scene_changed or spaced:
                selected.append(index)
        if selected[-1] != len(reference) - 1:
            selected.append(len(reference) - 1)
        checkpoints = []
        for index in selected:
            row = reference[index]
            action_boundary = (
                index > 0 and row.action != reference[index - 1].action
            )
            aligned = [
                min(trace, key=lambda item: abs(item.progress - row.progress))
                for trace in successful
            ]
            players = [item.belief.primary() for item in aligned]
            players = [player for player in players if player is not None]
            scenes = Counter(item.belief.scene_id for item in aligned)
            actions = Counter(item.action for item in aligned)
            checkpoints.append(
                Checkpoint(
                    scene_id=scenes.most_common(1)[0][0],
                    action=actions.most_common(1)[0][0],
                    progress=statistics.median(item.progress for item in aligned),
                    player_x=None if not players else statistics.median(player.x for player in players),
                    player_y=None if not players else statistics.median(player.y for player in players),
                    tolerance=(
                        min(self.tolerance, max(2.0, self.tolerance * 0.5))
                        if action_boundary
                        else self.tolerance
                    ),
                    player_vx=None if not players else statistics.median(player.vx for player in players),
                    player_vy=None if not players else statistics.median(player.vy for player in players),
                    velocity_tolerance=self.velocity_tolerance,
                    required_categories=stable_categories,
                )
            )
        lengths = [len(trace) for trace in successful]
        return InducedOption(
            name=name,
            start_scene=Counter(trace[0].belief.scene_id for trace in successful).most_common(1)[0][0],
            end_scene=Counter(trace[-1].belief.scene_id for trace in successful).most_common(1)[0][0],
            checkpoints=tuple(checkpoints),
            max_steps=max(max(lengths) * 2, len(reference) + 8),
        )


class ClosedLoopSkill(Protocol):
    name: str

    def reset(self) -> None: ...

    def act(self, belief: BeliefState) -> int | str: ...

    def status(self, belief: BeliefState) -> str: ...


@dataclass(frozen=True)
class SkillExecution:
    name: str
    start_step: int
    end_step: int
    start_scene: str
    end_scene: str
    success: bool
    reason: str
    progress: float


class SkillRunner:
    """Execute one option while preserving explicit completion and failure."""

    def __init__(self) -> None:
        self.active: ClosedLoopSkill | None = None
        self.start_step = 0
        self.start_scene = ""

    def start(self, skill: ClosedLoopSkill, belief: BeliefState) -> None:
        if self.active is not None:
            raise RuntimeError("a skill is already active")
        skill.reset()
        self.active = skill
        self.start_step = belief.episode_step
        self.start_scene = belief.scene_id

    def act(self, belief: BeliefState) -> int | str:
        if self.active is None:
            raise RuntimeError("no active skill")
        return self.active.act(belief)

    def update(self, belief: BeliefState) -> SkillExecution | None:
        if self.active is None:
            return None
        status = self.active.status(belief)
        if status == "running":
            return None
        controller = self.active
        progress = float(getattr(controller, "best_progress", 0.0))
        reason = str(getattr(controller, "reason", status))
        execution = SkillExecution(
            name=str(getattr(controller, "name", getattr(controller, "option", controller).__class__.__name__)),
            start_step=self.start_step,
            end_step=belief.episode_step,
            start_scene=self.start_scene,
            end_scene=belief.scene_id,
            success=status == "succeeded",
            reason=reason,
            progress=progress,
        )
        self.active = None
        return execution


@dataclass
class EdgeStats:
    source: str
    target: str
    skill: str
    successes: int = 0
    failures: int = 0
    durations: list[int] = field(default_factory=list)

    @property
    def success_probability(self) -> float:
        return (self.successes + 1.0) / (self.successes + self.failures + 2.0)

    @property
    def expected_duration(self) -> float:
        return statistics.fmean(self.durations) if self.durations else 1.0

    @property
    def cost(self) -> float:
        return self.expected_duration - 20.0 * math.log(max(1e-6, self.success_probability))


class LocationGraph:
    """Learn a risk-aware graph from observed skill executions."""

    def __init__(self) -> None:
        self.edges: dict[tuple[str, str, str], EdgeStats] = {}

    def record(self, execution: SkillExecution) -> None:
        key = (execution.start_scene, execution.end_scene, execution.name)
        edge = self.edges.setdefault(key, EdgeStats(*key))
        if execution.success:
            edge.successes += 1
        else:
            edge.failures += 1
        edge.durations.append(max(1, execution.end_step - execution.start_step))

    def plan(self, source: str, target: str) -> list[str]:
        queue: list[tuple[float, str, tuple[str, ...]]] = [(0.0, source, ())]
        best = {source: 0.0}
        while queue:
            cost, node, skills = heapq.heappop(queue)
            if node == target:
                return list(skills)
            if cost > best.get(node, math.inf):
                continue
            outgoing = [edge for edge in self.edges.values() if edge.source == node and edge.successes > 0]
            for edge in outgoing:
                candidate = cost + edge.cost
                if candidate < best.get(edge.target, math.inf):
                    best[edge.target] = candidate
                    heapq.heappush(queue, (candidate, edge.target, skills + (edge.skill,)))
        raise KeyError(f"no successful route from {source} to {target}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "edges": [
                asdict(edge) | {
                    "success_probability": edge.success_probability,
                    "expected_duration": edge.expected_duration,
                }
                for edge in sorted(self.edges.values(), key=lambda item: (item.source, item.target, item.skill))
            ]
        }
