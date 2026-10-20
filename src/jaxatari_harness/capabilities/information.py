"""Experimental provided-history contrast; not observational noninterference.

Fresh held-finish runs only. Full evidence stays private; this is the final
mailbox projection, including durable replay and rejected requests.
"""
import hashlib
import json
import math
import time
from pathlib import Path

from .experiments import ExperimentError
from ..contracts.panels import DevelopmentPanels, PanelError

REVISION = "experimental-evaluate-only-information-v1"
BLIND_REVISION = "experimental-evaluate-only-blind-v1"
FIELDS = ("information_contract", "information_contract_sha256", "information_source_closure")
ROLES = {"exploration": 2, "validation-a": 4, "validation-b": 4}
SOURCES = ("prepare.py", "common/run_storage.py", "common/run_archive.py", "common/run_lifecycle.py", "common/native_context_lifecycle.py", "common/information_contract.py", "common/broker.py", "common/supervisor.py")
TECHNICAL_PROFILE_ID = "qualification-autonomous-trajectory-kingkong-v1"
PARENT_PROFILE_ID = "paper-autonomous-trajectory-kingkong-v1"
TECHNICAL_REVISION = "technical-qualification-evaluate-only-trajectory-v1"


def contract(arm):
    if arm not in ("blind", "scalar", "trajectory"):
        raise ValueError("information arm must be blind, scalar or trajectory")
    return {"revision": BLIND_REVISION if arm == "blind" else REVISION, "arm": arm, "max_decisions": 2500,
            "attempts_per_role": 1, "episode_counts": dict(ROLES)}


def technical_contract():
    """Small operational qualification only; never an experimental arm."""
    return {"revision": TECHNICAL_REVISION, "arm": "trajectory", "max_decisions": 25,
            "attempts_per_role": 1, "episode_counts": dict(ROLES)}


def _technical_profile(profile):
    if not isinstance(profile, dict) or profile.get("id") != TECHNICAL_PROFILE_ID:
        return False
    selected = json.loads((Path(__file__).resolve().parents[3] /
        "configs/scaffolds" / (TECHNICAL_PROFILE_ID + ".json")).read_text())
    if (profile != selected or profile.get("technical_only") is not True or
            profile.get("parent_profile") != PARENT_PROFILE_ID):
        raise ValueError("technical information requires its complete named qualification profile")
    return True


def identity(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


SOURCE_COMMIT = "393103abec904160477d7af1774167aa7024caa6"
SOURCE_CLOSURE = {'prepare.py': 'a2d65e04f830cb84782e4aba90f8edcc0023cacaa1196b2f0c02e4c4c9f3c303', 'common/run_storage.py': 'a3fbb10e3834b16c90797473c7ce0b97d3c210af57368230f085647633a5c7d0', 'common/run_archive.py': '6aaec334ffe6e0e1aeaf4788a3bafba560bc26eb6c910636540e4875c30706e3', 'common/run_lifecycle.py': 'cac621afcd6c5fb37dfe91292a1cef61de7bd81059160307f7331b87c72eab8a', 'common/native_context_lifecycle.py': 'a68318af1785854c54a92472ee065fe2c10b3f11a16fe32db6d655b0b15b4576', 'common/information_contract.py': '71d81523dad8ab4881fa64c99df72dc5f84fb57ccd3f8b784a9e34dbf303fe05', 'common/broker.py': '0e7c25fbacd9b712eee9b4707f87fcfd6613af55e464544fda6b5d23a11dcb08', 'common/supervisor.py': '367491757015eb446699393da0b6fba56ccfa9c93ed652cf0f1ab26859f29129'}

def sources():
    """Exact selected source identity; package paths are separate authority."""
    return dict(SOURCE_CLOSURE)

def normalize_folds(folds):
    if not isinstance(folds, dict) or set(folds) != {"exploration", "validation-a", "validation-b"}:
        raise PanelError("development folds must define exploration, validation-a and validation-b")
    panels = DevelopmentPanels(folds, reusable_kind="exploration", prerequisites={"validation-b": ["validation-a"]})
    return panels.exploration, panels.protected


def validate(selected, folds, frame_budget, *, profile=None):
    technical = _technical_profile(profile)
    expected = None
    if isinstance(selected, dict):
        expected = technical_contract() if technical else contract(selected.get("arm"))
    if not isinstance(selected, dict) or selected != expected:
        raise ValueError("explicit experimental information contract required")
    exploration, protected = normalize_folds(folds)
    if (frame_budget != (4000 if technical else 100_000) or len(exploration) != 2 or
            any(len(protected[name]) != 1 or len(protected[name][0]) != 4
                for name in ("validation-a", "validation-b"))):
        raise ValueError("information contract requires its named frame budget and exactly 2/4/4 development starts")


def validate_config(config, *, profile=None):
    selected = config.get("information_contract")
    if selected is None:
        if any(config.get(key) is not None for key in FIELDS):
            raise ValueError("incomplete information contract selection")
        return
    validate(selected, config["development_folds"], config["native_frame_budget"], profile=profile)
    expected_seconds = 900 if _technical_profile(profile) else 7200
    if (config["learning_seconds"] != expected_seconds or config.get("completion_contract") is None or
            config.get("information_contract_sha256") != identity(selected) or
            config.get("information_source_closure") != sources()):
        raise ValueError("information contract requires fresh held-finish, its named time budget and pinned sources")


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


def public_tools(arm, exploration, rendered_tools):
    contract(arm)
    # Retain the already rendered common interface facts, policy isolation rules
    # and game vocabulary. Replace only the unrestricted operational guidance.
    for heading in ("## Python API\n", "## Submission\n", "## Game observation vocabulary\n", "\nAt normal exit"):
        if rendered_tools.count(heading) != 1:
            raise ValueError("unexpected public interface template")
    interface = rendered_tools.split("## Python API\n", 1)[0]
    policy = rendered_tools.split("## Submission\n", 1)[1].split("\nAt normal exit", 1)[0]
    schema = rendered_tools.split("## Game observation vocabulary\n", 1)[1]
    common = """# Experimental evaluate-only service

The operational rules and examples here take precedence over generic client
defaults. Observation, action, policy and game-schema rules below still apply.
Exactly one admitted evaluation
attempt per role is allowed: exploration (both declared exploration starts),
validation-a (four private starts), validation-b (four private starts, after A).
The synchronous mailbox API may omit exploration seeds to use both declared
starts. The CLI requires explicit exploration --seeds; protected seeds must be
omitted in both interfaces. Each episode has a
10K native-frame ceiling. An admitted request consumes its attempt even if
initialization or rollout fails; there is no replacement attempt. A malformed
request does not run games. Async evaluation.submit must use workers=1; retain
its opaque job ID to collect evaluation.result, cancel or release your own job.
Running results contain no episode prefix. Terminal results expose only valid
completed returns, explicit missing/technical status and declared budget info.
Interactive open/reset/observe/steps/clone/restore/probe operations are denied
by the service, even if called directly. Private seed identities are not returned.
The current saved policy.py and required A/B folds still govern held finish.
The 100K frame ceiling and 7200s wall safety remain; natural ends may use less.
"""
    if arm == "blind":
        common = common.replace(
            "Terminal results expose only valid\ncompleted returns, explicit missing/technical status and declared budget info.",
            "This Blind condition supplies no returns, histories, actual frame or\n"
            "decision counts, episode ends, or gameplay errors. A completed status\n"
            "means only service completion, including a failed consumed attempt;\n"
            "it never asserts successful gameplay. Pre-admission requests may be\n"
            "rejected. Async receipt IDs support collection even if no backend job\n"
            "was created. Cancel/release return receipt acknowledgements only;\n"
            "collect result to wait for service completion. Budget status includes\n"
            "remaining wall safety and consumed role counts, not frame consumption.\n"
            "Local Python syntax checks remain available as in the other conditions.")
    common += """
## Permitted call examples

These are alternatives for the same one-shot panels, not extra attempts.

```python
from environment import submit_evaluation
EXPLORATION_STARTS = """ + json.dumps(exploration) + """
job = submit_evaluation('policy.py', seeds=EXPLORATION_STARTS,
                        fold='exploration', max_decisions=2500, workers=1)
result = job.wait()
# For validation-a, then validation-b, omit seeds:
job = submit_evaluation('policy.py', fold='validation-a',
                        max_decisions=2500, workers=1)
result = job.wait()
```

The synchronous API uses the same frozen source and can omit exploration seeds:

```python
from pathlib import Path
from lab import exchange
reply = exchange({'op': 'evaluate', 'source': Path('policy.py').read_text(),
                  'fold': 'exploration', 'max_decisions': 2500})
```
"""
    if all(0 <= seed < 8 for seed in exploration):
        common += "\nThe existing synchronous CLI equivalent (no worker option) is:\n\n```sh\npython lab.py evaluate --seeds " + " ".join(map(str, exploration)) + " --max-decisions 2500 --verbose\npython lab.py evaluate --fold validation-a --max-decisions 2500 --verbose\n```\n"
    else:
        common += "\nThe unmodified CLI only accepts exploration seeds 0..7; for this declared roster use the API examples above.\n"
    extra = ("\nYour terminal evaluation episodes also provide history handles. Use only these\nwith environment.request('history', history=handle, start=0, count=128)\nto read public observation/action/reward rows.\n"
             if arm == "trajectory" else
             "\nHistory handles and experiment.history are unavailable in this run.\n")
    return (common + extra + "\n\n" + interface + "\n## Submission\n" + policy +
            "\n## Game observation vocabulary\n\n" + schema)
