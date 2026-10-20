"""Changed package/client boundary only; synthetic public RPC, no game/model/run."""
from pathlib import Path
import tempfile
import time
import unittest

from jaxatari_harness.broker import Broker
from jaxatari_harness.public_tools import Environment, MailboxClient
from jaxatari_harness.public_tools import discovery, hypotheses, instruments, repair
from jaxatari_harness.public_tools.environment import ExperimentError, limits, status, submit_evaluation
from jaxatari_harness.recipes import resolve


class PublicRuntime:
    def __init__(self):
        self.total_native_frames = 0
        self.max_decisions = 100

    def reset(self, seed):
        self.index = 0
        return {"episode_step": 0, "objects": []}

    def capture(self):
        return self.index, self.max_decisions

    def activate(self, state):
        self.index, self.max_decisions = state

    def step(self, action):
        self.index += 1
        self.total_native_frames += 4
        truncated = self.index >= self.max_decisions
        return dict(observation={"episode_step": self.index, "objects": []}, reward=action,
                    terminated=False, truncated=truncated,
                    termination_reason="decision_guard" if truncated else None,
                    native_frames=4, episode_native_frames=self.index * 4)

    def fork(self):
        return PublicRuntime()


class Policy:
    def __init__(self, action):
        self.action = action

    def act(self, observation):
        return self.action


class DiscoveryHypothesesPort(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        recipe = resolve("v412-frostbite-source-v1", model="fixture", reasoning_effort="xhigh")
        self.broker = Broker(recipe, self.root / "capsule", self.root / "private",
                             time.time() + 60, runtime=PublicRuntime())
        self.addCleanup(self.broker.close)
        self.client = MailboxClient(self.broker.capsule, transport=self.exchange)
        self.env = Environment(self.client)
        self.addCleanup(self.env.close)
        self.env.reset(0)

    def exchange(self, payload):
        try:
            return {"ok": True, "result": self.broker.public_dispatch(payload, "public-port")}
        except Exception as error:
            return {"ok": False, "error": str(error)}

    def test_discovery_coverage_and_replay_use_packaged_client(self):
        coverage = {"version": "public-step-v1", "states": {}}
        result = discovery.explore(self.env, {"idle": lambda: Policy(0), "move": lambda: Policy(1)},
            seed=0, versions={"idle": "v1", "move": "v1"},
            describe=lambda obs: str(obs["episode_step"]), representation_version="public-step-v1",
            coverage=coverage, max_steps=4)
        self.assertIsInstance(result, instruments.Report)
        self.assertEqual(result["summary"]["steps"], 4)
        self.assertEqual(set(coverage["states"]), {"0", "1", "2"})
        arrival = result["candidates"][-1]
        case = repair.record_case(self.env, name="arrival", seed=0, test="return", test_version="v1",
                                  versions={"move": "v1"}, history=arrival["history"])
        checkpoint = repair.replay_case(self.env, case)
        self.assertEqual(self.env.observation["episode_step"], 2)
        checkpoint.release()
        self.assertEqual(limits(self.client)["checkpoints"], 0)
        candidates = [dict(name=name, group=group, estimated_steps=2, relevance=1,
            repairability=1, novelty=novelty, hypotheses={"one": "yes", "two": "no"})
            for name, group, novelty in (("a", "same", .1), ("b", "same", 0), ("c", "other", 0))]
        selected = discovery.select_cases(candidates, max_cases=3, max_estimated_steps=4)
        self.assertEqual([r["candidate"]["name"] for r in selected["selected"]], ["a", "c"])
        self.assertFalse(hasattr(hypotheses, "select_cases"))

    def test_hypotheses_capture_forecasts_and_release_cases_through_client(self):
        (self.broker.capsule / "policy.py").write_text("class Policy:\n def act(self, obs): return 0\n")
        checkpoint = self.env.clone()
        calls = []
        def forecast(context, alternative, horizon):
            calls.append(self.broker.completed_frames)
            return horizon if alternative == "idle" else 0
        kwargs = dict(models={"wrong": forecast}, alternatives={"idle": Policy(0), "move": Policy(1)},
            context={"step": 0}, sources="policy.py", measure=lambda initial, rows: sum(r["reward"] for r in rows),
            metric="return-v1", max_steps=2, tolerance=0,
            memory_provenance={"idle": "stateless", "move": "stateless"},
            choose={"wrong": lambda context, predictions: "idle"})
        report = hypotheses.test_hypotheses(self.env, checkpoint, **kwargs)
        checkpoint.release()
        self.assertEqual(calls, [0, 0])
        self.assertEqual(report["summary"], dict(violations=2, wrong_rankings=1, unknown=0, regret={"wrong": 2}))
        self.assertIn("policy.py", report["source_manifest"]["files"])
        self.env.reset(0)
        recipe = repair.record_case(self.env, name="prefix", seed=0, test="return", test_version="v1",
                                    versions={"model": "v1"})
        case = {"recipe": recipe, "experiment": report}
        failed = next(hypotheses.run_hypothesis_cases(self.env, [case],
            lambda env, cp, case: dict(kwargs, metric="changed")))
        self.assertEqual(failed["summary"]["outcome"], "unknown")
        self.assertEqual(limits(self.client)["checkpoints"], 0)
        with self.assertRaisesRegex(ValueError, "capsule"):
            hypotheses.test_hypotheses(self.env, "unused", **dict(kwargs, sources="../private/policy.py"))

    def test_transport_handles_keep_their_client_and_source_boundary(self):
        self.assertIn("charged_native_frames", status(self.client))
        with self.assertRaisesRegex(ExperimentError, "pool"):
            self.env.reset(999)
        envelopes = []
        def exchange(payload):
            envelopes.append(payload)
            result = {"job": "job-id", "policy_sha256": "frozen"} if payload.get("method") == "submit" else {"status": "completed"}
            return {"ok": True, "result": result}
        other = MailboxClient(self.broker.capsule, transport=exchange)
        (self.broker.capsule / "policy.py").write_text("class Policy:\n def act(self, obs): return 0\n")
        job = submit_evaluation(client=other, seeds=[0])
        self.assertEqual(job.wait()["status"], "completed")
        job.cancel()
        self.assertEqual([p["method"] for p in envelopes], ["submit", "result", "cancel"])
        self.assertTrue(all(p["op"] == "evaluation" for p in envelopes))
        with self.assertRaisesRegex(ValueError, "capsule"):
            other.local_path("../private")


if __name__ == "__main__":
    unittest.main()
