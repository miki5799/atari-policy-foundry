"""Foundation storage through the common public mailbox, with stdlib fakes only."""
from contextlib import closing
import json
from pathlib import Path
import pickle
import sqlite3
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from jaxatari_harness.broker import Broker
from jaxatari_harness.foundation_storage import storage_contract as storage
from jaxatari_harness.foundation_telemetry import BoundedEventWriter, TelemetryFailure
from jaxatari_harness.recipes import PROFILE_ROOT, ResolvedRecipe


class Runtime:
    def __init__(self, before_step=None, fail_at=None):
        self.total_native_frames = self.total_decisions = 0
        self.max_decisions = 100
        self.before_step, self.fail_at = before_step, fail_at

    def reset(self, seed):
        self.index = 0
        return {"episode_step": 0, "objects": []}

    def capture(self):
        return self.index, self.max_decisions

    def activate(self, state):
        self.index, self.max_decisions = state

    def step(self, action):
        if self.before_step:
            self.before_step()
        if self.fail_at == self.index:
            raise RuntimeError("synthetic native failure")
        self.index += 1
        self.total_decisions += 1
        self.total_native_frames += 4
        done = self.index >= self.max_decisions
        return dict(observation={"episode_step": self.index, "objects": []}, reward=action,
                    terminated=False, truncated=done,
                    termination_reason="decision_guard" if done else None,
                    native_frames=4, episode_native_frames=self.index * 4)

    def fork(self):
        return Runtime(self.before_step, self.fail_at)


class Policy:
    def __init__(self, source): pass
    def reset(self): pass
    def act(self, observation): return 1
    def close(self): pass


class FoundationBrokerIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(patch.object(storage.shutil, "disk_usage", return_value=SimpleNamespace(free=32 * storage.GiB)))
        self.counter = 0

    def recipe(self, name="pi-foundation-frostbite-source-v1", **changes):
        profile = json.loads((PROFILE_ROOT / (name + ".json")).read_text())
        profile.update(changes)
        # This test exercises Broker composition directly. Public recipe
        # admission and backend runtime checks have their own boundary tests.
        return ResolvedRecipe(json.dumps({"profile": profile}))

    def broker(self, name="pi-foundation-frostbite-source-v1", *, runtime=None):
        self.counter += 1
        directory = self.root / str(self.counter)
        recipe = self.recipe(name)
        profile = recipe.as_dict()["profile"]
        foundation = profile.get("foundation_contract", {})
        writer = None
        if foundation.get("telemetry_contract") is not None:
            (directory / "private").mkdir(parents=True)
            writer = BoundedEventWriter(directory / "private", foundation["telemetry_contract"],
                                        foundation["storage_contract"], identity={"source_commit": "fixture"})
        broker = Broker(recipe, directory / "capsule", directory / "private", time.time() + 30,
                        runtime=runtime or Runtime(), policy_factory=Policy,
                        runtime_identity={"fixture": "trusted-runtime", "source": name}, telemetry=writer)
        self.addCleanup(broker.close)
        return broker

    def request(self, broker, request, *, rid=None):
        self.counter += 1
        rid = rid or format(self.counter, "032x")
        (broker.mailbox / "requests" / (rid + ".json")).write_text(json.dumps(request))
        self.assertTrue(broker.poll_once())
        return rid, json.loads((broker.mailbox / "responses" / (rid + ".json")).read_text())

    def call(self, broker, method, **fields):
        rid, response = self.request(broker, dict(op="experiment", method=method, **fields))
        self.assertTrue(response["ok"], response)
        return rid, response["result"]

    def saved(self, broker):
        with closing(sqlite3.connect(broker.private / "public-history.sqlite")) as db:
            return pickle.loads(db.execute("SELECT body FROM broker_checkpoint WHERE id=1").fetchone()[0])

    def test_explicit_contract_identity_and_fresh_artifact_guards(self):
        for name in ("pi-foundation-frostbite-source-v1", "foundation-voluntary-journal-frostbite-source-v1"):
            with self.subTest(name=name):
                with self.assertRaisesRegex(ValueError, "frozen runtime identity"):
                    Broker(self.recipe(name), self.root / "capsule", self.root / "missing", 1,
                           runtime=Runtime(), policy_factory=Policy)
                self.assertFalse((self.root / "missing").exists())
                broker = self.broker(name)
                self.assertIs(broker.durable.db, broker.experiments.db)
                self.assertIs(broker.durable.accounting, broker.experiments)
                self.assertEqual(broker.status()["broker_state_contract"], "a3.2-durable-storage-v1")
        private = self.root / "ledger-only"
        private.mkdir()
        (private / "budget-ledger.sqlite").write_bytes(b"retained-evidence")
        with self.assertRaisesRegex(ValueError, "fresh run"):
            Broker(self.recipe(), self.root / "capsule", private, 1,
                   runtime=Runtime(), policy_factory=Policy, runtime_identity={"frozen": True})
        self.assertFalse((private / "public-history.sqlite").exists())
        invalid = dict(storage.profile(100_000), history_rows=1)
        with self.assertRaisesRegex(ValueError, "selected bounded revision"):
            Broker(self.recipe(storage_contract=invalid), self.root / "capsule", self.root / "invalid", 1,
                   runtime=Runtime(), policy_factory=Policy, runtime_identity={"frozen": True})
        self.assertFalse((self.root / "invalid").exists())

    def test_mailbox_reservation_checkpoint_receipt_and_replay_are_connected(self):
        broker = self.broker()
        _, opened = self.call(broker, "open")
        sid = opened["session"]
        self.call(broker, "reset", session=sid, seed=0)
        observed = []
        def before_step():
            with closing(sqlite3.connect(broker.private / "budget-ledger.sqlite")) as db:
                observed.append(db.execute("SELECT frames,charged,state FROM reservations").fetchall())
            with closing(sqlite3.connect(broker.private / "public-history.sqlite")) as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM history").fetchone()[0], 1)
                self.assertEqual(db.execute("SELECT COUNT(*) FROM broker_receipts WHERE state='executing'").fetchone()[0], 1)
        broker.runtime.before_step = before_step
        lock_observations = []
        original_snapshot = broker.durable.snapshot
        def snapshot():
            lock_observations.append((broker.budget_lock._is_owned(), broker.budget_ledger.lock._is_owned()))
            return original_snapshot()
        broker.durable.snapshot = snapshot
        request = dict(op="experiment", method="steps", session=sid, actions=[1, 2])
        rid, response = self.request(broker, request)
        self.assertTrue(response["ok"], response)
        self.assertEqual(observed, [[(8, 8, "reserved")]] * 2)
        self.assertEqual(lock_observations, [(True, True), (True, True)])
        self.assertEqual(response["result"]["budget"]["completed_native_frames"], 8)
        state = self.saved(broker)
        self.assertEqual(state["runtime_frames"], 8)
        self.assertEqual(state["runtime_decisions"], 2)
        self.assertEqual(state["history_rows"], 3)
        self.assertEqual(state["public_history_native_frames"], 8)
        self.assertEqual(state["budget_settlement_sequence"], 1)
        self.assertEqual(set(state), {"deadline", "frame_budget", "pause_state", "development_seeds", "runtime_frames",
            "runtime_decisions", "sessions", "checkpoints", "branches", "history_bytes", "history_rows",
            "public_history_native_frames", "max_history_bytes", "largest_compressed_row_bytes", "jobs",
            "checkpoint_schema", "storage_contract", "budget_settlement_sequence"})
        _, history = self.call(broker, "history", history=response["result"]["history"])
        self.assertEqual(history["total"], 3)
        (broker.mailbox / "responses" / (rid + ".json")).unlink()
        _, replay = self.request(broker, request, rid=rid)
        self.assertEqual(replay, response)
        self.assertEqual(broker.runtime.total_native_frames, 8)
        (broker.mailbox / "responses" / (rid + ".json")).unlink()
        _, conflict = self.request(broker, {**request, "actions": [3]}, rid=rid)
        self.assertFalse(conflict["ok"])
        self.assertEqual(broker.runtime.total_native_frames, 8)

    def test_source_capacity_checks_precede_native_effects(self):
        broker = self.broker()
        _, opened = self.call(broker, "open")
        sid = opened["session"]
        with patch.object(broker.runtime, "reset", side_effect=AssertionError("reset reached")):
            broker.experiments.history_rows = broker.storage_contract["history_rows"]
            _, response = self.request(broker, dict(op="experiment", method="reset", session=sid, seed=0))
            self.assertFalse(response["ok"])
            self.assertIn("row or branch quota", response["error"])
        broker.experiments.history_rows = 0
        self.call(broker, "reset", session=sid, seed=0)
        broker.experiments.history_rows = broker.storage_contract["history_rows"] - 1
        _, response = self.request(broker, dict(op="experiment", method="steps", session=sid, actions=[0, 0]))
        self.assertFalse(response["ok"])
        self.assertIn("use a smaller chunk", response["error"])
        self.assertEqual(broker.budget_ledger.settlement_sequence(), 0)
        self.assertEqual(broker.runtime.total_native_frames, 0)

    def test_protected_claim_and_failed_execution_keep_full_charge(self):
        broker = self.broker(runtime=Runtime(fail_at=1))
        claim_observed = []
        def before_step():
            with closing(sqlite3.connect(broker.private / "budget-ledger.sqlite")) as db:
                claim_observed.append(db.execute("SELECT kind,position,request FROM fold_claims").fetchall())
        broker.runtime.before_step = before_step
        rid, response = self.request(broker, dict(op="evaluate", source="synthetic-policy",
                                                 fold="validation-a", max_decisions=2))
        self.assertFalse(response["ok"])
        self.assertEqual(claim_observed, [[("validation-a", 0, rid)]] * 2)
        totals = broker.status()
        self.assertEqual(totals["charged_native_frames"], 8)
        self.assertEqual(totals["execution_observed_native_frames"], 4)
        self.assertEqual(totals["completed_native_frames"], 4)
        self.assertEqual(broker.development_folds.used["validation-a"], 1)
        self.assertEqual(self.saved(broker)["history_rows"], 2)

    def test_async_producers_checkpoint_history_and_settlement_without_request(self):
        broker = self.broker()
        _, response = self.request(broker, dict(op="evaluation", method="submit", source="synthetic-policy",
                                                 fold="exploration", seeds=[0], max_decisions=70, workers=1))
        self.assertTrue(response["ok"], response)
        job = response["result"]["job"]
        until = time.monotonic() + 5
        while not broker.evaluations._finished(broker.evaluations.jobs[job]) and time.monotonic() < until:
            broker.poll_once()
            time.sleep(.001)
        self.assertTrue(broker.evaluations._finished(broker.evaluations.jobs[job]))
        _, response = self.request(broker, dict(op="evaluation", method="result", job=job))
        self.assertEqual(response["result"]["status"], "completed")
        self.assertEqual(response["result"]["budget"]["completed_native_frames"], 280)
        state = self.saved(broker)
        self.assertEqual(state["history_rows"], 71)
        self.assertEqual(state["public_history_native_frames"], 280)
        self.assertEqual(state["jobs"][0]["rows"][0]["result"]["native_frames"], 280)
        broker.close()
        self.assertEqual(broker.status()["completed_native_frames"], 280)
        self.assertIsNone(broker.experiments.db)
        self.assertIsNone(broker.evaluations.pool)

    def test_checkpoint_failure_never_publishes_success_or_refunds_execution(self):
        broker = self.broker()
        _, opened = self.call(broker, "open")
        self.call(broker, "reset", session=opened["session"], seed=0)
        rid = "f" * 32
        request = dict(op="experiment", method="steps", session=opened["session"], actions=[1, 2])
        (broker.mailbox / "requests" / (rid + ".json")).write_text(json.dumps(request))
        original_checkpoint = broker.durable._checkpoint
        def checkpoint(**kwargs):
            if kwargs.get("rid") == rid:
                raise sqlite3.OperationalError("synthetic checkpoint failure")
            return original_checkpoint(**kwargs)
        with patch.object(broker.durable, "_checkpoint", side_effect=checkpoint):
            with self.assertRaises(sqlite3.OperationalError):
                broker.poll_once()
        self.assertFalse((broker.mailbox / "responses" / (rid + ".json")).exists())
        self.assertTrue(broker.durable.failed)
        self.assertEqual(self.saved(broker)["runtime_frames"], 0)
        with closing(sqlite3.connect(broker.private / "public-history.sqlite")) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM history").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT state,response FROM broker_receipts WHERE id=?", (rid,)).fetchone(), ("executing", None))
        with self.assertRaisesRegex(RuntimeError, "committed prefix"):
            broker.poll_once()
        broker.close()
        totals = broker.status()
        self.assertEqual(totals["charged_native_frames"], 8)
        self.assertEqual(totals["execution_observed_native_frames"], 8)
        self.assertEqual(totals["completed_native_frames"], 0)
        self.assertEqual(totals["uncheckpointed_settled_native_frames"], 8)
        self.assertEqual(self.saved(broker)["history_rows"], 1)

    def test_failed_durable_owner_drains_producers_before_closing_database(self):
        broker = self.broker()
        _, response = self.request(broker, dict(op="evaluation", method="submit", source="synthetic-policy",
                                                 fold="exploration", seeds=[0], max_decisions=70, workers=1))
        job = broker.evaluations.jobs[response["result"]["job"]]
        until = time.monotonic() + 5
        while broker.evaluations.messages.empty() and time.monotonic() < until:
            time.sleep(.001)
        self.assertFalse(broker.evaluations.messages.empty())
        with patch.object(broker.durable, "_checkpoint", side_effect=sqlite3.OperationalError("checkpoint failed")):
            with self.assertRaises(sqlite3.OperationalError):
                broker.poll_once()
        self.assertTrue(broker.durable.failed)
        broker.close()
        self.assertIsNone(broker.experiments.db)
        self.assertIsNone(broker.evaluations.pool)
        self.assertFalse(job["tasks"])
        self.assertTrue(job["stop"].is_set())
        self.assertEqual(self.saved(broker)["history_rows"], 0)
        self.assertEqual(broker.status()["completed_native_frames"], 0)

    def telemetry_events(self, broker):
        return [json.loads(line) for line in broker.telemetry.path.read_text().splitlines()]

    def test_lifecycle_writer_source_events_admission_and_replay_share_one_stream(self):
        broker = self.broker("foundation-voluntary-journal-frostbite-source-v1")
        writer = broker.telemetry
        self.assertEqual(writer.resource.snapshot()["streams"], 1)
        _, opened = self.call(broker, "open")
        self.call(broker, "reset", session=opened["session"], seed=0)
        request = dict(op="experiment", method="steps", session=opened["session"], actions=[1, 2])
        rid, response = self.request(broker, request)
        charged_slots = writer.resource.snapshot()["admitted_event_slots"]
        (broker.mailbox / "responses" / (rid + ".json")).unlink()
        _, replay = self.request(broker, request, rid=rid)
        self.assertEqual(replay, response)
        self.assertEqual(writer.resource.snapshot()["admitted_event_slots"], charged_slots + 5)
        _, invalid = self.request(broker, dict(op="experiment", method="steps", session="unknown", actions=[0]))
        self.assertFalse(invalid["ok"])
        broker.close()
        self.assertIs(broker.telemetry, writer)
        writer.emit("supervisor_finished", boundary="coordinator_run", learner_status="succeeded",
                    gameplay_status="unobserved", reporting_status="succeeded")
        events = self.telemetry_events(broker)
        self.assertEqual({event["stream_id"] for event in events}, {writer.stream})
        self.assertEqual([event["sequence"] for event in events], list(range(1, len(events) + 1)))
        step_events = [event for event in events if event["correlation"].get("request_id") == rid]
        self.assertEqual([event["type"] for event in step_events], ["mailbox_request_received", "effect_started",
            "budget_settled", "effect_committed", "response_published", "mailbox_request_received",
            "effect_replayed", "response_published"])
        self.assertEqual(step_events[2]["details"]["commit_scope"], "budget_ledger_only")
        self.assertEqual(step_events[3]["details"]["commit_scope"], "dispatch_reply_checkpoint")
        self.assertEqual(step_events[3]["budget"]["completed_native_frames"], 8)
        self.assertIn("mailbox_request_failed", [event["type"] for event in events])
        self.assertEqual(events[0]["type"], "broker_opened")
        self.assertEqual(events[-2]["type"], "broker_closed")
        self.assertTrue(events[-2]["details"]["succeeded"])
        self.assertEqual(events[-1]["type"], "supervisor_finished")
        self.assertFalse((broker.private / "training-events.jsonl").exists())

    def test_telemetry_admission_failure_latches_before_receipt_or_native_effect(self):
        broker = self.broker("foundation-voluntary-journal-frostbite-source-v1")
        original = OSError("synthetic metadata write failure")
        rid = "e" * 32
        (broker.mailbox / "requests" / (rid + ".json")).write_text(json.dumps({"op": "status"}))
        with patch.object(broker.telemetry, "admit", side_effect=original):
            with self.assertRaises(TelemetryFailure) as failure:
                broker.poll_once()
        self.assertIs(failure.exception.original_error, original)
        with self.assertRaises(TelemetryFailure) as failure:
            broker.poison_telemetry(ValueError("later failure"))
        self.assertIs(failure.exception.original_error, original)
        self.assertEqual(broker.durable.receipt_count, 0)
        self.assertEqual(broker.runtime.total_native_frames, 0)
        self.assertFalse((broker.mailbox / "responses" / (rid + ".json")).exists())
        with self.assertRaises(TelemetryFailure):
            broker.public_dispatch({"op": "experiment", "method": "open"}, "blocked")
        broker.close()
        self.assertEqual(broker.status()["telemetry_failure_type"], "OSError")
        self.assertNotIn("broker_closed", [event["type"] for event in self.telemetry_events(broker)])

    def test_external_telemetry_failure_stops_action_chunk_and_preserves_charge(self):
        broker = self.broker("foundation-voluntary-journal-frostbite-source-v1")
        _, opened = self.call(broker, "open")
        self.call(broker, "reset", session=opened["session"], seed=0)
        original = OSError("synthetic native capture failure")
        def check():
            if broker.runtime.index >= 1:
                raise original
        broker._external_telemetry_check = check
        rid = "d" * 32
        request = dict(op="experiment", method="steps", session=opened["session"], actions=[1, 2])
        (broker.mailbox / "requests" / (rid + ".json")).write_text(json.dumps(request))
        with self.assertRaises(TelemetryFailure) as failure:
            broker.poll_once()
        self.assertIs(failure.exception.original_error, original)
        self.assertEqual(broker.runtime.total_native_frames, 4)
        self.assertEqual(broker.status()["charged_native_frames"], 8)
        self.assertEqual(broker.status()["execution_observed_native_frames"], 4)
        self.assertFalse((broker.mailbox / "responses" / (rid + ".json")).exists())
        with self.assertRaises(TelemetryFailure):
            broker.reserve(1, "blocked")
        broker.close()
        self.assertEqual(broker.status()["completed_native_frames"], 4)
        self.assertEqual(broker.status()["charged_native_frames"], 8)

    def test_poisoned_telemetry_stops_and_joins_async_producers_with_failed_result(self):
        permit = threading.Event()
        native_started = threading.Event()
        runtime = Runtime()
        broker = self.broker("foundation-voluntary-journal-frostbite-source-v1", runtime=runtime)
        original = OSError("synthetic native capture failure")
        def check():
            raise original
        def before_step():
            permit.wait(5)
            broker._external_telemetry_check = check
            native_started.set()
        runtime.before_step = before_step
        _, response = self.request(broker, dict(op="evaluation", method="submit", source="synthetic-policy",
            fold="exploration", seeds=[0], max_decisions=70, workers=1))
        job = broker.evaluations.jobs[response["result"]["job"]]
        # Deliver the initial observation before permitting the first native
        # step; no further successful dispatch is possible after capture fails.
        until = time.monotonic() + 5
        while not job["rows"] and time.monotonic() < until:
            broker.poll_once()
            time.sleep(.001)
        self.assertTrue(job["rows"])
        permit.set()
        self.assertTrue(native_started.wait(5))
        with self.assertRaises(TelemetryFailure):
            broker.poll_once()
        broker.close()
        self.assertFalse(job["tasks"])
        self.assertIsNone(broker.evaluations.pool)
        self.assertIsNone(broker.experiments.db)
        self.assertNotEqual(broker.evaluations.result(job["id"])["status"], "completed")
        self.assertEqual(broker.status()["charged_native_frames"], 256)
        self.assertEqual(broker.status()["execution_observed_native_frames"], 4)
        self.assertEqual(broker.status()["telemetry_failure_type"], "OSError")
        self.assertNotIn("broker_closed", [event["type"] for event in self.telemetry_events(broker)])


if __name__ == "__main__":
    unittest.main()
