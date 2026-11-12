"""Projection of owned public policytest results and trajectory pages."""
import hashlib
import math
import time

from .experiments import ExperimentError

START_FIELDS = ("activation_native_frames", "noop_native_frames", "startup_native_frames",
                "startup_reward", "startup_terminated")


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


class PolicyTestFeedback:
    def __init__(self, arm):
        self.arm = arm
        self.histories = set()
        self.admitted = {}

    def authorize(self, request):
        if request.get('op') == 'experiment' and request.get('history') not in self.histories:
            raise ExperimentError('history unavailable')

    def accept(self, request_id, source, role):
        if self.arm == 'blind':
            self.admitted[request_id] = {'status': 'admitted', 'fold': role,
                                         'policy_sha256': hashlib.sha256(source.encode()).hexdigest()}

    def project(self, broker, request, response, request_id):
        op = request.get('op')
        rejected = {'ok': False, 'error': 'request_rejected_or_technical_error'}
        if self.arm == 'blind' and op == 'evaluate':
            public = self.admitted.get(request_id)
            return {'ok': True, 'result': public} if public else rejected
        if not response.get('ok'):
            return rejected
        result = response['result']
        if op == 'status':
            public = {'seconds_remaining': max(0, broker.deadline - time.time())}
        elif op == 'evaluate':
            public = project_panel(result, self.histories if self.arm == 'trajectory' else None)
            public['fold'] = result['fold']
        elif op == 'experiment':
            self.authorize(request)
            public = project_history(result)
        else:
            return rejected
        return {'ok': True, 'result': public}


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
        if "initial_observation" in row:
            item.update({key: row[key] for key in START_FIELDS if key in row})
        rows.append(item)
    return {"rows": rows, "next_start": result.get("next_start"), "total": result.get("total")}


def project_panel(result, histories):
    """Allow only declared scalar fields and optionally recorded history."""
    rows = []
    for index, row in enumerate(result.get("episodes", []), 1):
        eligible = row.get("scoring_eligible") is True and _number(row.get("bounded_return"))
        observed = row.get("observed_prefix_return")
        item = {"episode": index, "status": row["status"], "scoring_eligible": eligible,
                "return": observed if _number(observed) else None,
                "return_scope": row["return_scope"]}
        if eligible:
            item["episode_end"] = row["episode_end"] if row["episode_end"] in {"natural", "horizon"} else "unknown"
        for key in ("decisions", "native_frames"):
            if type(row.get(key)) is int:
                item[key] = row[key]
        if histories is not None and isinstance(row.get("history"), str):
            histories.add(row["history"])
            item["history"] = row["history"]
        if histories is not None:
            item.update({key: row[key] for key in START_FIELDS if key in row})
        rows.append(item)
    scoring = result["scoring"]
    complete = scoring["status"] == "complete" and _number(scoring["primary_mean"])
    return {"policy_sha256": result["policy_sha256"], "status": result["status"], "episodes": rows,
            "scoring": {"metric": scoring["metric"], "frames": scoring["frames"], "status": "complete" if complete else "incomplete",
                        "primary_mean": scoring["primary_mean"] if complete else None,
                        "valid_n": scoring["valid_n"], "planned_denominator": scoring["planned_denominator"]}}
