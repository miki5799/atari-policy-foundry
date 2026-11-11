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

from ..scoring import score_panel
from .experiments import ExperimentError, integer


class EvaluationInterrupted(ExperimentError):
    pass


class Evaluations:
    WORKERS = 2
    MAX_ACTIVE_JOBS = 4
    CHUNK = 64

    def __init__(self, broker, policy_factory):
        self.broker, self.policy_factory = broker, policy_factory
        self.panel_api = broker.development_folds.reusable_kind == "exploration"
        # Only the client spelling differs while legacy clients are migrated.
        self.limit_key = "max_decisions" if self.panel_api or broker.profile.get("public_api") == "sessions-v3" else "max_steps"
        self.count_key = "decisions" if self.limit_key == "max_decisions" else "steps"
        self.pool = None  # no threads/resources until the first submission
        self.messages = queue.Queue(maxsize=self.WORKERS)
        self.jobs = {}
        self.closed = False

    def submit(self, req, request_id, *, synchronous=False):
        if self.closed or self.broker.finish_request is not None or time.time() >= self.broker.deadline:
            raise ExperimentError("learning deadline reached")
        source = req.get("source")
        if not isinstance(source, str) or not source.strip() or len(source.encode()) > 200_000:
            raise ExperimentError("empty policy source or source exceeds 200 KB; zero frames reserved")
        if self.panel_api or synchronous:
            kind, requested_seeds = req.get("fold", "exploration"), req.get("seeds")
            if synchronous and not self.broker.protected_folds:
                reusable = self.broker.development_folds.reusable_kind
                if kind not in ("exploration", reusable):
                    raise ExperimentError("unavailable development fold")
                kind, requested_seeds = reusable, req.get("seeds", [0])
            self.broker.development_selection(kind, requested_seeds)
        else:
            seeds = list(self.broker.select_seeds(req.get("seeds")))
        limit = integer(req.get(self.limit_key, 3000), "decision limit", 1, self.broker.frame_budget // 4)
        workers = integer(req.get("workers", 1 if synchronous else self.WORKERS), "evaluation workers", 1, self.WORKERS)
        if sum(not self._finished(j) for j in self.jobs.values()) >= self.MAX_ACTIVE_JOBS:
            raise ExperimentError("active evaluation quota reached")
        # Preflight once, in an isolated worker, before claiming protected starts.
        validator = None
        try:
            validator = self.policy_factory(source)
            validator.reset()
        except Exception:
            raise ExperimentError("isolated policy initialization/reset failed; zero frames reserved; protected fold not consumed") from None
        finally:
            if validator is not None:
                validator.close()
        metadata = {self.limit_key: limit}
        if self.panel_api or synchronous:
            claim_options = {"request_id": request_id} if getattr(self.broker, "budget_ledger", None) is not None else {}
            selection = self.broker.development_selection(kind, requested_seeds, claim=True, **claim_options)
            seeds = list(selection.seeds)
            if self.broker.protected_folds or (self.panel_api and not synchronous):
                metadata["fold"] = selection.name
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
        if getattr(self.broker, "durable", None) is not None and self.broker.durable.failed:
            raise ExperimentError("durable state failed; no further execution allowed")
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
        result = dict(seed=seed, status="failed", **{"return": 0.0, self.count_key: 0}, native_frames=0)
        try:
            self._check(job)
            # Before reset/steps, validate in the actual final policy sandbox.
            worker = self.policy_factory(job["source"])
            worker.reset()
            self._check(job)
            rt = self.broker.runtime.fork()
            rt.max_decisions = job[self.limit_key]
            obs = self.broker.reset_runtime(rt, seed, job['request'])
            startup = ({'start_noops':rt.last_start_noops, 'startup_native_frames':rt.last_start_native_frames}
                       if self.broker.profile.get('startup_noops') is not None else {})
            if startup:
                result.update(**startup, native_frames=rt.total_native_frames)
                if rt.startup_terminated:
                    result.update(status='completed', outcome='game_over')
            self._deliver(job, seed, {"initial_observation": obs, **startup})
            while result[self.count_key] < job[self.limit_key]:
                if result["status"] == "completed": break
                self._check(job)
                count = min(self.CHUNK, job[self.limit_key]-result[self.count_key])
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
                        result[self.count_key] += 1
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
            if rt is not None:
                result["native_frames"] = rt.total_native_frames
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
                if getattr(self.broker, "durable", None) is not None and self.broker.durable.failed:
                    raise ExperimentError("durable state failed; completed prefix retained")
                payload = message["payload"]
                if "initial_observation" in payload:
                    branch = api._branch()
                    api._append(branch, 0, payload)
                    job["rows"][seed] = dict(branch=branch, depth=0,
                        prefix=dict(seed=seed, status="running", **{"return": 0.0, self.count_key: 0},
                                    native_frames=payload.get("startup_native_frames", 0),
                                    startup_native_frames=payload.get("startup_native_frames", 0)))
                else:
                    state = job["rows"][seed]
                    for row in payload["rows"]:
                        api._append(state["branch"], state["depth"]+1, row)
                        state["depth"] += 1
                        prefix = state["prefix"]
                        prefix["return"] += row["reward"]
                        prefix[self.count_key] += 1
                        prefix["native_frames"] += row["native_frames"]
            except Exception:
                message["error"] = "public history storage failed; completed prefix retained"
                self.cancel(job["id"], reason="public history storage failed")
                if not getattr(self.broker, "durable", None):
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
                    if self.broker.durable is None:
                        self.broker.experiments.db.commit()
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
            return {**json.loads(row[0]), "budget": self.broker.status()}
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
                            frames=job[self.limit_key] * 4)
        return dict(job=token, status=status, policy_sha256=job["policy_sha256"],
                    seeds=job["seeds"], workers=job["workers"],
                    **{key: job[key] for key in (self.limit_key, "fold") if key in job},
                    episodes=panel["episodes"], scoring=panel["scoring"],
                    seconds=job.get("seconds", time.monotonic()-job["submitted"]),
                    budget=self.broker.status())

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
                                                  **{self.count_key: 0}, native_frames=0)}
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
