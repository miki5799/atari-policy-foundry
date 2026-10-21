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
from .contracts import DevelopmentPanels, PanelError
from .recipes import ResolvedRecipe
from .foundation_storage import BudgetLedger, DurableState, storage_contract as storage
from .foundation_telemetry import BoundedEventWriter, TelemetryFailure, telemetry_contract as instrumentation
from . import completion
from .capabilities.information import InformationBoundary
from .capabilities.interaction import InteractionBoundary
from .evaluation_foundation import scored_episode, scored_panel
import hashlib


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


class PolicyValidationError(ValueError):
    """Fixed public preflight failure without privileged details."""


class Broker:
    def __init__(self, recipe: ResolvedRecipe, capsule, private, deadline, *, runtime=None, policy_factory=None,
                 runtime_identity=None, telemetry=None):
        self.profile = recipe.as_dict()["profile"]
        self.a2_api = self.profile["public_api"] in ("baseline-a", "baseline-a2")
        self.development_folds = DevelopmentPanels(self.profile["panels"], **self.profile["panel_contract"])
        self.protected_folds = bool(self.development_folds.protected)
        self.capsule, self.private = Path(capsule), Path(private)
        foundation = self.profile.get("foundation_contract") or {}
        selected = self.profile.get("storage_contract", foundation.get("storage_contract"))
        if (self.profile.get("storage_contract") is not None and foundation.get("storage_contract") is not None
                and self.profile["storage_contract"] != foundation["storage_contract"]):
            raise ValueError("conflicting Foundation storage contracts")
        self.storage_contract = storage.validate(selected, self.profile["learning_native_frames"]) if selected is not None else None
        if self.storage_contract:
            if not isinstance(runtime_identity, dict) or not runtime_identity:
                raise ValueError("Durable runs require an explicit frozen runtime identity")
            runtime_identity = json.loads(json.dumps(runtime_identity, allow_nan=False))
            if self.development_folds.reusable_kind != "exploration":
                raise ValueError("Foundation durable folds require exploration as the reusable kind")
            if any((self.private / name).exists() for name in ("budget-ledger.sqlite", "public-history.sqlite")):
                raise ValueError("existing durable broker state cannot be reopened as a fresh run")
            storage.ensure_database_capacity(self.private, self.storage_contract, startup=True)
        selected_telemetry = self.profile.get("telemetry_contract", foundation.get("telemetry_contract"))
        if (self.profile.get("telemetry_contract") is not None and foundation.get("telemetry_contract") is not None
                and self.profile["telemetry_contract"] != foundation["telemetry_contract"]):
            raise ValueError("conflicting Foundation telemetry contracts")
        self.telemetry_contract = (instrumentation.validate_contract(selected_telemetry, self.profile["learning_native_frames"])
                                   if selected_telemetry is not None else None)
        if self.telemetry_contract is not None:
            if self.storage_contract is None:
                raise ValueError("Instrumented composition requires bounded durable storage")
            if (not isinstance(telemetry, BoundedEventWriter)
                    or telemetry.resource.selected != self.telemetry_contract
                    or telemetry.resource.storage_config != self.storage_contract
                    or telemetry.resource.private != self.private):
                raise ValueError("Foundation telemetry requires its matching lifecycle-owned bounded writer")
        elif telemetry is not None:
            raise ValueError("bounded broker telemetry requires an explicit Foundation telemetry contract")
        self.completion_contract = self.profile.get("completion_contract")
        if self.completion_contract is not None and (self.completion_contract != completion.contract()
                or self.storage_contract is None or self.telemetry_contract is None):
            raise ValueError("Held finish requires its explicit fresh durable/instrumented composition")
        self.finish_request = None
        selected_information = self.profile.get("information_contract")
        if selected_information is not None and self.completion_contract is None:
            raise ValueError("Information contrast requires fresh held-finish, without resume")
        self.information = (InformationBoundary(selected_information, self.profile["panels"],
                                               self.profile["learning_native_frames"], profile=self.profile)
                            if selected_information is not None else None)
        selected_interaction = self.profile.get("interaction_contract")
        if selected_interaction is not None and selected_information is not None:
            raise ValueError("Interaction and information contracts are distinct treatments")
        self.interaction = InteractionBoundary(selected_interaction) if selected_interaction is not None else None
        self.telemetry = telemetry
        self._telemetry_error = self._external_telemetry_check = None
        self._dispatch_telemetry, self._settlement_telemetry = {}, {}
        if (self.private / "public-history.sqlite").exists():
            raise ValueError("existing broker history cannot be reopened as a fresh run")
        self.private.mkdir(parents=True, exist_ok=True)
        self.deadline, self.frame_budget = deadline, self.profile["learning_native_frames"]
        self.budget_lock = threading.RLock()
        self.charged_frames = self.completed_frames = 0
        self.pause_state = None
        self.budget_ledger = self.durable = None
        self._closed = False
        self._closed_evidence, self._close_errors = {}, []
        if runtime is None:
            from .environments.runtime import Runtime
            runtime = Runtime(self.profile["game"], training=True,
                              sticky_probability=self.profile["sticky_probability"],
                              startup_noops=self.profile.get("startup_noops"),
                              native_seed_mapping=self.profile["native_seed_mapping"])
        self.runtime = runtime
        if policy_factory is None:
            from .policies.policy_process import PolicyProcess
            policy_factory = lambda source: PolicyProcess(source, policy_contract=self.profile["policy_format"])
        self.policy_factory = policy_factory
        self.development_seeds = self.development_folds.reusable
        self.mailbox = self.capsule / "mailbox"
        for part in ("requests", "responses"):
            (self.mailbox / part).mkdir(parents=True, exist_ok=True)
        self.experiments = Experiments(self)
        self.events = self.private / "training-events.jsonl"
        self.evaluations = Evaluations(self, self.policy_factory)
        self.minimal = None
        if self.profile["public_api"] == "minimal-v1":
            from .capabilities.minimal import MinimalCapabilities
            self.minimal = MinimalCapabilities(self, **self.profile["minimal_contract"])
        self.journal = None
        if self.profile.get('journal_contract') == 'opencode-reimagined-v1':
            from .capabilities.journal import Journal
            self.journal = Journal(self, variant=self.profile['journal_contract'])
        if self.storage_contract:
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
        if self.protected_folds:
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
        op = request.get("op")
        if op == "evaluate" or op == "evaluation" and request.get("method") == "submit":
            seeds = request.get("seeds")
            if self.information is not None and request.get("fold", "exploration") == "exploration" and seeds is None:
                seeds = self.information.exploration
            selection = self.development_selection(request.get("fold", "exploration"), seeds)
            limit = request.get("max_decisions", 3000)
            if type(limit) is not int or not 1 <= limit <= self.frame_budget // 4:
                raise ExperimentError("invalid decision limit")
            chunk = self.experiments.ACTION_CHUNK if op == "evaluate" else self.evaluations.CHUNK
            return len(selection.seeds) * ((limit + chunk - 1) // chunk)
        return int(op == "experiment" and request.get("method") == "steps")

    def release_telemetry_admission(self, rid):
        # Monotone charges remain; completed producer references can be freed.
        self._dispatch_telemetry.pop(rid, None)

    @property
    def public_contract(self):
        """Advertise implemented RPC only; journal hooks require their own port."""
        capabilities = set(self.profile['capabilities'])
        if self.interaction is not None and self.interaction.arm == "rollout":
            return {"folds": list(self.profile["panels"]), "rpc": {"status": [None],
                "evaluate": [None], "experiment": ["history"]}, "journal_hooks": []}
        if self.information is not None:
            rpc = {"status": [None], "evaluate": [None], "evaluation": ["submit", "result", "cancel", "release"],
                   "finish": [None]}
            if self.information.arm == "trajectory":
                rpc["experiment"] = ["history"]
            return {"folds": list(self.profile["panels"]), "rpc": rpc, "journal_hooks": []}
        rpc = {'status':[None]}
        if self.minimal is not None:
            rpc.update(evaluate=[None], probe=[None])
        else:
            if self.a2_api or self.profile['public_api'] in ('classic-v4','sessions-v3'):
                rpc['evaluate'] = [None]
            if self.profile.get('asynchronous_evaluation', True):
                rpc['evaluation'] = ['submit','result','cancel']
                if self.evaluations.retained_jobs: rpc['evaluation'].append('release')
            if 'sessions' in capabilities:
                rpc['experiment'] = ['open','limits','reset','observe','steps','close']
                if 'public-history' in capabilities: rpc['experiment'].append('history')
                if 'checkpoints' in capabilities: rpc['experiment'] += ['clone','restore','release']
            if 'probe' in capabilities: rpc['probe'] = [None]
        hooks = []
        if self.journal is not None:
            rpc['research'] = ['declare','result','context','submit']
            hooks = ['append-only-research-records','exact-source-submission','accepted-source-freeze']
        return {'folds':list(self.profile['panels']), 'rpc':rpc, 'journal_hooks':hooks}

    def select_seeds(self, seeds):
        if not isinstance(seeds, list) or not 1 <= len(seeds) <= 8:
            raise ExperimentError("choose one to eight seeds from the development pool")
        if any(type(seed) is not int or seed < 0 for seed in seeds) or len(set(seeds)) != len(seeds):
            raise ExperimentError("seeds must be distinct nonnegative integers")
        if not set(seeds).issubset(self.development_seeds):
            raise ExperimentError("choose one to eight seeds from the development pool")
        return tuple(seeds)

    def event(self, obj):
        if self.telemetry_contract is not None:
            return
        if getattr(self, 'journal', None) is not None:
            self.journal.observe_event(obj)
        with self.events.open("a") as f:
            f.write(json.dumps({"time": time.time(), **obj}, allow_nan=False) + "\n")

    def status(self):
        with self.budget_lock:
            self._sync_budget()
            return {"seconds_remaining": max(0, self.deadline-time.time()),
                    "charged_native_frames": self.charged_frames,
                    "completed_native_frames": self.completed_frames,
                    "native_frame_budget": self.frame_budget,
                    **({"development_folds": self.development_folds.snapshot()} if self.protected_folds else {"development_seeds": list(self.development_seeds)}),
                    **self._foundation_status()}

    def _sync_budget(self):
        if self.budget_ledger is not None:
            totals = self.budget_ledger.totals()
            self.charged_frames = totals["charged_native_frames"]
            self.completed_frames = totals["completed_native_frames"]

    def _foundation_status(self):
        if self.storage_contract is None:
            return {}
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
                               fold=j["fold"], workers=j["workers"], policy_sha256=j["policy_sha256"],
                               rows=j["rows"]) for j in self.evaluations.jobs.values()])

    def reserve(self, decisions, request_id):
        with self.budget_lock:
            self.require_telemetry()
            if self.finish_request is not None:
                raise ExperimentError("learning finish already held; no new native work")
            if self.durable is not None and self.durable.failed:
                raise ExperimentError("durable state failed; no further execution allowed")
            if time.time() >= self.deadline:
                raise ExperimentError("learning deadline reached")
            frames = decisions * 4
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
        if self.profile.get('startup_noops') is None:
            return runtime.reset(seed)
        reserved = self.reserve(runtime.start_noops(seed), request_id)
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
        if self.minimal is not None:
            attempt(self.minimal.close)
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
        self._closed = True
        self._close_errors = [type(error).__name__ for error in errors]
        if self.telemetry is not None and self._telemetry_error is None:
            attempt(lambda: self._telemetry_event("broker_closed", boundary="broker_dispatch", succeeded=not errors))
        self._close_errors = [type(error).__name__ for error in errors]
        if errors:
            raise errors[0]


    def _record_folds(self):
        write_json(self.private / "development-folds.json", self.development_folds.snapshot())


    def development_selection(self, kind="exploration", seeds=None, *, claim=False, request_id=None):
        try:
            with self.budget_lock:
                if claim and self.budget_ledger is not None:
                    if request_id is None:
                        raise PanelError("Durable fold claims require an explicit request identity")
                    selection = self.budget_ledger.claim_fold(self.development_folds, kind, seeds, request=request_id)
                else:
                    method = self.development_folds.claim if claim else self.development_folds.preview
                    selection = method(kind, seeds)
                if claim and selection.kind != self.development_folds.reusable_kind:
                    self._record_folds()
            return selection
        except PanelError as exc:
            raise ExperimentError(str(exc)) from None


    def evaluate(self, request, request_id):
        if self.information is not None or (self.interaction is not None and self.interaction.arm == "rollout"):
            return self._evaluate_information(request, request_id)
        source = request["source"]
        if not isinstance(source, str) or len(source.encode()) > 200_000:
            raise ValueError("single-file policy must be at most 200 KB")
        kind, requested_seeds = request.get("fold", "exploration"), request.get("seeds")
        if self.profile.get('deterministic_kangaroo_contract') and kind != 'exploration':
            raise ExperimentError('deterministic Kangaroo has no generalization folds')
        if self.profile.get('deterministic_donkeykong_contract') and kind != 'exploration':
            raise ExperimentError('deterministic Donkey Kong has no generalization folds')
        if self.profile.get('seedbreadth_contract') and kind != 'exploration':
            raise ExperimentError('seed-breadth study has no protected development folds')
        if self.profile.get('fixed_development_kingkong_contract') and kind != 'exploration':
            raise ExperimentError('fixed-seed King Kong has no protected development folds')
        if self.profile.get('deterministic_pong_contract') and kind not in ('exploration', 'development_pool'):
            raise ExperimentError('deterministic Pong has no generalization folds')
        if not self.protected_folds:
            kind = self.development_folds.reusable_kind
            requested_seeds = request.get("seeds", [0])
        self.development_selection(kind, requested_seeds)
        limit = request.get("max_decisions", 3000)
        if type(limit) is not int or not 1 <= limit <= self.frame_budget // 4:
            raise ExperimentError("invalid decision limit")
        if any(key in request for key in ("trace_stride", "checkpoint_stride", "event_retention")):
            raise ExperimentError("legacy diagnostic options removed; use public history and explicit checkpoints")
        if not source.strip():
            raise PolicyValidationError("empty policy source; define Policy() and act(observation); zero frames reserved")
        if time.time() >= self.deadline:
            raise ExperimentError("learning deadline reached")
        # Compile, instantiate, check the callable interface and reset only in
        # the disposable sandboxed worker. No simulator observation/step is
        # needed; invalid submissions reserve zero frames. Wall time still runs.
        validator = None
        try:
            validator = self.policy_factory(source)
            validator.reset()
        except Exception as exc:
            reason = {"syntax": "policy syntax is invalid",
                      "interface": "define callable Policy() and act(observation) accepting one observation",
                      "initialization": "isolated policy initialization failed",
                      "reset": "isolated policy reset() failed",
                      "timeout": "isolated initialization or reset() timed out"}.get(
                          getattr(exc, "category", None), "isolated policy initialization or reset could not complete")
            raise PolicyValidationError(reason + "; zero frames reserved") from None
        finally:
            if validator is not None:
                validator.close()
        selection = self.development_selection(kind, requested_seeds, claim=True, request_id=request_id)
        seeds = list(selection.seeds)
        fold_metadata = {"fold":selection.name} if self.protected_folds else {}
        digest = hashlib.sha256(source.encode()).hexdigest()
        candidate = self.private / "candidates" / (digest + ".py")
        candidate.parent.mkdir(exist_ok=True)
        if not candidate.exists():
            candidate.write_text(source)
        self.event({"type": "candidate", "request": request_id, "sha256": digest,
                    **fold_metadata, "seeds": seeds, "max_decisions": limit})
        episodes = []
        api = self.experiments
        sid = api.open()["session"]
        try:
            for seed in seeds:
                initial = api.reset(sid, seed, limit, allow_protected=kind != "exploration", request_id=request_id)
                startup = ({key: initial[key] for key in ('start_noops', 'startup_native_frames')}
                           if self.profile.get('startup_noops') is not None else {})
                if initial['terminated']:
                    episodes.append(dict(seed=seed, **{'return':0.0}, decisions=0,
                        native_frames=initial['startup_native_frames'], outcome='game_over',
                        history=initial['history'], **startup))
                    continue
                reward_sum, decisions = 0.0, 0
                worker = self.policy_factory(source)
                try:
                    worker.reset()
                    while decisions < limit:
                        result = api.steps(sid, [0] * min(api.ACTION_CHUNK, limit-decisions),
                                           None, request_id, worker=worker)
                        reward_sum += sum(row["reward"] for row in result["rows"])
                        decisions += len(result["rows"])
                        if result["terminated"] or result["truncated"]:
                            break
                    episodes.append(dict(seed=seed, **{"return": reward_sum}, decisions=decisions,
                        outcome=result["rows"][-1]["termination_reason"], history=result["history"],
                        **({"native_frames":result["rows"][-1]["episode_native_frames"]} if startup else {}), **startup))
                finally:
                    worker.close()
        finally:
            api.dispatch({"method": "close", "session": sid}, request_id)
        self.event({"type": "evaluation_completed", "request": request_id,
                    "episodes": episodes, **self.status()})
        return {**fold_metadata, "episodes": episodes, "budget": self.status()}


    def _evaluate_information(self, request, request_id):
        source = request["source"]
        if not isinstance(source, str) or len(source.encode()) > 200_000:
            raise ValueError("single-file policy must be at most 200 KB")
        kind, requested_seeds = request.get("fold", "exploration"), request.get("seeds")
        if self.profile.get('deterministic_kangaroo_contract') and kind != 'exploration':
            raise ExperimentError('deterministic Kangaroo has no generalization folds')
        if self.profile.get('deterministic_donkeykong_contract') and kind != 'exploration':
            raise ExperimentError('deterministic Donkey Kong has no generalization folds')
        if self.profile.get('seedbreadth_contract') and kind != 'exploration':
            raise ExperimentError('seed-breadth study has no protected development folds')
        if self.profile.get('fixed_development_kingkong_contract') and kind != 'exploration':
            raise ExperimentError('fixed-seed King Kong has no protected development folds')
        if self.profile.get('deterministic_pong_contract') and kind not in ('exploration', 'development_pool'):
            raise ExperimentError('deterministic Pong has no generalization folds')
        self.development_selection(kind, requested_seeds)
        limit = request.get("max_decisions", 3000)
        if type(limit) is not int or not 1 <= limit <= self.frame_budget // 4:
            raise ExperimentError("invalid decision limit")
        if any(key in request for key in ("trace_stride", "checkpoint_stride", "event_retention")):
            raise ExperimentError("legacy diagnostic options removed; use public history and explicit checkpoints")
        if not source.strip():
            raise PolicyValidationError("empty policy source; define Policy() and act(observation); zero frames reserved")
        if time.time() >= self.deadline:
            raise ExperimentError("learning deadline reached")
        # Compile, instantiate, check the callable interface and reset only in
        # the disposable sandboxed worker. No simulator observation/step is
        # needed; invalid submissions reserve zero frames. Wall time still runs.
        validator = None
        try:
            validator = self.policy_factory(source)
            validator.reset()
        except Exception as exc:
            reason = {"syntax": "policy syntax is invalid",
                      "interface": "define callable Policy() and act(observation) accepting one observation",
                      "initialization": "isolated policy initialization failed",
                      "reset": "isolated policy reset() failed",
                      "timeout": "isolated initialization or reset() timed out"}.get(
                          getattr(exc, "category", None), "isolated policy initialization or reset could not complete")
            raise PolicyValidationError(reason + "; zero frames reserved") from None
        finally:
            if validator is not None:
                validator.close()
        selection = self.development_selection(kind, requested_seeds, claim=True, request_id=request_id)
        seeds = list(selection.seeds)
        digest = hashlib.sha256(source.encode()).hexdigest()
        candidate = self.private / "candidates" / (digest + ".py")
        candidate.parent.mkdir(exist_ok=True)
        if not candidate.exists():
            candidate.write_text(source)
        self.event({"type": "candidate", "request": request_id, "sha256": digest,
                    "fold": selection.name, "seeds": seeds, "max_decisions": limit})
        episodes = []
        reporting_errors = []
        api = self.experiments
        sid = api.open()["session"]
        try:
            for seed in seeds:
                record = dict(seed=seed, status="failed", **{"return": 0.0}, decisions=0, native_frames=0)
                worker = None
                try:
                    api.reset(sid, seed, limit, allow_protected=kind != "exploration")
                    worker = self.policy_factory(source)
                    worker.reset()
                    while record["decisions"] < limit:
                        result = api.steps(sid, [0] * min(api.ACTION_CHUNK, limit-record["decisions"]),
                                           None, request_id, worker=worker)
                        record["return"] += sum(row["reward"] for row in result["rows"])
                        record["decisions"] += len(result["rows"])
                        record["native_frames"] += sum(row["native_frames"] for row in result["rows"])
                        record["history"] = result["history"]
                        if result["terminated"] or result["truncated"]:
                            record.update(status="completed", outcome=result["rows"][-1]["termination_reason"])
                            break
                except Exception as exc:
                    record.update(status="failed", outcome="unknown_execution_error",
                                  error="isolated policy or environment execution failed",
                                  prefix_accounting_complete=False,
                                  prefix_scope="Known successful response chunks only; reconcile any failed chunk with retained public history/budget.")
                    self.event({"type": "evaluation_episode_failed", "request": request_id, "seed": seed,
                                "error": type(exc).__name__+": "+str(exc)[:1000]})
                finally:
                    if worker is not None:
                        try: worker.close()
                        except Exception:
                            record.update(reporting_status="failed", cleanup_error="policy cleanup failed")
                    episodes.append(scored_episode(record, native_frame_horizon=limit*self.profile["action_repeat"],
                                                   max_decisions=limit, action_repeat=self.profile["action_repeat"]))
        finally:
            try:
                api.dispatch({"method": "close", "session": sid}, request_id)
            except Exception as exc:
                reporting_errors.append("evaluation session cleanup failed; recorded gameplay retained")
                self.event({"type": "evaluation_cleanup_failed", "request": request_id,
                            "error": type(exc).__name__+": "+str(exc)[:1000]})
        self.event({"type": "evaluation_completed", "request": request_id,
                    "episodes": episodes, "reporting_errors": reporting_errors, **self.status()})
        return {"fold": selection.name, "budget": self.status(),
                **scored_panel(episodes, expected_seeds=seeds, native_frame_horizon=limit*self.profile["action_repeat"],
                               max_decisions=limit, action_repeat=self.profile["action_repeat"], reporting_errors=reporting_errors)}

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
        return {"branches": branches, "budget": self.status(),
                "note": "Action-only probe; policy memory is not restored."}

    @staticmethod
    def public_result(value, *, include_history=True):
        if isinstance(value, list):
            return [Broker.public_result(item, include_history=include_history) for item in value]
        if isinstance(value, dict):
            omitted = {"checkpoint", "checkpoints", "max_checkpoints"}
            if not include_history: omitted.update({"history", "history_page"})
            renamed = {"history_bytes": "storage_bytes", "max_history_bytes": "max_storage_bytes"}
            return {renamed.get(k, k): Broker.public_result(v, include_history=include_history) for k, v in value.items() if k not in omitted}
        return value


    def public_dispatch(self, request, rid):
        self.require_telemetry()
        if self.finish_request is not None:
            raise ExperimentError("learning finish already held; no new requests")
        if self.information is not None:
            request = self.information.admit(self, request, rid)
        if self.interaction is not None:
            request = self.interaction.admit(self, request, rid)
        if self.journal is not None:
            if request.get('op') == 'research':
                return self.journal.dispatch(request)
            if self.journal.accepted_submission is not None:
                raise ExperimentError('submission accepted; only research context remains available')
        result = self._dispatch(request, rid)
        if self.journal is not None:
            receipt = self.journal.receipt(request, result, rid)
            if receipt is not None:
                result = {**result, 'research_receipt':receipt}
        return result

    def _dispatch(self, request, rid):
        if self.minimal is not None:
            return self.minimal.dispatch(request, rid)
        op = request.get("op")
        if op == "evaluation" and not self.profile.get("asynchronous_evaluation", True):
            raise ExperimentError("operation unavailable")
        if self.a2_api:
            methods = {
                "status": {None}, "evaluate": {None},
                "evaluation": {"submit", "result", "cancel", "release"},
                "experiment": {"open", "limits", "reset", "observe", "steps", "history", "close"},
            }
            if "public-history" not in self.profile["capabilities"]:
                methods["experiment"].discard("history")
                if "history" in request: raise ExperimentError("unsupported request fields")
            if op not in methods or request.get("method") not in methods[op]:
                raise ExperimentError("operation unavailable")
            if any(key in request for key in ("checkpoint", "sticky_seed", "trace_stride", "checkpoint_stride", "event_retention")):
                raise ExperimentError("unsupported request fields")
        if op == "status": result = self.status()
        elif op == "evaluate" and (self.a2_api or self.profile["public_api"] in ("classic-v4", "sessions-v3")): result = self.evaluate(request, rid)
        elif op == "probe" and "probe" in self.profile["capabilities"]: result = self.probe(request, rid)
        elif op == "evaluation": result = self.evaluations.dispatch(request, rid)
        elif op == "experiment": result = self.experiments.dispatch(request, rid)
        else: raise ExperimentError("operation unavailable")
        if self.information is not None and op == "evaluation" and request.get("method") in {"submit", "result"}:
            result = {**result, **scored_panel(result["episodes"], expected_seeds=result["seeds"],
                native_frame_horizon=result["max_decisions"] * 4, max_decisions=result["max_decisions"])}
        return self.public_result(result, include_history="public-history" in self.profile["capabilities"]) if self.a2_api else result

    def poll_once(self):
        self.require_telemetry()
        if self.finish_request is not None:
            return False
        if self.durable is not None and self.durable.failed:
            raise RuntimeError("Durable state failed; recover the committed prefix before another request")
        progressed = self.evaluations.pump()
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
                request=json.loads(path.read_text())
                if self.telemetry is not None:
                    consumed = self.experiments.db.execute("SELECT 1 FROM broker_receipts WHERE id=?", (rid,)).fetchone()
                    slots = 0 if consumed else self._settlement_slots(request)
                    if slots:
                        self._dispatch_telemetry[rid].absorb(self._admit_telemetry(slots))
                self._telemetry_event("mailbox_request_received", boundary="broker_dispatch", correlation={"request_id": rid})
                if request.get("op") == "finish":
                    try:
                        completion.accept(self, request, rid)
                    except ValueError as error:
                        raise ExperimentError(str(error)) from None
                    self._telemetry_event("learning_finish_held", boundary="broker_dispatch", correlation={"request_id": rid},
                                          reason=completion.PROTOCOL)
                    self.release_telemetry_admission(rid)
                    return True
                if self.storage_contract:
                    storage.ensure_database_capacity(self.private, self.storage_contract)
                retained = self.durable.begin(rid, request) if self.durable else None
                receipt_started = self.durable is not None and retained is None
                self._telemetry_event("effect_replayed" if retained is not None else "effect_started", boundary="broker_dispatch",
                    correlation={"request_id": rid}, outcome=("uncertain" if "effect_evidence" in retained else "committed" if retained.get("ok") else "failed") if retained is not None else None)
                response = retained if retained is not None else {"ok": True, "result": self.public_dispatch(request, rid)}
            except Exception as exc:
                # Never return privileged stack traces, filesystem or simulator repr.
                message = str(exc) if isinstance(exc, (PolicyValidationError, ExperimentError)) else "request failed; inspect your policy or ask for a smaller experiment."
                if self.a2_api:
                    message = message.replace("reset or restore", "reset").replace("public history", "record storage")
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
            if self.information is not None:
                response = self.information.project(self, request, response, request_id=rid)
            if self.interaction is not None:
                response = self.interaction.project(self, request, response)
            write_json(self.mailbox/"responses"/(rid+".json"),response)
            self._telemetry_event("response_published", boundary="broker_dispatch", correlation={"request_id": rid}, succeeded=response["ok"])
            if not any(job["request"] == rid and not self.evaluations._finished(job) for job in self.evaluations.jobs.values()):
                self.release_telemetry_admission(rid)
            return True
        if progressed and self.durable is not None:
            self.durable.checkpoint()
            self._sync_budget()
        return progressed
