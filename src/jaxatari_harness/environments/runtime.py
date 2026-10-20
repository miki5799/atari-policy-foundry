"""Trusted multigame CPU substrate. Never export this file to a learner."""
from __future__ import annotations
from typing import Any, NamedTuple
from pathlib import Path
import importlib
import copy
import os
import random
import subprocess

from ..installation import local_root
LOCAL = local_root()
os.environ["JAX_PLATFORMS"] = "cpu"
os.environ.setdefault("MPLCONFIGDIR", str(LOCAL / "matplotlib"))
# Preserve installed platformdirs asset resolution (current installation contract).
import jax
import jax.numpy as jnp
import numpy as np
from .projection import Projector
from .legacy_snapshots import LegacySnapshots

ACTION_NAMES = ("NOOP", "FIRE", "UP", "RIGHT", "LEFT", "DOWN", "UPRIGHT", "UPLEFT", "DOWNRIGHT", "DOWNLEFT", "UPFIRE", "RIGHTFIRE", "LEFTFIRE", "DOWNFIRE", "UPRIGHTFIRE", "UPLEFTFIRE", "DOWNRIGHTFIRE", "DOWNLEFTFIRE")
# Added bindings: f00d4e95869338cc282c772eca804678339b4096 (DonkeyKong),
# 98059e74c84bf253352a4858da6ce8691debac00 (Asterix), each source path
# research/jaxatari/scaffolds/common/runtime.py. Existing kernels stay shared.
CLASSES = {"donkeykong": "JaxDonkeyKong", "asterix": "JaxAsterix", "kingkong": "JaxKingKong", "pong": "JaxPong", "frostbite": "JaxFrostbite", "kangaroo": "JaxKangaroo", "montezumarevenge": "JaxMontezumaRevenge", "mspacman": "JaxPacman", "seaquest": "JaxSeaquest"}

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


class Runtime(LegacySnapshots):
    def __init__(self, game, *, training=False, max_decisions=27000, sticky_probability=0.25,
                 startup_noops=None, native_seed_mapping="v4-split-first"):
        if game not in CLASSES: raise ValueError("unsupported game")
        if max_decisions < 1: raise ValueError("limits must be positive")
        if native_seed_mapping not in ("v4-split-first", "direct"):
            raise ValueError("unsupported native seed mapping")
        if startup_noops is not None:
            expected_start = {"min": 0, "max": 30, "distribution": "uniform", "seed_xor": 0xA57A_2026}
            if (startup_noops != expected_start or sticky_probability != 0
                    or native_seed_mapping != "direct"):
                raise ValueError("natural startup requires uniform 0..30 decisions, its declared stream, direct native seeds and no sticky actions")
        self.startup_noops = None if startup_noops is None else dict(startup_noops)
        self.native_seed_mapping = native_seed_mapping
        self.game = game
        self._env = getattr(importlib.import_module("jaxatari.games.jax_" + game), CLASSES[game])()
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
        self.max_decisions = int(max_decisions)
        self.total_native_frames = 0
        self.total_decisions = 0
        self._state = None
        self._done = True
        self.last_start_noops = 0
        self.last_start_native_frames = 0
        self.startup_terminated = False
        self._advance = make_advance(lambda state, action: self._env.step(state, self._action_map[action]), self._pack, sticky_probability=sticky_probability)

    def fork(self):
        """Independent mutable episode state, shared pure JIT kernel and sensor."""
        child = copy.copy(self)
        child._reset_legacy_snapshots()
        child.total_native_frames = child.total_decisions = 0
        child._state, child._done = None, True
        return child

    def reset(self, seed):
        if not isinstance(seed, int) or not 0 <= seed < 2**32:
            raise ValueError("seed must be a uint32 integer")
        key = jax.random.PRNGKey(seed)
        game_key, sticky_key = (jax.random.split(key) if self.native_seed_mapping == "v4-split-first"
                                else (key, key))
        obs, native = self._env.reset(game_key)
        self._state = RuntimeState(native, sticky_key, jnp.int32(0),
                                   jnp.int32(0), jnp.int32(0), jnp.bool_(False))
        self._done = False
        before = self.total_native_frames
        executed_noops = 0
        for _ in range(self.start_noops(seed)):
            self._state, output = self._advance(self._state, jnp.int32(0))
            packed = np.asarray(output)
            self.total_native_frames += int(packed[-3])
            executed_noops += 1
            if bool(packed[-4]):
                self._done = True
                break
        self.last_start_noops = executed_noops
        self.last_start_native_frames = self.total_native_frames - before
        self.startup_terminated = self._done
        # Startup contributes native frames, but not policy decisions or reward.
        self._state = self._state._replace(episode_step=jnp.int32(0))
        return self._decode(np.asarray(self._pack(self._state.native)), 0)

    def start_noops(self, seed):
        """Planned repeat-four NOOP decisions; the Broker reserves before reset.

        Source natural-control samples an independent Python RNG stream. Reset
        may execute fewer decisions/frames on native termination; metadata and
        total_native_frames report actual work for the Broker's settlement.
        """
        if not isinstance(seed, int) or not 0 <= seed < 2**32:
            raise ValueError("seed must be a uint32 integer")
        if self.startup_noops is None:
            return 0
        spec = self.startup_noops
        return random.Random(seed ^ spec["seed_xor"]).randrange(spec["min"], spec["max"] + 1)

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
        truncated = not terminated and int(decision) >= self.max_decisions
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
        return self._state, self._done, self.max_decisions

    def activate(self, saved):
        if not self.training:
            raise PermissionError("activate is learning-only")
        self._state, self._done, self.max_decisions = saved

    def reseed_sticky(self, seed):
        if not self.training:
            raise PermissionError("continuation variants are learning-only")
        self._state = self._state._replace(sticky_key=jax.random.PRNGKey(seed))
