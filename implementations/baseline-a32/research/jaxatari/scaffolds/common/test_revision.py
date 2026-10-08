"""Focused next-run checks. RUN_SEATBELT_TESTS=1 enables real isolated workers.

All environment objects below are fake: these tests execute zero native frames.
"""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import time
import sys
import types
import unittest
from unittest.mock import Mock, patch

import test_broker_diagnostics as diagnostics
from test_broker_diagnostics import FakePolicyProcess, HERE, load_module
from folds import DEFAULT_DEVELOPMENT_FOLDS


class ClientTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.client = load_module("revision_client", HERE.parent / "template/lab.py")
        self.client.CAPSULE = Path(self.temp.name).resolve()
        (self.client.CAPSULE / "policy.py").write_text("class Policy: pass")
        self.response = {"ok": True, "result": {"budget": {"charged_native_frames": 20}, "episodes": [
            {"seed": 0, "return": 2, "decisions": 5, "outcome": "game_over",
             "trace": [{"observation": {"objects": ["large public trace" * 100]}}] * 256,
             "death_counterexamples": [], "event_counterexamples": [],
             "recent_checkpoints": [{"decision": 0, "id": "opaque"}]}]}}

    def run_client(self, *arguments, response=None):
        output = io.StringIO()
        with patch("sys.argv", ["lab.py", "evaluate", "--seeds", "0", *arguments]), \
             patch.object(self.client, "exchange", return_value=self.response if response is None else response), \
             contextlib.redirect_stdout(output):
            self.client.main()
        return output.getvalue()

    def test_default_stdout_is_bounded_and_named_artifact_is_complete(self):
        printed = self.run_client("--output", "trial.json")
        self.assertLess(len(printed), 4096)
        self.assertNotIn("trace", json.loads(printed)["episodes"][0])
        stored = (self.client.CAPSULE / "trial.json").read_text()
        self.assertEqual(json.loads(stored), self.response)
        self.assertEqual(len(stored.splitlines()), 1)
        self.assertGreater(len(stored), 100000)

    def test_verbose_prints_complete_response(self):
        self.assertEqual(json.loads(self.run_client("--verbose")), self.response)

    def test_unnamed_default_and_errors_are_concise(self):
        self.assertLess(len(self.run_client()), 4096)
        with self.assertRaises(SystemExit) as error:
            self.run_client(response={"ok": False, "error": "PolicyError: request failed"})
        self.assertEqual(error.exception.code, 1)
        self.assertEqual(self.client.summarize({"ok":False,"error":"x"*5000})["error"], "x"*512)

    def test_status_summary_is_bounded(self):
        folds={"validation-a":{"folds_remaining":2}}
        status = self.client.summarize({"ok":True,"result":{"seconds_remaining":12,
            "native_frame_budget":100,"development_folds":folds}})
        self.assertEqual(status["budget"]["seconds_remaining"],12)
        self.assertEqual(status["budget"]["development_folds"],folds)

    def test_protected_fold_cli_omits_explicit_seeds(self):
        args=self.client.build_parser().parse_args(["evaluate","--fold","validation-a"])
        request=self.client.request_from_args(args)
        self.assertEqual(request["fold"],"validation-a")
        self.assertIsNone(request["seeds"])
        args=self.client.build_parser().parse_args([
            "evaluate","--fold","validation-b","--seeds","0"])
        with self.assertRaisesRegex(ValueError,"omit --seeds"):
            self.client.request_from_args(args)


class BrokerValidationTests(unittest.TestCase):
    setUp = diagnostics.DiagnosticsTests.setUp
    evaluate = diagnostics.DiagnosticsTests.evaluate
    assert_references_live = diagnostics.DiagnosticsTests.assert_references_live

    def test_validation_failure_preserves_budget_and_prior_handles(self):
        episodes = self.evaluate(max_decisions=4)
        api = self.broker.experiments
        sid = api.open()["session"];api.reset(sid, 0);api.clone(sid)
        handles = set(api.checkpoints)
        before = self.broker.status()
        class InvalidPolicy(FakePolicyProcess):
            def reset(self):
                raise RuntimeError("invalid reset")
        with patch.object(self.module, "PolicyProcess", InvalidPolicy), self.assertRaises(self.module.PolicyValidationError):
            self.evaluate()
        self.assertEqual(self.broker.charged_frames, before["charged_native_frames"])
        self.assertEqual(self.broker.completed_frames, before["completed_native_frames"])
        self.assertEqual(set(self.broker.experiments.checkpoints), handles)
        self.assert_references_live(episodes)

    def test_validator_is_disposable_and_each_seed_uses_fresh_worker(self):
        workers = []
        class Worker(FakePolicyProcess):
            def __init__(self, source):
                self.calls, self.closed = 0, False
                workers.append(self)
            def reset(self): self.ready = True
            def act(self, observation):
                assert self.ready and observation["episode_step"] == self.calls
                self.calls += 1
                return 0
            def close(self): self.closed = True
        with patch.object(self.module, "PolicyProcess", Worker):
            self.evaluate(seeds=[0,1],max_decisions=3)
        self.assertEqual([worker.calls for worker in workers], [0,3,3])
        self.assertTrue(all(worker.closed for worker in workers))
        self.assertEqual(self.broker.charged_frames, 24)


class SupervisorPreflightTests(unittest.TestCase):
    def test_early_stop_certificate_is_structured_and_only_conditionally_required(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"STOP.json"
            certificate={"decision":"stop","reason":"The remaining synthetic experiments cannot distinguish any decision-relevant hypothesis at acceptable cost.",
                         "unresolved_high_value_uncertainties":["unknown transition"],
                         "candidate_experiments":[{"experiment":"branch once","estimated_native_frames":40,
                             "expected_information":"tests the transition","reason_not_run":"fixture has no simulator"}]}
            path.write_text(json.dumps(certificate))
            runtime = types.ModuleType("runtime");runtime.LOCAL=runtime.ROOT=Path(directory)
            broker = types.ModuleType("broker");broker.Broker=Mock();broker.final_episode=Mock();broker.write_json=Mock()
            public_python = types.ModuleType("learner_runtime")
            with patch.dict(sys.modules,runtime=runtime,broker=broker,learner_runtime=public_python):
                supervisor=load_module("stop_supervisor",HERE/"supervisor.py")
            self.assertEqual(supervisor.validate_stop_certificate(path),certificate)
            self.assertTrue(supervisor.stop_certificate_required({"native_frame_budget":1000000,
                "charged_native_frames":500000,"seconds_remaining":1000},0))
            self.assertFalse(supervisor.stop_certificate_required({"native_frame_budget":1000000,
                "charged_native_frames":950000,"seconds_remaining":1000},0))
            certificate["decision"]="continue";path.write_text(json.dumps(certificate))
            with self.assertRaisesRegex(RuntimeError,"justify"):
                supervisor.validate_stop_certificate(path)

    def test_continuation_inputs_are_declared_verified_and_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            capsule, private = root / "capsule", root / "private"
            capsule.mkdir();private.mkdir()
            policy = b"class Policy:\n def act(self, observation): return 0\n"
            handoff = b"portable public development evidence\n"
            for name in ("policy.py", "baseline_policy.py"):
                (capsule / name).write_bytes(policy)
            (capsule / "HANDOFF.md").write_bytes(handoff)
            config = {"run_kind":"cumulative-continuation", "learning_seconds":7200,
                      "native_frame_budget":1000000, "continuation":{
                          "parent_run_id":"parent-run",
                          "parent_policy_sha256":hashlib.sha256(policy).hexdigest(),
                          "inherited_policy_file":"policy.py",
                          "baseline_policy_file":"baseline_policy.py",
                          "handoff_file":"HANDOFF.md",
                          "handoff_sha256":hashlib.sha256(handoff).hexdigest(),
                          "parent_final_evaluation_excluded":True,
                          "opaque_parent_history_imported":False}}
            runtime = types.ModuleType("runtime");runtime.LOCAL=runtime.ROOT=root
            broker = types.ModuleType("broker");broker.Broker=Mock();broker.final_episode=Mock();broker.write_json=Mock()
            public_python = types.ModuleType("learner_runtime")
            with patch.dict(sys.modules, runtime=runtime, broker=broker, learner_runtime=public_python):
                supervisor = load_module("continuation_supervisor", HERE / "supervisor.py")
            result = supervisor.continuation_metadata(config, capsule, private)
            self.assertEqual(result["new_native_frame_budget"],1000000)
            self.assertEqual((private / "inherited-policy.py").read_bytes(),policy)
            config["continuation"]["parent_final_evaluation_excluded"] = False
            with self.assertRaisesRegex(ValueError,"must be excluded"):
                supervisor.continuation_metadata(config,capsule,private)

    def test_unusable_python_fails_before_clock_broker_or_learner_start(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            capsule, private = root / "capsule", root / "private"
            capsule.mkdir()
            config = {"status":"reserved-ready","run_id":"synthetic-preflight","game":"frostbite",
                      "model":"test-model","reasoning_effort":"high","learning_seconds":7200,
                      "native_frame_budget":1000000,"development_folds":DEFAULT_DEVELOPMENT_FOLDS,
                      "evaluation_seeds":list(range(100,120)),
                      "evaluation_max_decisions":200000,"evaluation_episode_timeout_seconds":7200,
                      "upstream_commit":"synthetic","capsule_dir":str(capsule),"private_dir":str(private),
                      "learner_python":str(root / "venv/bin/python"),"codex_executable":"unused",
                      "reservation_path":str(root / "reservation.json")}
            for name in ("config.json","reservation.json"):
                (root / name).write_text(json.dumps(config))
            (root / "capsule-manifest.json").write_text("{}")
            runtime = types.ModuleType("runtime")
            runtime.LOCAL = runtime.ROOT = root
            broker = types.ModuleType("broker")
            broker.Broker = Mock()
            broker.final_episode = Mock()
            def write(path,value):
                Path(path).write_text(json.dumps(value))
            broker.write_json = write
            public_python = types.ModuleType("learner_runtime")
            public_python.prepare = Mock(side_effect=RuntimeError("selected interpreter unusable"))
            with patch.dict(sys.modules, runtime=runtime, broker=broker, learner_runtime=public_python):
                supervisor = load_module("revision_supervisor", HERE / "supervisor.py")
            with patch("sys.argv", ["supervisor.py","--config",str(root / "config.json")]), \
                 patch.object(supervisor,"runtime_identity",return_value={"upstream_commit":"synthetic"}), \
                 patch.object(supervisor.subprocess,"Popen") as launch:
                with self.assertRaisesRegex(RuntimeError,"unusable"):
                    supervisor.main()
                launch.assert_not_called()
            broker.Broker.assert_not_called()
            self.assertEqual(public_python.prepare.call_args.args[3][2],
                             root / "upstream/src/jaxatari/games/jax_frostbite.py")
            status = json.loads((private / "status.json").read_text())
            self.assertEqual(status["state"],"preflight_failed")
            self.assertEqual(status["charged_native_frames"],0)
            self.assertNotIn("started_at",status)


@unittest.skipUnless(os.environ.get("RUN_SEATBELT_TESTS") == "1", "requires macOS execution outside an enclosing sandbox")
class IsolatedValidationTests(unittest.TestCase):
    evaluate = diagnostics.DiagnosticsTests.evaluate

    def setUp(self):
        diagnostics.DiagnosticsTests.setUp(self)
        process_module = load_module("revision_policy_process", HERE.parents[1] / "policy_process.py")
        selected = Path(os.environ["TEST_MAIN_VENV_PYTHON"])
        self.module.PolicyProcess = lambda source: process_module.PolicyProcess(source, python=selected)
        original_observation = self.broker.runtime.observation
        def observation():
            obs = original_observation()
            obs["objects"][0].update(x=0,y=0,width=0,height=0,hud=True,orientation=None)
            return obs
        self.broker.runtime.observation = observation

    def test_bad_source_constructor_reset_and_interface_reserve_zero(self):
        sources = ["", "class Policy(:", "x = 1", "class Policy: pass",
                   "class Policy:\n def act(self): return 0", "class Policy:\n def act(self,obs,required): return 0",
                   "class Policy:\n act = 3", "class Policy:\n def __init__(self): raise RuntimeError()\n def act(self,obs): return 0",
                   "class Policy:\n def reset(self): raise RuntimeError()\n def act(self,obs): return 0"]
        for source in sources:
            with self.subTest(source=source), self.assertRaises(Exception):
                self.evaluate(source=source)
            self.assertEqual(self.broker.charged_frames,0)
            self.assertEqual(self.broker.runtime.total_native_frames,0)
        self.assertFalse(self.broker.experiments.checkpoints)

    def test_constructor_and_reset_hangs_are_bounded_and_free_of_frames(self):
        for method, bound in (("__init__",15),("reset",6)):
            source = f"class Policy:\n def {method}(self):\n  while True: pass\n def act(self,obs): return 0"
            started=time.monotonic()
            with self.subTest(method=method), self.assertRaises(Exception):
                self.evaluate(source=source)
            self.assertLess(time.monotonic()-started,bound)
            self.assertEqual(self.broker.charged_frames,0)
            self.assertEqual(self.broker.runtime.total_native_frames,0)

    def test_source_reads_are_denied_before_reservation(self):
        target = str(HERE / "runtime.py")
        source = f"open({target!r}).read()\nclass Policy:\n def act(self,obs): return 0"
        with self.assertRaises(Exception): self.evaluate(source=source)
        self.assertEqual(self.broker.charged_frames,0)

    def test_mailbox_preflight_error_is_actionable_and_contains_no_private_path(self):
        rid = "0" * 32
        request = self.broker.mailbox / "requests" / (rid + ".json")
        request.write_text(json.dumps({"op":"evaluate","source":"class Policy(:","seeds":[0]}))
        self.assertTrue(self.broker.poll_once())
        response = json.loads((self.broker.mailbox / "responses" / (rid + ".json")).read_text())
        self.assertEqual(response, {"ok":False,"error":"PolicyValidationError: policy syntax is invalid; zero frames reserved"})
        self.assertEqual(self.broker.charged_frames,0)

    def test_real_workers_reset_across_seeds_and_action_failures_stay_charged(self):
        source = "class Policy:\n def reset(self): self.n=0\n def act(self,obs):\n  assert obs['episode_step']==self.n\n  self.n+=1\n  return 0"
        self.evaluate(source=source,seeds=[0,1],max_decisions=3)
        self.assertEqual(self.broker.charged_frames,24)
        self.assertEqual(self.broker.completed_frames,24)
        source = "class Policy:\n def act(self,obs): raise RuntimeError()"
        with self.assertRaises(Exception): self.evaluate(source=source,max_decisions=4)
        self.assertEqual(self.broker.charged_frames,40)
        self.assertEqual(self.broker.completed_frames,24)


if __name__ == "__main__":
    unittest.main()
