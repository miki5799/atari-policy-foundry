"""Trusted file-mailbox learning broker and clone-free final evaluator.

The learner never imports this module. Request code runs in PolicyProcess,
not in the trusted simulator. All simulation is charged before execution.
"""
from __future__ import annotations

import json
import re
import tempfile
import os
import time
import threading
from pathlib import Path

from .capabilities.experiments import Experiments, ExperimentError
from .capabilities.evaluations import Evaluations
from .contracts import DevelopmentPanels, PanelError, PanelSelection
from .storage import StorageError, atomic_json, reserve_learning_starts
from .recipes import ResolvedRecipe
from .foundation_storage import BudgetLedger, DurableState, storage_contract as storage
from .foundation_telemetry import BoundedEventWriter, TelemetryFailure
from . import completion
from .capabilities.information import PolicyTestFeedback
from .tool_offers import operations
from .runtime_resources import bounded_resources
import hashlib


FRESH_SEED_BLOCK = 4096


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".broker-", dir=path.parent)
    temp = Path(name)
    try:
        with os.fdopen(fd, "w") as out:
            json.dump(data, out, separators=(",", ":"), allow_nan=False)
            out.write("\n")
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


class Broker:
    def __init__(self, recipe: ResolvedRecipe, capsule, private, deadline, *, runtime=None, policy_factory=None,
                 runtime_identity=None, telemetry=None):
        self.contract = recipe.contract
        self.development_folds = DevelopmentPanels(self.contract["panels"])
        self.capsule, self.private = Path(capsule), Path(private)
        self.storage_contract, self.telemetry_contract = bounded_resources(self.contract)
        if not isinstance(runtime_identity, dict) or not runtime_identity:
            raise ValueError("Durable runs require an explicit frozen runtime identity")
        runtime_identity = json.loads(json.dumps(runtime_identity, allow_nan=False))
        if any((self.private / name).exists() for name in ("budget-ledger.sqlite", "public-history.sqlite")):
            raise ValueError("existing durable broker state cannot be reopened as a fresh run")
        storage.ensure_database_capacity(self.private, self.storage_contract, startup=True)
        if (not isinstance(telemetry, BoundedEventWriter)
                or telemetry.resource.selected != self.telemetry_contract
                or telemetry.resource.storage_config != self.storage_contract
                or telemetry.resource.private != self.private):
            raise ValueError("Foundation telemetry requires its matching lifecycle-owned bounded writer")
        self.finish_request = None
        self.train_origins = {}
        autonomous = self.contract["controller"] == "autonomous"
        self.rpc = operations(self.contract) if autonomous else {
            "status": (None,), "evaluation": ("submit", "result", "cancel")}
        self.feedback = (PolicyTestFeedback(self.contract["feedback"])
                         if autonomous and self.contract["tools"] == "policy-tests" else None)
        self.telemetry = telemetry
        self._telemetry_error = self._external_telemetry_check = None
        self._dispatch_telemetry, self._settlement_telemetry = {}, {}
        if (self.private / "public-history.sqlite").exists():
            raise ValueError("existing broker history cannot be reopened as a fresh run")
        self.private.mkdir(parents=True, exist_ok=True)
        self.deadline, self.frame_budget = deadline, self.contract["learning_native_frames"]
        self.budget_lock = threading.RLock()
        self._fresh_remaining = range(0)
        self._fresh_blocks = []
        self._fresh_issued = 0
        self.charged_frames = self.completed_frames = 0
        self.pause_state = None
        self.budget_ledger = self.durable = None
        self._closed = False
        self._closed_evidence, self._close_errors = {}, []
        if runtime is None:
            from .environments.runtime import Runtime
            runtime = Runtime(self.contract["game"], training=True,
                              sticky_probability=self.contract["sticky_probability"],
                              startup=self.contract["startup"])
        self.runtime = runtime
        if policy_factory is None:
            from .policies.policy_process import PolicyProcess
            policy_factory = lambda source: PolicyProcess(source, policy_contract=self.contract["policy_format"])
        self.policy_factory = policy_factory
        self.development_seeds = self.development_folds.reusable
        self.mailbox = self.capsule / "mailbox"
        for part in ("requests", "responses"):
            (self.mailbox / part).mkdir(parents=True, exist_ok=True)
        self.experiments = Experiments(self)
        self.evaluations = Evaluations(self, self.policy_factory)
        self.journal = None
        if 'research' in self.rpc:
            from .capabilities.journal import Journal
            self.journal = Journal(self)
        try:
            self.budget_ledger = BudgetLedger(self.private / "budget-ledger.sqlite", self.frame_budget,
                                             limits=self.storage_contract)
            self.budget_ledger.restore_folds(self.development_folds)
            self.durable = DurableState(private=self.private, storage_contract=self.storage_contract,
                identity=runtime_identity, connection=self.experiments.db, ledger=self.budget_ledger,
                budget_lock=self.budget_lock, snapshot=self._durable_snapshot, accounting=self.experiments)
            self.durable.checkpoint()
            self._sync_budget()
        except BaseException:
            self.evaluations.close()
            self.experiments.close(commit=False)
            if self.budget_ledger is not None:
                self.budget_ledger.close()
                self.budget_ledger = None
            raise
        self._record_folds()
        if self.telemetry is not None:
            self.telemetry.budget = lambda: {**self.status(), "wall_deadline_unix": self.deadline}
            try:
                self._telemetry_event("broker_opened", boundary="broker_dispatch", resumed=False)
            except BaseException as original:
                # The lifecycle owns the writer. Release native/database owners
                # without pretending a graceful finish after a failed open hook.
                cleanup_errors = []
                for call in (self.evaluations.close, lambda: self.experiments.close(commit=False), self.budget_ledger.close):
                    try:
                        call()
                    except BaseException as error:
                        cleanup_errors.append(type(error).__name__)
                self.budget_ledger = None
                self._closed = True
                self.telemetry.budget = None
                if cleanup_errors:
                    original.add_note("Telemetry initialization cleanup errors: " + ",".join(cleanup_errors))
                raise

    def require_telemetry(self):
        if self.telemetry is not None and self._telemetry_error is None and self._external_telemetry_check is not None:
            try:
                self._external_telemetry_check()
            except Exception as original:
                with self.budget_lock:
                    if self._telemetry_error is None:
                        self._telemetry_error = original
        if self._telemetry_error is not None:
            raise TelemetryFailure(self._telemetry_error) from self._telemetry_error

    def poison_telemetry(self, original):
        with self.budget_lock:
            if self._telemetry_error is None:
                self._telemetry_error = original
        self.require_telemetry()

    def _telemetry_event(self, *args, admission=None, **kwargs):
        if self.telemetry is None:
            return None
        self.require_telemetry()
        rid = kwargs.get("correlation", {}).get("request_id")
        admission = admission or self._dispatch_telemetry.get(rid)
        try:
            return self.telemetry.emit(*args, admission=admission, **kwargs)
        except Exception as original:
            self.poison_telemetry(original)

    def _admit_telemetry(self, count):
        if self.telemetry is None:
            return None
        self.require_telemetry()
        try:
            return self.telemetry.admit(count)
        except Exception as original:
            self.poison_telemetry(original)

    def _settlement_slots(self, request):
        """Source upper bound before receipt/fold claim or native execution."""
        op, method = request.get("op"), request.get("method")
        startup = self.contract["startup"]
        has_start_frames = bool(startup["activation"] or startup["noop_native_frames"])
        if op == "evaluate" or op == "evaluation" and method == "submit":
            if method not in self.rpc.get(op, ()):
                raise ExperimentError("operation unavailable")
            selection, limit, _ = self.evaluations.plan(request, synchronous=op == "evaluate")
            limit = min(limit, self.frame_budget // 4)
            chunk = self.evaluations.CHUNK
            return selection.count * ((limit + chunk - 1) // chunk +
                                           int(has_start_frames))
        if op == "probe":
            # One settlement per action sequence, at most eight; shape is validated later.
            actions = request.get("actions")
            return min(len(actions), 8) if isinstance(actions, list) else 0
        return int(op == "experiment" and (method == "steps" or method in ("reset", "repeat") and has_start_frames))

    def release_telemetry_admission(self, rid):
        # Monotone charges remain; completed producer references can be freed.
        self._dispatch_telemetry.pop(rid, None)

    def event(self, obj):
        # Durable telemetry records broker events; the journal may also observe them.
        if getattr(self, 'journal', None) is not None:
            self.journal.observe_event(obj)

    def status(self):
        with self.budget_lock:
            self._sync_budget()
            return {"seconds_remaining": max(0, self.deadline-time.time()),
                    "charged_native_frames": self.charged_frames,
                    "completed_native_frames": self.completed_frames,
                    "native_frame_budget": self.frame_budget,
                    "development_folds": self.development_folds.snapshot(),
                    **self._foundation_status()}

    PUBLIC_STATUS = ("seconds_remaining", "charged_native_frames", "completed_native_frames",
                     "native_frame_budget", "development_folds", "public_history_bytes",
                     "public_history_byte_budget")

    def public_status(self):
        """The fixed status every learner sees; operational fields stay private."""
        status = self.status()
        return {key: status[key] for key in self.PUBLIC_STATUS}

    def _sync_budget(self):
        if self.budget_ledger is not None:
            totals = self.budget_ledger.totals()
            self.charged_frames = totals["charged_native_frames"]
            self.completed_frames = totals["completed_native_frames"]

    def _foundation_status(self):
        return {"resource_contract": "native-frames-primary-wall-safety-v1",
                "public_history_bytes": self.experiments.history_bytes,
                "public_history_byte_budget": self.experiments.MAX_HISTORY_BYTES,
                **(self.budget_ledger.totals() if self.budget_ledger is not None else self._closed_evidence),
                "public_history_native_frames": self.experiments.public_history_native_frames,
                "storage_contract": self.storage_contract,
                "durable_receipt_bytes": self.durable.receipt_bytes if self.durable else None,
                "durable_receipts": self.durable.receipt_count if self.durable else None,
                "durable_checkpoint_failed": self.durable.failed if self.durable else False,
                "broker_database_bytes": storage.database_size(self.private),
                "broker_close_errors": list(self._close_errors),
                **({"telemetry_failure_type": type(self._telemetry_error).__name__ if self._telemetry_error is not None else None}
                   if self.telemetry_contract is not None else {}),
                "broker_state_contract": "a3.2-durable-storage-v1"}

    def _durable_snapshot(self):
        # DurableState invokes this owner callback under budget_lock and the
        # ledger lock, keeping native state and the settlement prefix together.
        api = self.experiments
        return dict(deadline=self.deadline, frame_budget=self.frame_budget, pause_state=self.pause_state,
                    development_seeds=self.development_seeds,
                    runtime_frames=self.runtime.total_native_frames,
                    runtime_decisions=getattr(self.runtime, "total_decisions", None),
                    sessions=api.sessions, checkpoints=api.checkpoints, branches=api.branches,
                    history_bytes=api.history_bytes, history_rows=api.history_rows,
                    public_history_native_frames=api.public_history_native_frames,
                    max_history_bytes=api.MAX_HISTORY_BYTES,
                    largest_compressed_row_bytes=api.largest_compressed_row_bytes,
                    jobs=[dict(id=j["id"], seeds=j["seeds"], max_decisions=j["max_decisions"],
                               fold=j.get("fold"), workers=j["workers"], policy_sha256=j["policy_sha256"],
                               rows=j["rows"]) for j in self.evaluations.jobs.values()])

    def reserve(self, decisions, request_id):
        return self.reserve_frames(decisions * 4, request_id)

    def reserve_frames(self, frames, request_id):
        with self.budget_lock:
            self.require_telemetry()
            if self._closed or self.evaluations.closed or self.finish_request is not None:
                raise ExperimentError("learning submission already accepted; no new native work")
            if self.durable is not None and self.durable.failed:
                raise ExperimentError("durable state failed; no further execution allowed")
            if time.time() >= self.deadline:
                raise ExperimentError("learning deadline reached")
            lease = None
            if self.telemetry is not None:
                parent = self._dispatch_telemetry.get(request_id)
                try:
                    lease = parent.split(1) if parent is not None else self._admit_telemetry(1)
                except Exception as original:
                    self.poison_telemetry(original)
            if self.budget_ledger is not None:
                try:
                    reservation = self.budget_ledger.reserve(frames, request_id)
                except ValueError as exc:
                    raise ExperimentError(str(exc)) from None
                self._sync_budget()
                if lease is not None:
                    self._settlement_telemetry[reservation.token] = lease
                return reservation
            if self.charged_frames + frames > self.frame_budget:
                raise ExperimentError("native-frame budget exhausted; request a smaller experiment")
            self.charged_frames += frames
            return frames

    def settle(self, reserved, used, *, failed=False):
        request_id = None
        with self.budget_lock:
            if self.budget_ledger is not None:
                if self.telemetry is not None:
                    row = self.budget_ledger.db.execute("SELECT request FROM reservations WHERE id=?", (reserved.token,)).fetchone()
                    request_id = row[0] if row else None
                self.budget_ledger.settle(reserved, used, failed=failed)
                self._sync_budget()
            else:
                self.completed_frames += used
                if not failed:
                    self.charged_frames -= reserved-used
        if self.telemetry is not None:
            lease = self._settlement_telemetry.pop(reserved.token, None)
            self._telemetry_event("budget_settled", admission=lease, boundary="broker_dispatch", succeeded=not failed,
                correlation={"request_id": request_id} if request_id else {}, commit_scope="budget_ledger_only")

    def reconcile(self, reserved, before):
        self.settle(reserved, self.runtime.total_native_frames - before)

    def reset_runtime(self, runtime, seed, request_id):
        frames = len(runtime.startup_actions(seed))
        if not frames:
            return runtime.reset(seed)
        reserved = self.reserve_frames(frames, request_id)
        before = runtime.total_native_frames
        try:
            observation = runtime.reset(seed)
        except BaseException:
            self.settle(reserved, runtime.total_native_frames-before, failed=True)
            raise
        self.settle(reserved, runtime.total_native_frames-before)
        return observation

    def close(self):
        # Stop/join producers before closing the single-owner history database.
        if self._closed:
            return
        errors = []
        def attempt(call):
            try:
                call()
            except BaseException as error:
                errors.append(error)
        attempt(self.evaluations.close)
        if self.durable is not None:
            if not errors and not self.durable.failed:
                attempt(self.durable.checkpoint)
            if self.budget_ledger is not None:
                def retain_budget():
                    self._closed_evidence = self.budget_ledger.totals()
                    self.charged_frames = self._closed_evidence["charged_native_frames"]
                    self.completed_frames = self._closed_evidence["completed_native_frames"]
                attempt(retain_budget)
            # A successful durable checkpoint already committed the complete
            # prefix; close must never commit later partial producer effects.
            attempt(lambda: self.experiments.close(commit=False))
        else:
            attempt(self.experiments.close)
        if self.budget_ledger is not None:
            attempt(self.budget_ledger.close)
            self.budget_ledger = None
        with self.budget_lock:
            self._closed = True
            if self._fresh_blocks:
                attempt(lambda: atomic_json(self.private / "learning-starts.json", {
                    "reserved_ranges": self._fresh_blocks, "issued_starts": self._fresh_issued,
                }))
        if self.telemetry is not None and self._telemetry_error is None:
            attempt(lambda: self._telemetry_event("broker_closed", boundary="broker_dispatch", succeeded=not errors))
        self._close_errors = [type(error).__name__ for error in errors]
        if errors:
            raise errors[0]


    def _record_folds(self):
        write_json(self.private / "development-folds.json", self.development_folds.snapshot())


    def fresh_starts(self, count):
        with self.budget_lock:
            if type(count) is not int or count < 1 or self._closed:
                raise ExperimentError("invalid fresh start request")
            available = self._fresh_remaining
            if count <= len(available):
                starts = tuple(available[:count])
                self._fresh_remaining = available[count:]
            else:
                missing = count - len(available)
                blocks = (missing + FRESH_SEED_BLOCK - 1) // FRESH_SEED_BLOCK
                try:
                    claimed = reserve_learning_starts(self.private.parent, blocks * FRESH_SEED_BLOCK)
                except (StorageError, OSError):
                    raise ExperimentError("fresh start allocation failed") from None
                self._fresh_blocks.append([claimed.start, claimed.stop])
                starts = (*available, *claimed[:missing])
                self._fresh_remaining = claimed[missing:]
            self._fresh_issued += count
            return starts

    def development_selection(self, kind="train", seeds=None, *, claim=False, request_id=None):
        try:
            with self.budget_lock:
                if claim and self.development_folds.fresh:
                    selection = self.development_folds.preview(kind, seeds)
                    return PanelSelection('fresh', 'fresh', self.fresh_starts(selection.count))
                if claim and self.budget_ledger is not None:
                    if request_id is None:
                        raise PanelError("Durable fold claims require an explicit request identity")
                    selection = self.budget_ledger.claim_fold(self.development_folds, kind, seeds, request=request_id)
                else:
                    method = self.development_folds.claim if claim else self.development_folds.preview
                    selection = method(kind, seeds)
                if claim and selection.kind == "validation":
                    self._record_folds()
            return selection
        except PanelError as exc:
            raise ExperimentError(str(exc)) from None


    def evaluate(self, request, request_id):
        """Synchronous view of the same owned job used by asynchronous clients."""
        if any(key in request for key in ("trace_stride", "checkpoint_stride", "event_retention")):
            raise ExperimentError("legacy diagnostic options removed; use public history")
        result = self.evaluations.submit(request, request_id, synchronous=True)
        token = result["job"]
        while token in self.evaluations.jobs:
            self.evaluations.pump()
            if token in self.evaluations.jobs:
                time.sleep(.001)
        return self.evaluations.result(token)


    def probe(self, request, request_id):
        # CLI convenience only: exactly the same handles, history and accounting
        # as Environment.restore/actions. No automatic checkpoint lifecycle.
        api = self.experiments
        handle, seqs = request.get("checkpoint"), request.get("actions")
        api._checkpoint(handle)
        if not isinstance(seqs, list) or not 1 <= len(seqs) <= 8 or any(
                not isinstance(seq, list) or not 1 <= len(seq) <= api.ACTION_CHUNK or any(
                    type(a) is not int or not 0 <= a < 18 for a in seq) for seq in seqs):
            raise ExperimentError("one to eight sequences of 1..256 actions in 0..17 required")
        sid = api.open()["session"]
        branches = []
        try:
            for seq in seqs:
                api.restore(sid, handle)
                branches.append(api.steps(sid, seq, None, request_id)["rows"])
        finally:
            api.dispatch({"method": "close", "session": sid}, request_id)
        return {"branches": branches, "budget": self.public_status(),
                "note": "Action-only probe; policy memory is not restored."}

    def submit_policy(self, request, rid):
        if request != {"op": "finish"}:
            raise ExperimentError("invalid submission request")
        with self.budget_lock:
            self.finish_request = {"request_id": rid}
            self.evaluations.stop("learning policy submitted")
        self.finish_request["policy_error"] = completion.stage_policy(
            self.capsule, self.private / "submitted-policy", policy_contract=self.contract["policy_format"])
        self.event({"type": "policy_submitted", "request": rid})
        self._telemetry_event("policy_submitted", boundary="broker_dispatch", correlation={"request_id": rid})
        return {"status": "submitted"}

    def public_dispatch(self, request, rid):
        self.require_telemetry()
        if self._closed or self.finish_request is not None:
            raise ExperimentError("learning submission already accepted; no new requests")
        op, method = request.get("op"), request.get("method")
        if not isinstance(op, str) or method not in self.rpc.get(op, ()):
            raise ExperimentError("operation unavailable")
        if self.feedback is not None:
            self.feedback.authorize(request)
        if op == "finish":
            return self.submit_policy(request, rid)
        if op == "research":
            return self.journal.dispatch(request)
        if op == "status":
            if request != {"op": "status"}:
                raise ExperimentError("invalid status request")
            result = self.public_status()
        elif op == "evaluate":
            result = self.evaluate(request, rid)
        elif op == "probe":
            result = self.probe(request, rid)
        elif op == "evaluation":
            result = self.evaluations.dispatch(request, rid)
        else:
            result = self.experiments.dispatch(request, rid)
        if self.journal is not None:
            receipt = self.journal.receipt(request, result, rid)
            if receipt is not None:
                result = {**result, 'research_receipt': receipt}
        return result

    def poll_once(self):
        self.require_telemetry()
        if self.finish_request is not None:
            return False
        if self.durable is not None and self.durable.failed:
            raise RuntimeError("Durable state failed; recover the committed prefix before another request")
        progressed = self.evaluations.pump()
        if progressed and self.durable is not None:
            self.durable.checkpoint()
            self._sync_budget()
        self.require_telemetry()
        for part in (self.mailbox, self.mailbox/"requests", self.mailbox/"responses"):
            if part.is_symlink() or part.resolve() != part.absolute():
                raise RuntimeError("mailbox directory boundary changed")
        for path in sorted((self.mailbox/"requests").glob("*.json")):
            rid = path.stem
            if not re.fullmatch(r"[a-f0-9-]{32,36}",rid):
                continue
            if (self.mailbox/"responses"/(rid+".json")).exists():
                continue
            receipt_started = False
            request = {}
            if self.telemetry is not None:
                self._dispatch_telemetry[rid] = self._admit_telemetry(5)
            try:
                if path.is_symlink() or path.stat().st_size > 300_000:
                    raise ValueError("invalid request file")
                request = json.loads(path.read_text())
                if not isinstance(request, dict):
                    request = {}
                    raise ValueError("invalid request object")
                if self.telemetry is not None:
                    consumed = self.experiments.db.execute("SELECT 1 FROM broker_receipts WHERE id=?", (rid,)).fetchone()
                    slots = 0 if consumed else self._settlement_slots(request)
                    if slots:
                        self._dispatch_telemetry[rid].absorb(self._admit_telemetry(slots))
                self._telemetry_event("mailbox_request_received", boundary="broker_dispatch", correlation={"request_id": rid})
                storage.ensure_database_capacity(self.private, self.storage_contract)
                retained = self.durable.begin(rid, request) if self.durable else None
                receipt_started = self.durable is not None and retained is None
                self._telemetry_event("effect_replayed" if retained is not None else "effect_started", boundary="broker_dispatch",
                    correlation={"request_id": rid}, outcome=("uncertain" if "effect_evidence" in retained else "committed" if retained.get("ok") else "failed") if retained is not None else None)
                response = retained if retained is not None else {"ok": True, "result": self.public_dispatch(request, rid)}
            except Exception as exc:
                if request.get("op") == "finish" and self.finish_request is not None:
                    raise
                # Never return privileged stack traces, filesystem or simulator repr.
                message = str(exc) if isinstance(exc, ExperimentError) else "request failed; inspect your policy or ask for a smaller experiment."
                response={"ok":False,"error":type(exc).__name__ + ": " + message}
                self.event({"type":"request_failed","request":rid,"error":type(exc).__name__+": "+str(exc)[:1000]})
                self._telemetry_event("mailbox_request_failed", boundary="broker_dispatch", correlation={"request_id": rid}, error_type=type(exc).__name__)
            self.require_telemetry()
            if self.durable is not None and self.durable.failed:
                raise RuntimeError("Durable checkpoint failed before response publication")
            if receipt_started:
                self.durable.complete(rid, response)
                self._sync_budget()
                self._telemetry_event("effect_committed", boundary="broker_dispatch", correlation={"request_id": rid},
                    succeeded=response["ok"], commit_scope="dispatch_reply_checkpoint")
            if self.feedback is not None and request != {"op": "finish"}:
                try:
                    response = self.feedback.project(self, request, response, rid)
                except Exception as error:
                    self.event({"type": "information_projection_failed", "error_type": type(error).__name__})
                    response = {"ok": False, "error": "information_projection_failed"}
            write_json(self.mailbox/"responses"/(rid+".json"),response)
            self._telemetry_event("response_published", boundary="broker_dispatch", correlation={"request_id": rid}, succeeded=response["ok"])
            if not any(job["request"] == rid and not self.evaluations._finished(job) for job in self.evaluations.jobs.values()):
                self.release_telemetry_admission(rid)
            return True
        return progressed
