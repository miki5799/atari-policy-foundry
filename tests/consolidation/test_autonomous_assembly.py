from method_fixtures import recipe as resolve
"""Both real assemblies with synthetic learner/environment/final evaluator only."""
from pathlib import Path
import tempfile
import unittest
import json
from test_shared_broker import ToyRuntime, Policy
from jaxatari_harness.autonomous import AutonomousRun, LearnerOutcome
from jaxatari_harness.execution import execute
SOURCE = 'class Policy:\n    def act(self, observation): return 1\n'

class Backend:

    def prepare(self, recipe, capsule, private):
        pass

    def run(self, recipe, capsule, private, broker):
        (capsule / 'policy.py').write_text(SOURCE)
        if broker.protected_folds:
            for fold in broker.profile['completion']['required_folds']:
                broker.public_dispatch({'op': 'evaluate', 'fold': fold, 'source': SOURCE, 'max_decisions': 1}, fold)
        else:
            sid = broker.public_dispatch({'op': 'experiment', 'method': 'open'}, 'open')['session']
            broker.public_dispatch({'op': 'experiment', 'method': 'reset', 'session': sid, 'seed': 0}, 'reset')
            broker.public_dispatch({'op': 'experiment', 'method': 'steps', 'session': sid, 'actions': [1]}, 'steps')
        for artifact in broker.profile['completion']['required_artifacts']:
            (capsule / artifact).write_text('Synthetic changed research artifact')
        if broker.profile['completion']['stop_certificate'] == 'conditional':
            (capsule / 'STOP.json').write_text(json.dumps({'decision': 'stop', 'reason': 'Fixture reason. ' * 10, 'unresolved_high_value_uncertainties': [], 'candidate_experiments': []}))
        return LearnerOutcome(0, False)

class Evaluator:

    def evaluate(self, recipe, policy, seeds, output):
        assert Path(policy.path).is_file()
        return {'synthetic': True, 'panel_size': len(seeds)}

class Assembly(unittest.TestCase):

    def test_registered_profiles_use_one_broker_freeze_and_lifecycle(self):
        with tempfile.TemporaryDirectory() as temporary:
            for family in ('a2', 'v412', 'v414', 'v4'):
                recipe = resolve(family, model='fixture', reasoning_effort='fixture')
                run = AutonomousRun(Path(temporary) / family, Backend(), Evaluator(), range(100, 120), runtime=ToyRuntime(), policy_factory=Policy, identity_provider=lambda: {'synthetic': True, 'upstream_commit': recipe.as_dict()['profile'].get('upstream_commit')})
                result = execute(recipe, run)
                self.assertTrue(result['synthetic'])
                for name in recipe.as_dict()['profile'].get('frozen_research_artifacts', []):
                    if (run.capsule / name).is_file():
                        self.assertEqual((run.frozen / name).read_bytes(), (run.capsule / name).read_bytes())
                record = json.loads((run.private / 'result.json').read_text())
                self.assertEqual(record['recipe_sha256'], recipe.sha256)
                self.assertTrue(run.broker_closed)
                expected = 32 if run.broker.protected_folds else 4
                self.assertEqual(run.budget['charged_native_frames'], expected)
                self.assertEqual(run.frozen_policy.format, recipe.as_dict()['profile']['policy_format'])

    def test_freeze_budget_includes_close_time_settlement(self):
        from unittest.mock import patch
        from jaxatari_harness.broker import Broker
        original = Broker.close

        def settle_on_close(broker):
            original(broker)
            broker.charged_frames += 4
            broker.completed_frames += 4
        with tempfile.TemporaryDirectory() as temporary:
            recipe = resolve('v412', model='fixture', reasoning_effort='fixture', game='frostbite')
            run = AutonomousRun(Path(temporary) / 'late', Backend(), Evaluator(), range(100, 120), runtime=ToyRuntime(), policy_factory=Policy, identity_provider=lambda: {'synthetic': True})
            with patch.object(Broker, 'close', settle_on_close):
                execute(recipe, run)
            self.assertEqual(run.budget['charged_native_frames'], 8)

    def test_declared_completion_gate_prevents_final_evaluation(self):
        from jaxatari_harness.contracts import CompletionError

        class NoFolds(Backend):

            def run(self, recipe, capsule, private, broker):
                (capsule / 'policy.py').write_text(SOURCE)
                return LearnerOutcome(0, False)

        class NoFinal:

            def evaluate(self, *args):
                raise AssertionError('final evaluation must not start')
        with tempfile.TemporaryDirectory() as temporary:
            recipe = resolve('a2', model='fixture', reasoning_effort='fixture', game='frostbite')
            run = AutonomousRun(Path(temporary) / 'missing-folds', NoFolds(), NoFinal(), range(100, 120), runtime=ToyRuntime(), policy_factory=Policy, identity_provider=lambda: {'synthetic': True})
            with self.assertRaisesRegex(CompletionError, 'validation-a'):
                execute(recipe, run)
            self.assertFalse((run.private / 'frozen').exists())
            failure = json.loads((run.private / 'failure.json').read_text())
            self.assertEqual(failure['phase'], 'freeze')

    def test_classic_upstream_gate_and_post_final_limitation_contract(self):
        recipe = resolve('v4', model='fixture', reasoning_effort='fixture', game='frostbite')
        with tempfile.TemporaryDirectory() as temporary:
            bad = AutonomousRun(Path(temporary) / 'wrong', Backend(), Evaluator(), range(100, 120), runtime=ToyRuntime(), policy_factory=Policy, identity_provider=lambda: {'upstream_commit': 'wrong'})
            with self.assertRaisesRegex(ValueError, 'simulator commit'):
                execute(recipe, bad)
            self.assertIsNone(bad.broker)
            identity = {'upstream_commit': recipe.as_dict()['profile']['upstream_commit']}

            class Drift(Evaluator):

                def evaluate(self, *args):
                    result = super().evaluate(*args)
                    identity['changed'] = True
                    return result
            run = AutonomousRun(Path(temporary) / 'drift', Backend(), Drift(), range(100, 120), runtime=ToyRuntime(), policy_factory=Policy, identity_provider=lambda: dict(identity))
            result = execute(recipe, run)
            self.assertEqual(result['status'], 'completed_with_limitations')
            self.assertFalse(result['runtime_and_policy_unchanged'])
