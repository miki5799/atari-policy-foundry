"""Launch contract and owned-group cleanup with no CLI/model execution."""
from hashlib import sha256
import json
import os
from pathlib import Path
import signal
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, call, patch

from jaxatari_harness.backends import CodexBackend
from jaxatari_harness.backends.codex import PROMPT
from jaxatari_harness.recipes import resolve


class CodexLaunch(unittest.TestCase):
    def fixture(self, root):
        root = root.resolve()
        executable, python = root / "pinned-codex", root / "python3.12"
        executable.write_bytes(b"selected CLI bytes")
        python.write_bytes(b"selected interpreter bytes")
        capsule, private = root / "capsule", root / "private"
        capsule.mkdir()
        private.mkdir()
        for name in ("RUN.md", "TOOLS.md"):
            (capsule / name).write_text("{{LEARNING_START_UTC}} {{LEARNING_DEADLINE_UTC}}")
        forbidden = root / "trusted-source.py"
        forbidden.write_text("private source")
        public = {"identity": {"selected_path": str(python), "executable": str(python)},
                  "cli_options": ["-c", 'default_permissions="learning"', "-c", 'tool-profile'],
                  "environment": {"PATH": "capsule-python-path", "PYTHONNOUSERSITE": "1",
                                  "PYTHONDONTWRITEBYTECODE": "1"}}
        backend = CodexBackend(executable, python, [forbidden])
        recipe = resolve("a2-frostbite-source-v1", model="explicit-model", reasoning_effort="xhigh")
        return backend, recipe, capsule, private, public, executable, python, forbidden

    def test_command_environment_exit_deadline_and_error_cleanup(self):
        for mode in ("exit", "deadline", "broker-error"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as temp:
                backend, recipe, capsule, private, public, executable, python, forbidden = self.fixture(Path(temp))
                now = [1_800_000_000.0]
                child = Mock(pid=12345, returncode=None)
                child.poll.side_effect = lambda: child.returncode

                def wait(timeout):
                    if child.returncode is None:
                        child.returncode = -signal.SIGTERM
                    return child.returncode

                child.wait.side_effect = wait
                group = [True]

                def killpg(pid, sig):
                    self.assertEqual(pid, child.pid)
                    if sig == 0 and not group[0]:
                        raise ProcessLookupError()
                    if sig == signal.SIGKILL:
                        group[0] = False

                broker = SimpleNamespace(deadline=now[0] + 7200,
                    status=Mock(return_value={"charged_native_frames": 0}))

                def poll():
                    if mode == "broker-error":
                        raise RuntimeError("broker failed")
                    if mode == "deadline":
                        now[0] = broker.deadline + 1
                    else:
                        child.returncode = 7
                    return True

                broker.poll_once = Mock(side_effect=poll)
                with patch("jaxatari_harness.backends.codex.learner_runtime.prepare", return_value=public) as prepare, \
                     patch("jaxatari_harness.backends.codex.learner_runtime.python_identity", return_value=public["identity"]), \
                     patch("jaxatari_harness.backends.codex.subprocess.Popen", return_value=child) as launch, \
                     patch("jaxatari_harness.backends.codex.os.killpg", side_effect=killpg) as signals, \
                     patch("jaxatari_harness.backends.codex.time.time", side_effect=lambda: now[0]), \
                     patch("jaxatari_harness.backends.codex.time.sleep"), \
                     patch.dict(os.environ, {"KEEP": "value", "CODEX_HOME": "/kept-home",
                         "CODEX_THREAD_ID": "private-thread", "CODEX_APP_PIPE": "private-pipe"}, clear=True):
                    backend.prepare(recipe, capsule, private)
                    prepare.assert_called_once_with(capsule, python, executable, (forbidden,))
                    launch.assert_not_called()
                    if mode == "broker-error":
                        with self.assertRaisesRegex(RuntimeError, "broker failed"):
                            backend.run(recipe, capsule, private, broker)
                    else:
                        outcome = backend.run(recipe, capsule, private, broker)
                        self.assertEqual(outcome.exit_code, 7 if mode == "exit" else -signal.SIGTERM)
                        self.assertEqual(outcome.deadline_reached, mode == "deadline")
                    launch.assert_called_once()
                    command = launch.call_args.args[0]
                    self.assertEqual(command, [str(executable), "exec", "--ignore-user-config", "--ignore-rules",
                        "--ephemeral", "--skip-git-repo-check", "-C", str(capsule),
                        "-c", 'approval_policy="never"', "-c", 'web_search="disabled"',
                        "-c", 'project_doc_max_bytes=0', *public["cli_options"],
                        "-c", 'model="explicit-model"', "-c", 'model_reasoning_effort="xhigh"',
                        "--json", "--output-last-message", str(private / "learner-final.txt"), "-"])
                    options = launch.call_args.kwargs
                    self.assertEqual(options["env"], {"KEEP": "value", "CODEX_HOME": "/kept-home",
                                                      **public["environment"]})
                    self.assertTrue(options["start_new_session"])
                    self.assertEqual(options["cwd"], capsule)
                    self.assertTrue(options["stdout"].closed)
                    self.assertTrue(options["stderr"].closed)
                    child.stdin.write.assert_called_once_with(PROMPT)
                    self.assertTrue(child.stdin.close.called)
                    self.assertIn(call(child.pid, signal.SIGTERM), signals.call_args_list)
                    # The leader can already have exited while tool descendants
                    # still belong to the owned group.
                    self.assertIn(call(child.pid, signal.SIGKILL), signals.call_args_list)
                    self.assertFalse(group[0])
                    self.assertTrue(child.wait.called)
                    with self.assertRaisesRegex(RuntimeError, "prepare is required"):
                        backend.run(recipe, capsule, private, broker)
                record = json.loads((private / "learner-launch.json").read_text())
                self.assertEqual(record["cli_sha256"], sha256(executable.read_bytes()).hexdigest())
                self.assertEqual(record["learner_python"], public)
                self.assertNotIn("{{LEARNING_", (capsule / "RUN.md").read_text())
                if mode == "broker-error":
                    status = json.loads((private / "learner-status.json").read_text())
                    self.assertEqual(status["learner_exit_code"], -signal.SIGTERM)
                    self.assertEqual(status["state"], "failed")

    def test_changed_executable_cannot_launch_prepared_command(self):
        with tempfile.TemporaryDirectory() as temp:
            backend, recipe, capsule, private, public, executable, _, _ = self.fixture(Path(temp))
            with patch("jaxatari_harness.backends.codex.learner_runtime.prepare", return_value=public), \
                 patch("jaxatari_harness.backends.codex.subprocess.Popen") as launch:
                backend.prepare(recipe, capsule, private)
                executable.write_bytes(b"changed CLI bytes")
                broker = SimpleNamespace(deadline=2_000_000_000)
                with self.assertRaisesRegex(RuntimeError, "executable changed"):
                    backend.run(recipe, capsule, private, broker)
                launch.assert_not_called()
                self.assertFalse(json.loads((private / "learner-status.json").read_text())["learner_started"])


if __name__ == "__main__":
    unittest.main()
