"""Pinned natural-control kernels/scoring with synthetic states only."""
import ast
from functools import lru_cache
from pathlib import Path
import random
import subprocess
import tempfile
from types import SimpleNamespace
from typing import Any, NamedTuple
import unittest
from unittest.mock import patch

import jax
import jax.numpy as jnp
import numpy as np

from jaxatari_harness import evaluation
from jaxatari_harness.environments import runtime


PINS = {
    "v5": "7e3d819e4d2dc83de55a1b1937ca270519da4211",
    "v512": "ba74edb92c03af6e72a9211c4f5883757cdac4ee",
    "v52": "6b16431706f7fd5aa723be18794ed5010e074ea0",
}
STARTUP = {"min": 0, "max": 30, "distribution": "uniform", "seed_xor": 0xA57A_2026}


@lru_cache(None)
def pinned_file(version, name):
    return subprocess.check_output([
        "git", "show", PINS[version] + ":research/jaxatari/scaffolds/common/" + name,
    ], text=True)


@lru_cache(None)
def source_runtime():
    tree = ast.parse(pinned_file("v5", "runtime.py"))
    selected = [node for node in tree.body
                if isinstance(node, (ast.ClassDef, ast.FunctionDef))
                and node.name in ("RuntimeState", "make_advance", "Runtime")]
    namespace = dict(Any=Any, NamedTuple=NamedTuple, jax=jax, jnp=jnp, np=np,
                     random=random, ACTION_NAMES=runtime.ACTION_NAMES)
    exec(compile(ast.Module(body=selected, type_ignores=[]), "<pinned-natural-runtime>", "exec"), namespace)
    return namespace


def assignment_name(node, name):
    return isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets)


def score_statements(tree):
    # Execute only the pure aggregate block, never the supervisor or its imports.
    for node in ast.walk(tree):
        for value in vars(node).values():
            if not isinstance(value, list):
                continue
            start = next((i for i, statement in enumerate(value) if assignment_name(statement, "values")), None)
            if start is not None:
                stop = next(i for i in range(start, len(value)) if assignment_name(value[i], "summary"))
                return value[start:stop + 1]
    raise AssertionError("source scoring block not found")


def source_score(version, rows):
    tree = ast.parse(pinned_file(version, "supervisor.py"))
    constants = [node for node in tree.body if assignment_name(node, "HNS_REFERENCES")
                 or assignment_name(node, "HNS_REFERENCE_SOURCE")]
    namespace = dict(results=rows, seeds=[r["seed"] for r in rows], config={"game": "frostbite"},
                     unchanged=True, continuation=None, utc=lambda value: "synthetic-time",
                     time=SimpleNamespace(time=lambda: 0))
    exec(compile(ast.Module(body=constants + score_statements(tree), type_ignores=[]),
                 "<pinned-natural-scoring>", "exec"), namespace)
    return namespace["summary"]


def profile(version="v5"):
    return {"game": "frostbite", "final_max_decisions": 1, "policy_format": "single-file",
            "sticky_probability": 0, "action_repeat": 4, "startup_noops": STARTUP,
            "native_seed_mapping": "direct", "return_aggregation": "natural-only",
            "iqm_required_count": {"v5": 100, "v512": 20, "v52": "at-least-four-natural"}[version],
            "hns_reference": {"random": 65.2, "human": 4334.7,
                "source": "https://github.com/google-deepmind/dqn_zoo/blob/master/dqn_zoo/atari_data.py"}}


class Native:
    def __init__(self, terminal_frame):
        self.terminal_frame = terminal_frame

    def reset(self, key):
        self.reset_key = np.asarray(key)
        return None, jnp.int32(0)

    def step(self, state, action):
        state = state + 1
        return None, state, (action + 1).astype(jnp.float32), state >= self.terminal_frame, None


def synthetic_runtime(*, source=False, terminal_frame=10000, natural=True):
    reference = source_runtime() if source else None
    cls = reference["Runtime"] if source else runtime.Runtime
    instance = cls.__new__(cls)
    instance._env = Native(terminal_frame)
    instance._pack = lambda state: jnp.array([state], dtype=jnp.float32)
    instance._decode = lambda vector, step: {"native": int(vector[0]), "episode_step": step}
    instance.training = True
    instance.max_decisions = 1
    instance.total_native_frames = instance.total_decisions = 0
    instance._state, instance._done = None, True
    instance.last_start_noops = instance.last_start_native_frames = 0
    instance.startup_terminated = False
    if source:
        instance._advance = reference["make_advance"](instance._env.step, instance._pack)
    else:
        instance.startup_noops = STARTUP if natural else None
        instance.native_seed_mapping = "direct" if natural else "v4-split-first"
        instance._advance = runtime.make_advance(instance._env.step, instance._pack, sticky_probability=0)
    return instance


class NaturalControl(unittest.TestCase):
    def test_reset_and_step_match_pinned_natural_runtime(self):
        self.assertEqual(pinned_file("v5", "runtime.py"), pinned_file("v512", "runtime.py"))
        self.assertEqual(pinned_file("v5", "runtime.py"), pinned_file("v52", "runtime.py"))
        seeds = [next(seed for seed in range(1000)
                      if source_runtime()["Runtime"].start_noops(seed) == count)
                 for count in (0, 1, 30)]
        for seed, terminal in [(seed, 10000) for seed in seeds] + [(seeds[-1], 3)]:
            with self.subTest(seed=seed, terminal=terminal):
                shared = synthetic_runtime(terminal_frame=terminal)
                source = synthetic_runtime(source=True, terminal_frame=terminal)
                self.assertEqual(shared.start_noops(seed), source.start_noops(seed))
                self.assertEqual(shared.reset(seed), source.reset(seed))
                np.testing.assert_array_equal(shared._env.reset_key, jax.random.PRNGKey(seed))
                for field in ("last_start_noops", "last_start_native_frames", "startup_terminated",
                              "total_native_frames", "total_decisions", "_done"):
                    self.assertEqual(getattr(shared, field), getattr(source, field))
                self.assertEqual(shared.total_decisions, 0)
                self.assertEqual(int(shared._state.episode_step), 0)
                if not shared.startup_terminated:
                    self.assertEqual(shared.step(2), source.step(2))
                    self.assertEqual(shared.total_decisions, 1)
                    self.assertEqual(shared._done, True)  # NOOPs do not consume the one-decision guard.
                else:
                    self.assertEqual(shared.last_start_noops, 1)
                    self.assertEqual(shared.last_start_native_frames, 3)

        classic = synthetic_runtime(natural=False)
        self.assertEqual(classic.reset(seeds[-1]), {"native": 0, "episode_step": 0})
        np.testing.assert_array_equal(classic._env.reset_key, jax.random.split(jax.random.PRNGKey(seeds[-1]))[0])
        self.assertEqual(classic.total_native_frames, 0)

    def test_scoring_matches_each_pinned_supervisor(self):
        def natural_rows(count):
            return [{"seed": i, "status": "completed", "outcome": "game_over", "return": i * i + .5}
                    for i in range(count)]
        mixed = natural_rows(7) + [
            {"seed": 100, "status": "completed", "outcome": "decision_guard", "return": 10000},
            {"seed": 101, "status": "censored", "outcome": "operational_timeout", "return": 20000},
            {"seed": 102, "status": "failed", "return": 30000},
        ]
        for version in PINS:
            for rows in (natural_rows(100), natural_rows(20), mixed, natural_rows(3), []):
                with self.subTest(version=version, count=len(rows)):
                    expected = source_score(version, rows)
                    actual = evaluation.summarize(rows, profile=profile(version))
                    self.assertEqual(actual, {key: expected[key] for key in actual})
        self.assertEqual(evaluation.summarize(mixed)["completed_returns_mean"],
                         sum(row["return"] for row in mixed if row["status"] == "completed") / 8)

    def test_final_startup_game_over_and_guard_metadata(self):
        seed = next(seed for seed in range(1000) if source_runtime()["Runtime"].start_noops(seed) > 0)
        recipe = SimpleNamespace(as_dict=lambda: {"profile": profile()})
        for terminal, outcome, decisions, value in ((3, "game_over", 0, 0), (10000, "decision_guard", 1, 12)):
            with self.subTest(terminal=terminal), tempfile.TemporaryDirectory() as directory:
                rt = synthetic_runtime(terminal_frame=terminal)
                events = []
                worker = SimpleNamespace(reset=lambda: events.append("reset"),
                                         act=lambda obs: events.append("act") or 2,
                                         close=lambda: events.append("close"))
                with patch.object(runtime, "Runtime", return_value=rt), patch(
                        "jaxatari_harness.policies.policy_process.PolicyProcess", return_value=worker):
                    row = evaluation.final_episode(recipe, "synthetic-policy", seed, Path(directory) / "row.json")
                self.assertEqual((row["status"], row["outcome"], row["decisions"], row["return"]),
                                 ("completed", outcome, decisions, value))
                self.assertEqual(row["start_noops"], rt.last_start_noops)
                self.assertEqual(row["startup_native_frames"], rt.last_start_native_frames)
                self.assertEqual(row["native_frames"], rt.total_native_frames)
                self.assertEqual(events, ["reset"] + ["act"] * decisions + ["close"])
