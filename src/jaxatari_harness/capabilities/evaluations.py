"""Bounded background evaluations. Threads own runtimes, broker owns SQLite.

Only public rows cross the bounded, acknowledged queue. Each episode uses a
fresh sandboxed policy process. JAX compilation is shared, mutable state is not.
"""
from concurrent.futures import ThreadPoolExecutor
import json
import hashlib
import math
import queue
import secrets
import threading
import time

from ..policies.policy_process import PolicyError
from ..scoring import score_panel, start_conditions
from .experiments import ExperimentError, integer


class EvaluationInterrupted(ExperimentError):
    pass


class Evaluations:
    WORKERS = 2
    MAX_ACTIVE_JOBS = 4
    CHUNK = 64

    def __init__(self, broker, policy_factory):
        self.broker, self.policy_factory = broker, policy_factory
        self.pool = None  # no threads/resources until the first submission
        self.messages = queue.Queue(maxsize=self.WORKERS)
        self.jobs = {}
        self.closed = False
        # Study profiles share one worker, so shell clients gain no test parallelism, and
        # report how a policy failed.
        self.study = broker.contract.get("information_projection") == "study-v1"
        self.max_workers = 1 if self.study else self.WORKERS

    def plan(self, req, *, synchronous=False):
        if set(req) - {"op", "method", "source", "fold", "seeds", "episodes", "max_decisions", "workers"}:
            raise ExperimentError("invalid policy test fields")
        source = req.get("source")
        if not isinstance(source, str) or not source.strip() or len(source.encode()) > 200_000:
            raise ExperimentError("empty policy source or source exceeds 200 KB")
        kind = req.get("fold", "train")
        if ("seeds" in req and kind == "fresh") or ("episodes" in req and kind != "fresh"):
            raise ExperimentError("choose a fresh episode count or fixed start IDs")
        selection = self.broker.development_selection(kind, req.get("episodes" if kind == "fresh" else "seeds"))
        frames = self.broker.contract["test_frames"]
        if frames == "chosen":
            limit = integer(req.get("max_decisions"), "explicit decision limit", 1)
        else:
            limit = frames // 4
            if "max_decisions" in req and (type(req["max_decisions"]) is not int or req["max_decisions"] != limit):
                raise ExperimentError("policy test uses the declared fixed frame horizon")
        workers = integer(req.get("workers", 1 if synchronous else self.WORKERS), "evaluation workers", 1, self.max_workers)
        return selection, limit, workers

    def submit(self, req, request_id, *, synchronous=False):
        if self.closed or self.broker.finish_request is not None or time.time() >= self.broker.deadline:
            raise ExperimentError("learning deadline reached")
        selection, limit, workers = self.plan(req, synchronous=synchronous)
        if len(self.jobs) >= self.MAX_ACTIVE_JOBS:
            raise ExperimentError("active evaluation quota reached")
        source = req["source"]

        def claim():
            value = selection.count if selection.kind == "fresh" else req.get("seeds")
            return self.broker.development_selection(selection.kind, value, claim=True, request_id=request_id)

        # Masked legacy requests consume their declared Validation opportunity before
        # private policy initialization, so later availability cannot reveal it.
        feedback = self.broker.feedback
        masked = feedback is not None and getattr(feedback, "projection", "legacy") == "legacy"
        if masked:
            selection = claim()
            feedback.accept(request_id, source, selection.name)
        validator = None
        try:
            validator = self.policy_factory(source)
            validator.reset()
        except Exception as exc:
            detail = ": " + exc.describe() if self.study and isinstance(exc, PolicyError) else ""
            raise ExperimentError("isolated policy initialization/reset failed; zero frames reserved" + detail) from None
        finally:
            if validator is not None:
                validator.close()
        if not masked:
            selection = claim()
        seeds = list(selection.seeds)
        metadata = {"max_decisions": limit, "fold": selection.name}
        token = secrets.token_hex(16)
        digest = hashlib.sha256(source.encode()).hexdigest()
        candidate = self.broker.private / "candidates" / (digest + ".py")
        candidate.parent.mkdir(exist_ok=True)
        if not candidate.exists():
            candidate.write_bytes(source.encode())
        job = dict(id=token, policy_sha256=digest, seeds=list(seeds), **metadata,
                   workers=workers, source=source, pending=list(seeds), tasks={}, rows={},
                   stop=threading.Event(), submitted=time.monotonic(), request=request_id,
                   synchronous=synchronous)
        self.jobs[token] = job
        self.broker.event(dict(type="evaluation_submitted", job=token, sha256=digest,
                               seeds=seeds, workers=workers, **metadata))
        if self.pool is None:
            self.pool = ThreadPoolExecutor(max_workers=self.WORKERS, thread_name_prefix="evaluation")
        self._schedule()
        return self.result(token)

    def _finished(self, job):
        return not job["pending"] and not job["tasks"]

    def _schedule(self):
        if self.closed:
            return
        if getattr(self.broker, "telemetry", None) is not None:
            self.broker.require_telemetry()
        # Global cap, round-robin across jobs. Do not prequeue eight episodes
        # from one job ahead of a newly submitted alternative candidate.
        while sum(len(j["tasks"]) for j in self.jobs.values()) < self.WORKERS:
            eligible = [j for j in self.jobs.values() if j["pending"] and not j["stop"].is_set()
                        and len(j["tasks"]) < j["workers"]]
            if not eligible or self.closed:
                return
            job = min(eligible, key=lambda j: (len(j["tasks"]), j["submitted"]))
            seed = job["pending"].pop(0)
            job["tasks"][seed] = self.pool.submit(self._episode, job, seed)

    def _check(self, job):
        if getattr(self.broker, "telemetry", None) is not None:
            self.broker.require_telemetry()
        if job["stop"].is_set():
            raise EvaluationInterrupted(job["stop_reason"])
        if time.time() >= self.broker.deadline:
            raise EvaluationInterrupted("learning deadline reached")

    def _deliver(self, job, seed, payload):
        # Exactly one unacknowledged message per worker. No unbounded traces,
        # no database access from worker threads, no producer ahead of quota checks.
        ack = threading.Event()
        message = dict(job=job["id"], seed=seed, payload=payload, ack=ack, error=None)
        self.messages.put(message)
        ack.wait()
        if message["error"]:
            raise ExperimentError(message["error"])

    def _episode(self, job, seed):
        rt = None
        worker = None
        result = dict(seed=seed, status="failed", **{"return": 0.0, "decisions": 0}, native_frames=0)
        try:
            self._check(job)
            # Before reset/steps, validate in the actual final policy sandbox.
            worker = self.policy_factory(job["source"])
            worker.reset()
            self._check(job)
            rt = self.broker.runtime.fork()
            rt.max_decisions = job["max_decisions"]
            obs = self.broker.reset_runtime(rt, seed, job['request'])
            result.update(**rt.startup, native_frames=rt.total_native_frames)
            if rt.startup["startup_terminated"]:
                result.update(status="completed", outcome="game_over")
            self._deliver(job, seed, {"initial_observation": obs, "native_frames": rt.total_native_frames,
                                      **rt.startup})
            while result["decisions"] < job["max_decisions"]:
                if result["status"] == "completed": break
                self._check(job)
                count = min(self.CHUNK, job["max_decisions"]-result["decisions"])
                reserved = self.broker.reserve(count, job["request"])
                before, rows, failure = rt.total_native_frames, [], None
                try:
                    for _ in range(count):
                        self._check(job)
                        action = integer(worker.act(obs), "policy action", 0, 17)
                        self._check(job)
                        tr = rt.step(action)
                        if not math.isfinite(tr["reward"]):
                            raise ExperimentError("invalid environment reward")
                        row = dict(observation=obs, action=action, next_observation=tr["observation"],
                                   **{k: v for k, v in tr.items() if k != "observation"})
                        rows.append(row)
                        obs = tr["observation"]
                        result["return"] += tr["reward"]
                        result["decisions"] += 1
                        result["native_frames"] = rt.total_native_frames
                        if tr["terminated"] or tr["truncated"]:
                            result.update(status="completed", outcome=tr["termination_reason"])
                            break
                except BaseException as exc:
                    failure = exc
                try:
                    self._deliver(job, seed, {"rows": rows})
                except BaseException as exc:
                    failure = failure or exc
                finally:
                    self.broker.settle(reserved, rt.total_native_frames-before,
                                       failed=failure is not None and not isinstance(failure, EvaluationInterrupted))
                if failure is not None:
                    raise failure
                if result["status"] == "completed":
                    break
        except BaseException as exc:
            # Fixed messages only. Do not leak simulator paths or source diagnostics.
            message = str(exc) if isinstance(exc, ExperimentError) else "isolated policy or environment execution failed"
            if self.study and isinstance(exc, PolicyError):
                message = exc.describe()
            if rt is not None:
                result.update(**rt.startup, native_frames=rt.total_native_frames)
            result.update(status="cancelled" if isinstance(exc, EvaluationInterrupted) else "failed",
                          error=message)
        finally:
            if worker is not None:
                try:
                    worker.close()
                except Exception:
                    result.update(reporting_status="failed", cleanup_error="policy cleanup failed")
        return result

    def pump(self):
        progressed = False
        # Return control to the mailbox even if a fast worker posts another
        # chunk immediately after acknowledgement.
        for _ in range(self.WORKERS):
            try:
                message = self.messages.get_nowait()
            except queue.Empty:
                break
            progressed = True
            job, seed = self.jobs[message["job"]], message["seed"]
            api = self.broker.experiments
            try:
                payload = message["payload"]
                if "initial_observation" in payload:
                    branch = api._branch()
                    api._append(branch, 0, payload)
                    if job["fold"] == "fresh" and "repeat" in self.broker.rpc.get("experiment", ()):
                        self.broker.train_origins[seed] = branch + ":0"
                    job["rows"][seed] = dict(branch=branch, depth=0,
                        prefix=dict(seed=seed, status="running", **{"return": 0.0, "decisions": 0},
                                    **{k: v for k, v in payload.items() if k != "initial_observation"}))
                else:
                    state = job["rows"][seed]
                    for row in payload["rows"]:
                        api._append(state["branch"], state["depth"]+1, row)
                        state["depth"] += 1
                        prefix = state["prefix"]
                        prefix["return"] += row["reward"]
                        prefix["decisions"] += 1
                        prefix["native_frames"] += row["native_frames"]
            except Exception:
                message["error"] = "public history storage failed; completed prefix retained"
                self.cancel(job["id"], reason="public history storage failed")
                api.db.commit()
            finally:
                message["ack"].set()
        for job in list(self.jobs.values()):
            for seed, future in list(job["tasks"].items()):
                if not future.done():
                    continue
                progressed = True
                del job["tasks"][seed]
                result = future.result()
                state = job["rows"].setdefault(seed, {})
                state["result"] = result
                if "branch" in state:
                    result["history"] = state["branch"] + ":" + str(state["depth"])
            if self._finished(job):
                job["seconds"] = time.monotonic()-job["submitted"]
                try:
                    result = self.result(job["id"])
                    self.broker.experiments.db.execute("INSERT INTO evaluations VALUES (?,?)",
                                                       (job["id"], json.dumps(result, allow_nan=False)))
                    self.broker.experiments.db.commit()
                    if hasattr(self.broker, "record_candidate_outcome"):
                        self.broker.record_candidate_outcome(result)
                    self.broker.event(dict(type="evaluation_completed", request=job["request"], **result))
                finally:
                    if self.broker.telemetry is not None and not job["synchronous"]:
                        self.broker.release_telemetry_admission(job["request"])
                    del self.jobs[job["id"]]
        self._schedule()
        return progressed

    def _job(self, token):
        if not isinstance(token, str) or token not in self.jobs:
            raise ExperimentError("unknown evaluation job")
        return self.jobs[token]

    def result(self, token):
        if not isinstance(token, str):
            raise ExperimentError("unknown evaluation job")
        if token not in self.jobs:
            row = self.broker.experiments.db.execute("SELECT body FROM evaluations WHERE id=?", (token,)).fetchone()
            if row is None:
                raise ExperimentError("unknown evaluation job")
            return {**json.loads(row[0]), "budget": self.broker.public_status()}
        job = self._job(token)
        episodes = []
        for seed in job["seeds"]:
            state = job["rows"].get(seed, {})
            if "result" in state:
                episodes.append(state["result"])
            elif "prefix" in state:
                episodes.append({**state["prefix"], "history": state["branch"] + ":" + str(state["depth"])})
        done = self._finished(job)
        status = "running" if job["tasks"] else "queued"
        if done:
            statuses = {episode["status"] for episode in episodes}
            if statuses == {"completed"} and len(episodes) == len(job["seeds"]):
                status = "completed"
            elif "failed" not in statuses and (job["stop"].is_set() or "cancelled" in statuses):
                status = "cancelled"
            else:
                status = "failed"
        panel = score_panel(episodes, job["seeds"], metric="horizon_return",
                            frames=job["max_decisions"] * 4)
        return dict(job=token, status=status, policy_sha256=job["policy_sha256"],
                    seeds=job["seeds"], starts=start_conditions(self.broker.contract, job["seeds"]),
                    workers=job["workers"],
                    max_decisions=job["max_decisions"], fold=job["fold"],
                    episodes=panel["episodes"], scoring=panel["scoring"],
                    seconds=job.get("seconds", time.monotonic()-job["submitted"]),
                    budget=self.broker.public_status())

    def cancel(self, token, *, reason="evaluation cancelled"):
        if not isinstance(token, str) or token not in self.jobs:
            self.result(token)
            return {"cancellation_requested": False}
        job = self._job(token)
        if self._finished(job):
            return {"cancellation_requested": False}
        job["stop_reason"] = reason
        job["stop"].set()
        for seed in job["pending"]:
            job["rows"][seed] = {"result": dict(seed=seed, status="cancelled", error=reason,
                                                  **{"decisions": 0}, native_frames=0)}
        job["pending"].clear()
        return {"cancellation_requested": True}

    def dispatch(self, req, request_id):
        method, token = req.get("method"), req.get("job")
        if method == "submit":
            return self.submit(req, request_id)
        if method == "result":
            return self.result(token)
        if method == "cancel":
            return self.cancel(token)
        raise ExperimentError("unknown evaluation operation")

    def stop(self, reason):
        self.closed = True
        for token in self.jobs:
            self.cancel(token, reason=reason)

    def close(self):
        if not self.closed:
            self.stop("learning closed")
        failure = None
        while self.jobs:
            try:
                if not self.pump():
                    time.sleep(.001)
            except Exception as error:
                # A persistence failure in one job must not strand another
                # producer waiting for the owner's queue acknowledgement.
                failure = failure or error
        if self.pool is not None:
            self.pool.shutdown(wait=True)
            self.pool = None
        if failure is not None:
            raise failure
