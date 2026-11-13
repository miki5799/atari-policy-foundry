"""Optional learner claims and ordered references to public measurements."""
import hashlib
import json
from pathlib import Path
import time

from .experiments import ExperimentError


class ResearchError(ExperimentError):
    pass


def digest(value):
    return hashlib.sha256(value).hexdigest()


def text(value, field, limit=2400):
    if not isinstance(value, str) or not value.strip() or len(value.encode()) > limit:
        raise ResearchError(f"{field} must be nonempty text of at most {limit} bytes")
    return value.strip()


def strings(value, field):
    if not isinstance(value, list) or len(value) > 20:
        raise ResearchError(f"{field} must be a list of at most 20 strings")
    return [text(item, field, 1200) for item in value]


class Journal:
    MAX_RECORDS = 512
    MAX_RECEIPTS = 50000

    def __init__(self, broker):
        self.private = Path(broker.private)
        self.status = broker.public_status
        self.hypotheses = {}
        self.receipts = {}
        self.candidates = {}
        self.pending = {}
        self.sequence = 0
        self.journal = self.private / "research-ledger.jsonl"

    def record(self, kind, **data):
        self.sequence += 1
        row = dict(sequence=self.sequence, time=time.time(), kind=kind, **data)
        with self.journal.open("a") as out:
            out.write(json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n")
        return row

    def observe_event(self, event):
        """Called by broker event writer. Only trusted evaluation results are indexed."""
        kind = event.get("type")
        if kind in ("candidate", "evaluation_submitted"):
            key = event.get("job", event.get("request"))
            started = self.record("candidate_started", reference=key, sha256=event["sha256"], fold=event["fold"])
            self.pending[key] = dict(sha256=event["sha256"], fold=event["fold"], seeds=event["seeds"],
                                     started_sequence=started["sequence"])
        elif kind in ("evaluation_completed", "async_evaluation_completed"):
            key = event.get("job", event.get("request"))
            candidate = self.pending.get(key)
            if not candidate:
                return
            episodes = event.get("episodes", [])
            complete = (len(episodes) == len(candidate["seeds"])
                        and event.get("status", "completed") == "completed"
                        and all(e.get("status", "completed") == "completed" for e in episodes))
            # A completed guard-censored development episode is allowed, as in v4.
            proof = dict(**candidate, complete=complete, reference=key,
                         outcomes=[e.get("outcome") for e in episodes])
            self.candidates.setdefault(candidate["sha256"], []).append(proof)
            self.record("candidate_evidence", **proof)

    def receipt(self, request, result, request_id):
        """Small provenance record; public trajectories remain in original history."""
        if len(self.receipts) >= self.MAX_RECEIPTS:
            return None  # never block environment access for bookkeeping quota
        receipt = "r-" + request_id
        measured = (request.get("op") in ("evaluate", "probe") or
                    (request.get("op") == "experiment" and request.get("method") == "steps") or
                    (request.get("op") == "evaluation" and result.get("status") == "completed"))
        execution_sequence = self.sequence + 1
        if request.get("op") in ("evaluation", "evaluate"):
            key = result.get("job", request_id)
            started = self.pending.get(key)
            if started:
                execution_sequence = started["started_sequence"]
            else:
                measured = False
        row = self.record("receipt", id=receipt, measured=measured, execution_sequence=execution_sequence, operation=request.get("op"),
                          method=request.get("method"),
                          result_sha256=digest(json.dumps(result, sort_keys=True, separators=(",", ":"),
                                                         allow_nan=False).encode()))
        self.receipts[receipt] = {k: row[k] for k in ("id", "sequence", "operation", "method", "result_sha256", "measured", "execution_sequence")}
        return receipt

    def context(self):
        recent = []
        for item in list(self.hypotheses.values())[-8:]:
            recent.append({k: (v[:300] if isinstance(v, str) else v) for k, v in item.items()})
        return dict(contract="structured-journal", budget=self.status(),
                    hypotheses=recent,
                    receipts=list(self.receipts.values())[-8:],
                    candidates=[dict(sha256=k, evidence=v[-4:]) for k, v in list(self.candidates.items())[-6:]],
                    journal_records=self.sequence,
                    note="Claims are learner-authored; ordering and evaluation provenance are broker-owned. Request context with id/receipt to retrieve an older record.")

    def dispatch(self, request):
        method = request.get("method")
        if method == "context":
            if request.get("id"):
                item = self.hypotheses.get(request["id"]) or self.receipts.get(request["id"])
                if item is None: raise ResearchError("unknown evidence identifier")
                return item
            return self.context()
        if time.time() >= self.status().get("deadline", float("inf")) or self.status()["seconds_remaining"] <= 0:
            raise ResearchError("learning deadline reached")
        if method == "declare":
            if len(self.hypotheses) >= self.MAX_RECORDS:
                raise ResearchError("hypothesis quota reached; consolidate existing records")
            fields = {k: text(request.get(k), k) for k in ("hypothesis", "prediction", "test")}
            token = f"h-{len(self.hypotheses)+1}"
            row = self.record("declaration", id=token, **fields)
            self.hypotheses[token] = dict(id=token, sequence=row["sequence"], state="open", **fields)
            return dict(id=token, declared_sequence=row["sequence"], state="open")
        if method == "result":
            token = request.get("id")
            item = self.hypotheses.get(token)
            if not item or item["state"] != "open": raise ResearchError("result needs an open hypothesis id")
            refs = strings(request.get("evidence_refs"), "evidence_refs")
            if not refs or any(ref not in self.receipts or (self.receipts[ref]["execution_sequence"] <= item["sequence"] or not self.receipts[ref]["measured"]) for ref in refs):
                raise ResearchError("evidence_refs must name measured experiment receipts produced after declaration")
            fields = {k: text(request.get(k), k) for k in ("observed", "revision")}
            item.update(state="resolved", evidence_refs=refs, **fields)
            self.record("result", id=token, evidence_refs=refs, **fields)
            return dict(id=token, state="resolved", note="Recorded claim, not a validation of its scientific correctness.")
        raise ResearchError("unknown research method")
