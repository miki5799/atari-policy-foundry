"""Typed holes and ordinary-Python policy materialization."""

from __future__ import annotations

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Callable, Generic, Mapping, Sequence, TypeVar

from .records import stable_hash


T = TypeVar("T")
PolicyT = TypeVar("PolicyT")


class Hole(ABC, Generic[T]):
    """A bounded uncertainty in a policy, expressed on a unit interval."""

    default: T

    @abstractmethod
    def validate(self, value: Any) -> T:
        raise NotImplementedError

    @abstractmethod
    def decode(self, unit_value: float) -> T:
        raise NotImplementedError

    @abstractmethod
    def encode(self, value: T) -> float:
        raise NotImplementedError

    @abstractmethod
    def schema(self) -> dict[str, Any]:
        raise NotImplementedError

    @staticmethod
    def _unit(value: float) -> float:
        value = float(value)
        if not math.isfinite(value) or not 0.0 <= value <= 1.0:
            raise ValueError("normalized hole values must be finite and in [0, 1]")
        return value


@dataclass(frozen=True)
class RealHole(Hole[float]):
    low: float
    high: float
    default: float
    log: bool = False
    description: str = ""

    def __post_init__(self) -> None:
        if not math.isfinite(self.low) or not math.isfinite(self.high):
            raise ValueError("real bounds must be finite")
        if self.low >= self.high:
            raise ValueError("real hole requires low < high")
        if self.log and self.low <= 0.0:
            raise ValueError("log-scaled real hole requires low > 0")
        self.validate(self.default)

    def validate(self, value: Any) -> float:
        if isinstance(value, bool):
            raise TypeError("Boolean is not a real hole value")
        result = float(value)
        if not math.isfinite(result) or not self.low <= result <= self.high:
            raise ValueError(f"real value must be in [{self.low}, {self.high}]")
        return result

    def decode(self, unit_value: float) -> float:
        unit_value = self._unit(unit_value)
        if self.log:
            return math.exp(math.log(self.low) + unit_value * math.log(self.high / self.low))
        return self.low + unit_value * (self.high - self.low)

    def encode(self, value: float) -> float:
        value = self.validate(value)
        if self.log:
            return math.log(value / self.low) / math.log(self.high / self.low)
        return (value - self.low) / (self.high - self.low)

    def schema(self) -> dict[str, Any]:
        return {
            "type": "real",
            "low": self.low,
            "high": self.high,
            "default": self.default,
            "log": self.log,
            "description": self.description,
        }


@dataclass(frozen=True)
class IntHole(Hole[int]):
    low: int
    high: int
    default: int
    description: str = ""

    def __post_init__(self) -> None:
        if isinstance(self.low, bool) or isinstance(self.high, bool) or self.low > self.high:
            raise ValueError("integer hole requires integer low <= high")
        self.validate(self.default)

    def validate(self, value: Any) -> int:
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError("integer hole values must be integers")
        if not self.low <= value <= self.high:
            raise ValueError(f"integer value must be in [{self.low}, {self.high}]")
        return value

    def decode(self, unit_value: float) -> int:
        unit_value = self._unit(unit_value)
        count = self.high - self.low + 1
        return min(self.high, self.low + int(unit_value * count))

    def encode(self, value: int) -> float:
        value = self.validate(value)
        count = self.high - self.low + 1
        return (value - self.low + 0.5) / count

    def schema(self) -> dict[str, Any]:
        return {
            "type": "int",
            "low": self.low,
            "high": self.high,
            "default": self.default,
            "description": self.description,
        }


@dataclass(frozen=True)
class ChoiceHole(Hole[T]):
    options: Sequence[T]
    default: T
    description: str = ""

    def __post_init__(self) -> None:
        options = tuple(self.options)
        if not options:
            raise ValueError("choice hole requires at least one option")
        if len({stable_hash(option) for option in options}) != len(options):
            raise ValueError("choice hole options must be unique")
        object.__setattr__(self, "options", options)
        self.validate(self.default)

    def validate(self, value: Any) -> T:
        for option in self.options:
            if type(value) is type(option) and value == option:
                return option
        raise ValueError(f"choice value must be one of {self.options!r}")

    def decode(self, unit_value: float) -> T:
        unit_value = self._unit(unit_value)
        index = min(len(self.options) - 1, int(unit_value * len(self.options)))
        return self.options[index]

    def encode(self, value: T) -> float:
        value = self.validate(value)
        return (self.options.index(value) + 0.5) / len(self.options)

    def schema(self) -> dict[str, Any]:
        return {
            "type": "choice",
            "options": list(self.options),
            "default": self.default,
            "description": self.description,
        }


class BoolHole(ChoiceHole[bool]):
    def __init__(self, default: bool, description: str = "") -> None:
        if not isinstance(default, bool):
            raise TypeError("Boolean hole default must be Boolean")
        super().__init__(options=(False, True), default=default, description=description)

    def schema(self) -> dict[str, Any]:
        return {
            "type": "bool",
            "default": self.default,
            "description": self.description,
        }


@dataclass(frozen=True)
class Sketch(Generic[PolicyT]):
    """A semantic policy builder plus only its declared uncertainties."""

    name: str
    holes: Mapping[str, Hole[Any]]
    build: Callable[[Mapping[str, Any]], PolicyT] = field(repr=False, compare=False)
    revision: str = "1"
    description: str = ""

    def __post_init__(self) -> None:
        if not self.name or not self.name.strip():
            raise ValueError("sketch name must not be empty")
        # Hole order is semantic for normalized vectors, so canonicalize it too.
        copied = dict(sorted(self.holes.items()))
        if not copied:
            raise ValueError("sketch requires at least one typed hole")
        for name, hole in copied.items():
            if not isinstance(name, str) or not name.isidentifier():
                raise ValueError(f"invalid hole name {name!r}")
            if not isinstance(hole, Hole):
                raise TypeError(f"{name!r} is not a Hole")
        object.__setattr__(self, "holes", MappingProxyType(copied))

    @property
    def schema(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "revision": self.revision,
            "description": self.description,
            "holes": {name: hole.schema() for name, hole in self.holes.items()},
        }

    @property
    def sketch_hash(self) -> str:
        return stable_hash(self.schema)

    @property
    def defaults(self) -> dict[str, Any]:
        return {name: hole.default for name, hole in self.holes.items()}

    def validate(self, configuration: Mapping[str, Any]) -> dict[str, Any]:
        expected = set(self.holes)
        actual = set(configuration)
        if actual != expected:
            missing = sorted(expected - actual)
            extra = sorted(actual - expected)
            raise ValueError(f"configuration keys differ; missing={missing}, extra={extra}")
        return {
            name: hole.validate(configuration[name])
            for name, hole in self.holes.items()
        }

    def configuration_hash(self, configuration: Mapping[str, Any]) -> str:
        return stable_hash(
            {"sketch_hash": self.sketch_hash, "values": self.validate(configuration)}
        )

    def decode_unit(self, unit_values: Sequence[float]) -> dict[str, Any]:
        if len(unit_values) != len(self.holes):
            raise ValueError(
                f"expected {len(self.holes)} normalized values, got {len(unit_values)}"
            )
        return {
            name: hole.decode(value)
            for (name, hole), value in zip(self.holes.items(), unit_values, strict=True)
        }

    def encode_unit(self, configuration: Mapping[str, Any]) -> list[float]:
        values = self.validate(configuration)
        return [self.holes[name].encode(values[name]) for name in self.holes]

    def materialize(self, configuration: Mapping[str, Any]) -> PolicyT:
        """Build an ordinary policy without passing search state or seed roles."""

        values = MappingProxyType(self.validate(configuration))
        return self.build(values)
