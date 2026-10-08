"""Trusted file-mailbox learning broker and clone-free final evaluator.

The learner never imports this module. Request code runs in PolicyProcess,
not in the trusted simulator. All simulation is charged before execution.
"""
from __future__ import annotations

import json
import re
import tempfile
import os
import time
import threading
from pathlib import Path

from runtime import Runtime, LOCAL
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import policy_process
policy_process.DEFAULT_PYTHON = LOCAL / "venv/bin/python"
from policy_process import PolicyProcess
from experiments import Experiments, ExperimentError
from seeds import DEFAULT_DEVELOPMENT_SEEDS, validate_seeds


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


class Broker:
    def __init__(self, capsule, private, deadline, frame_budget=20_000_000, *, game,
                 development_seeds=None):
        self.capsule, self.private = Path(capsule), Path(private)
        self.deadline, self.frame_budget = deadline, frame_budget
        self.budget_lock = threading.RLock()
        self.charged_frames = 0
        self.completed_frames = 0
        self.runtime = Runtime(game, training=True, max_decisions=27000)
        self.development_seeds = validate_seeds(
            DEFAULT_DEVELOPMENT_SEEDS if development_seeds is None else development_seeds)
        self.mailbox = self.capsule / "mailbox"
        for part in ("requests", "responses"):
            (self.mailbox / part).mkdir(parents=True, exist_ok=True)
        self.experiments = Experiments(self)
        self.events = self.private / "training-events.jsonl"
        from evaluations import Evaluations
        self.evaluations = Evaluations(self, PolicyProcess)

    def select_seeds(self, seeds):
        try:
            return validate_seeds(seeds, allowed=self.development_seeds)
        except ValueError as exc:
            raise ExperimentError(str(exc)) from None

    def event(self, obj):
        with self.events.open("a") as f:
            f.write(json.dumps({"time": time.time(), **obj}, allow_nan=False) + "\n")

    def status(self):
        with self.budget_lock:
            return {"seconds_remaining": max(0, self.deadline-time.time()),
                    "charged_native_frames": self.charged_frames,
                    "completed_native_frames": self.completed_frames,
                    "native_frame_budget": self.frame_budget,
                    "development_seeds": list(self.development_seeds)}

    def reserve(self, decisions, request_id):
        with self.budget_lock:
            if time.time() >= self.deadline:
                raise ExperimentError("learning deadline reached")
            frames = decisions * 4
            if self.charged_frames + frames > self.frame_budget:
                raise ExperimentError("native-frame budget exhausted; request a smaller experiment")
            self.charged_frames += frames
            return frames

    def settle(self, reserved, used, *, failed=False):
        with self.budget_lock:
            self.completed_frames += used
            if not failed:
                self.charged_frames -= reserved-used

    def reconcile(self, reserved, before):
        self.settle(reserved, self.runtime.total_native_frames - before)

    def close(self):
        # Stop/join producers before closing the single-owner history database.
        self.evaluations.close()
        self.experiments.close()


    def poll_once(self):
        progressed = self.evaluations.pump()
        for part in (self.mailbox, self.mailbox/"requests", self.mailbox/"responses"):
            if part.is_symlink() or part.resolve() != part.absolute():
                raise RuntimeError("mailbox directory boundary changed")
        for path in sorted((self.mailbox/"requests").glob("*.json")):
            rid = path.stem
            if not re.fullmatch(r"[a-f0-9-]{32,36}",rid):
                continue
            if (self.mailbox/"responses"/(rid+".json")).exists():
                continue
            try:
                if path.is_symlink() or path.stat().st_size > 300_000:
                    raise ValueError("invalid request file")
                request=json.loads(path.read_text())
                op=request.get("op")
                if op == "status": response=self.status()
                elif op == "evaluation": response=self.evaluations.dispatch(request, rid)
                elif op == "experiment": response=self.experiments.dispatch(request,rid)
                else: raise ValueError("unknown operation")
                response={"ok":True,"result":response}
            except Exception as exc:
                # Never return privileged stack traces, filesystem or simulator repr.
                message = str(exc) if isinstance(exc, ExperimentError) else "request failed; inspect your policy or ask for a smaller experiment."
                response={"ok":False,"error":type(exc).__name__ + ": " + message}
                self.event({"type":"request_failed","request":rid,"error":type(exc).__name__+": "+str(exc)[:1000]})
            write_json(self.mailbox/"responses"/(rid+".json"),response)
            return True
        return progressed


def final_episode(source, seed, output, max_decisions=5000000, *, game):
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
