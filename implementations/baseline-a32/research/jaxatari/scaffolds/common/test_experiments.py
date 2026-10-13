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

from test_broker_diagnostics import load_module, FakeRuntime
from experiments import Experiments, ExperimentError

HERE = Path(__file__).resolve().parent


def observation(i, x):
    return {"episode_step": i, "objects": [{"category": "Player", "x": x,
        "y": 0, "width": 1, "height": 1, "hud": False, "orientation": None, "value": None}]}


class ToyRuntime:
    def __init__(self):
        self.total_native_frames = 0
        self.max_decisions = 100000
        self.fail_at = None

    def reset(self, seed):
        self.index, self.x, self.prev = 0, 0, 0
        self.rng = random.Random(seed)
        self._done = False
        return observation(self.index, self.x)

    def step(self, action):
        if self.fail_at == self.index:
            raise RuntimeError("private native path must not leak")
        self.index += 1
        if self.rng.random() >= .25:
            self.prev = action
        self.x += self.prev
        self.total_native_frames += 4
        self._done = self.index >= self.max_decisions
        return dict(observation=observation(self.index, self.x), reward=self.prev,
                    terminated=False, truncated=self._done,
                    termination_reason="decision_guard" if self._done else None,
                    native_frames=4, episode_native_frames=self.index*4)

    def capture(self):
        return self.index, self.x, self.prev, self.rng.getstate(), self._done, self.max_decisions

    def activate(self, state):
        self.index, self.x, self.prev, rng, self._done, self.max_decisions = state
        self.rng = random.Random()
        self.rng.setstate(rng)

    def reseed_sticky(self, seed):
        self.rng.seed(seed)


class Budget:
    def __init__(self, root):
        self.private = root
        self.runtime = ToyRuntime()
        self.deadline = time.time()+120
        self.frame_budget = 1_000_000
        self.charged_frames = self.completed_frames = 0

    def reserve(self, count, _):
        if time.time() >= self.deadline or self.charged_frames + count*4 > self.frame_budget:
            raise ValueError("budget")
        self.charged_frames += count*4
        return count*4

    def reconcile(self, reserved, before):
        used = self.runtime.total_native_frames-before
        self.completed_frames += used
        self.charged_frames -= reserved-used

    def status(self):
        return {"charged_native_frames": self.charged_frames, "completed_native_frames": self.completed_frames}


class RememberingPolicy:
    def __init__(self):
        self.reset()
    def reset(self):
        self.n = 0
        self.rng = random.Random(42)
    def act(self, obs):
        self.n += 1
        return self.rng.randrange(18)
    def explain(self):
        return {"n": self.n}


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.b = Budget(Path(self.temp.name))
        self.e = Experiments(self.b)
        self.addCleanup(self.e.close)
        client = load_module("client_lab_v3", HERE.parent/'template/lab.py')
        with patch.dict(sys.modules, lab=client):
            # dataclasses resolve their defining module through sys.modules.
            import importlib.util
            spec = importlib.util.spec_from_file_location("public_env_v3", HERE/'fixtures/v4_environment.py')
            self.client = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = self.client
            spec.loader.exec_module(self.client)
        self.client.exchange = self.exchange

    def exchange(self, req):
        # Real serialization boundary, not shared object references.
        req = json.loads(json.dumps(req))
        if req["op"] == "status":
            result = self.b.status()
        else:
            result = self.e.dispatch(req, "test")
        return json.loads(json.dumps({"ok": True, "result": result}))

    def env(self):
        env = self.client.Environment()
        self.addCleanup(env.close)
        return env

    def test_replay_keeps_sticky_previous_action_and_never_refunds_work(self):
        env = self.env();env.reset(3)
        list(env.actions([3, 4, 5]))
        cp = env.clone(label="stable")
        a = list(env.actions([8, 2, 17]*10))
        env.restore(cp)
        b = list(env.actions([8, 2, 17]*10))
        self.assertEqual(a, b)
        self.assertEqual(self.b.completed_frames, (3+30+30)*4)
        self.assertEqual(self.b.completed_frames, self.b.charged_frames)

    def test_checkpoints_survive_reset_close_other_sessions_and_restore_branches(self):
        a = self.env();a.reset(0);a.step(3);cp=a.clone()
        a.reset(1);a.close()
        b = self.env();b.restore(cp);self.assertEqual(b.observation['episode_step'],1)
        b.step(4);child=b.clone();b.restore(cp);b.step(7)
        b.restore(child);self.assertEqual(b.observation['episode_step'],2)
        self.assertEqual([r['action'] for r in b.history() if 'action' in r],[3,4])
        self.assertEqual(len(list(b.history(checkpoint=cp))),2)

    def test_two_sessions_do_not_corrupt_each_other(self):
        a,b=self.env(),self.env();a.reset(0);b.reset(1)
        a.step(1);b.step(3);a.step(2)
        self.assertEqual(a.observe()['episode_step'],2)
        self.assertEqual(b.observe()['episode_step'],1)

    def test_long_actions_full_late_history_and_fields(self):
        env=self.env();env.reset(0)
        rows=list(env.actions([1]*1100))
        self.assertEqual(len(rows),1100)
        tail=list(env.history(start=1000,stop=1101,fields=['action']))
        self.assertEqual(len(tail),101)
        self.assertEqual(tail[-1],{'index':1100,'action':1})
        self.assertEqual(self.b.completed_frames,4400)

    def test_full_20000_step_history_uses_one_range_query_per_page(self):
        env=self.env();env.reset(0)
        list(env.actions([1]*20000))
        queries=[]
        self.e.db.set_trace_callback(queries.append)
        rows=list(env.history(fields=["action"]))
        self.e.db.set_trace_callback(None)
        self.assertEqual(len(rows),20001)
        self.assertEqual(rows[-1], {"index":20000,"action":1})
        selects=[q for q in queries if q.startswith("SELECT")]
        self.assertEqual(len(selects),157)

    def test_single_steps_batch_commits_and_close_flushes_pending_rows(self):
        import sqlite3
        env=self.env();env.reset(0)
        queries=[];self.e.db.set_trace_callback(queries.append)
        for _ in range(600): env.step(1)
        self.assertEqual(sum(q == "COMMIT" for q in queries),2)
        env.close();self.e.close()
        with sqlite3.connect(self.b.private/"public-history.sqlite") as db:
            self.assertEqual(db.execute("SELECT count(*) FROM history").fetchone()[0],601)
            self.assertEqual(db.execute("SELECT depth FROM branches").fetchone()[0],600)

    def test_history_tokens_stable_and_many_clones_allocate_no_views(self):
        env=self.env();env.reset(0);env.step(1)
        old=env.history_id
        self.e.MAX_CHECKPOINTS=1
        for _ in range(17000):
            cp=env.clone();cp.release()
        self.assertEqual(len(self.e.branches),1)
        self.assertNotIn("max_history_views",self.e.limits())
        env.step(2)
        self.assertEqual(len(list(env.history(history=old))),2)
        self.assertEqual(len(list(env.history())),3)

    def test_deep_branch_ancestry_is_iterative_and_keeps_public_order(self):
        env=self.env();env.reset(0)
        for _ in range(1100):
            env.step(1);cp=env.clone();env.restore(cp);cp.release()
        rows=list(env.history(fields=["action"]))
        self.assertEqual([r["index"] for r in rows],list(range(1101)))
        self.assertEqual(len(self.e.checkpoints),0)

    def test_policy_instance_memory_rng_and_explanation(self):
        env=self.env();env.reset(0);p=RememberingPolicy()
        list(env.rollout(p,max_decisions=4,explain=True));cp=env.clone(policy=p)
        a=list(env.rollout(p,max_decisions=7,explain=True))
        env.restore(cp);p=cp.policy_copy()
        b=list(env.rollout(p,max_decisions=7,explain=True))
        self.assertEqual(a,b)
        self.assertEqual(a[-1]['annotation'],{'n':11})
        self.assertEqual(cp.policy_copy().n,4)

    def test_new_policy_observation_prefix_replay_and_until(self):
        env=self.env();env.reset(0);p=RememberingPolicy()
        rows=list(env.rollout(p,max_decisions=99,until=lambda t:t['next_observation']['episode_step']==5))
        cp=env.clone();self.assertEqual(len(rows),5)
        q=env.replay_memory(RememberingPolicy(),checkpoint=cp)
        self.assertEqual(q.n,5)
        self.assertEqual(self.b.completed_frames,20)

    def test_prediction_scoring_is_multihorizon_public_and_charged(self):
        env=self.env();env.reset(0);cp=env.clone(label="prediction-origin")
        def measure(initial, rows):
            return {"death": False, "phase": "early" if len(rows) < 3 else "late",
                    "player_x": rows[-1]["next_observation"]["objects"][0]["x"]}
        report=env.test_predictions(cp,[0,0,0,0],{
            1:{"reward":0,"death":{"probability":.2},"phase":"early"},
            4:{"player_x":{"value":0,"tolerance":1},"phase":"late","terminated":False},
        },measure=measure,label="toy dynamics")
        self.assertEqual([row["horizon"] for row in report["horizons"]],[1,4])
        self.assertAlmostEqual(report["horizons"][0]["scores"]["death"]["brier"],.04)
        self.assertTrue(report["horizons"][1]["scores"]["player_x"]["within_tolerance"])
        self.assertEqual(report["continuation"],"exact")
        self.assertEqual(self.b.completed_frames,16)
        with self.assertRaises(ValueError):env.test_predictions(cp,[0],{2:{"reward":0}})
        self.assertEqual(self.b.completed_frames,16)

    def test_guard_preserved_by_checkpoint_and_partial_chunk_reconciled(self):
        env=self.env();env.reset(0,max_decisions=3);cp=env.clone()
        self.assertEqual(len(list(env.actions([1]*30))),3)
        env.reset(1,max_decisions=99);env.restore(cp)
        self.assertEqual(len(list(env.actions([1]*30))),3)
        self.assertEqual(self.b.charged_frames,24)

    def test_checkpoint_capacity_refuses_without_evicting(self):
        env=self.env();env.reset(0);self.e.MAX_CHECKPOINTS=2
        a,b=env.clone(),env.clone()
        with self.assertRaises(ExperimentError):env.clone()
        env.restore(a);a.release();c=env.clone();env.restore(b);env.restore(c)
        self.assertEqual(self.b.charged_frames,0)

    def test_invalid_requests_do_not_advance_or_charge(self):
        env=self.env();env.reset(0)
        for req in [dict(method='reset',seed=8),dict(method='reset',seed=True),
                    dict(method='steps',actions=[True]),dict(method='steps',actions=[18]),
                    dict(method='steps',actions=[0],annotations=[float('nan')]),
                    dict(method='restore',checkpoint='not-real'),dict(method='history',history='../private')]:
            with self.subTest(req=req),self.assertRaises(ExperimentError):
                self.e.dispatch(dict(session=env.session,**req),'bad')
        self.assertEqual(self.b.charged_frames,0)
        self.assertEqual(env.observe()['episode_step'],0)

    def test_execution_failure_preserves_prefix_and_blocks_session(self):
        env=self.env();env.reset(0);self.b.runtime.fail_at=2
        with self.assertRaises(RuntimeError):list(env.actions([1]*5))
        self.assertEqual(self.b.charged_frames,20)
        self.assertEqual(self.b.completed_frames,8)
        self.assertEqual(len(list(env.history())),3)
        with self.assertRaises(ExperimentError):env.step(1)

    def test_budget_exhaustion_preserves_successful_chunks(self):
        env=self.env();env.reset(0);self.b.frame_budget=1100
        with self.assertRaises(ValueError):list(env.actions([1]*600))
        self.assertEqual(self.b.completed_frames,1024)
        self.assertEqual(env.observe()['episode_step'],256)

    def test_sticky_variants_are_explicit_reproducible_and_isolated(self):
        env=self.env();env.reset(0);cp=env.clone()
        env.restore(cp,sticky_seed=8);a=list(env.actions(list(range(18))*3))
        env.restore(cp,sticky_seed=8);b=list(env.actions(list(range(18))*3))
        env.restore(cp);c=list(env.actions(list(range(18))*3))
        self.assertEqual(a,b);self.assertNotEqual(a,c)
        self.assertEqual(len(list(env.history(checkpoint=cp))),1)

    def test_annotations_and_observations_cannot_mutate_recorded_history(self):
        env=self.env();obs=env.reset(0);obs['objects'].clear()
        note={'mode':'x'};row=env.step(1,annotation=note);note['mode']='y'
        row['observation']['objects'].clear()
        saved=list(env.history())[-1]
        self.assertEqual(saved['annotation'],{'mode':'x'})
        self.assertEqual(len(saved['observation']['objects']),1)

    def test_mailbox_routes_public_experiments_without_native_error_leaks(self):
        import types
        from test_broker_diagnostics import FakePolicyProcess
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
        self.assertFalse(bad['ok']);self.assertIn('invalid development seed',bad['error'])
        b.runtime.fail_at=0
        bad=wire(dict(base,method='steps',actions=[1]))
        self.assertFalse(bad['ok']);self.assertNotIn('private native path',bad['error'])
        self.assertEqual(b.charged_frames,4)

    def test_session_history_and_deadline_quotas(self):
        env=self.env();env.reset(0)
        self.assertEqual(self.e.MAX_HISTORY_BYTES,512*1024**2)
        self.e.MAX_SESSIONS=1
        with self.assertRaises(ExperimentError):self.e.open()
        self.e.MAX_HISTORY_BYTES=self.e.history_bytes
        with self.assertRaises(ExperimentError):env.step(1)
        self.b.deadline=0
        with self.assertRaises(ExperimentError):env.clone()
        self.assertEqual(self.b.charged_frames,0)


if __name__=='__main__':unittest.main()
