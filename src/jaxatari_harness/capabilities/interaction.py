"""Trusted experimental-access contrast, separate from information treatments.

The free arm retains the original A3.2 interface. The rollout arm runs only
fixed-horizon synchronous policy evaluations and reads its recorded histories. Every mailbox response, including receipt replay and errors,
passes through its public projection before publication.
"""
from .experiments import ExperimentError
from .information import project_history, project_panel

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
                raise ExperimentError("own recorded history required")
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
            public = project_history(result)
        elif op == "evaluate" and method is None:
            # Validate request shape again: durable replies bypass normal
            # dispatch, but must never bypass this arm's public boundary.
            self._evaluation_request(request)
            public = {**project_panel(result, self.histories, reveal_seeds=True),
                      "fold": result.get("fold", request.get("fold", "exploration")),
                      "budget": self._budget(broker)}
        else:
            return rejected
        return {"ok": True, "result": public}
