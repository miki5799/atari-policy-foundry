from method_fixtures import recipe as resolve
"""Enforced journal uses actual common broker measurements, without games."""
import hashlib
import json
from pathlib import Path
import tempfile
import time
import unittest
from jaxatari_harness.broker import Broker
from jaxatari_harness.capabilities.experiments import ExperimentError
from jaxatari_harness.recipes import ResolvedRecipe, canonical
from test_shared_broker import ToyRuntime, Policy
from test_journal_port import POLICY

class JournalIntegration(unittest.TestCase):

    def test_real_measurements_receipts_acceptance_and_closure(self):
        data = resolve('opencode-native', model='fixture', reasoning_effort='fixture', game='frostbite').as_dict()
        data['profile']['journal_contract'] = 'opencode-reimagined-v1'
        recipe = ResolvedRecipe(canonical(data))
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            broker = Broker(recipe, root / 'capsule', root / 'private', time.time() + 60, runtime=ToyRuntime(), policy_factory=Policy)
            try:
                call = broker.public_dispatch
                token = call(dict(op='research', method='declare', hypothesis='claim', prediction='prediction', test='test'), 'claim')['id']
                first = call(dict(op='evaluate', source=POLICY, fold='model-validation', max_decisions=1), 'validation')
                receipt = first.pop('research_receipt')
                row = broker.journal.receipts[receipt]
                self.assertEqual(row['result_sha256'], hashlib.sha256(json.dumps(first, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest())
                call(dict(op='research', method='result', id=token, observed='observed', revision='revised', evidence_refs=[receipt]), 'result')
                call(dict(op='evaluate', source=POLICY, fold='promotion', max_decisions=1), 'promotion')
                accepted = call(dict(op='research', method='submit', source=POLICY, rationale='selected', unresolved=[], next_experiments=[]), 'submit')
                self.assertEqual(accepted['policy_sha256'], hashlib.sha256(POLICY.encode()).hexdigest())
                self.assertEqual(broker.journal.accepted_policy.source, POLICY.encode())
                self.assertTrue(broker.journal.accepted_event.is_set())
                with self.assertRaises(ExperimentError):
                    call({'op': 'status'}, 'closed')
                with self.assertRaises(ExperimentError):
                    call(dict(op='research', method='declare', hypothesis='later', prediction='later', test='later'), 'later')
                self.assertIsNotNone(call(dict(op='research', method='context'), 'context')['accepted'])
                self.assertEqual(broker.charged_frames, 32)
            finally:
                broker.close()

    def test_lifecycle_freezes_accepted_bytes_and_labels_unaccepted_fallback(self):
        from jaxatari_harness.autonomous import AutonomousRun, LearnerOutcome
        from jaxatari_harness.execution import execute
        from test_autonomous_assembly import Evaluator

        class Learner:

            def __init__(self, accept):
                self.accept = accept

            def prepare(self, *args):
                pass

            def run(self, recipe, capsule, private, broker):
                (capsule / 'policy.py').write_text(POLICY)
                if self.accept:
                    call = broker.public_dispatch
                    token = call(dict(op='research', method='declare', hypothesis='claim', prediction='prediction', test='test'), 'claim')['id']
                    result = call(dict(op='evaluate', source=POLICY, fold='model-validation', max_decisions=1), 'validation')
                    call(dict(op='research', method='result', id=token, observed='observed', revision='revised', evidence_refs=[result['research_receipt']]), 'result')
                    call(dict(op='evaluate', source=POLICY, fold='promotion', max_decisions=1), 'promotion')
                    call(dict(op='research', method='submit', source=POLICY, rationale='selected', unresolved=[], next_experiments=[]), 'submit')
                    (capsule / 'policy.py').write_text('# mutable file must not be selected')
                return LearnerOutcome(17, False)
        from jaxatari_harness.backends.opencode.contracts import bridge_contract, validate_broker_contract
        with tempfile.TemporaryDirectory() as temporary:
            for profile in ('opencode-journal', 'opencode-journal-full', 'opencode-journal-compact'):
                recipe = resolve(profile, model='fixture', reasoning_effort='fixture')
                data = recipe.as_dict()
                for accept in (True, False):
                    run = AutonomousRun(Path(temporary) / (profile + str(accept)), Learner(accept), Evaluator(), range(100, 120), runtime=ToyRuntime(), policy_factory=Policy, identity_provider=lambda: {'upstream_commit': data['profile']['upstream_commit']})
                    result = execute(recipe, run)
                    options = data['profile']['backend_options']
                    validate_broker_contract(bridge_contract(options['bridge_contract']), run.broker, context_profile=options['context_profile'])
                    self.assertEqual((run.frozen / 'policy.py').read_bytes(), POLICY.encode())
                    self.assertEqual(result['research_contract']['status'], 'accepted' if accept else 'not_accepted')
                    self.assertEqual(result['research_contract']['evaluation_role'], 'confirmatory_for_accepted_artifact' if accept else 'descriptive_contract_failure')
                    if not accept:
                        self.assertEqual(result['status'], 'completed_with_limitations')
                    self.assertEqual((run.frozen / 'research-ledger.jsonl').is_file(), accept)
                    self.assertEqual((run.frozen / 'accepted-submission.json').is_file(), accept)
