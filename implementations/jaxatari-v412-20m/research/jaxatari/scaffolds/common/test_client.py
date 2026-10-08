"""CLI delegates to the public API; no parallel evaluation implementation."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import environment
import lab


class ClientTests(unittest.TestCase):
    def test_evaluate_uses_shared_submission_and_preserves_full_failure_result(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(environment, "CAPSULE", Path(directory).resolve()):
            root = Path(directory)
            (root / "policy.py").write_text("class Policy: pass")
            result = {"status": "failed", "episodes": [{"status": "failed", "error": "x"*10000}]}
            def request(method, **kwargs):
                if method == "submit":
                    self.assertEqual(kwargs["source"], "class Policy: pass")
                    self.assertNotIn("fold", kwargs)
                    self.assertEqual(kwargs["seeds"], [8, 23])
                    return {"job": "test", "policy_sha256": "digest"}
                if method == "result": return result
                raise AssertionError(method)
            output = io.StringIO()
            with patch.object(environment, "request", side_effect=request), \
                 patch("sys.argv", ["lab.py", "evaluate", "--seeds", "8", "23", "--output", "trial.json"]), \
                 contextlib.redirect_stdout(output), self.assertRaises(SystemExit) as error:
                lab.main()
            self.assertEqual(error.exception.code, 1)
            self.assertLess(len(output.getvalue()), 1000)
            self.assertEqual(json.loads((root / "trial.json").read_text())["result"], result)

    def test_probe_composes_restore_and_actions_and_status_uses_same_api(self):
        env = Mock()
        env.actions.side_effect = lambda actions: iter([{"action": a, "reward": 1} for a in actions])
        with patch.object(lab, "Environment") as constructor, patch.object(lab, "status", return_value={"seconds_remaining": 10}):
            constructor.return_value.__enter__.return_value = env
            args = lab.build_parser().parse_args(["probe", "--checkpoint", "cp", "--actions", '[["RIGHT"],[4,3]]'])
            result = lab.run(args)
            self.assertEqual(env.restore.call_count, 2)
            env.restore.assert_called_with("cp")
            self.assertEqual(result["branches"][0][0]["action"], 3)
            self.assertEqual(lab.run(lab.build_parser().parse_args(["status"])), {"seconds_remaining": 10})
            args.actions = "[[99]]"
            with self.assertRaises(ValueError): lab.run(args)
            self.assertEqual(env.restore.call_count, 2)
