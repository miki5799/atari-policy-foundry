"""Synthetic checks for background launch, usage reporting, and dashboard opening."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from jaxatari_harness import configuration, dashboard, launcher, terminal, usage


class _DummyRun:
    def __init__(self, directory, result=None):
        self.directory = Path(directory)
        self._result = result or {"status": "completed", "policy": None}
        self.outcome = None
        self.budget = None
        self.state = {}
        self.runtime_identity = None
        self.completion_evidence = None

    def prepare(self, recipe):
        pass

    def learn(self):
        pass

    def freeze(self):
        return None

    def learning_result(self, policy):
        return self._result

    def complete(self, policy, result):
        pass

    def failed(self, phase, error):
        pass

    def close(self):
        pass


class LaunchUsageDashboardTests(unittest.TestCase):
    def test_recipe_rejects_operational_fields(self):
        with self.assertRaises(ValueError):
            configuration.compile_run({
                "game": "seaquest",
                "backend": "codex",
                "background": True,
            })

    def test_usage_report_cached_context_tier_and_missing_usage(self):
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp) / "run-1"
            private = run_dir / "private"
            private.mkdir(parents=True)
            (run_dir / "config.json").write_text(json.dumps({
                "run_id": "run-1",
                "backend": "codex",
                "model": "gpt-6.1-sol",
            }))
            events = [
                {"type": "turn.started"},
                {"type": "turn.completed", "usage": {
                    "input_tokens": 1000,
                    "cached_input_tokens": 400,
                    "output_tokens": 200,
                    "reasoning_output_tokens": 50,
                    "total_tokens": 1200,
                }},
                {"type": "turn.started"},
                {"type": "turn.completed", "usage": {
                    "input_tokens": 300_000,
                    "cached_input_tokens": 100_000,
                    "output_tokens": 1000,
                }},
                {"type": "turn.started"},
                {"type": "turn.completed"},
            ]
            lines = "\n".join(json.dumps(row) for row in events) + '\n{"type":"turn.started"'
            (private / "learner-events.jsonl").write_text(lines)

            live = usage.build_usage_report(run_dir, live=True)
            self.assertTrue(live["live"])
            self.assertEqual(live["requests_total"], 3)
            self.assertEqual(live["requests_with_usage"], 2)
            self.assertEqual(live["requests_missing_usage"], 1)
            self.assertEqual(live["missing_usage_requests"][0]["request_ref"], "turn:line-6")

            sums = live["reported_token_sums"]
            self.assertEqual(sums["input_tokens"], 301_000)
            self.assertEqual(sums["cached_input_tokens"], 100_400)
            self.assertEqual(sums["uncached_input_tokens"], 200_600)
            self.assertEqual(sums["output_tokens"], 1200)
            self.assertEqual(sums["reasoning_output_tokens"], 50)
            self.assertIsNone(sums["cache_write_input_tokens"])

            cost = live["api_equivalent_usd"]
            self.assertEqual(cost["priced_requests"], 2)
            self.assertEqual(cost["unpriced_requests"], 1)
            self.assertEqual(cost["context_tier_applied_requests"], 1)
            self.assertEqual(cost["lower"], cost["upper"])
            # Request 1: (2*600 + 0.1*400 + 10*200)/1e6 = 0.00324
            # Request 2 (>272k): ((2*200000 + 0.1*100000)*2 + 10*1000*1.5)/1e6 = 0.835
            self.assertAlmostEqual(cost["lower"], 0.83824, places=6)
            self.assertIn("distinct from account allowance", cost["scope"])

    def test_custom_transcript_and_terminal_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp) / "run-2"
            private = run_dir / "private"
            private.mkdir(parents=True)
            (run_dir / "config.json").write_text(json.dumps({
                "run_id": "run-2",
                "backend": "custom",
                "model": "unknown-model",
            }))
            (private / "custom-transcript.jsonl").write_text("\n".join([
                json.dumps({"kind": "model_request", "attempt": 1}),
                json.dumps({"kind": "model_exchange", "attempt": 1, "usage": {
                    "origin": "transport_reported",
                    "metrics": {"input_tokens": 500, "output_tokens": 100},
                }}),
                json.dumps({"kind": "model_request", "attempt": 2}),
            ]) + "\n")

            class _FakeRecipe:
                sha256 = "0" * 64
                contract = {"model": "unknown-model", "backend": "custom"}

            run = _DummyRun(run_dir)
            with patch.object(terminal, "execute", return_value={"status": "completed"}), \
                 patch.object(terminal.run_metadata, "update_terminal"), \
                 patch.object(terminal.run_metadata, "publish_terminal_report"), \
                 patch.object(terminal.archival, "remove_owned_credentials", return_value=[]):
                terminal.execute_registered(_FakeRecipe(), run, {"run_id": "run-2"})

            written = json.loads((run_dir / "usage.json").read_text())
            self.assertFalse(written["live"])
            self.assertEqual(written["requests_total"], 2)
            self.assertEqual(written["requests_with_usage"], 1)
            self.assertEqual(written["requests_missing_usage"], 1)
            self.assertEqual(written["api_equivalent_usd"]["pricing_status"], "unpriced_model")
            report = json.loads((run_dir / "terminal-report.json").read_text())
            self.assertEqual(report["usage"]["status"], "completed")

    def _setup_catalog(self, root, run_id, run_dir):
        (root / ".runs").mkdir(parents=True, exist_ok=True)
        (root / ".local/jaxatari").mkdir(parents=True, exist_ok=True)
        (root / ".runs/index.json").write_text(json.dumps({
            "schema": "foundry-run-index-v1",
            "records": [{
                "run_id": run_id,
                "catalog_id": f"cat-{run_id}",
                "current_path": str(run_dir),
            }],
        }))

    def test_dashboard_reuse_cold_start_and_failure_nonblocking(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_dir = root / ".runs/seaquest/r1"
            run_dir.mkdir(parents=True)
            self._setup_catalog(root, "r1", run_dir)
            url = "http://127.0.0.1:18765"
            (root / ".local/jaxatari/operations.json").write_text(json.dumps({"dashboard_url": url}))

            # Reuse path: dashboard already reachable.
            opened = []
            with patch.object(dashboard, "_is_reachable", return_value=True):
                dashboard.open_run_dashboard("r1", directory=run_dir, repository=root,
                                             wait=True, opener=lambda u: opened.append(u) or True)
            self.assertEqual(opened, [f"{url}/?run=cat-r1"])

            # Cold start path: initially unreachable, becomes reachable after starter runs.
            run_dir2 = root / ".runs/seaquest/r2"
            run_dir2.mkdir(parents=True)
            self._setup_catalog(root, "r2", run_dir2)
            started = []
            probes = iter([False, False, True])

            opened2 = []
            with patch.object(dashboard, "_is_reachable", side_effect=lambda *_a, **_kw: next(probes, True)):
                dashboard.open_run_dashboard("r2", directory=run_dir2, repository=root,
                                             wait=True, timeout_seconds=2.0,
                                             opener=lambda u: opened2.append(u) or True,
                                             starter=lambda _r, _repo: started.append(True))
            self.assertEqual(len(started), 1)
            self.assertEqual(opened2, [f"{url}/?run=cat-r2"])

            # Failed open must log a warning and never raise.
            def failing_opener(_u):
                raise RuntimeError("browser unavailable")

            with self.assertLogs(dashboard.logger, level="WARNING"):
                dashboard.open_run_dashboard("missing-run", directory=run_dir, repository=root,
                                             wait=True, opener=failing_opener)

    def test_background_launch_and_status_lifecycle(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_dir = root / ".runs/seaquest/bg-1"
            run_dir.mkdir(parents=True)
            (run_dir / "reservation.json").write_text(json.dumps({"run_id": "bg-1"}))

            # Create a tiny stub tools/run.py that sleeps briefly and writes terminal-report.json.
            tools_dir = root / "tools"
            tools_dir.mkdir()
            (tools_dir / "run.py").write_text(
                "import json, sys, time\n"
                "from pathlib import Path\n"
                "d = Path(sys.argv[2])\n"
                "time.sleep(0.6)\n"
                "(d / 'terminal-report.json').write_text(json.dumps({"
                "'lifecycle': {'status': 'completed'},"
                "'scientific_result': {'recorded_status': 'completed'}"
                "}))\n"
            )
            future = (datetime.now(timezone.utc) + timedelta(seconds=0.3)).isoformat()
            info = launcher.launch_background(run_dir, start_at=future, repository=root)
            self.assertEqual(info["run_id"], "bg-1")
            self.assertEqual(info["state"], "scheduled")
            self.assertTrue(info["log_path"].endswith("launcher.log"))

            st_initial = launcher.run_status(run_dir)
            self.assertEqual(st_initial["state"], "scheduled")

            # Wait for the detached child to finish.
            deadline = datetime.now(timezone.utc) + timedelta(seconds=5)
            while datetime.now(timezone.utc) < deadline:
                st = launcher.run_status(run_dir)
                if st["state"] == "finished":
                    break
                threading.Event().wait(0.1)
            self.assertEqual(st["state"], "finished")
            self.assertEqual(st["lifecycle_status"], "completed")


if __name__ == "__main__":
    unittest.main()
