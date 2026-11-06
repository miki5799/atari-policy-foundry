from method_fixtures import recipe as resolve
"""Changed package/client boundary only; synthetic public RPC, no game/model/run."""
from pathlib import Path
import tempfile
import time
import unittest
from jaxatari_harness.broker import Broker
from jaxatari_harness.capsules import export
import importlib.util
import sys
from unittest.mock import patch

class PublicRuntime:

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
        truncated = self.index >= self.max_decisions
        return dict(observation={'episode_step': self.index, 'objects': []}, reward=action, terminated=False, truncated=truncated, termination_reason='decision_guard' if truncated else None, native_frames=4, episode_native_frames=self.index * 4)

    def fork(self):
        return PublicRuntime()

class Policy:

    def __init__(self, action):
        self.action = action

    def act(self, observation):
        return self.action

class HypothesesPort(unittest.TestCase):

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        recipe = resolve('v414', model='fixture', reasoning_effort='xhigh', game='frostbite')
        export(recipe, self.root / 'capsule')
        self.broker = Broker(recipe, self.root / 'capsule', self.root / 'private', time.time() + 60, runtime=PublicRuntime())
        self.addCleanup(self.broker.close)
        self.enterContext(patch.dict(sys.modules))
        for name in ('environment', 'policy_bundle', 'instruments', 'repair', 'hypotheses'):
            spec = importlib.util.spec_from_file_location(name, self.broker.capsule / (name + '.py'))
            module = importlib.util.module_from_spec(spec)
            sys.modules[name] = module
            spec.loader.exec_module(module)
            setattr(self, name, module)
        self.environment.exchange = self.exchange
        self.env = self.environment.Environment()
        self.addCleanup(self.env.close)
        self.env.reset(0)

    def exchange(self, payload):
        try:
            return {'ok': True, 'result': self.broker.public_dispatch(payload, 'public-port')}
        except Exception as error:
            return {'ok': False, 'error': str(error)}

    def test_hypotheses_capture_forecasts_and_release_cases_through_client(self):
        (self.broker.capsule / 'policy.py').write_text('class Policy:\n def act(self, obs): return 0\n')
        checkpoint = self.env.clone()
        calls = []

        def forecast(context, alternative, horizon):
            calls.append(self.broker.completed_frames)
            return horizon if alternative == 'idle' else 0
        kwargs = dict(models={'wrong': forecast}, alternatives={'idle': Policy(0), 'move': Policy(1)}, context={'step': 0}, sources='policy.py', measure=lambda initial, rows: sum((r['reward'] for r in rows)), metric='return-v1', max_steps=2, tolerance=0, memory_provenance={'idle': 'stateless', 'move': 'stateless'}, choose={'wrong': lambda context, predictions: 'idle'})
        report = self.hypotheses.test_hypotheses(self.env, checkpoint, **kwargs)
        checkpoint.release()
        self.assertEqual(calls, [0, 0])
        self.assertEqual(report['summary'], dict(violations=2, wrong_rankings=1, unknown=0, regret={'wrong': 2}))
        self.assertIn('policy.py', report['source_manifest']['files'])
        self.env.reset(0)
        recipe = self.repair.record_case(self.env, name='prefix', seed=0, test='return', test_version='v1', versions={'model': 'v1'})
        case = {'recipe': recipe, 'experiment': report}
        failed = next(self.hypotheses.run_hypothesis_cases(self.env, [case], lambda env, cp, case: dict(kwargs, metric='changed')))
        self.assertEqual(failed['summary']['outcome'], 'unknown')
        self.assertEqual(self.environment.limits()['checkpoints'], 0)
        with self.assertRaisesRegex(ValueError, 'capsule'):
            self.hypotheses.test_hypotheses(self.env, 'unused', **dict(kwargs, sources='../private/policy.py'))

    def test_exported_evaluation_handles_use_transport_and_capsule_source_boundary(self):
        self.assertIn('charged_native_frames', self.environment.status())
        with self.assertRaisesRegex(self.environment.ExperimentError, 'pool'):
            self.env.reset(999)
        envelopes = []

        def exchange(payload):
            envelopes.append(payload)
            result = {'job': 'job-id', 'policy_sha256': 'frozen'} if payload.get('method') == 'submit' else {'status': 'completed'}
            return {'ok': True, 'result': result}
        self.environment.exchange = exchange
        (self.broker.capsule / 'policy.py').write_text('class Policy:\n def act(self, obs): return 0\n')
        job = self.environment.submit_evaluation(seeds=[0])
        self.assertEqual(job.wait()['status'], 'completed')
        job.cancel()
        self.assertEqual([p['method'] for p in envelopes], ['submit', 'result', 'cancel'])
        self.assertTrue(all((p['op'] == 'evaluation' for p in envelopes)))
        with self.assertRaisesRegex(ValueError, 'capsule'):
            self.environment.local_path('../private')
if __name__ == '__main__':
    unittest.main()
