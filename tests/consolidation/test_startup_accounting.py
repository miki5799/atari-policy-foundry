"""Exercise current startup and accounting using a synthetic native game."""
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import jax.numpy as jnp
import numpy as np

from broker_fixture import open_broker
from jaxatari_harness.capabilities.experiments import ExperimentError
from jaxatari_harness.configuration import compile_run
from jaxatari_harness.environments import runtime
from jaxatari_harness.evaluation import final_episode
from jaxatari_harness.recipes import ResolvedRecipe, canonical
from jaxatari_harness.scoring import score_panel


class Native:
    ACTION_SET = tuple(range(18))

    def __init__(self, terminal):
        self.terminal = terminal
        self.reset_keys = []

    def reset(self, key):
        self.reset_keys.append(np.asarray(key))
        return None, jnp.array([0, -1, -1, 0], dtype=jnp.int32)

    def step(self, state, action):
        frames, first, _, fires = state
        updated = jnp.array([frames + 1, jnp.where(frames == 0, action, first),
                             action, fires + (action == 1)])
        return None, updated, action + 1, frames + 1 >= self.terminal, None


class Sensor:
    def __init__(self, game, native):
        pass

    def pack(self, state):
        return state.astype(jnp.float32)

    def decode(self, packed, decision):
        frames, first, last, fires = map(int, packed)
        return dict(episode_step=decision, objects=[], frames=frames,
                    first=first, last=last, fires=fires)


class Policy:
    def __init__(self, source, **kwargs):
        pass

    def reset(self):
        pass

    def act(self, obs):
        raise AssertionError("policy must not act after a startup end or failure")

    def close(self):
        pass


def charged_and_executed(broker):
    """Charged frames and frames actually executed, before any durable checkpoint."""
    totals = broker.budget_ledger.totals()
    return totals['charged_native_frames'], totals['execution_observed_native_frames']


class StartupAccounting(unittest.TestCase):
    def recipe(self, *, mode=None, sticky=0, frames=100):
        task = {'game': 'donkeykong', 'sticky': sticky}
        if mode is not None:
            task['startup'] = mode
        return compile_run({'task': task, 'objective': {'metric': 'episode_return'},
                            'learner': {'backend': 'opencode'}, 'tests': {'frames': 4},
                            'budget': {'frames': frames}})

    def runtime(self, recipe, *, terminal=100, **kwargs):
        native = Native(terminal)
        contract = recipe.contract
        return self.runtime_from_binding(contract['game'], native, startup=contract['startup'],
                                         sticky_probability=contract['sticky_probability'], **kwargs)

    def runtime_from_binding(self, game, native, **kwargs):
        module = SimpleNamespace(**{runtime.game_spec(game)['runtime_class']: lambda: native})
        with patch.object(runtime, 'importlib', SimpleNamespace(import_module=lambda name: module)), \
             patch.object(runtime, 'Projector', Sensor):
            return runtime.Runtime(game, **kwargs)

    def test_per_game_actions_match_pinned_mappings(self):
        expected = {
            'asterix': ([0, 2, 3, 4, 5, 6, 7, 8, 9], [0, 0, 1, 2, 3, 4, 5, 6, 7, 8, 1, 2, 3, 4, 5, 6, 7, 8]),
            'kingkong': (list(range(6)), [0, 1, 2, 3, 4, 5, 2, 2, 5, 5, 1, 1, 1, 1, 1, 1, 1, 1]),
            'mspacman': ([0, 2, 3, 4, 5, 6, 7, 8, 9], [0, 0, 2, 3, 4, 5, 6, 7, 8, 9, 2, 3, 4, 5, 6, 7, 8, 9]),
            'pong': ([0, 1, 3, 4, 11, 12], [0, 1, 0, 2, 3, 0, 2, 3, 2, 3, 1, 4, 5, 1, 4, 5, 4, 5]),
        }
        for game, (native_ids, mapping) in expected.items():
            with self.subTest(game=game):
                native = Native(100)
                attribute = 'action_set' if game == 'mspacman' else 'ACTION_SET'
                setattr(native, attribute, native_ids)
                rt = self.runtime_from_binding(game, native)
                self.assertEqual(rt._action_map.tolist(), mapping)
                if game == 'asterix':
                    self.assertEqual(rt._env.ACTION_SET.tolist(), list(range(9)))
                setattr(native, attribute, [0, 1, 2])
                with self.assertRaisesRegex(RuntimeError, 'unexpected upstream action mapping'):
                    self.runtime_from_binding(game, native)

    def broker(self, recipe, rt):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        broker = open_broker(recipe, root / 'capsule', root / 'private', time.time() + 60,
                        runtime=rt, policy_factory=Policy)
        self.addCleanup(broker.close)
        return broker

    def test_activation_noop_streams_handoff_and_exact_restore(self):
        rt = self.runtime(self.recipe(sticky=1), training=True, max_decisions=1)
        off = self.runtime(self.recipe(mode='none', sticky=1), max_decisions=1)
        nonsticky = self.runtime(self.recipe(sticky=0))
        seed = 0
        count = len(rt.startup_actions(seed)) - 1
        self.assertGreaterEqual(count, 1)
        self.assertLessEqual(count, 30)
        obs = rt.reset(seed)
        self.assertEqual((obs['frames'], obs['first'], obs['last'], obs['fires']), (count + 1, 1, 0, 1))
        self.assertEqual(rt.startup, dict(activation_native_frames=1, noop_native_frames=count,
                                         startup_native_frames=count + 1, startup_reward=count + 2,
                                         startup_terminated=False))
        self.assertEqual(rt.total_decisions, 0)
        self.assertEqual(off.startup_actions(seed), (1,))
        self.assertEqual(off.reset(seed)['last'], 1)
        self.assertEqual(nonsticky.reset(seed), obs)
        for other in (off, nonsticky):
            np.testing.assert_array_equal(rt._env.reset_keys[0], other._env.reset_keys[0])
            np.testing.assert_array_equal(rt._state.sticky_key, other._state.sticky_key)
        self.assertEqual(off.step(2)['observation']['last'], 0)

        restored = self.runtime(self.recipe(sticky=.5), training=True, max_decisions=10)
        restored.reset(seed)
        restored.step(2)
        saved = restored.capture()
        expected = restored.step(3)
        expected_key = np.asarray(restored._state.sticky_key)
        before = restored.total_native_frames
        restored.activate(saved)
        self.assertEqual(restored.total_native_frames, before)
        self.assertEqual(len(restored._env.reset_keys), 1)
        self.assertEqual(restored.step(3), expected)
        np.testing.assert_array_equal(restored._state.sticky_key, expected_key)

        first = rt.step(2)
        self.assertTrue(first['truncated'])
        self.assertEqual((first['reward'], first['native_frames'], first['episode_native_frames']), (4, 4, 4))
        self.assertEqual((first['observation']['last'], first['observation']['fires']), (0, 1))

    def test_startup_end_is_charged_and_scored_without_policy_actions(self):
        recipe = self.recipe()
        rt = self.runtime(recipe, terminal=2, training=True)
        broker = self.broker(recipe, rt)
        token = broker.experiments.open()['session']
        start = broker.experiments.reset(token, 0)
        self.assertTrue(start['terminated'])
        history = broker.experiments.history(start['history'])['rows'][0]
        self.assertEqual((history['startup_native_frames'], history['startup_reward']), (2, 3))
        self.assertEqual(charged_and_executed(broker), (2, 2))
        job = broker.evaluations.submit({'source': 'class Policy: pass', 'fold': 'train',
                                         'seeds': [0]}, 'test')
        end = time.monotonic() + 5
        while broker.evaluations.result(job['job'])['status'] != 'completed':
            self.assertLess(time.monotonic(), end)
            if not broker.evaluations.pump():
                time.sleep(.001)
        panel = broker.evaluations.result(job['job'])
        row = panel['episodes'][0]
        self.assertEqual(panel['scoring']['primary_mean'], 0)
        self.assertEqual(charged_and_executed(broker), (4, 4))
        self.assertEqual(len(rt._env.reset_keys), 2)

        effective = recipe.as_dict()
        effective['contract'].update(final_max_decisions=1, evaluation_contract={'metric': 'horizon_return', 'frames': 4})
        final = self.runtime(recipe, terminal=2, max_decisions=1)
        row_file = Path(self.enterContext(tempfile.TemporaryDirectory())) / 'row.json'
        final_row = final_episode(ResolvedRecipe(canonical(effective)), 'test', 0, row_file,
                                  runtime_factory=lambda *args, **kwargs: final, policy_factory=Policy)
        for evidence in (row, final_row):
            self.assertEqual((evidence['status'], evidence['outcome'], evidence['decisions'],
                              evidence['return'], evidence['native_frames'], evidence['startup_reward']),
                             ('completed', 'game_over', 0, 0, 2, 3))
        self.assertEqual(len(final._env.reset_keys), 1)

    def test_failed_startup_keeps_charge_and_partial_evidence(self):
        recipe = self.recipe()
        rt = self.runtime(recipe, training=True)
        broker = self.broker(recipe, rt)
        planned = len(rt.startup_actions(0))
        original_step = rt._start_frame

        def fail_after_activation(state, action):
            if int(state.frame_number) == 1:
                raise RuntimeError('synthetic native failure')
            return original_step(state, action)

        rt._start_frame = fail_after_activation
        broker.evaluations._deliver = lambda *args: None
        job = {'source': 'fixture', 'max_decisions': 1, 'request': 'failure',
               'stop': SimpleNamespace(is_set=lambda: False)}
        row = broker.evaluations._episode(job, 0)
        self.assertEqual(row['status'], 'failed')
        self.assertEqual((row['native_frames'], row['startup_native_frames'], row['startup_reward']), (1, 1, 2))
        self.assertIsNone(score_panel([row], [0], metric='episode_return')['scoring']['primary_mean'])
        self.assertEqual(charged_and_executed(broker), (planned, 1))
        broker.frame_budget = broker.budget_ledger.frame_budget = planned
        with self.assertRaises(ExperimentError):
            broker.reset_runtime(rt, 0, 'over-budget')
        self.assertEqual(len(rt._env.reset_keys), 1)
