"""Current named autonomous assembly; inert CLI, synthetic runtime, no registry."""
from contextlib import ExitStack
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from jaxatari_harness import completion
from jaxatari_harness.autonomous import AutonomousRun
from jaxatari_harness.backends import factory, foundation_codex_context as context
from jaxatari_harness.backends import foundation_instrumentation as instrumentation
from jaxatari_harness.backends.codex import CodexBackend
from jaxatari_harness.capsules import export
from jaxatari_harness.execution import execute
from jaxatari_harness.foundation_telemetry import telemetry_contract
from jaxatari_harness.recipes import resolve

from test_current_information import Runtime, Policy, SOURCE


ROOT = Path(__file__).resolve().parents[2]
CURRENT_POLICY = SOURCE + "# current saved submission, different from the evaluated candidate\n"


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pipe(data):
    reader, writer = os.pipe()
    os.write(writer, data)
    os.close(writer)
    return os.fdopen(reader, "rb")


class Evaluator:
    def __init__(self):
        self.calls = []

    def evaluate(self, recipe, policy, seeds, output):
        source = Path(policy.path).read_text()
        if source != CURRENT_POLICY:
            raise AssertionError("final evaluator received an earlier policy")
        self.calls.append((recipe, policy, seeds, output))
        return {"episodes": [dict(seed=seed, status="completed", outcome="game_over",
            **{"return": 7.0}, native_frames=4, decisions=1) for seed in seeds]}


class CurrentAutonomousAssembly(unittest.TestCase):
    def fixture(self, root, arm="scalar"):
        root = Path(root).resolve()
        recipe = resolve(f"paper-autonomous-{arm}-kingkong-v1",
            model="gpt-6.1-sol", reasoning_effort="xhigh")
        profile = recipe.as_dict()["profile"]
        executable, python, auth = root / "codex", root / "python", root / "auth"
        executable.write_bytes(b"inert fixture CLI; never executed")
        executable.chmod(0o700)
        python.write_bytes(b"inert fixture Python; never executed")
        auth.mkdir()
        (auth / "auth.json").write_text("inert fixture authentication")
        # Freeze every real mandatory common-core module and selected asset.
        # This exercises actual closure admission rather than reducing it to a
        # mocked one-file source map. No installed simulator identity is read.
        identity = {"files": {str(path): digest(path) for path in instrumentation._required_paths(profile)},
            "source_commit": "1" * 40, "upstream_commit": profile["upstream_commit"],
            "python": "synthetic runtime identity", "python_sha256": "2" * 64,
            "packages": {}, "limitation": "test closure, not production runtime qualification"}
        config = {**instrumentation.composition_for(profile), "codex_executable": str(executable),
            "learner_auth_home": str(auth), "model": recipe.as_dict()["model"],
            "reasoning_effort": recipe.as_dict()["reasoning_effort"], "core_source_identity": identity}
        hooks = instrumentation.FoundationInstrumentation(profile, core_source_identity=identity)
        public = {"identity": {"selected_path": str(python)}, "cli_options": ["-c", "fixture-sandbox"],
            "environment": {"PATH": "inert-public-python-path"}}
        return SimpleNamespace(**locals())

    def mocks(self, f):
        stack = ExitStack()
        original_sha = context.sha
        stack.enter_context(patch.dict(os.environ, {"HOME": str(f.root), "PATH": "inert-fixture"}, clear=True))
        stack.enter_context(patch.object(context, "sha", side_effect=lambda path:
            context.CLI_SHA256 if Path(path).resolve() == f.executable else original_sha(path)))
        def version(command, **kwargs):
            self.assertEqual(command, [str(f.executable), "--version"])
            return context.CLI_VERSION
        stack.enter_context(patch.object(subprocess, "check_output", side_effect=version))
        stack.enter_context(patch.object(telemetry_contract.shutil, "disk_usage",
            return_value=SimpleNamespace(free=100 * 1024**3)))
        stack.enter_context(patch("jaxatari_harness.backends.codex.learner_runtime.prepare", return_value=f.public))
        stack.enter_context(patch("jaxatari_harness.backends.codex.learner_runtime.python_identity",
            return_value=f.public["identity"]))
        return stack

    def backend(self, f):
        f.config["learner_runtime_identity"] = context.inspect(f.profile, f.config,
            require_auth=True, instrumentation=f.hooks)
        return factory.build_backend(f.recipe, {"backend": "codex", "learner_executable": str(f.executable),
            "python": str(f.python), "foundation_config": f.config}, [ROOT])

    def test_all_current_profiles_resolve_export_and_prepare_real_backend_composition(self):
        for arm in ("blind", "scalar", "trajectory"):
            with self.subTest(arm=arm), tempfile.TemporaryDirectory() as directory:
                f = self.fixture(directory, arm)
                capsule, private = f.root / "capsule", f.root / "private"
                private.mkdir()
                manifest = export(f.recipe, capsule)
                assets = ROOT / "configs/scaffolds/assets" / f.profile["id"]
                self.assertEqual(set(manifest), set(f.profile["capsule"]["public_files"]))
                for name in manifest:
                    self.assertEqual((capsule / name).read_bytes(), (assets / name).read_bytes())
                    self.assertEqual(digest(capsule / name), manifest[name])
                self.assertEqual(f.config["native_frame_budget"], 100000)
                self.assertEqual(f.config["evaluation_max_decisions"], 50000)
                self.assertEqual(f.config["startup_noop_frames"], 0)
                self.assertEqual(f.config["scoring_contract"]["max_decisions"], 50000)
                with self.mocks(f), patch.object(subprocess, "Popen",
                        side_effect=AssertionError("preparation must not start a learner")) as launch:
                    f.hooks.validate_config(f.config)
                    f.hooks.preflight(f.config, private)
                    backend = self.backend(f)
                    self.assertIs(type(backend), CodexBackend)
                    backend.prepare(f.recipe, capsule, private)
                    self.assertIsInstance(backend.instrumentation, instrumentation.FoundationInstrumentation)
                    self.assertEqual(backend._foundation_prepared, f.config)
                    self.assertNotIn("--ephemeral", backend._prepared[4])
                    self.assertEqual(set(path.name for path in (private / "codex-home").iterdir()),
                        {"model-catalog.json", "auth.json"})
                    launch.assert_not_called()
                self.assertFalse((private / "telemetry-v2").exists())

    def test_named_current_profiles_enforce_the_paper_model_and_effort_binding(self):
        for model, effort in (("gpt-6-sol", "xhigh"), ("gpt-6.1-sol", "high")):
            with self.subTest(model=model, effort=effort):
                with self.assertRaises(ValueError):
                    resolve("paper-autonomous-scalar-kingkong-v1", model=model, reasoning_effort=effort)

    def test_current_policy_held_finish_runs_the_actual_autonomous_lifecycle(self):
        with tempfile.TemporaryDirectory() as directory:
            f = self.fixture(directory, "trajectory")
            evaluator = Evaluator()
            with self.mocks(f):
                backend = self.backend(f)
                run = AutonomousRun(f.root / "run", backend, evaluator, (100, 101), runtime=Runtime(),
                    policy_factory=Policy, identity_provider=lambda: deepcopy(f.identity))
                child = Mock(pid=101, returncode=None, stdout=pipe(b"synthetic native stdout\n"),
                    stderr=pipe(b"synthetic native stderr\n"))
                child.poll.side_effect = lambda: child.returncode
                graph = {101: dict(pid=101, parent_pid=1, uid=1000, started_at=[1, 1], state="R"),
                         102: dict(pid=102, parent_pid=101, uid=1000, started_at=[1, 2], state="R")}
                signals = []
                def send(pid, sig):
                    signals.append((pid, sig))
                    if sig == signal.SIGSTOP: graph[pid]["state"] = "T"
                    elif sig == signal.SIGKILL: graph[pid]["state"] = "Z"
                def reap(**kwargs):
                    child.returncode = -signal.SIGKILL
                child.wait.side_effect = reap
                def launch(*args, **kwargs):
                    self.assertEqual(kwargs["cwd"], run.capsule)
                    self.assertEqual(kwargs["env"]["CODEX_HOME"], str(run.private / "codex-home"))
                    (run.capsule / "policy.py").write_text(CURRENT_POLICY)
                    requests = [dict(op="evaluate", source=SOURCE, fold=role, max_decisions=2500)
                        for role in ("validation-a", "validation-b")]
                    requests.append(dict(op="finish", protocol=completion.PROTOCOL,
                        policy_sha256=hashlib.sha256(CURRENT_POLICY.encode()).hexdigest()))
                    for index, request in enumerate(requests, 1):
                        (run.broker.mailbox / "requests" / (format(index, "032x") + ".json")).write_text(json.dumps(request))
                    return child
                with patch.object(subprocess, "Popen", side_effect=launch) as launched, \
                     patch.object(context.process_tree, "process_snapshot", side_effect=lambda: deepcopy(graph)), \
                     patch.object(context.process_tree.os, "getuid", return_value=1000), \
                     patch.object(context.process_tree.os, "kill", side_effect=send):
                    result = execute(f.recipe, run)
                launched.assert_called_once()
                self.assertEqual(result["status"], "completed")
                self.assertEqual(result["learner_status"], "ready_stopped")
                self.assertEqual(result["scoring"]["primary_mean"], 7.0)
                self.assertEqual(run.outcome.exit_code, -signal.SIGKILL)
                self.assertFalse(run.outcome.deadline_reached)
                self.assertEqual((run.frozen / "policy.py").read_text(), CURRENT_POLICY)
                self.assertEqual(len(evaluator.calls), 1)
                self.assertEqual(evaluator.calls[0][2], (100, 101))
                freeze = json.loads((run.frozen / "freeze.json").read_text())
                self.assertEqual(freeze["held_finish"]["state"], "ready-stopped-and-closed")
                self.assertEqual(freeze["held_finish"]["held_request"]["policy_sha256"], run.frozen_policy.sha256)
                self.assertFalse((run.broker.mailbox / "responses" / (format(3, "032x") + ".json")).exists())
                receipt = json.loads((run.private / "learner-termination.json").read_text())
                self.assertTrue(receipt["live_owned_tree_verified"])
                self.assertEqual(signals[:4], [(101, signal.SIGSTOP), (102, signal.SIGSTOP),
                    (102, signal.SIGKILL), (101, signal.SIGKILL)])
                self.assertTrue(backend.native_capture.snapshot()["drain_threads_stopped"])
                self.assertTrue(run.broker_closed)
                self.assertIs(run.telemetry, run.broker.telemetry)
                events = [json.loads(line) for line in (run.private / "telemetry-v2/events.jsonl").read_text().splitlines()]
                kinds = [event["type"] for event in events]
                self.assertLess(kinds.index("learning_finish_held"), kinds.index("broker_closed"))
                self.assertLess(kinds.index("broker_closed"), kinds.index("supervisor_finished"))
                self.assertEqual(len({event["stream_id"] for event in events}), 1)


if __name__ == "__main__":
    unittest.main()
