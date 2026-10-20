"""Reusable seeds and ordered, one-way panels selected by profile declarations.

Adapted from the pinned classic ``common/folds.py`` sources in PROVENANCE.json.
Names are wire names: a model-validation panel stays model-validation, and an A2
validation-a panel stays validation-a. Prerequisites and capacities are explicit
constructor arguments, never inferred from a scaffold version or protected name.
"""
from __future__ import annotations

from dataclasses import dataclass


class PanelError(ValueError):
    pass


def _integers(values, label):
    if not isinstance(values, list) or not values:
        raise PanelError(f"{label} must be a nonempty seed list")
    if any(type(seed) is not int or seed < 0 for seed in values):
        raise PanelError(f"{label} seeds must be nonnegative integers")
    if len(set(values)) != len(values):
        raise PanelError(f"{label} seeds must be distinct")
    return tuple(values)


@dataclass(frozen=True)
class PanelSelection:
    kind: str
    name: str
    seeds: tuple[int, ...]


class DevelopmentPanels:
    """Construct from ``profile['panels']`` and explicit panel-contract kwargs.

    A reusable entry is a seed list; each other entry is a list of protected
    seed lists. ``prerequisites={'promotion': ['model-validation']}`` requires
    one claimed model-validation fold before promotion. Claims remain consumed
    if the caller's later evaluation fails. Preview never consumes a fold.

    ``reusable_kind=None`` supports old panel dictionaries structurally; new
    profiles should name it. A reusable selection keeps that exact kind/name;
    protected selections use the exact kind and ``<kind>-<1-based index>``.
    """

    def __init__(self, config, *, reusable_kind=None, max_reusable_seeds=8,
                 max_selection_seeds=8, max_protected_seeds=8, prerequisites=None):
        if not isinstance(config, dict) or not config:
            raise PanelError("panels must be a nonempty mapping")
        if any(not isinstance(name, str) or not name for name in config):
            raise PanelError("panel names must be nonempty strings")
        if reusable_kind is None:
            candidates = [name for name in ("exploration", "development_pool") if name in config]
            if len(candidates) != 1:
                raise PanelError("declare one reusable_kind")
            reusable_kind = candidates[0]
        if not isinstance(reusable_kind, str) or reusable_kind not in config:
            raise PanelError("reusable_kind must name a declared panel")
        for value in (max_reusable_seeds, max_selection_seeds, max_protected_seeds):
            if type(value) is not int or value < 1:
                raise PanelError("panel capacities must be positive integers")
        self.reusable_kind = reusable_kind
        self.reusable = _integers(config[reusable_kind], reusable_kind)
        self.exploration = self.reusable  # Existing session code's reusable-seed interface.
        self.max_selection_seeds = max_selection_seeds
        self.protected = {}
        for name, groups in config.items():
            if name == reusable_kind:
                continue
            if not isinstance(groups, list) or not groups:
                raise PanelError(f"{name} must contain at least one fold")
            self.protected[name] = tuple(_integers(group, f"{name} fold") for group in groups)
        flattened = list(self.reusable)
        for groups in self.protected.values():
            for group in groups:
                flattened.extend(group)
        if len(set(flattened)) != len(flattened):
            raise PanelError("development fold seeds must be globally disjoint")
        if len(self.reusable) > max_reusable_seeds:
            raise PanelError(f"{reusable_kind} may contain at most {max_reusable_seeds} seeds")
        if any(len(group) > max_protected_seeds for groups in self.protected.values() for group in groups):
            raise PanelError(f"protected folds may contain at most {max_protected_seeds} seeds")
        prerequisites = {} if prerequisites is None else prerequisites
        if not isinstance(prerequisites, dict):
            raise PanelError("prerequisites must be a mapping of protected panel names")
        self.prerequisites = {}
        for name, before in prerequisites.items():
            if (name not in self.protected or not isinstance(before, list) or not before
                    or any(not isinstance(item, str) or item not in self.protected or item == name for item in before)
                    or len(set(before)) != len(before)):
                raise PanelError("prerequisites must reference distinct other protected panels")
            self.prerequisites[name] = tuple(before)
        pending = set(self.protected)
        while pending:
            ready = {name for name in pending if not pending.intersection(self.prerequisites.get(name, ()))}
            if not ready:
                raise PanelError("panel prerequisites must not contain cycles")
            pending.difference_update(ready)
        self.used = {name: 0 for name in self.protected}

    def preview(self, kind=None, seeds=None):
        kind = self.reusable_kind if kind is None else kind
        if kind == self.reusable_kind:
            selected = self.reusable[:1] if seeds is None else _integers(seeds, kind)
            if not 1 <= len(selected) <= self.max_selection_seeds or not set(selected).issubset(self.reusable):
                raise PanelError(f"choose one to {self.max_selection_seeds} seeds from the declared {kind} fold")
            return PanelSelection(kind, kind, tuple(selected))
        if kind not in self.protected:
            raise PanelError("fold must be " + ", ".join((self.reusable_kind, *self.protected)))
        if seeds not in (None, []):
            raise PanelError("protected folds choose their predeclared seeds; omit seeds")
        for before in self.prerequisites.get(kind, ()):
            if self.used[before] == 0:
                raise PanelError(f"consume a {before} fold before {kind}")
        index = self.used[kind]
        if index >= len(self.protected[kind]):
            raise PanelError(f"no unused {kind} fold remains")
        return PanelSelection(kind, f"{kind}-{index + 1}", self.protected[kind][index])

    def claim(self, kind=None, seeds=None):
        selection = self.preview(kind, seeds)
        if selection.kind != self.reusable_kind:
            self.used[selection.kind] += 1
        return selection

    def snapshot(self):
        return {
            self.reusable_kind: {"seeds": list(self.reusable), "reusable": True},
            **{
                name: {
                    "folds_total": len(groups),
                    "folds_consumed": self.used[name],
                    "folds_remaining": len(groups) - self.used[name],
                }
                for name, groups in self.protected.items()
            },
        }

    def all_seeds(self):
        return frozenset(self.reusable).union(
            seed for groups in self.protected.values() for group in groups for seed in group)
