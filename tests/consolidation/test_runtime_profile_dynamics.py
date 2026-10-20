"""Compare only the newly parameterized transition against pinned source kernels.
Synthetic states and transitions; no Atari environment, assets or panels.
"""
import ast
from pathlib import Path
import subprocess
import unittest
from typing import Any, NamedTuple
import jax
import jax.numpy as jnp
import numpy as np
from jaxatari_harness.environments.runtime import RuntimeState, make_advance


def reference(pin):
    text=subprocess.check_output(['git','show',pin+':research/jaxatari/scaffolds/common/runtime.py'],text=True)
    tree=ast.parse(text)
    selected=[node for node in tree.body if isinstance(node,(ast.ClassDef,ast.FunctionDef)) and node.name in ('RuntimeState','make_advance')]
    namespace=dict(Any=Any,NamedTuple=NamedTuple,jax=jax,jnp=jnp)
    exec(compile(ast.Module(body=selected,type_ignores=[]),'<pinned-kernel>','exec'),namespace)
    return namespace


class Dynamics(unittest.TestCase):
    def test_shared_kernel_matches_both_reference_contracts(self):
        def native(state,action):
            next_state=state+action+1
            return None,next_state,action.astype(jnp.float32),next_state>80,None
        def project(state): return jnp.array([state],dtype=jnp.float32)
        for probability,pin in ((.25,'ae47b81d815d35fda7899e4dd7ea9b35e62e1ce1'),(0,'8076d878afac0b2b0fd94cd443bf46dfef293943')):
            ref=reference(pin)
            key=jax.random.PRNGKey(17)
            shared=RuntimeState(jnp.int32(0),key,jnp.int32(0),jnp.int32(0),jnp.int32(0),jnp.bool_(False))
            old=ref['RuntimeState'](jnp.int32(0),key,jnp.int32(0),jnp.int32(0),jnp.int32(0),jnp.bool_(False)) if probability else ref['RuntimeState'](jnp.int32(0),jnp.int32(0),jnp.int32(0),jnp.bool_(False))
            advance=make_advance(native,project,sticky_probability=probability)
            before=ref['make_advance'](native,project)
            for action in (3,0,8,2,17,4,1):
                shared,actual=advance(shared,jnp.int32(action));old,expected=before(old,jnp.int32(action))
                np.testing.assert_array_equal(actual,expected)
