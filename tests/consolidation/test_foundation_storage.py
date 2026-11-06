"""Foundation storage boundaries, with only temporary SQLite/stdlib fixtures."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import secrets
import sqlite3
import subprocess
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zlib

from jaxatari_harness.contracts import DevelopmentPanels
from jaxatari_harness.foundation_storage import (
    BudgetLedger, DurableState, HistoryError, PublicHistory, storage_contract as storage,
)


SOURCE = 'fd486b4123f311013165729f5a72da6d80f045a0'
JOURNAL_RUNTIME = '9e4afc0452305f2cf712a25a36833309c4c8a6ac'
PREFIX = 'research/jaxatari/scaffolds/common/'
ROOT = Path(__file__).resolve().parents[2]


def source(name, commit=SOURCE):
    return subprocess.check_output(['git', 'show', commit + ':' + PREFIX + name], cwd=ROOT)


def fixture_limits(**changes):
    # Small private test limits are not a new admitted production profile.
    limits = dict(storage.profile(100_000), response_raw_bytes=4096,
                  checkpoint_bytes=65536, database_bytes=128 * storage.MiB,
                  receipt_bytes=1024 * 1024)
    limits.update(changes)
    return limits


class StorageFixture:
    def __init__(self, private, *, limits=None, identity=None):
        self.private = Path(private)
        self.limits = fixture_limits() if limits is None else limits
        self.history = PublicHistory(private, storage_contract=self.limits)
        self.ledger = BudgetLedger(self.private / 'budget-ledger.sqlite', 100_000, limits=self.limits)
        self.lock = threading.RLock()
        self.extra = {}
        self.lock_observations = []
        self.durable = DurableState(
            private=private, storage_contract=self.limits,
            identity={'runtime': 'stdlib-fixture'} if identity is None else identity,
            connection=self.history.db, ledger=self.ledger, budget_lock=self.lock,
            snapshot=self.snapshot, accounting=self.history)

    def snapshot(self):
        self.lock_observations.append((self.lock._is_owned(), self.ledger.lock._is_owned()))
        return dict(deadline=1234, frame_budget=100_000, pause_state=None,
                    development_seeds=(0, 1), runtime_frames=0, runtime_decisions=0,
                    sessions={}, checkpoints={}, branches=self.history.branches,
                    max_history_bytes=self.history.MAX_HISTORY_BYTES, jobs=[],
                    **{key: getattr(self.history, key) for key in PublicHistory.ACCOUNTING_KEYS},
                    **self.extra)

    def apply_history(self, state):
        self.history.branches = state['branches']
        for key in PublicHistory.ACCOUNTING_KEYS:
            setattr(self.history, key, state[key])

    def close(self):
        self.history.close(commit=False)
        self.ledger.close()


class FoundationStorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = self.enterContext(tempfile.TemporaryDirectory())
        self.root = Path(self.temp)
        self.enterContext(patch.object(storage.shutil, 'disk_usage', return_value=SimpleNamespace(free=2 * storage.GiB)))

    def fixture(self, name='private', **kwargs):
        fixture = StorageFixture(self.root / name, **kwargs)
        self.addCleanup(fixture.close)
        return fixture

    def test_exact_source_quota_codec_and_ledger_extraction(self):
        package = ROOT / 'src/jaxatari_harness/foundation_storage'
        # Current search adds one explicit quota profile; old codec/defaults stay exact.
        old = ast.parse(source('storage_contract.py'))
        new = ast.parse((package / 'storage_contract.py').read_text())
        definitions = lambda tree: {n.name: ast.dump(n, include_attributes=False)
                                   for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
        for name, definition in definitions(old).items():
            if name not in ('validate', 'profile'):
                self.assertEqual(definition, definitions(new)[name], name)
        search = storage.search_baseline_profile(200_000)
        self.assertEqual(storage.validate(search, 200_000), search)
        self.assertEqual(search['database_bytes'], 3 * storage.GiB)
        with self.assertRaises(ValueError):
            storage.search_baseline_profile(100_000)
        with self.assertRaises(ValueError):
            storage.validate(dict(search, history_bytes=1), 200_000)
        for name in ('storage_contract.py', 'durable_broker.py'):
            self.assertEqual(source(name), source(name, JOURNAL_RUNTIME))
        original = ast.parse(source('durable_broker.py'))
        port = ast.parse((package / 'ledger.py').read_text())
        classes = lambda tree: {n.name: ast.dump(n, include_attributes=False)
                                for n in tree.body if isinstance(n, ast.ClassDef)}
        for name in ('Reservation', 'BudgetLedger'):
            self.assertEqual(classes(original)[name], classes(port)[name])
        pilot = storage.profile(100_000)
        self.assertEqual(pilot['history_bytes'], 512 * storage.MiB)
        self.assertEqual(pilot['database_bytes'], 3 * storage.GiB)
        self.assertEqual(storage.profile(100_001)['database_bytes'], 12 * storage.GiB)
        self.assertEqual(storage.identity(pilot), '5a12a4292f75d2adfb683855196ad30f331a13bd19d1b423aa86e6e8938086c6')
        for invalid in (True, 0, -1):
            with self.assertRaises(ValueError):
                storage.profile(invalid)
        with self.assertRaises(ValueError):
            storage.validate(dict(pilot, receipts=1), 100_000)
        self.assertGreater(storage.profile(20_000_000)['database_bytes'], storage.profile(1_000_000)['database_bytes'])
        value = {'finite': [None, 2, 'ü'], 'nested': {'ok': True}}
        encoded = storage.encode(value, 1000)
        self.assertEqual(storage.decode(encoded), value)
        self.assertEqual(storage.decode(json.dumps(value)), value)
        self.assertLessEqual(len(encoded), storage.encoded_bound(1000))
        with self.assertRaises(storage.StorageQuotaError):
            storage.encode(value, 1)
        with self.assertRaises(ValueError):
            storage.encode({'bad': float('nan')}, 1000)
        with self.assertRaisesRegex(ValueError, 'encoding'):
            storage.decode(b'not-a-selected-codec')

    def test_physical_database_and_disk_reserves(self):
        private = self.root / 'disk'
        private.mkdir()
        for name in ('public-history.sqlite', 'budget-ledger.sqlite-wal', 'public-history.sqlite-journal'):
            (private / name).write_bytes(b'x' * 7)
        self.assertEqual(storage.database_size(private), 21)
        limits = fixture_limits()
        storage.ensure_database_capacity(private, limits, startup=True)
        with patch.object(storage.shutil, 'disk_usage', return_value=SimpleNamespace(free=1)):
            with self.assertRaisesRegex(storage.StorageQuotaError, 'free disk'):
                storage.ensure_database_capacity(private, limits)
        with self.assertRaisesRegex(storage.StorageQuotaError, 'physical broker database'):
            storage.ensure_database_capacity(private, dict(limits, database_bytes=20))

    def test_ledger_prefix_failed_charge_and_committed_fold_claims(self):
        ledger = BudgetLedger(self.root / 'ledger.sqlite', 100, limits=fixture_limits(ledger_reservations=3))
        self.addCleanup(ledger.close)
        one = ledger.reserve(12, 'first')
        ledger.settle(one, 8)
        self.assertEqual(ledger.totals()['completed_native_frames'], 0)
        self.assertEqual(ledger.totals()['uncheckpointed_settled_native_frames'], 8)
        self.assertEqual(ledger.totals(checkpoint_sequence=1)['completed_native_frames'], 8)
        ledger.confirm_checkpoint(1)
        two = ledger.reserve(16, 'second')
        ledger.settle(two, 4, failed=True)
        ledger.confirm_checkpoint(1, recovering=True)
        totals = ledger.totals()
        self.assertEqual((totals['charged_native_frames'], totals['completed_native_frames'],
                          totals['execution_observed_native_frames'], totals['uncertain_charged_native_frames']),
                         (24, 8, 12, 16))
        with self.assertRaisesRegex(ValueError, 'Uncertain'):
            ledger.settle(two, 4, failed=True)
        with self.assertRaisesRegex(ValueError, 'budget exhausted'):
            ledger.reserve(77, 'over-budget')
        ledger.reserve(1, 'third')
        with self.assertRaisesRegex(storage.StorageQuotaError, 'reservation count'):
            ledger.reserve(1, 'fourth')
        config = {'exploration': [0], 'validation-a': [[1]], 'validation-b': [[2]]}
        make_folds = lambda: DevelopmentPanels(config, reusable_kind='exploration', prerequisites={'validation-b': ['validation-a']})
        folds = make_folds()
        ledger.restore_folds(folds)
        ledger.claim_fold(folds, 'validation-a', request='claim')
        restored = make_folds()
        ledger.restore_folds(restored)
        self.assertEqual(restored.used['validation-a'], 1)
        with self.assertRaisesRegex(ValueError, 'no unused'):
            ledger.claim_fold(restored, 'validation-a', request='retry')
        changed = DevelopmentPanels({'exploration': [0, 3], 'validation-a': [[1]], 'validation-b': [[2]]})
        with self.assertRaisesRegex(ValueError, 'changes the development fold'):
            ledger.restore_folds(changed)

    def test_history_source_differential_fork_pages_and_quotas(self):
        # Execute only original pure storage/API definitions; no source imports
        # can select an environment, model or installed run namespace.
        tree = ast.parse(source('experiments.py'))
        tree.body = [n for n in tree.body if isinstance(n, (ast.ClassDef, ast.FunctionDef))]
        namespace = dict(copy=copy, json=json, secrets=secrets, sqlite3=sqlite3,
                         time=time, zlib=zlib, DevelopmentFolds=lambda: None)
        exec(compile(tree, '<pinned-source-storage>', 'exec'), namespace)
        limits = fixture_limits(history_rows=4, history_branches=2)
        ours = PublicHistory(self.root / 'ours', storage_contract=limits)
        self.addCleanup(ours.close)
        original = namespace['Experiments'](SimpleNamespace(
            private=self.root / 'original', runtime=None, storage_contract=limits,
            durable=True, development_folds=None))
        self.addCleanup(original.close)
        for api in (ours, original):
            branch = api._branch()
            api._append(branch, 0, {'initial_observation': {'x': 0}})
            api._append(branch, 1, {'native_frames': 4, 'observation': {'x': 1}, 'action': 1})
            child = api._branch(branch, 1)
            api._append(child, 2, {'native_frames': 2, 'observation': {'x': 2}, 'action': 2})
            api._append(child, 3, {'native_frames': 4, 'observation': {'x': 3}, 'action': 3})
            api.test_view = child + ':3'
        self.assertEqual(ours.history(ours.test_view, count=2), original.history(original.test_view, count=2))
        self.assertEqual(ours.history(ours.test_view, start=1, fields=['action']),
                         original.history(original.test_view, start=1, fields=['action']))
        for key in PublicHistory.ACCOUNTING_KEYS:
            self.assertEqual(getattr(ours, key), getattr(original, key))
        for api, error in ((ours, HistoryError), (original, namespace['ExperimentError'])):
            with self.assertRaisesRegex(error, 'row quota'):
                api._append(api.test_view.split(':')[0], 4, {})
            with self.assertRaisesRegex(error, 'branch quota'):
                api._branch()
        with self.assertRaisesRegex(HistoryError, 'row or branch quota'):
            ours.require_reset_capacity()
        with self.assertRaisesRegex(HistoryError, 'row quota'):
            ours.require_step_capacity([1])
        with self.assertRaisesRegex(HistoryError, 'invalid history page'):
            ours.history(ours.test_view, count=True)

    def test_checkpoint_atomically_publishes_history_receipt_and_budget(self):
        f = self.fixture()
        f.durable.checkpoint()
        request = {'op': 'experiment', 'method': 'steps', 'session': 's'}
        self.assertIsNone(f.durable.begin('request', request))
        reservation = f.ledger.reserve(8, 'request')
        f.ledger.settle(reservation, 4)
        branch = f.history._branch()
        f.history._append(branch, 0, {'native_frames': 4})
        observer = sqlite3.connect(f.private / 'public-history.sqlite')
        self.addCleanup(observer.close)
        self.assertEqual(observer.execute('SELECT COUNT(*) FROM history').fetchone()[0], 0)
        response = {'ok': True, 'result': {'history': branch + ':0', 'budget': {}}}
        f.durable.complete('request', response)
        self.assertEqual(observer.execute('SELECT COUNT(*) FROM history').fetchone()[0], 1)
        stored, receipt_state = observer.execute('SELECT response,state FROM broker_receipts').fetchone()
        self.assertEqual(receipt_state, 'completed')
        self.assertEqual(storage.decode(stored), response)
        self.assertEqual(response['result']['budget']['completed_native_frames'], 4)
        self.assertEqual(f.ledger.totals()['completed_native_frames'], 4)
        self.assertEqual(f.durable.begin('request', dict(reversed(list(request.items())))), response)
        with self.assertRaisesRegex(ValueError, 'different content'):
            f.durable.begin('request', dict(request, method='reset'))
        state = f.durable.restore()
        self.assertEqual(state['budget_settlement_sequence'], 1)
        self.assertEqual(state['history_rows'], 1)
        self.assertTrue(all(budget and ledger for budget, ledger in f.lock_observations))
        self.assertEqual(f.durable.receipt_count, 1)

    def test_failed_checkpoint_rolls_back_history_and_receipt_and_freezes_owner(self):
        f = self.fixture()
        f.durable.checkpoint()
        f.durable.begin('request', {'op': 'experiment'})
        reservation = f.ledger.reserve(8, 'request')
        f.ledger.settle(reservation, 4)
        branch = f.history._branch()
        f.history._append(branch, 0, {'native_frames': 4})
        f.history.db.execute("CREATE TRIGGER fail_checkpoint BEFORE INSERT ON broker_checkpoint BEGIN SELECT RAISE(FAIL,'fixture failure'); END")
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'fixture failure'):
            f.durable.complete('request', {'ok': True, 'result': {'budget': {}}})
        self.assertTrue(f.durable.failed)
        self.assertEqual(f.history.history_rows, 0)
        self.assertEqual(f.history.history_bytes, 0)
        self.assertEqual(f.history.db.execute('SELECT COUNT(*) FROM history').fetchone()[0], 0)
        self.assertEqual(f.history.db.execute('SELECT response,state FROM broker_receipts').fetchone(), (None, 'executing'))
        self.assertEqual(f.ledger.totals()['charged_native_frames'], 4)
        self.assertEqual(f.ledger.totals()['completed_native_frames'], 0)
        with self.assertRaisesRegex(RuntimeError, 'recover from the committed prefix'):
            f.durable.checkpoint()

    def test_receipt_admission_and_checkpoint_size_fail_before_publication(self):
        f = self.fixture(limits=fixture_limits(receipts=1, request_raw_bytes=40))
        f.durable.checkpoint()
        with self.assertRaisesRegex(storage.StorageQuotaError, 'uncompressed'):
            f.durable.begin('big', {'payload': 'x' * 100})
        self.assertEqual(f.durable.receipt_count, 0)
        f.durable.begin('one', {'op': 'status'})
        with self.assertRaisesRegex(storage.StorageQuotaError, 'receipt quota'):
            f.durable.begin('two', {'op': 'status'})
        self.assertFalse(f.durable.failed)
        f.extra = {'oversized': b'x' * 65536}
        with self.assertRaisesRegex(storage.StorageQuotaError, 'checkpoint byte quota'):
            f.durable.checkpoint()
        self.assertTrue(f.durable.failed)
        self.assertNotIn('oversized', f.durable.restore())

    def test_recovery_keeps_uncertain_charge_and_saved_response_without_replay(self):
        f = self.fixture('recovery')
        f.durable.checkpoint()
        f.durable.begin('interrupted', {'op': 'experiment', 'session': 's'})
        reservation = f.ledger.reserve(12, 'interrupted')
        f.ledger.settle(reservation, 8)
        # A separate owner connection models reopening after an interrupted
        # effect. No private process/native state is reconstructed by storage.
        recovered = self.fixture('recovery')
        state = recovered.durable.restore()
        recovered.apply_history(state)
        recovered.ledger.confirm_checkpoint(state['budget_settlement_sequence'], recovering=True)
        requests = recovered.durable.interrupt_executing()
        self.assertEqual(requests, [('interrupted', {'op': 'experiment', 'session': 's'})])
        recovered.durable.checkpoint()
        receipt = recovered.durable.begin('interrupted', requests[0][1])
        self.assertFalse(receipt['ok'])
        self.assertEqual(receipt['effect_evidence']['uncertain_charged_native_frames'], 8)
        self.assertEqual(receipt['effect_evidence']['completed_native_frames'], 0)
        self.assertEqual(recovered.ledger.totals()['execution_observed_native_frames'], 8)
        with self.assertRaisesRegex(ValueError, 'Uncertain'):
            recovered.ledger.settle(reservation, 8)
        recovered.durable.identity = {'runtime': 'changed'}
        with self.assertRaisesRegex(ValueError, 'identity changed'):
            recovered.durable.restore()
        recovered.durable.identity = {'runtime': 'stdlib-fixture'}
        recovered.history.db.execute("UPDATE broker_checkpoint SET digest='corrupted'")
        with self.assertRaisesRegex(ValueError, 'checkpoint corrupted'):
            recovered.durable.restore()


if __name__ == '__main__':
    unittest.main()
