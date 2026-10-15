"""Portable evidence must survive export without merging distinct estimands."""
import json
import hashlib
from pathlib import Path
import tempfile
import unittest

from export_run_artifacts import BUDGET_KEYS, CONFIG_KEYS, FREEZE_KEYS, evaluation, picked, prepare_run, SourceRecords


class ResultContractExport(unittest.TestCase):
    def test_explicit_scoring_survives_complete_and_incomplete_panels(self):
        """A large error prefix must not replace an unavailable panel primary."""
        contract = dict(revision="jaxatari-bounded-raw-return-v1", native_frame_horizon=400,
                        max_decisions=100, action_repeat=4)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            records = SourceRecords(root)
            for complete in (True, False):
                result = dict(scoring_contract=contract, completed_returns_mean=9000,
                    completed_returns_mean_scope="descriptive available subset",
                    scoring=dict(contract=contract, status="complete" if complete else "incomplete",
                        primary_mean=300 if complete else None, available_case_mean=100,
                        planned_denominator=2, valid_n=2 if complete else 1),
                    episodes=[dict(seed=1, **{"return": 100}, scoring_contract=contract,
                        scoring_eligible=True, bounded_return=100, observed_prefix_return=100,
                        reporting_status="failed", cleanup_error="retained report failure"),
                        dict(seed=2, **{"return": 500 if complete else 9000},
                        scoring_contract=contract, scoring_eligible=complete,
                        technical_status="completed" if complete else "failed",
                        scoring_errors=[] if complete else ["no-natural-or-complete-horizon-end"],
                        bounded_return=500 if complete else None,
                        observed_prefix_return=500 if complete else 9000)])
                exported = evaluation(result, dict(evaluation_seeds=[1, 2]), root, records)
                actual = exported["recorded_aggregate"]
                self.assertEqual(actual["scoring"], result["scoring"])
                self.assertEqual(actual["scoring"]["primary_mean"], 300 if complete else None)
                self.assertEqual(exported["aggregate_episodes"][1]["bounded_return"], 500 if complete else None)
                self.assertEqual(exported["aggregate_episodes"][1]["scoring_eligible"], complete)
                self.assertEqual(exported["aggregate_episodes"][1]["technical_status"], "completed" if complete else "failed")
                self.assertEqual(exported["aggregate_episodes"][0]["reporting_status"], "failed")
            for keys in (CONFIG_KEYS, FREEZE_KEYS):
                self.assertEqual(picked(dict(scoring_contract=contract), keys, root)["scoring_contract"], contract)
                storage = dict(storage_revision="a3.2-bounded-storage.1",
                               storage_contract=dict(schema="foundry-bounded-storage-v1"),
                               storage_contract_sha256="declared-profile-digest",
                               storage_source_closure={"common/storage_contract.py": "source-digest"})
                self.assertEqual(picked(storage, keys, root), storage)
            budget = dict(execution_observed_native_frames=12, completed_native_frames=0,
                          uncertain_charged_native_frames=12, public_history_native_frames=0,
                          durable_checkpoint_failed=True, storage_contract=dict(revision="foundry-bounded-storage-v1"))
            self.assertEqual(picked(budget, BUDGET_KEYS, root), budget)

    def test_result_dimensions_and_denominators_survive_export(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            run = root / ".local/jaxatari/runs/new-contract"
            (run / "private").mkdir(parents=True)
            composition = dict(scaffold_version="jaxatari-baseline-A3.2-foundation.1",
                scaffold_revision="jaxatari-baseline-A3.2-foundation.1", native_frame_budget=100000,
                learning_seconds=7200, evaluation_max_decisions=50000, action_repeat=4,
                sticky_probability=0, startup_noop_frames=0, public_history_bytes=536870912,
                broker_state_contract="a3.2-durable-storage-v1")
            (run / "config.json").write_text(json.dumps({"game": "kingkong", "evaluation_seeds": [1, 2],
                "operations_contract": {"pause_clock": "absolute-walltime"}, **composition}))
            result = dict(result_schema="foundry-result-v1", status="completed",
                          gameplay_status="completed", reporting_status="failed",
                          reporting_errors=["disk full /Users/example/private.log"],
                          expected_episodes=2, panel_identity_complete=True,
                          bounded_returns=dict(n=2, denominator=2, missing=0, mean=550),
                          natural_returns=dict(n=1, denominator=2, missing=1, mean=100),
                          episodes=[dict(seed=1, status="completed", outcome="game_over", **{"return": 100},
                                         execution_status="succeeded", episode_end="natural", valid_completed_return=True),
                                    dict(seed=2, status="completed", outcome="decision_guard", **{"return": 1000},
                                         execution_status="succeeded", episode_end="horizon",
                                         return_scope="declared_horizon", valid_completed_return=True)])
            (run / "private/result.json").write_text(json.dumps(result))
            (run / "private/status.json").write_text(json.dumps(dict(state="completed", reporting_status="failed",
                cleanup_errors=["separate shutdown failure /Users/example/private.log"],
                budget=dict(public_history_bytes=128, public_history_byte_budget=512, uncertain_reserved_native_frames=8))))
            (run / "private/frozen").mkdir()
            policy_bytes = b"class Policy: pass\n"
            (run / "private/frozen/policy.py").write_bytes(policy_bytes)
            (run / "private/frozen/freeze.json").write_text(json.dumps(dict(runtime_manifest="../runtime-before.json",
                policy_sha256=hashlib.sha256(policy_bytes).hexdigest(),
                resource_contract="native-frames-primary-wall-safety-v1", learning_safety_seconds=7200,
                final_episode_native_frames=200000, final_panel_size=4, final_panel_native_frame_ceiling=800000,
                **composition)))
            data, _ = prepare_run(run, root, {}, "2026-10-14")
            final = data["final_evaluation"]
            self.assertEqual(final["recorded_aggregate"]["bounded_returns"]["mean"], 550)
            self.assertEqual(final["recorded_aggregate"]["natural_returns"]["denominator"], 2)
            self.assertEqual(final["recorded_aggregate"]["reporting_status"], "failed")
            self.assertEqual(final["recorded_aggregate"]["gameplay_status"], "completed")
            self.assertEqual(data["recorded_status"]["reporting_status"], "failed")
            self.assertIn("separate shutdown failure", data["recorded_status"]["cleanup_errors"][0])
            self.assertTrue(final["recorded_aggregate"]["panel_identity_complete"])
            self.assertEqual(data["recorded_status"]["budget"]["uncertain_reserved_native_frames"], 8)
            self.assertEqual(data["configuration"]["operations_contract"]["pause_clock"], "absolute-walltime")
            self.assertEqual(data["freeze"]["final_panel_native_frame_ceiling"], 800000)
            self.assertEqual(data["freeze"]["learning_safety_seconds"], 7200)
            for key, value in composition.items():
                self.assertEqual(data["configuration"][key], value)
                self.assertEqual(data["freeze"][key], value)
            self.assertNotIn("runtime_manifest_file_count", data["freeze"])
            self.assertEqual(final["aggregate_episodes"][1]["episode_end"], "horizon")
            self.assertNotIn("/Users/", json.dumps(data))


if __name__ == "__main__":
    unittest.main()
