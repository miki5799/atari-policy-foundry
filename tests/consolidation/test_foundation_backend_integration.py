from jaxatari_harness.configuration import method_profile
from jaxatari_harness.resources import asset as resource_asset, text as resource_text
"""Attached Foundation backend gates with mocked CLI/child; tiny files only."""
from contextlib import ExitStack
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from jaxatari_harness.backends.codex import CodexBackend, PROMPT
from jaxatari_harness.backends import foundation_codex_context as context
from jaxatari_harness.backends import foundation_instrumentation as instrumentation
from jaxatari_harness.foundation_telemetry import BoundedEventWriter, NativeCapture, TelemetryFailure
from jaxatari_harness.foundation_telemetry import telemetry_contract
from jaxatari_harness.recipes import ResolvedRecipe, canonical


ROOT = Path(__file__).resolve().parents[2]


def pipe(data):
    reader, writer = os.pipe()
    os.write(writer, data)
    os.close(writer)
    return os.fdopen(reader, "rb")


class FoundationBackend(unittest.TestCase):
    def fixture(self, directory):
        root = Path(directory).resolve()
        profile = method_profile("foundation-voluntary-journal", "frostbite")
        recipe = ResolvedRecipe(canonical({"schema_version": 1, "profile": profile,
            "model": "gpt-6.1-sol", "reasoning_effort": "xhigh"}))
        executable, python = root / "codex", root / "python"
        executable.write_bytes(b"synthetic CLI, never executed")
        executable.chmod(0o700)
        python.write_bytes(b"synthetic interpreter, never executed")
        capsule, private, auth = root / "capsule", root / "private", root / "auth"
        capsule.mkdir(); private.mkdir(); auth.mkdir()
        (auth / "auth.json").write_text("inert synthetic auth fixture")
        for name in ("RUN.md", "TOOLS.md"):
            (capsule / name).write_text("{{LEARNING_START_UTC}} {{LEARNING_DEADLINE_UTC}}")
        source = root / "frozen-core.py"
        source.write_text("# synthetic mandatory core fixture\n")
        identity = {"files": {str(source): hashlib.sha256(source.read_bytes()).hexdigest()},
                    "source_commit": "1" * 40, "upstream_commit": profile["upstream_commit"],
                    "python": "fixture", "python_sha256": "2" * 64, "packages": {},
                    "limitation": "inert test fixture, not production identity"}
        config = {**copy.deepcopy(profile["foundation_contract"]),
                  "codex_executable": str(executable), "learner_auth_home": str(auth),
                  "model": "gpt-6.1-sol", "reasoning_effort": "xhigh", "core_source_identity": identity}
        hooks = instrumentation.FoundationInstrumentation(profile, core_source_identity=identity)
        public = {"identity": {"selected_path": str(python)}, "cli_options": ["-c", "fixture-sandbox"],
                  "environment": {"PATH": "fixture-public-python-only"}}
        return SimpleNamespace(**locals())

    def mocks(self, f):
        stack = ExitStack()
        # The small map is explicit: mandatory requirements are replaced only
        # inside this fixture; production keeps all real source/assets required.
        stack.enter_context(patch.object(instrumentation, "_required_paths", return_value={f.source}))
        stack.enter_context(patch.object(subprocess, "check_output", return_value=context.CLI_VERSION))
        sha = context.sha
        stack.enter_context(patch.object(context, "sha", side_effect=lambda path:
            context.CLI_SHA256 if Path(path) == f.executable else sha(path)))
        stack.enter_context(patch.object(telemetry_contract.shutil, "disk_usage",
                                         return_value=SimpleNamespace(free=100 * 1024**3)))
        stack.enter_context(patch("jaxatari_harness.backends.codex.learner_runtime.prepare", return_value=f.public))
        stack.enter_context(patch("jaxatari_harness.backends.codex.learner_runtime.python_identity",
                                  return_value=f.public["identity"]))
        return stack

    def backend(self, f):
        f.config["learner_runtime_identity"] = context.inspect(f.profile, f.config,
            require_auth=True, instrumentation=f.hooks)
        return CodexBackend(f.executable, f.python, [f.source], foundation_config=f.config,
                            instrumentation=f.hooks)

    def broker(self, f, now):
        writer = BoundedEventWriter(f.private, f.config["telemetry_contract"], f.config["storage_contract"])
        writer.emit("broker_opened", boundary="broker_dispatch")
        def poison(error):
            raise TelemetryFailure(error) from error
        return SimpleNamespace(deadline=now[0]+7200, telemetry=writer, poison_telemetry=Mock(side_effect=poison),
                               status=Mock(return_value={"charged_native_frames": 0}))

    def test_exact_composition_and_new_core_freeze_admission_before_auth(self):
        with tempfile.TemporaryDirectory() as directory:
            f = self.fixture(directory)
            self.assertTrue(all(path.is_file() for path in instrumentation._required_paths(f.profile)))
            with self.mocks(f):
                f.hooks.validate_config(f.config)
                self.assertEqual(set(f.profile["foundation_contract"]), set(instrumentation.FIELDS))
                for mode in ("missing-field", "wrong-source-record", "missing-module", "changed-core", "no-core-freeze"):
                    with self.subTest(mode=mode):
                        config = copy.deepcopy(f.config)
                        if mode == "missing-field": config.pop("telemetry_source_closure")
                        if mode == "wrong-source-record": config["telemetry_source_closure"]["common/broker.py"] = "0"*64
                        if mode == "no-core-freeze": config.pop("core_source_identity")
                        with patch.object(instrumentation, "_required_paths", return_value=(
                                {f.source, f.root / "absent.py"} if mode == "missing-module" else {f.source})):
                            original = f.source.read_bytes()
                            if mode == "changed-core": f.source.write_bytes(original+b"# changed")
                            try:
                                with self.assertRaises(ValueError):
                                    context.prepare(f.profile, config, f.private, instrumentation=f.hooks)
                            finally:
                                f.source.write_bytes(original)
                        self.assertFalse((f.private / "codex-home").exists())
                self.assertNotEqual(f.config["telemetry_source_closure"].get("common/broker.py"),
                                    f.config["core_source_identity"]["files"][str(f.source)])

    def test_preflight_preserves_source_existing_stream_lifecycle_capacity(self):
        with tempfile.TemporaryDirectory() as directory:
            f = self.fixture(directory)
            with self.mocks(f):
                state = f.private / "telemetry-v2"
                state.mkdir()
                selected = f.config["telemetry_contract"]
                record = {"contract": selected, "contract_sha256": telemetry_contract.identity(selected),
                          "admitted_slots": selected["event_slots"]-2, "streams": 1}
                (state / "budget.json").write_text(json.dumps(record))
                before = (state / "budget.json").read_bytes()
                with self.assertRaisesRegex(ValueError, "lifecycle capacity"):
                    f.hooks.preflight(f.config, f.private)
                f.hooks.preflight(f.config, f.private, opening_stream=False)
                self.assertEqual(before, (state / "budget.json").read_bytes())

    def test_attached_backend_captures_owned_pipes_and_persists_receipt_before_verification(self):
        for natural_exit in (False, True):
            with self.subTest(natural_exit=natural_exit), tempfile.TemporaryDirectory() as directory:
                f = self.fixture(directory)
                with self.mocks(f):
                    backend = self.backend(f)
                    backend.prepare(f.recipe, f.capsule, f.private)
                    now = [1_800_000_000.0]
                    broker = self.broker(f, now)
                    child = Mock(pid=123, returncode=None, stdout=pipe(b"tiny native event\n"), stderr=pipe(b"tiny stderr\n"))
                    child.poll.side_effect = lambda: child.returncode
                    def poll():
                        if natural_exit: child.returncode = 0
                        else: now[0] = broker.deadline+1
                        return True
                    broker.poll_once = Mock(side_effect=poll)
                    def stop(profile, process):
                        self.assertIs(process, child)
                        child.returncode = 0 if natural_exit else -9
                        return {"status": "root-already-exited" if natural_exit else "stopped",
                                "live_owned_tree_verified": not natural_exit, "owned": [123]}
                    require = context.require_verified_termination
                    def verify(profile, receipt):
                        self.assertEqual(receipt, json.loads((f.private / "learner-termination.json").read_text()))
                        require(profile, receipt)
                    with patch("jaxatari_harness.backends.codex.subprocess.Popen", return_value=child) as launch, \
                         patch("jaxatari_harness.backends.codex.time.time", side_effect=lambda: now[0]), \
                         patch.object(context, "stop_owned", side_effect=stop) as stopping, \
                         patch.object(context, "require_verified_termination", side_effect=verify), \
                         patch("jaxatari_harness.backends.codex.stop_group") as group:
                        if natural_exit:
                            with self.assertRaisesRegex(RuntimeError, "closure is unqualified"):
                                backend.run(f.recipe, f.capsule, f.private, broker)
                        else:
                            result = backend.run(f.recipe, f.capsule, f.private, broker)
                            self.assertTrue(result.deadline_reached)
                            self.assertEqual(result.exit_code, -9)
                        stopping.assert_called_once(); group.assert_not_called()
                        options = launch.call_args.kwargs
                        self.assertIs(options["stdout"], subprocess.PIPE)
                        self.assertIs(options["stderr"], subprocess.PIPE)
                        self.assertFalse(options["text"])
                        self.assertNotIn("--ephemeral", launch.call_args.args[0])
                        child.stdin.write.assert_called_once_with(PROMPT.encode())
                        self.assertEqual((f.private / "learner-events.jsonl").read_bytes(), b"tiny native event\n")
                        self.assertEqual((f.private / "learner-stderr.log").read_bytes(), b"tiny stderr\n")
                        capture = json.loads((f.private / "native-capture.json").read_text())
                        self.assertEqual(capture["status"], "drained")
                        self.assertTrue(capture["drain_threads_stopped"])
                        self.assertIsNone(capture["complete_provider_transport"])

    def test_capture_poison_stops_work_and_cleanup_keeps_primary_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            f = self.fixture(directory)
            with self.mocks(f):
                backend = self.backend(f)
                backend.prepare(f.recipe, f.capsule, f.private)
                now = [1_800_000_000.0]
                broker = self.broker(f, now)
                broker.poll_once = Mock()
                child = Mock(pid=123, returncode=None)
                child.poll.return_value = None
                capture = Mock(spec=NativeCapture)
                capture.popen_options.return_value = NativeCapture.popen_options()
                original = OSError("inert native sink failure")
                capture.check.side_effect = original
                capture.close.side_effect = RuntimeError("inert cleanup failure")
                capture.snapshot.return_value = {"status": "failed_prefix_incomplete", "drain_threads_stopped": False}
                with patch("jaxatari_harness.backends.codex.subprocess.Popen", return_value=child), \
                     patch("jaxatari_harness.backends.codex.time.time", side_effect=lambda: now[0]), \
                     patch("jaxatari_harness.foundation_telemetry.NativeCapture", return_value=capture), \
                     patch.object(context, "stop_owned", return_value={"status": "stopped", "live_owned_tree_verified": True}):
                    with self.assertRaises(TelemetryFailure) as failure:
                        backend.run(f.recipe, f.capsule, f.private, broker)
                self.assertIs(failure.exception.original_error, original)
                broker.poll_once.assert_not_called()
                broker.poison_telemetry.assert_called_once_with(original)
                record = json.loads((f.private / "learner-status.json").read_text())
                self.assertEqual(record["error_type"], "TelemetryFailure")
                self.assertIn("cleanup failure", record["cleanup_errors"][0])
                self.assertFalse(record["native_capture"]["drain_threads_stopped"])

    def test_backend_refuses_missing_inspection_or_broker_capability(self):
        with tempfile.TemporaryDirectory() as directory:
            f = self.fixture(directory)
            with self.mocks(f), patch("jaxatari_harness.backends.codex.subprocess.Popen") as launch:
                backend = CodexBackend(f.executable, f.python, [], foundation_config=f.config, instrumentation=f.hooks)
                with self.assertRaisesRegex(ValueError, "pre-reservation"):
                    backend.prepare(f.recipe, f.capsule, f.private)
                self.assertFalse((f.private / "codex-home").exists())
                backend = self.backend(f)
                backend.prepare(f.recipe, f.capsule, f.private)
                with self.assertRaisesRegex(ValueError, "bounded broker telemetry"):
                    backend.run(f.recipe, f.capsule, f.private, SimpleNamespace(deadline=2_000_000_000))
                launch.assert_not_called()

    def test_core_change_after_prepare_refuses_launch(self):
        with tempfile.TemporaryDirectory() as directory:
            f = self.fixture(directory)
            with self.mocks(f):
                backend = self.backend(f)
                backend.prepare(f.recipe, f.capsule, f.private)
                broker = self.broker(f, [1_800_000_000.0])
                f.source.write_text("changed after preparation\n")
                with patch("jaxatari_harness.backends.codex.subprocess.Popen") as launch:
                    with self.assertRaisesRegex(ValueError, "frozen core file changed"):
                        backend.run(f.recipe, f.capsule, f.private, broker)
                    launch.assert_not_called()
                self.assertFalse(json.loads((f.private / "learner-status.json").read_text())["learner_started"])


if __name__ == "__main__":
    unittest.main()
