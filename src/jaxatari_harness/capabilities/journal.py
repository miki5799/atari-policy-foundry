"""Pinned OpenCode evidence journal and separate Foundation instruction helper.

Inject a Broker with private and status; attach observe_event to trusted events
and receipt to successful non-research responses before adding receipt IDs.
The lifecycle owns experiment closure, accepted-event handling and final freeze.
No evaluator, native state, credentials or process lifecycle is implemented here.
All claims are learner authored; only ordering/provenance is checked.
"""
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import time
import threading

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

    def __init__(self, broker, *, variant):
        if variant != "opencode-reimagined-v1":
            raise ValueError("unsupported enforced journal variant")
        self.variant = variant
        self.private = Path(broker.private)
        self.status = broker.status
        self.accepted_event = threading.Event()
        self.hypotheses = {}
        self.receipts = {}
        self.candidates = {}
        self.pending = {}
        self._accepted = None
        self.sequence = 0
        self.journal = self.private / "research-ledger.jsonl"

    @property
    def accepted_submission(self):
        """Public receipt copy; mutable callers cannot change the accepted hash."""
        return deepcopy(self._accepted)

    @property
    def accepted(self):
        """Source-compatible public acceptance view, also an independent copy."""
        return self.accepted_submission

    @property
    def accepted_policy(self):
        """Trusted freeze input, verified from durable private bytes, never policy.py.

        No accepted submission returns None. Root must decide any separately
        labeled descriptive fallback; this property never chooses that fallback.
        """
        if self._accepted is None:
            return None
        path = self.private / "accepted-policy.py"
        receipt_path = self.private / "accepted-submission.json"
        try:
            if path.is_symlink() or receipt_path.is_symlink():
                raise ResearchError("accepted private artifacts must not be symlinks")
            source = path.read_bytes()
            receipt = json.loads(receipt_path.read_text())
        except (OSError, ValueError) as exc:
            if isinstance(exc, ResearchError):
                raise
            raise ResearchError("accepted private artifacts unavailable") from None
        expected = self._accepted["policy_sha256"]
        if digest(source) != expected or receipt != self._accepted:
            raise ResearchError("accepted private artifacts changed before freeze")
        return AcceptedPolicy(path=path, source=source, sha256=expected)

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
        return dict(contract="opencode-reimagined-v1", budget=self.status(),
                    hypotheses=recent,
                    receipts=list(self.receipts.values())[-8:],
                    candidates=[dict(sha256=k, evidence=v[-4:]) for k, v in list(self.candidates.items())[-6:]],
                    accepted=self.accepted,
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
        if self.accepted:
            raise ResearchError("submission already accepted; research is closed")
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
        if method == "submit":
            source = text(request.get("source"), "source", 200000)
            # Preserve exact bytes; whitespace belongs to the candidate identity.
            source = request["source"]
            sha = digest(source.encode())
            rationale = text(request.get("rationale"), "rationale")
            unresolved = strings(request.get("unresolved"), "unresolved")
            next_experiments = strings(request.get("next_experiments"), "next_experiments")
            used = {p["fold"].split("/")[0] for p in self.candidates.get(sha, []) if p["complete"]}
            # Fold names currently use the kind directly. Accept explicit kind prefix only.
            used |= {k for k in ("model-validation", "promotion") if any(
                p["complete"] and (p["fold"] == k or p["fold"].startswith(k + "-"))
                for p in self.candidates.get(sha, []))}
            missing = [k for k in ("model-validation", "promotion") if k not in used]
            if missing:
                raise ResearchError("exact submitted source needs completed protected-fold evidence: " + ", ".join(missing))
            if not any(h["state"] == "resolved" for h in self.hypotheses.values()):
                raise ResearchError("submission needs at least one resolved predeclared evidence record")
            accepted = dict(status="accepted", policy_sha256=sha, rationale=rationale,
                                 unresolved=unresolved, next_experiments=next_experiments,
                                 budget=self.status(), accepted_at=time.time())
            # Durably publish both private artifacts before exposing acceptance.
            for name, data in (("accepted-policy.py", source),
                               ("accepted-submission.json", json.dumps(accepted, indent=2)+"\n")):
                temporary = self.private / (name + ".tmp")
                with temporary.open("w") as out:
                    out.write(data); out.flush(); os.fsync(out.fileno())
                temporary.replace(self.private / name)
            if digest((self.private / "accepted-policy.py").read_bytes()) != sha:
                raise ResearchError("accepted source persistence verification failed")
            directory_fd = os.open(self.private, os.O_RDONLY)
            try: os.fsync(directory_fd)
            finally: os.close(directory_fd)
            self.record("accepted_submission", **accepted)
            self._accepted = deepcopy(accepted)
            self.accepted_event.set()
            return self.accepted
        raise ResearchError("unknown research method")


@dataclass(frozen=True)
class AcceptedPolicy:
    """Trusted coordinator input. Never expose its private path in public context."""
    path: Path
    source: bytes
    sha256: str


def project_context(envelope, *, profile):
    """Public-only full/compact selection from matrix context_projection.mjs.

    Compact is a partial structural view of the journal's already bounded source
    window. Missing/omitted records are not negative evidence. No private reads.
    """
    if profile not in ("full", "compact"):
        raise ValueError("unknown journal context profile")
    if profile == "full" or not isinstance(envelope, dict) or not envelope.get("ok"):
        return envelope
    state = envelope.get("result")
    if not isinstance(state, dict):
        return {"unavailable": True}
    hypotheses = state.get("hypotheses") or []
    selected = ([item for item in hypotheses if item.get("state") == "open"] +
                [item for item in hypotheses if item.get("state") != "open"][-2:])
    def fields(value, names):
        return {name: value[name] for name in names if name in value}
    output = fields(state, ("contract", "budget"))
    output["hypotheses"] = [fields(item,
        ("id", "state", "hypothesis", "prediction", "test") if item.get("state") == "open"
        else ("id", "state", "observed", "revision", "evidence_refs")) for item in selected]
    output["receipts"] = [fields(item, ("id", "operation", "method", "execution_sequence"))
                          for item in (state.get("receipts") or []) if item.get("measured")][-4:]
    candidates = state.get("candidates") or []
    output["candidates"] = [{**fields(item, ("sha256",)), "evidence": [
        fields(proof, ("fold", "complete", "reference", "outcomes")) for proof in item["evidence"]]}
        for item in candidates[-3:]]
    output.update(fields(state, ("accepted", "journal_records")))
    output["omitted"] = {"recent_hypotheses": len(hypotheses) - len(selected),
                         "recent_candidates": max(0, len(candidates) - 3)}
    output["note"] = ("Partial overview of recent records; older open hypotheses can be outside the source window. "
                      "Retrieve details or older records by id. Omission is not negative evidence.")
    return output


FOUNDATION_JOURNAL_INSTRUCTION = b'\n\nExperimental working method\n\nUse a compact append-only journal in MEMORY.md. Before a new gameplay\nmeasurement, record the question and its predicted distinguishing observation.\nAfter the measurement, append the observed result and the resulting decision.\nUse your own organization and keep entries brief. Reuse an existing entry when\nthe measurement belongs to the same question. This instruction adds no tools,\nmandatory experiment count, stop rule, or score for documentation volume.\nKeep all existing information, budget, and policy-selection rules unchanged.\n'


def append_foundation_instruction(run_document, *, variant):
    """Exact voluntary Foundation pilot export delta; adds no enforced tools.

    The matrix Foundation journal contract changes only RUN.md. It preserves
    current-policy selection, gates, tools and absence of automatic context.
    """
    if variant != "foundation-voluntary-journal-v2":
        raise ValueError("unsupported voluntary journal variant")
    if not isinstance(run_document, bytes):
        raise TypeError("RUN.md source must be bytes")
    return run_document + FOUNDATION_JOURNAL_INSTRUCTION
