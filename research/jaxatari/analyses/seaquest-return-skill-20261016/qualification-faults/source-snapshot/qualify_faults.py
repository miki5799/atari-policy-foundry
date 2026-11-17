#!/usr/bin/env python3
"""Only three affected metadata cases; never repeats the historical11-case run."""
import contextlib
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import collector
from qualify_pure import CannedRuntime, CannedWorker, PureChecks, transition


class CloseAfterWrite:
    def __init__(self, inner, error, attempted, phase):
        self.inner, self.error, self.attempted, self.phase = inner, error, attempted, phase

    def __getattr__(self, name):
        return getattr(self.inner, name)

    def close(self):
        self.attempted.append(self.phase)
        self.inner.close()
        raise self.error


class TargetedFaults(unittest.TestCase):
    setUp = PureChecks.setUp
    collect = PureChecks.collect
    result = PureChecks.result

    def test_writer_after_effect_leaves_no_successor_authority(self):
        original = OSError("canned error after full result write/close")
        def after_write(path, value):
            collector.write_json(path, value)
            raise original
        terminal = io.StringIO()
        with contextlib.redirect_stderr(terminal), self.assertRaises(OSError) as caught:
            self.collect(CannedRuntime(transition()), result_writer=after_write)
        self.assertIs(caught.exception, original)
        stored = self.result()
        self.assertFalse(stored["next_case_allowed"])
        self.assertEqual(stored["technical_status"], "awaiting_root_commit")
        self.assertEqual(stored["reporting_status"], "pending_write_ack")
        self.assertEqual(stored["bounded_return"], 7)
        fallback = json.loads(terminal.getvalue())["terminal_reporting_failure"]
        self.assertEqual(fallback["technical_status"], "failed")
        self.assertFalse(fallback["leaf_result_write_acknowledged"])
        called = []
        with self.assertRaises(ValueError):
            collector.collect_case(self.binding, {}, 1, self.output,
                                   runtime_factory=lambda _: called.append(True), worker_factory=None, clock=self.clock)
        self.assertFalse(called)
        self._root_receipt_roundtrip_exit_and_result_byte_refusal()

    def test_worker_close_is_technical_cleanup_failure_not_reporting_failure(self):
        original = OSError("canned worker close")
        with self.assertRaises(OSError) as caught:
            self.collect(CannedRuntime(transition()), CannedWorker(original))
        self.assertIs(caught.exception, original)
        result = self.result()
        self.assertEqual(result["technical_status"], "failed")
        self.assertEqual(result["cleanup_status"], "failed")
        self.assertEqual(result["reporting_status"], "pending_write_ack")
        self.assertEqual(result["worker_closure"], "unknown")
        self.assertEqual(result["bounded_return"], 7)
        self.assertTrue(result["return_eligible"])
        self.assertFalse(result["next_case_allowed"])

    def test_runtime_primary_survives_both_implicit_stream_closes(self):
        original = ArithmeticError("canned original runtime step")
        path_open, gzip_open = Path.open, collector.gzip.open
        attempted = []
        def progress_open(path, *args, **kwargs):
            inner = path_open(path, *args, **kwargs)
            return CloseAfterWrite(inner, OSError("canned progress close"), attempted, "progress") if path.name == "progress.jsonl" else inner
        def trace_open(*args, **kwargs):
            return CloseAfterWrite(gzip_open(*args, **kwargs), OSError("canned trace close"), attempted, "trace")
        with patch.object(Path, "open", progress_open), patch.object(collector.gzip, "open", trace_open):
            with self.assertRaises(ArithmeticError) as caught:
                self.collect(CannedRuntime(original))
        self.assertIs(caught.exception, original)
        self.assertEqual(attempted, ["trace", "progress"])
        result = self.result()
        self.assertEqual(result["primary_error"]["phase"], "runtime_step")
        self.assertEqual([e["phase"] for e in result["extra_errors"]], ["trace_close", "progress_close"])
        self.assertEqual(result["technical_status"], "failed")
        self.assertEqual(result["reporting_status"], "failed")
        self.assertEqual(result["cleanup_status"], "failed")
        self.assertEqual(result["confirmed_native_frames"], 0)
        self.assertEqual(result["uncertain_native_frames_upper_bound"], 4)

    def _root_receipt_roundtrip_exit_and_result_byte_refusal(self):
        self.output = self.output / "leaf"
        self.output.mkdir()
        verification = {"source_commit": "synthetic-unallocated", "runtime_manifest_sha256": "a" * 64}
        result = collector.collect_case(self.binding, verification, 0, self.output,
                 runtime_factory=lambda _: CannedRuntime(transition()), worker_factory=lambda _: CannedWorker(), clock=self.clock)
        self.assertTrue(result["leaf_result_write_acknowledged"])
        self.assertFalse(result["next_case_allowed"])
        with collector.gzip.open(self.output / "case-0-original/public_trace.jsonl.gz", "rt") as trace:
            rows = [json.loads(line) for line in trace]
        self.assertEqual(len(rows), 2)
        self.assertIn("initial_observation", rows[0])
        self.assertEqual(rows[1]["transition"]["native_frames"], 2)
        commits = self.output.parent / "synthetic-root-receipts"
        commits.mkdir()
        self.binding["root_case_commit_root"] = str(commits)
        receipt = {"schema": "seaquest-return-case-root-commit-v1", "status": "committed",
                   "contract_id": collector.CONTRACT_ID, **self.binding["cases"][0],
                   "result_sha256": result["result_sha256"], "child_exit_code": 0,
                   "known_worker_closure": True, "leaf_result_write_acknowledged": True,
                   "source_runtime_postcheck_passed": True, **verification,
                   "root_authority_sha256": "1" * 64, "leaf_write_ack_sha256": "2" * 64,
                   "postfreeze_receipt_sha256": "3" * 64}
        path = commits / "case-0-ROOT_COMMIT.json"
        path.write_text(json.dumps(receipt))
        collector.verify_predecessor(self.binding, verification, 0, self.output)
        receipt["child_exit_code"] = 1; path.write_text(json.dumps(receipt))
        with self.assertRaises(ValueError):
            collector.verify_predecessor(self.binding, verification, 0, self.output)
        receipt["child_exit_code"] = 0; path.write_text(json.dumps(receipt))
        actual = self.output / "case-0-original/result.json"
        actual.write_bytes(actual.read_bytes() + b"\n")
        with self.assertRaises(ValueError):
            collector.verify_predecessor(self.binding, verification, 0, self.output)


if __name__ == "__main__":
    if len(sys.argv) != 1:
        raise SystemExit("Only the three pinned affected metadata cases")
    outcome = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(TargetedFaults))
    forbidden = [n for n in sys.modules if n == "jax" or n.startswith("jaxatari") or n in ("policy_process", "policy_worker", "o13_frozen_runtime", "o13_frozen_policy_process")]
    print(json.dumps({"tests": outcome.testsRun, "failures": len(outcome.failures), "errors": len(outcome.errors),
                      "forbidden_implementation_modules_loaded": forbidden, "native_frames": 0,
                      "workers_sdk_auth_registry_models": 0, "scope": "Three affected canned metadata cases including Rootreceipt schema roundtrip; no real authority"}))
    raise SystemExit(not outcome.wasSuccessful() or bool(forbidden))
