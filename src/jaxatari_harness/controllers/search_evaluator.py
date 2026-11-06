"""Coordinator-private K4 A2/V3 controller over the pinned native Broker.

Importing this module does not import Broker/gameplay. Only open_candidate_evaluator creates
a real Broker; tests attach a local mailbox stub. This is not an OS boundary.
"""

import copy
import hashlib
import json
import math
import os
from pathlib import Path
import secrets
import tempfile
import time

from .search_panels import adapt_job_result, build_request
from .search_rules import SchemaError, candidate_sha, export_feedback, new_slots, select_policy
from .search_contracts import limits_for
from ..contracts import DevelopmentPanels as DevelopmentFolds


K = 4
FRAME_BUDGET = 200_000
SLOT_FIELDS = {"slot", "attempt_status", "policy_status", "code", "candidate_sha"}
TERMINAL = {"completed", "failed", "cancelled"}


class CandidateEvaluationError(RuntimeError):
    """Private controller failure; never export exception text to a generator."""


class _RejectedRequest(Exception):
    pass


class _DeadlineReached(Exception):
    pass


def _require(condition, message):
    if not condition:
        raise SchemaError(message)


def _write(path, value):
    """Commit controller evidence before publishing a new mailbox request."""
    fd, name = tempfile.mkstemp(prefix=".candidates-", dir=path.parent)
    try:
        with os.fdopen(fd, "w") as out:
            json.dump(value, out, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
            out.write("\n")
            out.flush()
            os.fsync(out.fileno())
        os.replace(name, path)
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        Path(name).unlink(missing_ok=True)


def _configuration(panel_starts, protected_folds, profile=None):
    # Reuse the adapter's exact roster/hash validation without executing source.
    code = "# roster validation only\n"
    requests = [build_request(role, code=code, candidate_sha=candidate_sha(code),
                              panel_starts=panel_starts, profile=profile) for role in ("A", "V")]
    _require(type(protected_folds) is dict
             and set(protected_folds) in (set(), {"validation-a", "validation-b"}),
             "explicit unused protected runtime folds required")
    config = {"exploration": requests[0]["seeds"] + requests[1]["seeds"],
              **copy.deepcopy(protected_folds)}
    folds = DevelopmentFolds(config)
    _require(all(0 <= seed < 2**32 for groups in folds.protected.values()
                 for group in groups for seed in group), "protected seeds must be uint32")
    return config


def open_candidate_evaluator(root, *, recipe, arm, panel_starts, f_starts, deadline,
               runtime_identity, runtime=None, policy_factory=None):
    """Attach the source controller to ONE common durable broker, no registry."""
    from ..broker import Broker
    from ..foundation_telemetry import BoundedEventWriter
    from ..recipes import ResolvedRecipe, canonical
    from .search import validate_profile
    validate_profile(recipe.as_dict()["profile"])
    # F is evaluated independently after freeze; keep it outside this broker.
    protected = ({"validation-a":[[f_starts[0]["seed"]]],
                  "validation-b":[[f_starts[1]["seed"]]]} if f_starts else {})
    config = _configuration(panel_starts, protected, recipe.as_dict()["profile"])
    root = Path(root)
    root.mkdir(mode=0o700)
    capsule, private = root / "broker-capsule", root / "broker-private"
    capsule.mkdir(mode=0o700); private.mkdir(mode=0o700)
    resolved = recipe.as_dict()
    resolved["profile"]["panels"] = config
    broker_recipe = ResolvedRecipe(canonical(resolved))
    profile = resolved["profile"]
    writer = BoundedEventWriter(private.resolve(), profile["telemetry_contract"],
        profile["storage_contract"], identity=runtime_identity, run_id=root.parent.parent.name)
    broker = Broker(broker_recipe, capsule, private, deadline, runtime=runtime,
                    policy_factory=policy_factory, runtime_identity=runtime_identity, telemetry=writer)
    try:
        return CandidateEvaluator(broker, arm=arm, panel_starts=panel_starts, protected_folds=protected)
    except BaseException as error:
        try: broker.close()
        except BaseException as cleanup:
            error.add_note("Search broker setup closure: " + type(cleanup).__name__)
        raise




class CandidateEvaluator:
    """Single-owner, synchronous private controller; no resume or panel retries."""

    def __init__(self, broker, *, arm, panel_starts, protected_folds):
        self._profile = copy.deepcopy(broker.profile)
        self._limits = limits_for(self._profile)
        config = _configuration(panel_starts, protected_folds, self._profile)
        _require(type(arm) is str and arm in {"S", "R"}, "current search supports only S/R")
        expected = DevelopmentFolds(config)
        _require(broker.frame_budget == self._limits.learning_frames and broker.budget_ledger is not None
                 and broker.durable is not None and broker.durable.identity,
                 "one durable Broker with the named frame budget and a frozen identity required")
        _require(broker.storage_contract is not None and broker.telemetry_contract is not None,
                 "bounded native admission contracts required")
        _require(broker.development_folds.exploration == expected.exploration
                 and broker.development_folds.protected == expected.protected
                 and not any(broker.development_folds.used.values()),
                 "Broker fold configuration differs from private A2/V3 assignment")
        _require(not broker.evaluations.jobs and broker.durable.receipt_count == 0,
                 "attach only a fresh, exclusively owned Broker")
        _require(all(not any((broker.mailbox / part).iterdir())
                     for part in ("requests", "responses")), "mailbox must be fresh")
        self._broker, self._arm = broker, arm
        self._plan = copy.deepcopy(panel_starts)
        self._journal = broker.private / "candidate-evaluator"
        self._journal.mkdir(mode=0o700)  # Existing journal can never reset quotas.
        self._state = {"schema_version": 1, "arm": arm, "phase": "generation",
                       "panel_starts": self._plan, "development_folds": config,
                       "runtime_identity": copy.deepcopy(broker.durable.identity),
                       "storage_contract": copy.deepcopy(broker.storage_contract),
                       "telemetry_contract": copy.deepcopy(broker.telemetry_contract),
                       "frame_budget": self._limits.learning_frames, "records": new_slots(K),
                       "panel_attempts": {}, "receipts": [], "bank_sha": None}
        self._healthy()
        self._quiescent()
        _require(broker.status()["charged_native_frames"] == 0,
                 "Broker already contains charged work")
        self._save()

    def _save(self):
        _write(self._journal / "state.json", self._state)

    def _healthy(self):
        broker = self._broker
        broker.require_telemetry()
        status = broker.status()
        if (broker.pause_state is not None or broker._closed or broker.durable.failed
                or status.get("durable_checkpoint_failed")
                or status.get("telemetry_failure_type") is not None
                or type(status.get("charged_native_frames")) is not int
                or not 0 <= status["charged_native_frames"] <= self._limits.learning_frames
                or status.get("native_frame_budget") != self._limits.learning_frames
                or broker.durable.identity != self._state["runtime_identity"]
                or broker.storage_contract != self._state["storage_contract"]
                or broker.telemetry_contract != self._state["telemetry_contract"]):
            raise CandidateEvaluationError("Broker identity, admission or budget is not usable")
        return status

    def _quiescent(self):
        status = self._healthy()
        # Exact pinned Evaluations bookkeeping: terminal means no pending/tasks.
        if any(job["pending"] or job["tasks"] for job in self._broker.evaluations.jobs.values()):
            raise CandidateEvaluationError("live evaluation tasks remain")
        for name in ("uncertain_reserved_native_frames", "uncertain_settled_native_frames",
                     "uncheckpointed_settled_native_frames", "uncertain_charged_native_frames"):
            if type(status.get(name)) is not int or status[name] != 0:
                raise CandidateEvaluationError("unresolved accounting/checkpoint: " + name)
        return status

    def _active(self):
        _require(self._state["phase"] in {"generation", "frozen"},
                 "candidate evaluation is suspended or closed")
        try:
            self._healthy()
        except BaseException as error:
            self._suspend(error)

    def _base_records(self):
        return [{key: row[key] for key in sorted(SLOT_FIELDS)} for row in self._state["records"]]

    def _bank_sha(self):
        body = json.dumps(self._base_records(), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(body.encode("utf-8")).hexdigest()

    def _suspend(self, error):
        self._state["phase"] = "suspended"
        self._state["failure"] = {"type": type(error).__name__, "message": str(error)[:2000]}
        self._save()
        raise CandidateEvaluationError("candidate evaluation suspended; inspect private evidence") from error

    def register_attempt(self, record):
        """Commit immutable pre-game identity/status, including generation failures."""
        self._active()
        _require(self._state["phase"] == "generation", "bank is frozen")
        _require(type(record) is dict and set(record) == SLOT_FIELDS,
                 "register exactly pre-game slot fields; no measured panels")
        pending = [row["slot"] for row in self._state["records"]
                   if row["attempt_status"] == "not_started"]
        _require(pending and record["slot"] == pending[0]
                 and record["attempt_status"] != "not_started", "consume slots once in order")
        self._require_prior_a(record["slot"])
        proposed = copy.deepcopy(self._state["records"])
        proposed[record["slot"] - 1] = copy.deepcopy(record)
        select_policy(K, proposed, [s["episode_id"] for s in self._plan["V"]])
        self._state["records"] = proposed
        self._save()

    def _require_prior_a(self, next_slot):
        if self._arm == "R":
            _require(all(row.get("a_panel") is not None for row in self._state["records"][:next_slot - 1]
                         if row["attempt_status"] == "completed" and row["policy_status"] == "valid"),
                     "R feedback requires the planned prior A measurements")

    def generator_feedback(self, next_slot):
        """The sole generator-facing view: core whitelist before any V exists."""
        self._active()
        _require(self._state["phase"] == "generation", "generation has ended")
        _require(type(next_slot) is int and 1 <= next_slot <= K, "next slot must be 1..4")
        self._require_prior_a(next_slot)
        return export_feedback(self._arm, K, next_slot, self._state["records"],
                               [s["episode_id"] for s in self._plan["A"]])

    def freeze_bank(self):
        self._active()
        _require(self._state["phase"] == "generation", "bank already frozen")
        _require(all(row["attempt_status"] != "not_started" for row in self._state["records"]),
                 "normal bank freeze requires four terminal registered slots")
        try:
            self._quiescent()
        except BaseException as error:
            self._suspend(error)
        self._state.update(phase="frozen", bank_sha=self._bank_sha())
        self._save()
        return self._state["bank_sha"]

    def _exchange(self, request, attempt, deadline):
        """Only poll_once may dispatch/admit/checkpoint a published request."""
        self._healthy()
        if time.monotonic() >= deadline:
            raise _DeadlineReached("request deadline reached")
        rid = secrets.token_hex(16)
        attempt["last_request"] = rid
        self._state["receipts"].append({"request_id": rid, "method": request["method"]})
        self._save()
        _write(self._broker.mailbox / "requests" / (rid + ".json"), request)
        response_path = self._broker.mailbox / "responses" / (rid + ".json")
        while True:
            if time.monotonic() >= deadline:
                raise _DeadlineReached("Broker response missing at monotonic deadline")
            self._broker.poll_once()
            self._healthy()
            if response_path.is_file():
                response = json.loads(response_path.read_text())
                if type(response) is not dict or type(response.get("ok")) is not bool:
                    raise SchemaError("invalid Broker receipt")
                if not response["ok"]:
                    raise _RejectedRequest(str(response.get("error")))
                _require(type(response.get("result")) is dict, "Broker result must be an object")
                return response["result"]
            time.sleep(min(0.01, max(0, deadline - time.monotonic())))

    def _wait_job(self, snapshot, attempt, row, role, deadline, *, wall_safety=True):
        while True:
            if time.monotonic() >= deadline or (wall_safety and time.time() >= self._broker.deadline):
                raise _DeadlineReached("evaluation deadline reached")
            panel = adapt_job_result(snapshot, role=role, code=row["code"],
                                     candidate_sha=row["candidate_sha"],
                                     panel_starts=self._plan, expected_job=attempt["job"], profile=self._profile)
            if snapshot["status"] in TERMINAL:
                self._quiescent()
                return panel
            # Native admission/storage also meters result receipts. Pump without
            # extra requests between these one-per-second status observations.
            until = min(deadline, time.monotonic() + 1.0)
            while time.monotonic() < until:
                self._broker.poll_once()
                self._healthy()
                if wall_safety and time.time() >= self._broker.deadline:
                    raise _DeadlineReached("Broker wall safety reached")
                time.sleep(min(0.01, max(0, until - time.monotonic())))
            snapshot = self._exchange({"op": "evaluation", "method": "result",
                                       "job": attempt["job"]}, attempt, deadline)

    def evaluate_panel(self, slot, role, *, deadline_monotonic, cancel_deadline_monotonic):
        """Consume at most one A and one V attempt per slot; return no raw view."""
        self._active()
        _require(all(type(value) in (int, float) and math.isfinite(value)
                     for value in (deadline_monotonic, cancel_deadline_monotonic))
                 and time.monotonic() < deadline_monotonic < cancel_deadline_monotonic,
                 "caller must declare finite future job and cancellation deadlines")
        _require(type(slot) is int and 1 <= slot <= K, "slot must be 1..4")
        _require(role in {"A", "V"}, "panel must be A or V")
        phase = self._state["phase"]
        _require(role != "V" or phase == "frozen", "V requires bank freeze")
        _require(role != "A" or self._arm == "R" or phase == "frozen",
                 "S A measurements begin only after bank freeze")
        row = self._state["records"][slot - 1]
        _require(row["attempt_status"] == "completed" and row["policy_status"] == "valid",
                 "only completed pre-game valid candidates may be measured")
        key = str(slot) + role
        _require(key not in self._state["panel_attempts"], "panel attempt already consumed")
        try:
            self._quiescent()
            if phase == "frozen" and self._bank_sha() != self._state["bank_sha"]:
                raise SchemaError("frozen candidate bank changed")
            request = build_request(role, code=row["code"], candidate_sha=row["candidate_sha"],
                                    panel_starts=self._plan, profile=self._profile)
            attempt = {"slot": slot, "role": role, "status": "attempted", "job": None}
            self._state["panel_attempts"][key] = attempt
            self._save()  # Never refund a failed submission or create a replacement job.
            try:
                snapshot = self._exchange(request, attempt, deadline_monotonic)
            except _RejectedRequest as error:
                self._quiescent()  # A rejected receipt is usable only with settled idle Broker.
                row[role.lower() + "_panel"] = {"candidate_sha": row["candidate_sha"],
                                                 "status": "technical_error", "results": []}
                attempt.update(status="rejected", error=str(error))
                self._save()
                return
            job = snapshot.get("job")
            _require(type(job) is str and job, "submission receipt lacks job identity")
            attempt["job"] = job
            try:
                panel = self._wait_job(snapshot, attempt, row, role, deadline_monotonic)
            except _DeadlineReached:
                self._exchange({"op": "evaluation", "method": "cancel", "job": job},
                               attempt, cancel_deadline_monotonic)
                snapshot = self._exchange({"op": "evaluation", "method": "result", "job": job},
                                          attempt, cancel_deadline_monotonic)
                panel = self._wait_job(snapshot, attempt, row, role, cancel_deadline_monotonic,
                                       wall_safety=False)
                panel["status"] = "technical_error"
                attempt["deadline_expired"] = True
            row[role.lower() + "_panel"] = panel
            attempt.update(status=panel["status"], terminal_request=attempt["last_request"],
                           budget=self._broker.status())
            self._save()
            return
        except BaseException as error:
            self._suspend(error)

    def private_selection(self):
        self._active()
        _require(self._state["phase"] == "frozen", "selection requires frozen bank")
        _require(all(row.get("a_panel") is not None and row.get("v_panel") is not None
                     and all(str(row["slot"]) + role in self._state["panel_attempts"] for role in ("A", "V"))
                     for row in self._state["records"]
                     if row["attempt_status"] == "completed" and row["policy_status"] == "valid"),
                 "selection requires every available candidate's planned A and V attempts")
        try:
            self._quiescent()
            _require(self._bank_sha() == self._state["bank_sha"], "frozen candidate bank changed")
            return select_policy(K, self._state["records"],
                                 [s["episode_id"] for s in self._plan["V"]])
        except BaseException as error:
            self._suspend(error)

    def records(self):
        """Private evidence only; the generator receives generator_feedback."""
        return copy.deepcopy(self._state["records"])

    def budget(self):
        return copy.deepcopy(self._quiescent())

    @property
    def telemetry(self):
        return self._broker.telemetry

    def close(self):
        """Coordinator cleanup; never call held finish or unmetered final_episode."""
        if self._state["phase"] == "closed":
            return
        try:
            self._broker.close()
        except BaseException as error:
            self._state["closure_error_type"] = type(error).__name__
            self._save()
            raise
        self._state["closed_from"] = self._state["phase"]
        self._state["phase"] = "closed"
        self._save()
