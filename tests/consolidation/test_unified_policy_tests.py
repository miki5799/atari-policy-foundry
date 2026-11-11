"""One real learning/test/freeze/evaluation path, with synthetic simulation only."""
from contextlib import closing
from copy import deepcopy
from hashlib import sha256
import json
import sqlite3
from pathlib import Path
import tempfile
import time
from threading import Event
import unittest

from jaxatari_harness.autonomous import AutonomousRun, LearnerOutcome
from jaxatari_harness.broker import Broker
from jaxatari_harness.capabilities.experiments import ExperimentError
from jaxatari_harness.configuration import compile_run, validate_evaluation
from jaxatari_harness.execution import execute
from jaxatari_harness.evaluation import final_episode, summarize
from jaxatari_harness.recipes import ResolvedRecipe, canonical
from jaxatari_harness.scoring import score_panel
from jaxatari_harness.capabilities.information import InformationBoundary, contract
from test_shared_broker import Policy, ToyRuntime

SOURCE = 'class Policy:\n    def act(self, observation): return 1\n'


class NaturalRuntime(ToyRuntime):
    def __init__(self, *args, **kwargs):
        super().__init__()
        self.max_decisions = kwargs.get('max_decisions', 100)
    def step(self, action):
        self.index += 1
        self.total_native_frames += 4
        natural = self.index == 3
        horizon = self.max_decisions is not None and self.index >= self.max_decisions and not natural
        return dict(observation={'episode_step': self.index, 'objects': []}, reward=action,
                    terminated=natural, truncated=horizon,
                    termination_reason='game_over' if natural else 'decision_guard' if horizon else None,
                    native_frames=4, episode_native_frames=self.index * 4)
    def fork(self):
        return NaturalRuntime()


class UnifiedPolicyTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.recipe = compile_run({'task': {'game': 'frostbite'}, 'workflow': {'validation': 'none'}})

    def broker(self):
        root = self.root / str(len(list(self.root.iterdir())))
        b = Broker(self.recipe, root/'capsule', root/'private', time.time()+60,
                   runtime=NaturalRuntime(), policy_factory=Policy)
        self.addCleanup(b.close)
        return b

    def test_sync_async_share_source_accounting_scoring_and_persisted_results(self):
        b = self.broker()
        request = {'source': SOURCE, 'seeds': [0], 'max_decisions': 2}
        sync = b.public_dispatch({'op': 'evaluate', **request}, 'sync')
        result = b.public_dispatch({'op': 'evaluation', 'method': 'submit', **request}, 'async')
        token = result['job']
        while token in b.evaluations.jobs:
            b.evaluations.pump()
            time.sleep(.001)
        asynchronous = b.evaluations.result(token)
        for field in ('scoring', 'policy_sha256'):
            self.assertEqual(sync[field], asynchronous[field])
        self.assertEqual(sync['scoring']['primary_mean'], 2)
        self.assertEqual(b.charged_frames, 16)
        self.assertEqual(b.evaluations.jobs, {})
        # More than the former 32-result limit, with old IDs still available.
        for n in range(33):
            b.evaluate(request, 'extra-'+str(n))
        self.assertEqual(b.evaluations.result(token)['policy_sha256'], sha256(SOURCE.encode()).hexdigest())
        self.assertEqual(b.experiments.db.execute('SELECT count(*) FROM evaluations').fetchone()[0], 35)
        b.close()
        with self.assertRaisesRegex(Exception, 'deadline'):
            b.evaluations.submit(request, 'after-close')

    def test_submission_stops_an_active_job_and_freezes_exact_source_after_accounting(self):
        entered, release = Event(), Event()
        observed_sources = []
        active = {}

        class BlockingPolicy(Policy):
            def __init__(self, source):
                observed_sources.append(source)

            def act(self, observation):
                if observation['episode_step'] == 64:
                    entered.set()
                    if not release.wait(3):
                        raise RuntimeError('synthetic worker did not receive release')
                return 1

        class Backend:
            def prepare(self, recipe, capsule, private):
                pass

            def run(self, recipe, capsule, private, broker):
                saved = capsule/'policy.py'
                saved.write_bytes(SOURCE.encode())
                source = saved.read_bytes().decode()
                reply = broker.public_dispatch({'op':'evaluation', 'method':'submit', 'source':source,
                    'seeds':[0, 1], 'max_decisions':100, 'workers':1}, 'active')
                active['id'] = reply['job']
                saved.write_text('later policy')
                deadline = time.monotonic() + 3
                try:
                    while not entered.is_set() and time.monotonic() < deadline:
                        broker.poll_once()
                        time.sleep(.001)
                    if not entered.is_set():
                        raise RuntimeError('synthetic worker did not reach the cancellation boundary')
                    active['prefix'] = broker.evaluations.result(reply['job'])['episodes'][0]
                    saved.write_bytes(SOURCE.encode())
                    rid = 'f' * 32
                    (broker.mailbox/'requests'/(rid+'.json')).write_text('{"op":"finish"}')
                    broker.poll_once()
                    active['reply'] = json.loads((broker.mailbox/'responses'/(rid+'.json')).read_text())
                    try:
                        broker.public_dispatch({'op':'evaluate','source':SOURCE}, 'too-late')
                    except ExperimentError:
                        active['new_work_rejected'] = True
                    if (private/'frozen').exists():
                        raise RuntimeError('published frozen policy before learning close')
                    saved.write_text('changed after submission')
                    return LearnerOutcome(-15, False)
                finally:
                    release.set()

        identity = {'upstream_commit': self.recipe.as_dict()['profile'].get('upstream_commit')}
        run = AutonomousRun(self.root/'run', Backend(), runtime=ToyRuntime(),
                            policy_factory=BlockingPolicy, identity_provider=lambda: deepcopy(identity))
        result = execute(self.recipe, run)
        self.assertEqual(result['learner_status'], 'submitted')
        self.assertEqual(active['reply'], {'ok':True, 'result':{'status':'submitted'}})
        self.assertTrue(active['new_work_rejected'])
        self.assertEqual(active['prefix']['native_frames'], 256)
        self.assertEqual(run.budget['completed_native_frames'], 256)
        self.assertEqual(run.budget['charged_native_frames'], 256)
        self.assertEqual(observed_sources, [SOURCE, SOURCE, SOURCE])
        self.assertEqual(Path(run.frozen_policy.path).read_bytes(), SOURCE.encode())
        with closing(sqlite3.connect(run.private/'public-history.sqlite')) as db:
            body = db.execute('SELECT body FROM evaluations WHERE id=?', (active['id'],)).fetchone()[0]
            rows = db.execute('SELECT count(*) FROM history').fetchone()[0]
        settled = json.loads(body)
        self.assertEqual(rows, 65)
        self.assertEqual(settled['status'], 'cancelled')
        self.assertEqual(settled['episodes'][0]['observed_prefix_return'], 64)
        self.assertIsNone(settled['scoring']['primary_mean'])

    def test_budget_stop_uses_only_last_saved_source_and_technical_failure_preserves_intermediate(self):
        class SelectedPolicy(Policy):
            def __init__(self, source):
                compile(source, '<selected policy>', 'exec')

        class Backend:
            def __init__(self, saved, deadline):
                self.saved, self.deadline = saved, deadline

            def prepare(self, recipe, capsule, private):
                pass

            def run(self, recipe, capsule, private, broker):
                broker.public_dispatch({'op':'evaluate', 'source':SOURCE, 'seeds':[0],
                                        'max_decisions':2}, 'earlier-good-result')
                path = capsule/'policy.py'
                if self.saved is None:
                    path.unlink(missing_ok=True)
                else:
                    path.write_text(self.saved)
                return LearnerOutcome(-15, self.deadline)

        identity = {'upstream_commit': self.recipe.as_dict()['profile'].get('upstream_commit')}
        last = SOURCE + '\n# last saved edit\n'
        for label, source in [('last', last), ('invalid', 'not python!'), ('missing', None)]:
            run = AutonomousRun(self.root/label, Backend(source, True), runtime=NaturalRuntime(),
                                policy_factory=SelectedPolicy, identity_provider=lambda: deepcopy(identity))
            result = execute(self.recipe, run)
            if source == last:
                self.assertEqual(Path(run.frozen_policy.path).read_text(), last)
            else:
                self.assertEqual(result['policy_status'], 'no_evaluable_policy')
                self.assertFalse((run.private/'frozen').exists())

        run = AutonomousRun(self.root/'technical', Backend(last, False), runtime=NaturalRuntime(),
                            policy_factory=SelectedPolicy, identity_provider=lambda: deepcopy(identity))
        with self.assertRaisesRegex(RuntimeError, 'unsuccessfully'):
            execute(self.recipe, run)
        self.assertFalse((run.private/'frozen').exists())
        self.assertEqual((run.capsule/'policy.py').read_text(), last)
        self.assertEqual(run.budget['completed_native_frames'], 8)

    def test_learning_freeze_and_independent_objectives(self):
        tested = {}
        class Backend:
            def prepare(self, recipe, capsule, private): pass
            def run(self, recipe, capsule, private, broker):
                (capsule/'policy.py').write_text(SOURCE)
                tested.update(broker.public_dispatch({'op':'evaluate', 'source':SOURCE,
                    'seeds':[0], 'max_decisions':2}, 'learn'))
                return LearnerOutcome(0, False)
        identity = {'synthetic': True, 'upstream_commit': self.recipe.as_dict()['profile'].get('upstream_commit')}
        run = AutonomousRun(self.root/'run', Backend(), runtime=NaturalRuntime(),
                            policy_factory=Policy, identity_provider=lambda: deepcopy(identity))
        learning = execute(self.recipe, run)
        self.assertEqual(learning['evaluation'], 'separate')
        frozen = run.frozen_policy
        self.assertEqual(frozen.sha256, tested['policy_sha256'])
        (run.capsule/'policy.py').write_text('changed after freeze')
        source = Path(frozen.path).read_text()
        self.assertEqual(source, SOURCE)
        self.assertTrue(run.broker_closed)
        for metric, frames, expected in [('horizon_return',8,2), ('episode_return',None,3)]:
            config = validate_evaluation({'metric':metric, **({'frames':frames} if frames else {})})
            data = self.recipe.as_dict()
            data['profile'].update(evaluation_contract=config, final_max_decisions=frames//4 if frames else None)
            recipe = ResolvedRecipe(canonical(data))
            row = final_episode(recipe, source, 100, self.root/(metric+'.json'),
                runtime_factory=NaturalRuntime, policy_factory=lambda source, **kwargs: Policy(source))
            result = summarize([row], profile=data['profile'], expected_seeds=[100])
            self.assertEqual(result['scoring']['primary_mean'], expected)
            incomplete = summarize([row], profile=data['profile'], expected_seeds=[100,101])
            self.assertIsNone(incomplete['scoring']['primary_mean'])
        horizon = dict(seed=1,status='completed',outcome='decision_guard',decisions=2,native_frames=8,**{'return':2})
        self.assertIsNone(score_panel([horizon],[1],metric='episode_return')['scoring']['primary_mean'])
        with self.assertRaises(ValueError): validate_evaluation({'frames':8})
        with self.assertRaises(ValueError): validate_evaluation({'metric':'episode_return','frames':8})
        self.assertIsNone(self.recipe.as_dict()['run']['evaluation'])

    def test_information_projection_keeps_returns_and_history_private(self):
        b = self.broker()
        result = b.evaluate({'source':SOURCE,'seeds':[0,1],'max_decisions':2},'projection')
        folds = {'exploration':[0,1],'validation-a':[[2,3,4,5]],'validation-b':[[6,7,8,9]]}
        request = {'op':'evaluate','source':SOURCE,'max_decisions':2}
        for arm in ('blind','scalar','trajectory'):
            boundary = InformationBoundary(contract(arm),folds,100000)
            if arm == 'blind': boundary.blind_requests['projection'] = ('exploration',result['policy_sha256'])
            public = boundary.project(b, request, {'ok':True,'result':result}, request_id='projection')
            self.assertTrue(public['ok'])
            encoded = json.dumps(public)
            if arm == 'blind':
                self.assertNotIn('"return"',encoded)
                self.assertNotIn('history',encoded)
            elif arm == 'scalar':
                self.assertIn('"return"',encoded)
                self.assertNotIn('history',encoded)
            else:
                self.assertIn('history',encoded)
