"""Representation-neutral DAgger data collection.

Training is intentionally a callback: a coding agent remains free to choose a
program, tree, neural model, synthesizer, or other student representation.
"""

from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Protocol

from .contracts import TeacherLabel
from .object_env import SearchEnvironment


class Student(Protocol):
    def reset(self) -> None: ...

    def act(self, belief: Mapping[str, Any]) -> int | str: ...


class Teacher(Protocol):
    def label(
        self,
        belief: Mapping[str, Any],
        environment: SearchEnvironment,
    ) -> TeacherLabel: ...


@dataclass(frozen=True)
class DaggerExample:
    round_index: int
    seed: int
    step: int
    belief: Mapping[str, Any]
    student_action: int | str
    teacher_label: TeacherLabel

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def collect_round(
    *,
    environment: SearchEnvironment,
    student: Student,
    teacher: Teacher,
    make_belief: Callable[[Any, int | str | None], Mapping[str, Any]],
    seed: int,
    round_index: int,
    max_steps: int,
    teacher_execution_probability: float = 0.0,
    mixture_seed: int = 0,
) -> list[DaggerExample]:
    """Label states visited by the current student and optionally mix actions."""
    if not 0.0 <= teacher_execution_probability <= 1.0:
        raise ValueError("teacher_execution_probability must be in [0, 1]")
    rng = random.Random((mixture_seed, seed, round_index).__repr__())
    student.reset()
    observation = environment.reset(seed=seed)
    previous_action: int | str | None = None
    examples = []
    for step in range(max_steps):
        belief = make_belief(observation, previous_action)
        student_action = student.act(belief)
        root = environment.clone_state()
        try:
            teacher_label = teacher.label(belief, environment)
        finally:
            observation = environment.restore_state(root)
        examples.append(
            DaggerExample(
                round_index=round_index,
                seed=seed,
                step=step,
                belief=belief,
                student_action=student_action,
                teacher_label=teacher_label,
            )
        )
        action = (
            teacher_label.action
            if rng.random() < teacher_execution_probability
            else student_action
        )
        transition = environment.step(action)
        observation = transition.observation
        previous_action = action
        if transition.done:
            break
    return examples


def append_jsonl(path: Path, examples: list[DaggerExample]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        for example in examples:
            handle.write(json.dumps(example.to_dict(), sort_keys=True) + "\n")
