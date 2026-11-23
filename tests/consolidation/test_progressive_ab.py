"""Offline qualification suite for M1/M2: shared contract and progressive variants A and B."""
from hashlib import sha256
import json
from pathlib import Path
import shlex
import sys
import tempfile
import unittest
from unittest.mock import patch

from jaxatari_harness import assessments, capsules, preparation, storage
from jaxatari_harness.autonomous import AutonomousRun
from jaxatari_harness.backends import sandbox_tools
from jaxatari_harness.backends.apf_tools import APFPolicyToolSurface, native_policy_tool_definitions
from jaxatari_harness.backends.radix import context, unified_exec
from jaxatari_harness.backends.radix.transport import Exchange
from jaxatari_harness.backends.radix_backend import RadixBackend
from jaxatari_harness.capabilities.information import PolicyTestFeedback
from jaxatari_harness.configuration import compile_run
from jaxatari_harness.execution import execute
from jaxatari_harness.policies.policy_process import PolicyProcess
from jaxatari_harness.study_prompts import SPEC_VERSION, build_study_prompt_bundle
from jaxatari_harness.tool_offers import operations

from test_experiment_contract import Evaluator, Policy, Runtime
from test_radix_learner import CONTINUATION, Scripted, event, records, response


VALID_POLICY_V1 = (
    'class Policy:\n'
    '    def reset(self):\n'
    '        self.steps = 0\n'
    '    def act(self, observation):\n'
    '        self.steps += 1\n'
    '        return 1\n'
)

VALID_POLICY_V2 = (
    'class Policy:\n'
    '    def reset(self):\n'
    '        self.steps = 0\n'
    '    def act(self, observation):\n'
    '        self.steps += 1\n'
    '        return 2\n'
)

UNTESTED_WIP_POLICY = (
    'class Policy:\n'
    '    def act(self, observation):\n'
    '        return 3\n'
)

CRASHER_POLICY = (
    'class Policy:\n'
    '    def reset(self):\n'
    '        pass\n'
    '    def act(self, observation):\n'
    '        raise RuntimeError("boom during act")\n'
)


def study_config(profile, **overrides):
    cfg = {
        'task': {'game': 'seaquest'},
        'learner': {'backend': 'radix', 'model': 'gpt-6.1-sol', 'reasoning': 'xhigh', 'profile': profile},
        'tools': 'policy-tests',
        'feedback': 'trajectory',
        'starts': {'train': 2, 'validation_panels': 1, 'validation_size': 2},
        'tests': {'mode': 'sync', 'frames': 20},
        'objective': {'metric': 'episode_return'},
        'budget': {'frames': 500, 'seconds': 30},
    }
    cfg.update(overrides)
    return cfg


def fn_call(call_id, name, args):
    return {
        'type': 'function_call',
        'id': 'fc_' + call_id,
        'call_id': 'call_' + call_id,
        'name': name,
        'namespace': 'functions',
        'status': 'completed',
        'arguments': json.dumps(args),
    }


def done_message(text='done'):
    return {
        'type': 'message',
        'role': 'assistant',
        'status': 'completed',
        'content': [{'type': 'output_text', 'text': text}],
    }


class MultiStepRuntime(Runtime):
    """5-decision episode runtime for pagination, horizon truncation, and runtime failure tests."""

    def __init__(self, *args, max_decisions=None, startup=None, training=True, **kwargs):
        super().__init__(*args, max_decisions=max_decisions, startup=startup, training=training, **kwargs)
        self.noops = 2 if startup is None or startup['noop_native_frames'] else 0

    def fork(self):
        return MultiStepRuntime(max_decisions=self.max_decisions, training=self.training)

    def reset(self, seed):
        obs = super().reset(seed)
        obs['objects'] = [{
            'category': 'Player', 'x': 10, 'y': 20, 'width': 8, 'height': 8,
            'hud': False, 'orientation': None, 'value': None,
        }]
        return obs

    def step(self, action):
        self.index += 1
        self.total_native_frames += 4
        natural = self.index == 5
        horizon = not natural and self.max_decisions is not None and self.index == self.max_decisions
        obs = {
            'episode_step': self.index,
            'objects': [{
                'category': 'Player', 'x': 10 + self.index, 'y': 20, 'width': 8, 'height': 8,
                'hud': False, 'orientation': None, 'value': None,
            }],
        }
        return dict(
            observation=obs,
            reward=float(action * 10),
            native_frames=4,
            episode_native_frames=self.index * 4,
            terminated=natural,
            truncated=horizon,
            termination_reason='game_over' if natural else 'decision_guard' if horizon else None,
        )


class ExecPolicy:
    """Executes submitted Python in-process to test real syntax/interface/runtime failures."""

    def __init__(self, source, **kwargs):
        ns = {}
        exec(compile(source, '<synthetic>', 'exec'), ns)
        factory = ns.get('make_policy') or ns.get('Policy')
        if not callable(factory):
            raise TypeError('missing Policy or make_policy')
        self.instance = factory()
        if not callable(getattr(self.instance, 'act', None)):
            raise TypeError('missing act')

    def reset(self):
        if hasattr(self.instance, 'reset'):
            self.instance.reset()

    def act(self, observation):
        return self.instance.act(observation)

    def close(self):
        pass


class ProgressiveABQualification(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.protected = self.root / 'protected.secret'
        self.protected.write_text('do-not-read')
        self.identity = {
            'synthetic': True,
            'upstream_commit': compile_run(study_config('apf-a-native')).contract['upstream_commit'],
            'files': {'/fixture/upstream/runtime.py': 'c' * 64},
            'packages': {},
            'python_sha256': sha256(Path(sys.executable).read_bytes()).hexdigest(),
        }

    def _run(self, recipe, transport, label, *, runtime=None, policy_factory=ExecPolicy):
        backend = RadixBackend(sys.executable, [self.protected], transport=transport)
        run = AutonomousRun(
            self.root / label,
            backend,
            runtime=runtime or MultiStepRuntime(),
            policy_factory=policy_factory,
            identity_provider=lambda: self.identity,
        )
        result = execute(recipe, run)
        return run, result, records(run.private / 'radix-transcript.jsonl')

    def _tool_outputs(self, transcript):
        return [
            (r['tool'], json.loads(r['model_history_output']) if r['model_history_output'] and r['model_history_output'].startswith('{') else r['model_history_output'])
            for r in transcript
            if r['kind'] == 'tool_result'
        ]

    # 1, 2, 5, 12: Contract, identical schemas, identical broker ops, neutral prompts, legacy preserved
    def test_contract_schemas_broker_permissions_and_legacy_compatibility(self):
        recipe_a = compile_run(study_config('apf-a-native'))
        recipe_b = compile_run(study_config('apf-b-shell'))

        # Contract invariants
        for recipe, expected_transport, expected_tools in (
            (recipe_a, 'native', 'apf-a-native-v1'),
            (recipe_b, 'native+shell', 'apf-b-shell-v1'),
        ):
            c = recipe.contract
            self.assertEqual(c['policy_format'], 'single-file')
            self.assertEqual(c['selection'], 'submitted-or-last-tested')
            self.assertEqual(c['information_projection'], 'study-v1')
            self.assertEqual(c['prompt_spec_version'], SPEC_VERSION)
            self.assertEqual(c['transport'], expected_transport)
            self.assertEqual(c['learner_tools'], expected_tools)

        # Identical broker permission tables for A and B
        self.assertEqual(operations(recipe_a.contract), operations(recipe_b.contract))
        self.assertEqual(operations(recipe_a.contract), {
            'status': (None,), 'finish': (None,), 'evaluate': (None,), 'experiment': ('history',),
        })

        # Canonical task spec M and neutral system prompt are byte-identical across A and B
        bundle_a = build_study_prompt_bundle(recipe_a)
        bundle_b = build_study_prompt_bundle(recipe_b)
        self.assertEqual(bundle_a['system_instructions'], bundle_b['system_instructions'])
        self.assertEqual(bundle_a['task_spec'], bundle_b['task_spec'])
        self.assertEqual(bundle_a['task_spec_sha256'], bundle_b['task_spec_sha256'])
        self.assertNotIn('git ', bundle_a['system_instructions'].lower())
        self.assertNotIn('collaboration_mode', bundle_a['system_instructions'].lower())
        self.assertNotIn('approval_policy', bundle_a['system_instructions'].lower())
        self.assertNotEqual(bundle_a['tool_appendix'], bundle_b['tool_appendix'])

        # Reject invalid policy_format or free tools on A/B
        with self.assertRaises(ValueError):
            compile_run(study_config('apf-a-native', policy_format='python-bundle'))
        with self.assertRaises(ValueError):
            compile_run(study_config('apf-b-shell', tools='free'))

        # Smoke-test configs compile cleanly and differ ONLY in learner_profile/learner_tools/transport
        repo_root = Path(__file__).resolve().parents[2]
        smoke_a = compile_run(json.loads((repo_root / 'configs/runs/seaquest-progressive-a-smoke.json').read_text()))
        smoke_b = compile_run(json.loads((repo_root / 'configs/runs/seaquest-progressive-b-smoke.json').read_text()))
        diff_keys = {k for k in set(smoke_a.contract) | set(smoke_b.contract)
                     if smoke_a.contract.get(k) != smoke_b.contract.get(k)}
        self.assertEqual(diff_keys, {'learner_profile', 'learner_tools', 'transport'})
        self.assertEqual(native_policy_tool_definitions(smoke_a.contract)[3]['parameters']['required'],
                         ['fold', 'decisions'])
        self.assertEqual(native_policy_tool_definitions(recipe_a.contract)[3]['parameters']['required'],
                         ['fold'])
        from jaxatari_harness.configuration import validate_evaluation
        smoke_eval = validate_evaluation(json.loads((repo_root / 'configs/evaluations/smoke-5.json').read_text()))
        self.assertEqual(smoke_eval, {'metric': 'episode_return', 'cap_frames': 108000, 'starts': {'fresh': 5}})

        # Study capsules omit legacy AGENTS.md/RUN.md/TOOLS.md while keeping public data and Python clients
        cap_a = capsules.render(smoke_a)
        cap_b = capsules.render(smoke_b)
        self.assertEqual(cap_a, cap_b)
        self.assertEqual(set(cap_a), {
            'CONDITIONS.md', 'GAME.md', 'SCHEMA.md',
            'finish.py', 'lab.py', 'policy_bundle.py', 'reports.py', 'run_conditions.py',
        })
        for omitted in ('AGENTS.md', 'RUN.md', 'TOOLS.md'):
            self.assertNotIn(omitted, cap_a)

        # Legacy Codex / Radix / policy-tests configs remain unchanged
        legacy_codex = compile_run({
            'task': {'game': 'seaquest'},
            'learner': {'backend': 'radix', 'model': 'gpt-6.1-sol', 'reasoning': 'xhigh', 'profile': 'codex-0.160-direct'},
            'tools': 'policy-tests', 'feedback': 'trajectory',
            'objective': {'metric': 'episode_return'},
        })
        self.assertEqual(legacy_codex.contract['policy_format'], 'python-bundle')
        self.assertEqual(legacy_codex.contract['selection'], 'learner-submitted')
        self.assertNotIn('information_projection', legacy_codex.contract)
        self.assertNotIn('prompt_spec_version', legacy_codex.contract)
        legacy_cap = capsules.render(legacy_codex)
        for kept in ('AGENTS.md', 'RUN.md', 'TOOLS.md'):
            self.assertIn(kept, legacy_cap)
        # Legacy PolicyTestFeedback keeps old status masking, and legacy selection skips tested-candidates.json
        legacy_fb = PolicyTestFeedback('trajectory')
        class _DummyBroker:
            deadline = 1e18
        masked_status = legacy_fb.project(_DummyBroker(), {'op': 'status'}, {'ok': True, 'result': {'charged_native_frames': 4}}, 'r1')
        self.assertEqual(set(masked_status['result']), {'seconds_remaining'})
        from broker_fixture import open_broker
        legacy_dir = self.root / 'legacy-no-candidate-log'
        legacy_dir.mkdir()
        legacy_broker = open_broker(
            legacy_codex, legacy_dir / 'capsule', legacy_dir / 'private', 1e18,
            runtime=MultiStepRuntime(), policy_factory=ExecPolicy,
        )
        try:
            res = legacy_broker.dispatch_direct({
                'op': 'evaluate', 'source': VALID_POLICY_V1, 'fold': 'train', 'seeds': [0], 'max_decisions': 3,
            })
            self.assertTrue(res['ok'])
            self.assertFalse((legacy_dir / 'private/tested-candidates.json').exists())
            self.assertEqual(legacy_broker.tested_candidates, [])
            self.assertIsNone(legacy_broker.last_tested_candidate)
        finally:
            legacy_broker.close()

    # 1: Real isolated PolicyProcess accepts single-file contract
    @unittest.skipUnless(sys.platform == 'darwin', 'PolicyProcess macOS Seatbelt check')
    def test_real_policy_process_accepts_single_file_contract(self):
        with PolicyProcess(VALID_POLICY_V1, python=sys.executable, policy_contract='single-file') as worker:
            worker.reset()
            action = worker.act({'episode_step': 0, 'objects': []})
            self.assertEqual(action, 1)

    # 2, 3, 4, 6, 7, 9, 13: Full Variant A end-to-end (editing, invalid patches, symlink escape,
    # multi-page complete trajectory retrieval, train vs validation projection, frame accounting,
    # no learner subprocesses)
    def test_variant_a_native_tools_editing_pagination_accounting_and_no_subprocesses(self):
        recipe_a = compile_run(study_config('apf-a-native'))
        transport = Scripted(
            response(CONTINUATION, fn_call('r0', 'read_policy', {})),
            response(fn_call('w1', 'write_policy', {'content': VALID_POLICY_V1})),
            # Invalid patch: missing old_text -> atomic no-op
            response(fn_call('e_miss', 'edit_policy', {'edits': [{'old_text': 'NONEXISTENT', 'new_text': 'X'}]})),
            # Invalid patch: ambiguous old_text -> atomic no-op
            response(fn_call('e_ambig', 'edit_policy', {'edits': [{'old_text': 'self', 'new_text': 'other'}]})),
            # Valid structured edit
            response(fn_call('e_ok', 'edit_policy', {'edits': [{'old_text': 'return 1', 'new_text': 'return 2'}]})),
            response(fn_call('r1', 'read_policy', {'start_line': 4, 'end_line': 6})),
            # Train test (2 starts, 5 decisions each = 2*(2 startup + 20 policy) = 44 frames)
            response(fn_call('t_train', 'test_policy', {'fold': 'train', 'seeds': [0, 1], 'decisions': 5})),
            # Validation test (hidden seeds!)
            response(fn_call('t_val', 'test_policy', {'fold': 'validation', 'decisions': 5})),
            # Unauthorized history handle rejected
            response(fn_call('h_bad', 'read_history', {'history': 'deadbeef' * 4 + ':0', 'start': 0, 'count': 2})),
            # Status check
            response(fn_call('st', 'get_status', {})),
            # Submit
            response(fn_call('sub', 'submit_policy', {})),
        )

        # Verify Variant A NEVER invokes CapsuleCommand (no learner subprocesses)
        with patch.object(sandbox_tools, 'CapsuleCommand', side_effect=AssertionError('Variant A must not spawn subprocesses')):
            run, result, transcript = self._run(recipe_a, transport, 'variant-a')

        self.assertEqual(result['status'], 'completed')
        self.assertEqual(result['learner_status'], 'submitted')
        self.assertEqual(result['completion']['selection_source'], 'explicit_submission')
        self.assertEqual(result['completion']['tested_candidate_count'], 2)

        # Inspect wire tool definitions sent to model
        wire_tools = transport.requests[0]['input'][0]['tools'][0]['tools']
        tool_names = [t['name'] for t in wire_tools]
        self.assertEqual(tool_names, [
            'read_policy', 'write_policy', 'edit_policy', 'test_policy',
            'read_history', 'get_status', 'submit_policy',
        ])
        self.assertFalse((run.capsule / '.python-bin').exists())
        self.assertFalse((run.private / 'radix-learner.sb').exists())
        launch = json.loads((run.private / 'learner-launch.json').read_text())
        self.assertFalse(launch['shell_enabled'])
        self.assertEqual(launch['tool_names'], tool_names)

        all_outs = self._tool_outputs(transcript)
        self.assertEqual(all_outs[0][1]['exists'], False)
        self.assertTrue(all_outs[1][1]['ok'])
        self.assertFalse(all_outs[2][1]['ok'])
        self.assertIn('not found', all_outs[2][1]['error'])
        self.assertFalse(all_outs[3][1]['ok'])
        self.assertIn('matched', all_outs[3][1]['error'])
        self.assertTrue(all_outs[4][1]['ok'])
        self.assertEqual(all_outs[4][1]['edits_applied'], 1)
        self.assertIn('return 2', all_outs[5][1]['content'])

        # Train test exposes seed IDs, history handles, and budget
        train_res = all_outs[6][1]
        self.assertTrue(train_res['ok'])
        self.assertEqual(train_res['fold'], 'train')
        self.assertEqual([e['seed'] for e in train_res['episodes']], [0, 1])
        self.assertEqual(train_res['scoring']['primary_mean'], 100.0)
        self.assertIn('budget', train_res)
        self.assertEqual(train_res['budget']['charged_native_frames'], 44)
        hist_handle = train_res['episodes'][0]['history']

        # Validation test hides raw seed numbers!
        val_res = all_outs[7][1]
        self.assertTrue(val_res['ok'])
        self.assertEqual(val_res['fold'], 'validation-1')
        for ep in val_res['episodes']:
            self.assertNotIn('seed', ep)
            self.assertIn('episode', ep)
            self.assertIn('history', ep)

        # Forged history handle rejected
        self.assertFalse(all_outs[8][1]['ok'])

        # Status includes full public budget & fold snapshot (study-v1 parity)
        status_res = all_outs[9][1]
        self.assertTrue(status_res['ok'])
        self.assertEqual(status_res['charged_native_frames'], 88)
        self.assertEqual(status_res['development_folds']['validation']['folds_consumed'], 1)

        # Frozen single-file manifest verified
        manifest = json.loads((run.private / 'frozen/policy-manifest.json').read_text())
        self.assertEqual(manifest['format'], 'single-file')
        self.assertEqual(manifest['packed_sha256'], sha256(VALID_POLICY_V2.encode()).hexdigest())

    # 6: Complete multi-page trajectory retrieval via read_history
    def test_variant_a_complete_multipage_history_retrieval(self):
        recipe_a = compile_run(study_config('apf-a-native'))
        # First run a test, then page through all 6 rows (index 0..5) using count=2 across 3 pages.
        # Use a dynamic transport so we can pass the exact history handle returned by test_policy.
        class DynamicHistoryTransport:
            def __init__(self):
                self.step = 0
                self.handle = None
                self.pages = []
                self.requests = []

            def prepare(self):
                pass

            def close(self):
                pass

            def start(self, body, **kwargs):
                req = json.loads(body)
                self.requests.append(req)
                # Extract last function_call_output if any
                last_out = None
                for item in reversed(req['input']):
                    if item.get('type') == 'function_call_output':
                        last_out = json.loads(item['output'])
                        break
                self.step += 1
                if self.step == 1:
                    reply = response(CONTINUATION, fn_call('w', 'write_policy', {'content': VALID_POLICY_V1}))
                elif self.step == 2:
                    reply = response(fn_call('t', 'test_policy', {'fold': 'train', 'seeds': [0], 'decisions': 5}))
                elif self.step == 3:
                    self.handle = last_out['episodes'][0]['history']
                    reply = response(fn_call('h1', 'read_history', {'history': self.handle, 'start': 0, 'count': 2}))
                elif self.step == 4:
                    self.pages.append(last_out)
                    reply = response(fn_call('h2', 'read_history', {'history': self.handle, 'start': last_out['next_start'], 'count': 2}))
                elif self.step == 5:
                    self.pages.append(last_out)
                    reply = response(fn_call('h3', 'read_history', {'history': self.handle, 'start': last_out['next_start'], 'count': 2}))
                elif self.step == 6:
                    self.pages.append(last_out)
                    reply = response(fn_call('sub', 'submit_policy', {}))
                else:
                    reply = response(done_message())
                from test_radix_learner import Pending
                from dataclasses import replace
                p = Pending(replace(reply, sent=body))
                return p

        transport = DynamicHistoryTransport()
        run, result, _ = self._run(recipe_a, transport, 'multipage-history')
        self.assertEqual(result['learner_status'], 'submitted')
        self.assertEqual(len(transport.pages), 3)
        all_rows = [row for page in transport.pages for row in page['rows']]
        self.assertEqual([r['index'] for r in all_rows], [0, 1, 2, 3, 4, 5])
        self.assertEqual(transport.pages[0]['next_start'], 2)
        self.assertEqual(transport.pages[1]['next_start'], 4)
        self.assertIsNone(transport.pages[2]['next_start'])
        self.assertEqual(transport.pages[2]['total'], 6)
        self.assertIn('initial_observation', all_rows[0])
        self.assertEqual(all_rows[5]['terminated'], True)
        self.assertEqual(all_rows[5]['reward'], 10.0)
        self.assertEqual(all_rows[5]['next_observation']['objects'][0]['x'], 15)

    # 4 & 13: Path confinement, symlink escape, and oversized source rejected
    def test_policy_editing_confinement_symlink_and_size_limits(self):
        recipe_a = compile_run(study_config('apf-a-native'))
        oversized = '# ' + ('x' * 200_005) + '\n'
        transport = Scripted(
            response(CONTINUATION, fn_call('big', 'write_policy', {'content': oversized})),
            response(fn_call('empty', 'write_policy', {'content': '   \n'})),
            response(fn_call('extra', 'read_policy', {'path': '/etc/passwd'})),
            response(done_message()),
        )
        run, result, transcript = self._run(recipe_a, transport, 'confinement')
        outs = self._tool_outputs(transcript)
        self.assertFalse(outs[0][1]['ok'])
        self.assertIn('200000', outs[0][1]['error'])
        self.assertFalse(outs[1][1]['ok'])
        self.assertFalse(outs[2][1]['ok'])
        self.assertIn('unexpected argument', outs[2][1]['error'])

        # Direct symlink attack and broker ValueError propagation on APFPolicyToolSurface
        cap = self.root / 'symlink-cap'
        cap.mkdir()
        (cap / 'policy.py').symlink_to(self.protected)
        surface = APFPolicyToolSurface(cap, broker=None, contract=recipe_a.contract)
        for name, args in (
            ('read_policy', '{}'),
            ('write_policy', json.dumps({'content': VALID_POLICY_V1})),
            ('edit_policy', json.dumps({'edits': [{'old_text': 'a', 'new_text': 'b'}]})),
            ('test_policy', json.dumps({'fold': 'train', 'seeds': [0]})),
        ):
            delivered, _, _, _ = surface.dispatch(name, args, 'c1', None)
            parsed = json.loads(delivered)
            self.assertFalse(parsed['ok'], name)
            self.assertIn('symlink', parsed['error'])

        class _BoomBroker:
            def dispatch_direct(self, request):
                raise ValueError('post-finish coordinator error')

        cap_ok = self.root / 'boom-cap'
        cap_ok.mkdir()
        boom_surface = APFPolicyToolSurface(cap_ok, broker=_BoomBroker(), contract=recipe_a.contract)
        with self.assertRaisesRegex(ValueError, 'post-finish coordinator error'):
            boom_surface.dispatch('submit_policy', '{}', 'c2', None)

    # 9: Variant A rejects any model attempt to invoke exec_command
    def test_variant_a_rejects_shell_tool_call(self):
        recipe_a = compile_run(study_config('apf-a-native'))
        transport = Scripted(
            response(CONTINUATION, fn_call('sh', 'exec_command', {'cmd': 'echo pwned'})),
        )
        run, result, _ = self._run(recipe_a, transport, 'a-rejects-shell')
        self.assertEqual(result['status'], 'completed_with_limitations')
        self.assertEqual(result['completion']['learner_stop_reason'], 'invalid_response')

    # 7 & 8: Frame charging on failed/incomplete tests + selection/fallback rules
    def test_selection_fallback_never_promotes_untested_wip_and_handles_failed_tests(self):
        # Case 1: Normal end without explicit submission -> falls back to last tested candidate,
        # NOT the untested WIP file sitting in capsule/policy.py!
        recipe_a = compile_run(study_config('apf-a-native', tests={'mode': 'sync', 'frames': 12}))
        transport = Scripted(
            response(CONTINUATION, fn_call('w1', 'write_policy', {'content': VALID_POLICY_V1})),
            response(fn_call('t1', 'test_policy', {'fold': 'train', 'seeds': [0], 'decisions': 3})),  # truncated at 3 dec -> 2+12=14 frames
            # Write a broken syntax policy and try to test -> 0 frames charged!
            response(fn_call('w_bad', 'write_policy', {'content': 'def broken(:'})),
            response(fn_call('t_bad', 'test_policy', {'fold': 'train', 'seeds': [0], 'decisions': 3})),
            # Write a runtime crasher policy and test -> charges reserved frames (2 + 12 = 14 frames)!
            response(fn_call('w_crash', 'write_policy', {'content': CRASHER_POLICY})),
            response(fn_call('t_crash', 'test_policy', {'fold': 'train', 'seeds': [0], 'decisions': 3})),
            # Re-write VALID_POLICY_V2 and test it -> becomes last_tested_candidate
            response(fn_call('w2', 'write_policy', {'content': VALID_POLICY_V2})),
            response(fn_call('t2', 'test_policy', {'fold': 'train', 'seeds': [0], 'decisions': 3})),
            # Overwrite policy.py with an UNTESTED parseable WIP file, then stop without submit_policy
            response(fn_call('w_wip', 'write_policy', {'content': UNTESTED_WIP_POLICY})),
            response(done_message('stopping without submit')),
        )
        run, result, transcript = self._run(recipe_a, transport, 'fallback-last-tested')
        self.assertEqual(result['status'], 'completed')
        self.assertEqual(result['learner_status'], 'succeeded')
        self.assertEqual(result['completion']['selection_source'], 'last_tested_candidate')
        # Frozen policy MUST be VALID_POLICY_V2 (last tested), NOT UNTESTED_WIP_POLICY!
        self.assertEqual(result['policy_sha256'], sha256(VALID_POLICY_V2.encode()).hexdigest())
        self.assertEqual((run.capsule / 'policy.py').read_text(), UNTESTED_WIP_POLICY)
        self.assertEqual((run.private / 'frozen/policy.py').read_text(), VALID_POLICY_V2)

        outs = self._tool_outputs(transcript)
        # Syntax-broken test rejected with 0 frames
        self.assertFalse(outs[3][1]['ok'])
        # Crasher test charged frames despite runtime error!
        self.assertEqual(outs[5][1]['episodes'][0]['status'], 'failed')
        self.assertGreater(outs[5][1]['budget']['charged_native_frames'], outs[1][1]['budget']['charged_native_frames'])
        # Tested candidates archive records all 3 admitted submissions, but only the 2 with valid_n >= 1 are eligible
        cand_log = json.loads((run.private / 'tested-candidates.json').read_text())
        self.assertEqual(cand_log['fallback_rule'], 'valid_n>=1')
        self.assertEqual(len(cand_log['candidates']), 3)
        self.assertEqual([c['fallback_eligible'] for c in cand_log['candidates']], [True, False, True])
        self.assertEqual(cand_log['candidates'][1]['state'], 'failed')
        self.assertEqual(cand_log['candidates'][1]['valid_n'], 0)
        self.assertEqual(result['completion']['tested_candidate_count'], 2)
        self.assertEqual(cand_log['last_tested_candidate'], sha256(VALID_POLICY_V2.encode()).hexdigest())

        # Case 1b: Crasher-last, 0-frame budget-exhausted test, and cancelled 0-episode test
        # all preserve the previous eligible fallback candidate (and crasher-only yields no_evaluable_policy).
        t_crash_only = Scripted(
            response(CONTINUATION, fn_call('wc', 'write_policy', {'content': CRASHER_POLICY})),
            response(fn_call('tc', 'test_policy', {'fold': 'train', 'seeds': [0], 'decisions': 3})),
            response(done_message('stopped after crasher only')),
        )
        _, res_co, _ = self._run(recipe_a, t_crash_only, 'crasher-only-no-fallback')
        self.assertEqual(res_co['status'], 'completed_with_limitations')
        self.assertEqual(res_co['policy_status'], 'no_evaluable_policy')

        t_crash_last = Scripted(
            response(CONTINUATION, fn_call('w1', 'write_policy', {'content': VALID_POLICY_V1})),
            response(fn_call('t1', 'test_policy', {'fold': 'train', 'seeds': [0], 'decisions': 3})),
            response(fn_call('wc', 'write_policy', {'content': CRASHER_POLICY})),
            response(fn_call('tc', 'test_policy', {'fold': 'train', 'seeds': [0], 'decisions': 3})),
            response(done_message('stopped after crasher last')),
        )
        _, res_cl, _ = self._run(recipe_a, t_crash_last, 'crasher-last-preserves-v1')
        self.assertEqual(res_cl['policy_sha256'], sha256(VALID_POLICY_V1.encode()).hexdigest())
        self.assertEqual(res_cl['completion']['tested_candidate_count'], 1)

        # Budget-exhausted 0-frame test preserves prior eligible candidate V1
        recipe_exhaust = compile_run(study_config('apf-a-native', tests={'mode': 'sync', 'frames': 12},
                                                  budget={'frames': 14, 'seconds': 30}))
        t_zero_frame = Scripted(
            response(CONTINUATION, fn_call('w1', 'write_policy', {'content': VALID_POLICY_V1})),
            response(fn_call('t1', 'test_policy', {'fold': 'train', 'seeds': [0], 'decisions': 3})),  # 2+12=14 frames
            response(fn_call('w2', 'write_policy', {'content': VALID_POLICY_V2})),
            response(fn_call('t2', 'test_policy', {'fold': 'train', 'seeds': [0], 'decisions': 3})),  # 0 frames left -> valid_n=0
            response(done_message('stopped after budget exhaustion')),
        )
        run_zf, res_zf, _ = self._run(recipe_exhaust, t_zero_frame, 'zero-frame-preserves-v1')
        self.assertEqual(res_zf['policy_sha256'], sha256(VALID_POLICY_V1.encode()).hexdigest())
        zf_log = json.loads((run_zf.private / 'tested-candidates.json').read_text())
        self.assertEqual([(c['valid_n'], c['fallback_eligible']) for c in zf_log['candidates']], [(1, True), (0, False)])

        # Partial completion (valid_n=1 of 2 before budget runs out) DOES advance fallback to V2
        recipe_partial = compile_run(study_config('apf-a-native', tests={'mode': 'sync', 'frames': 12},
                                                  budget={'frames': 28, 'seconds': 30}))
        t_partial = Scripted(
            response(CONTINUATION, fn_call('w1', 'write_policy', {'content': VALID_POLICY_V1})),
            response(fn_call('t1', 'test_policy', {'fold': 'train', 'seeds': [0], 'decisions': 3})),  # 14 frames
            response(fn_call('w2', 'write_policy', {'content': VALID_POLICY_V2})),
            response(fn_call('t2', 'test_policy', {'fold': 'train', 'seeds': [0, 1], 'decisions': 3})),  # seed 0 completes (28/28), seed 1 fails
            response(done_message('stopped after partial panel')),
        )
        run_part, res_part, _ = self._run(recipe_partial, t_partial, 'partial-panel-qualifies')
        self.assertEqual(res_part['policy_sha256'], sha256(VALID_POLICY_V2.encode()).hexdigest())
        part_log = json.loads((run_part.private / 'tested-candidates.json').read_text())
        self.assertEqual(part_log['candidates'][1]['state'], 'failed')
        self.assertEqual(part_log['candidates'][1]['valid_n'], 1)
        self.assertEqual(part_log['candidates'][1]['planned_denominator'], 2)
        self.assertTrue(part_log['candidates'][1]['fallback_eligible'])

        # Cancelled 0-episode test (deadline hit before act completes) preserves prior eligible candidate V1
        class _DeadlineOnSecondPolicy(ExecPolicy):
            calls = 0

            def __init__(self, source, **kwargs):
                super().__init__(source, **kwargs)
                self.source = source

            def act(self, observation):
                if self.source == VALID_POLICY_V2:
                    run_cancel.broker.deadline = 0
                return super().act(observation)

        t_cancel = Scripted(
            response(CONTINUATION, fn_call('w1', 'write_policy', {'content': VALID_POLICY_V1})),
            response(fn_call('t1', 'test_policy', {'fold': 'train', 'seeds': [0], 'decisions': 3})),
            response(fn_call('w2', 'write_policy', {'content': VALID_POLICY_V2})),
            response(fn_call('t2', 'test_policy', {'fold': 'train', 'seeds': [0], 'decisions': 3})),
        )
        run_cancel = AutonomousRun(
            self.root / 'cancelled-preserves-v1',
            RadixBackend(sys.executable, [self.protected], transport=t_cancel),
            runtime=MultiStepRuntime(),
            policy_factory=_DeadlineOnSecondPolicy,
            identity_provider=lambda: self.identity,
        )
        res_cancel = execute(recipe_a, run_cancel)
        self.assertEqual(res_cancel['learner_status'], 'deadline_interrupted')
        self.assertEqual(res_cancel['policy_sha256'], sha256(VALID_POLICY_V1.encode()).hexdigest())
        cancel_log = json.loads((run_cancel.private / 'tested-candidates.json').read_text())
        self.assertEqual(cancel_log['candidates'][1]['state'], 'cancelled')
        self.assertEqual(cancel_log['candidates'][1]['valid_n'], 0)
        self.assertFalse(cancel_log['candidates'][1]['fallback_eligible'])

        # Case 2: No policy ever tested, only an untested WIP file -> no_evaluable_policy!
        transport_untested = Scripted(
            response(CONTINUATION, fn_call('w_wip', 'write_policy', {'content': UNTESTED_WIP_POLICY})),
            response(done_message('stopped without testing')),
        )
        run2, result2, _ = self._run(recipe_a, transport_untested, 'no-tested-fallback')
        self.assertEqual(result2['status'], 'completed_with_limitations')
        self.assertEqual(result2['policy_status'], 'no_evaluable_policy')
        self.assertEqual(result2['completion']['selection_source'], 'none')

        # Case 3: Explicit submission of an earlier restored candidate is authoritative!
        transport_restore = Scripted(
            response(CONTINUATION, fn_call('w1', 'write_policy', {'content': VALID_POLICY_V1})),
            response(fn_call('t1', 'test_policy', {'fold': 'train', 'seeds': [0], 'decisions': 3})),
            response(fn_call('w2', 'write_policy', {'content': VALID_POLICY_V2})),
            response(fn_call('t2', 'test_policy', {'fold': 'train', 'seeds': [0], 'decisions': 3})),
            response(fn_call('restore', 'write_policy', {'content': VALID_POLICY_V1})),
            response(fn_call('sub', 'submit_policy', {})),
        )
        run3, result3, _ = self._run(recipe_a, transport_restore, 'explicit-restore')
        self.assertEqual(result3['learner_status'], 'submitted')
        self.assertEqual(result3['completion']['selection_source'], 'explicit_submission')
        self.assertEqual(result3['policy_sha256'], sha256(VALID_POLICY_V1.encode()).hexdigest())

        # Case 4: Technical provider failure preserves learner_failed and diagnostic_only=True
        transport_fail = Scripted(
            response(CONTINUATION, fn_call('w1', 'write_policy', {'content': VALID_POLICY_V1})),
            response(fn_call('t1', 'test_policy', {'fold': 'train', 'seeds': [0], 'decisions': 3})),
            Exchange('account_usage_limit', http_status=429, error_code='subscription_sharing_usage_limit_exceeded'),
        )
        run4, result4, _ = self._run(recipe_a, transport_fail, 'technical-fail')
        self.assertEqual(result4['status'], 'completed_with_limitations')
        self.assertEqual(result4['learner_status'], 'failed')
        self.assertEqual(result4['completion']['completion_reason'], 'learner_failed')
        self.assertEqual(result4['completion']['learner_stop_reason'], 'account_usage_limit')
        # Diagnostic frozen policy exists, and assessments.official_score excludes it
        self.assertTrue((run4.private / 'frozen/policy.py').is_file())
        self.assertIsNone(assessments.official_score({'learner_outcome': 'failed', 'held_out': True,
                                                      'scoring': {'primary_mean': 999.0}}))

    # 2, 5, 10, 11, 13, 14: Variant B (same 7 native tools + non-login shell; no interactive ops;
    # identical native schemas to A; independent evaluation)
    @unittest.skipUnless(sys.platform == 'darwin', 'Variant B Seatbelt shell requires macOS')
    def test_variant_b_shell_nonlogin_no_interactive_ops_and_schema_parity_with_a(self):
        recipe_a = compile_run(study_config('apf-a-native'))
        recipe_b = compile_run(study_config('apf-b-shell'))

        # Quick A run to capture exact wire tool definitions
        t_a = Scripted(response(CONTINUATION, done_message()))
        self._run(recipe_a, t_a, 'parity-a')
        tools_a = t_a.requests[0]['input'][0]['tools'][0]['tools']

        # Verify B's shell can analyze authorized trajectories via reports.history_page (same Broker)
        # while interactive session ops remain denied.
        shell_check = shlex.join([
            'python3', '-c',
            'import json, lab, reports\n'
            'res = lab.test(train=[1], decisions=5)\n'
            'handle = res["episodes"][0]["history"]\n'
            'page = reports.history_page(handle, start=0, limit=10)\n'
            'assert page["complete"] and len(page["rows"]) == 6\n'
            'try:\n'
            '    lab.request("open", op="experiment")\n'
            '    raise AssertionError("interactive session must be denied in B")\n'
            'except ValueError as e:\n'
            '    assert "unavailable" in str(e)\n'
            '# Also try raw mailbox bypass directly to Broker (not just client check):\n'
            'from pathlib import Path; from uuid import uuid4; import time\n'
            'rid = uuid4().hex\n'
            'mb = Path("mailbox")\n'
            '(mb / "requests" / f"{rid}.json").write_text(json.dumps({"op": "experiment", "method": "open"}))\n'
            'resp_p = mb / "responses" / f"{rid}.json"\n'
            'while not resp_p.exists(): time.sleep(0.005)\n'
            'reply = json.loads(resp_p.read_text())\n'
            'assert reply["ok"] is False and "operation unavailable" in reply["error"]\n'
            'print("broker_denied_interactive_and_history_ok")\n',
        ])
        shell_dir_reject = shlex.join([
            'python3', '-c',
            'from pathlib import Path; import lab\n'
            'Path("policy_dir").mkdir()\n'
            'Path("policy_dir/policy.py").write_text("class Policy:\\n def act(self, o): return 0\\n")\n'
            'try:\n'
            '    lab.test(policy="policy_dir", train=[0], decisions=5)\n'
            '    raise AssertionError("single-file contract must reject directory")\n'
            'except ValueError as e:\n'
            '    assert "single-file" in str(e)\n'
            'print("single_file_dir_rejected_ok")\n',
        ])

        t_b = Scripted(
            response(CONTINUATION, fn_call('w1', 'write_policy', {'content': VALID_POLICY_V1})),
            response(fn_call('t1', 'test_policy', {'fold': 'train', 'seeds': [0], 'decisions': 5})),
            # Verify login: true is rejected!
            response(fn_call('sh_login', 'exec_command', {'cmd': 'echo nope', 'login': True})),
            # Verify non-login shell works AND broker rejects interactive session even via raw mailbox!
            response(fn_call('sh_chk', 'exec_command', {'cmd': shell_check})),
            # Verify lab.test rejects directory under single-file contract
            response(fn_call('sh_dir', 'exec_command', {'cmd': shell_dir_reject})),
            # Submit via native submit_policy
            response(fn_call('sub', 'submit_policy', {})),
        )
        run_b, result_b, transcript_b = self._run(recipe_b, t_b, 'variant-b')
        self.assertEqual(result_b['status'], 'completed')
        self.assertEqual(result_b['learner_status'], 'submitted')

        # Exact schema parity between A and B for the 7 shared native tools
        tools_b = t_b.requests[0]['input'][0]['tools'][0]['tools']
        self.assertEqual(tools_b[:7], tools_a)
        self.assertEqual([t['name'] for t in tools_b[7:]], ['exec_command', 'write_stdin'])
        # Confirm Codex-only login/approval parameters are omitted from B's exec_command schema
        # while historical Codex EXEC_COMMAND retains them; apply_patch and view_image are absent.
        exec_props = tools_b[7]['parameters']['properties']
        for omitted in ('login', 'sandbox_permissions', 'justification', 'prefix_rule'):
            self.assertNotIn(omitted, exec_props)
            self.assertIn(omitted, unified_exec.EXEC_COMMAND['parameters']['properties'])
        self.assertNotIn('apply_patch', [t['name'] for t in tools_b])
        self.assertNotIn('view_image', [t['name'] for t in tools_b])
        # Confirm Variant B's capsule on disk omits legacy guides and retains clients + public docs
        for omitted in ('AGENTS.md', 'RUN.md', 'TOOLS.md'):
            self.assertFalse((run_b.capsule / omitted).exists())
        for present in ('GAME.md', 'SCHEMA.md', 'CONDITIONS.md', 'lab.py', 'reports.py', 'finish.py', 'run_conditions.py'):
            self.assertTrue((run_b.capsule / present).is_file())

        outs_b = self._tool_outputs(transcript_b)
        self.assertIn('login shell is disabled', outs_b[2][1])
        self.assertIn('broker_denied_interactive_and_history_ok', outs_b[3][1])
        self.assertIn('single_file_dir_rejected_ok', outs_b[4][1])

        # Verify independent evaluation works on the frozen single-file policy
        registry = self.root / '.local/jaxatari/run-registry.json'
        storage.atomic_json(registry, {'next_seed': 100_000_000, 'runs': {}})
        storage.atomic_json(self.root / '.runs/index.json', {'schema': 'foundry-run-index-v1', 'records': []})
        # Move run_b into .runs/seaquest/variant-b-eval-parent for assessments.reserve check
        parent_dir = self.root / '.runs/seaquest/variant-b-parent'
        parent_dir.parent.mkdir(parents=True, exist_ok=True)
        run_b.directory.rename(parent_dir)
        with patch.object(storage, 'install_root', return_value=self.root), \
                patch.object(assessments, 'qualified_source', return_value=(self.root, 'a' * 40)), \
                patch.object(assessments, '_package_identity', return_value={'path': str(self.root), 'manifest_sha256': 'b' * 64}), \
                patch('jaxatari_harness.identity.snapshot', return_value=self.identity):
            eval_dir = assessments.reserve(
                {'metric': 'episode_return', 'cap_frames': 20, 'starts': {'fresh': 1}},
                parent_dir, 'variant-b-eval', python=sys.executable,
            )
            ev = Evaluator()
            eval_res = assessments.execute(eval_dir, evaluator=ev, identity_provider=lambda: self.identity)
        self.assertEqual(eval_res['status'], 'completed')
        self.assertEqual(ev.digest, result_b['policy_sha256'])
        self.assertEqual(assessments.official_score(eval_res), eval_res['scoring']['primary_mean'])


if __name__ == '__main__':
    unittest.main()
