"""Offline regression cases over critical public beliefs."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Protocol

from .types import BeliefState


class Policy(Protocol):
    def reset(self) -> None: ...

    def act(self, belief: Mapping[str, Any]) -> int | str: ...


@dataclass(frozen=True)
class RegressionCase:
    case_id: str
    belief: Mapping[str, Any]
    allowed_actions: tuple[int | str, ...] = ()
    forbidden_actions: tuple[int | str, ...] = ()
    required_scene: str | None = None
    tags: tuple[str, ...] = ()
    note: str = ""

    def __post_init__(self) -> None:
        if not self.allowed_actions and not self.forbidden_actions:
            raise ValueError("a regression case needs an action invariant")


@dataclass(frozen=True)
class RegressionResult:
    case_id: str
    passed: bool
    action: int | str | None
    reasons: tuple[str, ...] = ()


class RegressionSuite:
    def __init__(self, cases: Iterable[RegressionCase] = ()) -> None:
        self.cases = list(cases)

    def add(self, case: RegressionCase) -> None:
        if any(existing.case_id == case.case_id for existing in self.cases):
            raise ValueError(f"duplicate case id: {case.case_id}")
        self.cases.append(case)

    def run(self, policy_factory: Callable[[], Policy]) -> list[RegressionResult]:
        results = []
        for case in self.cases:
            policy = policy_factory()
            policy.reset()
            belief = BeliefState.from_dict(case.belief)
            reasons = []
            if case.required_scene is not None and belief.scene_id != case.required_scene:
                reasons.append("fixture_scene_mismatch")
                action = None
            else:
                action = policy.act(belief.to_dict())
                if case.allowed_actions and action not in case.allowed_actions:
                    reasons.append("action_not_allowed")
                if action in case.forbidden_actions:
                    reasons.append("forbidden_action")
            results.append(
                RegressionResult(
                    case_id=case.case_id,
                    passed=not reasons,
                    action=action,
                    reasons=tuple(reasons),
                )
            )
        return results

    def save(self, path: str | Path) -> None:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            "\n".join(json.dumps(asdict(case), sort_keys=True) for case in self.cases)
            + ("\n" if self.cases else ""),
            encoding="utf-8",
        )

    @classmethod
    def load(cls, path: str | Path) -> "RegressionSuite":
        cases = []
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            value = json.loads(line)
            value["allowed_actions"] = tuple(value.get("allowed_actions", ()))
            value["forbidden_actions"] = tuple(value.get("forbidden_actions", ()))
            value["tags"] = tuple(value.get("tags", ()))
            cases.append(RegressionCase(**value))
        return cls(cases)


def case_from_belief(
    case_id: str,
    belief: BeliefState,
    *,
    allowed_actions: Iterable[int | str] = (),
    forbidden_actions: Iterable[int | str] = (),
    tags: Iterable[str] = (),
    note: str = "",
) -> RegressionCase:
    return RegressionCase(
        case_id=case_id,
        belief=belief.to_dict(),
        allowed_actions=tuple(allowed_actions),
        forbidden_actions=tuple(forbidden_actions),
        required_scene=belief.scene_id,
        tags=tuple(tags),
        note=note,
    )
