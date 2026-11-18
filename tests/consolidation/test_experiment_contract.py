"""Exercise the normal contract, learner client, broker, freeze and assessment."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from jaxatari_harness import assessments, broker, maintenance, preparation, storage
from broker_fixture import open_broker
from jaxatari_harness.autonomous import LearnerOutcome
from jaxatari_harness.capabilities.information import PolicyTestFeedback
from jaxatari_harness.capsules import export
from jaxatari_harness.configuration import compile_run
from jaxatari_harness.evaluation import final_episode
from jaxatari_harness.scoring import score_panel
from jaxatari_harness.launcher import execute_directory
from jaxatari_harness.tool_offers import operations

ROOT = Path(__file__).resolve().parents[2]
SOURCE = 'from actions import action\nclass Policy:\n    def act(self, observation): return action\n'


class Runtime:
    def __init__(self, *args, max_decisions=None, startup=None, training=True, **kwargs):
        self.training = training
        self.max_decisions = max_decisions
        self.total_native_frames = 0
        self.noops = 3 if startup is None or startup['noop_native_frames'] else 0
        self.startup = {}

    def startup_actions(self, seed):
        return (0,) * self.noops

    def reset(self, seed):
        self.seed, self.index = seed, 0
        self.total_native_frames += self.noops
        self.startup = dict(activation_native_frames=0, noop_native_frames=self.noops,
                            startup_native_frames=self.noops, startup_reward=0.0, startup_terminated=False)
        return {'episode_step': 0, 'objects': []}

    def capture(self):
        return self.seed, self.index, self.max_decisions

    def activate(self, state):
        self.seed, self.index, self.max_decisions = state

    def fork(self):
        return Runtime()

    def step(self, action):
        if not self.training and self.seed >= 100000000 and self.seed % 2 and self.index == 1:
            raise RuntimeError('synthetic failure after one step')
        self.index += 1
        self.total_native_frames += 4
        natural = self.index == 3
        horizon = not natural and self.index == self.max_decisions
        return dict(observation={'episode_step': self.index, 'objects': []}, reward=action,
                    native_frames=4, episode_native_frames=self.index * 4,
                    terminated=natural, truncated=horizon,
                    termination_reason='game_over' if natural else 'decision_guard' if horizon else None)


class Policy:
    """An inert interface substitute that checks the exact packed source."""
    def __init__(self, source, **kwargs):
        self.source = source
        compile(source, '<test policy>', 'exec')

    def reset(self):
        pass

    def act(self, observation):
        return 1

    def close(self):
        pass


def run_client(broker, script):
    process = subprocess.Popen([sys.executable, '-B', '-c', script], cwd=broker.capsule,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    until = time.monotonic() + 15
    try:
        while process.poll() is None:
            if time.monotonic() >= until:
                raise TimeoutError('synthetic client did not complete')
            if not broker.poll_once():
                time.sleep(.001)
        stdout, stderr = process.communicate()
        if process.returncode:
            raise AssertionError(stderr)
        return stdout
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate()


class Backend:
    def prepare(self, recipe, capsule, private):
        pass

    def run(self, recipe, capsule, private, broker):
        script = r"""from pathlib import Path
import json
import time
import lab
from run_conditions import OPERATIONS, STARTS
policy = Path('policy')
policy.mkdir()
(policy / 'policy.py').write_text(%r)
(policy / 'actions.py').write_text('action = 1\n')
interactive = 'experiment' in OPERATIONS
origins = []
if interactive:
    from environment import Environment
    with Environment() as env:
        env.reset()
        if not STARTS:
            seed, base_history = env.start_id, env.history_id
            env.reset()
            origins = [seed, env.start_id]
            assert len(set(origins)) == 2
            env.repeat(seed)
            assert next(env.history())['base_history'] == base_history
            assert next(env.history())['start_kind'] == 'repeat'
            try:
                env.repeat(env.start_id + 1000)
            except RuntimeError:
                pass
            else:
                raise AssertionError('unowned start accepted')
        assert env.step(1)['reward'] == 1
    declaration = lab.request('declare', op='research', hypothesis='H', prediction='P', test='T')
tested = lab.test(train='all') if STARTS else lab.test(fresh=2)
if interactive:
    for attempt in range(100):
        tested = lab.job_result(tested['job'])
        if tested['status'] == 'completed':
            break
        time.sleep(.01)
    lab.request('result', op='research', id=declaration['id'], observed='O', revision='R',
                evidence_refs=[tested['research_receipt']])
assert lab.finish()['status'] == 'submitted'
(policy / 'actions.py').write_text('action = 2\n')
print(json.dumps({'test': tested, 'operations': OPERATIONS, 'origins': origins}))
""" % SOURCE
        self.result = json.loads(run_client(broker, script))
        return LearnerOutcome(0, False)


class Evaluator:
    def evaluate(self, recipe, frozen, seeds, output):
        output.mkdir()
        source = Path(frozen.path).read_text()
        assert sha256(source.encode()).hexdigest() == frozen.sha256
        self.digest = frozen.sha256
        rows = [final_episode(recipe, source, seed, output / f'{seed}.json',
                              runtime_factory=Runtime, policy_factory=Policy) for seed in seeds]
        config = recipe.contract['evaluation_contract']
        return score_panel(rows, seeds, metric=config['metric'], frames=config.get('frames'),
                           cap_frames=config.get('cap_frames'))


class ExperimentContract(unittest.TestCase):
    def test_offers_are_nested_levels(self):
        # Rights form three nested levels; above `classic` an offer adds files only.
        def rights(offer):
            recipe = compile_run({'task': {'game': 'seaquest'}, 'tools': offer,
                                  'tests': {'mode': 'sync'}, 'feedback': 'trajectory',
                                  'objective': {'metric': 'episode_return'}})
            return {key: set(value) for key, value in operations(recipe.contract).items()}
        ladder = [rights(o) for o in ('policy-tests', 'free', 'classic')]
        for lower, upper in zip(ladder, ladder[1:]):
            self.assertTrue(all(upper[key] >= value for key, value in lower.items()))
        self.assertEqual(rights('classic'), rights('instruments'))
        self.assertEqual(rights('classic'), rights('hypotheses'))
        self.assertNotIn('probe', rights('classic'))

    def test_dispatch_audit_identifies_allowed_and_rejected_operations(self):
        recipe = compile_run({'task': {'game': 'seaquest'}, 'tools': 'free',
                              'objective': {'metric': 'episode_return'}})
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            capsule, private = root / 'capsule', root / 'private'
            export(recipe, capsule)
            instance = open_broker(recipe, capsule, private, time.time() + 30,
                                   runtime=Runtime, policy_factory=Policy)
            requests = [({'op': 'status'}, True),
                        ({'op': 'experiment', 'method': 'clone'}, False),
                        ({'op': 'experiment', 'method': 'private\n' + 'x' * 200}, False)]
            try:
                for index, (request, accepted) in enumerate(requests):
                    rid = f'{index:032x}'
                    (capsule / 'mailbox/requests' / (rid + '.json')).write_text(json.dumps(request))
                    self.assertTrue(instance.poll_once())
                    response = json.loads((capsule / 'mailbox/responses' / (rid + '.json')).read_text())
                    self.assertEqual(response['ok'], accepted)
            finally:
                instance.close()
            events = [json.loads(line) for line in (private / 'telemetry-v2/events.jsonl').read_text().splitlines()]
            for index, (request, accepted) in enumerate(requests):
                related = [event for event in events if event['correlation'].get('request_id') == f'{index:032x}']
                started = next(event['details'] for event in related if event['type'] == 'effect_started')
                committed = next(event['details'] for event in related if event['type'] == 'effect_committed')
                self.assertEqual(started, {'operation': request['op'],
                                          'method': request.get('method') if index < 2 else None})
                self.assertEqual(committed['succeeded'], accepted)

    def test_exports_keep_offer_and_public_inputs_aligned(self):
        with tempfile.TemporaryDirectory() as folder:
            for path in sorted((ROOT / 'configs/runs').glob('*.json')):
                with self.subTest(example=path.stem):
                    config = json.loads(path.read_text())
                    recipe = compile_run(config)
                    capsule = Path(folder) / path.stem
                    manifest = export(recipe, capsule)
                    for name in manifest:
                        if name.endswith('.py'):
                            compile((capsule / name).read_text(), name, 'exec')
                    if path.stem == 'seaquest-scalar':
                        self.assertNotIn('environment.py', manifest)
                    if path.stem in ('frostbite-instruments', 'frostbite-hypotheses'):
                        modules = 'instruments, repair, hypotheses' if 'hypotheses.py' in manifest else 'instruments, repair'
                        subprocess.run([sys.executable, '-B', '-c',
                                        'import ' + modules + '; assert callable(repair.replay_case)'],
                                       cwd=capsule, check=True)
        base = {'task': {'game': 'seaquest'}, 'objective': {'metric': 'episode_return'}}
        for incompatible in ({'feedback': 'blind'}, {'instructions': 'hypothesis'},
                             {'learner': {'context': 'original'}},
                             {'learner': {'backend': 'opencode', 'context_view': 'snapshot'}}):
            with self.assertRaises(ValueError):
                compile_run({**base, **incompatible})

    def test_blind_feedback_discloses_admission_only(self):
        feedback = PolicyTestFeedback("blind")
        request = {"op": "evaluate"}
        feedback.accept("receipt", SOURCE, "fresh")
        private = {"ok": True, "result": {"scoring": {"primary_mean": 7}, "seeds": [100000000]}}
        public = feedback.project(None, request, private, "receipt")["result"]
        self.assertEqual(public, {"status": "admitted", "fold": "fresh",
                                  "policy_sha256": sha256(SOURCE.encode()).hexdigest()})
        self.assertFalse(feedback.project(None, request, private, "unknown")["ok"])

    @unittest.skipUnless(shutil.which('node'), 'Node required for native OpenCode presentation')
    def test_native_snapshot_uses_only_successful_public_results(self):
        config = {'task': {'game': 'seaquest'}, 'objective': {'metric': 'episode_return'},
                  'journal': 'structured'}
        learner = {'backend': 'opencode', 'transport': 'native'}
        off = compile_run({**config, 'learner': learner}).contract
        enabled = compile_run({**config, 'learner': {**learner, 'context_view': 'snapshot'}}).contract
        shell = compile_run({**config, 'learner': {**learner, 'transport': 'shell'}}).contract
        self.assertEqual(off['context_view'], 'off')
        self.assertEqual(operations(off), operations(enabled))
        self.assertEqual(operations(shell), operations(enabled))
        plugin = ROOT / 'src/jaxatari_harness/backends/opencode/native_plugin.mjs'
        program = r'''
import assert from "node:assert/strict";
const [plugin, settings] = process.argv.slice(1);
const {default: NativeTools} = await import(plugin);
const {operations, contextView} = JSON.parse(settings);
const evaluation = JSON.stringify({job: "job-1", status: "completed",
  episodes: [{history: "trace:100", observations: "x".repeat(8000)}],
  budget: {charged_native_frames: 4}, research_receipt: "r-1"});
let output = evaluation, truncated = false, calls = 0;
const invokeSandboxShell = async () => {
  calls++;
  return {output, exitCode: 0, timedOut: false, truncated};
};
const plain = NativeTools({invokeSandboxShell, operations}).tool;
const tools = NativeTools({invokeSandboxShell, operations, contextView}).tool;
const args = request => ({request: JSON.stringify(request)});
assert.deepEqual(Object.keys(plain), Object.keys(tools));
assert.equal((await plain.lab_evaluation.execute(args({method: "result", job: "job-1"}))).output, evaluation);
const measured = (await tools.lab_evaluation.execute(args({method: "result", job: "job-1"}))).output;
const snapshot = text => JSON.parse(text.split("\n")[1]);
assert.ok(measured.endsWith(evaluation));
assert.ok(measured.length - evaluation.length < 1024);
assert.equal(snapshot(measured).evaluation.job, "job-1");
assert.equal(snapshot(measured).history.history, "trace:100");
assert.equal(snapshot(measured).journal.id, "r-1");
assert.deepEqual(snapshot(measured).budget, {charged_native_frames: 4});
output = JSON.stringify({rows: [], next_start: 32});
const page = (await tools.lab_experiment.execute(args({method: "history", history: "trace:100"}))).output;
assert.equal(snapshot(page).history.next_start, 32);
output = JSON.stringify({job: "incomplete"});
truncated = true;
const clipped = (await tools.lab_evaluation.execute(args({method: "result", job: "other"}))).output;
assert.deepEqual(snapshot(clipped), snapshot(page));
assert.equal(calls, 4);
'''
        subprocess.run([shutil.which('node'), '--input-type=module', '-e', program, plugin.as_uri(),
                        json.dumps({'operations': operations(enabled), 'contextView': enabled['context_view']})],
                       check=True)

    def test_learning_seed_refill_skips_other_claims(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        run = root / '.runs/seaquest/fixture'
        registry_path = root / '.local/jaxatari/run-registry.json'
        start = 100_000_000
        storage.atomic_json(registry_path, {'next_seed': start, 'runs': {'fixture': {'path': str(run)}}})
        with patch.object(storage, 'install_root', return_value=root), patch.object(broker, 'FRESH_SEED_BLOCK', 4):
            recipe = compile_run({'task': {'game': 'seaquest'}, 'starts': {'mode': 'fresh'},
                                  'objective': {'metric': 'episode_return'},
                                  'learner': {'backend': 'opencode'}, 'budget': {'frames': 100_000}})
            learner = open_broker(recipe, run / 'capsule', run / 'private', time.time() + 30,
                                    runtime=Runtime(), policy_factory=Policy)
            self.addCleanup(learner.close)
            self.assertEqual(learner.fresh_starts(1), (start,))
            self.assertEqual(learner.fresh_starts(1), (start + 1,))
            self.assertEqual(json.loads(registry_path.read_text())['next_seed'], start + 4)
            with storage.starts_lock(root):
                registry = json.loads(registry_path.read_text())
                self.assertEqual(list(storage.take_seeds(registry, 1)), [start + 4])
                storage.atomic_json(registry_path, registry)
            self.assertEqual(learner.fresh_starts(3), (start + 2, start + 3, start + 5))
            learner.close()
            self.assertEqual(json.loads(registry_path.read_text())['next_seed'], start + 9)
            self.assertEqual(json.loads((run / 'private/learning-starts.json').read_text()),
                             {'reserved_ranges': [[start, start + 4], [start + 5, start + 9]],
                              'issued_starts': 5})

    def test_fixed_and_fresh_via_registered_lifecycle(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            # A disposable registry initialized for this test alone.
            storage.atomic_json(root / '.local/jaxatari/run-registry.json',
                                {'next_seed': 100000000, 'runs': {}})
            storage.atomic_json(root / '.runs/index.json',
                                {'schema': 'foundry-run-index-v1', 'records': []})
            commit = 'a' * 40
            source = {'path': str(root), 'manifest_sha256': 'b' * 64}
            identity = {'synthetic': True, 'files': {}, 'lock_sha256': 'c' * 64}
            with patch.object(storage, 'install_root', return_value=root), \
                 patch.object(preparation, 'qualified_source', return_value=(root, commit)), \
                 patch.object(assessments, 'qualified_source', return_value=(root, commit)), \
                 patch.object(preparation, '_package_identity', return_value=source), \
                 patch.object(assessments, '_package_identity', return_value=source), \
                 patch('jaxatari_harness.identity.snapshot', return_value=identity), \
                 patch('jaxatari_harness.backends.foundation_codex_context.inspect', return_value={'synthetic': True}):
                for tool in ('free', 'policy-tests', 'classic'):
                    with self.subTest(tool=tool):
                        free = tool != 'policy-tests'
                        fresh = tool == 'classic'
                        metric = {'metric': 'horizon_return', 'frames': 8} if free else {'metric': 'episode_return'}
                        recipe = compile_run({
                            'task': {'game': 'seaquest'}, 'tools': tool,
                            'feedback': 'trajectory' if free else 'scalar',
                            'journal': 'structured' if free else 'off',
                            'objective': metric, 'tests': {'frames': 8},
                            'starts': ({'mode': 'fresh'} if fresh else
                                       {'train': 2, 'validation_panels': 1, 'validation_size': 1}),
                            'budget': {'frames': 1000, 'seconds': 60},
                        })
                        directory = preparation.reserve(recipe, 'toy-' + tool,
                                                        executable=sys.executable, python=sys.executable)
                        backend, evaluator = Backend(), Evaluator()
                        result = execute_directory(directory, backend=backend, runtime=Runtime(),
                                                   policy_factory=Policy, identity_provider=lambda: dict(identity))
                        self.assertFalse((directory.parent / (directory.name + '-evaluation')).exists())
                        report = json.loads((directory / 'terminal-report.json').read_text())
                        self.assertEqual(report['maintenance']['stage'], 'pending')
                        self.assertEqual(report['compression']['status'], 'not_started')
                        evaluation = assessments.reserve(
                            {**metric, 'starts': {'fresh': 1 if free else 2}, **({'startup': 'none'} if free else {})},
                            directory, directory.name + '-evaluation', python=sys.executable)
                        assessments.execute(evaluation, evaluator=evaluator, identity_provider=lambda: dict(identity))
                        self.assertEqual(result['learner_status'], 'submitted')
                        tested = backend.result['test']
                        self.assertEqual(tested['policy_sha256'], result['policy_sha256'])
                        self.assertEqual(evaluator.digest, result['policy_sha256'])
                        self.assertEqual(tested['scoring']['primary_mean'], 2)
                        if free:
                            self.assertIn('experiment', backend.result['operations'])
                            self.assertEqual('repeat' in backend.result['operations']['experiment'], fresh)
                            self.assertTrue((directory / 'private/frozen/research-ledger.jsonl').is_file())
                        else:
                            self.assertNotIn('experiment', backend.result['operations'])
                            self.assertNotIn('starts', tested)
                            for row in tested['episodes']:
                                self.assertNotIn('seed', row)
                                self.assertNotIn('history', row)
                        final = json.loads((directory.parent / (directory.name + '-evaluation') /
                                            'private/result.json').read_text())
                        self.assertEqual(final['policy_sha256'], result['policy_sha256'])
                        self.assertTrue(final['held_out'])
                        self.assertEqual(final['starts']['seeds'], final['starts']['environment_seeds'])
                        self.assertEqual(final['starts']['game'], 'seaquest')
                        if fresh:
                            registry = json.loads((root / '.local/jaxatari/run-registry.json').read_text())
                            first, end = registry['learning_seed_ranges']['toy-classic'][0]
                            self.assertEqual(end - first, broker.FRESH_SEED_BLOCK)
                            usage = json.loads((directory / 'private/learning-starts.json').read_text())
                            self.assertEqual(usage, {'reserved_ranges': [[first, end]], 'issued_starts': 4})
                            self.assertEqual(backend.result['origins'], [first, first + 1])
                            self.assertEqual(tested['starts']['seeds'], [first + 2, first + 3])
                            self.assertEqual(final['starts']['seeds'], [end])
                            self.assertEqual(registry['next_seed'], end + 1)
                        state = maintenance.maintain(directory)
                        self.assertEqual((state['stage'], state['errors']), ('done', []))
                        self.assertTrue((directory / 'private/learning-starts.json.gz').is_file()
                                        or not fresh)
                        self.assertEqual(final['starts']['startup']['noop_native_frames'], None if free else [1, 30])
                        self.assertEqual(final['episodes'][0]['startup_native_frames'], 0 if free else 3)
                        self.assertEqual(final['scoring']['primary_mean'], 2 if free and not fresh else None)
                        if not free:
                            self.assertEqual(final['scoring']['cap_frames'], 108_000)
                            self.assertEqual(final['scoring']['valid_n'], 1)
                            diagnostic = assessments.reserve(
                                {'metric': 'episode_return', 'starts': {'development': 1}},
                                directory, 'toy-diagnostic', python=sys.executable)
                            result = assessments.execute(diagnostic, evaluator=evaluator,
                                                         identity_provider=lambda: dict(identity))
                            self.assertFalse(result['held_out'])
                            self.assertEqual(result['starts']['seeds'], [0])
                            self.assertEqual(result['scoring']['available_case_mean'], 3)
                            self.assertIsNone(result['scoring']['primary_mean'])
                            self.assertEqual(final['scoring']['planned_denominator'], 2)
                            self.assertEqual(final['scoring']['available_case_mean'], 3)

                # A policy is evaluated only on the simulator commit it learned with.
                protocol = {'metric': 'horizon_return', 'frames': 8, 'starts': {'fresh': 1}}
                with patch.object(assessments, 'locked_simulator_commit', return_value='f' * 40), \
                     self.assertRaisesRegex(ValueError, 'simulator commit differs'):
                    assessments.reserve(protocol, directory, 'changed-simulator', python=sys.executable)

                # Issue #21 & #11: (1) one-time panel generation and shared panel reuse,
                # (2) technical failure retry on same panel, (3) zero new seeds on retry,
                # (4) explicit attempt provenance and protected primary result on rerun.
                registry_path = root / '.local/jaxatari/run-registry.json'
                seed_before = json.loads(registry_path.read_text())['next_seed']
                panel_eval = assessments.reserve(
                    {'metric': 'episode_return', 'cap_frames': 800_000, 'starts': {'fresh': 1},
                     'mods': ['early_bear'], 'startup': 'none'},
                    directory, 'toy-panel-retry', python=sys.executable)
                seed_after_reserve = json.loads(registry_path.read_text())['next_seed']
                self.assertEqual(seed_after_reserve, seed_before + 1)
                panel_seeds = json.loads((panel_eval / 'reservation.json').read_text())['evaluation_seeds']
                self.assertEqual(panel_seeds, [seed_before])

                class FlakyEvaluator:
                    def __init__(self):
                        self.calls = 0

                    def evaluate(self, rec, frozen, seeds, output):
                        self.calls += 1
                        if self.calls == 1:
                            raise RuntimeError('transient runner disconnect')
                        output.mkdir()
                        source_code = Path(frozen.path).read_text()
                        rows = [{
                            'seed': s, 'environment_seed': s, 'status': 'completed',
                            'outcome': 'game_over', 'return': 42.0 + self.calls,
                            'decisions': 2, 'native_frames': 8, 'startup_native_frames': 0,
                        } for s in seeds]
                        cfg = rec.contract['evaluation_contract']
                        return score_panel(rows, seeds, metric=cfg['metric'], cap_frames=cfg.get('cap_frames'))

                flaky = FlakyEvaluator()
                with self.assertRaisesRegex(RuntimeError, 'transient runner disconnect'):
                    assessments.execute(panel_eval, evaluator=flaky, identity_provider=lambda: dict(identity))
                self.assertEqual(json.loads(registry_path.read_text())['next_seed'], seed_after_reserve)
                self.assertEqual(json.loads((panel_eval / 'private/status.json').read_text())['state'], 'failed')

                recovered = assessments.execute(panel_eval, evaluator=flaky, identity_provider=lambda: dict(identity))
                self.assertEqual(json.loads(registry_path.read_text())['next_seed'], seed_after_reserve)
                self.assertEqual(recovered['status'], 'completed')
                self.assertEqual(recovered['scoring']['primary_mean'], 44.0)
                self.assertEqual(recovered['starts']['mods'], ['early_bear'])
                self.assertEqual((recovered['attempt'], recovered['attempt_id']), (2, 'attempt-02'))

                with self.assertRaisesRegex(ValueError, 'evaluation already attempted'):
                    assessments.execute(panel_eval, evaluator=flaky, identity_provider=lambda: dict(identity))
                rerun_res = assessments.execute(panel_eval, evaluator=flaky,
                                                identity_provider=lambda: dict(identity), rerun=True)
                self.assertEqual(rerun_res['attempt'], 3)
                # Rerun must not overwrite the declared primary result (44.0).
                reported = json.loads((panel_eval / 'private/result.json').read_text())
                self.assertEqual(reported['scoring']['primary_mean'], 44.0)
                self.assertEqual(reported['attempt'], 2)
                attempts = json.loads((panel_eval / 'private/attempts.json').read_text())
                self.assertEqual([a['state'] for a in attempts], ['failed', 'completed', 'completed'])
                self.assertFalse(attempts[2]['matches_reported_primary_mean'])

                # Predeclared shared panel reuses allocated seeds without advancing next_seed.
                shared_eval = assessments.reserve(
                    {'metric': 'episode_return', 'cap_frames': 800_000,
                     'starts': {'panel': panel_seeds}, 'mods': ['left_igloo']},
                    directory, 'toy-shared-panel', python=sys.executable)
                self.assertEqual(json.loads(registry_path.read_text())['next_seed'], seed_after_reserve)
                shared_res = assessments.execute(shared_eval, evaluator=flaky,
                                                 identity_provider=lambda: dict(identity))
                self.assertTrue(shared_res['held_out'])
                self.assertEqual(shared_res['starts']['seeds'], panel_seeds)
                self.assertEqual(shared_res['starts']['mods'], ['left_igloo'])
                with self.assertRaisesRegex(ValueError, 'already be allocated'):
                    assessments.reserve(
                        {'metric': 'episode_return', 'starts': {'panel': [seed_after_reserve + 10]}},
                        directory, 'toy-unallocated-panel', python=sys.executable)

                # Issue #24: another package executes an unchanged evaluation; incompatible ones do not.
                other = {'path': str(root / 'other-package'), 'manifest_sha256': 'e' * 64}
                other_commit = 'd' * 40
                relaxed = assessments.reserve(
                    {'metric': 'episode_return', 'starts': {'panel': panel_seeds}},
                    directory, 'toy-other-package', python=sys.executable)
                reserved_bytes = (relaxed / 'reservation.json').read_bytes()
                reserved_registry = json.loads(registry_path.read_text())['runs']['toy-other-package']
                self.assertEqual(json.loads(reserved_bytes)['scoring_version'], assessments.SCORING_VERSION)
                with patch.object(assessments, 'SCORING_VERSION', assessments.SCORING_VERSION + 1), \
                     self.assertRaisesRegex(ValueError, 'scores differently'):
                    assessments.execute(relaxed, evaluator=flaky, identity_provider=lambda: dict(identity))
                with patch.object(assessments, 'locked_simulator_commit', return_value='f' * 40), \
                     self.assertRaisesRegex(ValueError, 'simulator commit differs'):
                    assessments.execute(relaxed, evaluator=flaky, identity_provider=lambda: dict(identity))
                with self.assertRaisesRegex(ValueError, 'environment changed'):
                    assessments.execute(relaxed, evaluator=flaky, identity_provider=lambda: {**identity, 'x': 1})
                self.assertEqual(json.loads((relaxed / 'private/status.json').read_text())['state'], 'reserved')
                self.assertFalse((relaxed / 'private/attempts.json').exists())
                with patch.object(assessments, 'qualified_source', return_value=(root, other_commit)), \
                     patch.object(assessments, '_package_identity', return_value=other):
                    relaxed_res = assessments.execute(relaxed, evaluator=flaky,
                        identity_provider=lambda: {**identity, 'files': {'other': 'package'}})
                self.assertEqual(relaxed_res['status'], 'completed')
                self.assertEqual((relaxed / 'reservation.json').read_bytes(), reserved_bytes)
                self.assertEqual({**json.loads(registry_path.read_text())['runs']['toy-other-package'],
                                  'status': 'reserved'}, reserved_registry)
                attempt = json.loads((relaxed / 'private/attempts.json').read_text())[0]
                self.assertEqual(attempt['executed_with'], {
                    'source_commit': other_commit, **other, 'python': str(Path(sys.executable).absolute()),
                    'python_sha256': sha256(Path(sys.executable).read_bytes()).hexdigest()})
                self.assertEqual(json.loads(reserved_bytes)['source_package'], source)
                self.assertNotEqual(attempt['executed_with']['manifest_sha256'], source['manifest_sha256'])

                # The reserved interpreter binds only the reserving package; another package uses its own.
                moved = assessments.reserve(
                    {'metric': 'episode_return', 'starts': {'panel': panel_seeds}},
                    directory, 'toy-other-python', python=sys.executable)
                record = json.loads((moved / 'reservation.json').read_text())
                with patch.object(assessments, '_sha', side_effect=lambda path: 'x' if str(path) == record['python'] else sha256(Path(path).read_bytes()).hexdigest()), \
                     self.assertRaisesRegex(ValueError, 'inputs changed'):
                    assessments.execute(moved, evaluator=flaky, identity_provider=lambda: dict(identity))
                with patch.object(assessments, '_sha', side_effect=lambda path: 'x' if str(path) == record['python'] else sha256(Path(path).read_bytes()).hexdigest()), \
                     patch.object(assessments, 'qualified_source', return_value=(root, other_commit)), \
                     patch.object(assessments, '_package_identity', return_value=other):
                    self.assertEqual(assessments.execute(moved, evaluator=flaky,
                        identity_provider=lambda: dict(identity))['status'], 'completed')

                # Reattaching a remote job dispatched before provenance existed does not attribute it to us.
                legacy = assessments.reserve(
                    {'metric': 'episode_return', 'starts': {'panel': panel_seeds}},
                    directory, 'toy-legacy-reattach', python=sys.executable)
                (legacy / 'attempts/attempt-01').mkdir(parents=True)
                storage.atomic_json(legacy / 'private/attempts.json', [{
                    'attempt': 1, 'attempt_id': 'attempt-01', 'state': 'dispatched',
                    'path': str(legacy / 'attempts/attempt-01')}])
                storage.atomic_json(legacy / 'private/remote.json', {'provider': 'github-actions'})
                with patch.object(assessments, 'qualified_source', return_value=(root, other_commit)), \
                     patch.object(assessments, '_package_identity', return_value=other):
                    assessments.execute(legacy, evaluator=flaky, identity_provider=lambda: dict(identity))
                reattached = json.loads((legacy / 'private/attempts.json').read_text())
                self.assertEqual((len(reattached), reattached[0]['executed_with']), (1, 'unknown'))

                # Issue #22: dynamic persistent queue shared across local and remote/Colab workers.
                from jaxatari_harness.remote import parse_remote_spec
                self.assertEqual(parse_remote_spec('ubuntu-24.04'), ('github-actions', 'ubuntu-24.04'))
                self.assertEqual(parse_remote_spec('github:macos-15'), ('github-actions', 'macos-15'))
                self.assertEqual(parse_remote_spec('colab:cpu'), ('colab', 'cpu'))
                q_eval_1 = assessments.reserve(
                    {'metric': 'episode_return', 'starts': {'panel': panel_seeds}},
                    directory, 'toy-queue-1', python=sys.executable)
                q_eval_2 = assessments.reserve(
                    {'metric': 'episode_return', 'starts': {'panel': panel_seeds}},
                    directory, 'toy-queue-2', python=sys.executable)
                q_file = root / '.runs/_control/evaluation-queue.json'
                q_state = assessments.enqueue([panel_eval, q_eval_1, q_eval_2], status_file=q_file)
                self.assertEqual([Path(c['directory']).name for c in q_state['completed']], ['toy-panel-retry'])
                self.assertEqual([Path(p).name for p in q_state['pending']], ['toy-queue-1', 'toy-queue-2'])
                claimed_remote = assessments.claim_next(worker='remote:ubuntu-24.04', status_file=q_file)
                claimed_local = assessments.claim_next(worker='local', status_file=q_file)
                self.assertEqual(claimed_remote.name, 'toy-queue-1')
                self.assertEqual(claimed_local.name, 'toy-queue-2')
                self.assertIsNone(assessments.claim_next(worker='remote:colab', status_file=q_file))
