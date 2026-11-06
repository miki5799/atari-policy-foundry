from jaxatari_harness.configuration import method_profile
from jaxatari_harness.resources import asset as resource_asset, text as resource_text
"""A3.2 context parity with synthetic auth and mocked CLI/processes only."""
from functools import lru_cache
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from jaxatari_harness.backends.codex import CodexBackend
from jaxatari_harness.backends import codex_context
from jaxatari_harness.recipes import ResolvedRecipe, canonical


ROOT = Path(__file__).resolve().parents[2]
PIN = "5bf7f669a7a6cdc128c3db3031f3c51c844e436e"


def profile():
    return method_profile("a32", "frostbite")


@lru_cache(None)
def reference():
    code = subprocess.check_output(["git", "-C", str(ROOT), "show",
        PIN + ":research/jaxatari/scaffolds/common/learner_context.py"])
    namespace = {"__name__": "pinned_context_reference", "__file__": "unused/learner_context.py"}
    exec(compile(code, "<pinned-a32-context>", "exec"), namespace)
    namespace["CATALOG"] = resource_asset(profile(), "trusted/learner-model-catalog.json")
    return namespace


class A32Context(unittest.TestCase):
    def fixture(self, root):
        root = root.resolve()
        executable, python = root / "codex", root / "python3.12"
        executable.write_bytes(b"synthetic selected CLI")
        python.write_bytes(b"synthetic interpreter")
        capsule, private, auth_home = root / "capsule", root / "private", root / "synthetic-auth-home"
        capsule.mkdir(); private.mkdir(); auth_home.mkdir()
        for name in ("RUN.md", "TOOLS.md"):
            (capsule / name).write_text("{{LEARNING_START_UTC}} {{LEARNING_DEADLINE_UTC}}")
        forbidden = root / "trusted-source"
        forbidden.write_text("coordinator only")
        declared = profile()
        recipe = ResolvedRecipe(canonical({"schema_version": 1, "profile": declared,
            "model": "gpt-6.1-sol", "reasoning_effort": "xhigh"}))
        config = {"codex_executable": str(executable), "model": "gpt-6.1-sol",
                  "reasoning_effort": "xhigh", "learner_auth_home": str(auth_home)}
        public = {"identity": {"selected_path": str(python), "executable": str(python)},
                  "cli_options": ["-c", 'default_permissions="learning"', "-c", "synthetic-profile"],
                  "environment": {"PATH": "public-python-only", "PYTHONNOUSERSITE": "1"}}
        parent = {"CODEX_HOME": str(auth_home), "CODEX_THREAD_ID": "do-not-inherit",
                  "CODEX_APP_PIPE": "do-not-inherit", "NODE_REPL_HISTORY": "do-not-inherit",
                  "PATH": "old-path", "KEEP": "kept", "OPENAI_API_KEY": "synthetic-key-only"}
        return declared, recipe, config, capsule, private, auth_home, executable, python, forbidden, public, parent

    def test_context_and_command_match_pinned_adapter(self):
        source = reference()
        for with_auth in (False, True):
            with self.subTest(synthetic_auth=with_auth), tempfile.TemporaryDirectory() as directory:
                declared, _, config, capsule, private, auth_home, _, _, _, public, parent = self.fixture(Path(directory))
                if with_auth:
                    # This is an inert test fixture, never a real credential file.
                    (auth_home / "auth.json").write_text("synthetic-auth-not-a-credential")
                    parent.pop("OPENAI_API_KEY")
                for name in ("config.toml", "history.jsonl", "skills", "plugins"):
                    (auth_home / name).write_text("must not be imported")
                original_private = Path(directory).resolve() / "source-private"
                original_private.mkdir()
                with patch.object(subprocess, "check_output", return_value="codex-cli 0.160.0\n") as version:
                    actual = codex_context.prepare(declared, config, private,
                        parent_environment={**parent, 'JAXATARI_INSTALLATION_ROOT': '/private/framework-only'})
                    expected = source["prepare"](config, original_private, parent_environment=parent)
                self.assertEqual(version.call_count, 2)
                expected = json.loads(json.dumps(expected).replace(str(original_private), str(private)))
                self.assertEqual(actual, expected)
                self.assertEqual(codex_context.launch(config, capsule, private, public, actual),
                                 source["launch"](config, capsule, private, public, actual))
                home = private / "codex-home"
                self.assertEqual(set(path.name for path in home.iterdir()),
                                 {"model-catalog.json"} | ({"auth.json"} if with_auth else set()))
                self.assertEqual(stat.S_IMODE(home.stat().st_mode), 0o700)
                if with_auth:
                    self.assertEqual(stat.S_IMODE((home / "auth.json").stat().st_mode), 0o600)
                self.assertFalse(any(key.startswith("NODE_REPL_") for key in actual["environment"]))
                self.assertEqual([key for key in actual["environment"] if key.startswith("CODEX_")], ["CODEX_HOME"])
                self.assertNotIn("synthetic-auth-not-a-credential", json.dumps(actual["metadata"]))
                self.assertNotIn("synthetic-key-only", json.dumps(actual["metadata"]))

    def test_bad_version_contract_model_or_asset_blocks_preflight(self):
        reference()  # Load Git source before mocking CLI-only check_output.
        for mode in ("version", "declaration", "model", "asset"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                declared, recipe, config, capsule, private, _, executable, python, forbidden, public, parent = self.fixture(Path(directory))
                value = recipe.as_dict()
                if mode == "declaration":
                    value["profile"]["learner_context"]["model_catalog"]["sha256"] = "0" * 64
                if mode == "model":
                    value["model"] = "not-in-pinned-catalog"
                recipe = ResolvedRecipe(canonical(value))
                backend = CodexBackend(executable, python, [forbidden])
                real_sha = codex_context.sha
                def digest(path):
                    if mode == "asset" and Path(path).name.endswith("learner-model-catalog.json"):
                        return "0" * 64
                    return real_sha(path)
                with patch.dict(os.environ, parent, clear=True), \
                     patch.object(subprocess, "check_output", return_value=(
                         "codex-cli 0.159.2" if mode == "version" else "codex-cli 0.160.0")), \
                     patch.object(codex_context, "sha", side_effect=digest), \
                     patch("jaxatari_harness.backends.codex.learner_runtime.prepare", return_value=public) as preflight, \
                     patch("jaxatari_harness.backends.codex.subprocess.Popen") as launch:
                    with self.assertRaises(ValueError):
                        backend.prepare(recipe, capsule, private)
                    preflight.assert_not_called(); launch.assert_not_called()
                self.assertIsNone(backend._prepared)
                self.assertFalse((private / "codex-home").exists())
                record = json.loads((private / "learner-status.json").read_text())
                self.assertEqual(record["state"], "preflight_failed")
                self.assertFalse(record["learner_started"])

    def test_backend_forwards_private_paths_context_and_detects_catalog_changes(self):
        source = reference()
        for tamper in (False, True):
            with self.subTest(tamper=tamper), tempfile.TemporaryDirectory() as directory:
                declared, recipe, config, capsule, private, auth_home, executable, python, forbidden, public, parent = self.fixture(Path(directory))
                if tamper:
                    (auth_home / "auth.json").write_text("synthetic-auth-not-a-credential")
                backend = CodexBackend(executable, python, [forbidden])
                child = Mock(pid=12345, returncode=0)
                child.poll.return_value = 0
                broker = SimpleNamespace(deadline=time.time() + 7200, status=Mock(return_value={}))
                with patch.dict(os.environ, parent, clear=True), \
                     patch.object(subprocess, "check_output", return_value="codex-cli 0.160.0"), \
                     patch("jaxatari_harness.backends.codex.learner_runtime.prepare", return_value=public) as preflight, \
                     patch("jaxatari_harness.backends.codex.learner_runtime.python_identity", return_value=public["identity"]), \
                     patch("jaxatari_harness.backends.codex.subprocess.Popen", return_value=child) as launch, \
                     patch("jaxatari_harness.backends.codex.stop_group"):
                    backend.prepare(recipe, capsule, private)
                    home = private / "codex-home"
                    denied = (forbidden, home / "model-catalog.json") + ((home / "auth.json",) if tamper else ())
                    preflight.assert_called_once_with(capsule, python, executable, denied)
                    launch.assert_not_called()
                    context = backend._prepared[-1]
                    expected_command, expected_environment = source["launch"](config, capsule, private, public, context)
                    if tamper:
                        (home / "model-catalog.json").write_text("changed context")
                        with self.assertRaisesRegex(ValueError, "model catalog changed"):
                            backend.run(recipe, capsule, private, broker)
                        launch.assert_not_called()
                    else:
                        outcome = backend.run(recipe, capsule, private, broker)
                        self.assertEqual(outcome.exit_code, 0)
                        self.assertEqual(launch.call_args.args[0], expected_command)
                        self.assertEqual(launch.call_args.kwargs["env"], expected_environment)
                        record = json.loads((private / "learner-launch.json").read_text())
                        self.assertEqual(record["learner_context"], context["metadata"])
                        self.assertNotIn("synthetic-key-only", json.dumps(record))
                        self.assertEqual(json.loads((private / "learner-context.json").read_text()), context["metadata"])


if __name__ == "__main__":
    unittest.main()
