"""Compact King Kong inputs through the v4.1.2 kernel; no Atari frames."""
import ast
import copy
from types import SimpleNamespace
from typing import Any, NamedTuple
import unittest

from test_support import HERE


class KingKongControls(unittest.TestCase):
    def test_compact_actions_reach_native_step_without_sticky_or_startup(self):
        import jax
        import jax.numpy as jnp
        import numpy as np
        tree = ast.parse((HERE / 'runtime.py').read_text())
        definitions = {'RuntimeState', 'Runtime', 'make_advance'}
        constants = {'CLASSES', 'ACTION_NAMES'}
        tree.body = [node for node in tree.body if
                     isinstance(node, (ast.ClassDef, ast.FunctionDef)) and node.name in definitions or
                     isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in constants for t in node.targets)]

        class Native:
            ACTION_SET = jnp.arange(6)

            def reset(self, key):
                self.key = key
                return None, jnp.array([0, 0], dtype=jnp.int32)

            def step(self, state, action):
                state = state + jnp.array([1, action])
                return None, state, action.astype(jnp.float32), jnp.bool_(False), {}

        env = Native()
        projector = SimpleNamespace(pack=lambda state: state.astype(jnp.float32),
                                    decode=lambda state, index: (state.tolist(), index))
        ns = dict(jax=jax, jnp=jnp, np=np, Any=Any, NamedTuple=NamedTuple, copy=copy,
                  importlib=SimpleNamespace(import_module=lambda name: SimpleNamespace(JaxKingKong=lambda: env)),
                  Projector=lambda game, native: projector)
        exec(compile(tree, str(HERE / 'runtime.py'), 'exec'), ns)
        rt = ns['Runtime']('kingkong', training=True)
        expected = [0, 1, 2, 3, 4, 5, 2, 2, 5, 5] + [1] * 8
        for requested, native in enumerate(expected):
            self.assertEqual(rt.reset(7), ([0, 0], 0))
            np.testing.assert_array_equal(env.key, jax.random.split(jax.random.PRNGKey(7))[0])
            result = rt.step(requested)
            self.assertEqual(result['native_frames'], 4)
            self.assertEqual(result['observation'], ([4, 4 * native], 1))
            self.assertEqual(result['reward'], 4 * native)


if __name__ == '__main__':
    unittest.main()
