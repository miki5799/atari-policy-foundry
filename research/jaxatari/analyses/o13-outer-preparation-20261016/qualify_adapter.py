"""Five proposed metadata groups only; requires separate Root authorization.

No actual Popen/OS/worker/CLI/Runtime/model/auth/Registry or real authority.
All files below are temporary self-written synthetic fixtures, not run claims.
"""
import ast
import copy
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import outer_adapter as adapter


class AdapterChecks(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="o13-adapter-metadata-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()

    def context(self):
        case = {"index": 0, "pair": 0, "mode": "original", "seed": 100001796}
        verification = {"source_commit": adapter.COLLECTOR_COMMIT, "runtime_manifest_sha256": "a" * 64}
        outer_root, commits, source, output = [self.root / name for name in ("outer", "root-commits", "source", "leaf")]
        for path in (outer_root, commits, source, output):
            path.mkdir()
        context = {"binding": {"cases": [case], "output_root": str(output), "series_deadline_unix": 1000},
                   "verification": verification, "collector": types.SimpleNamespace(CONTRACT_ID="seaquest-return-skill-v1"),
                   "authority_sha256": "b" * 64, "outer_root": outer_root, "commits": commits, "source": source,
                   "invocation": self.root / "synthetic-not-executable-python",
                   "freeze": {"binary_resolved_pin": {"path": "synthetic-only", "sha256": "d" * 64}},
                   "authority": {"installation_root": "synthetic-no-runtime"},
                   "inputs": {name: ({}, b"{}", self.root / name) for name in ("binding", "reservation", "runtime_freeze")}}
        result = {"contract_id": "seaquest-return-skill-v1", **case, "primary_error": None, "extra_errors": [],
                  "technical_status": "awaiting_root_commit", "reporting_status": "pending_write_ack",
                  "cleanup_status": "complete", "gameplay_status": "completed",
                  "worker_closure": "selected_worker_close_wait_returned", "return_eligible": True,
                  "next_case_allowed": False, "verification": verification, "confirmed_native_frames": 2,
                  "decisions": 1, "bounded_return": 7, "observed_prefix_return": 7, "pending_effect": None,
                  "uncertain_native_frames_upper_bound": 0, "episode_end": "game_over"}
        raw = json.dumps(result).encode()
        ack = {**result, "reporting_status": "complete", "leaf_result_write_acknowledged": True,
               "result_sha256": adapter.digest(raw)}
        outer = {"status": "exited", "evaluator_exit_code": 0, "deadline_reached": False,
                 "known_process_group_empty": True, "remaining_live_process_group_members": [],
                 "hardkill_performed": False, "elapsed_seconds": .2}
        return context, result, raw, ack, outer

    def test_exact_functions_and_original_series_admission(self):
        supervise = adapter.load_supervise(1000)
        original = ast.parse((HERE / "qualified/outer_supervisor.py.txt").read_bytes())
        expected = {node.name: node for node in original.body if isinstance(node, ast.FunctionDef)}
        for name in ("write", "write_result", "group_members", "supervise"):
            self.assertEqual(supervise.__globals__[name].__code__.co_firstlineno, expected[name].lineno)
        called = []
        popen = supervise.__globals__["subprocess"].Popen
        with patch.object(adapter.time, "time", return_value=881), patch.object(adapter.subprocess, "Popen", side_effect=lambda *a, **k: called.append(True)):
            with self.assertRaises(TimeoutError):
                popen(["never-executed"])
            # Execute the unchanged supervise body through argument evaluation
            # and the guarded mocked-Popen entrance, not only the proxy itself.
            with self.assertRaises(TimeoutError):
                supervise(["never-executed"], self.root / "synthetic-supervise",
                          {"source_root": str(self.root), "installation_root": str(self.root)})
        self.assertFalse(called)
        with patch.object(adapter.time, "time", return_value=880), patch.object(adapter.subprocess, "Popen", return_value="synthetic"):
            self.assertEqual(popen(["never-executed"]), "synthetic")

    def test_synthetic_loading_fullset_bytes_and_actual_alias(self):
        package = self.root / "package"; package.mkdir()
        data = package / "data.bin"; data.write_bytes(b"selected-data")
        binary = self.root / "binary"; binary.write_bytes(b"not-an-executable")
        venv = self.root / "venv"; (venv / "bin").mkdir(parents=True)
        invocation = venv / "bin/python"; invocation.symlink_to(binary)
        cfg = venv / "pyvenv.cfg"; cfg.write_bytes(b"synthetic-only")
        external = self.root / "external"; external.write_bytes(b"library-bytes")
        alias = self.root / "load-alias"; alias.symlink_to(external)
        snapshot = {"roots": [str(package)], "files": {str(data): adapter.file_seal(data)},
                    "file_count": 1, "logical_bytes": len(data.read_bytes()), "python": str(binary)}
        snapshot_path = self.root / "snapshot.json"; snapshot_path.write_text(json.dumps(snapshot))
        closure = {"snapshot_sha256": adapter.digest(snapshot_path.read_bytes()),
                   "status": "resolved-static-load-command-closure", "unresolved_dependencies": [],
                   "unexpanded_rpaths": [], "tool_or_parser_errors": [], "snapshot_mismatches": [],
                   "external_files": {str(external): adapter.file_seal(external)["sha256"]},
                   "external_load_paths": {str(alias): {"resolved": str(external), "sha256": adapter.file_seal(alias)["sha256"]}}}
        closure_path = self.root / "closure.json"; closure_path.write_text(json.dumps(closure))
        freeze = {"package_asset_snapshot": {"record_path": str(snapshot_path), "record_sha256": adapter.digest(snapshot_path.read_bytes())},
                  "external_library_closure": {"record_path": str(closure_path), "record_sha256": adapter.digest(closure_path.read_bytes()),
                                               "external_files": closure["external_files"], "external_load_paths": closure["external_load_paths"]},
                  "package_root_resolutions": {str(package): str(package)}, "package_directory_aliases": {},
                  "files": {str(p): adapter.file_seal(p)["sha256"] for p in (data, binary, invocation, cfg, external, alias)},
                  "executable_invocation": str(invocation), "binary_resolved_pin": {"path": str(binary), "sha256": adapter.file_seal(binary)["sha256"]}}
        helper = adapter.load_loading_helper()
        freeze["loading_manifest"] = {"files": dict(freeze["files"]), **helper.tree_snapshot({"selected": package})}
        self.assertEqual(adapter.loading_gate(freeze)["status"], "passed")
        added = package / "new-file"; added.write_bytes(b"new")
        with self.assertRaises(ValueError): adapter.loading_gate(freeze)
        added.unlink()
        data.write_bytes(b"different")
        with self.assertRaises(ValueError): adapter.loading_gate(freeze)
        data.write_bytes(b"selected-data")
        other = self.root / "equal-byte-other"; other.write_bytes(external.read_bytes())
        alias.unlink(); alias.symlink_to(other)
        with self.assertRaises(ValueError): adapter.loading_gate(freeze)
        alias.unlink(); alias.symlink_to(external)
        file_alias = package / "new_importable.py"; file_alias.symlink_to(data)
        self.assertEqual(adapter.resolved_set([package]), {str(data)})
        with self.assertRaises(ValueError): adapter.loading_gate(freeze)
        file_alias.unlink()
        actual_seal = adapter.file_seal
        injected = []
        def add_file_alias_during_own_hash(path):
            if Path(path) == data and not injected:
                file_alias.symlink_to(data)
                injected.append(True)
            return actual_seal(path)
        with patch.object(adapter, "file_seal", side_effect=add_file_alias_during_own_hash):
            with self.assertRaises(ValueError): adapter.loading_gate(freeze)
        self.assertEqual(injected, [True])
        file_alias.unlink()
        directory_alias = package / "directory-alias"; directory_alias.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(ValueError): adapter.loading_gate(freeze)
        directory_alias.unlink()
        bad = copy.deepcopy(freeze); bad["files"].pop(str(cfg)); bad["loading_manifest"]["files"].pop(str(cfg))
        with self.assertRaises(ValueError): adapter.loading_gate(bad)
        self.assertEqual(adapter.loading_gate(freeze)["status"], "passed")

    def test_exit_closure_ack_exact_result_and_bounded_endpoint_predicate(self):
        context, result, raw, ack, outer = self.context()
        invoke = lambda o, a, r, b: adapter.completion_record(context, 0, o, a, r, b, json.dumps(a).encode(), "c" * 64)
        self.assertEqual(invoke(outer, ack, result, raw)["result_sha256"], adapter.digest(raw))
        for key, value in (("evaluator_exit_code", 1), ("known_process_group_empty", False), ("deadline_reached", True)):
            bad = {**outer, key: value}
            with self.assertRaises(ValueError): invoke(bad, ack, result, raw)
        for bad in ({**ack, "leaf_result_write_acknowledged": False}, {**ack, "bounded_return": 9}):
            with self.assertRaises(ValueError): invoke(outer, bad, result, raw)
        with self.assertRaises(ValueError): invoke(outer, ack, result, raw + b"\n")
        for changes in ({"extra_errors": [{"phase": "worker_close"}]}, {"pending_effect": {"maximum": 4}},
                        {"uncertain_native_frames_upper_bound": 4}, {"episode_end": "decision_guard"}):
            bad = {**result, **changes}; badraw = json.dumps(bad).encode()
            badack = {**bad, "reporting_status": "complete", "leaf_result_write_acknowledged": True, "result_sha256": adapter.digest(badraw)}
            with self.assertRaises(ValueError): invoke(outer, badack, bad, badraw)

    def test_original_supervision_error_survives_postfreeze_error(self):
        context, *_ = self.context()
        primary = ArithmeticError("synthetic primary, no child")
        def supervise(*args, **kwargs): raise primary
        with patch.object(adapter, "full_gate", side_effect=[{"status": "passed"}, OSError("synthetic postfreeze")]), \
                patch.object(adapter, "load_supervise", return_value=supervise):
            with self.assertRaises(ArithmeticError) as caught: adapter.run_case(context, 0)
        self.assertIs(caught.exception, primary)
        self.assertTrue(any("Postfreeze" in note for note in primary.__notes__))
        self.assertFalse(list(context["commits"].iterdir()))
        self.assertFalse(list(context["outer_root"].glob("*CANDIDATE*")))

    def test_candidate_is_not_authority_and_existing_attempt_cannot_repeat(self):
        context, result, raw, ack, outer = self.context()
        calls = []
        def supervise(command, directory, identity):
            calls.append(command)
            directory.mkdir()
            leaf = Path(context["binding"]["output_root"]) / "case-0-original"; leaf.mkdir()
            (leaf / "result.json").write_bytes(raw)
            (directory / "stdout.txt").write_text(json.dumps(ack))
            (directory / "outer-result.json").write_text(json.dumps(outer))
            return outer
        with patch.object(adapter, "full_gate", return_value={"status": "passed"}), \
                patch.object(adapter, "load_supervise", return_value=supervise):
            returned = adapter.run_case(context, 0)
            self.assertFalse(returned["real_root_commit_created"])
            candidate, raw_candidate = adapter.read_json(returned["candidate_path"])
            self.assertEqual(adapter.digest(raw_candidate), returned["candidate_sha256"])
            self.assertEqual(candidate["status"], "awaiting-external-root-exit-ack")
            self.assertFalse(list(context["commits"].iterdir()))
            with self.assertRaises(FileExistsError): adapter.run_case(context, 0)
        self.assertEqual(len(calls), 1)


if __name__ == "__main__":
    if len(sys.argv) != 1:
        raise SystemExit("Only the five proposed pinned metadata groups")
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(AdapterChecks))
    forbidden = [name for name in sys.modules if name == "jax" or name.startswith("jaxatari") or name in ("policy_process", "policy_worker")]
    print(json.dumps({"tests": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
                      "forbidden_implementation_modules_loaded": forbidden, "native_frames": 0,
                      "actual_popen_kernel_worker_cli_sdk_model_auth_registry_authority": 0,
                      "scope": "Five synthetic metadata groups only, no real Root authority or execution"}))
    raise SystemExit(not result.wasSuccessful() or bool(forbidden))
