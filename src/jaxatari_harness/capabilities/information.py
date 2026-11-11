"""Experimental provided-history contrast; not observational noninterference.

Full evidence stays private; this is the final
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
        if op != "evaluate" or method is not None:
            raise ExperimentError("synchronous evaluate-only operation unavailable")
        allowed = {"op", "source", "fold", "seeds", "max_decisions"}
        source, role = request.get("source"), request.get("fold", "exploration")
        if (set(request) - allowed or role not in ROLES or not isinstance(source, str) or
                not source.strip() or len(source.encode()) > 200_000 or
                type(request.get("max_decisions")) is not int or request["max_decisions"] != self.max_decisions):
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
        self.attempts[role] = rid
        if self.arm == "blind":
            self.blind_requests[rid] = (role, hashlib.sha256(source.encode()).hexdigest())
        return normalized

    def budget(self, broker):
        # No in-flight frame, history-size, episode-prefix or storage counters.
        seconds = max(0, broker.deadline - time.time())
        return {"native_frame_budget": self.frame_budget, "seconds_remaining": seconds,
                "attempts_consumed": {role: int(role in self.attempts) for role in ROLES}}

    def project(self, broker, request, response, *, request_id=None):
        """Project every mailbox reply, including failures and durable replay."""
        try:
            op = request.get("op")
            budget = self.budget(broker)
            if self.arm == "blind":
                budget.pop("native_frame_budget")
                if op == "status" and set(request) == {"op"}:
                    return {"ok": True, "result": budget}
                admitted = self.blind_requests.get(request_id) if op == "evaluate" else None
                if admitted is None:
                    return {"ok": False, "error": "request_rejected_before_admission"}
                role, digest = admitted
                return {"ok": True, "result": {"status": "completed", "fold": role,
                                               "policy_sha256": digest, "budget": budget}}
            if response.get("ok") is not True:
                return {"ok": False, "error": "request_rejected_or_technical_error"}
            result = response["result"]
            if op == "status":
                public = budget
            elif op == "experiment" and self.arm == "trajectory" and request.get("history") in self.histories:
                public = project_history(result)
            elif op == "evaluate":
                public = {**project_panel(result, self.histories if self.arm == "trajectory" else None),
                          "fold": request.get("fold", "exploration"), "budget": budget}
            else:
                return {"ok": False, "error": "operation_unavailable"}
            return {"ok": True, "result": public}
        except Exception as error:
            broker.event({"type": "information_projection_failed", "error_type": type(error).__name__})
            return {"ok": False, "error": "information_projection_failed"}


def project_history(result):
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


def project_panel(result, histories, *, reveal_seeds=False):
    """Allow only declared scalar fields and optionally recorded history."""
    rows = []
    for index, row in enumerate(result.get("episodes", []), 1):
        eligible = row.get("scoring_eligible") is True and _number(row.get("bounded_return"))
        observed = row.get("observed_prefix_return")
        item = {"episode": index, "status": row["status"], "scoring_eligible": eligible,
                "return": observed if _number(observed) else None,
                "return_scope": row["return_scope"]}
        if reveal_seeds and type(row.get("seed")) is int:
            item["seed"] = row["seed"]
        if eligible:
            item["episode_end"] = row["episode_end"] if row["episode_end"] in {"natural", "horizon"} else "unknown"
        for key in ("decisions", "native_frames"):
            if type(row.get(key)) is int:
                item[key] = row[key]
        if histories is not None and isinstance(row.get("history"), str):
            histories.add(row["history"])
            item["history"] = row["history"]
        rows.append(item)
    scoring = result["scoring"]
    complete = scoring["status"] == "complete" and _number(scoring["primary_mean"])
    return {"policy_sha256": result["policy_sha256"], "status": result["status"], "episodes": rows,
            "scoring": {"status": "complete" if complete else "incomplete",
                        "primary_mean": scoring["primary_mean"] if complete else None,
                        "valid_n": scoring["valid_n"], "planned_denominator": scoring["planned_denominator"]}}
