"""Object-only environments with a hard capability split.

`ArtifactEnvironment` is the deployment surface: reset, step, close.
`ProbeEnvironment` adds opaque clone/restore for diagnosis.

Both expose `telemetry()`, which carries the emulator's own life counter.  That
is measurement plumbing, not policy input: `arcade.audit` rejects any artifact
that touches it.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import Any

from ocatari.ram.extract_ram_info import detect_objects_ram, init_objects
from ocatari.ram.game_objects import NoObject

from .contracts import ObjectObservation, PolicyObservation, StepTransition, Telemetry
from .games import GameConfig, load_game
from .infrastructure.backend import ACTION_MEANINGS, AtariBackend


@dataclass(frozen=True)
class OpaqueSnapshot:
    backend_snapshot: Any
    detector_objects: Any
    label: str = ""


class _ObjectEnvironmentBase:
    def __init__(
        self,
        game: str | GameConfig,
        *,
        seed: int | None = None,
        repeat_action_probability: float | None = None,
    ) -> None:
        config = load_game(game) if isinstance(game, str) else game
        self.config = config
        sticky = (
            config.repeat_action_probability
            if repeat_action_probability is None
            else repeat_action_probability
        )
        self.__backend = AtariBackend(
            config.environment_id,
            seed=seed,
            frameskip=config.frameskip,
            repeat_action_probability=sticky,
        )
        self._detector_objects = init_objects(config.ocatari_name, hud=True)
        self._telemetry = Telemetry(lives=0, episode_step=0, frame_number=0)

    # ---------------------------------------------------------------- surface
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
    def grounding(self) -> str:
        return self.config.grounding

    def reset(self, seed: int | None = None) -> PolicyObservation:
        raw = self.__backend.reset(seed=seed)
        self._detector_objects = init_objects(self.config.ocatari_name, hud=True)
        return self._public(raw)

    def step(self, action: int | str) -> StepTransition:
        step = self.__backend.step(action)
        return StepTransition(
            observation=self._public(step.observation),
            reward=step.reward,
            terminated=step.terminated,
            truncated=step.truncated,
        )

    def telemetry(self) -> Telemetry:
        """Privileged measurement channel.  Never pass this into a policy."""
        return self._telemetry

    def close(self) -> None:
        self.__backend.close()

    def __enter__(self):
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    # ----------------------------------------------------------------- detail
    def _public(self, raw) -> PolicyObservation:
        for index, obj in enumerate(self._detector_objects):
            # An extractor may write a raw tuple into its own object list --
            # OCAtari's Venture does, for the fourth Wall of room 3 -- and the
            # entry then breaks every later detection, not just its own frame.
            if not hasattr(obj, "_save_prev"):
                self._detector_objects[index] = NoObject()
        detect_objects_ram(
            self._detector_objects, raw.ram, self.config.ocatari_name, True
        )
        objects = []
        for obj in self._detector_objects:
            if not obj or not hasattr(obj, "category"):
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
        self._telemetry = Telemetry(
            lives=raw.lives,
            episode_step=raw.episode_step,
            frame_number=raw.frame_number,
        )
        return PolicyObservation(tuple(objects), raw.episode_step)


class ArtifactEnvironment(_ObjectEnvironmentBase):
    """Deployment surface: object observations and primitive actions only."""


class ProbeEnvironment(_ObjectEnvironmentBase):
    """Diagnosis surface: identical observations, opaque counterfactuals, RAM."""

    def ram(self) -> tuple[int, ...]:
        """Privileged RAM, for checking that an *instrument* is honest.

        Legitimate uses: confirming a death detector fires on the right
        decision, that a tracker has not swapped two objects, that a HUD value
        means what it appears to mean.

        Not a shortcut to the world model.  A fact known only from RAM may
        describe state that never appears in the object stream, and a
        controller shaped around it cannot survive the artifact boundary --
        `ArtifactEnvironment` has no `ram()` and `arcade.audit` rejects any
        artifact that reaches for one.  If a rule ends up sourced here, tag it
        `evidence: ram` in MECHANICS.md and find its public counterpart before
        a policy leans on it.
        """
        backend = self._ObjectEnvironmentBase__backend
        return tuple(int(v) for v in backend.observe().ram)

    def clone_state(self, label: str = "") -> OpaqueSnapshot:
        backend = self._ObjectEnvironmentBase__backend
        return OpaqueSnapshot(
            backend_snapshot=backend.clone_state(),
            detector_objects=copy.deepcopy(self._detector_objects),
            label=label,
        )

    def restore_state(self, snapshot: OpaqueSnapshot) -> PolicyObservation:
        if not isinstance(snapshot, OpaqueSnapshot):
            raise TypeError("snapshot was not created by this probe interface")
        backend = self._ObjectEnvironmentBase__backend
        raw = backend.restore_state(snapshot.backend_snapshot)
        self._detector_objects = copy.deepcopy(snapshot.detector_objects)
        return self._public(raw)
