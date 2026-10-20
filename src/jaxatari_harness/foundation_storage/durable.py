"""Source Foundation receipts/checkpoints with explicit trusted dependencies.

Native state and interrupted jobs belong to the common broker. ``snapshot`` is
an owner-only callback invoked while both budget locks are held; it must return
the source checkpoint payload, including history accounting, never learner data.
The connection is the same owner-thread connection used for public history.
"""
import hashlib
import json
from pathlib import Path
import pickle

from . import storage_contract as storage


class DurableState:
    ACCOUNTING_KEYS = ('history_bytes', 'history_rows', 'public_history_native_frames',
                       'largest_compressed_row_bytes')

    def __init__(self, *, private, storage_contract, identity, connection, ledger,
                 budget_lock, snapshot, accounting):
        self.private = Path(private)
        self.limits = storage_contract
        self.identity = identity
        self.db = connection
        self.ledger = ledger
        self.budget_lock = budget_lock
        self.snapshot = snapshot
        self.accounting = accounting
        self.failed = False
        self.failure_cleanup_errors = []
        self._committed_accounting = {key: getattr(accounting, key) for key in self.ACCOUNTING_KEYS}
        self.db.execute('PRAGMA synchronous=FULL')
        self.db.execute('CREATE TABLE IF NOT EXISTS broker_checkpoint (id INTEGER PRIMARY KEY, body BLOB, digest TEXT, identity TEXT)')
        self.db.execute('CREATE TABLE IF NOT EXISTS broker_receipts (id TEXT PRIMARY KEY, request_digest TEXT, request TEXT, response TEXT, state TEXT)')
        self.db.commit()
        self._refresh_receipt_accounting()

    def _refresh_receipt_accounting(self):
        self.receipt_count, self.receipt_bytes = self.db.execute(
            'SELECT COUNT(*),COALESCE(SUM(LENGTH(request)+COALESCE(LENGTH(response),0)+256),0) FROM broker_receipts').fetchone()

    def _encode(self, value, kind):
        return storage.encode(value, self.limits[kind+'_raw_bytes']) if self.limits else json.dumps(value, separators=(',', ':'), allow_nan=False)

    def _save_response(self, rid, response, state):
        encoded = self._encode(response, 'response')
        old = self.db.execute('SELECT COALESCE(LENGTH(response),0) FROM broker_receipts WHERE id=?', (rid,)).fetchone()[0]
        changed = len(encoded) - old
        if self.limits and self.receipt_bytes + changed > self.limits['receipt_bytes']:
            raise storage.StorageQuotaError('declared durable receipt byte quota reached')
        self.db.execute('UPDATE broker_receipts SET response=?,state=? WHERE id=?', (encoded, state, rid))
        self.receipt_bytes += changed

    def _payload(self):
        # The snapshot sees the same settlement prefix as its response. The
        # common broker must not take native snapshots outside these locks.
        state = dict(self.snapshot())
        state.update(checkpoint_schema='foundry-broker-checkpoint-storage-v3' if self.limits else 'foundry-broker-checkpoint-evidence-v2',
                     storage_contract=self.limits,
                     budget_settlement_sequence=self.ledger.settlement_sequence())
        return state

    def checkpoint(self, *, rid=None, response=None):
        if self.failed:
            raise RuntimeError('Durable checkpoint failed; close and recover from the committed prefix')
        try:
            self._checkpoint(rid=rid, response=response)
        except BaseException:
            self.failed = True
            try:
                self.db.rollback()
            except BaseException as cleanup:
                self.failure_cleanup_errors.append(type(cleanup).__name__)
            for key, value in self._committed_accounting.items():
                setattr(self.accounting, key, value)
            try:
                self._refresh_receipt_accounting()
            except BaseException as cleanup:
                self.failure_cleanup_errors.append(type(cleanup).__name__)
            raise

    def _checkpoint(self, *, rid=None, response=None):
        with self.budget_lock, self.ledger.lock:
            state = self._payload()
            sequence = state['budget_settlement_sequence']
            body = pickle.dumps(state, protocol=5)
            if self.limits:
                if len(body) > self.limits['checkpoint_bytes']:
                    raise storage.StorageQuotaError('declared durable checkpoint byte quota reached')
                storage.ensure_database_capacity(self.private, self.limits)
            if rid is not None:
                result = response.get('result')
                budget = result.get('budget') if isinstance(result, dict) else None
                if isinstance(result, dict) and 'charged_native_frames' in result:
                    budget = result
                if isinstance(budget, dict):
                    budget.update(self.ledger.totals(checkpoint_sequence=sequence))
                self._save_response(rid, response, 'completed')
            self.db.execute('INSERT OR REPLACE INTO broker_checkpoint VALUES(1,?,?,?)',
                            (body, hashlib.sha256(body).hexdigest(), json.dumps(self.identity, sort_keys=True)))
            self.db.commit()
            self._committed_accounting = {key: state[key] for key in self.ACCOUNTING_KEYS}
            # Recovery confirms this committed prefix if interruption occurs
            # before the separate ledger confirmation commits.
            self.ledger.confirm_checkpoint(sequence)

    def restore(self):
        """Validate and return trusted saved state; caller applies native state.

        Apply the source budget/panel/history-quota validations first, restore
        folds/native state, confirm the saved ledger prefix with recovering=True,
        mark saved jobs cancelled, interrupt executing receipts, then checkpoint.
        """
        row = self.db.execute('SELECT body,digest,identity FROM broker_checkpoint WHERE id=1').fetchone()
        if row is None:
            raise ValueError('No durable broker checkpoint; never treat an existing run as fresh')
        body, digest, identity = row
        if identity != json.dumps(self.identity, sort_keys=True) or hashlib.sha256(body).hexdigest() != digest:
            raise ValueError('Broker runtime identity changed or checkpoint corrupted')
        state = pickle.loads(body)
        expected_schema = 'foundry-broker-checkpoint-storage-v3' if self.limits else 'foundry-broker-checkpoint-evidence-v2'
        if state.get('checkpoint_schema') != expected_schema or state.get('storage_contract') != self.limits:
            raise ValueError('Checkpoint predates ledger-evidence revision; no implicit migration')
        return state

    def interrupt_executing(self):
        """Save source uncertain receipts; return requests for session truncation.

        This does not commit. The caller marks each returned request's live
        session truncated and checkpoints once after native/job recovery.
        """
        interrupted = []
        for rid, request in self.db.execute("SELECT id,request FROM broker_receipts WHERE state='executing'").fetchall():
            request = storage.decode(request)
            response = dict(ok=False, error='ExperimentError: broker interrupted; request effects uncertain and not replayed',
                            effect_evidence=self.ledger.request_evidence(rid))
            self._save_response(rid, response, 'interrupted')
            interrupted.append((rid, request))
        return interrupted

    def begin(self, rid, request):
        encoded = json.dumps(request, sort_keys=True, separators=(',', ':'), allow_nan=False)
        digest = hashlib.sha256(encoded.encode()).hexdigest()
        old = self.db.execute('SELECT request_digest,response FROM broker_receipts WHERE id=?', (rid,)).fetchone()
        if old:
            if old[0] != digest:
                raise ValueError('Consumed request identity reused with different content')
            if old[1] is None:
                raise ValueError('Request already executing')
            return storage.decode(old[1])
        stored = self._encode(request, 'request')
        if self.limits:
            reserved = len(stored) + 256 + storage.encoded_bound(self.limits['response_raw_bytes'])
            if self.receipt_count >= self.limits['receipts'] or self.receipt_bytes + reserved > self.limits['receipt_bytes']:
                raise storage.StorageQuotaError('declared durable receipt quota reached before execution')
        self.db.execute("INSERT INTO broker_receipts VALUES(?,?,?,NULL,'executing')", (rid, digest, stored))
        self.receipt_count += 1
        self.receipt_bytes += len(stored) + 256
        self.checkpoint()
        return None

    def complete(self, rid, response):
        self.checkpoint(rid=rid, response=response)
