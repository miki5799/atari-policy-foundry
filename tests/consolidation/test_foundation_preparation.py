"""Foundation reservation/factory attachment in a fresh isolated registry.

Identity, source context inspection and preflight are inert explicit mocks.
Only fixture source/executable bytes and local registry/catalog files are read
or written; no CLI, credentials, provider, SDK, game or installed registry.
"""
from contextlib import ExitStack
import copy
import hashlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from jaxatari_harness import identity, preparation, storage
from jaxatari_harness.backends import factory, foundation_codex_context
from jaxatari_harness.backends.codex import CodexBackend
from jaxatari_harness.backends import foundation_instrumentation
from jaxatari_harness.recipes import ResolvedRecipe, canonical


ROOT = Path(__file__).resolve().parents[2]
SOURCE = "a" * 40


class FoundationPreparation(unittest.TestCase):
    def fixture(self, directory):
        root = Path(directory).resolve()
        local = root / ".local/jaxatari"
        local.mkdir(parents=True)
        runs = root / ".runs"
        runs.mkdir()
        registry = local / "run-registry.json"
        registry.write_text(json.dumps({"next_seed": 100000000, "runs": {}}))
        index = runs / "index.json"
        index.write_text(json.dumps({"schema": "foundry-run-index-v1", "records": []}))
        (local / "run-storage-routing.json").write_text(json.dumps({
            "enabled": True, "closed": False, "cutover": True, "supported_sources": {"core": {"commit": SOURCE}}}))
        executable, python = root / "inert-codex", root / "venv/bin/python"
        executable.write_bytes(b"synthetic fixture CLI, never executed")
        python.parent.mkdir(parents=True)
        python.symlink_to(executable)
        auth_home = root / "empty-fixture-auth-home"
        auth_home.mkdir()
        # No auth file exists: auth/context inspection is explicitly mocked.
        profile = json.loads((ROOT / "configs/scaffolds/foundation-voluntary-journal-frostbite-source-v1.json").read_text())
        recipe = ResolvedRecipe(canonical({"schema_version": 1, "profile": profile,
            "model": "fixture-model", "reasoning_effort": "fixture-effort"}))
        source_identity = {"files": {str(executable): hashlib.sha256(executable.read_bytes()).hexdigest()},
            "upstream_commit": profile["upstream_commit"], "python": "synthetic fixture",
            "python_sha256": "b"*64, "packages": {}, "limitation": "test-only identity, not qualification"}
        learner_identity = {"cli_version": "synthetic inspected version", "cli_path": str(executable),
            "cli_sha256": "c"*64, "model_catalog_sha256": "d"*64,
            "model": "fixture-model", "qualification_sha256": "e"*64}
        return SimpleNamespace(**locals())

    def mocks(self, f):
        stack = ExitStack()
        stack.enter_context(patch.object(preparation, "qualified_source", return_value=(f.root, SOURCE)))
        stack.enter_context(patch.object(storage, "install_root", return_value=f.root))
        f.snapshot = stack.enter_context(patch.object(identity, "snapshot", return_value=f.source_identity))
        f.hooks_class = stack.enter_context(patch.object(foundation_instrumentation,
            "FoundationInstrumentation", autospec=True))
        f.hooks = f.hooks_class.return_value
        f.inspect = stack.enter_context(patch.object(foundation_codex_context, "inspect",
            return_value=f.learner_identity))
        # Catch any accidental widening of the test to real CLI/process work.
        f.process = stack.enter_context(patch("subprocess.Popen", side_effect=AssertionError(
            "Foundation preparation tests must never execute a subprocess")))
        return stack

    def reserve(self, f, **kwargs):
        return preparation.reserve(f.recipe, "foundation-fixture", executable=f.executable,
                                   python=f.python, learner_auth_home=f.auth_home, **kwargs)

    def test_preflight_and_inspection_refusal_preserve_registry_before_seed_allocation(self):
        for gate in ("preflight", "inspect"):
            with self.subTest(gate=gate), tempfile.TemporaryDirectory() as directory:
                f = self.fixture(directory)
                before_registry, before_index = f.registry.read_bytes(), f.index.read_bytes()
                with self.mocks(f), patch.object(storage, "starts_lock", wraps=storage.starts_lock) as lock:
                    selected = f.hooks.preflight if gate == "preflight" else f.inspect
                    selected.side_effect = ValueError("synthetic " + gate + " refusal")
                    with self.assertRaisesRegex(ValueError, gate + " refusal"):
                        self.reserve(f)
                    lock.assert_not_called()
                    if gate == "preflight": f.inspect.assert_not_called()
                    else:
                        f.hooks.preflight.assert_called_once()
                        self.assertTrue(f.inspect.call_args.kwargs["require_auth"])
                        self.assertIs(f.inspect.call_args.kwargs["instrumentation"], f.hooks)
                    f.process.assert_not_called()
                self.assertEqual(f.registry.read_bytes(), before_registry)
                self.assertEqual(f.index.read_bytes(), before_index)
                self.assertFalse((f.runs / "frostbite/foundation-fixture").exists())
                self.assertEqual(list(f.auth_home.iterdir()), [])

    def test_saved_identity_and_composition_reach_actual_shared_codex_backend(self):
        with tempfile.TemporaryDirectory() as directory:
            f = self.fixture(directory)
            with self.mocks(f):
                calls = []
                original_registry = f.registry.read_bytes()
                def preflight(config, private):
                    self.assertEqual(f.registry.read_bytes(), original_registry)
                    self.assertEqual(private, f.runs / "frostbite/foundation-fixture/private")
                    self.assertFalse(private.exists())
                    calls.append(("preflight", copy.deepcopy(config)))
                def inspect(profile, config, *, require_auth, instrumentation):
                    self.assertEqual(f.registry.read_bytes(), original_registry)
                    self.assertEqual(profile, f.profile)
                    self.assertTrue(require_auth)
                    self.assertIs(instrumentation, f.hooks)
                    calls.append(("inspect", copy.deepcopy(config)))
                    return copy.deepcopy(f.learner_identity)
                f.hooks.preflight.side_effect = preflight
                f.inspect.side_effect = inspect
                run = self.reserve(f)
                actual, record = preparation.load_reserved(run)
                self.assertEqual(actual, f.recipe)
                self.assertEqual([kind for kind, _ in calls], ["preflight", "inspect"])
                self.assertNotIn("learner_runtime_identity", calls[0][1])
                self.assertNotIn("learner_runtime_identity", calls[1][1])
                config = record["foundation_config"]
                self.assertEqual({key: config[key] for key in foundation_instrumentation.FIELDS},
                                 f.profile["foundation_contract"])
                self.assertEqual(config["core_source_identity"], {**f.source_identity, "source_commit": SOURCE})
                self.assertEqual(config["learner_runtime_identity"], f.learner_identity)
                self.assertEqual(config["codex_executable"], str(f.executable))
                self.assertEqual(config["learner_auth_home"], str(f.auth_home))
                self.assertEqual(config["model"], "fixture-model")
                self.assertEqual(config["reasoning_effort"], "fixture-effort")
                self.assertEqual(record["python"], str(f.python))
                self.assertEqual(record["python_target"], str(f.executable))
                register = json.loads(f.registry.read_text())
                self.assertEqual(register["runs"]["foundation-fixture"], record)
                self.assertEqual(register["next_seed"], 100000004)
                self.assertEqual(record["evaluation_seeds"], list(range(100000000, 100000004)))
                f.hooks_class.assert_called_once_with(f.profile,
                    core_source_identity={**f.source_identity, "source_commit": SOURCE})
                backend = factory.build_backend(actual, record, [f.root / "private-source"])
                self.assertIs(type(backend), CodexBackend)
                self.assertEqual(backend.foundation_config, config)
                self.assertEqual(backend.executable, f.executable)
                self.assertEqual(backend.python, f.python)
                self.assertEqual(backend.forbidden_paths, (f.root / "private-source",))
                self.assertFalse((run / "private").exists())
                f.process.assert_not_called()

    def test_missing_explicit_auth_selection_refuses_before_identity_or_allocation(self):
        with tempfile.TemporaryDirectory() as directory:
            f = self.fixture(directory)
            before = f.registry.read_bytes()
            with self.mocks(f), patch.object(storage, "starts_lock", wraps=storage.starts_lock) as lock:
                with self.assertRaisesRegex(ValueError, "explicit learner auth home"):
                    preparation.reserve(f.recipe, "foundation-fixture", executable=f.executable, python=f.python)
                f.snapshot.assert_not_called()
                f.hooks_class.assert_not_called()
                f.inspect.assert_not_called()
                lock.assert_not_called()
            self.assertEqual(before, f.registry.read_bytes())

    def test_factory_refuses_absent_or_invalid_foundation_config(self):
        with tempfile.TemporaryDirectory() as directory:
            f = self.fixture(directory)
            reserved = {"backend": "codex", "learner_executable": str(f.executable), "python": str(f.python)}
            for config in (None, [], "synthetic-invalid-config"):
                with self.subTest(config=config):
                    record = {**reserved}
                    if config is not None: record["foundation_config"] = config
                    with patch.object(factory, "CodexBackend", wraps=CodexBackend) as constructor:
                        with self.assertRaisesRegex(ValueError, "Foundation configuration"):
                            factory.build_backend(f.recipe, record, [])
                        constructor.assert_not_called()


if __name__ == "__main__":
    unittest.main()
