"""Classic session wire/restore deltas and capacity, synthetic native states only."""
import ast
import copy
import json
from pathlib import Path
import secrets
import sqlite3
import subprocess
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zlib

from jaxatari_harness.capabilities.experiments import Experiments, ExperimentError


class Runtime:
    def __init__(self):
        self.total_native_frames = 0
        self.max_decisions = 100
        self.index, self.sticky_seed = 0, 0

    def reset(self, seed):
        self.index, self.sticky_seed = 0, seed
        return {'episode_step': 0, 'objects': []}

    def capture(self):
        return self.index, self.sticky_seed, self.max_decisions

    def activate(self, state):
        self.index, self.sticky_seed, self.max_decisions = state

    def reseed_sticky(self, seed):
        self.sticky_seed = seed

    def step(self, action):
        self.index += 1
        self.total_native_frames += 4
        truncated = self.index >= self.max_decisions
        return {'observation': {'episode_step':self.index, 'objects':[]},
            'reward': action + self.sticky_seed, 'terminated':False, 'truncated':truncated,
            'termination_reason':'decision_guard' if truncated else None,
            'native_frames':4, 'episode_native_frames':self.index*4}


def pinned_experiments():
    # Exercise the exact v4 class without importing its runtime or source paths.
    source = subprocess.check_output(['git','show',
        '98577979e7df84e2a47184a0d013ef7a005cec17:research/jaxatari/scaffolds/common/experiments.py'], text=True)
    tree = ast.parse(source)
    selected = [node for node in tree.body if isinstance(node, (ast.ClassDef, ast.FunctionDef))]
    namespace = dict(copy=copy, json=json, secrets=secrets, sqlite3=sqlite3, time=time, zlib=zlib)
    exec(compile(ast.Module(body=selected, type_ignores=[]), 'pinned-classic-experiments', 'exec'), namespace)
    return namespace['Experiments']


class ClassicSessions(unittest.TestCase):
    def make(self, cls=Experiments, *, public_api='classic-v4', frames=1_000_000, capacity=None):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        profile = {'public_api':public_api}
        if capacity is not None:
            profile['history_capacity'] = capacity
        broker = SimpleNamespace(runtime=Runtime(), profile=profile, private=Path(temp.name),
            protected_folds=True, a2_api=public_api == 'baseline-a2', deadline=time.time()+60,
            frame_budget=frames, charged=0, completed=0,
            development_folds=SimpleNamespace(exploration=[0,1], protected={'model-validation':[[2]]}))
        def reserve(count, request):
            broker.charged += count * 4
            return count * 4
        def reconcile(reserved, before):
            used = broker.runtime.total_native_frames-before
            broker.charged -= reserved-used
            broker.completed += used
        broker.reserve, broker.reconcile = reserve, reconcile
        broker.status = lambda: {'charged_native_frames':broker.charged,'completed_native_frames':broker.completed}
        broker.reset_runtime = lambda runtime, seed, request_id: runtime.reset(seed)
        api = cls(broker)
        self.addCleanup(api.close)
        return api, broker

    def trace(self, cls):
        api, broker = self.make(cls)
        outputs = []
        def call(method, **values):
            result = api.dispatch({'op':'experiment','method':method,**values},'request')
            outputs.append(result)
            return result
        counter = iter(f'{n:032x}' for n in range(100))
        with patch.object(secrets,'token_hex',side_effect=lambda _: next(counter)):
            sid = call('open')['session']
            initial = call('reset',session=sid,seed=0,max_decisions=3,max_steps=1)
            self.assertEqual(initial['decisions'], 0)
            self.assertNotIn('steps', initial)
            call('steps',session=sid,actions=[1])
            cp = call('clone',session=sid)['checkpoint']
            call('steps',session=sid,actions=[2])
            self.assertEqual(call('restore',session=sid,checkpoint=cp)['continuation'],'exact')
            exact = call('steps',session=sid,actions=[3])
            variants = []
            for seed in (0,2**32-1):
                result = call('restore',session=sid,checkpoint=cp,sticky_seed=seed)
                self.assertEqual(result['continuation'],'resampled_sticky')
                variants.append(call('steps',session=sid,actions=[3])['rows'][0]['reward'])
            self.assertEqual(variants,[3,2**32+2])
            call('restore',session=sid,checkpoint=cp)
            replay = call('steps',session=sid,actions=[3])
            self.assertEqual(exact['rows'], replay['rows'])
            self.assertEqual(broker.charged, 24)
            self.assertEqual(broker.completed, 24)
            old_state = broker.runtime.capture()
            old_session = dict(api.sessions[sid])
            branches, history_bytes = len(api.branches), api.history_bytes
            for invalid in (True,-1,2**32):
                with self.assertRaisesRegex(ValueError, 'continuation seed'):
                    call('restore',session=sid,checkpoint=cp,sticky_seed=invalid)
                self.assertEqual(broker.runtime.capture(),old_state)
                self.assertEqual(api.sessions[sid],old_session)
                self.assertEqual((len(api.branches),api.history_bytes),(branches,history_bytes))
            call('history',history=replay['history'],start=0,count=3)
        return outputs

    def test_classic_wire_and_reseed_trace_matches_pinned_source(self):
        self.assertEqual(self.trace(Experiments), self.trace(pinned_experiments()))

    def test_a2_v412_keep_existing_reset_fields_counts_and_exact_restore(self):
        for api_name, limit_field in (('baseline-a2','max_decisions'),('instruments-v412','max_steps')):
            with self.subTest(api=api_name):
                api, broker = self.make(public_api=api_name)
                sid = api.open()['session']
                description = api.dispatch({'method':'reset','session':sid,'seed':0,limit_field:2},'r')
                self.assertEqual(description['steps'],0)
                self.assertNotIn('decisions',description)
                self.assertEqual(broker.runtime.max_decisions,2)
                checkpoint = api.clone(sid)['checkpoint']
                self.assertEqual(api.restore(sid,checkpoint)['continuation'],'exact')
                for seed in (None,0):
                    with self.assertRaisesRegex(ExperimentError,'restore accepts only'):
                        api.dispatch({'method':'restore','session':sid,'checkpoint':checkpoint,'sticky_seed':seed},'r')

    def test_history_capacity_is_per_instance_and_ceil_per_million_frames(self):
        unit = 512 * 1024**2
        for frames, capacity, expected in ((1_000_001,None,unit),
                (1,'per-million-frames',unit),(1_000_000,'per-million-frames',unit),
                (1_000_001,'per-million-frames',2*unit),(2_000_000,'per-million-frames',2*unit),
                (2_000_001,'per-million-frames',3*unit)):
            with self.subTest(frames=frames,capacity=capacity):
                api, _ = self.make(frames=frames,capacity=capacity)
                self.assertEqual(api.limits()['max_history_bytes'],expected)
        self.assertEqual(Experiments.MAX_HISTORY_BYTES,unit)


if __name__ == '__main__': unittest.main()
