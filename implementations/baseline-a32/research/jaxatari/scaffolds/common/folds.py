"""Small state machine for reusable and one-way development folds."""
from __future__ import annotations

from dataclasses import dataclass


DEFAULT_DEVELOPMENT_FOLDS = {
    "exploration": list(range(8)),
    "validation-a": [list(range(8, 12)), list(range(12, 16))],
    "validation-b": [list(range(16, 20)), list(range(20, 24))],
}


class FoldError(ValueError):
    pass


def _integers(values, label):
    if not isinstance(values, list) or not values:
        raise FoldError(f"{label} must be a nonempty seed list")
    if any(type(seed) is not int or seed < 0 for seed in values):
        raise FoldError(f"{label} seeds must be nonnegative integers")
    if len(set(values)) != len(values):
        raise FoldError(f"{label} seeds must be distinct")
    return tuple(values)


def normalize_folds(config=None):
    config = DEFAULT_DEVELOPMENT_FOLDS if config is None else config
    if not isinstance(config, dict) or set(config) != {
            "exploration", "validation-a", "validation-b"}:
        raise FoldError("development folds must define exploration, validation-a and validation-b")
    exploration = _integers(config["exploration"], "exploration")
    protected = {}
    for name in ("validation-a", "validation-b"):
        groups = config[name]
        if not isinstance(groups, list) or not groups:
            raise FoldError(f"{name} must contain at least one fold")
        protected[name] = tuple(_integers(group, f"{name} fold") for group in groups)
    flattened = list(exploration)
    for groups in protected.values():
        for group in groups:
            flattened.extend(group)
    if len(set(flattened)) != len(flattened):
        raise FoldError("development fold seeds must be globally disjoint")
    if len(exploration) > 8 or any(len(group) > 8 for groups in protected.values() for group in groups):
        raise FoldError("each development fold may contain at most eight seeds")
    return exploration, protected


def all_development_seeds(config=None):
    exploration, protected = normalize_folds(config)
    groups = [set(exploration)]
    groups.extend(set(group) for folds in protected.values() for group in folds)
    return frozenset().union(*groups)


@dataclass(frozen=True)
class FoldSelection:
    kind: str
    name: str
    seeds: tuple[int, ...]


class DevelopmentFolds:
    """Exploration is reusable; protected folds are consumed in order once."""

    def __init__(self, config=None):
        self.exploration, self.protected = normalize_folds(config)
        self.used = {name: 0 for name in self.protected}

    def preview(self, kind="exploration", seeds=None):
        if kind == "exploration":
            selected = self.exploration[:1] if seeds is None else _integers(seeds, "exploration")
            if not 1 <= len(selected) <= 8 or not set(selected).issubset(self.exploration):
                raise FoldError("choose one to eight seeds from the declared exploration fold")
            return FoldSelection(kind, kind, tuple(selected))
        if kind not in self.protected:
            raise FoldError("fold must be exploration, validation-a or validation-b")
        if seeds not in (None, []):
            raise FoldError("protected folds choose their predeclared seeds; omit seeds")
        if kind == "validation-b" and self.used["validation-a"] == 0:
            raise FoldError("consume a validation-a fold before validation-b")
        index = self.used[kind]
        if index >= len(self.protected[kind]):
            raise FoldError(f"no unused {kind} fold remains")
        return FoldSelection(kind, f"{kind}-{index + 1}", self.protected[kind][index])

    def claim(self, kind="exploration", seeds=None):
        selection = self.preview(kind, seeds)
        if kind != "exploration":
            self.used[kind] += 1
        return selection

    def snapshot(self):
        return {
            "exploration": {"seeds": list(self.exploration), "reusable": True},
            **{
                name: {
                    "folds_total": len(groups),
                    "folds_consumed": self.used[name],
                    "folds_remaining": len(groups) - self.used[name],
                }
                for name, groups in self.protected.items()
            },
        }
