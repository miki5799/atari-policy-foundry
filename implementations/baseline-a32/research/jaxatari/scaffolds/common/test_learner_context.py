"""Context isolation and launch-contract tests; no CLI/model/game execution."""
import json
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import learner_context as context


class ContextTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source = self.root / "source"
        self.source.mkdir()
        self.private = self.root / "private"
        self.private.mkdir()
        self.config = {"codex_executable": "codex-test", "model": "gpt-6.1-sol",
                       "reasoning_effort": "xhigh", "learner_auth_home": str(self.source)}
        self.version = patch.object(context.subprocess, "check_output", return_value=context.CLI_VERSION)
        self.version.start()
        self.addCleanup(self.version.stop)

    def test_imports_only_auth_and_scrubs_host_runtime(self):
        (self.source / "auth.json").write_text('{"test":"synthetic credential"}')
        (self.source / "config.toml").write_text("inherited = true")
        (self.source / "skills").mkdir()
        (self.source / "plugins").mkdir()
        parent = {"CODEX_HOME": str(self.source), "CODEX_THREAD_ID": "host-thread",
                  "NODE_REPL_PIPE": "host-pipe", "PATH": "/test/bin"}
        prepared = context.prepare(self.config, self.private, parent_environment=parent)
        home = self.private / "codex-home"
        self.assertEqual({p.name for p in home.iterdir()}, {"auth.json", "model-catalog.json"})
        self.assertEqual((home / "auth.json").read_bytes(), (self.source / "auth.json").read_bytes())
        self.assertEqual(home.stat().st_mode & 0o777, 0o700)
        self.assertEqual((home / "auth.json").stat().st_mode & 0o777, 0o600)
        self.assertEqual(prepared["environment"], {"CODEX_HOME": str(home), "PATH": "/test/bin"})
        self.assertNotIn("synthetic credential", json.dumps(prepared["metadata"]))
        self.assertTrue(prepared["metadata"]["auth_file_copied"])
        with self.assertRaises(FileExistsError):
            context.prepare(self.config, self.private, parent_environment=parent)

    def test_requires_pinned_cli_and_supported_model(self):
        with patch.object(context.subprocess, "check_output", return_value="codex-cli 0.161.0"):
            with self.assertRaisesRegex(ValueError, "requires codex-cli"):
                context.prepare(self.config, self.private, copy_auth=False)
        with self.assertRaisesRegex(ValueError, "pinned single-agent"):
            context.prepare(dict(self.config, model="unknown-model"), self.private, copy_auth=False)
        self.assertFalse((self.private / "codex-home").exists())

    def test_pinned_model_records_preserve_original_instructions_and_capabilities(self):
        provenance = json.loads((context.CATALOG.parent / "baseline_a3_2_checks/catalog-provenance.json").read_text())
        catalog = json.loads(context.CATALOG.read_text())
        self.assertEqual(context.sha(context.CATALOG), provenance["model_catalog_sha256"])
        for model in catalog["models"]:
            original = dict(model)
            reference = next(m for m in provenance["models"] if m["model"] == model["slug"])
            self.assertIsNone(original["multi_agent_version"])
            original["multi_agent_version"] = reference["original_multi_agent_version"]
            digest = hashlib.sha256(json.dumps(original, ensure_ascii=False, sort_keys=True,
                                               separators=(",", ":")).encode()).hexdigest()
            self.assertEqual(digest, reference["original_record_sha256"])

    def test_requires_auth_without_copying_other_state(self):
        with self.assertRaisesRegex(ValueError, "Authenticate"):
            context.prepare(self.config, self.private, parent_environment={})
        self.assertFalse((self.private / "codex-home/auth.json").exists())

    def test_launch_preserves_requested_tools_and_python_profile(self):
        prepared = context.prepare(self.config, self.private, parent_environment={"OPENAI_API_KEY": "synthetic"})
        public = {"cli_options": ["-c", 'default_permissions="learning"'],
                  "environment": {"PATH": "/capsule/.python-bin:/usr/bin"}}
        command, environment = context.launch(self.config, self.root / "capsule", self.private, public, prepared)
        disabled = {command[i+1] for i, value in enumerate(command[:-1]) if value == "--disable"}
        self.assertIn("goals", disabled)
        self.assertIn("plugins", disabled)
        self.assertNotIn("sleep_tool", disabled)
        self.assertNotIn("view_image", disabled)
        self.assertNotIn("tools.view_image=false", command)
        self.assertIn("skills.include_instructions=false", command)
        self.assertIn("tools.experimental_request_user_input.enabled=false", command)
        self.assertIn('default_permissions="learning"', command)
        self.assertEqual(environment["PATH"], public["environment"]["PATH"])
        self.assertNotIn("model_instructions_file=", " ".join(command))


if __name__ == "__main__":
    unittest.main()
