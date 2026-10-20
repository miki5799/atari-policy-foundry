"""Controlled experimental access with synthetic transitions, no games or runs."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from jaxatari_harness.broker import Broker
from jaxatari_harness.capabilities.experiments import ExperimentError
from jaxatari_harness.capabilities.interaction import validate
from jaxatari_harness.recipes import ResolvedRecipe, canonical, resolve


SOURCE = 'class Policy:\n    def act(self, observation): return 1\n'
PRIVATE = 'private-prefix-marker'


class Runtime:
    def __init__(self, *, fail=False):
        self.total_native_frames = self.resets = 0
        self.max_decisions = 100
        self.fail = fail

    def observation(self):
        return dict(episode_step=self.index, objects=[dict(category='Player', x=1, y=2,
            width=3, height=4, hud=False, orientation=None, value=None, private=PRIVATE)], private=PRIVATE)

    def reset(self, seed):
        self.index = 0
        self.resets += 1
        return self.observation()

    def capture(self):
        return self.index, self.max_decisions

    def activate(self, state):
        self.index, self.max_decisions = state

    def step(self, action):
        if self.fail and self.index == 1:
            raise RuntimeError(PRIVATE)
        self.index += 1
        self.total_native_frames += 4
        terminated = self.index == 2
        truncated = not terminated and self.index >= self.max_decisions
        return dict(observation=self.observation(), reward=1.5, native_frames=4,
            episode_native_frames=self.index*4, terminated=terminated, truncated=truncated,
            termination_reason='game_over' if terminated else 'decision_guard' if truncated else None,
            private=PRIVATE)

    def fork(self):
        raise AssertionError('rollout-only must not create asynchronous evaluations')


class Policy:
    def __init__(self, source):
        if source == 'bad-init':
            raise RuntimeError(PRIVATE)
    def reset(self): pass
    def act(self, observation): return 1
    def close(self): pass


class Replay:
    """An already committed durable response, without a new dispatch."""
    failed = False
    def __init__(self, response): self.response = response
    def begin(self, rid, request): return deepcopy(self.response)
    def complete(self, rid, response): raise AssertionError('replay must not commit new effects')
    def checkpoint(self): pass


class InteractionTests(unittest.TestCase):
    def setUp(self):
        self.serial = 0

    def broker(self, arm='rollout', *, fail=False):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        root = Path(directory).resolve()
        recipe = resolve('a32-frostbite-source-v1', model='gpt-6.1-sol', reasoning_effort='xhigh').as_dict()
        recipe['profile']['interaction_contract'] = dict(kind='experiment-design-v1', arm=arm,
            rollout_max_decisions=25000)
        broker = Broker(ResolvedRecipe(canonical(recipe)), root/'capsule', root/'private',
            time.time()+60, runtime=Runtime(fail=fail), policy_factory=Policy)
        self.addCleanup(broker.close)
        return broker

    def request(self, broker, request, *, raw=False):
        self.serial += 1
        rid = format(self.serial, '032x')
        (broker.mailbox/'requests'/(rid+'.json')).write_text(request if raw else json.dumps(request))
        self.assertTrue(broker.poll_once())
        response = json.loads((broker.mailbox/'responses'/(rid+'.json')).read_text())
        return response

    def evaluation(self, broker, **kwargs):
        return self.request(broker, dict(op='evaluate', source=SOURCE, seeds=[0], **kwargs))

    def test_contract_requires_exact_named_shape(self):
        for selected in (None, {}, dict(kind='experiment-design-v1', arm='other', rollout_max_decisions=25000),
                         dict(kind='experiment-design-v1', arm='rollout', rollout_max_decisions=True),
                         dict(kind='experiment-design-v1', arm='rollout', rollout_max_decisions=1)):
            with self.subTest(selected=selected), self.assertRaises(ValueError):
                validate(selected)

    def test_direct_rpc_gate_denies_sessions_async_and_partial_horizons_without_simulation(self):
        broker = self.broker()
        denied = [dict(op='experiment', method=method) for method in
            ('open','limits','reset','observe','steps','clone','restore','close','release')]
        denied += [dict(op='evaluation', method=method) for method in ('submit','result','cancel','release')]
        denied += [dict(op='probe')]
        denied += [dict(op='evaluate', source=SOURCE, seeds=[0], max_decisions=limit)
                   for limit in (1,24999,25001,True,25000.0)]
        denied += [dict(op='evaluate', source=SOURCE, seeds=[0], max_decisions=25000, trace_stride=1),
                   dict(op='status', method='observe')]
        for request in denied:
            with self.subTest(request=request), self.assertRaises(ExperimentError):
                broker.public_dispatch(request, 'denied')
        self.assertEqual(broker.runtime.resets, 0)
        self.assertEqual(broker.runtime.total_native_frames, 0)
        self.assertEqual(broker.status()['charged_native_frames'], 0)
        self.assertEqual(broker.development_folds.used['validation-a'], 0)
        self.assertEqual(broker.public_contract['rpc'],
            {'status':[None], 'evaluate':[None], 'experiment':['history']})

    def test_complete_own_trajectory_is_available_and_wrong_handle_or_prefix_is_denied(self):
        broker = self.broker()
        response = self.evaluation(broker)
        self.assertTrue(response['ok'], response)
        result = response['result']
        row = result['episodes'][0]
        self.assertEqual(row['return'], 3.0)
        self.assertEqual(row['native_frames'], 8)
        self.assertEqual(broker.runtime.max_decisions, 25000)
        self.assertEqual(result['scoring'], dict(status='complete', primary_mean=3.0, planned_denominator=1))
        handle = row['history']
        history = self.request(broker, dict(op='experiment', method='history', history=handle))
        self.assertTrue(history['ok'], history)
        self.assertEqual(history['result']['total'], 3)
        self.assertEqual(len(history['result']['rows']), 3)
        self.assertNotIn(PRIVATE, json.dumps(history))
        self.assertEqual(broker.runtime.total_native_frames, 8)
        for wrong in ('foreign:2', handle.rsplit(':',1)[0]+':1', handle.rsplit(':',1)[0]+':3', []):
            response = self.request(broker, dict(op='experiment', method='history', history=wrong))
            self.assertEqual(response, dict(ok=False, error='request_rejected_or_technical_error'))
        status = self.request(broker, dict(op='status'))
        self.assertEqual(status['result']['charged_native_frames'], 8)

    def test_failed_prefix_is_retained_privately_but_neither_return_nor_history_is_published(self):
        broker = self.broker(fail=True)
        response = self.evaluation(broker, max_decisions=25000)
        self.assertTrue(response['ok'], response)
        row = response['result']['episodes'][0]
        self.assertEqual(row, dict(episode=1, seed=0, status='technical_error', **{'return':None}))
        self.assertEqual(response['result']['scoring']['status'], 'incomplete')
        self.assertIsNone(response['result']['scoring']['primary_mean'])
        self.assertNotIn(PRIVATE, json.dumps(response))
        self.assertNotIn('history', json.dumps(response))
        self.assertEqual(broker.runtime.total_native_frames, 4)
        self.assertGreater(broker.status()['charged_native_frames'], 0)
        branch, record = next(iter(broker.experiments.branches.items()))
        self.assertEqual(record['depth'], 1)
        history = self.request(broker, dict(op='experiment', method='history', history=branch+':1'))
        self.assertFalse(history['ok'])
        self.assertEqual(broker.interaction.histories, set())

    def test_bad_policy_and_malformed_mailbox_errors_do_not_expose_private_detail(self):
        broker = self.broker()
        requests = [dict(op='evaluate', source='bad-init', seeds=[0], max_decisions=25000),
                    dict(op='evaluate', source=SOURCE, fold='validation-b', max_decisions=25000)]
        for request in requests:
            response = self.request(broker, request)
            self.assertEqual(response, dict(ok=False, error='request_rejected_or_technical_error'))
        for raw in ('{', '[]', '"'+PRIVATE+'"'):
            response = self.request(broker, raw, raw=True)
            self.assertEqual(response, dict(ok=False, error='request_rejected_or_technical_error'))
        self.assertEqual(broker.runtime.total_native_frames, 0)
        self.assertEqual(broker.development_folds.used['validation-b'], 0)

    def test_replayed_terminal_result_reestablishes_only_successful_history_after_fold_exhaustion(self):
        broker = self.broker()
        request = dict(op='evaluate', source=SOURCE, fold='validation-a', max_decisions=25000)
        raw = {'ok':True, 'result':broker.public_dispatch(request, 'original')}
        handles = {row['history'] for row in raw['result']['episodes']}
        broker.development_folds.used['validation-a'] = 2
        broker.durable = Replay(raw)
        frames = broker.runtime.total_native_frames
        with patch.object(broker, 'public_dispatch', side_effect=AssertionError('replay redispatched')):
            response = self.request(broker, request)
        self.assertTrue(response['ok'], response)
        self.assertEqual(broker.interaction.histories, handles)
        self.assertEqual(broker.runtime.total_native_frames, frames)
        # Replay may not make extra history request fields acceptable.
        broker.durable = Replay(dict(ok=True, result=dict(rows=[], total=1)))
        response = self.request(broker, dict(op='experiment', method='history',
            history=next(iter(handles)), session='forbidden'))
        self.assertFalse(response['ok'])
        # Even an unprojected retained response cannot expose foreign history.
        broker.durable = Replay(dict(ok=True, result=dict(rows=[dict(reward=PRIVATE)], total=2)))
        response = self.request(broker, dict(op='experiment', method='history', history='foreign:1'))
        self.assertEqual(response, dict(ok=False, error='request_rejected_or_technical_error'))

    def test_free_arm_retains_sessions_and_selectable_evaluation_horizons(self):
        broker = self.broker('free')
        session = broker.public_dispatch(dict(op='experiment', method='open'), 'free-open')['session']
        broker.public_dispatch(dict(op='experiment', method='reset', session=session, seed=0,
            max_decisions=1), 'free-reset')
        result = broker.public_dispatch(dict(op='experiment', method='steps', session=session, actions=[1]), 'free-step')
        self.assertEqual(result['steps'], 1)
        result = broker.public_dispatch(dict(op='evaluate', source=SOURCE, seeds=[1], max_decisions=1), 'free-evaluate')
        self.assertEqual(result['episodes'][0]['decisions'], 1)
        self.assertEqual(result['episodes'][0]['outcome'], 'decision_guard')
        self.assertIn('evaluation', broker.public_contract['rpc'])
        response = {'ok':True, 'result':result}
        self.assertIs(broker.interaction.project(broker, {}, response), response)


if __name__ == '__main__':
    unittest.main()
