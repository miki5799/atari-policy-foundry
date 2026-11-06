"""Experimental provided-history contrast; not observational noninterference.

Fresh held-finish runs only. Full evidence stays private; this is the final
mailbox projection, including durable replay and rejected requests.
"""
import hashlib
import math
import time

from .experiments import ExperimentError
from ..contracts.panels import DevelopmentPanels, PanelError

REVISION = "experimental-evaluate-only-information-v1"
BLIND_REVISION = "experimental-evaluate-only-blind-v1"
ROLES = {"exploration": 2, "validation-a": 4, "validation-b": 4}

def contract(arm):
    if arm not in ("blind", "scalar", "trajectory"):
        raise ValueError("information arm must be blind, scalar or trajectory")
    return {"revision": BLIND_REVISION if arm == "blind" else REVISION, "arm": arm, "max_decisions": 2500,
            "attempts_per_role": 1, "episode_counts": dict(ROLES)}


def normalize_folds(folds):
    if not isinstance(folds, dict) or set(folds) != {"exploration", "validation-a", "validation-b"}:
        raise PanelError("development folds must define exploration, validation-a and validation-b")
    panels = DevelopmentPanels(folds, reusable_kind="exploration", prerequisites={"validation-b": ["validation-a"]})
    return panels.exploration, panels.protected


def validate(selected, folds, frame_budget, *, profile=None):
    expected = None
    if isinstance(selected, dict):
        expected = contract(selected.get("arm"))
    if not isinstance(selected, dict) or selected != expected:
        raise ValueError("explicit experimental information contract required")
    exploration, protected = normalize_folds(folds)
    if ((type(frame_budget) is not int or frame_budget <= 0) or len(exploration) != 2 or
            any(len(protected[name]) != 1 or len(protected[name][0]) != 4
                for name in ("validation-a", "validation-b"))):
        raise ValueError("information contract requires its named frame budget and exactly 2/4/4 development starts")


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


class InformationBoundary:
    def __init__(self, selected, folds, frame_budget, *, profile=None):
        validate(selected, folds, frame_budget, profile=profile)
        self.arm = selected["arm"]
        self.max_decisions = selected["max_decisions"]
        self.frame_budget = frame_budget
        self.exploration = list(folds["exploration"])
        self.attempts = {}
        self.jobs = {}
        self.histories = set()
        self.blind_requests = {}

    def admit(self, broker, request, rid):
        """Trusted dispatcher gate, independent of the editable client.

        Shape/preview errors do not consume a panel. Once admitted, even policy
        initialization or rollout failure consumes the attempt. No resume.
        """
        op, method = request.get("op"), request.get("method")
        if op == "status" and set(request) == {"op"}:
            return request
        if op == "experiment" and method == "history":
            if (self.arm != "trajectory" or request.get("history") not in self.histories or
                    set(request) - {"op", "method", "history", "start", "count", "fields"}):
                raise ExperimentError("history unavailable")
            return request
        if op == "evaluation" and method in {"result", "cancel", "release"}:
            if set(request) != {"op", "method", "job"} or request.get("job") not in self.jobs:
                raise ExperimentError("evaluation unavailable")
            return request
        if not (op == "evaluate" and method is None or op == "evaluation" and method == "submit"):
            raise ExperimentError("evaluate-only contract")
        allowed = {"op", "source", "fold", "seeds", "max_decisions"}
        if op == "evaluation": allowed |= {"method", "workers"}
        source, role = request.get("source"), request.get("fold", "exploration")
        if (set(request) - allowed or role not in ROLES or not isinstance(source, str) or
                not source.strip() or len(source.encode()) > 200_000 or
                type(request.get("max_decisions")) is not int or request["max_decisions"] != self.max_decisions or
                (op == "evaluation" and (type(request.get("workers", 1)) is not int or request.get("workers", 1) != 1))):
            raise ExperimentError("invalid evaluation contract request")
        normalized = {**request, "fold": role}
        if role == "exploration":
            seeds = request.get("seeds")
            if seeds is None: seeds = self.exploration
            if seeds != self.exploration or any(type(seed) is not int for seed in seeds):
                raise ExperimentError("use the complete exploration panel")
            normalized["seeds"] = self.exploration.copy()
        elif request.get("seeds") not in (None, []):
            raise ExperimentError("protected starts are selected privately")
        broker.development_selection(role, normalized.get("seeds"))
        if role in self.attempts:
            raise ExperimentError("evaluation attempt already consumed")
        if op == "evaluation": normalized["workers"] = 1
        self.attempts[role] = rid
        if self.arm == "blind":
            self.blind_requests[rid] = (role, hashlib.sha256(source.encode()).hexdigest())
        return normalized

    def budget(self, broker):
        # No in-flight frame, history-size, episode-prefix or storage counters.
        seconds = max(0, broker.deadline - time.time())
        return {"native_frame_budget": self.frame_budget, "seconds_remaining": seconds,
                "attempts_consumed": {role: int(role in self.attempts) for role in ROLES}}

    def _panel(self, result, role, digest):
        scoring = result.get("scoring", {})
        rows = []
        for index, row in enumerate(result.get("episodes", [])):
            eligible = row.get("scoring_eligible") is True and _number(row.get("bounded_return"))
            item = {"episode": index + 1, "status": "completed" if eligible else "technical_error",
                    "return": row["bounded_return"] if eligible else None}
            if eligible:
                item["episode_end"] = row["episode_end"] if row.get("episode_end") in {"natural", "horizon"} else "unknown"
                for key in ("decisions", "native_frames"):
                    if type(row.get(key)) is int: item[key] = row[key]
            if self.arm == "trajectory" and isinstance(row.get("history"), str):
                self.histories.add(row["history"])
                item["history"] = row["history"]
            rows.append(item)
        complete = scoring.get("status") == "complete" and _number(scoring.get("primary_mean"))
        return {"fold": role, "policy_sha256": digest, "episodes": rows,
                "scoring": {"status": "complete" if complete else "incomplete",
                            "primary_mean": scoring["primary_mean"] if complete else None,
                            "planned_denominator": ROLES[role]}}

    @staticmethod
    def _history(result):
        # Trusted public sensor fields only; never private seed or extra fields.
        rows = []
        for row in result.get("rows", []):
            item = {key: row[key] for key in ("index", "action", "reward", "terminated", "truncated", "native_frames") if key in row}
            for key in ("initial_observation", "observation", "next_observation"):
                if key in row:
                    obs = row[key]
                    item[key] = {"episode_step": obs["episode_step"], "objects": [
                        {k: obj[k] for k in ("category", "x", "y", "width", "height", "hud", "orientation", "value") if k in obj}
                        for obj in obs["objects"]]}
            rows.append(item)
        return {"rows": rows, "next_start": result.get("next_start"), "total": result.get("total")}

    def project(self, broker, request, response, *, request_id=None):
        """Call immediately before EVERY mailbox write, after private commit."""
        try:
            if self.arm == "blind":
                return self._project_blind(broker, request, response, request_id)
            return self._project(broker, request, response)
        except Exception as error:
            broker.event({"type": "information_projection_failed", "error_type": type(error).__name__})
            return {"ok": False, "error": "information_projection_failed"}

    def _project_blind(self, broker, request, response, request_id):
        # Admission identity, never an exception's class/text or episode data,
        # separates pre-admission rejection from a consumed service attempt.
        rejected = {"ok": False, "error": "request_rejected_before_admission"}
        if not isinstance(request, dict): return rejected
        op, method = request.get("op"), request.get("method")
        budget = {key: value for key, value in self.budget(broker).items()
                  if key != "native_frame_budget"}
        if op == "status" and set(request) == {"op"}:
            return {"ok": True, "result": budget}
        raw = response.get("result") if isinstance(response, dict) else None
        raw = raw if isinstance(raw, dict) else {}
        backend = broker.evaluations.jobs
        if op == "evaluate" or op == "evaluation" and method == "submit":
            admitted = self.blind_requests.get(request_id)
            if admitted is None: return rejected
            role, digest = admitted
            job = None
            if op == "evaluation":
                job = raw.get("job")
                if not isinstance(job, str):
                    job = next((token for token, entry in backend.items()
                                if entry.get("request") == request_id), None)
                if job is None:
                    # A consumed submit can fail before creating a backend job.
                    # Its opaque receipt still supports the unchanged client's
                    # result/cancel/release calls. It asserts no gameplay success.
                    job = hashlib.sha256(("blind:"+request_id).encode()).hexdigest()[:32]
                self.jobs[job] = admitted
        elif (op == "evaluation" and method in {"result", "cancel", "release"}
              and set(request) == {"op", "method", "job"}
              and request.get("job") in self.jobs):
            job = request["job"]
            role, digest = self.jobs[job]
            if method in {"cancel", "release"}:
                # Receipt acknowledgement only, not an assertion that an active
                # backend job was released/cancelled or that a rollout succeeded.
                return {"ok": True, "result": {"request_received": True}}
        else:
            return rejected
        active = job in backend and bool(backend[job].get("pending") or backend[job].get("tasks"))
        running = (op == "evaluation" and
                   (active or raw.get("status") in ("queued", "running")))
        public = {"status": "running" if running else "completed", "fold": role,
                  "policy_sha256": digest, "budget": budget}
        if op == "evaluation": public["job"] = job
        return {"ok": True, "result": public}

    def _project(self, broker, request, response):
        if response.get("ok") is not True:
            return {"ok": False, "error": "request_rejected_or_technical_error"}
        result = response.get("result", {})
        op, method = request.get("op"), request.get("method")
        if op == "status":
            public = self.budget(broker)
        elif op == "experiment" and method == "history":
            if self.arm != "trajectory" or request.get("history") not in self.histories:
                return {"ok": False, "error": "history_unavailable"}
            public = self._history(result)
        elif op == "evaluation" and method in {"cancel", "release"}:
            key = "cancellation_requested" if method == "cancel" else "released"
            public = {key: result.get(key) is True}
        elif op == "evaluate" or op == "evaluation" and method in {"submit", "result"}:
            if op == "evaluate" or method == "submit":
                role = request.get("fold", "exploration")
                digest = hashlib.sha256(request["source"].encode()).hexdigest()
                if op == "evaluation" and isinstance(result.get("job"), str):
                    self.jobs[result["job"]] = (role, digest)
            else:
                role, digest = self.jobs[request["job"]]
            status = result.get("status") if op == "evaluation" else "completed"
            if status not in {"completed", "failed", "cancelled"}:
                public = {"status": "running", "fold": role, "policy_sha256": digest}
            else:
                public = {"status": status, **self._panel(result, role, digest)}
            if op == "evaluation": public["job"] = result["job"]
            public["budget"] = self.budget(broker)
        else:
            return {"ok": False, "error": "operation_unavailable"}
        return {"ok": True, "result": public}
