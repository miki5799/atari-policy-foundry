from jaxatari_harness.configuration import method_profile
"""Current paper arms through the real durable mailbox, without models/games."""
from contextlib import closing
import hashlib
import json
import sqlite3
import tempfile
import threading
import time
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from jaxatari_harness import completion
from jaxatari_harness.broker import Broker
from jaxatari_harness.capabilities.information import contract
from jaxatari_harness.foundation_storage import storage_contract as storage
from jaxatari_harness.foundation_telemetry import BoundedEventWriter
from jaxatari_harness.recipes import ResolvedRecipe


SOURCE = "class Policy:\n    def act(self, observation): return 1\n"
PRIVATE = "private-source-or-seed-marker"


class Runtime:
    def __init__(self, *, fail=False, gate=None):
        self.total_native_frames = self.total_decisions = 0
        self.max_decisions = 2500
        self.fail, self.gate = fail, gate

    def observation(self):
        return dict(episode_step=self.index, objects=[dict(category="Player", x=2, y=3,
            width=4, height=5, hud=False, private_seed=PRIVATE)], private_source=PRIVATE)

    def reset(self, seed):
        self.index = 0
        return self.observation()

    def capture(self):
        return self.index, self.max_decisions

    def activate(self, state):
        self.index, self.max_decisions = state

    def step(self, action):
        if self.gate is not None:
            if not self.gate.wait(2):
                raise RuntimeError("fixture gate timed out")
        if self.fail:
            raise RuntimeError(PRIVATE)
        self.index += 1
        self.total_native_frames += 4
        self.total_decisions += 1
        return dict(observation=self.observation(), reward=3.0, terminated=True,
            truncated=False, termination_reason="game_over", native_frames=4,
            episode_native_frames=4, private_seed=PRIVATE)

    def fork(self):
        return Runtime(fail=self.fail, gate=self.gate)


class Policy:
    def __init__(self, source):
        if source == "bad-init":
            raise RuntimeError(PRIVATE)

    def reset(self): pass
    def act(self, observation): return 1
    def close(self): pass


class CurrentInformation(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(patch.object(storage.shutil, "disk_usage",
            return_value=SimpleNamespace(free=32 * storage.GiB)))
        self.serial = 0

    def broker(self, arm="scalar", runtime=None):
        self.serial += 1
        root = self.root / str(self.serial)
        profile = method_profile("evaluate-" + arm, "kingkong")
        self.assertEqual(profile["information_contract"], contract(arm))
        (root / "private").mkdir(parents=True)
        writer = BoundedEventWriter(root / "private", profile["telemetry_contract"],
            profile["storage_contract"], identity={"fixture": "current-paper"})
        broker = Broker(ResolvedRecipe(json.dumps({"profile": profile})), root / "capsule",
            root / "private", time.time() + 30, runtime=runtime or Runtime(),
            policy_factory=Policy, runtime_identity={"fixture": "frozen"}, telemetry=writer)
        self.addCleanup(broker.close)
        return broker

    def request(self, broker, request, *, rid=None, raw=False):
        self.serial += 1
        rid = rid or format(self.serial, "032x")
        (broker.mailbox / "requests" / (rid + ".json")).write_text(request if raw else json.dumps(request))
        self.assertTrue(broker.poll_once())
        return rid, json.loads((broker.mailbox / "responses" / (rid + ".json")).read_text())

    def evaluation(self, broker, role="exploration", **fields):
        return self.request(broker, dict(op="evaluate", source=SOURCE, fold=role,
            max_decisions=2500, **fields))

    def assert_public(self, value):
        rendered = json.dumps(value)
        for forbidden in (PRIVATE, '"seed"', '"seeds"', '"source"', '"storage_contract"',
                          '"available_case_mean"', '"observed_prefix_return"'):
            self.assertNotIn(forbidden, rendered)

    def drain(self, broker, job):
        deadline = time.monotonic() + 3
        while not broker.evaluations._finished(broker.evaluations.jobs[job]):
            broker.poll_once()
            if time.monotonic() >= deadline:
                self.fail("synthetic job did not finish")
            time.sleep(.001)

    def test_admission_rejects_interactive_partial_and_foreign_access_without_attempt(self):
        broker = self.broker()
        requests = [dict(op="experiment", method="open"),
            dict(op="probe", actions=[[1]]),
            dict(op="experiment", method="history", history="foreign:0"),
            dict(op="evaluation", method="result", job="foreign"),
            dict(op="evaluate", source=SOURCE, max_decisions=2499),
            dict(op="evaluate", source=SOURCE, max_decisions=2500, seeds=[0]),
            dict(op="evaluate", source=SOURCE, max_decisions=2500, extra=PRIVATE),
            dict(op="evaluation", method="submit", source=SOURCE, max_decisions=2500, workers=2),
            dict(op="evaluate", source=SOURCE, max_decisions=2500, fold="validation-b")]
        for request in requests:
            _, response = self.request(broker, request)
            self.assertEqual(response, {"ok": False, "error": "request_rejected_or_technical_error"})
        self.assertEqual(broker.information.attempts, {})
        self.assertEqual(broker.status()["charged_native_frames"], 0)
        for raw in ("{", "[]", '"private-source-or-seed-marker"'):
            _, response = self.request(broker, raw, raw=True)
            self.assert_public(response)
            self.assertFalse(response["ok"])

    def test_scalar_sync_complete_panel_is_projected_after_private_receipt_and_replay(self):
        broker = self.broker()
        request = dict(op="evaluate", source=SOURCE, max_decisions=2500)
        rid, response = self.request(broker, request)
        self.assertTrue(response["ok"], response)
        result = response["result"]
        self.assertEqual(result["scoring"], dict(status="complete", primary_mean=3.0, planned_denominator=2))
        self.assertEqual([row["return"] for row in result["episodes"]], [3.0, 3.0])
        self.assertEqual(result["budget"]["attempts_consumed"]["exploration"], 1)
        self.assert_public(result)
        with closing(sqlite3.connect(broker.private / "public-history.sqlite")) as db:
            body = db.execute("SELECT response FROM broker_receipts WHERE id=?", (rid,)).fetchone()[0]
        private_response = storage.decode(body)
        self.assertIn("seed", private_response["result"]["episodes"][0])
        self.assertIn("scoring_contract", private_response["result"]["episodes"][0])
        before = broker.status()["charged_native_frames"]
        (broker.mailbox / "responses" / (rid + ".json")).unlink()
        _, replay = self.request(broker, request, rid=rid)
        self.assertEqual(replay["result"]["episodes"], result["episodes"])
        self.assert_public(replay)
        self.assertEqual(broker.status()["charged_native_frames"], before)
        _, repeat = self.evaluation(broker)
        self.assertFalse(repeat["ok"])
        _, status = self.request(broker, dict(op="status"))
        self.assertEqual(set(status["result"]), {"native_frame_budget", "seconds_remaining", "attempts_consumed"})

    def test_blind_admitted_initialization_failure_consumes_attempt_without_gameplay_claim(self):
        broker = self.broker("blind")
        _, result = self.request(broker, dict(op="evaluate", source="bad-init", max_decisions=2500))
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["result"]["status"], "completed")
        self.assertEqual(set(result["result"]), {"status", "fold", "policy_sha256", "budget"})
        self.assertEqual(set(result["result"]["budget"]), {"seconds_remaining", "attempts_consumed"})
        self.assertEqual(broker.status()["charged_native_frames"], 0)
        _, repeated = self.evaluation(broker)
        self.assertEqual(repeated, {"ok": False, "error": "request_rejected_before_admission"})
        self.assert_public(result)
        # Async initialization can fail before a real job exists. Its admitted
        # receipt remains owned and collectable without exposing the exception.
        broker = self.broker("blind")
        _, submit = self.request(broker, dict(op="evaluation", method="submit", fold="validation-a",
            source="bad-init", max_decisions=2500, workers=1))
        job = submit["result"]["job"]
        self.assertNotIn(job, broker.evaluations.jobs)
        _, collected = self.request(broker, dict(op="evaluation", method="result", job=job))
        self.assertEqual(collected["result"]["status"], "completed")
        self.assert_public(collected)

    def test_scalar_failed_rollout_has_explicit_missing_returns_and_preserves_charges(self):
        broker = self.broker(runtime=Runtime(fail=True))
        _, response = self.evaluation(broker)
        self.assertTrue(response["ok"], response)
        result = response["result"]
        self.assertEqual(result["scoring"], dict(status="incomplete", primary_mean=None, planned_denominator=2))
        self.assertEqual([row["status"] for row in result["episodes"]], ["technical_error"] * 2)
        self.assertEqual([row["return"] for row in result["episodes"]], [None, None])
        self.assertGreater(broker.status()["charged_native_frames"], 0)
        self.assert_public(result)

    def test_trajectory_async_hides_running_prefix_and_owns_sensor_only_history(self):
        gate = threading.Event()
        self.addCleanup(gate.set)
        broker = self.broker("trajectory", Runtime(gate=gate))
        _, submitted = self.request(broker, dict(op="evaluation", method="submit", source=SOURCE,
            max_decisions=2500, workers=1))
        self.assertTrue(submitted["ok"], submitted)
        job = submitted["result"]["job"]
        _, running = self.request(broker, dict(op="evaluation", method="result", job=job))
        self.assertEqual(running["result"]["status"], "running")
        self.assertNotIn("episodes", running["result"])
        self.assertNotIn("history", json.dumps(running))
        _, denied = self.request(broker, dict(op="evaluation", method="result", job="foreign"))
        self.assertFalse(denied["ok"])
        gate.set()
        self.drain(broker, job)
        _, terminal = self.request(broker, dict(op="evaluation", method="result", job=job))
        self.assertEqual(terminal["result"]["scoring"]["primary_mean"], 3.0)
        handles = [row["history"] for row in terminal["result"]["episodes"]]
        for handle in handles:
            _, history = self.request(broker, dict(op="experiment", method="history", history=handle))
            self.assertTrue(history["ok"], history)
            self.assertEqual(history["result"]["total"], 2)
            self.assert_public(history)
            self.assertEqual(set(history["result"]), {"rows", "next_start", "total"})
        _, released = self.request(broker, dict(op="evaluation", method="release", job=job))
        self.assertEqual(released, {"ok": True, "result": {"released": True}})

    def test_finish_holds_current_saved_policy_without_response_until_closed_verification(self):
        broker = self.broker()
        (broker.capsule / "policy.py").write_text(SOURCE)
        request = dict(op="finish", protocol=completion.PROTOCOL,
            policy_sha256=hashlib.sha256(SOURCE.encode()).hexdigest())
        _, denied = self.request(broker, request)
        self.assertFalse(denied["ok"])
        self.assertIsNone(broker.finish_request)
        for role in ("validation-a", "validation-b"):
            _, response = self.evaluation(broker, role)
            self.assertTrue(response["ok"], response)
            self.assertEqual(response["result"]["scoring"]["planned_denominator"], 4)
        self.serial += 1
        rid = format(self.serial, "032x")
        (broker.mailbox / "requests" / (rid + ".json")).write_text(json.dumps(request))
        self.assertTrue(broker.poll_once())
        self.assertEqual(broker.finish_request["policy_sha256"], request["policy_sha256"])
        self.assertFalse((broker.mailbox / "responses" / (rid + ".json")).exists())
        self.assertFalse(broker.poll_once())
        with self.assertRaisesRegex(ValueError, "finish already held"):
            broker.reserve(1, "after-finish")
        broker.close()
        self.assertEqual(completion.verify_closed(broker, broker.capsule)["state"], "ready-stopped-and-closed")
        (broker.capsule / "policy.py").write_text(SOURCE + "# changed current policy\n")
        with self.assertRaisesRegex(ValueError, "current policy changed"):
            completion.verify_closed(broker, broker.capsule)


if __name__ == "__main__":
    unittest.main()
