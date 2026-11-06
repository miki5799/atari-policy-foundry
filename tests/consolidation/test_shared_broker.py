from method_fixtures import recipe as resolve
"""Changed public boundary and shared history/accounting, zero Atari frames."""
import copy
from pathlib import Path
import tempfile
import time
import unittest
from jaxatari_harness.broker import Broker
from jaxatari_harness.capabilities.experiments import ExperimentError

class ToyRuntime:

    def __init__(self):
        self.total_native_frames = 0
        self.max_decisions = 100

    def reset(self, seed):
        self.index = 0
        return {'episode_step': 0, 'objects': []}

    def capture(self):
        return (self.index, self.max_decisions)

    def activate(self, state):
        self.index, self.max_decisions = state

    def step(self, action):
        self.index += 1
        self.total_native_frames += 4
        done = self.index >= self.max_decisions
        return dict(observation={'episode_step': self.index, 'objects': []}, reward=action, terminated=False, truncated=done, termination_reason='decision_guard' if done else None, native_frames=4, episode_native_frames=self.index * 4)

    def fork(self):
        return ToyRuntime()

class Policy:

    def __init__(self, source):
        pass

    def reset(self):
        pass

    def act(self, observation):
        return 1

    def close(self):
        pass

class SharedBrokerTests(unittest.TestCase):

    def broker(self, family):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name).resolve()
        recipe = resolve(family, model='gpt-6.1-sol', reasoning_effort='xhigh')
        b = Broker(recipe, root / 'capsule', root / 'private', time.time() + 60, runtime=ToyRuntime(), policy_factory=Policy)
        self.addCleanup(b.close)
        return b

    def call(self, b, method, **fields):
        return b.public_dispatch(dict(op='experiment', method=method, **fields), 'fixture')

    def test_public_boundary_and_shared_accounting(self):
        for family in ('a2', 'v412'):
            b = self.broker(family)
            sid = self.call(b, 'open')['session']
            self.call(b, 'reset', session=sid, seed=0)
            self.call(b, 'steps', session=sid, actions=[1, 2])
            self.assertEqual(b.charged_frames, 8)
            self.assertEqual(b.completed_frames, 8)
            limits = self.call(b, 'limits')
            if family == 'a2':
                self.assertIn('storage_bytes', limits)
                self.assertNotIn('checkpoints', limits)
                with self.assertRaisesRegex(ExperimentError, 'unavailable'):
                    self.call(b, 'clone', session=sid)
                with self.assertRaises(ExperimentError):
                    self.call(b, 'reset', session=sid, seed=8)
            else:
                cp = self.call(b, 'clone', session=sid)['checkpoint']
                first = self.call(b, 'steps', session=sid, actions=[3])
                self.call(b, 'restore', session=sid, checkpoint=cp)
                second = self.call(b, 'steps', session=sid, actions=[3])
                self.assertEqual(first['rows'], second['rows'])
                self.assertEqual(b.charged_frames, 16)
                self.call(b, 'reset', session=sid, seed=8)

    def test_sync_a2_consumes_protected_fold_and_records_history(self):
        b = self.broker('a2')
        result = b.public_dispatch({'op': 'evaluate', 'source': 'class Policy: pass', 'fold': 'validation-a', 'max_decisions': 2}, 'fixture')
        self.assertEqual(result['fold'], 'validation-a-1')
        self.assertEqual([r['seed'] for r in result['episodes']], list(range(8, 12)))
        self.assertEqual(b.charged_frames, 32)
        self.assertTrue(all(('history' in r for r in result['episodes'])))
        self.assertEqual(b.development_folds.used['validation-a'], 1)

    def test_a2_preflight_error_keeps_public_explanation(self):
        import json
        b = self.broker('a2')
        rid = 'a' * 32
        request = {'op': 'evaluate', 'source': '', 'fold': 'exploration', 'seeds': [0]}
        (b.mailbox / 'requests' / (rid + '.json')).write_text(json.dumps(request))
        b.poll_once()
        response = json.loads((b.mailbox / 'responses' / (rid + '.json')).read_text())
        self.assertIn('empty policy source', response['error'])
        self.assertEqual(b.charged_frames, 0)
