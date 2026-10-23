"""Real writer receipt/parent admission fixtures; no runtime or run execution."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from jaxatari_harness import native_archival as lifecycle
from jaxatari_harness import storage


class NativeCompressionSuccessTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        base = Path(self.temporary.name).resolve()
        self.parent = base / 'kingkong' / 'fixture-search'
        self.context = base / 'neutral' / 'fixture-context'
        self.parent.mkdir(parents=True)
        self.context.mkdir(parents=True)
        code = 'def act(observation):\n    return 0\n'
        candidate = hashlib.sha256(code.encode()).hexdigest()
        (self.context / 'received_source.py').write_text(code)
        self.slot = dict(slot=1, attempt_status='completed', policy_status='not_checked',
                         code=code, candidate_sha=candidate)
        self.receipt = dict(slot_record=self.slot.copy(), study_plan_sha256='1' * 64,
            consumed_slot=dict(slot=1, consumed=True, receipt_id='fixture-search:slot:1',
                               run_directory=str(self.context), study_plan_sha256='1' * 64),
            suspended=False, observed_tool_operation=None,
            generation=dict(attempt_status='completed', submission_status='source_received',
                code=code, candidate_sha=candidate, capture_complete=True, exit_code=0, stop_reason='natural_exit'),
            syntax=dict(status='syntax_valid', policy_status='not_checked', candidate_sha=candidate))
        self.receipt_path = self.context / 'receipt.json'
        self.admission = self.parent / 'admission-slot-1.json'
        self.state = self.parent / 'search-state.json'
        self.put(self.parent / 'plan.json', dict(run_root=str(self.parent), search_id=self.parent.name,
            study_plan_sha256='1' * 64, plan_sha256='2' * 64))
        self.put(self.admission, dict(candidate_sha=candidate, policy_status='valid',
                                     admission_status='admitted', failure_stage=None))
        self.put(self.state, dict(plan_sha256='2' * 64, phase='finished',
                                 records=[{**self.slot, 'policy_status': 'valid'}]))
        self.contexts = [dict(path=str(self.context), slot=1,
                             archive_path=str(self.parent / 'generations' / self.context.name))]

    @staticmethod
    def put(path, value):
        path.write_text(json.dumps(value))

    def proof(self):
        self.put(self.receipt_path, self.receipt)
        return dict(accepted=True, result_path=str(self.receipt_path), logical_sha256=lifecycle.digest(self.receipt_path),
                    parent_admission=dict(path=str(self.admission), sha256=lifecycle.digest(self.admission)),
                    parent_search_state=dict(path=str(self.state), sha256=lifecycle.digest(self.state)))

    def check(self, proof=None):
        lifecycle._success(proof or self.proof(), self.receipt_path, self.contexts, run_root=self.parent)

    def test_real_not_checked_receipt_accepts_hash_bound_valid_parent_without_rewrite(self):
        proof = self.proof()
        original = self.receipt_path.read_bytes()
        self.check(proof)
        self.assertEqual(self.receipt_path.read_bytes(), original)

    def test_other_parent_or_changed_hash_is_rejected(self):
        proof = self.proof()
        proof['parent_admission']['path'] = str(self.parent.parent / 'another-search' / self.admission.name)
        with self.assertRaisesRegex(storage.StorageError, 'actual parent'):
            self.check(proof)
        proof = self.proof()
        proof['parent_search_state']['sha256'] = '0' * 64
        with self.assertRaisesRegex(storage.StorageError, 'hash-bound'):
            self.check(proof)

    def test_invalid_or_different_candidate_admission_is_rejected(self):
        admission = json.loads(self.admission.read_text())
        for changes in (dict(candidate_sha='0' * 64), dict(policy_status='interface_error'),
                        dict(admission_status='unresolved'), dict(failure_stage='close')):
            with self.subTest(changes=changes):
                self.put(self.admission, {**admission, **changes})
                with self.assertRaisesRegex(storage.StorageError, 'accepted successful'):
                    self.check()

    def test_failed_suspended_wrong_slot_or_parent_state_is_rejected(self):
        original_state = self.state.read_text()
        original_source = (self.context / 'received_source.py').read_text()
        for change in ('failed', 'suspended', 'slot', 'parent_state', 'received_source'):
            with self.subTest(change=change):
                self.state.write_text(original_state)
                (self.context / 'received_source.py').write_text(original_source)
                receipt = json.loads(json.dumps(self.receipt))
                if change == 'failed':
                    receipt['slot_record']['attempt_status'] = 'aborted'
                elif change == 'suspended':
                    receipt['suspended'] = True
                elif change == 'slot':
                    receipt['consumed_slot']['receipt_id'] = 'another-search:slot:1'
                elif change == 'parent_state':
                    self.put(self.state, dict(plan_sha256='0' * 64, records=[{**self.slot, 'policy_status': 'valid'}]))
                else:
                    (self.context / 'received_source.py').write_text('different source')
                original, self.receipt = self.receipt, receipt
                try:
                    with self.assertRaisesRegex(storage.StorageError, 'accepted successful'):
                        self.check()
                finally:
                    self.receipt = original


if __name__ == '__main__':
    unittest.main()
