"""New core artifacts through the actual retained readers, without execution.

All mutations use TemporaryDirectory. The installed registry is neither opened
nor patched. Main's current exporter/dashboard sources are imported read-only.
"""
from contextlib import contextmanager
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from jaxatari_harness import run_metadata, storage
from jaxatari_harness.execution import FrozenPolicy
from jaxatari_harness.policies.policy_bundle import freeze_policy
from jaxatari_harness.recipes import resolve


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@contextmanager
def actual_readers():
    worktree = Path(__file__).resolve().parents[2]
    common = Path(subprocess.check_output(["git", "-C", str(worktree), "rev-parse",
        "--path-format=absolute", "--git-common-dir"], text=True).strip())
    installation = common.parent
    tools = installation / "tools"
    dashboard = installation.parent / "dashboard-atari-learner/server.py"
    if not (tools / "export_run_artifacts.py").is_file() or not dashboard.is_file():
        raise unittest.SkipTest("The installed result readers/dashboard are not available")
    old = {name: sys.modules.get(name) for name in ("export_run_artifacts", "run_storage")}
    sys.path.insert(0, str(tools))
    try:
        artifacts = load("export_run_artifacts", tools / "export_run_artifacts.py")
        sys.modules["export_run_artifacts"] = artifacts
        yield (artifacts, load("metadata_prepare_results", tools / "prepare_results.py"),
               load("metadata_learning_notes", tools / "export_learning_notes.py"),
               load("metadata_dashboard", dashboard))
    finally:
        sys.path.remove(str(tools))
        for name, value in old.items():
            if value is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = value


class RunMetadata(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        (self.root / ".runs").mkdir()
        storage.atomic_json(self.root / ".runs/index.json", {
            "schema": "foundry-run-index-v1", "records": [], "technical_packages": [], "studies": []})
        self.root_patch = patch.object(storage, "install_root", return_value=self.root)
        self.root_patch.start()
        self.addCleanup(self.root_patch.stop)
        self.recipe = resolve("a2-kingkong-source-v1", model="fixture-model", reasoning_effort="fixture-effort")
        self.directory = self.root / ".runs/kingkong/metadata-fixture"
        self.directory.mkdir(parents=True)
        self.reservation = {"run_id": self.directory.name, "game": "kingkong", "path": str(self.directory),
            "source_commit": "a" * 40, "recipe_sha256": self.recipe.sha256,
            "evaluation_seeds": list(range(100000000, 100000020))}
        storage.atomic_json(self.directory / "recipe.json", self.recipe.as_dict())
        storage.atomic_json(self.directory / "reservation.json", self.reservation)

    def prepared(self):
        return run_metadata.register_prepared(self.recipe, self.reservation, self.directory)

    def frozen(self, bundle=False):
        capsule = self.directory / "capsule"
        capsule.mkdir()
        if bundle:
            source = capsule / "policy"
            source.mkdir()
            (source / "policy.py").write_text("from helper import Action\nclass Policy: pass\n")
            (source / "helper.py").write_text("Action = 0\n")
        else:
            (capsule / "policy.py").write_text("class Policy:\n    def act(self, observation): return 0\n")
        frozen = self.directory / "private/frozen"
        frozen.parent.mkdir()
        manifest = freeze_policy(capsule, frozen, policy_contract="python-bundle" if bundle else "single-file")
        note = frozen / "MODEL.md"
        note.write_bytes(b"Fixture note; no learned claim.\n")
        budget = {"charged_native_frames": 8, "completed_native_frames": 8, "native_frame_budget": 1000000}
        storage.atomic_json(frozen / "freeze.json", {"recipe_sha256": self.recipe.sha256,
            "policy_sha256": manifest["packed_sha256"], "policy_manifest": manifest,
            "learning_budget": budget, "completion": {}, "research_artifact_sha256": {"MODEL.md": sha(note)}})
        return FrozenPolicy(str(frozen / "policy.py"), manifest["packed_sha256"], "python-bundle" if bundle else "single-file"), budget

    def test_actual_readers_get_complete_identity_sources_results_and_notes(self):
        prepared = self.prepared()
        self.assertFalse((self.directory / "private").exists())
        self.assertEqual(prepared["kind"], "research_run")
        self.assertEqual(prepared["source_commit"], "a" * 40)
        inputs_before = {name: (self.directory / name).read_bytes() for name in ("recipe.json", "reservation.json")}
        policy, budget = self.frozen(bundle=True)
        rows = [{"seed": seed, "status": "completed", "return": 0, "native_frames": 4,
                 "outcome": "game_over"} for seed in self.reservation["evaluation_seeds"]]
        result = {"status": "completed", "episodes": rows, "completed_returns_mean": 0,
                  "completed_returns_median": 0, "frozen_policy_unchanged": True}
        storage.atomic_json(self.directory / "private/learner-launch.json", {"started_at": "2026-10-20T09:00:00+00:00"})
        storage.atomic_json(self.directory / "private/learner-status.json", {"finished_at": "2026-10-20T09:00:01+00:00"})
        runtime = {"upstream_commit": "b" * 40, "python": "fixture-python", "files": {"private-source": "c" * 64}}
        storage.atomic_json(self.directory / "private/runtime-before.json", runtime)
        row = run_metadata.update_terminal(self.recipe, self.reservation, self.directory,
            policy=policy, result=result, budget=budget, learner_exit_code=0,
            finished_at="2026-10-20T09:00:02+00:00")
        self.assertEqual(len(row["selected_policy_references"]), 1)
        self.assertEqual(len(row["support_policy_references"]), 2)
        self.assertEqual(row["storage_state"], "terminal_unarchived")
        self.assertEqual(row["current_writer_state"], {"value": "not_attested"})
        for name, expected in inputs_before.items():
            self.assertEqual((self.directory / name).read_bytes(), expected)
        with actual_readers() as (artifacts, results, notes, dashboard):
            paths, records = artifacts.discover_runs(self.root, [self.directory.name])
            self.assertEqual(paths[self.directory.name], self.directory)
            data, _ = artifacts.prepare_run(self.directory, self.root, None, "2026-10-20", records[self.directory.name])
            self.assertEqual(data["policy_availability"], "verified-frozen-source")
            self.assertEqual(len(data["policy_files"]), 2)
            self.assertEqual(data["configuration"]["model"], "fixture-model")
            self.assertEqual(data["configuration"]["evaluation_seeds"], self.reservation["evaluation_seeds"])
            self.assertEqual(data["source_identity"]["commit"], "a" * 40)
            self.assertEqual(data["final_evaluation"]["effective_seeds_without_episode_record"], [])
            prepared_result = results.catalog_row(self.directory, self.root)
            self.assertEqual(prepared_result["configuration"]["reasoning_effort"], "fixture-effort")
            self.assertEqual(prepared_result["learning_frames_charged"], 8)
            _, plans, absent, count = notes.collect(self.root, "2026-10-20", [self.directory.name])
            self.assertEqual((len(plans), absent, count), (1, [], 1))
            self.assertEqual(plans[0][1][0]["registered_freeze_sha256"], sha(self.directory / "private/frozen/MODEL.md"))
            output = self.root / "portable"
            output.mkdir()
            catalog = output / "results/catalog.json"
            storage.atomic_json(catalog, {"snapshot_date": "2026-10-20", "runs": [prepared_result]})
            exported = artifacts.export(self.root, output, catalog, "2026-10-20", [self.directory.name])
            self.assertGreater(exported["files_written"], 0)
            self.assertTrue((output / "results/run-artifacts.json").is_file())
            board = dashboard.Dashboard(self.root, state_dir=self.root / "dashboard-state")
            payload = board.payload()
            summary = next(x for x in payload["runs"] if x["run_id"] == self.directory.name)
            self.assertEqual((summary["model"], summary["reasoning_effort"], summary["evaluation_total"]),
                             ("fixture-model", "fixture-effort", 20))
            detail = board.detail(summary["key"])
            self.assertEqual(detail["state"], "completed")
            self.assertEqual(detail["charged_frames"], 8)
            self.assertTrue(detail["protocol"]["complete"])
            served = {}
            for index, entry in enumerate(detail["artifacts"]):
                response = board.artifact_data(summary["key"], index)
                self.assertIsNotNone(response)
                served[entry["name"]] = response[0]
            self.assertEqual(served["private/frozen/policy.py"], Path(policy.path).read_bytes())
            self.assertIn("private/result.json", served)

    def test_failure_preserves_missingness_and_cannot_rewrite_history_or_inputs(self):
        self.prepared()
        row = run_metadata.update_terminal(self.recipe, self.reservation, self.directory,
            failure={"phase": "learn", "error_type": "FixtureAdmission", "message": "deliberate fixture refusal"},
            finished_at="2026-10-20T09:00:00+00:00")
        self.assertEqual(row["status"]["value"], "failed")
        self.assertIsNone(row["result_path"])
        self.assertEqual(row["selected_policy_references"], [])
        self.assertFalse((self.directory / "private/result.json").exists())
        config = self.directory / "config.json"
        config.write_text('{"historical":"keep exact bytes"}\n')
        before = config.read_bytes()
        with self.assertRaisesRegex(ValueError, "historical or conflicting"):
            self.prepared()
        self.assertEqual(config.read_bytes(), before)
        config.unlink()
        index = json.loads((self.root / ".runs/index.json").read_text())
        index["records"][0]["storage_state"] = "verified_archived"
        storage.atomic_json(self.root / ".runs/index.json", index)
        before = (self.root / ".runs/index.json").read_bytes()
        with self.assertRaisesRegex(ValueError, "Historical records"):
            self.prepared()
        self.assertEqual((self.root / ".runs/index.json").read_bytes(), before)

    def test_changed_policy_and_foreign_owner_fail_before_terminal_publication(self):
        self.prepared()
        policy, budget = self.frozen()
        Path(policy.path).write_bytes(b"changed source")
        before = (self.root / ".runs/index.json").read_bytes()
        with self.assertRaisesRegex(ValueError, "frozen identity"):
            run_metadata.update_terminal(self.recipe, self.reservation, self.directory,
                policy=policy, result={"status": "completed", "episodes": []}, budget=budget)
        self.assertEqual((self.root / ".runs/index.json").read_bytes(), before)
        self.assertFalse((self.directory / "private/result.json").exists())
        self.assertFalse((self.directory / "private/status.json").exists())
        with self.assertRaisesRegex(ValueError, "canonical existing"):
            run_metadata.register_prepared(self.recipe, self.reservation, self.root)

    def test_accepted_owned_stop_stays_complete_in_existing_dashboard(self):
        self.prepared()
        policy, budget = self.frozen()
        result = {"status": "completed", "episodes": [{"seed": s, "status": "completed", "return": 0,
            "outcome": "game_over"} for s in self.reservation["evaluation_seeds"]]}
        run_metadata.update_terminal(self.recipe, self.reservation, self.directory, policy=policy,
            result=result, budget=budget, learner_exit_code=-15,
            completion={"status": "accepted", "completion_reason": "accepted_submission"})
        with actual_readers() as (_, _, _, dashboard):
            summary = dashboard.Dashboard(self.root).payload()["runs"][0]
            self.assertEqual(summary["state"], "completed")
            self.assertEqual(summary["learner_exit_code"], -15)

    def test_verified_held_finish_uses_retained_dashboard_qualified_stop(self):
        self.prepared()
        policy, budget = self.frozen()
        freeze_path = self.directory / "private/frozen/freeze.json"
        freeze = json.loads(freeze_path.read_text())
        proof = {"protocol": "fixture-held-finish-v1", "state": "ready-stopped-and-closed",
            "held_request": {"protocol": "fixture-held-finish-v1", "policy_sha256": policy.sha256,
                             "accounting": budget}, "closed_accounting": budget}
        storage.atomic_json(freeze_path, {**freeze, "held_finish": proof})
        result = {"status": "completed", "episodes": [{"seed": s, "status": "completed", "return": 0,
            "outcome": "game_over"} for s in self.reservation["evaluation_seeds"]]}
        run_metadata.update_terminal(self.recipe, self.reservation, self.directory, policy=policy,
            result=result, budget=budget, learner_exit_code=-15)
        status = json.loads((self.directory / "private/status.json").read_text())
        self.assertEqual(status["completion_source"], "verified-held-finish")
        self.assertEqual(json.loads(freeze_path.read_text())["held_finish"], proof)
        with actual_readers() as (_, _, _, dashboard):
            summary = dashboard.Dashboard(self.root).payload()["runs"][0]
            self.assertEqual(summary["state"], "completed")
            self.assertEqual(summary["learner_exit_code"], -15)

    def test_verified_held_kill_projects_unknown_legacy_exit_and_preserves_native_evidence(self):
        self.prepared()
        policy, budget = self.frozen()
        freeze_path = self.directory / "private/frozen/freeze.json"
        freeze = json.loads(freeze_path.read_bytes())
        # A retained terminal freeze already carries the reader hash alias
        # installed by the original terminal publication.
        freeze["research_artifacts"] = freeze["research_artifact_sha256"]
        proof = {"protocol": "fixture-held-finish-v1", "state": "ready-stopped-and-closed",
            "held_request": {"protocol": "fixture-held-finish-v1", "policy_sha256": policy.sha256,
                             "accounting": budget}, "closed_accounting": budget}
        storage.atomic_json(freeze_path, {**freeze, "held_finish": proof, "learner_exit_code": -9})
        learner_path = self.directory / "private/learner-status.json"
        storage.atomic_json(learner_path, {"learner_exit_code": -9, "deadline_reached": False})
        result_path = self.directory / "private/result.json"
        result = {"status": "completed", "episodes": [{"seed": s, "status": "completed", "return": 0,
            "outcome": "game_over"} for s in self.reservation["evaluation_seeds"]]}
        storage.atomic_json(result_path, result)
        originals = {path: path.read_bytes() for path in (freeze_path, learner_path, result_path)}
        run_metadata.update_terminal(self.recipe, self.reservation, self.directory, policy=policy,
            result=result, budget=budget, learner_exit_code=-9)
        status = json.loads((self.directory / "private/status.json").read_bytes())
        self.assertIsNone(status["learner_exit_code"])
        self.assertEqual(status["native_learner_exit_code"], -9)
        self.assertEqual(status["learner_exit_code_projection"]["reason"], "verified-held-finish-owned-stop")
        self.assertFalse(status["learning_budget_exhausted"])
        for path, original in originals.items():
            self.assertEqual(path.read_bytes(), original)
        with actual_readers() as (_, _, _, dashboard):
            summary = dashboard.Dashboard(self.root).payload()["runs"][0]
            self.assertEqual(summary["state"], "completed")
            self.assertIsNone(summary["learner_exit_code"])
        # The same native exit without the frozen held-finish proof remains a
        # failure in the unchanged dashboard, even with generic accepted text.
        storage.atomic_json(freeze_path, freeze)
        run_metadata.update_terminal(self.recipe, self.reservation, self.directory, policy=policy,
            result=result, budget=budget, learner_exit_code=-9,
            completion={"status": "accepted", "completion_reason": "accepted_submission"})
        status = json.loads((self.directory / "private/status.json").read_bytes())
        self.assertEqual(status["learner_exit_code"], -9)
        self.assertNotIn("learner_exit_code_projection", status)
        self.assertNotIn("completion_source", status)
        with actual_readers() as (_, _, _, dashboard):
            self.assertEqual(dashboard.Dashboard(self.root).payload()["runs"][0]["state"], "failed")


if __name__ == "__main__":
    unittest.main()
