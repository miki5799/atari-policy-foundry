"""Game-agnostic ALE backend with continuation-exact snapshots.

Sticky actions are sampled explicitly per emulated frame so that the sticky RNG
state is part of the snapshot.  Without that, a restored branch silently
diverges from the trajectory it was supposed to continue, and every
clone-derived measurement built on it is wrong.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import Any, Mapping

import ale_py
import gymnasium as gym
import numpy as np


ACTION_MEANINGS = (
    "NOOP", "FIRE", "UP", "RIGHT", "LEFT", "DOWN",
    "UPRIGHT", "UPLEFT", "DOWNRIGHT", "DOWNLEFT",
    "UPFIRE", "RIGHTFIRE", "LEFTFIRE", "DOWNFIRE",
    "UPRIGHTFIRE", "UPLEFTFIRE", "DOWNRIGHTFIRE", "DOWNLEFTFIRE",
)
ACTION_IDS = {name: index for index, name in enumerate(ACTION_MEANINGS)}
RAM_SHAPE = (128,)


@dataclass(frozen=True)
class RawObservation:
    ram: np.ndarray
    lives: int
    episode_step: int
    frame_number: int


@dataclass(frozen=True)
class RawStep:
    observation: RawObservation
    reward: float
    terminated: bool
    truncated: bool


@dataclass(frozen=True)
class Snapshot:
    ale_state: Any
    observation: RawObservation
    seed: int | None
    sticky_rng_state: Mapping[str, Any]
    previous_action: int


class AtariBackend:
    def __init__(
        self,
        environment_id: str,
        *,
        seed: int | None = None,
        frameskip: int = 4,
        repeat_action_probability: float = 0.25,
    ) -> None:
        if frameskip < 1:
            raise ValueError("frameskip must be at least 1")
        if not 0.0 <= repeat_action_probability <= 1.0:
            raise ValueError("repeat_action_probability must be in [0, 1]")
        gym.register_envs(ale_py)
        self.environment_id = environment_id
        self.frameskip = frameskip
        self.repeat_action_probability = repeat_action_probability
        self.default_seed = seed
        self.current_seed: int | None = None
        self.episode_step = 0
        self._previous_action = ACTION_IDS["NOOP"]
        self._sticky_rng = np.random.default_rng()
        self._env = gym.make(
            environment_id,
            obs_type="ram",
            frameskip=1,
            repeat_action_probability=0.0,
            full_action_space=True,
            max_episode_steps=None,
        )
        actual = tuple(self._env.unwrapped.get_action_meanings())
        if actual != ACTION_MEANINGS:
            self._env.close()
            raise RuntimeError(
                f"{environment_id} action contract changed: expected the full "
                f"18-action space, received {actual}"
            )

    @property
    def action_meanings(self) -> tuple[str, ...]:
        return ACTION_MEANINGS

    def action_id(self, action: int | str) -> int:
        if isinstance(action, str):
            try:
                return ACTION_IDS[action.strip().upper()]
            except KeyError as exc:
                raise ValueError(f"unknown action {action!r}") from exc
        value = int(action)
        if not 0 <= value < len(ACTION_MEANINGS):
            raise ValueError("action id must be in [0, 17]")
        return value

    def reset(self, seed: int | None = None) -> RawObservation:
        effective = self.default_seed if seed is None else seed
        self._env.reset(seed=effective)
        self._sticky_rng = self._new_sticky_rng(effective)
        self._previous_action = ACTION_IDS["NOOP"]
        self.current_seed = effective
        self.episode_step = 0
        return self.observe()

    def step(self, action: int | str) -> RawStep:
        requested = self.action_id(action)
        reward_total = 0.0
        terminated = truncated = False
        for _ in range(self.frameskip):
            realized = (
                self._previous_action
                if self._sticky_rng.random() < self.repeat_action_probability
                else requested
            )
            _, reward, terminated, truncated, _ = self._env.step(realized)
            self._previous_action = realized
            reward_total += float(reward)
            if terminated or truncated:
                break
        self.episode_step += 1
        return RawStep(self.observe(), reward_total, bool(terminated), bool(truncated))

    def observe(self) -> RawObservation:
        ale = self._env.unwrapped.ale
        ram = np.asarray(ale.getRAM(), dtype=np.uint8).copy()
        if ram.shape != RAM_SHAPE:
            raise RuntimeError(f"RAM contract changed: {ram.shape}")
        return RawObservation(
            ram=ram,
            lives=int(ale.lives()),
            episode_step=self.episode_step,
            frame_number=int(ale.getFrameNumber()),
        )

    def clone_state(self) -> Snapshot:
        ale = self._env.unwrapped.ale
        return Snapshot(
            ale_state=ale.cloneState(include_rng=True),
            observation=self.observe(),
            seed=self.current_seed,
            sticky_rng_state=copy.deepcopy(self._sticky_rng.bit_generator.state),
            previous_action=self._previous_action,
        )

    def restore_state(self, snapshot: Snapshot) -> RawObservation:
        ale = self._env.unwrapped.ale
        ale.restoreState(snapshot.ale_state)
        self.current_seed = snapshot.seed
        self.episode_step = snapshot.observation.episode_step
        self._previous_action = snapshot.previous_action
        self._sticky_rng.bit_generator.state = copy.deepcopy(
            snapshot.sticky_rng_state
        )
        restored = np.asarray(ale.getRAM(), dtype=np.uint8)
        if not np.array_equal(restored, snapshot.observation.ram):
            raise RuntimeError("restore did not reproduce the cloned RAM")
        return self.observe()

    def close(self) -> None:
        self._env.close()

    @staticmethod
    def _new_sticky_rng(seed: int | None) -> np.random.Generator:
        if seed is None:
            return np.random.default_rng()
        return np.random.default_rng(np.random.SeedSequence([seed, 0x5EA]))
