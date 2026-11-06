from jaxatari_harness.configuration import method_profile
from jaxatari_harness.resources import asset as resource_asset, text as resource_text
"""Foundation source context/closure parity; mocked CLI, auth and processes."""
from copy import deepcopy
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import signal
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, call, patch

from jaxatari_harness.backends import codex_context, foundation_codex_context as foundation


ROOT = Path(__file__).resolve().parents[2]
PROFILE = "foundation-voluntary-journal-frostbite-source-v1"

PREFIX = "research/jaxatari/scaffolds/"


def profile():
    return method_profile("foundation-voluntary-journal", "frostbite")


@lru_cache(None)
def source(path):
    return subprocess.check_output(["git", "-C", str(ROOT), "show", foundation.SOURCE_COMMIT + ":" + PREFIX + path])


def reference(hooks):
    path = resource_asset(profile(), "trusted/learner_context.py")
    namespace = {"__name__": "pinned_foundation_context_reference", "__file__": str(path)}
    with patch.dict(sys.modules, {"telemetry_contract": hooks}):
        exec(compile(source("common/learner_context.py"), str(path), "exec"), namespace)
    namespace["CATALOG"] = resource_asset(profile(), "trusted/learner-model-catalog.json")
    namespace["QUALIFICATION"] = resource_asset(profile(), "trusted/learner-context-qualification.json")
    return namespace


class FoundationCodexContext(unittest.TestCase):
    def fixture(self, directory):
        root = Path(directory).resolve()
        executable = root / "codex"
        executable.write_bytes(b"synthetic CLI bytes; never executed")
        executable.chmod(0o700)
        private, capsule, auth = (root / name for name in ("private", "capsule", "auth-source"))
        for path in (private, capsule, auth):
            path.mkdir()
        selected = profile()
        config = {**deepcopy(selected["foundation_contract"]), "codex_executable": str(executable),
                  "model": "gpt-6.1-sol", "reasoning_effort": "xhigh", "learner_auth_home": str(auth)}
        parent = {"HOME": "source-keeps-this-home", "CODEX_HOME": str(auth), "CODEX_THREAD_ID": "not-imported",
                  "NODE_REPL_HISTORY": "not-imported", "PATH": "parent-tools", "KEEP": "kept",
                  "OPENAI_API_KEY": "synthetic-api-key"}
        public = {"cli_options": ["-c", 'default_permissions="learning"'],
                  "environment": {"PATH": "isolated-public-python", "PYTHONNOUSERSITE": "1"}}
        real_sha = foundation.sha
        def qualified_sha(path):
            return foundation.CLI_SHA256 if Path(path).resolve() == executable else real_sha(path)
        return selected, config, private, capsule, auth, parent, public, qualified_sha

    def test_context_assets_and_owned_tree_are_exact_pinned_source_bytes(self):
        for local, historical in (
            ("trusted/learner_context.py", "common/learner_context.py"),
            ("trusted/learner-model-catalog.json", "learner-model-catalog.json"),
            ("trusted/learner-context-qualification.json", "learner-context-qualification.json")):
            self.assertEqual(resource_asset(profile(), local).read_bytes(), source(historical))
        self.assertEqual(Path(foundation.process_tree.__file__).read_bytes(), source("common/process_tree.py"))
        self.assertEqual(sha256(source("common/process_tree.py")).hexdigest(), foundation.PROCESS_TREE_SHA256)
        with patch.object(subprocess, "check_output") as cli:
            codex_context.validate_contract(profile())
        cli.assert_not_called()

    def test_inspection_private_context_and_persistent_launch_match_exact_source(self):
        for copy_file in (False, True):
            with self.subTest(auth_file=copy_file), tempfile.TemporaryDirectory() as directory:
                selected, config, private, capsule, auth, parent, public, digest = self.fixture(directory)
                if copy_file:
                    (auth / "auth.json").write_text("synthetic-auth-not-a-credential")
                    parent.pop("OPENAI_API_KEY")
                for filename in ("config.toml", "skills", "plugins", "history.jsonl"):
                    (auth / filename).write_text("do-not-import")
                actual_hooks, original_hooks = Mock(), Mock()
                original = reference(original_hooks)
                original_private = Path(directory).resolve() / "source-private"
                original_private.mkdir()
                original["sha"] = digest
                with patch.object(subprocess, "check_output", return_value=foundation.CLI_VERSION), \
                     patch.object(foundation, "sha", side_effect=digest):
                    identity = foundation.inspect(selected, config, require_auth=True,
                        parent_environment=parent, instrumentation=actual_hooks)
                    self.assertEqual(identity, original["inspect"](config, require_auth=True, parent_environment=parent))
                    config["learner_runtime_identity"] = identity
                    actual = codex_context.prepare(selected, config, private,
                        parent_environment={**parent, 'JAXATARI_INSTALLATION_ROOT': '/private/framework-only'},
                        instrumentation=actual_hooks)
                    expected = original["prepare"](config, original_private, parent_environment=parent)
                    codex_context.validate(actual)
                    command, environment = codex_context.launch(config, capsule, private, public, actual,
                        instrumentation=actual_hooks)
                    expected_launch = original["launch"](config, capsule, private, public, actual)
                expected = json.loads(json.dumps(expected).replace(str(original_private), str(private)))
                self.assertEqual(actual, expected)
                self.assertEqual((command, environment), expected_launch)
                self.assertNotIn("--ephemeral", command)
                self.assertEqual(actual["metadata"]["session_protocol"], foundation.SESSION_PROTOCOL)
                self.assertEqual(actual_hooks.mock_calls, [call.validate_config(config), call.preflight(config, private),
                    call.validate_config(config), call.preflight(config, private, opening_stream=False)])
                self.assertEqual(original_hooks.mock_calls, [call.validate_config(config), call.preflight(config, original_private),
                    call.validate_config(config), call.preflight(config, private, opening_stream=False)])
                home = private / "codex-home"
                self.assertEqual(stat.S_IMODE(home.stat().st_mode), 0o700)
                self.assertEqual(set(path.name for path in home.iterdir()),
                                 {"model-catalog.json"} | ({"auth.json"} if copy_file else set()))
                if copy_file:
                    self.assertEqual(stat.S_IMODE((home / "auth.json").stat().st_mode), 0o600)
                self.assertEqual(environment["HOME"], parent["HOME"])
                self.assertEqual([key for key in environment if key.startswith("CODEX_")], ["CODEX_HOME"])
                self.assertFalse(any(key.startswith("NODE_REPL_") for key in environment))
                metadata = json.dumps(actual["metadata"])
                self.assertNotIn("synthetic-auth-not-a-credential", metadata)
                self.assertNotIn("synthetic-api-key", metadata)

    def test_unqualified_selection_or_missing_telemetry_fails_before_home_creation(self):
        for mode in ("runtime-pin", "qualification-declaration", "version", "cli-hash", "model", "identity", "auth", "hooks", "telemetry"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                selected, config, private, _, _, parent, _, digest = self.fixture(directory)
                hooks = Mock()
                if mode == "runtime-pin":
                    selected["source_runtime_commit"] = "0" * 40
                if mode == "qualification-declaration":
                    selected["learner_context"]["qualification"]["source_commit"] = "0" * 40
                if mode == "model":
                    config["model"] = "unqualified-model"
                if mode == "identity":
                    config["learner_runtime_identity"] = {}
                if mode == "auth":
                    parent.pop("OPENAI_API_KEY")
                if mode == "hooks":
                    hooks = None
                if mode == "telemetry":
                    hooks.preflight.side_effect = ValueError("selected telemetry admission failed")
                with patch.object(subprocess, "check_output", return_value=("wrong-version" if mode == "version" else foundation.CLI_VERSION)), \
                     patch.object(foundation, "sha", side_effect=(foundation.sha if mode == "cli-hash" else digest)):
                    with self.assertRaises(ValueError):
                        codex_context.prepare(selected, config, private,
                            parent_environment=parent, instrumentation=hooks)
                self.assertFalse((private / "codex-home").exists())

    def test_prepared_catalog_or_qualified_cli_drift_is_refused(self):
        for mode in ("catalog", "cli"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                selected, config, private, _, _, parent, _, digest = self.fixture(directory)
                with patch.object(subprocess, "check_output", return_value=foundation.CLI_VERSION), \
                     patch.object(foundation, "sha", side_effect=digest):
                    context = codex_context.prepare(selected, config, private,
                        parent_environment=parent, instrumentation=Mock())
                    if mode == "catalog":
                        (private / "codex-home/model-catalog.json").write_text("changed catalog")
                        with self.assertRaisesRegex(ValueError, "qualified context changed"):
                            codex_context.validate(context)
                if mode == "cli":
                    with self.assertRaisesRegex(ValueError, "qualified context changed"):
                        codex_context.validate(context)

    def test_owned_termination_reuses_source_live_tree_and_rejects_natural_root_exit(self):
        selected = profile()
        child = Mock(pid=101, returncode=None)
        child.poll.return_value = None
        graph = {
            101: {"pid": 101, "parent_pid": 1, "uid": 1000, "started_at": [1, 1], "state": "R"},
            102: {"pid": 102, "parent_pid": 101, "uid": 1000, "started_at": [1, 2], "state": "R"}}
        signals = []
        def send(pid, value):
            signals.append((pid, value))
            if value == signal.SIGSTOP:
                graph[pid]["state"] = "T"
            elif value == signal.SIGKILL:
                graph[pid]["state"] = "Z"
        def reap(**kwargs):
            child.returncode = -signal.SIGKILL
            child.poll.return_value = child.returncode
        child.wait.side_effect = reap
        with patch.object(foundation.process_tree, "process_snapshot", side_effect=lambda: deepcopy(graph)), \
             patch.object(foundation.process_tree.os, "getuid", return_value=1000), \
             patch.object(foundation.process_tree.os, "kill", side_effect=send):
            receipt = foundation.stop_owned(selected, child)
            foundation.require_verified_termination(selected, receipt)
        self.assertEqual(receipt["status"], "stopped")
        self.assertEqual([row["pid"] for row in receipt["owned"]], [101, 102])
        self.assertEqual(signals[:4], [(101, signal.SIGSTOP), (102, signal.SIGSTOP),
                                     (102, signal.SIGKILL), (101, signal.SIGKILL)])
        child.poll.return_value = 0
        with patch.object(foundation.process_tree, "process_snapshot") as snapshot:
            unqualified = foundation.stop_owned(selected, child)
        snapshot.assert_not_called()
        self.assertEqual(unqualified["status"], "root-already-exited")
        with self.assertRaisesRegex(RuntimeError, "freeze/final refused"):
            foundation.require_verified_termination(selected, unqualified)


if __name__ == "__main__":
    unittest.main()
