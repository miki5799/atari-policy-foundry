"""Public programmable learning environment; no simulator dependencies.

Transport/lifecycle and public instrument conveniences. No native diagnosis,
strategy or game rules. Instrument callbacks run in the learner capsule.
Call from inside the exported capsule. Requests must remain sequential.
"""
from run_conditions import STARTS, FOLDS, MAX_SELECTION_SEEDS, ROLLOUT_DECISIONS
from dataclasses import dataclass, field
import copy
import itertools
import json
from pathlib import Path
import time
import uuid

CAPSULE = Path(__file__).resolve().parent


def local_path(value):
    path = (CAPSULE / value).resolve()
    if not path.is_relative_to(CAPSULE):
        raise ValueError("paths must stay inside the capsule")
    return path


def exchange(request):
    request_id = uuid.uuid4().hex
    requests = CAPSULE / "mailbox" / "requests"
    responses = CAPSULE / "mailbox" / "responses"
    requests.mkdir(parents=True, exist_ok=True)
    responses.mkdir(parents=True, exist_ok=True)
    destination = requests / (request_id + ".json")
    temporary = requests / (request_id + ".tmp")
    temporary.write_text(json.dumps(request) + "\n")
    temporary.replace(destination)
    response = responses / (request_id + ".json")
    deadline = time.monotonic() + 1800
    while not response.exists():
        if time.monotonic() >= deadline:
            raise TimeoutError(
                "No response within 1800 seconds. The request may still be running; "
                "inspect its eventual response before submitting it again: " + str(response)
            )
        time.sleep(0.005)
    result = json.loads(response.read_text())
    # Successful envelopes are transient; public trajectories remain in history.
    # Retain failed requests for inspection.
    if result.get("ok"):
        destination.unlink(missing_ok=True)
        response.unlink(missing_ok=True)
    return result


# Explicit ALE numbering, including DOWNFIRE.
ACTIONS = ("NOOP", "FIRE", "UP", "RIGHT", "LEFT", "DOWN", "UPRIGHT", "UPLEFT",
           "DOWNRIGHT", "DOWNLEFT", "UPFIRE", "RIGHTFIRE", "LEFTFIRE", "DOWNFIRE",
           "UPRIGHTFIRE", "UPLEFTFIRE", "DOWNRIGHTFIRE", "DOWNLEFTFIRE")


class ExperimentError(RuntimeError):
    pass


def request(method=None, *, op="experiment", **data):
    payload = dict(op=op, **data)
    if method is not None:
        payload["method"] = method
    response = exchange(payload)
    if not response.get("ok"):
        raise ExperimentError(response.get("error", "experiment failed"))
    return response["result"]


def status():
    return request(op="status")


def action_id(action):
    if isinstance(action, str):
        try:
            return ACTIONS.index(action.upper())
        except ValueError:
            raise ValueError("unknown action") from None
    if type(action) is not int or not 0 <= action < 18:
        raise ValueError("action must be 0..17 or an ALE action name")
    return action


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
        self.terminated = self.truncated = False

    def _update(self, result):
        self.observation = result["observation"]
        self.history_id = result["history"]
        self.done = result["terminated"] or result["truncated"]
        self.terminated, self.truncated = result["terminated"], result["truncated"]
        # Never give caller a reference to the library's current observation.
        return copy.deepcopy(self.observation)

    def reset(self, seed=STARTS[0], *, max_steps=None):
        return self._update(request("reset", session=self.session, seed=seed, max_steps=max_steps))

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

    def rollout(self, policy, *, max_steps, until=None, explain=False):
        """Adaptive public loop. policy and until execute only in this capsule.

        Does not reset policy memory. until(transition) is checked after each
        step. explain() describes the decision just made and is optional.
        """
        if type(max_steps) is not int or max_steps < 0:
            raise ValueError("max_steps must be a nonnegative integer")
        if self.observation is None:
            self.observe()
        for _ in range(max_steps):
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

    def restore(self, checkpoint):
        """Exact continuation, including the saved native game RNG.

        Restore policy separately with checkpoint.policy_copy(). No global
        interpreter state is copied. Keep RNG and all memory on the instance.
        """
        handle = checkpoint.id if isinstance(checkpoint, Checkpoint) else checkpoint
        return self._update(request("restore", session=self.session, checkpoint=handle))

    def history(self, *, history=None, start=0, stop=None, fields=None):
        """Yield persisted public records, including reset at index 0.

        A checkpoint's history is immutable; the active session view grows.
        Field selection is optional. Filtering/predicates can be ordinary Python.
        """
        if history is None and self.session is not None:
            self.observe()  # includes the successful prefix of a failed request
        view = history or self.history_id
        if view is None:
            raise ValueError("reset or restore first")
        while stop is None or start < stop:
            count = 128 if stop is None else min(128, stop-start)
            page = request("history", history=view, start=start, count=count, fields=fields)
            yield from page["rows"]
            if page["next_start"] is None:
                return
            start = page["next_start"]

    def replay_memory(self, policy, *, history=None):
        """Build a new policy's memory on the recorded public observation prefix.

        Resets policy then calls act on each pre-action observation, discarding
        its actions. This is observation-prefix replay, NOT proof that this
        policy would itself have reached the checkpoint. No frames are advanced.
        """
        if hasattr(policy, "reset"):
            policy.reset()
        for row in self.history(history=history):
            if "action" in row:
                policy.act(row["observation"])
        return policy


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


@dataclass(frozen=True)
class Evaluation:
    """Immutable submitted source identity; results remain available for the run."""
    id: str
    policy_sha256: str

    def result(self):
        return request("result", op="evaluation", job=self.id)

    def wait(self, timeout=None):
        """Wait locally; timeout does not cancel the background experiment."""
        deadline = None if timeout is None else time.monotonic() + timeout
        while True:
            result = self.result()
            if result["status"] in ("completed", "failed", "cancelled"):
                return result
            if deadline is not None and time.monotonic() >= deadline:
                raise TimeoutError("evaluation still running; retrieve or cancel using its job ID")
            time.sleep(.05)

    def cancel(self):
        return request("cancel", op="evaluation", job=self.id)


def submit_evaluation(policy="policy.py", *, seeds,
                      max_steps=3000, workers=2):
    """Submit a frozen source copy. Editing the local file cannot alter this job.

    Up to two episodes run globally at once. workers=1 provides a sequential
    comparison. Requests from the capsule remain sequential; jobs overlap.
    """
    path = local_path(policy)
    from policy_bundle import pack_policy
    result = request("submit", op="evaluation", source=pack_policy(path),
                                 seeds=list(seeds),
                                 max_steps=max_steps, workers=workers)
    return Evaluation(result["job"], result["policy_sha256"])
