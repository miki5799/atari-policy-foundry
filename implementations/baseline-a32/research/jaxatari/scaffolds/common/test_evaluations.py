"""Concurrency, failure and public protocol checks; no Atari frames."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
import types
import unittest
from unittest.mock import patch

from test_broker_diagnostics import load_module, HERE
from test_experiments import ToyRuntime
from experiments import ExperimentError


class Runtime(ToyRuntime):
    def __init__(self, *args, **kwargs):
        super().__init__()
    def fork(self):
        return Runtime()


class Policy:
    live = peak = 0
    lock = threading.Lock()
    def __init__(self, source):
        if source == 'invalid':
            raise ValueError('/private/secret')
        self.action = int(source)
        self.n = 0
        with self.lock:
            Policy.live += 1
            Policy.peak = max(Policy.peak, Policy.live)
    def reset(self):
        self.n = 0
    def act(self, obs):
        time.sleep(.0005)
        self.n += 1
        if self.action == 99 and self.n == 3:
            raise ValueError('/private/secret')
        return (self.action + self.n) % 18
    def close(self):
        with self.lock:
            Policy.live -= 1


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        runtime = types.ModuleType('runtime');runtime.Runtime=Runtime;runtime.LOCAL=Path('/unused')
        policy = types.ModuleType('policy_process');policy.PolicyProcess=Policy
        with patch.dict(sys.modules, runtime=runtime, policy_process=policy):
            module=load_module('parallel_broker', HERE/'broker.py')
        root=Path(self.temp.name).resolve()
        self.b=module.Broker(root/'capsule',root/'private',time.time()+60,game='toy')
        self.addCleanup(self.b.close)
        self.e=self.b.evaluations
        Policy.live=Policy.peak=0

    def submit(self, source='1', seeds=(0,1), limit=70, workers=2, fold="exploration"):
        selected = None if seeds is None else list(seeds)
        return self.e.submit(dict(source=source,seeds=selected,fold=fold,
                                  max_decisions=limit,workers=workers),'test')['job']

    def wait(self, token):
        until=time.monotonic()+5
        while time.monotonic()<until:
            self.e.pump()
            result=self.e.result(token)
            if result['status'] in ('completed','cancelled','failed'):
                return result
            time.sleep(.001)
        self.fail('background job stalled')

    def history(self, token):
        return self.b.experiments.history(token,count=128)['rows']

    def test_serial_parallel_exact_policy_memory_rng_histories_and_order(self):
        serial=self.wait(self.submit(seeds=(1,0),workers=1))
        parallel=self.wait(self.submit(seeds=(1,0),workers=2))
        self.assertEqual(Policy.peak,2)
        for a,b in zip(serial['episodes'],parallel['episodes']):
            self.assertEqual({k:v for k,v in a.items() if k!='history'}, {k:v for k,v in b.items() if k!='history'})
            self.assertEqual(self.history(a['history']),self.history(b['history']))
        self.assertEqual([e['seed'] for e in parallel['episodes']],[1,0])
        self.assertEqual(self.b.completed_frames,1120)
        self.assertEqual(self.b.charged_frames,1120)

    def test_global_budget_cannot_be_oversubscribed(self):
        self.b.frame_budget=300
        result=self.wait(self.submit(limit=70))
        self.assertLessEqual(self.b.charged_frames,300)
        self.assertEqual(self.b.completed_frames,self.b.charged_frames)
        self.assertTrue(any(e['status']=='failed' for e in result['episodes']))

    def test_initialization_failure_zero_frames_and_sanitized(self):
        result=self.wait(self.submit('invalid'))
        self.assertEqual(result['status'],'failed')
        self.assertEqual(self.b.charged_frames,0)
        self.assertNotIn('/private',json.dumps(result))
        self.b.close()
        self.assertEqual(self.e.result(result['job'])['status'],'failed')

    def test_protected_folds_are_one_way_and_invalid_source_does_not_burn_one(self):
        with self.assertRaisesRegex(ExperimentError,"not consumed"):
            self.submit("invalid",seeds=None,fold="validation-a")
        self.assertEqual(self.b.status()["development_folds"]["validation-a"]["folds_consumed"],0)
        first=self.wait(self.submit(seeds=None,fold="validation-a",limit=4))
        second=self.wait(self.submit(seeds=None,fold="validation-a",limit=4))
        self.assertEqual((first["fold"],first["seeds"]),("validation-a-1",[8,9,10,11]))
        self.assertEqual((second["fold"],second["seeds"]),("validation-a-2",[12,13,14,15]))
        with self.assertRaisesRegex(ExperimentError,"no unused"):
            self.submit(seeds=None,fold="validation-a",limit=4)

    def test_action_failure_keeps_reservation_and_history_prefix(self):
        result=self.wait(self.submit('99',seeds=(0,),limit=10))
        self.assertEqual(result['status'],'failed')
        self.assertEqual(self.b.completed_frames,8)
        self.assertEqual(self.b.charged_frames,40)
        self.assertEqual(len(self.history(result['episodes'][0]['history'])),3)

    def test_cancel_and_shutdown_close_workers_without_discarding_work(self):
        job=self.submit(seeds=range(8),limit=1000)
        while self.b.completed_frames==0:
            self.e.pump();time.sleep(.001)
        self.e.cancel(job)
        self.b.close()
        result=self.e.result(job)
        self.assertEqual(result['status'],'cancelled')
        self.assertEqual(Policy.live,0)
        self.assertEqual(len(result['episodes']),8)
        self.assertGreater(self.b.completed_frames,0)
        self.assertGreaterEqual(self.b.charged_frames,self.b.completed_frames)
        self.assertTrue(any(e['native_frames']==0 for e in result['episodes']))

    def test_deadline_stops_workers(self):
        job=self.submit(limit=1000)
        self.b.deadline=0
        result=self.wait(job)
        self.assertEqual(result['status'],'failed')
        self.assertLessEqual(self.b.charged_frames,512)

    def test_history_quota_failure_is_bounded_and_does_not_deadlock(self):
        self.b.experiments.MAX_HISTORY_BYTES=1024
        result=self.wait(self.submit(limit=70))
        self.assertIn(result['status'],('failed','cancelled'))
        self.assertLessEqual(self.b.experiments.history_bytes,1024)
        self.assertLessEqual(self.e.messages.qsize(),2)

    def test_wire_is_responsive_and_client_retrieves_frozen_source(self):
        import importlib.util
        lab=load_module('parallel_client_lab',HERE.parent/'template/lab.py')
        lab.CAPSULE=self.b.capsule
        with patch.dict(sys.modules,lab=lab):
            spec=importlib.util.spec_from_file_location('parallel_public_environment',HERE.parent/'template/environment.py')
            env=importlib.util.module_from_spec(spec);sys.modules[spec.name]=env;spec.loader.exec_module(env)
        def exchange(req):
            rid=__import__('secrets').token_hex(16)
            path=self.b.mailbox/'requests'/f'{rid}.json'
            path.write_text(json.dumps(req))
            self.b.poll_once()
            reply=json.loads((self.b.mailbox/'responses'/path.name).read_text())
            path.unlink();(self.b.mailbox/'responses'/path.name).unlink()
            return reply
        env.exchange=exchange
        (self.b.capsule/'policy.py').write_text('1')
        with patch.dict(sys.modules,lab=lab):
            job=env.submit_evaluation(seeds=[0,1],max_decisions=100)
        (self.b.capsule/'policy.py').write_text('9')
        self.assertEqual(job.policy_sha256,hashlib.sha256(b'1').hexdigest())
        start=time.monotonic();env.status();self.assertLess(time.monotonic()-start,.1)
        result=self.wait(job.id)
        self.assertEqual(job.result()['policy_sha256'],result['policy_sha256'])
        job.release()
        self.assertNotIn(job.id,self.e.jobs)
        self.assertEqual(len(self.history(result['episodes'][0]['history'])),101)

    def test_global_worker_cap_across_jobs_and_record_limits(self):
        jobs=[self.submit(limit=100) for _ in range(4)]
        with self.assertRaises(ExperimentError):self.submit()
        with self.assertRaises(ExperimentError):self.e.dispatch(dict(method='release',job=jobs[0]),'x')
        for job in jobs:self.wait(job)
        self.assertEqual(Policy.peak,2)
        self.e.MAX_JOBS=4
        with self.assertRaises(ExperimentError):self.submit()

    def test_interleaved_public_session_and_history_remain_exact(self):
        api=self.b.experiments
        sid=api.open()['session'];api.reset(sid,3)
        cp=api.clone(sid)['checkpoint']
        job=self.submit(limit=70)
        original=api.steps(sid,[1,2,3],None,'test')['rows']
        self.wait(job)
        api.restore(sid,cp)
        replay=api.steps(sid,[1,2,3],None,'test')['rows']
        self.assertEqual(original,replay)
        self.assertEqual(self.b.completed_frames,584)


if __name__=='__main__':unittest.main()
