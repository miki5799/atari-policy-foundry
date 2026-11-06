from jaxatari_harness.configuration import method_profile
from jaxatari_harness.resources import asset as resource_asset, text as resource_text
"""Pinned telemetry kernels with small local files/pipes; no model/game/registry."""
import ast
from functools import lru_cache
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from jaxatari_harness import foundation_telemetry as telemetry
from jaxatari_harness.foundation_storage import storage_contract as storage
from jaxatari_harness.foundation_telemetry import telemetry_capture, telemetry_contract as quota


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = Path(telemetry.__file__).parent
PIN = "9e4afc0452305f2cf712a25a36833309c4c8a6ac"
PREFIX = "research/jaxatari/scaffolds/common/"
MODULES = ("telemetry.py", "telemetry_contract.py", "telemetry_capture.py", "transport_observer.py")
OMITTED = {"sources", "validate_config", "preflight"}


@lru_cache(None)
def source(name):
    return subprocess.check_output(["git", "-C", str(ROOT), "show", PIN + ":" + PREFIX + name])


@lru_cache(None)
def reference(name):
    namespace = {"__name__": "pinned_foundation_" + name[:-3],
                 "__file__": "/inert/original/common/" + name}
    tree = ast.parse(source(name))
    dependencies = {"storage_contract", "telemetry", "telemetry_contract"}
    tree.body = [node for node in tree.body if not (
        isinstance(node, ast.ImportFrom) and node.module in dependencies or
        isinstance(node, ast.Import) and any(alias.name in dependencies for alias in node.names))]
    if name == "telemetry_contract.py":
        namespace.update(storage=storage, EventWriter=reference("telemetry.py")["EventWriter"])
    elif name == "telemetry_capture.py":
        namespace.update(TelemetryQuotaError=reference("telemetry_contract.py")["TelemetryQuotaError"])
    elif name == "transport_observer.py":
        namespace.update({key: reference("telemetry.py")[key] for key in ("digest", "usage")})
    exec(compile(tree, "<pinned-" + name + ">", "exec"), namespace)
    return namespace


def definitions(data):
    return {node.name: ast.dump(node, include_attributes=False)
            for node in ast.parse(data).body if isinstance(node, (ast.ClassDef, ast.FunctionDef))}


class FoundationTelemetry(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.storage = dict(storage.profile(8), database_bytes=8192,
                            checkpoint_bytes=128, response_raw_bytes=128)
        # Exercise declared headroom arithmetic without depending on host usage.
        self.disk = patch.object(quota.shutil, "disk_usage", return_value=SimpleNamespace(free=2**50))
        self.disk.start()
        self.addCleanup(self.disk.stop)

    def private(self, name):
        path = self.root / name
        path.mkdir()
        return path

    def test_pinned_hashes_profile_and_retained_kernel_asts(self):
        provenance = json.loads((PACKAGE / "PROVENANCE.json").read_text())
        selected = method_profile("foundation-voluntary-journal", "frostbite")["foundation_contract"]
        self.assertEqual(provenance["source_commit"], PIN)
        self.assertEqual(quota.profile(100000), selected["telemetry_contract"])
        self.assertEqual(quota.identity(selected["telemetry_contract"]), selected["telemetry_contract_sha256"])
        self.assertEqual(quota.validate_contract(selected["telemetry_contract"], 100000), selected["telemetry_contract"])
        storage_source = definitions(source("storage_contract.py"))
        storage_port = definitions(Path(storage.__file__).read_bytes())
        for dependency in ("encoded_bound", "database_size"):
            self.assertEqual(storage_port[dependency], storage_source[dependency])
        for name in MODULES:
            with self.subTest(module=name):
                data = source(name)
                record = provenance["files"][name]
                self.assertEqual(sha256(data).hexdigest(), record["source_sha256"])
                self.assertEqual(record["source_sha256"], selected["telemetry_source_closure"]["common/" + name])
                if name != "telemetry_contract.py":
                    self.assertEqual(sha256((PACKAGE / name).read_bytes()).hexdigest(), record["ported_sha256"])
                expected = definitions(data)
                if name == "telemetry_contract.py":
                    expected = {key: value for key, value in expected.items() if key not in OMITTED}
                if name == "telemetry.py":
                    expected = {key: value for key, value in expected.items() if key not in {"import_native", "import_pi"}}
                actual = definitions((PACKAGE / name).read_bytes())
                if name == "telemetry_contract.py":
                    expected.pop("profile");actual.pop("profile")
                self.assertEqual(actual, expected)

    def test_independent_slot_byte_stream_limits_and_nonrefund_reopen(self):
        original = reference("telemetry_contract.py")
        for implementation in (quota.BoundedEventWriter, original["BoundedEventWriter"]):
            name = "port" if implementation is quota.BoundedEventWriter else "source"
            for label, slots, byte_slots in (("event", 4, 10), ("byte", 100, 3)):
                selected = quota.profile(8, event_slots=slots, log_bytes=16384 * byte_slots, streams=1)
                private = self.private(name + label)
                writer = implementation(private, selected, self.storage)
                error = quota.TelemetryQuotaError if name == "port" else original["TelemetryQuotaError"]
                with self.assertRaises(error):
                    writer.admit(2 if label == "event" else 1)
                with self.assertRaises(error):
                    implementation(private, selected, self.storage, resume=True)
                self.assertEqual(writer.resource.snapshot()["admitted_event_slots"], 3)
            private = self.private(name + "reopen")
            selected = quota.profile(8, event_slots=20, log_bytes=20 * 16384, streams=2)
            first = implementation(private, selected, self.storage)
            first.admit(5)  # Lost/unused leases remain charged.
            second = implementation(private, selected, self.storage, resume=True)
            self.assertEqual(second.resource.snapshot(), {
                "admitted_event_slots": 11, "charged_max_event_bytes": 11 * 16384,
                "streams": 2, "observed_log_bytes": 0, "unused_slots_refunded": False})

    def test_typed_bounded_writer_matches_source_and_admission_is_explicit(self):
        original = reference("telemetry_contract.py")
        observations = []
        selected = quota.profile(8, event_slots=8, log_bytes=8 * 16384)
        for label, implementation in (("port", quota.BoundedEventWriter), ("source", original["BoundedEventWriter"])):
            with patch.object(telemetry.telemetry.uuid, "uuid4", return_value="fixed-stream"), \
                 patch.object(telemetry.telemetry.time, "time_ns", return_value=5), \
                 patch.object(telemetry.telemetry.time, "monotonic_ns", return_value=7):
                writer = implementation(self.private(label), selected, self.storage,
                    identity={"harness": "fixture", "source_commit": PIN}, run_id="fixture",
                    budget=lambda: {"charged_native_frames": 4, "private_secret": "not-exported"})
                writer.emit("broker_opened", boundary="broker_dispatch")
                admission = writer.admit(2)
                writer.emit("budget_settled", boundary="broker_dispatch", admission=admission,
                    correlation={"request_id": "fixture"}, outcome="committed",
                    reported_usage=telemetry.usage({"input_tokens": 12, "output_tokens": True}, origin="sdk_reported"))
                for invalid in ({"private_payload": "secret"}, {"reason": {"nested": "secret"}},
                                {"reason": "x" * 161}):
                    with self.assertRaises(ValueError):
                        writer.emit("invalid", boundary="broker_dispatch", **invalid)
                self.assertEqual(admission.remaining, 1)
                writer.emit("broker_closed", boundary="broker_dispatch")
                writer.emit("supervisor_finished", boundary="coordinator_run", state="completed")
                events = [json.loads(line) for line in writer.path.read_text().splitlines()]
                self.assertEqual([event["sequence"] for event in events], [1, 2, 3, 4])
                self.assertNotIn("private_secret", writer.path.read_text())
                self.assertIsNone(events[1]["usage"]["metrics"]["output_tokens"])
                self.assertEqual(writer.resource.snapshot()["admitted_event_slots"], 5)
                self.assertEqual(writer.lifecycle.remaining, 0)
                observations.append(events)
        self.assertEqual(observations[0], observations[1])
        self.assertEqual(telemetry.reconstruct(observations[0]), reference("telemetry.py")["reconstruct"](observations[1]))
        self.assertIsNone(telemetry.reconstruct(observations[0])["provider_requests_total"])

    def test_native_capture_exact_eof_overflow_and_close_match_source(self):
        original = reference("telemetry_capture.py")
        observations = {"port": [], "source": []}
        for label, implementation in (("port", telemetry.NativeCapture), ("source", original["NativeCapture"])):
            error_type = quota.TelemetryQuotaError if label == "port" else original["TelemetryQuotaError"]
            for amount in (32, 33):
                private = self.private(label + str(amount))
                capture = implementation(private, {"native_stdout_bytes": 32, "native_stderr_bytes": 8})
                pipes = []
                for data in (b"x" * amount, b"e" * 4):
                    read, write = os.pipe()
                    os.write(write, data)
                    os.close(write)
                    pipes.append(os.fdopen(read, "rb"))
                capture.attach(SimpleNamespace(stdout=pipes[0], stderr=pipes[1]))
                if amount == 32:
                    capture.close()
                    self.assertEqual(capture.snapshot()["status"], "drained")
                else:
                    with self.assertRaises(error_type):
                        capture.close()
                    original_error = capture.error
                    capture.latch(OSError("later cleanup failure"))
                    with self.assertRaises(error_type) as error:
                        capture.check()
                    self.assertIs(error.exception, original_error)
                    self.assertEqual(capture.snapshot()["status"], "failed_prefix_incomplete")
                self.assertEqual((private / "learner-events.jsonl").read_bytes(), b"x" * 32)
                self.assertEqual((private / "learner-stderr.log").read_bytes(), b"e" * 4)
                self.assertTrue(all(stream.closed for stream, _ in capture.streams))
                self.assertTrue(all(pipe.closed for pipe in pipes))
                self.assertTrue(capture.snapshot()["drain_threads_stopped"])
                self.assertIsNone(capture.snapshot()["complete_provider_transport"])
                observations[label].append(capture.snapshot())
        self.assertEqual(observations["port"], observations["source"])

    def test_disk_and_control_alias_failure_preserve_original_state(self):
        private = self.private("disk")
        selected = quota.profile(8, event_slots=6, log_bytes=6 * 16384)
        with patch.object(quota.shutil, "disk_usage", return_value=SimpleNamespace(free=0)):
            with self.assertRaisesRegex(quota.TelemetryQuotaError, "Insufficient free disk"):
                quota.FileBudget(private, selected, self.storage)
        self.assertFalse((private / "telemetry-v2").exists())
        resource = quota.FileBudget(private, selected, self.storage)
        before = resource.snapshot()
        failure = OSError("fixture fsync failure")
        with patch.object(quota.os, "fsync", side_effect=failure):
            with self.assertRaises(OSError) as error:
                resource.admit(1)
        self.assertIs(error.exception, failure)
        self.assertEqual(resource.snapshot(), before)
        self.assertFalse((resource.directory / "budget.tmp").exists())
        target = self.root / "outside.jsonl"
        target.write_bytes(b"retained")
        (resource.directory / "events.jsonl").symlink_to(target)
        with self.assertRaisesRegex(quota.TelemetryQuotaError, "alias"):
            resource.append("event\n", quota.Lease(resource, 1))
        self.assertEqual(target.read_bytes(), b"retained")


if __name__ == "__main__":
    unittest.main()
