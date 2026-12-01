"""Projection of owned public policytest results and trajectory pages."""
import hashlib
import math
import time

from .experiments import ExperimentError

START_FIELDS = ("activation_native_frames", "noop_native_frames", "startup_native_frames")


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


class PolicyTestFeedback:
    def __init__(self, arm, *, projection='legacy', restrict_histories=True):
        if projection not in ('legacy', 'study-v1'):
            raise ValueError('unsupported information projection: ' + str(projection))
        self.arm = arm
        self.projection = projection
        self.restrict_histories = bool(restrict_histories)
        self.histories = set()
        self.admitted = {}

    def authorize(self, request):
        if (self.restrict_histories
                and request.get('op') == 'experiment'
                and request.get('method') == 'history'
                and request.get('history') not in self.histories):
            raise ExperimentError('history unavailable')

    def accept(self, request_id, source, role):
        if self.arm == 'blind':
            self.admitted[request_id] = {'status': 'admitted', 'fold': role,
                                         'policy_sha256': hashlib.sha256(source.encode()).hexdigest()}

    def project(self, broker, request, response, request_id):
        op = request.get('op')
        if self.projection == 'study-v1':
            if not response.get('ok'):
                return response
            result = response['result']
            if op == 'status':
                return {'ok': True, 'result': broker.public_status()}
            if op == 'evaluate':
                public = project_panel(result, self.histories, study=True, budget=broker.public_status())
                return {'ok': True, 'result': public}
            if op == 'experiment':
                if request.get('method') == 'history':
                    self.authorize(request)
                    return {'ok': True, 'result': project_history(result)}
                return {'ok': True, 'result': project_session(result)}
            return response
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


def project_observation(obs):
    return {"episode_step": obs["episode_step"], "objects": [
        {k: obj[k] for k in ("category", "x", "y", "width", "height", "hud", "orientation", "value") if k in obj}
        for obj in obs["objects"]]}


def _project_rows(rows):
    projected = []
    for row in rows:
        item = {key: row[key] for key in ("index", "action", "reward", "terminated", "truncated", "native_frames") if key in row}
        for key in ("initial_observation", "observation", "next_observation"):
            if key in row:
                item[key] = project_observation(row[key])
        if "initial_observation" in row:
            item.update({key: row[key] for key in START_FIELDS if key in row})
        projected.append(item)
    return projected


def project_history(result):
    # Trusted public sensor fields only; never private seed or extra fields.
    return {"rows": _project_rows(result.get("rows", [])), "next_start": result.get("next_start"),
            "total": result.get("total")}


def project_session(result):
    """Session results with observations and rows as `project_history` gives them, so native game
    tools (C) and `environment.py` in the shell (D) see the same fields."""
    result = dict(result)
    if "observation" in result:
        result["observation"] = project_observation(result["observation"])
    if "rows" in result:
        result["rows"] = _project_rows(result["rows"])
    return result


def project_panel(result, histories, *, study=False, budget=None):
    """Allow only declared scalar fields, optional history handles, and study-v1 additions."""
    fold = result.get("fold")
    expose_seed = study and fold == "train"
    include_history = study or histories is not None
    int_keys = ("decisions", "native_frames", "policy_native_frames") if study else ("decisions", "native_frames")
    rows = []
    for index, row in enumerate(result.get("episodes", []), 1):
        eligible = row.get("scoring_eligible") is True and _number(row.get("bounded_return"))
        observed = row.get("observed_prefix_return")
        item = {"episode": index, "status": row["status"], "scoring_eligible": eligible,
                "return": observed if _number(observed) else None,
                "return_scope": row["return_scope"]}
        if expose_seed and type(row.get("seed")) is int:
            item["seed"] = row["seed"]
        if eligible:
            item["episode_end"] = row["episode_end"] if row["episode_end"] in {"natural", "horizon"} else "unknown"
        for key in int_keys:
            if type(row.get(key)) is int:
                item[key] = row[key]
        if study and isinstance(row.get("error"), str):
            item["error"] = row["error"]
        if include_history and isinstance(row.get("history"), str):
            histories.add(row["history"])
            item["history"] = row["history"]
        if include_history:
            item.update({key: row[key] for key in START_FIELDS if key in row})
        rows.append(item)
    scoring = result["scoring"]
    complete = scoring["status"] == "complete" and _number(scoring["primary_mean"])
    projected = {
        "policy_sha256": result["policy_sha256"], "status": result["status"], "episodes": rows,
        "scoring": {"metric": scoring["metric"], "frames": scoring["frames"],
                    "status": "complete" if complete else "incomplete",
                    "primary_mean": scoring["primary_mean"] if complete else None,
                    "valid_n": scoring["valid_n"], "planned_denominator": scoring["planned_denominator"]},
    }
    if study:
        return {"fold": fold, **projected, "max_decisions": result.get("max_decisions"), "budget": budget}
    return projected
