"""v4 control ablation: real JAX kernel, synthetic transitions, zero Atari frames."""
from seeds import DEFAULT_DEVELOPMENT_SEEDS
import ast
import contextlib
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from typing import Any, NamedTuple
from unittest.mock import Mock, patch

from test_support import HERE, load_module


class ControlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Compile the production definitions without importing its game/projector
        # installation or constructing any Atari environment.
        import os
        os.environ['JAX_PLATFORMS'] = 'cpu'
        import jax
        import jax.numpy as jnp
        import numpy as np
        tree = ast.parse((HERE / 'runtime.py').read_text())
        names = {'RuntimeState', 'Runtime', 'make_advance'}
        tree.body = [n for n in tree.body if isinstance(n, (ast.ClassDef, ast.FunctionDef)) and n.name in names]
        cls.ns = dict(jax=jax, jnp=jnp, np=np, Any=Any, NamedTuple=NamedTuple, copy=copy)
        exec(compile(tree, str(HERE / 'runtime.py'), 'exec'), cls.ns)

    def run_kernel(self, terminal_at):
        n = self.ns; jnp = n['jnp']; np = n['np']
        def step(state, action):
            count = state[0]
            state = state.at[count + 1].set(action).at[0].add(1)
            return state, state, action.astype(jnp.float32), state[0] >= terminal_at, {}
        advance = n['make_advance'](step, lambda state: state.astype(jnp.float32))
        state = n['RuntimeState'](jnp.zeros(9, dtype=jnp.int32), jnp.int32(0), jnp.int32(0), jnp.bool_(False))
        state, first = advance(state, jnp.int32(2))
        state, second = advance(state, jnp.int32(5))
        return state, np.asarray(first), np.asarray(second)


    def test_terminal_inside_repeat_stops_and_accounts_exact_frames(self):
        state, first, second = self.run_kernel(6)
        self.assertEqual(state.native.tolist(), [6, 2, 2, 2, 2, 5, 5, 0, 0])
        self.assertEqual(second[-5:].tolist(), [10, 1, 2, 2, 6])

    def test_reset_preserves_v4_native_seed_mapping_without_startup_steps(self):
        n = self.ns; np = n['np']; jax = n['jax']
        rt = n['Runtime'].__new__(n['Runtime'])
        rt._env = Mock(); rt._env.reset.return_value = (None, n['jnp'].array([42]))
        rt._advance = Mock(side_effect=AssertionError('reset must not advance'))
        rt._pack = lambda native: native
        rt._decode = lambda packed, index: (packed.tolist(), index)
        rt.total_native_frames = 17
        for seed in [0, 1, 7, 930000, 2**32-1]:
            self.assertEqual(rt.reset(seed), ([42], 0))
            expected, _ = jax.random.split(jax.random.PRNGKey(seed))
            np.testing.assert_array_equal(rt._env.reset.call_args.args[0], expected)
            self.assertEqual(int(rt._state.frame_number), 0)
            self.assertEqual(rt.total_native_frames, 17)
        rt._advance.assert_not_called()


class ContractTests(unittest.TestCase):
    def supervisor(self):
        runtime = types.ModuleType('runtime'); runtime.LOCAL = runtime.ROOT = HERE
        broker = types.ModuleType('broker'); broker.Broker=Mock(); broker.final_episode=Mock(); broker.write_json=Mock()
        with patch.dict(sys.modules, runtime=runtime, broker=broker, learner_runtime=types.ModuleType('learner_runtime')):
            return load_module('v42_supervisor', HERE/'supervisor.py')

    def test_clean_exports_retain_20m_budget_and_pool(self):
        prepare=load_module('v42_prepare', HERE.parent/'prepare.py')
        supervisor=self.supervisor()
        with tempfile.TemporaryDirectory() as directory:
            for game in prepare.GAMES:
                root=Path(directory)/game
                config=prepare.export(game,root,'v42-test-'+game)
                self.assertEqual(config['learning_seconds'],7200)
                self.assertEqual(config['native_frame_budget'],20000000)
                self.assertEqual(config['development_seeds'],DEFAULT_DEVELOPMENT_SEEDS)
                self.assertEqual(config['evaluation_seeds'], [0] if game == 'kangaroo' else None)
                self.assertFalse(config['learner_started'])
                supervisor.validate_control_contract(config)
                for key,value in [('sticky_probability',.25),('random_noop_start',{'max':30}),('native_seed_mapping','direct'),('action_repeat',1)]:
                    with self.assertRaises(ValueError): supervisor.validate_control_contract(dict(config,**{key:value}))
                self.assertEqual({p.name for p in (root/'capsule').iterdir()},set(prepare.PUBLIC_FILES))
                self.assertEqual((root/'capsule/MEMORY.md').read_bytes(),b'')
                self.assertFalse((root/'capsule/policy.py').exists())
                self.assertEqual((root/'capsule/GAME.md').read_bytes(),(HERE.parent/'games'/game/'GAME.md').read_bytes())


if __name__ == '__main__': unittest.main()
