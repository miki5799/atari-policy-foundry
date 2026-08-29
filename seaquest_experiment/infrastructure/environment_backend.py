"""Internal continuation-exact Seaquest emulator backend.

This module is consumed by the object-only public adapters in ``object_env``.
It is not a policy interface. Target sticky actions are sampled explicitly per
emulated frame so their random state and previous realized action can be cloned
exactly.
"""

from __future__ import annotations

import argparse
import copy
import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, TypeAlias

import ale_py
import gymnasium as gym
import numpy as np


ENVIRONMENT_ID = "ALE/Seaquest-v5"
SCREEN_SHAPE = (210, 160, 3)
RAM_SHAPE = (128,)
DEFAULT_FRAMESKIP = 4
DEFAULT_REPEAT_ACTION_PROBABILITY = 0.25
ACTION_MEANINGS = (
    "NOOP",
    "FIRE",
    "UP",
    "RIGHT",
    "LEFT",
    "DOWN",
    "UPRIGHT",
    "UPLEFT",
    "DOWNRIGHT",
    "DOWNLEFT",
    "UPFIRE",
    "RIGHTFIRE",
    "LEFTFIRE",
    "DOWNFIRE",
    "UPRIGHTFIRE",
    "UPLEFTFIRE",
    "DOWNRIGHTFIRE",
    "DOWNLEFTFIRE",
)
ACTION_IDS = {meaning: index for index, meaning in enumerate(ACTION_MEANINGS)}
Action: TypeAlias = int | str


@dataclass(frozen=True)
class Observation:
    """A copy-safe snapshot of the policy-visible state."""

    pixels: np.ndarray
    ram: np.ndarray
    info: Mapping[str, Any]
    episode_step: int
    episode_return: float


@dataclass(frozen=True)
class StepResult:
    observation: Observation
    reward: float
    terminated: bool
    truncated: bool

    @property
    def done(self) -> bool:
        return self.terminated or self.truncated


@dataclass(frozen=True)
class EpisodeResult:
    seed: int | None
    episode_return: float
    steps: int
    outcome: str
    final_observation: Observation

    def summary(self) -> dict[str, Any]:
        """Return the compact JSON-serializable end-to-end result."""

        return {
            "seed": self.seed,
            "return": self.episode_return,
            "steps": self.steps,
            "outcome": self.outcome,
        }


@dataclass(frozen=True)
class Snapshot:
    """Opaque in-memory emulator and wrapper continuation state."""

    ale_state: Any
    observation: Observation
    seed: int | None
    system_state: bool
    sticky_rng_state: dict[str, Any]
    previous_action: int


class SeaquestEnv:
    """Small wrapper around Seaquest with exact target-dynamics snapshots."""

    def __init__(
        self,
        *,
        seed: int | None = None,
        frameskip: int = DEFAULT_FRAMESKIP,
        repeat_action_probability: float = DEFAULT_REPEAT_ACTION_PROBABILITY,
        render_mode: str = "rgb_array",
    ) -> None:
        if frameskip < 1:
            raise ValueError("frameskip must be at least 1")
        if not 0.0 <= repeat_action_probability <= 1.0:
            raise ValueError("repeat_action_probability must be in [0, 1]")

        gym.register_envs(ale_py)
        self.default_seed = seed
        self.frameskip = frameskip
        self.repeat_action_probability = repeat_action_probability
        self.current_seed: int | None = None
        self.episode_step = 0
        self.episode_return = 0.0
        self._last_pixels: np.ndarray | None = None
        self._last_info: dict[str, Any] = {}
        self._previous_action = ACTION_IDS["NOOP"]
        self._sticky_rng = np.random.default_rng()

        self._env = gym.make(
            ENVIRONMENT_ID,
            obs_type="rgb",
            render_mode=render_mode,
            frameskip=1,
            repeat_action_probability=0.0,
            full_action_space=True,
            max_episode_steps=None,
        )

        actual_meanings = tuple(self._env.unwrapped.get_action_meanings())
        if actual_meanings != ACTION_MEANINGS:
            self._env.close()
            raise RuntimeError(
                "Seaquest ALE action contract changed: "
                f"expected {ACTION_MEANINGS}, received {actual_meanings}"
            )
        if self._env.action_space.n != len(ACTION_MEANINGS):
            self._env.close()
            raise RuntimeError("Seaquest must expose the full 18-action space")

    @property
    def action_meanings(self) -> tuple[str, ...]:
        return ACTION_MEANINGS

    def action_id(self, action: Action) -> int:
        if isinstance(action, str):
            normalized = action.strip().upper()
            try:
                return ACTION_IDS[normalized]
            except KeyError as exc:
                raise ValueError(
                    f"unknown Seaquest action {action!r}; expected one of "
                    f"{ACTION_MEANINGS}"
                ) from exc

        action_id = int(action)
        if not 0 <= action_id < len(ACTION_MEANINGS):
            raise ValueError("Seaquest action id must be in [0, 17]")
        return action_id

    def reset(self, seed: int | None = None) -> Observation:
        effective_seed = self.default_seed if seed is None else seed
        if effective_seed is not None and effective_seed < 0:
            raise ValueError("seed must be non-negative or None")

        pixels, info = self._env.reset(seed=effective_seed)
        self._sticky_rng = self._new_sticky_rng(effective_seed)
        self._previous_action = ACTION_IDS["NOOP"]
        self.current_seed = effective_seed
        self.episode_step = 0
        self.episode_return = 0.0
        self._last_pixels = self._validate_pixels(pixels)
        self._last_info = dict(info)
        return self.observe()

    def step(self, action: Action) -> StepResult:
        requested_action = self.action_id(action)
        total_reward = 0.0
        terminated = False
        truncated = False

        for _ in range(self.frameskip):
            if self._sticky_rng.random() < self.repeat_action_probability:
                realized_action = self._previous_action
            else:
                realized_action = requested_action

            pixels, reward, terminated, truncated, info = self._env.step(
                realized_action
            )
            self._previous_action = realized_action
            total_reward += float(reward)
            self._last_pixels = self._validate_pixels(pixels)
            self._last_info = dict(info)
            if terminated or truncated:
                break

        self.episode_step += 1
        self.episode_return += total_reward
        return StepResult(
            observation=self.observe(),
            reward=total_reward,
            terminated=bool(terminated),
            truncated=bool(truncated),
        )

    def observe(self) -> Observation:
        if self._last_pixels is None:
            raise RuntimeError("reset() must be called before observing the game")
        ram = np.asarray(self._env.unwrapped.ale.getRAM(), dtype=np.uint8).copy()
        if ram.shape != RAM_SHAPE:
            raise RuntimeError(
                f"Seaquest RAM contract changed: expected {RAM_SHAPE}, got {ram.shape}"
            )
        return Observation(
            pixels=self._last_pixels.copy(),
            ram=ram,
            info=dict(self._last_info),
            episode_step=self.episode_step,
            episode_return=self.episode_return,
        )

    def render(self) -> np.ndarray:
        if self._last_pixels is None:
            raise RuntimeError("reset() must be called before rendering the game")
        return self._last_pixels.copy()

    def clone_state(self, *, system_state: bool = False) -> Snapshot:
        """Clone ALE and all wrapper-owned stochastic continuation state."""

        observation = self.observe()
        ale = self._env.unwrapped.ale
        ale_state = (
            ale.cloneSystemState()
            if system_state
            else ale.cloneState(include_rng=True)
        )
        return Snapshot(
            ale_state=ale_state,
            observation=observation,
            seed=self.current_seed,
            system_state=system_state,
            sticky_rng_state=copy.deepcopy(self._sticky_rng.bit_generator.state),
            previous_action=self._previous_action,
        )

    def restore_state(self, snapshot: Snapshot) -> Observation:
        ale = self._env.unwrapped.ale
        if snapshot.system_state:
            ale.restoreSystemState(snapshot.ale_state)
        else:
            ale.restoreState(snapshot.ale_state)

        self.current_seed = snapshot.seed
        self.episode_step = snapshot.observation.episode_step
        self.episode_return = snapshot.observation.episode_return
        self._last_pixels = snapshot.observation.pixels.copy()
        self._last_info = dict(snapshot.observation.info)
        self._previous_action = snapshot.previous_action
        self._sticky_rng.bit_generator.state = copy.deepcopy(
            snapshot.sticky_rng_state
        )

        restored_ram = np.asarray(ale.getRAM(), dtype=np.uint8)
        if not np.array_equal(restored_ram, snapshot.observation.ram):
            raise RuntimeError("ALE restore did not reproduce the cloned RAM")
        return self.observe()

    def run_episode(
        self,
        select_action: Callable[[Observation], Action],
        *,
        seed: int | None = None,
        max_steps: int = 100_000,
        on_step: Callable[[StepResult], None] | None = None,
    ) -> EpisodeResult:
        """Run until natural termination/truncation or an explicit guard."""

        if max_steps < 1:
            raise ValueError("max_steps must be at least 1")
        observation = self.reset(seed=seed)
        outcome = "guard"
        for _ in range(max_steps):
            result = self.step(select_action(observation))
            observation = result.observation
            if on_step is not None:
                on_step(result)
            if result.terminated:
                outcome = "terminated"
                break
            if result.truncated:
                outcome = "truncated"
                break
        return EpisodeResult(
            seed=self.current_seed,
            episode_return=self.episode_return,
            steps=self.episode_step,
            outcome=outcome,
            final_observation=observation,
        )

    def close(self) -> None:
        self._env.close()

    def __enter__(self) -> SeaquestEnv:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    @staticmethod
    def _new_sticky_rng(seed: int | None) -> np.random.Generator:
        if seed is None:
            return np.random.default_rng()
        return np.random.default_rng(np.random.SeedSequence([seed, 0x5EA]))

    @staticmethod
    def _validate_pixels(pixels: Any) -> np.ndarray:
        array = np.asarray(pixels, dtype=np.uint8)
        if array.shape != SCREEN_SHAPE:
            raise RuntimeError(
                f"Seaquest RGB contract changed: expected {SCREEN_SHAPE}, "
                f"got {array.shape}"
            )
        return array.copy()


def _rollout_signature(
    env: SeaquestEnv, actions: Sequence[Action]
) -> list[tuple[float, bool, bool, bytes, bytes]]:
    signature = []
    for action in actions:
        result = env.step(action)
        signature.append(
            (
                result.reward,
                result.terminated,
                result.truncated,
                result.observation.ram.tobytes(),
                result.observation.pixels.tobytes(),
            )
        )
        if result.done:
            break
    return signature


def smoke(steps: int, seed: int) -> dict[str, Any]:
    """Exercise actions and verify continuation exactness after a foreign branch."""

    if steps < 1:
        raise ValueError("steps must be at least 1")
    with SeaquestEnv(seed=seed) as env:
        initial = env.reset()
        snapshot = env.clone_state()

        total_reward = 0.0
        done = False
        executed = 0
        for index in range(steps):
            result = env.step(index % len(ACTION_MEANINGS))
            total_reward += result.reward
            executed += 1
            if result.done:
                done = True
                break

        restored = env.restore_state(snapshot)
        probe = ("DOWN", "FIRE", "UPLEFT", "RIGHTFIRE", "NOOP")
        expected = _rollout_signature(env, probe)
        env.restore_state(snapshot)
        _rollout_signature(env, ("LEFT", "LEFTFIRE", "DOWNRIGHT", "FIRE"))
        env.restore_state(snapshot)
        replayed = _rollout_signature(env, probe)

        return {
            "environment": ENVIRONMENT_ID,
            "target_frameskip": env.frameskip,
            "target_repeat_action_probability": env.repeat_action_probability,
            "seed": seed,
            "steps": executed,
            "reward": total_reward,
            "done": done,
            "pixel_shape": list(initial.pixels.shape),
            "ram_shape": list(initial.ram.shape),
            "render_shape": list(env.render().shape),
            "actions": list(ACTION_MEANINGS),
            "clone_ram_exact": bool(np.array_equal(initial.ram, restored.ram)),
            "clone_pixels_exact": bool(
                np.array_equal(initial.pixels, restored.pixels)
            ),
            "continuation_exact_after_foreign_branch": expected == replayed,
        }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke-steps", type=int, default=18)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    print(json.dumps(smoke(args.smoke_steps, args.seed), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
