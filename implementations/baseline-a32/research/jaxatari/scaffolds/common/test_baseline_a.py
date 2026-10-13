"""Baseline boundary/export tests with synthetic environments: zero game frames."""
import ast
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

import test_broker_diagnostics as diagnostics
from test_broker_diagnostics import HERE, load_module
import test_evaluations as evaluation_tests


class BoundaryTests(unittest.TestCase):
    setUp = diagnostics.DiagnosticsTests.setUp

    def call(self, op='experiment', **kw):
        return self.broker.public_dispatch(dict(op=op, **kw), 'test')

    def test_removed_operations_rejected_before_work(self):
        for req in [dict(op='probe'), *[dict(op='experiment',method=m) for m in
                     ['clone','restore','release','test_predictions','replay_memory']]]:
            with self.subTest(req=req), self.assertRaisesRegex(ValueError,'operation unavailable'):
                self.broker.public_dispatch(req,'denied')
        self.assertEqual(self.broker.charged_frames,0)
        self.assertFalse(self.broker.experiments.checkpoints)

    def test_steps_and_evaluation_strip_handles_but_preserve_private_audit(self):
        sid=self.call(method='open')['session']
        reset=self.call(method='reset',session=sid,seed=0)
        rows=self.call(method='steps',session=sid,actions=[0,1])
        evaluation=self.call(op='evaluate',source='class Policy: pass',seeds=[0],max_decisions=3)
        self.assertEqual(self.broker.charged_frames,20)
        for value in [reset,rows,evaluation,self.call(method='limits')]:
            text=json.dumps(value)
            self.assertNotIn('checkpoint',text)
        before = self.broker.charged_frames
        page = self.call(method='history', history=rows['history'], start=1, count=1, fields=['reward'])
        self.assertEqual(len(page['rows']), 1)
        self.assertEqual(set(page['rows'][0]), {'index', 'reward'})
        self.assertEqual(self.broker.charged_frames, before)
        self.assertGreater(self.broker.experiments.history_bytes,0)
        self.assertEqual(rows['rows'][-1]['next_observation']['episode_step'],2)

    def test_protected_seeds_and_fold_order_remain_enforced(self):
        sid=self.call(method='open')['session']
        with self.assertRaises(ValueError):self.call(method='reset',session=sid,seed=8)
        with self.assertRaises(ValueError):self.call(op='evaluate',source='class Policy: pass',fold='validation-b',max_decisions=1)
        for fold in ['validation-a','validation-b']:
            r=self.call(op='evaluate',source='class Policy: pass',fold=fold,max_decisions=1)
            self.assertEqual(r['fold'],fold+'-1')
        self.assertEqual(self.broker.charged_frames,32)
        self.assertNotIn('model-validation',json.dumps(self.call(op='status')))

    def test_mailbox_rejects_direct_bypass(self):
        rid='f'*32
        (self.broker.mailbox/'requests'/f'{rid}.json').write_text(json.dumps(dict(op='experiment',method='restore',checkpoint='x')))
        self.broker.poll_once()
        r=json.loads((self.broker.mailbox/'responses'/f'{rid}.json').read_text())
        self.assertFalse(r['ok']);self.assertIn('operation unavailable',r['error'])
        self.assertEqual(self.broker.charged_frames,0)


class AsyncBoundaryTests(unittest.TestCase):
    setUp = evaluation_tests.EvaluationTests.setUp
    wait = evaluation_tests.EvaluationTests.wait

    def test_async_results_have_no_handles_and_retain_frame_counts(self):
        job=self.b.public_dispatch(dict(op='evaluation',method='submit',source='1',seeds=[0],max_decisions=3),'test')
        self.wait(job['job'])
        result=self.b.public_dispatch(dict(op='evaluation',method='result',job=job['job']),'get')
        handle = result['episodes'][0]['history']
        page = self.b.public_dispatch(dict(op='experiment', method='history', history=handle), 'read')
        self.assertEqual(len(page['rows']), 4)
        self.assertEqual(result['episodes'][0]['native_frames'],12)
        self.assertEqual(self.b.charged_frames,12)


class ExportTests(unittest.TestCase):
    def test_fresh_six_file_exports_have_no_method_hints_or_helpers(self):
        prep=load_module('baseline_prepare',HERE.parent/'prepare.py')
        with tempfile.TemporaryDirectory() as td:
            for game in prep.GAMES:
                config=prep.export(game,Path(td)/game,'baseline-'+game)
                capsule=Path(config['capsule_dir'])
                self.assertEqual({p.name for p in capsule.iterdir()},set(prep.PUBLIC_FILES))
                text='\n'.join(p.read_text() for p in capsule.iterdir() if p.name!='GAME.md').lower()
                for forbidden in ['counterexample','world model','memory.md','model.md','frontiers.md','stop.json','checkpoint','test_predictions','replay_memory','clone','restore','baseline-a']:
                    self.assertNotIn(forbidden,text)
                for p in capsule.glob('*.py'):ast.parse(p.read_text())
                self.assertFalse((capsule/'policy.py').exists())
                self.assertEqual(config['scaffold_version'],'jaxatari-baseline-A3.2')
                self.assertEqual(config['branch'],'jaxatari-baseline-A3.2')
                self.assertEqual(config['action_repeat'],4)
                self.assertEqual(config['sticky_probability'],0)
                self.assertEqual(config['startup_noop_frames'],0)
                self.assertEqual(config['baseline_parent_commit'],'99dd6735ae0281ce947333bb7b6aec61be223afe')
                self.assertTrue(Path(config['codex_executable']).is_file())
                self.assertIn('Sticky-action probability is zero.',(capsule/'TOOLS.md').read_text())
                if game in ['kangaroo','donkeykong']:
                    self.assertEqual(config['model'],'gpt-6.1-sol')
                    self.assertEqual(config['reasoning_effort'],'xhigh')
                self.assertEqual(config['native_frame_budget'],1000000)
                self.assertEqual(config['learning_seconds'],7200)


class ActionProtocolTests(unittest.TestCase):
    def test_supervisor_rejects_mismatched_action_protocol_before_launch(self):
        supervisor=load_module('baseline_a3_supervisor',HERE/'supervisor.py')
        config=json.loads((HERE.parent/'games/kangaroo/EXPERIMENT.json').read_text())
        supervisor.validate_action_protocol(config)
        for key,value in [('scaffold_version','jaxatari-baseline-A2'),('action_repeat',1),
                          ('sticky_probability',0.25),('startup_noop_frames',30)]:
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'runtime/config mismatch'):
                supervisor.validate_action_protocol(dict(config,**{key:value}))

    def test_training_and_final_runtime_execute_requested_actions(self):
        runtime=load_module('baseline_a3_runtime',HERE/'runtime.py')

        class Native:
            ACTION_SET=list(range(18))
            def reset(self,key):
                self.reset_key=key
                return None,runtime.jnp.full(8,-1,dtype=runtime.jnp.int32)
            def step(self,state,action):
                index=runtime.jnp.sum(state>=0)
                return None,state.at[index].set(action),action,runtime.jnp.bool_(False),{}

        sensor=types.SimpleNamespace(pack=lambda state:state.astype(runtime.jnp.float32),
                                     decode=lambda vector,step:{'actions':vector.tolist(),'episode_step':step})
        module=types.SimpleNamespace(JaxKangaroo=Native,JaxDonkeyKong=Native)
        with patch.object(runtime,'importlib',types.SimpleNamespace(import_module=lambda name:module)), \
             patch.object(runtime,'Projector',lambda game,env:sensor):
            for game in ['kangaroo','donkeykong']:
                for training in [True,False]:
                    for seed in [0,7]:
                        with self.subTest(game=game,training=training,seed=seed):
                            rt=runtime.Runtime(game,training=training)
                            rt.reset(seed)
                            game_key,sticky_key=runtime.jax.random.split(runtime.jax.random.PRNGKey(seed))
                            runtime.np.testing.assert_array_equal(rt._env.reset_key,game_key)
                            runtime.np.testing.assert_array_equal(rt._state.sticky_key,sticky_key)
                            self.assertEqual(int(rt._state.frame_number),0)
                            rt._state=rt._state._replace(previous_action=runtime.jnp.int32(17))
                            for action in [3,7]:
                                result=rt.step(action)
                                self.assertEqual(result['native_frames'],4)
                                self.assertEqual(result['reward'],action*4)
                                for _ in range(4):sticky_key,_=runtime.jax.random.split(sticky_key)
                                runtime.np.testing.assert_array_equal(rt._state.sticky_key,sticky_key)
                            runtime.np.testing.assert_array_equal(rt._state.native,[3]*4+[7]*4)
                            self.assertEqual(rt.total_native_frames,8)


if __name__=='__main__':unittest.main()
