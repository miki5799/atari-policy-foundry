"""Public programmable learning environment; no simulator dependencies.

Transport/lifecycle only. Call from inside the exported capsule. Requests must remain sequential.
"""
from run_conditions import STARTS, FOLDS, MAX_SELECTION_SEEDS, ROLLOUT_DECISIONS
from dataclasses import dataclass
import copy
import itertools
from lab import exchange
from lab import finish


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

        Does not call policy.reset(). until(transition) is checked after each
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






    def history(self, *, history=None, start=0, stop=None, fields=None):
        """Yield recorded public trajectory rows; reset is row zero."""
        if history is None and self.session is not None:
            self.observe()
        view = history if history is not None else self.history_id
        if view is None:
            raise ValueError("reset first or provide a history handle")
        while stop is None or start < stop:
            count = 128 if stop is None else min(128, stop - start)
            page = request("history", history=view, start=start, count=count, fields=fields)
            yield from page["rows"]
            if page["next_start"] is None:
                return
            start = page["next_start"]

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

    Up to two episodes run globally at once. workers=1 runs that job sequentially. Requests from the capsule remain sequential; jobs overlap.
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
