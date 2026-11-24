"""Offline qualification suite for M1–M3: shared contract and progressive variants A and B."""
from hashlib import sha256
import json
from pathlib import Path
import shlex
import sys
import tempfile
import unittest
from unittest.mock import patch

from jaxatari_harness import assessments, capsules, storage
from jaxatari_harness.autonomous import AutonomousRun
from jaxatari_harness.backends.apf_tools import APFPolicyToolSurface, native_policy_tool_definitions
from jaxatari_harness.backends.radix import backend as radix_agent, unified_exec
from jaxatari_harness.backends.radix.transport import Exchange
from jaxatari_harness.backends.radix_backend import RadixBackend
from jaxatari_harness.capabilities.information import PolicyTestFeedback
from jaxatari_harness.configuration import compile_run, validate_evaluation
from jaxatari_harness.execution import execute
from jaxatari_harness.policies.policy_process import PolicyError, PolicyProcess
from jaxatari_harness.study_prompts import SPEC_VERSION, build_study_prompt_bundle
from jaxatari_harness.tool_offers import operations

from broker_fixture import open_broker
from test_experiment_contract import Evaluator, Runtime
from test_radix_learner import CONTINUATION, Scripted, records, response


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
    """5-decision episode runtime for pagination, horizon truncation, and runtime failure checks."""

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
    """Executes submitted Python in-process to test syntax, interface, and runtime failures."""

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

    def _surface_call(self, surface, name, args):
        delivered, _, _, _ = surface.dispatch(name, json.dumps(args), 'call_' + name, None)
        return json.loads(delivered)

    def test_contract_capsules_schemas_and_legacy_compatibility(self):
        recipe_a = compile_run(study_config('apf-a-native'))
        recipe_b = compile_run(study_config('apf-b-shell'))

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

        self.assertEqual(operations(recipe_a.contract), operations(recipe_b.contract))
        self.assertEqual(operations(recipe_a.contract), {
            'status': (None,), 'finish': (None,), 'evaluate': (None,), 'experiment': ('history',),
        })

        bundle_a = build_study_prompt_bundle(recipe_a)
        bundle_b = build_study_prompt_bundle(recipe_b)
        self.assertEqual(bundle_a['system_instructions'], bundle_b['system_instructions'])
        self.assertEqual(bundle_a['task_spec'], bundle_b['task_spec'])
        self.assertEqual(bundle_a['task_spec_sha256'], bundle_b['task_spec_sha256'])
        self.assertNotIn('git ', bundle_a['system_instructions'].lower())
        self.assertNotIn('collaboration_mode', bundle_a['system_instructions'].lower())
        self.assertNotIn('approval_policy', bundle_a['system_instructions'].lower())
        self.assertNotEqual(bundle_a['tool_appendix'], bundle_b['tool_appendix'])

        with self.assertRaises(ValueError):
            compile_run(study_config('apf-b-shell', tools='free'))

        # Smoke configs differ only in learner_profile, learner_tools, transport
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
        smoke_eval = validate_evaluation(json.loads((repo_root / 'configs/evaluations/smoke-5.json').read_text()))
        self.assertEqual(smoke_eval, {'metric': 'episode_return', 'cap_frames': 108000, 'starts': {'fresh': 5}})

        # Study capsules match across A/B and omit legacy AGENTS.md/RUN.md/TOOLS.md
        cap_a = capsules.render(smoke_a)
        cap_b = capsules.render(smoke_b)
        self.assertEqual(cap_a, cap_b)
        self.assertEqual(set(cap_a), {
            'CONDITIONS.md', 'GAME.md', 'SCHEMA.md',
            'finish.py', 'lab.py', 'policy_bundle.py', 'reports.py', 'run_conditions.py',
        })

        # Legacy Codex/Radix contracts, guides, status masking, and non-fallback selection stay untouched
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
        legacy_fb = PolicyTestFeedback('trajectory')

        class _DummyBroker:
            deadline = 1e18

        masked_status = legacy_fb.project(_DummyBroker(), {'op': 'status'}, {'ok': True, 'result': {'charged_native_frames': 4}}, 'r1')
        self.assertEqual(set(masked_status['result']), {'seconds_remaining'})
        legacy_dir = self.root / 'legacy-no-fallback-bookkeeping'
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
            self.assertIsNone(legacy_broker.last_tested_candidate)
            self.assertEqual(legacy_broker.eligible_tested_count, 0)
        finally:
            legacy_broker.close()

    @unittest.skipUnless(sys.platform == 'darwin', 'PolicyProcess macOS Seatbelt check')
    def test_real_policy_process_accepts_single_file_contract(self):
        with PolicyProcess(VALID_POLICY_V1, python=sys.executable, policy_contract='single-file') as worker:
            worker.reset()
            self.assertEqual(worker.act({'episode_step': 0, 'objects': []}), 1)
        # Only builtin exception types are reported; a policy cannot choose the text.
        for raised, reported in (('ZeroDivisionError', 'ZeroDivisionError'),
                                 ('type("secret", (Exception,), {})', 'custom exception')):
            source = f'class Policy:\n def act(self, o):\n  raise {raised}("secret")\n'
            with PolicyProcess(source, python=sys.executable, policy_contract='single-file') as worker:
                with self.assertRaises(PolicyError) as caught:
                    worker.act({'episode_step': 0, 'objects': []})
            self.assertEqual(caught.exception.describe(), f'Policy execution failed ({reported})')

    def test_native_surface_editing_confinement_pagination_and_fallback_eligibility(self):
        # 1. Editing, confinement, symlink rejection, and broker ValueError propagation
        recipe = compile_run(study_config('apf-a-native'))
        d = self.root / 'direct-surface'
        (d / 'capsule').mkdir(parents=True)
        broker = open_broker(recipe, d / 'capsule', d / 'private', 1e18,
                             runtime=MultiStepRuntime(), policy_factory=ExecPolicy)
        try:
            surface = APFPolicyToolSurface(d / 'capsule', broker, recipe.contract)
            self.assertFalse(self._surface_call(surface, 'read_policy', {})['exists'])
            self.assertFalse(self._surface_call(surface, 'write_policy', {'content': '# ' + 'x' * 200_005})['ok'])
            self.assertFalse(self._surface_call(surface, 'write_policy', {'content': '   \n'})['ok'])
            self.assertIn('unexpected argument', self._surface_call(surface, 'read_policy', {'path': '/etc/passwd'})['error'])
            self.assertTrue(self._surface_call(surface, 'write_policy', {'content': VALID_POLICY_V1})['ok'])
            self.assertIn('not found', self._surface_call(surface, 'edit_policy', {
                'edits': [{'old_text': 'NONEXISTENT', 'new_text': 'X'}],
            })['error'])
            self.assertIn('matched', self._surface_call(surface, 'edit_policy', {
                'edits': [{'old_text': 'self', 'new_text': 'other'}],
            })['error'])
            edit_res = self._surface_call(surface, 'edit_policy', {
                'edits': [{'old_text': 'return 1', 'new_text': 'return 2'}],
            })
            self.assertTrue(edit_res['ok'] and edit_res['edits_applied'] == 1)
            self.assertIn('return 2', self._surface_call(surface, 'read_policy', {'start_line': 4, 'end_line': 6})['content'])

            # 2. Train vs hidden-seed Validation projection, complete multi-page history, forged handle rejection
            train_res = self._surface_call(surface, 'test_policy', {'fold': 'train', 'seeds': [0, 1], 'decisions': 5})
            self.assertEqual([e['seed'] for e in train_res['episodes']], [0, 1])
            self.assertEqual(train_res['scoring']['primary_mean'], 100.0)
            self.assertEqual(train_res['budget']['charged_native_frames'], 44)
            handle = train_res['episodes'][0]['history']

            pages = []
            start = 0
            while start is not None:
                page = self._surface_call(surface, 'read_history', {'history': handle, 'start': start, 'count': 2})
                self.assertTrue(page['ok'])
                pages.append(page)
                start = page['next_start']
            self.assertEqual(len(pages), 3)
            all_rows = [row for page in pages for row in page['rows']]
            self.assertEqual([r['index'] for r in all_rows], [0, 1, 2, 3, 4, 5])
            self.assertIn('initial_observation', all_rows[0])
            self.assertTrue(all_rows[5]['terminated'])
            self.assertEqual(all_rows[5]['next_observation']['objects'][0]['x'], 15)
            self.assertFalse(self._surface_call(surface, 'read_history', {'history': 'deadbeef' * 4 + ':0', 'start': 0, 'count': 2})['ok'])

            val_res = self._surface_call(surface, 'test_policy', {'fold': 'validation', 'decisions': 5})
            self.assertEqual(val_res['fold'], 'validation-1')
            for ep in val_res['episodes']:
                self.assertNotIn('seed', ep)
                self.assertIn('history', ep)
            status_res = self._surface_call(surface, 'get_status', {})
            self.assertEqual(status_res['charged_native_frames'], 88)
            self.assertEqual(status_res['development_folds']['validation']['folds_consumed'], 1)
            # Single authoritative candidate persistence (SQLite evaluations + candidates/<sha>.py; no tested-candidates.json)
            self.assertFalse((d / 'private/tested-candidates.json').exists())
            self.assertEqual(broker.experiments.db.execute('SELECT COUNT(*) FROM evaluations').fetchone()[0], 2)
        finally:
            broker.close()

        # Symlink attack and fatal broker ValueError propagation
        sym_cap = self.root / 'symlink-cap'
        sym_cap.mkdir()
        (sym_cap / 'policy.py').symlink_to(self.protected)
        sym_surface = APFPolicyToolSurface(sym_cap, broker=None, contract=recipe.contract)
        for name, args in (
            ('read_policy', {}),
            ('write_policy', {'content': VALID_POLICY_V1}),
            ('edit_policy', {'edits': [{'old_text': 'a', 'new_text': 'b'}]}),
            ('test_policy', {'fold': 'train', 'seeds': [0]}),
        ):
            parsed = self._surface_call(sym_surface, name, args)
            self.assertFalse(parsed['ok'], name)
            self.assertIn('symlink', parsed['error'])

        class _BoomBroker:
            def dispatch_direct(self, request):
                raise ValueError('post-finish coordinator error')

        boom_cap = self.root / 'boom-cap'
        boom_cap.mkdir()
        boom_surface = APFPolicyToolSurface(boom_cap, broker=_BoomBroker(), contract=recipe.contract)
        with self.assertRaisesRegex(ValueError, 'post-finish coordinator error'):
            boom_surface.dispatch('submit_policy', '{}', 'c2', None)

        # 3. Direct broker fallback eligibility permutations (valid_n >= 1)
        # Budget = 42 frames (3 full 3-decision episodes of 14 frames each: 14 crasher + 14 V1 + 14 V2-seed0, then V2-seed1 exhausts)
        recipe_elig = compile_run(study_config('apf-a-native', tests={'mode': 'sync', 'frames': 12},
                                               budget={'frames': 42, 'seconds': 30}))
        ed = self.root / 'direct-eligibility'
        (ed / 'capsule').mkdir(parents=True)
        eb = open_broker(recipe_elig, ed / 'capsule', ed / 'private', 1e18,
                         runtime=MultiStepRuntime(), policy_factory=ExecPolicy)
        try:
            # Syntax error rejected with 0 frames; fallback stays None
            bad = eb.dispatch_direct({'op': 'evaluate', 'source': 'def broken(:', 'fold': 'train', 'seeds': [0], 'max_decisions': 3})
            self.assertFalse(bad['ok'])
            self.assertEqual(eb.charged_frames, 0)
            self.assertIsNone(eb.last_tested_candidate)

            # Crasher-only charges reserved frames, yields valid_n=0, does NOT become fallback
            crash = eb.dispatch_direct({'op': 'evaluate', 'source': CRASHER_POLICY, 'fold': 'train', 'seeds': [0], 'max_decisions': 3})
            self.assertEqual(crash['result']['episodes'][0]['status'], 'failed')
            self.assertEqual(crash['result']['scoring']['valid_n'], 0)
            self.assertGreater(eb.charged_frames, 0)
            self.assertIsNone(eb.last_tested_candidate)
            self.assertEqual(eb.eligible_tested_count, 0)

            # Valid V1 completes cleanly -> advances fallback to V1
            ok1 = eb.dispatch_direct({'op': 'evaluate', 'source': VALID_POLICY_V1, 'fold': 'train', 'seeds': [0], 'max_decisions': 3})
            self.assertEqual(ok1['result']['scoring']['valid_n'], 1)
            self.assertEqual(eb.last_tested_candidate, sha256(VALID_POLICY_V1.encode()).hexdigest())
            self.assertEqual(eb.eligible_tested_count, 1)

            # Partial completion (seed 0 completes at 42/42 frames, seed 1 fails on budget exhaustion -> valid_n=1/2) advances fallback to V2
            part = eb.dispatch_direct({'op': 'evaluate', 'source': VALID_POLICY_V2, 'fold': 'train', 'seeds': [0, 1], 'max_decisions': 3})
            self.assertEqual(part['result']['status'], 'failed')
            self.assertEqual(part['result']['scoring']['valid_n'], 1)
            self.assertEqual(part['result']['scoring']['planned_denominator'], 2)
            self.assertEqual(eb.last_tested_candidate, sha256(VALID_POLICY_V2.encode()).hexdigest())
            self.assertEqual(eb.eligible_tested_count, 2)

            # Budget-exhausted 0-frame test (valid_n=0) preserves V2
            zero = eb.dispatch_direct({'op': 'evaluate', 'source': VALID_POLICY_V1, 'fold': 'train', 'seeds': [0], 'max_decisions': 3})
            self.assertEqual(zero['result']['scoring']['valid_n'], 0)
            self.assertEqual(eb.last_tested_candidate, sha256(VALID_POLICY_V2.encode()).hexdigest())
            self.assertEqual(eb.eligible_tested_count, 2)
        finally:
            eb.close()

        # Cancelled 0-episode test (deadline hit during act) preserves prior eligible V1
        cd = self.root / 'direct-cancel'
        (cd / 'capsule').mkdir(parents=True)
        recipe_cancel = compile_run(study_config('apf-a-native', tests={'mode': 'sync', 'frames': 12}))

        class _DeadlineOnV2(ExecPolicy):
            def __init__(self, source, **kwargs):
                super().__init__(source, **kwargs)
                self.source = source

            def act(self, observation):
                if self.source == VALID_POLICY_V2:
                    cb.deadline = 0
                return super().act(observation)

        cb = open_broker(recipe_cancel, cd / 'capsule', cd / 'private', 1e18,
                         runtime=MultiStepRuntime(), policy_factory=_DeadlineOnV2)
        try:
            cb.dispatch_direct({'op': 'evaluate', 'source': VALID_POLICY_V1, 'fold': 'train', 'seeds': [0], 'max_decisions': 3})
            cancel_res = cb.dispatch_direct({'op': 'evaluate', 'source': VALID_POLICY_V2, 'fold': 'train', 'seeds': [0], 'max_decisions': 3})
            self.assertEqual(cancel_res['result']['status'], 'cancelled')
            self.assertEqual(cancel_res['result']['scoring']['valid_n'], 0)
            self.assertEqual(cb.last_tested_candidate, sha256(VALID_POLICY_V1.encode()).hexdigest())
            self.assertEqual(cb.eligible_tested_count, 1)
        finally:
            cb.close()

    def test_variant_a_end_to_end_and_fallback_freeze(self):
        recipe_a = compile_run(study_config('apf-a-native'))
        t_submit = Scripted(
            response(CONTINUATION, fn_call('w1', 'write_policy', {'content': VALID_POLICY_V1})),
            response(fn_call('e1', 'edit_policy', {'edits': [{'old_text': 'return 1', 'new_text': 'return 2'}]})),
            response(fn_call('t1', 'test_policy', {'fold': 'train', 'seeds': [0, 1], 'decisions': 5})),
            response(fn_call('t2', 'test_policy', {'fold': 'validation', 'decisions': 5})),
            response(fn_call('sub', 'submit_policy', {})),
        )
        # Patch the actual construction boundaries inside radix.backend to prove A spawns zero subprocesses
        with patch.object(radix_agent, 'CapsuleCommand', side_effect=AssertionError('Variant A must not spawn subprocesses')), \
                patch.object(radix_agent, 'UnifiedExec', side_effect=AssertionError('Variant A must not construct UnifiedExec')):
            run, result, _ = self._run(recipe_a, t_submit, 'variant-a-submit')

        self.assertEqual(result['status'], 'completed')
        self.assertEqual(result['learner_status'], 'submitted')
        self.assertEqual(result['completion']['selection_source'], 'explicit_submission')
        self.assertEqual(result['completion']['tested_candidate_count'], 2)
        wire_tools = t_submit.requests[0]['input'][0]['tools'][0]['tools']
        self.assertEqual([t['name'] for t in wire_tools], [
            'read_policy', 'write_policy', 'edit_policy', 'test_policy',
            'read_history', 'get_status', 'submit_policy',
        ])
        self.assertFalse((run.capsule / '.python-bin').exists())
        self.assertFalse((run.private / 'radix-learner.sb').exists())
        self.assertFalse(json.loads((run.private / 'learner-launch.json').read_text())['shell_enabled'])
        manifest = json.loads((run.private / 'frozen/policy-manifest.json').read_text())
        self.assertEqual(manifest['format'], 'single-file')
        self.assertEqual(manifest['packed_sha256'], sha256(VALID_POLICY_V2.encode()).hexdigest())

        # Unavailable tools (also under an authorized name in another namespace or call form)
        # are answered with an error; nothing runs and the learner can recover.
        foreign = fn_call('ns', 'write_policy', {'content': VALID_POLICY_V1})
        foreign['namespace'] = 'other'
        freeform = {'type': 'custom_tool_call', 'call_id': 'call_ff', 'name': 'write_policy',
                    'status': 'completed', 'input': VALID_POLICY_V1}
        t_recover = Scripted(
            response(CONTINUATION, fn_call('sh', 'exec_command', {'cmd': 'echo pwned'})),
            response(foreign),
            response(freeform),
            response(fn_call('w1', 'write_policy', {'content': VALID_POLICY_V1})),
            response(fn_call('s2', 'submit_policy', {})),
        )
        _, res_recover, recovered = self._run(recipe_a, t_recover, 'a-recovers')
        outs = self._tool_outputs(recovered)
        for _, out in outs[:3]:
            self.assertIn('tool unavailable', out['error'])
        self.assertEqual(t_recover.requests[3]['input'][-1]['type'], 'custom_tool_call_output')
        self.assertEqual(res_recover['completion']['selection_source'], 'explicit_submission')
        self.assertEqual(res_recover['policy_sha256'], sha256(VALID_POLICY_V1.encode()).hexdigest())

        malformed = fn_call('bad', 'exec_command', {})
        malformed['namespace'] = 7
        _, res_bad, _ = self._run(recipe_a, Scripted(response(CONTINUATION, malformed)), 'a-malformed')
        self.assertEqual(res_bad['completion']['learner_stop_reason'], 'invalid_response')

        # End-to-end fallback freeze: preserves V1 across trailing crasher & untested WIP
        recipe_short = compile_run(study_config('apf-a-native', tests={'mode': 'sync', 'frames': 12}))
        t_fallback = Scripted(
            response(CONTINUATION, fn_call('w1', 'write_policy', {'content': VALID_POLICY_V1})),
            response(fn_call('t1', 'test_policy', {'fold': 'train', 'seeds': [0], 'decisions': 3})),
            response(fn_call('wc', 'write_policy', {'content': CRASHER_POLICY})),
            response(fn_call('tc', 'test_policy', {'fold': 'train', 'seeds': [0], 'decisions': 3})),
            response(fn_call('wip', 'write_policy', {'content': UNTESTED_WIP_POLICY})),
            response(done_message('stopping without submit')),
        )
        run_fb, res_fb, _ = self._run(recipe_short, t_fallback, 'a-fallback-freeze')
        self.assertEqual(res_fb['status'], 'completed')
        self.assertEqual(res_fb['learner_status'], 'succeeded')
        self.assertEqual(res_fb['completion']['selection_source'], 'last_tested_candidate')
        self.assertEqual(res_fb['completion']['tested_candidate_count'], 1)
        self.assertEqual(res_fb['policy_sha256'], sha256(VALID_POLICY_V1.encode()).hexdigest())
        self.assertEqual((run_fb.capsule / 'policy.py').read_text(), UNTESTED_WIP_POLICY)
        self.assertEqual((run_fb.private / 'frozen/policy.py').read_text(), VALID_POLICY_V1)

        # No eligible tested candidate (untested WIP only) -> no_evaluable_policy
        _, res_none, _ = self._run(recipe_short, Scripted(
            response(CONTINUATION, fn_call('wip', 'write_policy', {'content': UNTESTED_WIP_POLICY})),
            response(done_message('no tests')),
        ), 'a-no-tested')
        self.assertEqual(res_none['policy_status'], 'no_evaluable_policy')
        self.assertEqual(res_none['completion']['selection_source'], 'none')

        # Explicit restoration of earlier candidate is authoritative
        _, res_restore, _ = self._run(recipe_short, Scripted(
            response(CONTINUATION, fn_call('w1', 'write_policy', {'content': VALID_POLICY_V1})),
            response(fn_call('t1', 'test_policy', {'fold': 'train', 'seeds': [0], 'decisions': 3})),
            response(fn_call('w2', 'write_policy', {'content': VALID_POLICY_V2})),
            response(fn_call('t2', 'test_policy', {'fold': 'train', 'seeds': [0], 'decisions': 3})),
            response(fn_call('r1', 'write_policy', {'content': VALID_POLICY_V1})),
            response(fn_call('sub', 'submit_policy', {})),
        ), 'a-explicit-restore')
        self.assertEqual(res_restore['completion']['selection_source'], 'explicit_submission')
        self.assertEqual(res_restore['policy_sha256'], sha256(VALID_POLICY_V1.encode()).hexdigest())

        # Technical provider failure keeps diagnostic freeze excluded from official_score
        run_fail, res_fail, _ = self._run(recipe_short, Scripted(
            response(CONTINUATION, fn_call('w1', 'write_policy', {'content': VALID_POLICY_V1})),
            response(fn_call('t1', 'test_policy', {'fold': 'train', 'seeds': [0], 'decisions': 3})),
            Exchange('account_usage_limit', http_status=429, error_code='subscription_sharing_usage_limit_exceeded'),
        ), 'a-technical-fail')
        self.assertEqual(res_fail['status'], 'completed_with_limitations')
        self.assertEqual(res_fail['learner_status'], 'failed')
        self.assertEqual(res_fail['completion']['completion_reason'], 'learner_failed')
        self.assertTrue((run_fail.private / 'frozen/policy.py').is_file())
        self.assertIsNone(assessments.official_score({'learner_outcome': 'failed', 'held_out': True,
                                                      'scoring': {'primary_mean': 999.0}}))

    @unittest.skipUnless(sys.platform == 'darwin', 'Variant B Seatbelt shell requires macOS')
    def test_variant_b_shell_nonlogin_no_interactive_ops_and_schema_parity_with_a(self):
        recipe_a = compile_run(study_config('apf-a-native'))
        recipe_b = compile_run(study_config('apf-b-shell'))

        t_a = Scripted(response(CONTINUATION, done_message()))
        self._run(recipe_a, t_a, 'parity-a')
        tools_a = t_a.requests[0]['input'][0]['tools'][0]['tools']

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
            'from pathlib import Path; from uuid import uuid4; import time\n'
            'rid = uuid4().hex\n'
            'mb = Path("mailbox")\n'
            '(mb / "requests" / f"{rid}.json").write_text(json.dumps({"op": "experiment", "method": "open"}))\n'
            'resp_p = mb / "responses" / f"{rid}.json"\n'
            'while not resp_p.exists(): time.sleep(0.005)\n'
            'reply = json.loads(resp_p.read_text())\n'
            'assert reply["ok"] is False and "operation unavailable" in reply["error"]\n'
            'try:\n'
            '    lab.test(train=[1], decisions=5, workers=2)\n'
            '    raise AssertionError("study tests must use one worker")\n'
            'except RuntimeError as e:\n'
            '    assert "workers" in str(e)\n'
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
            response(fn_call('sh_login', 'exec_command', {'cmd': 'echo nope', 'login': True})),
            response(fn_call('sh_chk', 'exec_command', {'cmd': shell_check})),
            response(fn_call('sh_dir', 'exec_command', {'cmd': shell_dir_reject})),
            response(fn_call('sub', 'submit_policy', {})),
        )
        run_b, result_b, transcript_b = self._run(recipe_b, t_b, 'variant-b')
        self.assertEqual(result_b['status'], 'completed')
        self.assertEqual(result_b['learner_status'], 'submitted')

        tools_b = t_b.requests[0]['input'][0]['tools'][0]['tools']
        self.assertEqual(tools_b[:7], tools_a)
        self.assertEqual([t['name'] for t in tools_b[7:]], ['exec_command', 'write_stdin'])
        exec_props = tools_b[7]['parameters']['properties']
        for omitted in ('login', 'sandbox_permissions', 'justification', 'prefix_rule'):
            self.assertNotIn(omitted, exec_props)
            self.assertIn(omitted, unified_exec.EXEC_COMMAND['parameters']['properties'])
        self.assertNotIn('apply_patch', [t['name'] for t in tools_b])
        self.assertNotIn('view_image', [t['name'] for t in tools_b])
        for omitted in ('AGENTS.md', 'RUN.md', 'TOOLS.md'):
            self.assertFalse((run_b.capsule / omitted).exists())
        for present in ('GAME.md', 'SCHEMA.md', 'CONDITIONS.md', 'lab.py', 'reports.py', 'finish.py', 'run_conditions.py'):
            self.assertTrue((run_b.capsule / present).is_file())

        outs_b = self._tool_outputs(transcript_b)
        self.assertIn('login shell is disabled', outs_b[2][1])
        self.assertIn('broker_denied_interactive_and_history_ok', outs_b[3][1])
        self.assertIn('single_file_dir_rejected_ok', outs_b[4][1])

        # Independent evaluation executes the frozen single-file policy
        registry = self.root / '.local/jaxatari/run-registry.json'
        storage.atomic_json(registry, {'next_seed': 100_000_000, 'runs': {}})
        storage.atomic_json(self.root / '.runs/index.json', {'schema': 'foundry-run-index-v1', 'records': []})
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
