"""v3 contract tests with a stochastic toy runtime; zero Atari frames."""
import copy
import json
from pathlib import Path
import random
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from test_support import load_module, FakePolicyProcess, ToyRuntime, RememberingPolicy, SessionFixture
from experiments import Experiments, ExperimentError
from instruments import test_predictions

HERE = Path(__file__).resolve().parent


class ContractTests(SessionFixture, unittest.TestCase):


    def test_exact_replay_never_refunds_work(self):
        env = self.env();env.reset(3)
        list(env.actions([3, 4, 5]))
        cp = env.clone(label="stable")
        a = list(env.actions([8, 2, 17]*10))
        env.restore(cp)
        b = list(env.actions([8, 2, 17]*10))
        self.assertEqual(a, b)
        self.assertEqual(self.b.completed_frames, (3+30+30)*4)
        self.assertEqual(self.b.completed_frames, self.b.charged_frames)


    def test_deep_branch_ancestry_is_iterative_and_keeps_public_order(self):
        env=self.env();env.reset(0)
        for _ in range(1100):
            env.step(1);cp=env.clone();env.restore(cp);cp.release()
        rows=list(env.history(fields=["action"]))
        self.assertEqual([r["index"] for r in rows],list(range(1101)))
        self.assertEqual(len(self.e.checkpoints),0)

    def test_policy_instance_memory_rng_and_explanation(self):
        env=self.env();env.reset(0);p=RememberingPolicy()
        list(env.rollout(p,max_steps=4,explain=True));cp=env.clone(policy=p)
        a=list(env.rollout(p,max_steps=7,explain=True))
        env.restore(cp);p=cp.policy_copy()
        b=list(env.rollout(p,max_steps=7,explain=True))
        self.assertEqual(a,b)
        self.assertEqual(a[-1]['annotation'],{'n':11})
        self.assertEqual(cp.policy_copy().n,4)


    def test_execution_failure_preserves_prefix_and_blocks_session(self):
        env=self.env();env.reset(0);self.b.runtime.fail_at=2
        with self.assertRaises(RuntimeError):list(env.actions([1]*5))
        self.assertEqual(self.b.charged_frames,20)
        self.assertEqual(self.b.completed_frames,8)
        self.assertEqual(len(list(env.history())),3)
        with self.assertRaises(ExperimentError):env.step(1)


    def test_annotations_and_observations_cannot_mutate_recorded_history(self):
        env=self.env();obs=env.reset(0);obs['objects'].clear()
        note={'mode':'x'};row=env.step(1,annotation=note);note['mode']='y'
        row['observation']['objects'].clear()
        saved=list(env.history())[-1]
        self.assertEqual(saved['annotation'],{'mode':'x'})
        self.assertEqual(len(saved['observation']['objects']),1)

    def test_mailbox_routes_public_experiments_without_native_error_leaks(self):
        import types
        from test_support import FakePolicyProcess
        runtime = types.ModuleType("runtime")
        class Adapted(ToyRuntime):
            def __init__(self, *args, **kwargs): super().__init__()
        runtime.Runtime, runtime.LOCAL = Adapted, Path('/unused')
        policy = types.ModuleType('policy_process');policy.PolicyProcess=FakePolicyProcess
        with patch.dict(sys.modules, runtime=runtime, policy_process=policy):
            module=load_module('v3_wire_broker',HERE/'broker.py')
        root=Path(self.temp.name).resolve()/'wire';(root/'private').mkdir(parents=True)
        b=module.Broker(root/'capsule',root/'private',time.time()+60,game='toy')
        self.addCleanup(b.experiments.close)
        import secrets
        def wire(req):
            rid=secrets.token_hex(16)
            (b.mailbox/'requests'/f'{rid}.json').write_text(json.dumps(req))
            self.assertTrue(b.poll_once())
            return json.loads((b.mailbox/'responses'/f'{rid}.json').read_text())
        sid=wire({'op':'experiment','method':'open'})['result']['session']
        base={'op':'experiment','session':sid}
        self.assertTrue(wire(dict(base,method='reset',seed=0))['ok'])
        bad=wire(dict(base,method='reset',seed=99))
        self.assertFalse(bad['ok']);self.assertIn('development pool',bad['error'])
        b.runtime.fail_at=0
        bad=wire(dict(base,method='steps',actions=[1]))
        self.assertFalse(bad['ok']);self.assertNotIn('private native path',bad['error'])
        self.assertEqual(b.charged_frames,4)


if __name__=='__main__':unittest.main()
