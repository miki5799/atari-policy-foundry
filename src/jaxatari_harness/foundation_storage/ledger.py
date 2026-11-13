"""Frame budget ledger: reserve before native work, settle with actual use.

A failed request keeps its full reservation as charged; the frames it actually
executed are recorded separately. Validation claims are committed before any
protected effect, so a Validation panel can be used only once.
"""
import json
import secrets
import sqlite3
import threading

from .storage_contract import StorageQuotaError


class Reservation(int):
    def __new__(cls, frames, token):
        obj = int.__new__(cls, frames)
        obj.token = token
        return obj


class BudgetLedger:
    def __init__(self, path, frame_budget, *, limits=None):
        self.frame_budget = frame_budget
        self.limits = limits
        self.lock = threading.RLock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("CREATE TABLE IF NOT EXISTS reservations (id TEXT PRIMARY KEY, request TEXT, "
                        "frames INTEGER, charged INTEGER, used INTEGER, state TEXT)")
        self.db.execute("CREATE TABLE IF NOT EXISTS fold_contract (id INTEGER PRIMARY KEY, config TEXT)")
        self.db.execute("CREATE TABLE IF NOT EXISTS fold_claims (kind TEXT, position INTEGER, seeds TEXT, "
                        "request TEXT, PRIMARY KEY(kind,position))")
        self.db.commit()

    def totals(self):
        with self.lock:
            charged, observed, completed = self.db.execute(
                "SELECT COALESCE(SUM(charged),0),COALESCE(SUM(used),0),"
                "COALESCE(SUM(CASE WHEN state='settled' THEN used ELSE 0 END),0) FROM reservations").fetchone()
            return dict(charged_native_frames=charged, completed_native_frames=completed,
                        execution_observed_native_frames=observed)

    def reserve(self, frames, request):
        with self.lock:
            if self.limits and self.db.execute('SELECT COUNT(*) FROM reservations').fetchone()[0] >= self.limits['ledger_reservations']:
                raise StorageQuotaError('declared reservation count reached')
            if self.totals()["charged_native_frames"] + frames > self.frame_budget:
                raise ValueError("native-frame budget exhausted; request a smaller experiment")
            token = secrets.token_hex(16)
            self.db.execute("INSERT INTO reservations VALUES(?,?,?,?,?,?)", (token, request, frames, frames, 0, "reserved"))
            self.db.commit()
            return Reservation(frames, token)

    def settle(self, reservation, used, *, failed=False):
        with self.lock:
            row = self.db.execute("SELECT frames,used,state,charged FROM reservations WHERE id=?", (reservation.token,)).fetchone()
            if row is None or not 0 <= used <= row[0]:
                raise ValueError("invalid reservation settlement")
            if row[2] == "settled":
                if row[1] != used or row[3] != (row[0] if failed else used):
                    raise ValueError("conflicting reservation settlement")
                return
            self.db.execute("UPDATE reservations SET charged=?,used=?,state='settled' WHERE id=?",
                            (row[0] if failed else used, used, reservation.token))
            self.db.commit()

    def restore_folds(self, folds):
        """Load one-way Validation consumption from committed claims."""
        with self.lock:
            config = json.dumps(dict(exploration=folds.reusable, protected=folds.protected), sort_keys=True)
            old = self.db.execute("SELECT config FROM fold_contract WHERE id=1").fetchone()
            if old is None:
                if any(folds.used.values()):
                    raise ValueError("Cannot initialize a new fold ledger over existing consumption")
                self.db.execute("INSERT INTO fold_contract VALUES(1,?)", (config,))
                self.db.commit()
            elif old[0] != config:
                raise ValueError("Resume changes the development fold contract")
            used = {kind: 0 for kind in folds.protected}
            for kind, position, encoded in self.db.execute("SELECT kind,position,seeds FROM fold_claims ORDER BY kind,position"):
                if kind not in used or position != used[kind] or position >= len(folds.protected[kind]) or json.loads(encoded) != list(folds.protected[kind][position]):
                    raise ValueError("Invalid committed development fold claims")
                used[kind] += 1
            folds.used = used

    def claim_fold(self, folds, kind="train", seeds=None, *, request):
        """Commit consumption before any protected fold effect; no retry reuse."""
        with self.lock:
            self.restore_folds(folds)
            selection = folds.preview(kind,seeds)
            if selection.kind == "validation":
                position = folds.used[kind]
                self.db.execute("INSERT INTO fold_claims VALUES(?,?,?,?)",
                                (kind,position,json.dumps(list(selection.seeds)),request))
                self.db.commit()
                folds.used[kind] += 1
            return selection

    def close(self):
        self.db.close()
