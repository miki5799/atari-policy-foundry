"""Pinned v1/v1-dense/v2 evaluation and action-only probe capability.

The shared Broker owns mailbox, lifecycle, candidate isolation and accounting.
This class adds only the original bounded trace/counterexample/checkpoint views.
`checkpoint_windows="fixed"` preserves v1; "selectable" preserves dense/v2.
`isolated_preflight=True` adds the v2 zero-frame policy validation before reserve.

Trust requirements: policy_factory must be the qualified disposable isolated
PolicyProcess adapter, never an in-host exec of submitted source. V2 also requires
launcher-selected Python3.12, source-denial and same-profile tool preflights;
these remain launcher/adapter obligations and are not proved by this capability.
Runtime clone/restore/release must be learning-only, opaque, preserve native and
sticky state, use max256 LRU, and never rewind run accounting. Restore retains
the runtime's current decision guard. Root supplies those methods or an exact
adapter; this module does not access private native state or replace the runtime.
"""
from __future__ import annotations

from collections import deque
import hashlib
import time

from .experiments import ExperimentError


class PolicyValidationError(ExperimentError):
    """V2 fixed public preflight message, recognized by the shared broker."""


def life_value(obs):
    return next((o["value"] for o in obs["objects"] if o["category"] == "Lives"), None)


class MinimalCapabilities:
    def __init__(self, broker, *, checkpoint_windows, isolated_preflight):
        if checkpoint_windows not in ("fixed", "selectable"):
            raise ValueError("checkpoint_windows must be fixed or selectable")
        if type(isolated_preflight) is not bool:
            raise ValueError("isolated_preflight must be explicit bool")
        required = ("clone", "restore", "release")
        missing = [name for name in required if not callable(getattr(broker.runtime, name, None))]
        if missing:
            raise ValueError("minimal capability requires learning runtime hooks: " + ", ".join(missing))
        self.broker = broker
        self.runtime = broker.runtime
        self.policy_factory = broker.policy_factory
        self.selectable_windows = checkpoint_windows == "selectable"
        self.isolated_preflight = isolated_preflight
        self.handles = set()

    @property
    def private(self):
        return self.broker.private

    @property
    def deadline(self):
        return self.broker.deadline

    def event(self, value):
        self.broker.event(value)

    def status(self):
        # Historical minimal public budget has exactly these four fields.
        budget = self.broker.status()
        return {key: budget[key] for key in ("seconds_remaining", "charged_native_frames",
                "completed_native_frames", "native_frame_budget")}

    def reserve(self, decisions, request_id):
        frames = self.broker.reserve(decisions, request_id)
        self.event({"type": "reservation", "request": request_id, "native_frames": frames})
        return frames

    def reconcile(self, reserved, before):
        self.broker.reconcile(reserved, before)

    def snapshot(self):
        h = self.runtime.clone()
        self.handles.add(h)
        return h

    def evaluate(self, request, request_id):
        source = request["source"]
        if not isinstance(source, str) or len(source.encode()) > 200_000:
            raise ValueError("single-file policy must be at most 200 KB")
        seeds = request.get("seeds", [0])
        if not isinstance(seeds, list) or not 1 <= len(seeds) <= 2 or len(set(seeds)) != len(seeds):
            raise ValueError("one or two distinct development seeds required")
        if any(type(s) is not int or s not in range(8) for s in seeds):
            raise ValueError("development seeds are 0..7")
        limit = request.get("max_decisions", 3000)
        stride = request.get("trace_stride", 25)
        checkpoint_stride = request.get("checkpoint_stride", 50) if self.selectable_windows else 50
        event_retention = request.get("event_retention", "first") if self.selectable_windows else "first"
        if type(limit) is not int or not 1 <= limit <= 27000 or type(stride) is not int or stride < 1:
            raise ValueError("invalid decision limit or trace stride")
        if type(checkpoint_stride) is not int or not 1 <= checkpoint_stride <= 50:
            raise ValueError("checkpoint stride must be 1..50")
        if event_retention not in ("first", "latest"):
            raise ValueError("event retention must be first or latest")
        if self.isolated_preflight:
            if not source.strip():
                raise PolicyValidationError("empty policy source; define Policy() and act(observation); zero frames reserved")
            if time.time() >= self.deadline:
                raise ValueError("learning deadline reached")
            # Compile, instantiate, check the callable interface and reset only in
            # the disposable sandboxed worker. No simulator observation/step is
            # needed; invalid submissions reserve zero frames. Wall time still runs.
            validator = None
            try:
                validator = self.policy_factory(source)
                validator.reset()
            except Exception as exc:
                reason = {"syntax": "policy syntax is invalid",
                          "interface": "define callable Policy() and act(observation) accepting one observation",
                          "initialization": "isolated policy initialization failed",
                          "reset": "isolated policy reset() failed",
                          "timeout": "isolated initialization or reset() timed out"}.get(
                              getattr(exc, "category", None), "isolated policy initialization or reset could not complete")
                raise PolicyValidationError(reason + "; zero frames reserved") from None
            finally:
                if validator is not None:
                    validator.close()
        reservation = self.reserve(len(seeds)*limit, request_id)
        before = self.runtime.total_native_frames
        self.private.mkdir(parents=True, exist_ok=True)
        candidate = self.private / "candidates" / (request_id + ".py")
        candidate.parent.mkdir(exist_ok=True)
        candidate.write_text(source)
        self.event({"type": "candidate", "request": request_id,
                    "sha256": hashlib.sha256(source.encode()).hexdigest(), "seeds": seeds})
        # A new evaluation expires previous request checkpoints. Keep every
        # death-window and recent handle from this request, releasing unused ones.
        for handle in self.handles:
            self.runtime.release(handle)
        self.handles.clear()
        retained = set()
        episodes = []
        # Reconcile only on a completed request. Interrupted requests keep reservation.
        for seed in seeds:
            self.runtime.max_decisions = limit
            obs = self.runtime.reset(seed)
            reward_sum = 0.0
            history = deque(maxlen=16)
            checkpoints = deque(maxlen=4)
            trace, deaths, events = [], [], []

            def release_unused():
                # Completed seeds, first eight deaths, selected eight events,
                # and four recent checkpoints own references independently.
                # At most 2 * (8 + 8 + 1) * 4 = 136 handles remain live.
                live = retained | {h for _, h in checkpoints}
                live.update(c["id"] for item in deaths + events for c in item["checkpoints"])
                for handle in self.handles - live:
                    self.runtime.release(handle)
                    self.handles.discard(handle)

            start = time.time()
            worker = self.policy_factory(source)
            try:
                worker.reset()
                for index in range(limit):
                    if time.time() >= self.deadline:
                        raise TimeoutError("learning deadline reached during evaluation")
                    if index % checkpoint_stride == 0:
                        if len(checkpoints) == checkpoints.maxlen:
                            if self.selectable_windows:
                                checkpoints.popleft()
                                release_unused()
                            else:
                                expired = checkpoints[0][1]
                                if expired not in retained:
                                    self.runtime.release(expired)
                                    self.handles.discard(expired)
                        checkpoints.append((index, self.snapshot()))
                    action = worker.act(obs)
                    transition = self.runtime.step(action)
                    row = {"observation": obs, "action": action,
                           "reward": transition["reward"], "next_observation": transition["observation"],
                           "terminated": transition["terminated"], "truncated": transition["truncated"]}
                    history.append(row)
                    if index % stride == 0 and len(trace) < 256:
                        trace.append(row)
                    old_life, new_life = life_value(obs), life_value(transition["observation"])
                    if old_life is not None and new_life is not None and new_life < old_life and len(deaths) < 8:
                        if not self.selectable_windows:
                            retained.update(h for _, h in checkpoints)
                        deaths.append({"decision": index+1, "window": list(history),
                                       "checkpoints": [{"decision": i, "id": h} for i,h in checkpoints]})
                    if (transition["reward"] != 0 or transition["terminated"]) and (len(events) < 8 or event_retention == "latest"):
                        if not self.selectable_windows:
                            retained.update(h for _, h in checkpoints)
                        if len(events) == 8:
                            events.pop(0)
                        events.append({"decision": index+1, "window": list(history),
                                       "checkpoints": [{"decision": i, "id": h} for i,h in checkpoints]})
                        if self.selectable_windows:
                            release_unused()
                    reward_sum += transition["reward"]
                    obs = transition["observation"]
                    if transition["terminated"] or transition["truncated"]:
                        break
                retained.update(self.handles if self.selectable_windows else (h for _, h in checkpoints))
                episodes.append({"seed": seed, "return": reward_sum,
                                 "decisions": obs["episode_step"],
                                 "outcome": transition["termination_reason"],
                                 "seconds": time.time()-start, "trace": trace,
                                 "death_counterexamples": deaths, "event_counterexamples": events,
                                 "recent_checkpoints": [{"decision": i, "id": h} for i,h in checkpoints]})
            finally:
                worker.close()
        self.reconcile(reservation, before)
        self.event({"type": "evaluation_completed", "request": request_id,
                    "episodes": [{k:v for k,v in ep.items() if k not in {"trace", "death_counterexamples", "event_counterexamples", "recent_checkpoints"}} for ep in episodes],
                    **self.status()})
        return {"episodes": episodes, "budget": self.status()}

    def probe(self, request, request_id):
        handle = request["checkpoint"]
        seqs = request["actions"]
        if handle not in self.handles:
            raise ValueError("unknown checkpoint")
        if not isinstance(seqs, list) or not 1 <= len(seqs) <= 8:
            raise ValueError("one to eight action sequences required")
        if any(not isinstance(s, list) or not 1 <= len(s) <= 128 or any(type(a) is not int or not 0 <= a < 18 for a in s) for s in seqs):
            raise ValueError("each sequence needs 1..128 actions in 0..17")
        reservation = self.reserve(sum(map(len,seqs)), request_id)
        before = self.runtime.total_native_frames
        branches = []
        for seq in seqs:
            obs = self.runtime.restore(handle)
            trace = []
            for action in seq:
                if time.time() >= self.deadline:
                    raise TimeoutError("learning deadline reached during probe")
                tr = self.runtime.step(action)
                trace.append({"observation":obs,"action":action,"reward":tr["reward"],
                              "next_observation":tr["observation"],"terminated":tr["terminated"],"truncated":tr["truncated"]})
                obs = tr["observation"]
                if tr["terminated"] or tr["truncated"]:
                    break
            branches.append(trace)
        self.reconcile(reservation,before)
        self.event({"type":"probe_completed","request":request_id,"branches":len(branches),**self.status()})
        return {"branches":branches,"budget":self.status(),"note":"Action-only probe; no policy memory was restored."}

    def dispatch(self, request, request_id):
        op = request.get("op")
        if op == "status":
            return self.status()
        if op == "evaluate":
            return self.evaluate(request, request_id)
        if op == "probe":
            return self.probe(request, request_id)
        raise ValueError("unknown operation")

    def close(self):
        for handle in self.handles:
            self.runtime.release(handle)
        self.handles.clear()
