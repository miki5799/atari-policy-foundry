"""Public programmable learning environment; no simulator dependencies.

Transport/lifecycle only. No diagnosis, action search, strategy or game rules.
Call from inside the exported capsule. Requests must remain sequential.
"""
from run_conditions import STARTS, FOLDS, MAX_SELECTION_SEEDS, ROLLOUT_DECISIONS
from dataclasses import dataclass, field
import copy
import itertools
from lab import exchange


# Explicit ALE numbering, including DOWNFIRE.
ACTIONS = ("NOOP", "FIRE", "UP", "RIGHT", "LEFT", "DOWN", "UPRIGHT", "UPLEFT",
           "DOWNRIGHT", "DOWNLEFT", "UPFIRE", "RIGHTFIRE", "LEFTFIRE", "DOWNFIRE",
           "UPRIGHTFIRE", "UPLEFTFIRE", "DOWNRIGHTFIRE", "DOWNLEFTFIRE")


class ExperimentError(RuntimeError):
    pass


def request(method, **data):
    result = exchange({"op": "experiment", "method": method, **data})
    if not result.get("ok"):
        raise ExperimentError(result.get("error", "experiment failed"))
    return result["result"]


def action_id(action):
    if isinstance(action, str):
        try:
            return ACTIONS.index(action.upper())
        except ValueError:
            raise ValueError("unknown action") from None
    if type(action) is not int or not 0 <= action < 18:
        raise ValueError("action must be 0..17 or an ALE action name")
    return action


def _prediction_score(prediction, actual):
    """Score one declared value without imposing a game-specific state model."""
    if isinstance(prediction, dict):
        if set(prediction) == {"probability"}:
            probability = prediction["probability"]
            if not isinstance(probability, (int, float)) or isinstance(probability, bool) or not 0 <= probability <= 1:
                raise ValueError("probability predictions must be numbers in [0, 1]")
            if type(actual) is not bool:
                raise ValueError("probability predictions require a boolean measured value")
            return {"brier": (float(probability) - float(actual)) ** 2}
        if not set(prediction).issubset({"value", "tolerance"}) or "value" not in prediction:
            raise ValueError("prediction objects use value plus optional tolerance, or probability")
        value, tolerance = prediction["value"], prediction.get("tolerance", 0)
        if not isinstance(tolerance, (int, float)) or isinstance(tolerance, bool) or tolerance < 0:
            raise ValueError("prediction tolerance must be a nonnegative number")
    else:
        value, tolerance = prediction, 0
    if (isinstance(value, (int, float)) and not isinstance(value, bool) and
            isinstance(actual, (int, float)) and not isinstance(actual, bool)):
        error = abs(float(value) - float(actual))
        return {"absolute_error": error, "within_tolerance": error <= tolerance}
    return {"correct": value == actual}


@dataclass(frozen=True)
class Checkpoint:
    id: str
    history: str
    label: str = ""
    _policy: object = field(default=None, repr=False, compare=False)

    def policy_copy(self):
        """Copy the attached policy instance, not module globals or global RNGs."""
        if self._policy is None:
            raise ValueError("checkpoint has no attached policy memory")
        return copy.deepcopy(self._policy)

    def release(self):
        return request("release", checkpoint=self.id)


class Environment:
    def __init__(self):
        self.session = request("open")["session"]
        self.observation = None
        self.history_id = None
        self.done = False

    def _update(self, result):
        self.observation = result["observation"]
        self.history_id = result["history"]
        self.done = result["terminated"] or result["truncated"]
        # Never give caller a reference to the library's current observation.
        return copy.deepcopy(self.observation)

    def reset(self, seed=STARTS[0], *, max_decisions=None):
        return self._update(request("reset", session=self.session, seed=seed, max_decisions=max_decisions))

    def observe(self):
        return self._update(request("observe", session=self.session))

    def step(self, action, *, annotation=None):
        result = request("steps", session=self.session, actions=[action_id(action)], annotations=[annotation])
        self._update(result)
        return result["rows"][0]

    def actions(self, actions):
        """Yield every transition; stream any finite sequence in bounded chunks.

        Stop iteration to stop before the next chunk. For per-step stopping
        conditions use step() or rollout(), not this precommitted action stream.
        """
        actions = iter(actions)
        while not self.done:
            chunk = list(itertools.islice(actions, 256))
            if not chunk:
                return
            result = request("steps", session=self.session, actions=[action_id(a) for a in chunk])
            self._update(result)
            yield from result["rows"]

    def rollout(self, policy, *, max_decisions, until=None, explain=False):
        """Adaptive public loop. policy and until execute only in this capsule.

        Does not reset policy memory. until(transition) is checked after each
        step. explain() describes the decision just made and is optional.
        """
        if type(max_decisions) is not int or max_decisions < 0:
            raise ValueError("max_decisions must be a nonnegative integer")
        if self.observation is None:
            self.observe()
        for _ in range(max_decisions):
            if self.done:
                break
            action = policy.act(copy.deepcopy(self.observation))
            annotation = policy.explain() if explain and hasattr(policy, "explain") else None
            row = self.step(action, annotation=annotation)
            yield row
            if until is not None and until(row):
                break

    def clone(self, *, label="", policy=None):
        # Copy before issuing the request: failed copies allocate no checkpoint.
        memory = copy.deepcopy(policy) if policy is not None else None
        result = request("clone", session=self.session, label=label)
        return Checkpoint(result["checkpoint"], result["history"], label, memory)

    def restore(self, checkpoint, *, sticky_seed=None):
        """Exact by default; sticky_seed changes only the future sticky stream.

        Restore policy separately with checkpoint.policy_copy(). No global
        interpreter state is copied. Keep RNG and all memory on the instance.
        """
        handle = checkpoint.id if isinstance(checkpoint, Checkpoint) else checkpoint
        return self._update(request("restore", session=self.session, checkpoint=handle, sticky_seed=sticky_seed))

    def history(self, *, checkpoint=None, history=None, start=0, stop=None, fields=None):
        """Yield persisted public records, including reset at index 0.

        A checkpoint's history is immutable; the active session view grows.
        Field selection is optional. Filtering/predicates can be ordinary Python.
        """
        if checkpoint is not None and history is not None:
            raise ValueError("choose checkpoint or history")
        if checkpoint is None and history is None and self.session is not None:
            self.observe()  # includes the successful prefix of a failed request
        view = checkpoint.history if checkpoint is not None else (history or self.history_id)
        if view is None:
            raise ValueError("reset or restore first")
        while stop is None or start < stop:
            count = 128 if stop is None else min(128, stop-start)
            page = request("history", history=view, start=start, count=count, fields=fields)
            yield from page["rows"]
            if page["next_start"] is None:
                return
            start = page["next_start"]

    def replay_memory(self, policy, *, checkpoint=None):
        """Build a new policy's memory on the recorded public observation prefix.

        Resets policy then calls act on each pre-action observation, discarding
        its actions. This is observation-prefix replay, NOT proof that this
        policy would itself have reached the checkpoint. No frames are advanced.
        """
        if hasattr(policy, "reset"):
            policy.reset()
        for row in self.history(checkpoint=checkpoint):
            if "action" in row:
                policy.act(row["observation"])
        return policy

    def test_predictions(self, checkpoint, actions, predictions, *, measure=None,
                         sticky_seed=None, label=""):
        """Execute a predeclared action sequence and score multi-step predictions.

        predictions maps positive horizons to flat target dictionaries. Built-in
        targets are cumulative ``reward``, ``terminated`` and ``truncated``.
        measure(initial_observation, transition_prefix) may add public,
        learner-defined targets such as death, phase or tracked positions.

        A target prediction is either an exact value, ``{"value": x,
        "tolerance": n}``, or ``{"probability": p}`` for a boolean target.
        The call restores first, advances only to the largest requested horizon,
        and leaves the session at the resulting branch. Every step is charged.
        """
        if not isinstance(predictions, dict) or not predictions:
            raise ValueError("predictions must map horizons to target dictionaries")
        normalized = {}
        for horizon, targets in predictions.items():
            if isinstance(horizon, str) and horizon.isdigit():
                horizon = int(horizon)
            if type(horizon) is not int or horizon < 1 or not isinstance(targets, dict) or not targets:
                raise ValueError("each positive prediction horizon needs a nonempty target dictionary")
            normalized[horizon] = copy.deepcopy(targets)
        requested_actions = [action_id(action) for action in actions]
        largest = max(normalized)
        if largest > len(requested_actions):
            raise ValueError("the action sequence must cover every prediction horizon")
        initial = self.restore(checkpoint, sticky_seed=sticky_seed)
        rows = list(self.actions(requested_actions[:largest]))
        reports = []
        for horizon in sorted(normalized):
            prefix = rows[:horizon]
            actual = {
                "reward": sum(row["reward"] for row in prefix),
                "terminated": any(row["terminated"] for row in prefix),
                "truncated": any(row["truncated"] for row in prefix),
            }
            if measure is not None:
                measured = measure(copy.deepcopy(initial), copy.deepcopy(prefix))
                if not isinstance(measured, dict) or any(key in actual for key in measured):
                    raise ValueError("measure must return a dictionary without reserved target names")
                actual.update(measured)
            unknown = set(normalized[horizon]) - set(actual)
            if unknown:
                raise ValueError("prediction has no measured target: " + ", ".join(sorted(unknown)))
            scores = {name: _prediction_score(prediction, actual[name])
                      for name, prediction in normalized[horizon].items()}
            reports.append({
                "horizon": horizon,
                "steps_observed": len(prefix),
                "ended_before_horizon": len(prefix) < horizon,
                "prediction": normalized[horizon],
                "actual": {name: actual[name] for name in normalized[horizon]},
                "scores": scores,
            })
        return {
            "label": label,
            "checkpoint": checkpoint.id if isinstance(checkpoint, Checkpoint) else checkpoint,
            "continuation": "exact" if sticky_seed is None else "resampled_sticky",
            "history": self.history_id,
            "horizons": reports,
        }

    def close(self):
        if self.session is not None:
            request("close", session=self.session)
            self.session = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


def limits():
    return request("limits")


def status():
    reply = exchange({"op": "status"})
    if not reply.get("ok"):
        raise ExperimentError(reply.get("error"))
    return reply["result"]


@dataclass(frozen=True)
class Evaluation:
    """Immutable submitted source identity; results remain until release()."""
    id: str
    policy_sha256: str

    def result(self):
        return _evaluation_request("result", job=self.id)

    def wait(self, timeout=None):
        """Wait locally; timeout does not cancel the background experiment."""
        import time
        deadline = None if timeout is None else time.monotonic() + timeout
        while True:
            result = self.result()
            if result["status"] in ("completed", "failed", "cancelled"):
                return result
            if deadline is not None and time.monotonic() >= deadline:
                raise TimeoutError("evaluation still running; retrieve or cancel using its job ID")
            time.sleep(.05)

    def cancel(self):
        return _evaluation_request("cancel", job=self.id)

    def release(self):
        return _evaluation_request("release", job=self.id)


def _evaluation_request(method, **data):
    response = exchange(dict(op="evaluation", method=method, **data))
    if not response.get("ok"):
        raise ExperimentError(response.get("error", "evaluation request failed"))
    return response["result"]


def submit_evaluation(policy="policy.py", *, seeds=None, fold="exploration",
                      max_decisions=3000, workers=2):
    """Submit a frozen source copy. Editing the local file cannot alter this job.

    Up to two episodes run globally at once. workers=1 provides a sequential
    comparison. Requests from the capsule remain sequential; jobs overlap.
    """
    from lab import local_path
    path = local_path(policy)
    if not path.is_file() or path.suffix != ".py":
        raise ValueError("policy must name a Python source file inside the capsule")
    if seeds is None and fold == "exploration":
        seeds = tuple(STARTS[:2])
    if fold != "exploration" and seeds is not None:
        raise ValueError("omit seeds when claiming a protected development fold")
    result = _evaluation_request("submit", source=path.read_text(),
                                 seeds=None if seeds is None else list(seeds), fold=fold,
                                 max_decisions=max_decisions, workers=workers)
    return Evaluation(result["job"], result["policy_sha256"])
