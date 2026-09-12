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
import threading
from pathlib import Path

from runtime import Runtime, LOCAL
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import policy_process
policy_process.DEFAULT_PYTHON = LOCAL / "venv/bin/python"
from policy_process import PolicyProcess
from experiments import Experiments, ExperimentError
from folds import DevelopmentFolds, FoldError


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


class PolicyValidationError(ValueError):
    """Only fixed public messages; no worker exception text or trusted paths."""


class Broker:
    def __init__(self, capsule, private, deadline, frame_budget=500_000, *, game,
                 development_folds=None):
        self.capsule, self.private = Path(capsule), Path(private)
        self.deadline, self.frame_budget = deadline, frame_budget
        self.budget_lock = threading.RLock()
        self.charged_frames = 0
        self.completed_frames = 0
        self.runtime = Runtime(game, training=True, max_decisions=27000)
        self.development_folds = DevelopmentFolds(development_folds)
        self.mailbox = self.capsule / "mailbox"
        for part in ("requests", "responses"):
            (self.mailbox / part).mkdir(parents=True, exist_ok=True)
        self.experiments = Experiments(self)
        self.events = self.private / "training-events.jsonl"
        from evaluations import Evaluations
        self.evaluations = Evaluations(self, PolicyProcess)
        self._record_folds()

    def _record_folds(self):
        write_json(self.private / "development-folds.json", self.development_folds.snapshot())

    def development_selection(self, kind="exploration", seeds=None, *, claim=False):
        try:
            with self.budget_lock:
                method = self.development_folds.claim if claim else self.development_folds.preview
                selection = method(kind, seeds)
                if claim and kind != "exploration":
                    self._record_folds()
            return selection
        except FoldError as exc:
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
                    "development_folds": self.development_folds.snapshot()}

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

    def reset_runtime(self, runtime, seed, request_id):
        """Reserve and charge the deterministic random no-op start."""
        reserved = self.reserve(runtime.start_noops(seed), request_id)
        before = runtime.total_native_frames
        try:
            observation = runtime.reset(seed)
        except BaseException:
            self.settle(reserved, runtime.total_native_frames - before, failed=True)
            raise
        self.settle(reserved, runtime.total_native_frames - before)
        return observation

    def close(self):
        # Stop/join producers before closing the single-owner history database.
        self.evaluations.close()
        self.experiments.close()

    def evaluate(self, request, request_id):
        source = request["source"]
        if not isinstance(source, str) or len(source.encode()) > 200_000:
            raise ValueError("single-file policy must be at most 200 KB")
        kind, requested_seeds = request.get("fold", "exploration"), request.get("seeds")
        self.development_selection(kind, requested_seeds)
        limit = request.get("max_decisions", 3000)
        if type(limit) is not int or not 1 <= limit <= self.frame_budget // 4:
            raise ExperimentError("invalid decision limit")
        if any(key in request for key in ("trace_stride", "checkpoint_stride", "event_retention")):
            raise ExperimentError("legacy diagnostic options removed; use public history and explicit checkpoints")
        if not source.strip():
            raise PolicyValidationError("empty policy source; define Policy() and act(observation); zero frames reserved")
        if time.time() >= self.deadline:
            raise ExperimentError("learning deadline reached")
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
        selection = self.development_selection(kind, requested_seeds, claim=True)
        seeds = list(selection.seeds)
        digest = hashlib.sha256(source.encode()).hexdigest()
        candidate = self.private / "candidates" / (digest + ".py")
        candidate.parent.mkdir(exist_ok=True)
        if not candidate.exists():
            candidate.write_text(source)
        self.event({"type": "candidate", "request": request_id, "sha256": digest,
                    "fold": selection.name, "seeds": seeds, "max_decisions": limit})
        episodes = []
        api = self.experiments
        sid = api.open()["session"]
        try:
            for seed in seeds:
                initial = api.reset(sid, seed, limit, allow_protected=kind != "exploration", request_id=request_id)
                if initial["terminated"]:
                    episodes.append(dict(seed=seed, **{"return": 0.0}, decisions=0,
                        native_frames=initial["startup_native_frames"], outcome="game_over",
                        history=initial["history"], start_noops=initial["start_noops"],
                        startup_native_frames=initial["startup_native_frames"]))
                    continue
                reward_sum, decisions = 0.0, 0
                worker = PolicyProcess(source)
                try:
                    worker.reset()
                    while decisions < limit:
                        result = api.steps(sid, [0] * min(api.ACTION_CHUNK, limit-decisions),
                                           None, request_id, worker=worker)
                        reward_sum += sum(row["reward"] for row in result["rows"])
                        decisions += len(result["rows"])
                        if result["terminated"] or result["truncated"]:
                            break
                    episodes.append(dict(seed=seed, **{"return": reward_sum}, decisions=decisions,
                        native_frames=result["rows"][-1]["episode_native_frames"],
                        outcome=result["rows"][-1]["termination_reason"], history=result["history"],
                        start_noops=initial["start_noops"],
                        startup_native_frames=initial["startup_native_frames"]))
                finally:
                    worker.close()
        finally:
            api.dispatch({"method": "close", "session": sid}, request_id)
        self.event({"type": "evaluation_completed", "request": request_id,
                    "episodes": episodes, **self.status()})
        return {"fold": selection.name, "episodes": episodes, "budget": self.status()}

    def probe(self, request, request_id):
        # CLI convenience only: exactly the same handles, history and accounting
        # as Environment.restore/actions. No automatic checkpoint lifecycle.
        api = self.experiments
        handle, seqs = request.get("checkpoint"), request.get("actions")
        api._checkpoint(handle)
        if not isinstance(seqs, list) or not 1 <= len(seqs) <= 8 or any(
                not isinstance(seq, list) or not 1 <= len(seq) <= api.ACTION_CHUNK or any(
                    type(a) is not int or not 0 <= a < 18 for a in seq) for seq in seqs):
            raise ExperimentError("one to eight sequences of 1..256 actions in 0..17 required")
        sid = api.open()["session"]
        branches = []
        try:
            for seq in seqs:
                api.restore(sid, handle)
                branches.append(api.steps(sid, seq, None, request_id)["rows"])
        finally:
            api.dispatch({"method": "close", "session": sid}, request_id)
        return {"branches": branches, "budget": self.status(),
                "note": "Action-only probe; policy memory is not restored."}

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
                elif op == "evaluate": response=self.evaluate(request,rid)
                elif op == "evaluation": response=self.evaluations.dispatch(request, rid)
                elif op == "probe": response=self.probe(request,rid)
                elif op == "experiment": response=self.experiments.dispatch(request,rid)
                else: raise ValueError("unknown operation")
                response={"ok":True,"result":response}
            except Exception as exc:
                # Never return privileged stack traces, filesystem or simulator repr.
                message = str(exc) if isinstance(exc, (PolicyValidationError, ExperimentError)) else "request failed; inspect your policy or ask for a smaller experiment."
                response={"ok":False,"error":type(exc).__name__ + ": " + message}
                self.event({"type":"request_failed","request":rid,"error":type(exc).__name__+": "+str(exc)[:1000]})
            write_json(self.mailbox/"responses"/(rid+".json"),response)
            return True
        return progressed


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
        result.update(start_noops=rt.last_start_noops,
                      startup_native_frames=rt.last_start_native_frames,
                      native_frames=rt.total_native_frames)
        if rt.startup_terminated:
            result.update(status="completed", outcome="game_over")
        for i in range(max_decisions):
            if result["status"] == "completed": break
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
