"""Legacy snapshot methods against source; synthetic immutable states, no JAX."""
import ast
from collections import OrderedDict
import copy
import secrets
import subprocess
import sys
from types import SimpleNamespace
from typing import NamedTuple
import unittest
from unittest.mock import patch

from jaxatari_harness.environments.legacy_snapshots import LegacySnapshots, SOURCE_PROVENANCE


class State(NamedTuple):
    native: tuple
    sticky_key: int
    previous_action: int
    frame_number: int
    episode_step: int
    terminated: bool


class FakeRuntime:
    def __init__(self):
        self.training = True
        self._state = State((1,2),17,3,40,10,False)
        self._done = False
        self.total_native_frames,self.total_decisions,self.max_decisions = 100,25,3000
        self.projections = []

    def _pack(self, native):
        self.projections.append(native)
        return native

    def _decode(self, array, step):
        return {'objects':list(array),'episode_step':step}


def pinned():
    source = subprocess.check_output(['git','show',
        'fd157da1fd88b0b2d412b1f1da1df73304790334:research/jaxatari/scaffolds/common/runtime.py'],text=True)
    runtime = next(node for node in ast.parse(source).body if isinstance(node,ast.ClassDef) and node.name=='Runtime')
    methods = [node for node in runtime.body if isinstance(node,ast.FunctionDef) and node.name in ('clone','restore','release')]
    namespace = {'secrets':secrets,'np':SimpleNamespace(asarray=tuple)}
    exec(compile(ast.Module(body=methods,type_ignores=[]),'pinned-legacy-snapshots','exec'),namespace)
    return type('PinnedLegacySnapshots',(),{name:namespace[name] for name in ('clone','restore','release')})


class LegacySnapshotTests(unittest.TestCase):
    def make(self, implementation=LegacySnapshots, capacity=256):
        runtime = type('SyntheticRuntime',(implementation,FakeRuntime),{})()
        runtime.max_snapshots = capacity
        if implementation is not LegacySnapshots:
            runtime._snapshots = OrderedDict()
            runtime._project = runtime._pack
        return runtime

    def trace(self, implementation):
        runtime = self.make(implementation,capacity=3)
        counter = iter(f'{index:032x}' for index in range(20))
        outputs = []
        numpy = SimpleNamespace(asarray=tuple)
        with patch.object(secrets,'token_hex',side_effect=lambda size:next(counter)),patch.dict(sys.modules,{'numpy':numpy}):
            handles = []
            for index in range(3):
                runtime._state = runtime._state._replace(native=(index,index+1),episode_step=index,
                    sticky_key=index*31,previous_action=index,frame_number=index*4)
                runtime._done = index==2
                handles.append(runtime.clone())
            # Restore the oldest entry; it becomes most recently used.
            runtime.total_native_frames,runtime.total_decisions,runtime.max_decisions = 500,125,9999
            outputs.append(runtime.restore(handles[0]))
            outputs.append((runtime._state,runtime._done,runtime.total_native_frames,
                            runtime.total_decisions,runtime.max_decisions,list(runtime._snapshots)))
            runtime._state = runtime._state._replace(native=(9,10),episode_step=9)
            new = runtime.clone()
            outputs.append((new,list(runtime._snapshots)))
            with self.assertRaisesRegex(KeyError,'unknown or evicted'):
                runtime.restore(handles[1])
            outputs.append(runtime.restore(handles[2]))
            self.assertTrue(runtime._done)
            self.assertEqual(runtime._state.sticky_key,62)
            self.assertEqual(runtime._state.previous_action,2)
            runtime.release(handles[2])
            runtime.release(handles[2])
            outputs.append(list(runtime._snapshots))
            outputs.append(runtime.projections)
        return outputs

    def test_lru_restore_native_rng_done_and_public_projection_match_source(self):
        self.assertEqual(self.trace(LegacySnapshots),self.trace(pinned()))

    def test_default_capacity_is_256_and_cloning_never_rewinds_counters(self):
        runtime = type('SyntheticRuntime',(LegacySnapshots,FakeRuntime),{})()
        self.assertEqual(runtime.max_snapshots,256)
        counter = iter(f'{index:032x}' for index in range(257))
        with patch.object(secrets,'token_hex',side_effect=lambda size:next(counter)):
            handles = [runtime.clone() for _ in range(257)]
        self.assertEqual(len(runtime._snapshots),256)
        self.assertNotIn(handles[0],runtime._snapshots)
        self.assertIn(handles[-1],runtime._snapshots)
        self.assertEqual((runtime.total_native_frames,runtime.total_decisions,runtime.max_decisions),(100,25,3000))

    def test_learning_only_uninitialized_and_independent_fork_registry(self):
        runtime = self.make()
        runtime.training = False
        for operation,args in (('clone',()),('restore',('unknown',)),('release',('unknown',))):
            with self.subTest(operation=operation),self.assertRaises(PermissionError):
                getattr(runtime,operation)(*args)
        self.assertFalse(hasattr(runtime,'_snapshots'))
        runtime.training = True
        runtime._state = None
        with self.assertRaisesRegex(RuntimeError,'reset before clone'):
            runtime.clone()
        runtime._state = State((1,2),17,3,40,10,False)
        handle = runtime.clone()
        child = copy.copy(runtime)
        child._reset_legacy_snapshots()
        self.assertEqual(len(child._snapshots),0)
        child.release(handle)
        self.assertIn(handle,runtime._snapshots)
        self.assertIs(child._state,runtime._state)
        self.assertEqual(child.max_decisions,runtime.max_decisions)
        with self.assertRaisesRegex(KeyError,'unknown or evicted'):
            child.restore(handle)
        self.assertEqual({entry['family'] for entry in SOURCE_PROVENANCE},{'v1','v1-dense','v2'})


if __name__ == '__main__': unittest.main()
