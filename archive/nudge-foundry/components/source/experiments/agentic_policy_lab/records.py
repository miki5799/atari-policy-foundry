"""Versioned, JSON-safe records shared by evaluation and search."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from enum import Enum
from types import MappingProxyType
from typing import Any, Mapping, Sequence


SCHEMA_VERSION = "agentic-policy-lab-v1"


class SeedRole(str, Enum):
    """The epistemic role of an environment reset seed."""

    SEARCH = "search"
    DIAGNOSTIC = "diagnostic"
    VALIDATION = "validation"
    REGRESSION = "regression"


class Outcome(str, Enum):
    """Why an episode stopped."""

    TERMINATED = "terminated"
    TRUNCATED = "truncated"
    GUARD = "guard"


@dataclass(frozen=True)
class SeedPanels:
    """Frozen disjoint reset panels, preventing accidental held-out leakage."""

    search: tuple[int, ...] = ()
    diagnostic: tuple[int, ...] = ()
    validation: tuple[int, ...] = ()
    regression: tuple[int, ...] = ()

    def __post_init__(self) -> None:
        owners: dict[int, SeedRole] = {}
        for role in SeedRole:
            seeds = self.for_role(role)
            if len(set(seeds)) != len(seeds):
                raise ValueError(f"duplicate seed inside {role.value} panel")
            for seed in seeds:
                if isinstance(seed, bool) or not isinstance(seed, int):
                    raise TypeError("seed panels contain integers only")
                if seed in owners:
                    raise ValueError(
                        f"seed {seed} occurs in both {owners[seed].value} and "
                        f"{role.value} panels"
                    )
                owners[seed] = role

    def for_role(self, role: SeedRole) -> tuple[int, ...]:
        return tuple(getattr(self, role.value))

    def require(self, role: SeedRole, seeds: Sequence[int]) -> None:
        declared = set(self.for_role(role))
        requested = set(seeds)
        if not requested <= declared:
            raise ValueError(
                f"{role.value} evaluation requested undeclared seeds "
                f"{sorted(requested - declared)}"
            )

    def as_dict(self) -> dict[str, list[int]]:
        return {role.value: list(self.for_role(role)) for role in SeedRole}


def _json_safe(value: Any, path: str = "value") -> Any:
    """Return a canonicalizable copy and reject lossy or unstable values."""

    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"{path} must be finite")
        return value
    if isinstance(value, Enum):
        return _json_safe(value.value, path)
    if isinstance(value, Mapping):
        result = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise TypeError(f"{path} contains non-string key {key!r}")
            result[key] = _json_safe(item, f"{path}.{key}")
        return result
    if isinstance(value, (list, tuple)):
        return [_json_safe(item, f"{path}[{index}]") for index, item in enumerate(value)]
    if hasattr(value, "item"):
        return _json_safe(value.item(), path)
    raise TypeError(f"{path} is not JSON-safe: {type(value).__name__}")


def canonical_json(value: Any) -> str:
    """Serialize evidence identically across processes and dictionary order."""

    return json.dumps(
        _json_safe(value),
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    )


def stable_hash(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class EpisodeEvent:
    """A sparse policy-relevant event, not a frame-by-frame log."""

    kind: str
    step: int
    failure: bool = False
    value: float | None = None
    details: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.kind or not self.kind.strip():
            raise ValueError("event kind must not be empty")
        if self.step < 0:
            raise ValueError("event step must be non-negative")
        if self.value is not None and not math.isfinite(float(self.value)):
            raise ValueError("event value must be finite")
        _json_safe(self.details, "event.details")
        object.__setattr__(self, "details", MappingProxyType(dict(self.details)))

    def as_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "step": self.step,
            "failure": self.failure,
            "value": self.value,
            "details": dict(self.details),
        }


@dataclass(frozen=True)
class EpisodeResult:
    """The complete compact output of one target or diagnostic episode."""

    seed: int
    episode_return: float
    steps: int
    outcome: Outcome
    metrics: Mapping[str, float] = field(default_factory=dict)
    events: tuple[EpisodeEvent, ...] = ()
    artifact_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if isinstance(self.seed, bool) or not isinstance(self.seed, int):
            raise TypeError("episode seed must be an integer")
        if self.steps < 0:
            raise ValueError("episode steps must be non-negative")
        if not isinstance(self.outcome, Outcome):
            raise TypeError("episode outcome must be an Outcome")
        if not math.isfinite(float(self.episode_return)):
            raise ValueError("episode return must be finite")
        for name, value in self.metrics.items():
            if not isinstance(name, str) or not math.isfinite(float(value)):
                raise ValueError("episode metrics require string names and finite values")
        if not all(isinstance(event, EpisodeEvent) for event in self.events):
            raise TypeError("episode events must be EpisodeEvent instances")
        for reference in self.artifact_refs:
            if not isinstance(reference, str) or not reference:
                raise ValueError("artifact references must be non-empty strings")
        object.__setattr__(
            self,
            "metrics",
            MappingProxyType(
                {name: float(value) for name, value in self.metrics.items()}
            ),
        )
        object.__setattr__(self, "events", tuple(self.events))
        object.__setattr__(self, "artifact_refs", tuple(self.artifact_refs))

    def as_dict(self) -> dict[str, Any]:
        return {
            "seed": self.seed,
            "return": float(self.episode_return),
            "steps": self.steps,
            "outcome": self.outcome.value,
            "metrics": {key: float(value) for key, value in self.metrics.items()},
            "events": [event.as_dict() for event in self.events],
            "artifact_refs": list(self.artifact_refs),
        }
