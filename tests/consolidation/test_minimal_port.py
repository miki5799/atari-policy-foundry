"""Minimal capability parity against exact source with injected synthetic workers."""
import ast
from collections import OrderedDict, deque
from copy import deepcopy
import hashlib
from pathlib import Path
import subprocess
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from jaxatari_harness.capabilities.minimal import MinimalCapabilities, PolicyValidationError

PINS = {'v1':'8f3d70f325ee7faf2a3f914b39aea0651b71edd2',
        'dense':'ddcadd376efe4cef80e6623c32183763a6ee36bf',
        'v2':'fd157da1fd88b0b2d412b1f1da1df73304790334'}


class Runtime:
    """Only public deterministic transitions and opaque snapshot registry."""
    def __init__(self):
        self.total_native_frames = self.total_decisions = 0
        self.index, self.seed, self.sticky, self.done = 0, 0, 0, True
        self.max_decisions, self.serial = 27000, 0
        self.snapshots = OrderedDict()
        self.reset_count = 0

    def observation(self):
        return {'episode_step':self.index,'objects':[{'category':'Lives',
            'value':10-self.index//31,'x':0,'y':0,'width':1,'height':1,'hud':True,'orientation':None}]}

    def reset(self, seed):
        self.index, self.seed, self.sticky, self.done = 0, seed, seed, False
        self.reset_count += 1
        return self.observation()

    def step(self, action):
        if self.done:
            raise RuntimeError('terminal synthetic state')
        self.index += 1
        self.sticky = (self.sticky*17+action+1)%257
        terminated = self.index == 285
        truncated = not terminated and self.index >= self.max_decisions
        frames = 2 if terminated else 4
        self.total_native_frames += frames
        self.total_decisions += 1
        self.done = terminated or truncated
        return {'observation':self.observation(),'reward':float(self.sticky+1) if self.index%17 == 0 else 0.0,
            'terminated':terminated,'truncated':truncated,'native_frames':frames,
            'termination_reason':'game_over' if terminated else 'decision_guard' if truncated else None}

    def clone(self):
        handle = f'{self.serial:032x}'
        self.serial += 1
        self.snapshots[handle] = self.index,self.seed,self.sticky,self.done
        while len(self.snapshots)>256:
            self.snapshots.popitem(last=False)
        return handle

    def restore(self, handle):
        self.index,self.seed,self.sticky,self.done = self.snapshots[handle]
        self.snapshots.move_to_end(handle)
        return self.observation()

    def release(self, handle):
        self.snapshots.pop(handle,None)


class Failure(RuntimeError):
    def __init__(self, category):
        self.category = category
        super().__init__('private worker failure text must not cross the preflight boundary')


class Worker:
    def __init__(self, source, log):
        log.append(('create',source))
        self.source,self.log,self.calls = source,log,0
        if not source.strip() or source == 'bad-syntax':
            raise Failure('syntax')

    def reset(self):
        self.log.append(('reset',self.source))
        self.calls = 0
        if self.source == 'bad-reset':
            raise Failure('reset')

    def act(self, obs):
        self.calls += 1
        if self.source == 'fail-during-act' and self.calls == 4:
            raise Failure(None)
        return self.calls%18

    def close(self):
        self.log.append(('close',self.source))


def original(name, factory):
    raw = subprocess.check_output(['git','show',PINS[name]+':research/jaxatari/scaffolds/common/broker.py'],text=True)
    tree = ast.parse(raw)
    selected = []
    for node in tree.body:
        if isinstance(node,ast.FunctionDef) and node.name == 'life_value':
            selected.append(node)
        if isinstance(node,ast.ClassDef) and node.name in ('PolicyValidationError','Broker'):
            if node.name == 'Broker':
                node.body = [method for method in node.body if isinstance(method,ast.FunctionDef)
                             and method.name not in ('__init__','poll_once')]
            selected.append(node)
    namespace = dict(hashlib=hashlib,time=time,deque=deque,PolicyProcess=factory)
    exec(compile(ast.Module(body=selected,type_ignores=[]),'pinned-minimal-'+name,'exec'),namespace)
    return namespace['Broker'].__new__(namespace['Broker'])


class MinimalPort(unittest.TestCase):
    def make(self, name, *, pinned=False):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        log,events = [],[]
        factory = lambda source: Worker(source,log)
        broker = original(name,factory) if pinned else SimpleNamespace()
        broker.runtime,broker.private,broker.deadline = Runtime(),Path(temp.name),1000
        broker.charged_frames,broker.completed_frames,broker.frame_budget = 0,0,100000
        broker.handles = set()
        broker.event = lambda event: events.append(deepcopy(event))
        if pinned:
            api = broker
        else:
            def reserve(count, request):
                if time.time()>=broker.deadline:
                    raise ValueError('learning deadline reached')
                frames = count*4
                if broker.charged_frames+frames>broker.frame_budget:
                    raise ValueError('native-frame budget exhausted; request a smaller experiment')
                broker.charged_frames += frames
                return frames
            def reconcile(reserved,before):
                used = broker.runtime.total_native_frames-before
                broker.completed_frames += used
                broker.charged_frames -= reserved-used
            broker.reserve,broker.reconcile,broker.policy_factory = reserve,reconcile,factory
            broker.status = lambda: {'seconds_remaining':max(0,broker.deadline-time.time()),
                'charged_native_frames':broker.charged_frames,'completed_native_frames':broker.completed_frames,
                'native_frame_budget':broker.frame_budget,'development_seeds':[0,1]}
            api = MinimalCapabilities(broker,checkpoint_windows='fixed' if name=='v1' else 'selectable',
                                      isolated_preflight=name=='v2')
            self.addCleanup(api.close)
        return api,broker,log,events

    def scenario(self, name, retention, *, pinned=False):
        api,broker,log,events = self.make(name,pinned=pinned)
        with patch.object(time,'time',return_value=10):
            evaluated = api.evaluate({'source':'good','seeds':[0,1],'max_decisions':300,
                'trace_stride':1,'checkpoint_stride':1,'event_retention':retention},'a'*32)
            for episode in evaluated['episodes']:
                self.assertEqual(len(episode['trace']),256)
                self.assertEqual(len(episode['death_counterexamples']),8)
                self.assertTrue(all(len(item['window'])<=16 for item in episode['event_counterexamples']))
                expected = [0,50,100,150,200,250][-4:] if name=='v1' else [281,282,283,284]
                self.assertEqual([cp['decision'] for cp in episode['recent_checkpoints']],expected)
            checkpoint = evaluated['episodes'][0]['recent_checkpoints'][-1]['id']
            first = api.probe({'checkpoint':checkpoint,'actions':[[1]*8,[1]*8]},'b'*32)
            self.assertEqual(first['branches'][0],first['branches'][1])
            self.assertEqual(first['note'],'Action-only probe; no policy memory was restored.')
            old_handles = set(api.handles)
            next_result = api.evaluate({'source':'good','max_decisions':1},'c'*32)
            self.assertTrue(old_handles.isdisjoint(api.handles))
            with self.assertRaisesRegex(ValueError,'unknown checkpoint'):
                api.probe({'checkpoint':checkpoint,'actions':[[1]]},'d'*32)
        return evaluated,first,next_result,log,events,broker.charged_frames,broker.completed_frames,sorted(api.handles)

    def test_fixed_dense_and_v2_windows_probe_and_accounting_match_sources(self):
        for name,retention in (('v1','latest'),('dense','first'),('dense','latest'),('v2','latest')):
            with self.subTest(source=name,retention=retention):
                self.assertEqual(self.scenario(name,retention),self.scenario(name,retention,pinned=True))

    def test_v2_preflight_preserves_old_checkpoints_and_zero_reservation(self):
        for name in ('v1','dense','v2'):
            for source in ('','bad-syntax','bad-reset','fail-during-act'):
                with self.subTest(source=name,policy=source):
                    outcomes = []
                    for pinned in (False,True):
                        api,broker,log,events = self.make(name,pinned=pinned)
                        with patch.object(time,'time',return_value=10):
                            good = api.evaluate({'source':'good','max_decisions':1},'a'*32)
                            old_handles = set(api.handles)
                            try:
                                api.evaluate({'source':source,'max_decisions':10},'b'*32)
                            except Exception as error:
                                failed = (type(error).__name__,str(error))
                            else:
                                self.fail('expected failed synthetic policy')
                        outcomes.append((failed,broker.charged_frames,broker.completed_frames,
                            broker.runtime.total_native_frames,old_handles==api.handles,log,events))
                    self.assertEqual(*outcomes)
                    if name=='v2' and source!='fail-during-act':
                        self.assertEqual(outcomes[0][1:5],(4,4,4,True))
                        self.assertIn('zero frames reserved',outcomes[0][0][1])
                    else:
                        self.assertEqual(outcomes[0][1:3],(44,4))
                    if source=='fail-during-act':
                        self.assertEqual(outcomes[0][3],16)

    def test_request_bounds_and_public_operation_whitelist(self):
        invalid = [{'seeds':[0,1,2]},{'seeds':[True]},{'seeds':[8]},
            {'max_decisions':27001},{'max_decisions':True},{'trace_stride':False},
            {'checkpoint_stride':0},{'checkpoint_stride':51},{'event_retention':'unknown'}]
        for fields in invalid:
            for pinned in (False,True):
                api,broker,_,_ = self.make('v2',pinned=pinned)
                with patch.object(time,'time',return_value=10),self.assertRaises(ValueError):
                    api.evaluate({'source':'good',**fields},'a'*32)
                self.assertEqual(broker.charged_frames,0)
                self.assertEqual(broker.runtime.total_native_frames,0)
        api,broker,_,_ = self.make('v1')
        with patch.object(time,'time',return_value=10):
            evaluated = api.evaluate({'source':'good','max_decisions':1},'e'*32)
            handle = evaluated['episodes'][0]['recent_checkpoints'][0]['id']
            before = broker.charged_frames
            for actions in ([],[[0]]*9,[[]],[[0]*129],[[True]],[[18]]):
                with self.assertRaises(ValueError):
                    api.probe({'checkpoint':handle,'actions':actions},'f'*32)
                self.assertEqual(broker.charged_frames,before)
            self.assertEqual(len(api.probe({'checkpoint':handle,'actions':[[0]*128]},'1'*32)['branches'][0]),1)
            self.assertNotIn('development_seeds',api.dispatch({'op':'status'},'a'*32))
            for op in ('experiment','evaluation','predict','clone'):
                with self.assertRaisesRegex(ValueError,'unknown operation'):
                    api.dispatch({'op':op},'a'*32)
        with self.assertRaisesRegex(ValueError,'clone, restore, release'):
            MinimalCapabilities(SimpleNamespace(runtime=object()),checkpoint_windows='fixed',isolated_preflight=False)


if __name__ == '__main__': unittest.main()
