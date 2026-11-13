"""Budget charging and one-use Validation claims in the ledger."""
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from jaxatari_harness.contracts import DevelopmentPanels
from jaxatari_harness.foundation_storage import BudgetLedger, storage_contract as storage


class BudgetLedgerTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(storage.shutil, 'disk_usage', return_value=SimpleNamespace(free=2 * storage.GiB)))

    def test_failed_requests_keep_their_charge_and_validation_is_used_once(self):
        ledger = BudgetLedger(self.root / 'ledger.sqlite', 100,
                              limits=dict(storage.profile(100_000), ledger_reservations=3))
        self.addCleanup(ledger.close)
        one = ledger.reserve(12, 'first')
        ledger.settle(one, 8)
        self.assertEqual(ledger.totals(), {'charged_native_frames': 8, 'completed_native_frames': 8,
                                           'execution_observed_native_frames': 8})
        two = ledger.reserve(16, 'second')
        ledger.settle(two, 4, failed=True)
        # A failed request is charged its whole reservation; executed frames stay visible.
        self.assertEqual(ledger.totals(), {'charged_native_frames': 24, 'completed_native_frames': 12,
                                           'execution_observed_native_frames': 12})
        ledger.settle(two, 4, failed=True)
        with self.assertRaisesRegex(ValueError, 'conflicting'):
            ledger.settle(two, 3, failed=True)
        with self.assertRaisesRegex(ValueError, 'budget exhausted'):
            ledger.reserve(77, 'over-budget')
        ledger.reserve(1, 'third')
        with self.assertRaisesRegex(storage.StorageQuotaError, 'reservation count'):
            ledger.reserve(1, 'fourth')
        config = {'train': [0], 'validation': [[1], [2]]}
        make_folds = lambda: DevelopmentPanels(config)
        folds = make_folds()
        ledger.restore_folds(folds)
        ledger.claim_fold(folds, 'validation', request='claim')
        restored = make_folds()
        ledger.restore_folds(restored)
        self.assertEqual(restored.used['validation'], 1)
        self.assertEqual(ledger.claim_fold(restored, 'validation', request='next').seeds, (2,))
        with self.assertRaisesRegex(ValueError, 'no unused'):
            ledger.claim_fold(restored, 'validation', request='retry')
        changed = DevelopmentPanels({'train': [0, 3], 'validation': [[4], [5]]})
        with self.assertRaisesRegex(ValueError, "changes the development fold"):
            ledger.restore_folds(changed)


if __name__ == '__main__':
    unittest.main()
