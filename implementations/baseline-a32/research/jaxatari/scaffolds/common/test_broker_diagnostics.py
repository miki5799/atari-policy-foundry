"""Synthetic broker/client tests: no JAX import or simulator execution."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import time
import types
import unittest
from unittest.mock import patch


HERE = Path(__file__).resolve().parent


class FakeRuntime:
    rewards = set()
    deaths = set()
    terminal_at = None

    def __init__(self, game, *, training, max_decisions):
        self.max_decisions = max_decisions
        self.total_native_frames = 0

    def observation(self):
        return {"episode_step": self.index, "objects": [
            {"category": "Lives", "value": 20 - sum(i <= self.index for i in self.deaths)}]}

    def reset(self, seed):
        self.seed, self.index = seed, 0
        return self.observation()

    def step(self, action):
        self.index += 1
        self.total_native_frames += 4
        terminal = self.index == self.terminal_at
        truncated = self.index >= self.max_decisions and not terminal
        return {"observation": self.observation(), "reward": int(self.index in self.rewards),
                "terminated": terminal, "truncated": truncated,
                "termination_reason": "game_over" if terminal else "decision_guard" if truncated else None}

    def capture(self):
        return self.seed, self.index, self.max_decisions

    def activate(self, saved):
        self.seed, self.index, self.max_decisions = saved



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
    spec.loader.exec_module(module)
    return module


class DiagnosticsTests(unittest.TestCase):
    def setUp(self):
        runtime = types.ModuleType("runtime")
        runtime.Runtime, runtime.LOCAL = FakeRuntime, Path("/unused")
        policy = types.ModuleType("policy_process")
        policy.PolicyProcess = FakePolicyProcess
        with patch.dict(sys.modules, runtime=runtime, policy_process=policy), patch.object(sys, "path", sys.path.copy()):
            self.module = load_module("diagnostic_broker", HERE / "broker.py")
        FakeRuntime.rewards, FakeRuntime.deaths, FakeRuntime.terminal_at = set(), set(), None
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name).resolve()
        (root / "private").mkdir()
        self.broker = self.module.Broker(root / "capsule", root / "private", time.time() + 60, game="fake")
        self.addCleanup(self.broker.experiments.close)

    def evaluate(self, **options):
        return self.broker.evaluate({"source": "class Policy: pass", "max_decisions": 400,
                                     **options}, "request")["episodes"]

    def assert_references_live(self, episodes):
        for ep in episodes:
            page = self.broker.experiments.history(ep["history"], start=ep["decisions"], count=1)
            self.assertEqual(page["rows"][0]["next_observation"]["episode_step"], ep["decisions"])

    def test_isolated_evaluation_keeps_all_history_without_auto_checkpoints(self):
        FakeRuntime.rewards = set(range(1, 400))
        ep = self.evaluate()[0]
        self.assertEqual(ep["return"], 399)
        self.assertEqual(self.broker.experiments.history(ep["history"], 350, 51)["total"], 401)
        self.assertFalse(self.broker.experiments.checkpoints)
        self.assertFalse(self.broker.experiments.sessions)
        self.assertEqual(self.broker.charged_frames, 1600)
        self.assert_references_live([ep])

    def test_public_checkpoints_survive_cli_and_probe_uses_the_same_engine(self):
        api = self.broker.experiments
        sid = api.open()["session"]
        api.reset(sid, 0)
        api.steps(sid, [1, 2, 3], None, "public")
        cp = api.clone(sid)
        episodes = self.evaluate(seeds=[0, 1], max_decisions=20)
        probe = self.broker.probe({"checkpoint": cp["checkpoint"], "actions": [[0]*4, [0]*4]}, "probe")
        self.assertEqual(probe["branches"][0], probe["branches"][1])
        self.assertEqual(len(api.checkpoints), 1)
        self.assertEqual(len(api.sessions), 1)
        api.restore(sid, cp["checkpoint"])
        self.assertEqual(api.describe(sid)["decisions"], 3)
        self.assertEqual(self.broker.charged_frames, (3+40+8)*4)
        self.assert_references_live(episodes)

    def test_terminal_reconciles_chunk_and_later_failures_count_completed_prefix(self):
        FakeRuntime.terminal_at = 3
        self.evaluate(max_decisions=100)
        self.assertEqual(self.broker.charged_frames, 12)
        FakeRuntime.terminal_at = None
        class Failing(FakePolicyProcess):
            def act(self, obs):
                if obs["episode_step"] == 2: raise RuntimeError("bad action")
                return 0
        with patch.object(self.module, "PolicyProcess", Failing), self.assertRaises(RuntimeError):
            self.evaluate(max_decisions=5)
        self.assertEqual(self.broker.charged_frames, 32)
        self.assertEqual(self.broker.completed_frames, 20)
        self.assertFalse(self.broker.experiments.sessions)

    def test_removed_diagnostics_fail_before_reservation(self):
        for option in ("checkpoint_stride", "event_retention", "trace_stride"):
            with self.subTest(option=option), self.assertRaises(ValueError):
                self.evaluate(**{option: 1})
        self.assertEqual(self.broker.charged_frames, 0)

    def test_no_per_step_logs_or_successful_request_completion_log(self):
        api = self.broker.experiments
        sid = api.open()["session"];api.reset(sid, 0)
        for _ in range(20): api.steps(sid, [1], None, "public")
        self.assertFalse(self.broker.events.exists())
        self.evaluate(max_decisions=2)
        self.assertEqual(len(self.broker.events.read_text().splitlines()), 2)

    def test_synchronous_protected_fold_is_claimed_without_opening_public_reset(self):
        self.broker.evaluate({"source":"class Policy: pass","fold":"validation-a",
                              "seeds":None,"max_decisions":2},"validation-a")
        result=self.broker.evaluate({"source":"class Policy: pass","fold":"validation-b",
                                     "seeds":None,"max_decisions":2},"validation-b")
        self.assertEqual(result["fold"],"validation-b-1")
        self.assertEqual([episode["seed"] for episode in result["episodes"]],[16,17,18,19])
        sid=self.broker.experiments.open()["session"]
        with self.assertRaises(ValueError):self.broker.experiments.reset(sid,16)


if __name__ == "__main__":
    unittest.main()
