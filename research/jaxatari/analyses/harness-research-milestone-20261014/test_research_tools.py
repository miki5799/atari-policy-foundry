"""New offline safety/statistical tests; no historical runtime suite or frames."""
import json
from pathlib import Path
import tempfile
import unittest

import analyze_inventory
import scoring_diagnosis
import seed_diagnosis
import seaquest_motion_audit
import study_tools


class FakePublicEnvironment:
    """Late seed effect; transport labels differ even before physical divergence."""
    steps = 0

    def reset(self, seed, max_decisions):
        self.seed = seed
        self.index = 0
        self.limit = max_decisions
        self.done = False
        return {"position": 0, "seed": seed, "history": str(id(self))}

    def step(self, action):
        type(self).steps += 1
        self.index += 1
        self.done = self.index >= self.limit
        return {"observation": {"position": self.seed if self.index >= 3 else 0},
                "reward": 1, "native_frames": 4, "terminated": False,
                "truncated": self.done, "termination_reason": "decision_guard" if self.done else None}

    def close(self):
        pass


class ResearchToolsTest(unittest.TestCase):
    def test_learner_not_episode_count_is_uncertainty_unit(self):
        x = analyze_inventory.learner_uncertainty([100, 150, 200])
        self.assertEqual(x["n"], 3)
        self.assertEqual(len(x["leave_one_learner_out_means"]), 3)
        self.assertIsNone(analyze_inventory.learner_uncertainty([100])["t95_interval"])

    def test_complete_inventory_no_selected_replica(self):
        a = analyze_inventory.analyze(analyze_inventory.REPOSITORY,
                                      analyze_inventory.read(analyze_inventory.HERE / "cost_inputs.json"))
        self.assertEqual(a["totals"]["learners"], 9)
        self.assertEqual(a["totals"]["final_episodes"], 180)
        self.assertEqual([c["learner_uncertainty"]["n"] for c in a["cohorts"] if c["method"] == "A3.2"], [3, 3])

    def test_late_seed_effect_and_same_seed_reproduction(self):
        data = seed_diagnosis.collect(FakePublicEnvironment,
                                      seed_diagnosis.planned_cases([1, 2, 3], decisions=4), max_native_frames=192)
        comparison = seed_diagnosis.compare(data)
        self.assertTrue(all(r["reproducible_public_trace"] for r in comparison["within_seed_repetition"]))
        self.assertTrue(all(r["seed_variation_in_observed_scope"] for r in comparison["between_seed_comparison"]))
        self.assertEqual(data["native_frames_used"], 192)

    def test_seed_label_is_not_gameplay_variation(self):
        data = seed_diagnosis.collect(FakePublicEnvironment,
                                      seed_diagnosis.planned_cases([1, 2], decisions=2), max_native_frames=64)
        self.assertTrue(all(not r["seed_variation_in_observed_scope"]
                            for r in seed_diagnosis.compare(data)["between_seed_comparison"]))

    def test_no_step_after_frame_cap(self):
        FakePublicEnvironment.steps = 0
        with self.assertRaises(ValueError):
            seed_diagnosis.collect(FakePublicEnvironment,
                                   seed_diagnosis.planned_cases([1, 2], decisions=4), max_native_frames=4)
        self.assertEqual(FakePublicEnvironment.steps, 1)

    def test_draft_or_unreserved_diagnosis_cannot_execute(self):
        with self.assertRaises(ValueError):
            seed_diagnosis.validate_binding({"status": "draft"}, {})

    def test_actual_public_api_source_shape_and_manifest_mutation_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            capsule = root / "capsule"
            capsule.mkdir()
            source = "class Environment:\n def reset(self, seed=0, *, max_decisions=None): pass\n def step(self, action, *, annotation=None): pass\n def close(self): pass\n"
            for name in seed_diagnosis.PUBLIC_FILES:
                (capsule / name).write_text(source if name == "environment.py" else name)
            manifest = {name: seed_diagnosis.file_sha(capsule / name) for name in seed_diagnosis.PUBLIC_FILES}
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest))
            shape = seed_diagnosis.public_api_shape(source)
            receipt = {"diagnostic_id": "test", "game": "kingkong", "source_commit": "abc", "runtime_manifest_sha256": "runtime",
                       "broker_sha256": "broker", "status": "qualified", "verified_before_execution": True,
                       "public_environment_sha256": manifest["environment.py"], "public_api_shape": shape}
            receipt_path = root / "receipt.json"
            receipt_path.write_text(json.dumps(receipt))
            binding = {**receipt, "capsule_manifest_sha256": seed_diagnosis.file_sha(manifest_path),
                       "root_runtime_qualification_sha256": seed_diagnosis.file_sha(receipt_path)}
            verified = seed_diagnosis.verify_capsule(binding, capsule, manifest_path, receipt_path)
            self.assertEqual(verified["public_api_shape"]["reset"]["keyword_only"], ["max_decisions"])
            (capsule / "RUN.md").write_text("changed instruction after freeze")
            with self.assertRaises(ValueError):
                seed_diagnosis.verify_capsule(binding, capsule, manifest_path, receipt_path)

    def test_manifest_bytes_and_root_identity_are_bound(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            capsule = root / "capsule"
            capsule.mkdir()
            manifest = root / "manifest.json"
            manifest.write_text("{}")
            with self.assertRaises(ValueError):
                seed_diagnosis.verify_capsule({"capsule_manifest_sha256": "different"}, capsule, manifest, root / "absent")

    def test_only_known_runtime_directories_are_allowed(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            capsule = root / "capsule"
            capsule.mkdir()
            source = "class Environment:\n def reset(self, seed=0, *, max_decisions=None): pass\n def step(self, action, *, annotation=None): pass\n def close(self): pass\n"
            for name in seed_diagnosis.PUBLIC_FILES:
                (capsule/name).write_text(source if name == "environment.py" else name)
            manifest = {name: seed_diagnosis.file_sha(capsule/name) for name in seed_diagnosis.PUBLIC_FILES}
            path = root/"manifest.json"
            path.write_text(json.dumps(manifest))
            receipt = {"diagnostic_id": "test", "game": "kingkong", "source_commit": "test-source",
                       "runtime_manifest_sha256": "test-runtime", "broker_sha256": "test-broker",
                       "status": "qualified", "verified_before_execution": True,
                       "public_environment_sha256": manifest["environment.py"],
                       "public_api_shape": seed_diagnosis.public_api_shape(source)}
            receipt_path = root/"receipt.json"
            receipt_path.write_text(json.dumps(receipt))
            binding = {**receipt, "capsule_manifest_sha256": seed_diagnosis.file_sha(path),
                       "root_runtime_qualification_sha256": seed_diagnosis.file_sha(receipt_path)}
            (capsule/"mailbox").mkdir()
            (capsule/".python-bin").mkdir()
            (capsule/"mailbox/request.json").write_text("{}")
            (capsule/".python-bin/python").write_text("qualified shim")
            seed_diagnosis.verify_capsule(binding, capsule, path, receipt_path)
            (capsule/"mailbox/link").symlink_to(root/"receipt.json")
            with self.assertRaises(ValueError): seed_diagnosis.verify_capsule(binding, capsule, path, receipt_path)
            (capsule/"mailbox/link").unlink()
            (capsule/"unexpected").mkdir()
            with self.assertRaises(ValueError): seed_diagnosis.verify_capsule(binding, capsule, path, receipt_path)

    def test_progress_keeps_pending_tool_effect_at_budget_boundary(self):
        progress = []
        with self.assertRaises(ValueError):
            seed_diagnosis.collect(FakePublicEnvironment,
                                   seed_diagnosis.planned_cases([1, 2], decisions=4),
                                   max_native_frames=4, on_progress=progress.append)
        self.assertEqual(progress[-1]["phase"], "after_step")
        self.assertEqual(progress[-1]["known_native_frames_used"], 4)

    def test_old_scoring_mechanism_does_not_turn_runtime_error_into_score(self):
        source = (analyze_inventory.HERE / "historical_reducer_excerpt.py.txt").read_text()
        cases = {x["id"]: x for x in scoring_diagnosis.reduce_cases(source)["cases"]}
        self.assertEqual(cases["early_natural_end"]["historical_natural_mean"], 100)
        self.assertIsNone(cases["continued_higher_bounded_return"]["historical_natural_mean"])
        self.assertEqual(cases["mixed_panel_progress_disappears"]["valid_bounded_mean"], 550)
        self.assertIsNone(cases["operational_failure_is_missing"]["valid_bounded_mean"])

    def test_original_frozen_seaquest_track_handles_vertical_sign(self):
        source = (analyze_inventory.REPOSITORY / seaquest_motion_audit.POLICY_PATH).read_text()
        Policy = seaquest_motion_audit.original_policy_class(source)
        for previous_y, current_y, expected in ((72, 70, -1.2), (70, 72, 1.2), (70, 70, 0)):
            policy = Policy()
            policy.track([seaquest_motion_audit.shark(50, previous_y)])
            track = policy.track([seaquest_motion_audit.shark(51, current_y)])[0]
            self.assertAlmostEqual(track[2], expected)

    def test_arm_export_excludes_policy_and_coordinator_documents(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            base = root / "base"
            base.mkdir()
            for name in study_tools.PUBLIC_FILES:
                (base / name).write_text("qualified public input\n")
            (base / "policy.py").write_text("historical policy must not be copied")
            (base / "PROJECT_STATE.md").write_text("coordinator findings")
            r = study_tools.prepare_arm(base, root / "journal", "journal_instruction", root / "journal.json")
            self.assertEqual(r["changed_public_files"], ["RUN.md"])
            self.assertEqual(set(p.name for p in (root / "journal").iterdir()), set(study_tools.PUBLIC_FILES))
            control = study_tools.prepare_arm(base, root / "control", "control", root / "control.json")
            self.assertEqual(control["changed_public_files"], [])

    def test_three_blocks_not_twenty_episodes_make_exact_test(self):
        rows = [{"pair": pair, "arm": arm, "technical_status": "completed", "final_seeds": [pair],
                 "valid_bounded_mean": 100 if arm == "control" else 150}
                for pair in range(3) for arm in ("control", "journal_instruction")]
        reduced = study_tools.reduce_pairs(rows)
        self.assertEqual(len(reduced["complete_pairs"]), 3)
        self.assertEqual(reduced["exact_two_sided_signflip_p"], 0.25)

    def test_failure_not_score_zero_or_silent_exclusion(self):
        rows = [{"pair": 1, "arm": "control", "technical_status": "failed"},
                {"pair": 1, "arm": "journal_instruction", "technical_status": "completed",
                 "final_seeds": [1], "valid_bounded_mean": 150}]
        reduced = study_tools.reduce_pairs(rows)
        self.assertEqual(len(reduced["incomplete_pairs"]), 1)
        self.assertIsNone(reduced["mean_paired_difference"])

    def test_pilot_contract_is_deliberately_unlaunchable(self):
        contract = json.loads((analyze_inventory.HERE / "journal_pilot_contract.json").read_text())
        reasons = study_tools.validate_contract(contract)
        self.assertNotIn("Root budget decision is pending", reasons)
        self.assertIn("Study is still draft", reasons)
        self.assertIn("Root paired final panels are not assigned", reasons)


if __name__ == "__main__":
    unittest.main()
