"""Shared synthetic broker fixture; no JAX or Atari execution."""
import copy
import random
import json
from experiments import Experiments
import importlib.util
from pathlib import Path
import sys
import tempfile
import time
import types
import unittest
from unittest.mock import patch


HERE = Path(__file__).resolve().parent


def observation(i, x):
    return {"episode_step": i, "objects": [{"category": "Player", "x": x,
        "y": 0, "width": 1, "height": 1, "hud": False, "orientation": None, "value": None}]}
class ToyRuntime:
    def __init__(self, *args, **kwargs):
        self.total_native_frames = 0
        self.max_decisions = 100000
        self.fail_at = None

    def fork(self):
        return type(self)()

    def reset(self, seed):
        self.index, self.x, self.prev = 0, 0, 0
        self.rng = random.Random(seed)
        self._done = False
        return observation(self.index, self.x)

    def step(self, action):
        if self.fail_at == self.index:
            raise RuntimeError("private native path must not leak")
        self.index += 1
        self.prev = action
        self.x += self.prev
        self.total_native_frames += 4
        self._done = self.index >= self.max_decisions
        return dict(observation=observation(self.index, self.x), reward=self.prev,
                    terminated=False, truncated=self._done,
                    termination_reason="decision_guard" if self._done else None,
                    native_frames=4, episode_native_frames=self.index*4)

    def capture(self):
        return self.index, self.x, self.prev, self.rng.getstate(), self._done, self.max_decisions

    def activate(self, state):
        self.index, self.x, self.prev, rng, self._done, self.max_decisions = state
        self.rng = random.Random()
        self.rng.setstate(rng)
class RememberingPolicy:
    def __init__(self):
        self.reset()
    def reset(self):
        self.n = 0
        self.rng = random.Random(42)
    def act(self, obs):
        self.n += 1
        return self.rng.randrange(18)
    def explain(self):
        return {"n": self.n}


class FakePolicyProcess:
    def __init__(self, source):
        pass

    def reset(self):
        pass

    def act(self, observation):
        return 0

    def close(self):
        pass


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class BrokerFixture:
    def setUp(self):
        runtime = types.ModuleType("runtime")
        runtime.Runtime, runtime.LOCAL = ToyRuntime, Path("/unused")
        policy = types.ModuleType("policy_process")
        policy.PolicyProcess = FakePolicyProcess
        with patch.dict(sys.modules, runtime=runtime, policy_process=policy), patch.object(sys, "path", sys.path.copy()):
            self.module = load_module("diagnostic_broker", HERE / "broker.py")
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name).resolve()
        (root / "private").mkdir()
        self.broker = self.module.Broker(root / "capsule", root / "private", time.time() + 60, game="fake")
        self.addCleanup(self.broker.close)

    def evaluate(self, **options):
        self.broker.evaluations.policy_factory = self.module.PolicyProcess
        result = self.broker.evaluations.submit({"source": "class Policy: pass", "seeds": [0], "max_steps": 400,
                                                **options}, "request")
        while result["status"] in ("queued", "running"):
            self.broker.evaluations.pump()
            result = self.broker.evaluations.result(result["job"])
            time.sleep(.001)
        if result["status"] != "completed":
            raise RuntimeError("isolated evaluation failed")
        return result["episodes"]


class SessionFixture:
    def setUp(self):
        BrokerFixture.setUp(self)
        self.b, self.e = self.broker, self.broker.experiments
        self.client = load_module("public_test_environment", HERE.parent/'template/environment.py')
        self.client.exchange = self.exchange

    def exchange(self, req):
        # Real serialization boundary, not shared object references.
        req = json.loads(json.dumps(req))
        if req["op"] == "status":
            result = self.b.status()
        else:
            result = self.e.dispatch(req, "test")
        return json.loads(json.dumps({"ok": True, "result": result}))

    def env(self):
        env = self.client.Environment()
        self.addCleanup(env.close)
        return env
