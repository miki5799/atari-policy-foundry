"""Object-only Seaquest environments with a hard capability split.

ArtifactEnvironment exposes reset/step only. SearchEnvironment additionally
exposes opaque clone/restore. Both use identical target dynamics and return the
same versioned OCAtari RAM-object observations. Neither returns raw RAM, RGB,
the sticky RNG, or the wrapper's realized per-frame action sequence.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import Any

from ocatari.ram import seaquest as _seaquest_ram  # noqa: F401
from ocatari.ram.extract_ram_info import detect_objects_ram, init_objects

from .infrastructure.environment_backend import (
    ACTION_MEANINGS,
    DEFAULT_FRAMESKIP,
    DEFAULT_REPEAT_ACTION_PROBABILITY,
    SeaquestEnv,
)

from .contracts import ObjectObservation, PolicyObservation, StepTransition


OBJECT_CONTRACT_VERSION = "ocatari-seaquest-ram-objects-v1"


@dataclass(frozen=True)
class _OpaqueSearchSnapshot:
    backend_snapshot: Any
    detector_objects: Any


class _ObjectEnvironmentBase:
    def __init__(
        self,
        *,
        seed: int | None = None,
        frameskip: int = DEFAULT_FRAMESKIP,
        repeat_action_probability: float = DEFAULT_REPEAT_ACTION_PROBABILITY,
    ) -> None:
        self.__backend = SeaquestEnv(
            seed=seed,
            frameskip=frameskip,
            repeat_action_probability=repeat_action_probability,
        )
        self._detector_objects = init_objects("Seaquest", hud=True)

    @property
    def action_meanings(self) -> tuple[str, ...]:
        return ACTION_MEANINGS

    @property
    def frameskip(self) -> int:
        return self.__backend.frameskip

    @property
    def repeat_action_probability(self) -> float:
        return self.__backend.repeat_action_probability

    @property
    def object_contract_version(self) -> str:
        return OBJECT_CONTRACT_VERSION

    def reset(self, seed: int | None = None) -> PolicyObservation:
        private_observation = self.__backend.reset(seed=seed)
        self._detector_objects = init_objects("Seaquest", hud=True)
        return self._public_observation(private_observation)

    def step(self, action: int | str) -> StepTransition:
        transition = self.__backend.step(action)
        return StepTransition(
            observation=self._public_observation(transition.observation),
            reward=transition.reward,
            terminated=transition.terminated,
            truncated=transition.truncated,
        )

    def close(self) -> None:
        self.__backend.close()

    def __enter__(self) -> _ObjectEnvironmentBase:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _public_observation(self, private_observation: Any) -> PolicyObservation:
        detect_objects_ram(
            self._detector_objects,
            private_observation.ram,
            "Seaquest",
            True,
        )
        objects = []
        for obj in self._detector_objects:
            if not obj:
                continue
            orientation = getattr(obj, "orientation", None)
            if hasattr(orientation, "name"):
                orientation = orientation.name
            value = getattr(obj, "value", None)
            objects.append(
                ObjectObservation(
                    category=str(obj.category),
                    x=float(obj.x),
                    y=float(obj.y),
                    width=float(obj.w),
                    height=float(obj.h),
                    hud=bool(obj.hud),
                    orientation=orientation,
                    value=value if isinstance(value, (int, float)) else None,
                )
            )
        return PolicyObservation(
            objects=tuple(objects),
            episode_step=private_observation.episode_step,
        )

class ArtifactEnvironment(_ObjectEnvironmentBase):
    """Deployment surface: object observations and primitive actions only."""


class SearchEnvironment(_ObjectEnvironmentBase):
    """Search surface: identical observations plus opaque counterfactuals."""

    def clone_state(self) -> object:
        backend = self._ObjectEnvironmentBase__backend
        return _OpaqueSearchSnapshot(
            backend_snapshot=backend.clone_state(),
            detector_objects=copy.deepcopy(self._detector_objects),
        )

    def restore_state(self, snapshot: object) -> PolicyObservation:
        if not isinstance(snapshot, _OpaqueSearchSnapshot):
            raise TypeError("snapshot was not created by this search interface")
        backend = self._ObjectEnvironmentBase__backend
        private_observation = backend.restore_state(snapshot.backend_snapshot)
        self._detector_objects = copy.deepcopy(snapshot.detector_objects)
        return self._public_observation(private_observation)
