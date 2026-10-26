"""Trusted experimental-access contrast, separate from information treatments.

The free arm retains the original A3.2 interface. The rollout arm runs only
fixed-horizon synchronous policy evaluations and reads successfully completed
own histories. Every mailbox response, including receipt replay and errors,
passes through its public projection before publication.
"""
import hashlib
import math

from .experiments import ExperimentError

KIND = "experiment-design-v1"
ROLLOUT_MAX_DECISIONS = 25_000


def validate(selected):
    if (not isinstance(selected, dict) or set(selected) != {"kind", "arm", "rollout_max_decisions"}
            or selected.get("kind") not in {KIND, 'bounded-access-v1'} or selected.get("arm") not in {"free", "rollout"}
            or type(selected.get("rollout_max_decisions")) is not int
            or selected['rollout_max_decisions'] <= 0
            or (selected['kind'] == KIND and selected["rollout_max_decisions"] != ROLLOUT_MAX_DECISIONS)):
        raise ValueError("explicit experiment-design-v1 interaction contract required")
    return dict(selected)


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


class InteractionBoundary:
    def __init__(self, selected):
        selected = validate(selected)
        self.arm = selected["arm"]
        self.max_decisions = selected["rollout_max_decisions"]
        self.histories = set()

    def admit(self, broker, request, request_id):
        if self.arm == "free":
            return request
        if not isinstance(request, dict):
            raise ExperimentError("invalid rollout-only request")
        op, method = request.get("op"), request.get("method")
        if op == "status" and set(request) == {"op"}:
            return request
        if op == "experiment" and method == "history":
            if (set(request) - {"op", "method", "history", "start", "count", "fields"}
                    or not isinstance(request.get("history"), str)
                    or request["history"] not in self.histories):
                raise ExperimentError("completed own history required")
            return request
        normalized = self._evaluation_request(request)
        # Preview only. The common evaluator performs isolated preflight before
        # the one-way protected-fold claim, exactly as for the free arm.
        broker.development_selection(request.get("fold", "exploration"), request.get("seeds"))
        return normalized

    def _evaluation_request(self, request):
        if request.get("op") != "evaluate" or request.get("method") is not None:
            raise ExperimentError("synchronous rollout-only operation unavailable")
        if set(request) - {"op", "source", "fold", "seeds", "max_decisions"}:
            raise ExperimentError("invalid rollout-only evaluation fields")
        limit = request.get("max_decisions", self.max_decisions)
        if type(limit) is not int or limit != self.max_decisions:
            raise ExperimentError(f"rollout-only evaluation requires exactly {self.max_decisions} decisions")
        source = request.get("source")
        if not isinstance(source, str) or not source.strip() or len(source.encode()) > 200_000:
            raise ExperimentError("nonempty single-file policy at most 200 KB required")
        return {**request, "max_decisions": limit}

    @staticmethod
    def _budget(broker):
        status = broker.status()
        return {key: status[key] for key in ("seconds_remaining", "charged_native_frames",
            "completed_native_frames", "native_frame_budget", "development_folds") if key in status}

    @staticmethod
    def _history(result):
        rows = []
        for row in result.get("rows", []):
            item = {key: row[key] for key in ("index", "action", "reward", "terminated", "truncated", "native_frames") if key in row}
            for key in ("initial_observation", "observation", "next_observation"):
                if key in row:
                    observation = row[key]
                    item[key] = {"episode_step": observation["episode_step"], "objects": [
                        {field: obj[field] for field in ("category", "x", "y", "width", "height", "hud", "orientation", "value") if field in obj}
                        for obj in observation["objects"]]}
            rows.append(item)
        return {"rows": rows, "next_start": result.get("next_start"), "total": result.get("total")}

    def project(self, broker, request, response):
        if self.arm == "free":
            return response
        try:
            return self._project(broker, request, response)
        except Exception:
            # Never fall back to an unprojected private result or exception.
            return {"ok": False, "error": "request_rejected_or_technical_error"}

    def _project(self, broker, request, response):
        rejected = {"ok": False, "error": "request_rejected_or_technical_error"}
        if not isinstance(request, dict) or not isinstance(response, dict) or response.get("ok") is not True:
            return rejected
        op, method = request.get("op"), request.get("method")
        result = response.get("result", {})
        if op == "status" and set(request) == {"op"}:
            public = self._budget(broker)
        elif op == "experiment" and method == "history":
            self.admit(broker, request, None)
            public = self._history(result)
        elif op == "evaluate" and method is None:
            # Validate request shape again: durable replies bypass normal
            # dispatch, but must never bypass this arm's public boundary.
            self._evaluation_request(request)
            rows = []
            for index, row in enumerate(result.get("episodes", []), 1):
                eligible = row.get("scoring_eligible") is True and _number(row.get("bounded_return"))
                item = {"episode": index, "status": "completed" if eligible else "technical_error",
                        "return": row["bounded_return"] if eligible else None}
                if type(row.get("seed")) is int:
                    item["seed"] = row["seed"]
                if eligible:
                    for key in ("decisions", "native_frames", "outcome", "episode_end"):
                        if key in row:
                            item[key] = row[key]
                    handle = row.get("history")
                    if isinstance(handle, str):
                        self.histories.add(handle)
                        item["history"] = handle
                rows.append(item)
            scoring = result.get("scoring", {})
            complete = scoring.get("status") == "complete" and _number(scoring.get("primary_mean"))
            public = {"fold": result.get("fold", request.get("fold", "exploration")),
                "policy_sha256": hashlib.sha256(request["source"].encode()).hexdigest(),
                "episodes": rows, "scoring": {"status": "complete" if complete else "incomplete",
                    "primary_mean": scoring["primary_mean"] if complete else None,
                    "planned_denominator": scoring.get("planned_denominator")},
                "budget": self._budget(broker)}
        else:
            return rejected
        return {"ok": True, "result": public}
