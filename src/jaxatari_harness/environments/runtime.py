"""Trusted multigame CPU substrate. Never export this file to a learner."""
from __future__ import annotations
from typing import Any, NamedTuple
import importlib
import copy
import os

from ..installation import SIMULATORS, local_root
from ..resources import game_spec
from .actions import ACTION_NAMES
LOCAL = local_root()
os.environ["JAX_PLATFORMS"] = "cpu"
os.environ.setdefault("MPLCONFIGDIR", str(LOCAL / "matplotlib"))
# Preserve installed platformdirs asset resolution (current installation contract).
import jax
import jax.numpy as jnp
import numpy as np
from .projection import Projector


class RuntimeState(NamedTuple):
    atari: Any
    frame_number: Any
    episode_step: Any
    terminated: Any


class StartPress:
    """Common action IDs, and the game's start press, beneath JAXtari's AtariWrapper.

    The wrapper runs its NOOP start on what reset returns, so the press comes
    before the NOOPs, not after them as with the wrapper's own first_fire.
    """

    def __init__(self, env, action_map, press):
        self._env, self._map, self._press = env, action_map, press

    def __getattr__(self, name):
        return getattr(self.__dict__['_env'], name)

    def reset(self, key):
        obs, state = self._env.reset(key)
        if self._press is not None:
            obs, state, *_ = self.step(state, self._press)
        return obs, state

    def step(self, state, action):
        return self._env.step(state, self._map[action])


def make_advance(wrapped_step, project, frameskip=4):
    """Build the compiled decision: frameskip wrapper steps, stopping at the game's end.

    wrapped_step(state, action) is AtariWrapper.step. project(state) returns a flat
    vector containing only approved observation.
    """
    if frameskip < 1:
        raise ValueError("invalid frameskip")

    @jax.jit
    def advance(state, requested_action):
        def one_frame(_, carry):
            current, reward = carry

            def execute(carry):
                current, reward = carry
                _, atari, gain, done, _, _ = wrapped_step(current.atari, requested_action)
                updated = current._replace(atari=atari, frame_number=current.frame_number + 1, terminated=done)
                return updated, reward + gain.astype(jnp.float32)

            return jax.lax.cond(current.terminated, lambda c: c, execute, carry)

        updated, reward = jax.lax.fori_loop(
            0, frameskip, one_frame, (state, jnp.float32(0)),
        )
        updated = updated._replace(episode_step=state.episode_step + 1)
        # A single small host transfer; the full native tree stays in JAX.
        output = jnp.concatenate((project(updated.atari), jnp.array([
            reward, updated.terminated,
            updated.frame_number - state.frame_number,
            updated.episode_step, updated.frame_number,
        ], dtype=jnp.float32)))
        return updated, output

    return advance


def action_id(action):
    if isinstance(action, str):
        try:
            action = ACTION_NAMES.index(action.upper())
        except ValueError:
            raise ValueError("unknown action") from None
    if isinstance(action, bool) or not isinstance(action, (int, np.integer)) or not 0 <= action < 18:
        raise ValueError("action must be an integer 0..17 or an action name")
    return action


class Runtime:
    """One game, compiled on first use. JAX keeps every Runtime's compiled code until the
    process ends, also after the Runtime is gone, so build one per process (more episodes:
    `fork`). A script that sweeps games or mods starts a process per Runtime or calls
    `jax.clear_caches()` after each; otherwise it grows by hundreds of MB per game or mod."""

    def __init__(self, game, *, training=False, max_decisions=27000, sticky_probability=0.25,
                 startup=None, mods=None, simulator='jaxtari-v1'):
        from ..configuration import startup_protocol
        binding = game_spec(game)
        if max_decisions is not None and max_decisions < 1: raise ValueError("limits must be positive")
        if not 0 <= sticky_probability <= 1: raise ValueError("invalid sticky probability")
        if startup is None:
            startup = startup_protocol(game, 'noops')
        mode = 'none' if startup.get('noop_native_frames') is None else 'noops'
        if startup != startup_protocol(game, mode):
            raise ValueError("unsupported start protocol for this game")
        activation = ACTION_NAMES.index(startup['activation']) if startup['activation'] else None
        noop_max = startup['noop_native_frames'][1] if startup['noop_native_frames'] else 0
        self._press = int(activation is not None)
        self.max_startup_frames = self._press + noop_max
        self.game = game
        package = SIMULATORS[simulator]
        if mods:
            if training:
                raise ValueError("game mods are evaluation-only")
            core = importlib.import_module(package + '.core')
            if game not in core.MOD_MODULES:
                raise ValueError("unsupported game for mods: " + game)
            self._env = core.make(game, mods=list(mods), allow_conflicts=False)
        else:
            self._env = getattr(importlib.import_module(package + ".games.jax_" + game), binding['runtime_class'])()
        self.mods = tuple(mods or ())
        actions = binding.get('actions', {})
        # Common action ID to the native index of that action.
        self._action_map = jnp.array(actions.get('mapping', range(len(ACTION_NAMES))), dtype=jnp.int32)
        if package == 'jaxatari' and game == 'mspacman':
            # Its step takes the ALE action itself.
            self._action_map = jnp.array(self._env.action_set)[self._action_map]
        if package == 'jaxatari' and game == 'asterix':
            # Its step decodes through ACTION_SET, then indexes tables that expect the index.
            self._env.ACTION_SET = jnp.arange(len(self._env.ACTION_SET), dtype=jnp.int32)
        self._sensor = Projector(game, self._env, package)
        self._pack = self._sensor.pack
        self._decode = self._sensor.decode
        self.training = bool(training)
        self.max_decisions = None if max_decisions is None else int(max_decisions)
        self.total_native_frames = 0
        self._state = None
        self._done = True
        self.startup = {}

        # Episodes end at the game's end or our decision limit, never at a lost life
        # or the wrapper's frame limit.
        self._wrapped = importlib.import_module(package + '.wrappers').AtariWrapper(
            StartPress(self._env, self._action_map, activation), sticky_actions=sticky_probability,
            episodic_life=False, first_fire=False, noop_max=noop_max, max_frames_per_episode=2**31 - 1)
        self._advance = make_advance(self._wrapped.step, lambda atari: self._pack(atari.env_state))
        self._batched = jax.jit(jax.vmap(self._advance))

    def fork(self):
        """Independent mutable episode state, shared pure JIT kernel and sensor."""
        child = copy.copy(self)
        child.total_native_frames = 0
        child._state, child._done = None, True
        child.startup = {}
        return child

    def reset(self, seed):
        if type(seed) is not int or not 0 <= seed < 2**32:
            raise ValueError("seed must be a uint32 integer")
        self._state, self._done = None, True
        _, atari = self._wrapped.reset(jax.random.PRNGKey(seed))
        press, noops = self._press, int(atari.step)
        self.total_native_frames += press + noops
        self.startup = dict(activation_native_frames=press, noop_native_frames=noops,
                            startup_native_frames=press + noops)
        # Policy accounting begins at handoff.
        self._state = RuntimeState(atari, jnp.int32(0), jnp.int32(0), jnp.bool_(False))
        self._done = False
        return self._decode(np.asarray(self._pack(atari.env_state)), 0)

    def step(self, action):
        if self._done or self._state is None:
            raise RuntimeError("reset or restore a nonterminal snapshot before step")
        self._state, output = self._advance(self._state, np.int32(action_id(action)))
        return self._transition(np.asarray(output))

    def batch(self, seeds):
        """Episodes from these starts side by side, advanced by one compiled call."""
        return Batch(self, seeds)

    def _transition(self, packed):
        reward, terminal, frames, decision, frame_number = packed[-5:]
        terminated = bool(terminal)
        truncated = not terminated and self.max_decisions is not None and int(decision) >= self.max_decisions
        self._done = terminated or truncated
        self.total_native_frames += int(frames)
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


class Batch:
    """Episodes of one Runtime side by side. Each lane is a `fork` with its own start; one
    compiled call advances the lanes and gives each the transition its own `step` would.
    After 10,000 decisions, once at most half of the lanes still play, the finished ones are
    dropped, and the last one or two continue alone: a batch of one or two is slower than
    single steps. Each new width compiles anew, which only long episodes repay."""

    def __init__(self, runtime, seeds):
        self.lanes = [runtime.fork() for _ in seeds]
        self.observations = [lane.reset(seed) for lane, seed in zip(self.lanes, seeds)]
        self._state = jax.tree.map(lambda *leaves: jnp.stack(leaves), *(lane._state for lane in self.lanes))
        self._advance = runtime._batched
        self._active = list(range(len(self.lanes)))  # lanes in the batched state
        self._decisions = 0

    def step(self, actions):
        """One action per lane; a transition per lane, None for a lane already done."""
        live = [i for i, lane in enumerate(self.lanes) if not lane._done]
        if not live:
            raise RuntimeError("every lane is done")
        self._decisions += 1
        if self._active and self._decisions > 10_000 and len(live) <= len(self._active) // 2:
            rows = [self._active.index(i) for i in live]
            if len(live) <= 2:
                for i, row in zip(live, rows):
                    self.lanes[i]._state = jax.tree.map(lambda leaf: leaf[row], self._state)
                self._active = []
            else:
                self._state = jax.tree.map(lambda leaf: leaf[np.array(rows)], self._state)
                self._active = live
        transitions = [None] * len(self.lanes)
        if self._active:
            ids = np.array([0 if self.lanes[i]._done else action_id(actions[i]) for i in self._active],
                           dtype=np.int32)
            self._state, output = self._advance(self._state, ids)
            for i, row in zip(self._active, np.asarray(output)):
                if not self.lanes[i]._done:
                    transitions[i] = self.lanes[i]._transition(row)
        else:
            for i in live:
                transitions[i] = self.lanes[i].step(actions[i])
        return transitions

    def stop(self, lane):
        """End a lane early, e.g. when its policy failed."""
        self.lanes[lane]._done = True
