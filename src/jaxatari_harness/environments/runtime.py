"""Trusted multigame CPU substrate. Never export this file to a learner."""
from __future__ import annotations
from typing import Any, NamedTuple
import importlib
import copy
import math
import os
import random

from ..installation import local_root
LOCAL = local_root()
os.environ["JAX_PLATFORMS"] = "cpu"
os.environ.setdefault("MPLCONFIGDIR", str(LOCAL / "matplotlib"))
# Preserve installed platformdirs asset resolution (current installation contract).
import jax
import jax.numpy as jnp
import numpy as np
from .projection import Projector

ACTION_NAMES = ("NOOP", "FIRE", "UP", "RIGHT", "LEFT", "DOWN", "UPRIGHT", "UPLEFT", "DOWNRIGHT", "DOWNLEFT", "UPFIRE", "RIGHTFIRE", "LEFTFIRE", "DOWNFIRE", "UPRIGHTFIRE", "UPLEFTFIRE", "DOWNRIGHTFIRE", "DOWNLEFTFIRE")
from ..resources import game_spec

class RuntimeState(NamedTuple):
    native: Any
    sticky_key: Any
    previous_action: Any
    frame_number: Any
    episode_step: Any
    terminated: Any


def make_advance(native_step, project, frameskip=4, sticky_probability=0.25):
    """Build compiled transition. Also injectable for semantic tests.

    native_step(state, action) returns (observation, state, reward, done, info).
    project(state) returns a flat vector containing only approved observation.
    """
    if frameskip < 1 or not 0 <= sticky_probability <= 1:
        raise ValueError("invalid frameskip/sticky probability")

    sticky_probability = float(sticky_probability)

    @jax.jit
    def advance(state, requested_action):
        def one_frame(_, carry):
            current, reward = carry

            def execute(carry):
                current, reward = carry
                if sticky_probability == 0:
                    next_key, action = current.sticky_key, requested_action
                else:
                    next_key, sample_key = jax.random.split(current.sticky_key)
                    sticky = jax.random.bernoulli(sample_key, sticky_probability)
                    action = jnp.where(sticky, current.previous_action, requested_action)
                _, native, gain, done, _ = native_step(current.native, action)
                updated = current._replace(
                    native=native, sticky_key=next_key, previous_action=action,
                    frame_number=current.frame_number + 1, terminated=done,
                )
                return updated, reward + gain.astype(jnp.float32)

            return jax.lax.cond(current.terminated, lambda c: c, execute, carry)

        updated, reward = jax.lax.fori_loop(
            0, frameskip, one_frame, (state, jnp.float32(0)),
        )
        updated = updated._replace(episode_step=state.episode_step + 1)
        # A single small host transfer; the full native tree stays in JAX.
        output = jnp.concatenate((project(updated.native), jnp.array([
            reward, updated.terminated,
            updated.frame_number - state.frame_number,
            updated.episode_step, updated.frame_number,
        ], dtype=jnp.float32)))
        return updated, output

    return advance


class Runtime:
    def __init__(self, game, *, training=False, max_decisions=27000, sticky_probability=0.25,
                 startup=None):
        from ..configuration import startup_protocol
        binding = game_spec(game)
        if max_decisions is not None and max_decisions < 1: raise ValueError("limits must be positive")
        if startup is None:
            startup = startup_protocol(game, 'noops')
        mode = 'none' if startup.get('noop_native_frames') is None else 'noops'
        if startup != startup_protocol(game, mode):
            raise ValueError("unsupported start protocol for this game")
        self._activation = ACTION_NAMES.index(startup['activation']) if startup['activation'] else None
        self._noop_range = startup['noop_native_frames']
        self.game = game
        self._env = getattr(importlib.import_module("jaxatari.games.jax_" + game), binding['runtime_class'])()
        actual = np.asarray(self._env.action_set if game == "mspacman" else self._env.ACTION_SET).tolist()
        expected = [0,2,3,4,5,6,7,8,9] if game in ("mspacman", "asterix") else [0, 1, 3, 4, 11, 12] if game == "pong" else list(range(6)) if game == "kingkong" else list(range(18))
        if actual != expected: raise RuntimeError("unexpected upstream action mapping")
        # Pong's ALE RIGHT/LEFT mean paddle up/down. Unused vertical bits are ignored.
        # Keep a common full ALE action vocabulary; translate to compact native indices.
        mapping = [0,1,0,2,3,0,2,3,2,3,1,4,5,1,4,5,4,5] if game == "pong" else list(range(18))
        # Unlike Pong, pinned Ms. Pac-Man step consumes ALE IDs directly,
        # despite its compact action_space description. FIRE has no game meaning.
        if game == "mspacman":
            mapping = [0,0,2,3,4,5,6,7,8,9,2,3,4,5,6,7,8,9]
        if game == "kingkong":
            # Fire wins over direction; diagonals use their vertical component.
            mapping = [0,1,2,3,4,5,2,2,5,5,1,1,1,1,1,1,1,1]
        if game == "asterix":
            # Source v2 binding repairs only this instance's compact decoding;
            # the pinned upstream source/other game instances remain unchanged.
            self._env.ACTION_SET = jnp.arange(9, dtype=jnp.int32)
            mapping = [0,0,1,2,3,4,5,6,7,8,1,2,3,4,5,6,7,8]
        self._action_map = jnp.array(mapping, dtype=jnp.int32)
        self._sensor = Projector(game, self._env)
        self._pack = self._sensor.pack
        self._decode = self._sensor.decode
        self.training = bool(training)
        self.max_decisions = None if max_decisions is None else int(max_decisions)
        self.total_native_frames = 0
        self.total_decisions = 0
        self._state = None
        self._done = True
        self.startup = {}

        def native_step(state, action):
            return self._env.step(state, self._action_map[action])

        self._advance = make_advance(native_step, self._pack, sticky_probability=sticky_probability)
        self._start_frame = make_advance(native_step, self._pack, frameskip=1, sticky_probability=0)

    def fork(self):
        """Independent mutable episode state, shared pure JIT kernel and sensor."""
        child = copy.copy(self)
        child.total_native_frames = child.total_decisions = 0
        child._state, child._done = None, True
        child.startup = {}
        return child

    def startup_actions(self, seed):
        if type(seed) is not int or not 0 <= seed < 2**32:
            raise ValueError("seed must be a uint32 integer")
        count = random.Random(seed ^ 0xA57A_2026).randint(*self._noop_range) if self._noop_range else 0
        activation = () if self._activation is None else (self._activation,)
        return activation + (0,) * count

    def reset(self, seed):
        actions = self.startup_actions(seed)
        self._state, self._done = None, True
        self.startup = dict(activation_native_frames=0, noop_native_frames=0,
                            startup_native_frames=0, startup_reward=0.0, startup_terminated=False)
        game_key, sticky_key = jax.random.split(jax.random.PRNGKey(seed))
        _, native = self._env.reset(game_key)
        self._state = RuntimeState(native, sticky_key, jnp.int32(0),
                                   jnp.int32(0), jnp.int32(0), jnp.bool_(False))
        for action in actions:
            self._state, output = self._start_frame(self._state, jnp.int32(action))
            reward, terminal, frames = np.asarray(output)[-5:-2]
            self.total_native_frames += int(frames)
            self.startup['startup_native_frames'] += int(frames)
            self.startup['activation_native_frames' if action else 'noop_native_frames'] += int(frames)
            gain = self.startup['startup_reward'] + float(reward)
            if not math.isfinite(gain):
                raise RuntimeError("invalid environment startup reward")
            self.startup['startup_reward'] = gain
            if bool(terminal):
                self.startup['startup_terminated'] = True
                break
        # Policy accounting and sticky memory begin at handoff. Native state
        # includes the activation and NOOP frames already executed.
        self._state = self._state._replace(previous_action=jnp.int32(0), frame_number=jnp.int32(0),
                                           episode_step=jnp.int32(0))
        observation = self._decode(np.asarray(self._pack(self._state.native)), 0)
        self._done = self.startup['startup_terminated']
        return observation

    def step(self, action):
        if self._done or self._state is None:
            raise RuntimeError("reset or restore a nonterminal snapshot before step")
        if isinstance(action, str):
            try:
                action = ACTION_NAMES.index(action.upper())
            except ValueError:
                raise ValueError("unknown action") from None
        if isinstance(action, bool) or not isinstance(action, (int, np.integer)) or not 0 <= action < 18:
            raise ValueError("action must be an integer 0..17 or an action name")
        self._state, output = self._advance(self._state, jnp.int32(action))
        packed = np.asarray(output)
        reward, terminal, frames, decision, frame_number = packed[-5:]
        terminated = bool(terminal)
        truncated = not terminated and self.max_decisions is not None and int(decision) >= self.max_decisions
        self._done = terminated or truncated
        self.total_native_frames += int(frames)
        self.total_decisions += 1
        return {
            "observation": self._decode(packed[:-5], int(decision)),
            "reward": float(reward), "terminated": terminated, "truncated": truncated,
            "termination_reason": "game_over" if terminated else "decision_guard" if truncated else None,
            "native_frames": int(frames), "episode_native_frames": int(frame_number),
        }

    def capture(self):
        """Trusted-only continuation value; never serialize native state publicly."""
        if not self.training:
            raise PermissionError("capture is learning-only")
        return self._state, self._done, self.max_decisions, dict(self.startup)

    def activate(self, saved):
        if not self.training:
            raise PermissionError("activate is learning-only")
        self._state, self._done, self.max_decisions, startup = saved
        self.startup = dict(startup)

    def reseed_sticky(self, seed):
        if not self.training:
            raise PermissionError("continuation variants are learning-only")
        self._state = self._state._replace(sticky_key=jax.random.PRNGKey(seed))
