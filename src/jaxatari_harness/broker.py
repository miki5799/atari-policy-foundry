"""Trusted file-mailbox learning broker and clone-free final evaluator.

The learner never imports this module. Request code runs in PolicyProcess,
not in the trusted simulator. All simulation is charged before execution.
"""
from __future__ import annotations

import json
import re
import secrets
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
from .foundation_storage import BudgetLedger, storage_contract as storage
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
        self.runtime_identity = runtime_identity
        if any((self.private / name).exists() for name in ("budget-ledger.sqlite", "public-history.sqlite")):
            raise ValueError("existing durable broker state cannot be reopened as a fresh run")
        storage.ensure_database_capacity(self.private, self.storage_contract, startup=True)
        if (not isinstance(telemetry, BoundedEventWriter)
                or telemetry.resource.selected != self.telemetry_contract
                or telemetry.resource.storage_config != self.storage_contract
                or telemetry.resource.private != self.private):
            raise ValueError("Foundation telemetry requires its matching lifecycle-owned bounded writer")
        self.finish_request = None
        self.before_submission = None
        self.learner_checkpoint = None
        self.mailbox_tool_call = None
        self.train_origins = {}
        self.tested_candidates = []
        self.last_tested_candidate = None
        autonomous = self.contract["controller"] == "autonomous"
        self.rpc = operations(self.contract)
        projection = self.contract.get("information_projection")
        if autonomous and projection == "study-v1":
            self.feedback = PolicyTestFeedback(
                self.contract["feedback"],
                projection="study-v1",
                restrict_histories=(self.contract["tools"] == "policy-tests"),
            )
        elif autonomous and self.contract["tools"] == "policy-tests":
            self.feedback = PolicyTestFeedback(self.contract["feedback"])
        else:
            self.feedback = None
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
        self.budget_ledger = None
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
            self._sync_budget()
        except BaseException:
            self.evaluations.close()
            self.experiments.close(commit=False)
            if self.budget_ledger is not None:
                self.budget_ledger.close()
                self.budget_ledger = None
            raise
        self._record_folds()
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
        if self._telemetry_error is None and self._external_telemetry_check is not None:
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
        self.require_telemetry()
        rid = kwargs.get("correlation", {}).get("request_id")
        admission = admission or self._dispatch_telemetry.get(rid)
        try:
            return self.telemetry.emit(*args, admission=admission, **kwargs)
        except Exception as original:
            self.poison_telemetry(original)

    def _admit_telemetry(self, count):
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
                "broker_database_bytes": storage.database_size(self.private),
                "broker_close_errors": list(self._close_errors),
                "telemetry_failure_type": type(self._telemetry_error).__name__ if self._telemetry_error is not None else None,
                "broker_state_contract": "ledger-history-v2"}

    def reserve(self, decisions, request_id):
        return self.reserve_frames(decisions * 4, request_id)

    def reserve_frames(self, frames, request_id):
        with self.budget_lock:
            self.require_telemetry()
            if self._closed or self.evaluations.closed or self.finish_request is not None:
                raise ExperimentError("learning submission already accepted; no new native work")
            if time.time() >= self.deadline:
                raise ExperimentError("learning deadline reached")
            lease = None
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
                row = self.budget_ledger.db.execute("SELECT request FROM reservations WHERE id=?", (reserved.token,)).fetchone()
                request_id = row[0] if row else None
                self.budget_ledger.settle(reserved, used, failed=failed)
                self._sync_budget()
            else:
                self.completed_frames += used
                if not failed:
                    self.charged_frames -= reserved-used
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
        if self.budget_ledger is not None:
            def retain_budget():
                self._closed_evidence = self.budget_ledger.totals()
                self.charged_frames = self._closed_evidence["charged_native_frames"]
                self.completed_frames = self._closed_evidence["completed_native_frames"]
            attempt(retain_budget)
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
        if self._telemetry_error is None:
            attempt(lambda: self._telemetry_event("broker_closed", boundary="broker_dispatch", succeeded=not errors))
        self._close_errors = [type(error).__name__ for error in errors]
        if errors:
            raise errors[0]


    def _write_tested_candidates(self):
        write_json(self.private / "tested-candidates.json", {
            "schema_version": 2,
            "fallback_rule": "valid_n>=1",
            "last_tested_candidate": self.last_tested_candidate,
            "candidates": self.tested_candidates,
        })

    def record_tested_candidate(self, digest, *, job, fold, request_id, planned_denominator=None):
        """Record an admitted policy-test submission without advancing fallback eligibility."""
        if self.contract.get("selection") != "submitted-or-last-tested":
            return
        with self.budget_lock:
            entry = {
                "index": len(self.tested_candidates) + 1,
                "policy_sha256": digest,
                "job": job,
                "fold": fold,
                "request_id": request_id,
                "state": "submitted",
                "scoring_status": None,
                "valid_n": 0,
                "planned_denominator": planned_denominator,
                "fallback_eligible": False,
                "recorded_at_unix": time.time(),
            }
            self.tested_candidates.append(entry)
            self._write_tested_candidates()

    def record_candidate_outcome(self, job, result):
        """Update a submitted candidate with its completed evaluation outcome and advance fallback if eligible."""
        if self.contract.get("selection") != "submitted-or-last-tested":
            return
        scoring = result.get("scoring") or {}
        valid_n = scoring.get("valid_n", 0)
        eligible = type(valid_n) is int and valid_n >= 1
        with self.budget_lock:
            for entry in reversed(self.tested_candidates):
                if entry["job"] == job:
                    entry.update(
                        state=result.get("status"),
                        scoring_status=scoring.get("status"),
                        valid_n=valid_n if type(valid_n) is int else 0,
                        planned_denominator=scoring.get("planned_denominator", entry.get("planned_denominator")),
                        fallback_eligible=eligible,
                        completed_at_unix=time.time(),
                    )
                    if eligible:
                        self.last_tested_candidate = entry["policy_sha256"]
                    break
            self._write_tested_candidates()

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
            if self.learner_checkpoint is not None:
                self.learner_checkpoint()
            self.evaluations.pump()
            if token in self.evaluations.jobs:
                time.sleep(.001)
        return self.evaluations.result(token)


    def submit_policy(self, request, rid):
        if request != {"op": "finish"}:
            raise ExperimentError("invalid submission request")
        with self.budget_lock:
            self.finish_request = {"request_id": rid}
            self.evaluations.stop("learning policy submitted")
        if self.before_submission is not None:
            self.before_submission()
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
        elif op == "evaluation":
            result = self.evaluations.dispatch(request, rid)
        else:
            result = self.experiments.dispatch(request, rid)
        if self.journal is not None:
            receipt = self.journal.receipt(request, result, rid)
            if receipt is not None:
                result = {**result, 'research_receipt': receipt}
        return result

    def _handle_request(self, rid, load_request, *, publish_path=None):
        """Execute one broker request through the single telemetry, permission and projection path."""
        dispatched = False
        request = {}
        self._dispatch_telemetry[rid] = self._admit_telemetry(5)
        try:
            request = load_request()
            if not isinstance(request, dict):
                request = {}
                raise ValueError("invalid request object")
            slots = self._settlement_slots(request)
            if slots:
                self._dispatch_telemetry[rid].absorb(self._admit_telemetry(slots))
            correlation = {"request_id": rid}
            labels = {}
            if self.mailbox_tool_call is not None:
                correlation["tool_call_id"] = self.mailbox_tool_call
                labels["correlation_status"] = "observed_during_tool"
            self._telemetry_event("mailbox_request_received", boundary="broker_dispatch", correlation=correlation, **labels)
            storage.ensure_database_capacity(self.private, self.storage_contract)
            # Retain bounded dispatch labels, never request bodies or policy sources.
            def label(value):
                return value if isinstance(value, str) and re.fullmatch(r"[a-z_]{1,32}", value) else None
            self._telemetry_event("effect_started", boundary="broker_dispatch", correlation={"request_id": rid},
                operation=label(request.get("op")), method=label(request.get("method")))
            dispatched = True
            response = {"ok": True, "result": self.public_dispatch(request, rid)}
        except Exception as exc:
            if request.get("op") == "finish" and self.finish_request is not None:
                raise
            # Never return privileged stack traces, filesystem or simulator repr.
            message = str(exc) if isinstance(exc, ExperimentError) else "request failed; inspect your policy or ask for a smaller experiment."
            response = {"ok": False, "error": type(exc).__name__ + ": " + message}
            self.event({"type": "request_failed", "request": rid, "error": type(exc).__name__ + ": " + str(exc)[:1000]})
            self._telemetry_event("mailbox_request_failed", boundary="broker_dispatch", correlation={"request_id": rid}, error_type=type(exc).__name__)
        self.require_telemetry()
        if dispatched:
            self._sync_budget()
            self._telemetry_event("effect_committed", boundary="broker_dispatch", correlation={"request_id": rid},
                succeeded=response["ok"], commit_scope="dispatch_reply")
        if self.feedback is not None and request != {"op": "finish"}:
            try:
                response = self.feedback.project(self, request, response, rid)
            except Exception as error:
                self.event({"type": "information_projection_failed", "error_type": type(error).__name__})
                response = {"ok": False, "error": "information_projection_failed"}
        if publish_path is not None:
            write_json(publish_path, response)
        self._telemetry_event("response_published", boundary="broker_dispatch", correlation={"request_id": rid}, succeeded=response["ok"])
        if not any(job["request"] == rid and not self.evaluations._finished(job) for job in self.evaluations.jobs.values()):
            self.release_telemetry_admission(rid)
        return response

    def dispatch_direct(self, request):
        """In-process entry point for native APF tool handlers sharing the exact mailbox path."""
        self.require_telemetry()
        if self.finish_request is not None:
            return {"ok": False, "error": "ExperimentError: learning submission already accepted; no new requests"}
        if self.evaluations.pump():
            self._sync_budget()
        rid = secrets.token_hex(16)
        return self._handle_request(rid, lambda: dict(request) if isinstance(request, dict) else request)

    def poll_once(self):
        self.require_telemetry()
        if self.finish_request is not None:
            return False
        progressed = self.evaluations.pump()
        if progressed:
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

            def read_mailbox_request(req_path=path):
                if req_path.is_symlink() or req_path.stat().st_size > 300_000:
                    raise ValueError("invalid request file")
                return json.loads(req_path.read_text())

            self._handle_request(rid, read_mailbox_request, publish_path=self.mailbox / "responses" / (rid + ".json"))
            return True
        return progressed
