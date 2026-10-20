"""Owned close -> metadata -> compression, with no learner/game/registry access."""
import gzip
import hashlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from jaxatari_harness import archival, run_metadata, storage, terminal
from jaxatari_harness.autonomous import LearnerOutcome
from jaxatari_harness.execution import FrozenPolicy
from jaxatari_harness.recipes import resolve


class FixtureRun:
    def __init__(self, directory, reservation, *, learn_error=None, close_error=None):
        self.directory, self.reservation = directory, reservation
        self.learn_error, self.close_error = learn_error, close_error
        self.events = []
        self.budget = {"charged_native_frames": 4, "completed_native_frames": 4}
        self.runtime_identity = {"upstream_commit": "b" * 40, "python": "fixture-only"}
        self.outcome = LearnerOutcome(0, False)

    def prepare(self, recipe):
        self.events.append("prepare")
        self.recipe = recipe
        self.private = self.directory / "private"
        self.private.mkdir()
        (self.private / "history.jsonl").write_bytes(b'{"fixture":"retained original"}\n')

    def learn(self):
        self.events.append("learn")
        if self.learn_error is not None:
            raise self.learn_error

    def freeze(self):
        self.events.append("freeze")
        frozen = self.private / "frozen"
        frozen.mkdir()
        policy = frozen / "policy.py"
        policy.write_bytes(b"class Policy: pass\n")
        digest = hashlib.sha256(policy.read_bytes()).hexdigest()
        manifest = {"format": "single-file", "files": {"policy.py": digest}, "packed_sha256": digest}
        storage.atomic_json(frozen / "policy-manifest.json", manifest)
        storage.atomic_json(frozen / "freeze.json", {"policy_sha256": digest, "policy_manifest": manifest})
        return FrozenPolicy(str(policy), digest, "single-file")

    def evaluate_final(self, policy):
        self.events.append("final")
        return {"status": "completed", "episodes": [{"seed": seed, "return": 0, "status": "completed",
            "outcome": "game_over"} for seed in self.reservation["evaluation_seeds"]]}

    def complete(self, policy, result):
        self.events.append("complete")
        storage.atomic_json(self.private / "result.json", result)
        self.scientific_bytes = (self.private / "result.json").read_bytes()

    def failed(self, phase, error):
        self.events.append("failed:" + phase)
        storage.atomic_json(self.private / "failure.json", {"phase": phase, "error_type": type(error).__name__})

    def close(self):
        self.events.append("close")
        if self.close_error is not None:
            raise self.close_error


class TerminalIntegration(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        (self.root / ".runs").mkdir()
        storage.atomic_json(self.root / ".runs/index.json", {"schema": "foundry-run-index-v1", "records": []})
        root_patch = patch.object(storage, "install_root", return_value=self.root)
        root_patch.start()
        self.addCleanup(root_patch.stop)
        self.recipe = resolve("a2-kingkong-source-v1", model="fixture", reasoning_effort="fixture")
        self.directory = self.root / ".runs/kingkong/terminal-fixture"
        self.directory.mkdir(parents=True)
        self.reservation = {"run_id": self.directory.name, "game": "kingkong", "path": str(self.directory),
            "source_commit": "a" * 40, "recipe_sha256": self.recipe.sha256,
            "evaluation_seeds": list(range(100000000, 100000020))}
        storage.atomic_json(self.directory / "recipe.json", self.recipe.as_dict())
        storage.atomic_json(self.directory / "reservation.json", self.reservation)
        run_metadata.register_prepared(self.recipe, self.reservation, self.directory)

    def report(self):
        return json.loads((self.directory / "terminal-report.json").read_text())

    def test_success_closes_before_metadata_then_lossless_compression(self):
        run = FixtureRun(self.directory, self.reservation)
        metadata, compress = run_metadata.update_terminal, archival.compress_terminal
        def publish(*args, **kwargs):
            self.assertEqual(run.events[-1], "close")
            run.events.append("metadata")
            return metadata(*args, **kwargs)
        def archive(*args, **kwargs):
            self.assertEqual(run.events[-1], "metadata")
            run.events.append("compression")
            return compress(*args, **kwargs)
        with patch.object(run_metadata, "update_terminal", side_effect=publish), patch.object(archival, "compress_terminal", side_effect=archive):
            result = terminal.execute_registered(self.recipe, run, self.reservation)
        self.assertEqual(result["status"], "completed")
        self.assertEqual(run.events[-3:], ["close", "metadata", "compression"])
        history = self.directory / "private/history.jsonl"
        self.assertFalse(history.exists())
        with gzip.open(str(history) + ".gz", "rb") as stream:
            self.assertEqual(stream.read(), b'{"fixture":"retained original"}\n')
        self.assertEqual((self.directory / "private/result.json").read_bytes(), run.scientific_bytes)
        for name in ("config.json", "recipe.json", "reservation.json", "run.json", "private/status.json",
                     "private/run-identity.json", "private/frozen/freeze.json", "private/frozen/policy-manifest.json"):
            self.assertTrue((self.directory / name).is_file(), name)
        report = self.report()
        self.assertEqual(report["compression"]["status"], "completed")
        self.assertTrue(report["lifecycle"]["owned_close_succeeded"])
        row = json.loads((self.root / ".runs/index.json").read_text())["records"][0]
        self.assertEqual(row["storage_state"], "terminal_compressed")
        self.assertEqual(row["current_writer_state"]["value"], "adapter_owned_closed")
        self.assertEqual(row["terminal_report_path"], str(self.directory / "terminal-report.json"))
        self.assertEqual(row["compression"]["status"], "completed")

    def test_lifecycle_failure_preserves_original_exception_and_raw_data(self):
        original = RuntimeError("intentional fixture learn failure")
        run = FixtureRun(self.directory, self.reservation, learn_error=original)
        with patch.object(archival, "compress_terminal") as compress:
            with self.assertRaises(RuntimeError) as raised:
                terminal.execute_registered(self.recipe, run, self.reservation)
            compress.assert_not_called()
        self.assertIs(raised.exception, original)
        self.assertTrue((self.directory / "private/history.jsonl").exists())
        self.assertFalse((self.directory / "private/result.json").exists())
        self.assertEqual(self.report()["compression"]["status"], "skipped")

    def test_close_failure_skips_compression_and_preserves_recorded_science(self):
        original = OSError("intentional owned-close failure")
        run = FixtureRun(self.directory, self.reservation, close_error=original)
        with patch.object(archival, "compress_terminal") as compress:
            with self.assertRaises(OSError) as raised:
                terminal.execute_registered(self.recipe, run, self.reservation)
            compress.assert_not_called()
        self.assertIs(raised.exception, original)
        self.assertEqual((self.directory / "private/result.json").read_bytes(), run.scientific_bytes)
        self.assertTrue((self.directory / "private/history.jsonl").exists())
        self.assertFalse(self.report()["lifecycle"]["owned_close_succeeded"])
        row = json.loads((self.root / ".runs/index.json").read_text())["records"][0]
        self.assertEqual(row["current_writer_state"]["value"], "adapter_owned_close_failed")
        self.assertEqual(row["storage_state"], "terminal_unarchived")

    def test_metadata_failure_is_separate_from_scientific_result(self):
        run = FixtureRun(self.directory, self.reservation)
        with patch.object(run_metadata, "update_terminal", side_effect=ValueError("fixture metadata refusal")), patch.object(archival, "compress_terminal") as compress:
            with self.assertRaises(terminal.TerminalReportingError) as raised:
                terminal.execute_registered(self.recipe, run, self.reservation)
            compress.assert_not_called()
        self.assertEqual(raised.exception.scientific_result["status"], "completed")
        self.assertEqual((self.directory / "private/result.json").read_bytes(), run.scientific_bytes)
        self.assertTrue((self.directory / "private/history.jsonl").exists())
        self.assertEqual(self.report()["metadata"]["status"], "failed")
        self.assertNotIn("failed:complete", run.events)

    def test_catalog_failure_is_reported_after_receipt_without_changing_science(self):
        run = FixtureRun(self.directory, self.reservation)
        with patch.object(run_metadata, "publish_terminal_report", side_effect=OSError("fixture catalog refusal")):
            with self.assertRaises(terminal.TerminalReportingError) as raised:
                terminal.execute_registered(self.recipe,run,self.reservation)
        self.assertEqual(raised.exception.phases, ("catalog",))
        self.assertEqual((self.directory / "private/result.json").read_bytes(), run.scientific_bytes)
        self.assertEqual(self.report()["reporting_status"], "failed")
        self.assertEqual(self.report()["errors"][-1]["phase"], "catalog")

    def test_compression_conflict_retains_original_and_separate_failure_receipt(self):
        run = FixtureRun(self.directory, self.reservation)
        compress = archival.compress_terminal
        def conflicting_archive(directory, **kwargs):
            with gzip.open(Path(directory) / "private/history.jsonl.gz", "wb") as stream:
                stream.write(b"conflicting existing transport")
            return compress(directory, **kwargs)
        with patch.object(archival, "compress_terminal", side_effect=conflicting_archive):
            with self.assertRaises(terminal.TerminalReportingError) as raised:
                terminal.execute_registered(self.recipe, run, self.reservation)
        self.assertEqual(raised.exception.phases, ("compression",))
        self.assertEqual((self.directory / "private/result.json").read_bytes(), run.scientific_bytes)
        self.assertTrue((self.directory / "private/history.jsonl").exists())
        self.assertEqual(self.report()["compression"]["status"], "failed")

    def test_actual_search_adapter_selected_and_missing_through_terminal_and_existing_readers(self):
        # Reuse the controller's deterministic transition/generation doubles;
        # exercise the actual SearchRun/Broker and terminal reader seam here.
        from test_current_search import Generator, FinalEvaluator, Runtime, Policy
        from test_run_metadata import actual_readers
        from jaxatari_harness.controllers.search import SearchRun
        from jaxatari_harness.foundation_storage import storage_contract
        for arm, missing in (("independent", False), ("revision", True)):
            with self.subTest(arm=arm):
                recipe = resolve("current-search-" + arm + "-kingkong-v1",
                    model="gpt-6.1-sol", reasoning_effort="xhigh")
                directory = self.root / ".runs/kingkong" / ("terminal-search-" + arm)
                directory.mkdir()
                starts = {"A": [{"episode_id": "A"+str(i), "seed": 100000000+i} for i in range(2)],
                          "V": [{"episode_id": "V"+str(i), "seed": 100000002+i} for i in range(3)]}
                final = [{"episode_id": "F"+str(i), "seed": 100000005+i} for i in range(2)]
                identity = {"upstream_commit": "b"*40, "python": "synthetic-only"}
                reservation = {"run_id": directory.name, "game": "kingkong", "path": str(directory),
                    "source_commit": "a"*40, "recipe_sha256": recipe.sha256, "python": "synthetic-only",
                    "evaluation_seeds": [row["seed"] for row in final], "panel_starts": starts,
                    "f_starts": final, "core_source_identity": identity,
                    "generation_roots": [str(directory / "generations" / f"slot-{i:02d}") for i in range(1,5)]}
                storage.atomic_json(directory / "recipe.json", recipe.as_dict())
                storage.atomic_json(directory / "reservation.json", reservation)
                run_metadata.register_prepared(recipe, reservation, directory)
                generator, evaluator = Generator(self,directory,all_invalid=missing), FinalEvaluator()
                run = SearchRun(directory,generator,evaluator,reservation=reservation,
                    identity_provider=lambda:dict(identity), policy_factory=Policy, runtime=Runtime())
                with patch.object(storage_contract.shutil, "disk_usage",
                        return_value=SimpleNamespace(free=64*storage_contract.GiB)):
                    result = terminal.execute_registered(recipe,run,reservation)
                receipt = json.loads((directory / "terminal-report.json").read_text())
                status = json.loads((directory / "private/status.json").read_text())
                self.assertTrue(json.loads((directory / "private/closure.json").read_text())["closed"])
                self.assertEqual(status["budget"]["charged_native_frames"], result["prefinal_budget"]["charged_native_frames"])
                self.assertEqual(receipt["compression"]["status"], "skipped" if missing else "completed")
                self.assertFalse((directory / "final").exists())
                provenance = json.loads((directory / "private/run-identity.json").read_bytes())
                self.assertEqual(provenance["runtime_identity_reference"]["path"], str(directory / "reservation.json"))
                self.assertEqual(provenance["runtime_identity_reference"]["json_field"], "core_source_identity")
                self.assertEqual(provenance["runtime_identity_reference"]["sha256"],
                    hashlib.sha256((directory / "reservation.json").read_bytes()).hexdigest())
                result_before = (directory / "private/result.json").read_bytes()
                with actual_readers() as (artifacts, _, _, dashboard):
                    paths, records = artifacts.discover_runs(self.root, [directory.name])
                    self.assertEqual(records[directory.name]["kind"], "controlled_search")
                    data, _ = artifacts.prepare_run(paths[directory.name], self.root, None, "2026-10-20", records[directory.name])
                    self.assertEqual(data["configuration"]["development_folds"], {role:[r["seed"] for r in rows] for role,rows in starts.items()})
                    summaries = dashboard.Dashboard(self.root).payload()["runs"]
                    summary = next(row for row in summaries if row["run_id"] == directory.name)
                    self.assertEqual(summary["state"], "completed_with_limitations" if missing else "completed")
                    if missing:
                        self.assertEqual(status["result_status"], "no_eligible_policy")
                        self.assertEqual(data["policy_availability"], "no-freeze-record")
                        self.assertEqual(data["final_evaluation"]["effective_seeds_without_episode_record"], reservation["evaluation_seeds"])
                        self.assertEqual(evaluator.calls, [])
                    else:
                        self.assertEqual(data["policy_availability"], "verified-frozen-source")
                        self.assertEqual(len(records[directory.name]["selected_policy_references"]), 1)
                        # Refresh an older compact identity using only retained
                        # execution inputs, then restore closure/archive fields
                        # from the existing receipt without re-executing it.
                        compact = {k:v for k,v in provenance.items() if k != "runtime_identity_reference"}
                        storage.atomic_json(directory / "private/run-identity.json", compact)
                        freeze = json.loads((directory / "private/frozen/freeze.json").read_bytes())
                        policy = FrozenPolicy(str(directory / "private/frozen/policy.py"), freeze["policy_sha256"], "single-file")
                        run_metadata.update_terminal(recipe,reservation,directory,policy=policy,result=result,
                            budget=status["budget"],runtime_identity=identity,finished_at=status["finished_at"])
                        refreshed = run_metadata.publish_terminal_report(recipe,reservation,directory,receipt)
                        self.assertEqual(refreshed["storage_state"], "terminal_compressed")
                        self.assertEqual(refreshed["current_writer_state"]["value"], "adapter_owned_closed")
                        refreshed_identity = json.loads((directory / "private/run-identity.json").read_bytes())
                        self.assertEqual(refreshed_identity["runtime_identity_reference"], provenance["runtime_identity_reference"])
                self.assertEqual((directory / "private/result.json").read_bytes(), result_before)


if __name__ == "__main__":
    unittest.main()
