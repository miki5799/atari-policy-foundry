"""Trusted file-mailbox learning broker and clone-free final evaluator.

The learner never imports this module. Request code runs in PolicyProcess,
not in the trusted simulator. All simulation is charged before execution.
"""
from __future__ import annotations

import hashlib
import json
import re
import tempfile
import os
import time
from collections import deque
from pathlib import Path

from runtime import Runtime, LOCAL
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import policy_process
policy_process.DEFAULT_PYTHON = LOCAL / "venv/bin/python"
from policy_process import PolicyProcess


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".broker-", dir=path.parent)
    temp = Path(name)
    try:
        with os.fdopen(fd, "w") as out:
            json.dump(data, out, separators=(",", ":"), allow_nan=False)
            out.write("\n")
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def life_value(obs):
    return next((o["value"] for o in obs["objects"] if o["category"] == "Lives"), None)


class PolicyValidationError(ValueError):
    """Only fixed public messages; no worker exception text or trusted paths."""


class Broker:
    def __init__(self, capsule, private, deadline, frame_budget=1_000_000, *, game):
        self.capsule, self.private = Path(capsule), Path(private)
        self.deadline, self.frame_budget = deadline, frame_budget
        self.charged_frames = 0
        self.completed_frames = 0
        self.runtime = Runtime(game, training=True, max_decisions=27000, max_snapshots=256)
        self.mailbox = self.capsule / "mailbox"
        for part in ("requests", "responses"):
            (self.mailbox / part).mkdir(parents=True, exist_ok=True)
        self.processed = set()
        self.handles = set()
        self.events = self.private / "training-events.jsonl"

    def event(self, obj):
        with self.events.open("a") as f:
            f.write(json.dumps({"time": time.time(), **obj}, allow_nan=False) + "\n")

    def status(self):
        return {"seconds_remaining": max(0, self.deadline-time.time()),
                "charged_native_frames": self.charged_frames,
                "completed_native_frames": self.completed_frames,
                "native_frame_budget": self.frame_budget}

    def reserve(self, decisions, request_id):
        if time.time() >= self.deadline:
            raise ValueError("learning deadline reached")
        frames = decisions * 4
        if self.charged_frames + frames > self.frame_budget:
            raise ValueError("native-frame budget exhausted; request a smaller experiment")
        self.charged_frames += frames
        self.event({"type": "reservation", "request": request_id, "native_frames": frames})
        return frames

    def reconcile(self, reserved, before):
        used = self.runtime.total_native_frames - before
        self.completed_frames += used
        self.charged_frames -= reserved-used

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
        checkpoint_stride = request.get("checkpoint_stride", 50)
        event_retention = request.get("event_retention", "first")
        if type(limit) is not int or not 1 <= limit <= 27000 or type(stride) is not int or stride < 1:
            raise ValueError("invalid decision limit or trace stride")
        if type(checkpoint_stride) is not int or not 1 <= checkpoint_stride <= 50:
            raise ValueError("checkpoint stride must be 1..50")
        if event_retention not in ("first", "latest"):
            raise ValueError("event retention must be first or latest")
        if not source.strip():
            raise PolicyValidationError("empty policy source; define Policy() and act(observation); zero frames reserved")
        if time.time() >= self.deadline:
            raise ValueError("learning deadline reached")
        # Compile, instantiate, check the callable interface and reset only in
        # the disposable sandboxed worker. No simulator observation/step is
        # needed; invalid submissions reserve zero frames. Wall time still runs.
        validator = None
        try:
            validator = PolicyProcess(source)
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
            worker = PolicyProcess(source)
            try:
                worker.reset()
                for index in range(limit):
                    if time.time() >= self.deadline:
                        raise TimeoutError("learning deadline reached during evaluation")
                    if index % checkpoint_stride == 0:
                        if len(checkpoints) == checkpoints.maxlen:
                            checkpoints.popleft()
                            release_unused()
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
                        deaths.append({"decision": index+1, "window": list(history),
                                       "checkpoints": [{"decision": i, "id": h} for i,h in checkpoints]})
                    if (transition["reward"] != 0 or transition["terminated"]) and (len(events) < 8 or event_retention == "latest"):
                        if len(events) == 8:
                            events.pop(0)
                        events.append({"decision": index+1, "window": list(history),
                                       "checkpoints": [{"decision": i, "id": h} for i,h in checkpoints]})
                        release_unused()
                    reward_sum += transition["reward"]
                    obs = transition["observation"]
                    if transition["terminated"] or transition["truncated"]:
                        break
                retained.update(self.handles)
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

    def poll_once(self):
        for part in (self.mailbox, self.mailbox/"requests", self.mailbox/"responses"):
            if part.is_symlink() or part.resolve() != part.absolute():
                raise RuntimeError("mailbox directory boundary changed")
        for path in sorted((self.mailbox/"requests").glob("*.json")):
            rid = path.stem
            if not re.fullmatch(r"[a-f0-9-]{32,36}",rid):
                continue
            if rid in self.processed:
                continue
            self.processed.add(rid)
            try:
                if path.is_symlink() or path.stat().st_size > 300_000:
                    raise ValueError("invalid request file")
                request=json.loads(path.read_text())
                op=request.get("op")
                if op == "status": response=self.status()
                elif op == "evaluate": response=self.evaluate(request,rid)
                elif op == "probe": response=self.probe(request,rid)
                else: raise ValueError("unknown operation")
                response={"ok":True,"result":response}
            except Exception as exc:
                # Never return privileged stack traces, filesystem or simulator repr.
                message = str(exc) if isinstance(exc, PolicyValidationError) else "request failed; inspect your policy or ask for a smaller experiment."
                response={"ok":False,"error":type(exc).__name__ + ": " + message}
                self.event({"type":"request_failed","request":rid,"error":type(exc).__name__+": "+str(exc)[:1000]})
            write_json(self.mailbox/"responses"/(rid+".json"),response)
            self.event({"type":"request_finished","request":rid})
            return True
        return False


def final_episode(source, seed, output, max_decisions=200000, *, game):
    """Coordinator-only final execution; no clone, no training feedback."""
    rt=Runtime(game, training=False,max_decisions=max_decisions)
    worker=PolicyProcess(source)
    started=time.time()
    result={"seed":seed,"status":"running","return":0.0,"decisions":0}
    write_json(output,result)
    try:
        worker.reset()
        obs=rt.reset(seed)
        for i in range(max_decisions):
            tr=rt.step(worker.act(obs));obs=tr["observation"]
            result.update({"return":result["return"]+tr["reward"],"decisions":i+1,
                           "native_frames":rt.total_native_frames})
            if (i+1)%1000==0:write_json(output,result)
            if tr["terminated"] or tr["truncated"]:
                result.update(status="completed",outcome=tr["termination_reason"])
                break
    except Exception as exc:
        result.update(status="failed",error=type(exc).__name__+": "+str(exc)[:300])
    finally:
        worker.close();result["seconds"]=time.time()-started;write_json(output,result)
    return result
