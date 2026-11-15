"""Shared execution order; family adapters retain their scientific contracts.

This module neither allocates panels nor starts processes itself. Production
adapters must supply those operations through the existing authoritative starter.
"""
from dataclasses import dataclass
from typing import Protocol

from .recipes import ResolvedRecipe


@dataclass(frozen=True)
class FrozenPolicy:
    path: str
    sha256: str
    format: str


class RunAdapter(Protocol):
    def prepare(self, recipe: ResolvedRecipe) -> None: ...
    def learn(self) -> None: ...
    def freeze(self) -> FrozenPolicy | None: ...
    def learning_result(self, policy: FrozenPolicy | None) -> dict: ...
    def complete(self, policy: FrozenPolicy | None, result: dict) -> None: ...
    def failed(self, phase: str, error: Exception) -> None: ...
    def close(self) -> None: ...


def execute(recipe: ResolvedRecipe, adapter: RunAdapter) -> dict:
    """One attempt, no retry, no archive side effect, no implicit success.

Adapter closure must stop its writers. Archival is a later storage operation;
completion of this function alone is not a claim that arbitrary writers ended.
    """
    phase = "prepare"
    failure = None
    try:
        adapter.prepare(recipe)
        phase = "learn"
        adapter.learn()
        phase = "freeze"
        policy = adapter.freeze()
        phase = "learning_result"
        result = adapter.learning_result(policy)
        phase = "complete"
        adapter.complete(policy, result)
        return result
    except BaseException as exc:
        failure = exc
        try:
            adapter.failed(phase, exc)
        except BaseException as reporting_error:
            exc.add_note(f"Failure reporting also failed: {type(reporting_error).__name__}")
        raise
    finally:
        try:
            adapter.close()
        except BaseException as close_error:
            if failure is None:
                raise
            failure.add_note(f"Closure also failed: {type(close_error).__name__}")
