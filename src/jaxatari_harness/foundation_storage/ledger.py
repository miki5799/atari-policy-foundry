"""Exact source reservation ledger, independent of the common broker.

Source: fd486b4 / 9e4afc0 common/durable_broker.py (identical classes).
The separate history checkpoint confirms only the durable settlement prefix.
"""
import json
import secrets
import sqlite3
import threading

from . import storage_contract as storage


class Reservation(int):
    def __new__(cls, frames, token):
        obj = int.__new__(cls, frames)
        obj.token = token
        return obj

class BudgetLedger:
    def __init__(self, path, frame_budget, *, limits=None):
        self.frame_budget = frame_budget
        self.limits=limits
        self.lock = threading.RLock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("CREATE TABLE IF NOT EXISTS reservations (id TEXT PRIMARY KEY, request TEXT, frames INTEGER, charged INTEGER, used INTEGER, state TEXT, settle_sequence INTEGER UNIQUE, checkpointed INTEGER NOT NULL DEFAULT 0)")
        columns={row[1] for row in self.db.execute('PRAGMA table_info(reservations)')}
        if not {'settle_sequence','checkpointed'} <= columns:
            self.db.close()
            raise ValueError('Budget ledger predates checkpoint-evidence revision; no implicit migration')
        self.db.execute("CREATE TABLE IF NOT EXISTS fold_contract (id INTEGER PRIMARY KEY, config TEXT)")
        self.db.execute("CREATE TABLE IF NOT EXISTS fold_claims (kind TEXT, position INTEGER, seeds TEXT, request TEXT, PRIMARY KEY(kind,position))")
        self.db.commit()

    def totals(self, *, checkpoint_sequence=None):
        with self.lock:
            # The projected form is used only when saving the response in the
            # same transaction as its native/history checkpoint.
            known='checkpointed=1' if checkpoint_sequence is None else 'settle_sequence<=?'
            args=() if checkpoint_sequence is None else (checkpoint_sequence,checkpoint_sequence)
            charged, observed, completed, reserved, uncertain, pending, uncertain_charge = self.db.execute(
                f"SELECT COALESCE(SUM(charged),0),COALESCE(SUM(used),0),"
                f"COALESCE(SUM(CASE WHEN state='settled' AND {known} THEN used ELSE 0 END),0),"
                "COALESCE(SUM(CASE WHEN state='reserved' THEN frames ELSE 0 END),0),"
                "COALESCE(SUM(CASE WHEN state='uncertain' THEN used ELSE 0 END),0),"
                f"COALESCE(SUM(CASE WHEN state='settled' AND NOT ({known}) THEN used ELSE 0 END),0),"
                "COALESCE(SUM(CASE WHEN state IN ('reserved','uncertain') THEN charged ELSE 0 END),0) FROM reservations",args).fetchone()
            return dict(charged_native_frames=charged, completed_native_frames=completed,
                        execution_observed_native_frames=observed,
                        uncertain_reserved_native_frames=reserved,
                        uncertain_settled_native_frames=uncertain,
                        uncheckpointed_settled_native_frames=pending,
                        uncertain_charged_native_frames=uncertain_charge)

    def settlement_sequence(self):
        with self.lock:
            return self.db.execute('SELECT COALESCE(MAX(settle_sequence),0) FROM reservations').fetchone()[0]

    def confirm_checkpoint(self, sequence, *, recovering=False):
        with self.lock:
            if type(sequence) is not int or not 0 <= sequence <= self.settlement_sequence():
                raise ValueError('Checkpoint settlement sequence does not match the ledger')
            if recovering:
                # Do not erase known execution counters or refund consumed work.
                self.db.execute("UPDATE reservations SET state='uncertain',checkpointed=0 WHERE state='settled' AND settle_sequence>?",(sequence,))
            self.db.execute("UPDATE reservations SET checkpointed=1 WHERE state='settled' AND settle_sequence<=? AND checkpointed=0",(sequence,))
            self.db.commit()

    def request_evidence(self, request):
        with self.lock:
            charged,observed,completed,uncertain=self.db.execute(
                "SELECT COALESCE(SUM(charged),0),COALESCE(SUM(used),0),"
                "COALESCE(SUM(CASE WHEN checkpointed=1 THEN used ELSE 0 END),0),"
                "COALESCE(SUM(CASE WHEN state IN ('reserved','uncertain') THEN charged ELSE 0 END),0) FROM reservations WHERE request=?",(request,)).fetchone()
            return dict(charged_native_frames=charged,execution_observed_native_frames=observed,
                        completed_native_frames=completed,uncertain_charged_native_frames=uncertain)

    def reserve(self, frames, request):
        with self.lock:
            if self.limits and self.db.execute('SELECT COUNT(*) FROM reservations').fetchone()[0]>=self.limits['ledger_reservations']:
                raise storage.StorageQuotaError('declared durable reservation count reached')
            charged = self.totals()["charged_native_frames"]
            if charged+frames > self.frame_budget:
                raise ValueError("native-frame budget exhausted; request a smaller experiment")
            token = secrets.token_hex(16)
            self.db.execute("INSERT INTO reservations VALUES(?,?,?,?,?,?,NULL,0)",(token, request, frames, frames, 0, "reserved"))
            self.db.commit()
            return Reservation(frames, token)

    def settle(self, reservation, used, *, failed=False):
        with self.lock:
            row = self.db.execute("SELECT frames,used,state,charged FROM reservations WHERE id=?",(reservation.token,)).fetchone()
            if row is None or not 0 <= used <= row[0]:
                raise ValueError("invalid reservation settlement")
            if row[2] == "settled":
                if row[1] != used or row[3] != (row[0] if failed else used):
                    raise ValueError("conflicting reservation settlement")
                return
            if row[2] != 'reserved':
                raise ValueError('Uncertain consumed reservation cannot be settled or replayed')
            sequence=self.settlement_sequence()+1
            self.db.execute("UPDATE reservations SET charged=?,used=?,state='settled',settle_sequence=? WHERE id=?",
                            (row[0] if failed else used, used, sequence, reservation.token))
            self.db.commit()

    def restore_folds(self, folds):
        """Restore one-way consumption from committed claims, not empty RAM."""
        with self.lock:
            config = json.dumps(dict(exploration=folds.exploration,protected=folds.protected),sort_keys=True)
            old = self.db.execute("SELECT config FROM fold_contract WHERE id=1").fetchone()
            if old is None:
                if any(folds.used.values()):
                    raise ValueError("Cannot initialize a new fold ledger over existing consumption")
                self.db.execute("INSERT INTO fold_contract VALUES(1,?)",(config,))
                self.db.commit()
            elif old[0] != config:
                raise ValueError("Resume changes the development fold contract")
            used = {kind:0 for kind in folds.protected}
            for kind,position,encoded in self.db.execute("SELECT kind,position,seeds FROM fold_claims ORDER BY kind,position"):
                if kind not in used or position != used[kind] or position >= len(folds.protected[kind]) or json.loads(encoded) != list(folds.protected[kind][position]):
                    raise ValueError("Invalid committed development fold claims")
                used[kind] += 1
            folds.used = used

    def claim_fold(self, folds, kind="exploration", seeds=None, *, request):
        """Commit consumption before any protected fold effect; no retry reuse."""
        with self.lock:
            self.restore_folds(folds)
            selection = folds.preview(kind,seeds)
            if kind != "exploration":
                position = folds.used[kind]
                self.db.execute("INSERT INTO fold_claims VALUES(?,?,?,?)",
                                (kind,position,json.dumps(list(selection.seeds)),request))
                self.db.commit()
                folds.used[kind] += 1
            return selection

    def close(self):
        self.db.close()
