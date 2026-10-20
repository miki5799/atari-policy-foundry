"""Public experiment protocol. Only the broker imports this trusted module.

No submitted Python executes here. Policies/predicates run in the learner's
capsule; only actions and bounded JSON annotations cross this interface.
"""
from __future__ import annotations
import copy
import json
import secrets
import sqlite3
import time
import zlib

from ..foundation_storage import PublicHistory


class ExperimentError(ValueError):
    """Messages are fixed public protocol errors, never native exceptions."""


def integer(value, name, low=0, high=2**31-1):
    if type(value) is not int or not low <= value <= high:
        raise ExperimentError("invalid " + name)
    return value


class Experiments(PublicHistory):
    MAX_SESSIONS = 16
    MAX_CHECKPOINTS = 256
    # The first complete Ms. Pac-Man run filled the former 256 MiB limit after
    # 178,130 rows / 712,585 charged frames. 512 MiB retains every public row
    # while covering the declared 1M-frame run at the observed worst row size.
    MAX_HISTORY_BYTES = 512 * 1024**2  # compressed public rows, per run
    MAX_ROW_BYTES = 1024**2
    PAGE_SIZE = 128  # transport pagination, not a trajectory horizon
    ACTION_CHUNK = 256  # client streams longer sequences

    def __init__(self, broker):
        self.broker = broker
        self.runtime = broker.runtime
        profile = getattr(broker, "profile", {})
        self.classic_api = profile.get("public_api") in ("classic-v4", "sessions-v3")
        self.natural_start = profile.get("startup_noops") is not None
        self.foundation_storage = getattr(broker, "storage_contract", None) is not None
        if self.foundation_storage:
            PublicHistory.__init__(self, broker.private,
                storage_contract=broker.storage_contract, error_type=ExperimentError)
            self.sessions, self.checkpoints = {}, {}
            return
        capacity = profile.get("history_capacity", "fixed-512mib")
        if capacity == "per-million-frames":
            # Exact v4.1.4 accounting capacity; this does not change row bytes,
            # pagination, frame charges, or action/session limits.
            self.MAX_HISTORY_BYTES = 512 * 1024**2 * max(1, (broker.frame_budget + 999999) // 1000000)
        elif capacity == "fixed-256mib":
            self.MAX_HISTORY_BYTES = 256 * 1024**2
        elif capacity != "fixed-512mib":
            raise ValueError("unknown history capacity profile")
        broker.private.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(broker.private / "public-history.sqlite")
        self.db.execute("CREATE TABLE IF NOT EXISTS history (branch TEXT, depth INTEGER, body BLOB, PRIMARY KEY(branch, depth)) WITHOUT ROWID")
        self.db.execute("CREATE TABLE IF NOT EXISTS branches (id TEXT PRIMARY KEY, parent TEXT, fork INTEGER, depth INTEGER)")
        self.db.execute("CREATE TABLE IF NOT EXISTS evaluations (id TEXT PRIMARY KEY, body TEXT)")
        self.db.commit()
        self.sessions, self.checkpoints, self.branches = {}, {}, {}
        self.pending_rows = 0
        self.history_bytes = 0

    def close(self, *, commit=True):
        if self.foundation_storage:
            return PublicHistory.close(self, commit=commit)
        if self.db is not None:
            self.db.commit()
            self.db.close()
            self.db = None

    def limits(self):
        return dict(sessions=len(self.sessions), max_sessions=self.MAX_SESSIONS,
                    checkpoints=len(self.checkpoints), max_checkpoints=self.MAX_CHECKPOINTS,
                    history_bytes=self.history_bytes, max_history_bytes=self.MAX_HISTORY_BYTES,
                    action_chunk=self.ACTION_CHUNK, history_page=self.PAGE_SIZE,
                    **({"storage_contract": self.broker.storage_contract} if self.foundation_storage else {}))

    def _branch(self, parent=None, depth=-1):
        if self.foundation_storage:
            return PublicHistory._branch(self, parent, depth)
        # Empty restored branches share their ancestor directly.
        while parent is not None and depth <= self.branches[parent]["fork"]:
            parent = self.branches[parent]["parent"]
        if self.history_bytes + 256 > self.MAX_HISTORY_BYTES:
            raise ExperimentError("public history storage quota exhausted")
        token = secrets.token_hex(16)
        self.branches[token] = dict(parent=parent, fork=depth, depth=depth)
        self.db.execute("INSERT INTO branches VALUES(?,?,?,?)", (token, parent, depth, depth))
        self.history_bytes += 256  # account for retained branch metadata too
        return token

    def _deadline(self):
        if getattr(self.broker, "telemetry", None) is not None:
            self.broker.require_telemetry()
        if time.time() >= self.broker.deadline:
            raise ExperimentError("learning deadline reached")

    def _session(self, token):
        if not isinstance(token, str) or token not in self.sessions:
            raise ExperimentError("unknown session")
        return self.sessions[token]

    def _checkpoint(self, token):
        if not isinstance(token, str) or token not in self.checkpoints:
            raise ExperimentError("unknown checkpoint")
        return self.checkpoints[token]

    def _append(self, branch, depth, row):
        if self.foundation_storage:
            return PublicHistory._append(self, branch, depth, row)
        raw = json.dumps(row, allow_nan=False, separators=(",", ":")).encode()
        if len(raw) > self.MAX_ROW_BYTES:
            raise ExperimentError("public history row exceeds storage limit")
        body = zlib.compress(raw)
        if self.history_bytes + len(body) > self.MAX_HISTORY_BYTES:
            raise ExperimentError("public history storage quota exhausted")
        self.db.execute("INSERT INTO history VALUES(?,?,?)", (branch, depth, body))
        self.history_bytes += len(body)
        self.branches[branch]["depth"] = depth
        self.db.execute("UPDATE branches SET depth=? WHERE id=?", (depth, branch))
        self.pending_rows += 1
        # Reads on this connection see pending rows. Commit in batches, on errors
        # and on clean shutdown, rather than fsync on every single-step request.
        if self.pending_rows >= 256:
            self.db.commit()
            self.pending_rows = 0

    def _description(self, s):
        depth = min(s["depth"], self.branches[s["branch"]]["depth"]) if self.foundation_storage else s["depth"]
        return dict(observation=copy.deepcopy(s["observation"]), terminated=s["terminated"],
                    truncated=s["truncated"], history=s["branch"] + ":" + str(depth),
                    **{"decisions" if self.classic_api else "steps": s["depth"]},
                    **({"start_noops":s.get("start_noops",0),"startup_native_frames":s.get("startup_native_frames",0)} if self.natural_start else {}))

    def _save(self, s):
        s["state"] = self.runtime.capture()

    def open(self):
        self._deadline()
        if len(self.sessions) >= self.MAX_SESSIONS:
            raise ExperimentError("session quota exhausted; close a session")
        token = secrets.token_hex(16)
        self.sessions[token] = None
        return {"session": token}

    def reset(self, token, seed, max_steps=None, *, allow_protected=False, request_id="reset"):
        self._deadline()
        self._session(token)
        if self.broker.protected_folds:
            folds = self.broker.development_folds
            allowed = set(folds.exploration)
            if allow_protected:
                allowed.update(seed for groups in folds.protected.values() for group in groups for seed in group)
            integer(seed, "development seed", 0, max(allowed))
            if seed not in allowed:
                raise ExperimentError("seed is outside the authorized development fold")
        else:
            self.broker.select_seeds([seed])
        limit = integer(max_steps if max_steps is not None else self.broker.frame_budget // 4,
                        "decision guard", 1)
        # Reserve room before reset; no silent history eviction.
        if self.foundation_storage:
            self.require_reset_capacity()
        elif self.history_bytes + self.MAX_ROW_BYTES > self.MAX_HISTORY_BYTES:
            raise ExperimentError("public history storage quota exhausted")
        self.runtime.max_decisions = limit
        obs = self.broker.reset_runtime(self.runtime, seed, request_id)
        branch = self._branch()
        startup = ({'start_noops':self.runtime.last_start_noops,
                    'startup_native_frames':self.runtime.last_start_native_frames} if self.natural_start else {})
        self._append(branch, 0, {"initial_observation": obs, **startup})
        s = dict(observation=obs, depth=0, branch=branch,
                 terminated=self.runtime.startup_terminated if self.natural_start else False,
                 truncated=False, **startup)
        self._save(s)
        self.sessions[token] = s
        return self._description(s)

    def describe(self, token):
        s = self._session(token)
        if s is None:
            raise ExperimentError("reset or restore before observing")
        return self._description(s)

    def steps(self, token, actions, annotations, request_id, *, worker=None):
        self._deadline()
        s = self._session(token)
        if s is None or s["terminated"] or s["truncated"]:
            raise ExperimentError("reset or restore a nonterminal session before step")
        if not isinstance(actions, list) or not 1 <= len(actions) <= self.ACTION_CHUNK:
            raise ExperimentError("invalid transport action chunk")
        for action in actions:
            integer(action, "action", 0, 17)
        if annotations is None:
            annotations = [None] * len(actions)
        if not isinstance(annotations, list) or len(annotations) != len(actions):
            raise ExperimentError("one annotation per action required")
        try:
            encoded = json.dumps(annotations, allow_nan=False).encode()
        except (ValueError, TypeError):
            raise ExperimentError("annotations must be finite JSON") from None
        if len(encoded) > 32768:
            raise ExperimentError("annotations exceed transport limit")
        if self.foundation_storage:
            self.require_step_capacity(actions)
        elif self.history_bytes + self.MAX_ROW_BYTES > self.MAX_HISTORY_BYTES:
            raise ExperimentError("history quota nearly full; use a smaller chunk")
        self.runtime.activate(s["state"])
        reserved = self.broker.reserve(len(actions), request_id)
        before = self.runtime.total_native_frames
        rows = []
        try:
            for action, annotation in zip(actions, annotations):
                self._deadline()
                if self.history_bytes + self.MAX_ROW_BYTES > self.MAX_HISTORY_BYTES:
                    raise ExperimentError("public history storage quota exhausted")
                obs = s["observation"]
                if worker is not None:
                    action = integer(worker.act(copy.deepcopy(obs)), "policy action", 0, 17)
                tr = self.runtime.step(action)
                row = dict(observation=obs, action=action, next_observation=tr["observation"],
                           **{k: v for k, v in tr.items() if k != "observation"})
                if annotation is not None:
                    row["annotation"] = annotation
                s.update(observation=tr["observation"], terminated=tr["terminated"],
                         truncated=tr["truncated"], depth=s["depth"]+1)
                self._append(s["branch"], s["depth"], row)
                self._save(s)
                rows.append(row)
                if tr["terminated"] or tr["truncated"]:
                    break
        except BaseException:
            # A failed execution keeps its full reservation, but executed work
            # is still reported and the session cannot continue inconsistently.
            self.broker.settle(reserved, self.runtime.total_native_frames - before, failed=True)
            s["truncated"] = True
            self._save(s)
            if not self.foundation_storage:
                self.db.commit()
            raise
        self.broker.reconcile(reserved, before)
        return dict(rows=rows, **self._description(s), budget=self.broker.status())

    def clone(self, token, label=""):
        self._deadline()
        s = self._session(token)
        if s is None:
            raise ExperimentError("reset before clone")
        if not isinstance(label, str) or len(label) > 200:
            raise ExperimentError("checkpoint label must be at most 200 characters")
        if len(self.checkpoints) >= self.MAX_CHECKPOINTS:
            raise ExperimentError("checkpoint quota exhausted; release a checkpoint")
        handle = secrets.token_hex(16)
        # Native JAX arrays are immutable; this copies metadata, not the tree.
        saved = dict(s)
        saved["observation"] = copy.deepcopy(s["observation"])
        self.checkpoints[handle] = (saved, label)
        return dict(checkpoint=handle, label=label, **self._description(saved))

    def restore(self, token, handle, sticky_seed=None):
        self._deadline()
        self._session(token)
        old, _ = self._checkpoint(handle)
        s = dict(old)
        s["observation"] = copy.deepcopy(old["observation"])
        if sticky_seed is not None:
            if not self.classic_api:
                raise ExperimentError("restore accepts only a session and checkpoint")
            integer(sticky_seed, "continuation seed", 0, 2**32-1)
        s["branch"] = self._branch(old["branch"], old["depth"])
        self.runtime.activate(s["state"])
        if sticky_seed is not None:
            self.runtime.reseed_sticky(sticky_seed)
        self._save(s)
        self.sessions[token] = s
        return dict(**self._description(s), continuation="exact" if sticky_seed is None else "resampled_sticky")

    def history(self, view, start=0, count=128, fields=None):
        if self.foundation_storage:
            return PublicHistory.history(self, view, start, count, fields)
        try:
            branch, depth = view.split(":")
            depth = int(depth)
            if not 0 <= depth <= self.branches[branch]["depth"]:
                raise ValueError()
        except (AttributeError, ValueError, KeyError):
            raise ExperimentError("unknown public history") from None
        integer(start, "history start")
        integer(count, "history page", 1, self.PAGE_SIZE)
        if fields is not None and (not isinstance(fields, list) or any(not isinstance(f, str) for f in fields)):
            raise ExperimentError("history fields must be names")
        end = min(depth + 1, start + count)
        rows = []
        # Indexed range queries, visiting only branch ancestors that intersect
        # this page. No scan from the episode tail and no copied prefixes.
        upper = end
        while branch is not None and upper > start:
            segment = self.branches[branch]
            lower = max(start, segment["fork"] + 1)
            for index, body in self.db.execute(
                    "SELECT depth,body FROM history WHERE branch=? AND depth>=? AND depth<? ORDER BY depth",
                    (branch, lower, upper)):
                row = json.loads(zlib.decompress(body))
                if fields is not None:
                    row = {k: v for k, v in row.items() if k in fields}
                rows.append({"index": index, **row})
            upper = min(upper, segment["fork"] + 1)
            branch = segment["parent"]
        rows.sort(key=lambda row: row["index"])
        return dict(rows=rows, next_start=end if end <= depth else None, total=depth+1)

    def dispatch(self, req, request_id):
        method = req.get("method")
        token = req.get("session")
        if method == "open": return self.open()
        if method == "limits": return self.limits()
        if method == "reset": return self.reset(token, req.get("seed"), req.get("max_decisions" if self.broker.a2_api or self.classic_api else "max_steps"), request_id=request_id)
        if method == "observe": return self.describe(token)
        if method == "steps": return self.steps(token, req.get("actions"), req.get("annotations"), request_id)
        if method == "clone": return self.clone(token, req.get("label", ""))
        if method == "restore":
            if self.classic_api:
                return self.restore(token, req.get("checkpoint"), req.get("sticky_seed"))
            if set(req) - {"op", "method", "session", "checkpoint"}:
                raise ExperimentError("restore accepts only a session and checkpoint")
            return self.restore(token, req.get("checkpoint"))
        if method == "history": return self.history(req.get("history"), req.get("start", 0), req.get("count", 128), req.get("fields"))
        if method == "release":
            self._checkpoint(req.get("checkpoint"))
            del self.checkpoints[req["checkpoint"]]
            return {"released": True}
        if method == "close":
            self._session(token)
            del self.sessions[token]
            return {"closed": True}
        raise ExperimentError("unknown experiment operation")
