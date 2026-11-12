"""Public sessions, checkpoints and observation-prefix replay."""
from dataclasses import dataclass, field
import copy
import itertools

from lab import local_path, request
from run_conditions import STARTS


# Explicit ALE numbering, including DOWNFIRE.
ACTIONS = ("NOOP", "FIRE", "UP", "RIGHT", "LEFT", "DOWN", "UPRIGHT", "UPLEFT",
           "DOWNRIGHT", "DOWNLEFT", "UPFIRE", "RIGHTFIRE", "LEFTFIRE", "DOWNFIRE",
           "UPRIGHTFIRE", "UPLEFTFIRE", "DOWNRIGHTFIRE", "DOWNLEFTFIRE")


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
        self.start_id = None
        self.done = False
        self.terminated = self.truncated = False

    def _update(self, result):
        self.observation = result["observation"]
        self.history_id = result["history"]
        self.start_id = result["start_id"]
        self.done = result["terminated"] or result["truncated"]
        self.terminated, self.truncated = result["terminated"], result["truncated"]
        # Never give caller a reference to the library's current observation.
        return copy.deepcopy(self.observation)

    def reset(self, seed=STARTS[0] if STARTS else None, *, max_steps=None):
        """Use a fixed Train start, or draw a new episode in fresh mode."""
        return self._update(request("reset", session=self.session, seed=seed, max_steps=max_steps))

    def repeat(self, start_id, *, max_steps=None):
        """Start again from an observed fresh Train start if the offer permits it."""
        return self._update(request("repeat", session=self.session, seed=start_id, max_steps=max_steps))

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
        from reports import history_rows
        yield from history_rows(view, start=start, stop=stop, fields=fields)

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


