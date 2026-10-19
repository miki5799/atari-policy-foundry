"""Offline catalog identity/export checks; no policies are imported or executed."""
import json
from pathlib import Path
import tempfile
import unittest

import export_run_artifacts as artifacts
import export_learning_notes as notes
import prepare_results


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.source = self.root / "source"
        self.rows = []

    def put(self, path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(artifacts.encoded(value))

    def row(self, identity, record, relative, game="kingkong"):
        current = self.source / ".runs" / game / relative
        current.mkdir(parents=True, exist_ok=True)
        row = {"record_id": record, "catalog_id": identity, "run_id": identity,
               "game": game, "kind": "controlled_search", "available": True,
               "current_path": str(current), "status": {"value": "finished"}}
        self.rows.append(row)
        return row

    def publish(self):
        self.put(self.source / ".runs/index.json", {"schema": "foundry-run-index-v1", "records": self.rows})

    def test_all_and_selected_retained_are_distinct(self):
        primary = self.row("science", "primary-record", "science")
        retained = self.row("science", "retained-record", "science/retained-attempts/attempt")
        other = self.row("other", "other-record", "other")
        self.rows.append({"record_id": "child", "run_id": "child", "kind": "generation_attempt", "parent_id": "primary-record"})
        self.publish()
        paths, rows = artifacts.discover_runs(self.source)
        self.assertEqual(set(rows), {"science", "other"})
        self.assertEqual(rows["science"], primary)
        paths, rows = artifacts.discover_runs(self.source, ["science", "retained-record", "primary-record"])
        self.assertEqual(set(paths), {"science", "retained-record"})
        self.assertEqual(rows["retained-record"], retained)
        self.assertIs(notes.discover_runs, artifacts.discover_runs)
        self.assertIs(prepare_results.discover_runs, artifacts.discover_runs)

    def test_superseded_plan_is_not_an_actual_primary(self):
        primary = self.row("science", "primary-record", "science")
        reserved = {**primary, "record_id": "reserved-record", "available": False, "current_path": None,
                    "migration": {"target": primary["current_path"], "action": "catalog_reserved_or_superseded_plan_only"},
                    "status": {"value": "unstarted_superseded_plan"}}
        self.rows.append(reserved)
        self.publish()
        self.assertEqual(artifacts.discover_runs(self.source)[1]["science"], primary)
        paths, rows = artifacts.discover_runs(self.source, ["reserved-record"])
        self.assertEqual(paths, {})
        self.assertEqual(rows, {"reserved-record": reserved})

    def test_two_real_primaries_remain_ambiguous(self):
        self.row("science", "first-record", "science", game="kingkong")
        self.row("science", "second-record", "science", game="seaquest")
        self.publish()
        for selection in (None, ["science"]):
            with self.assertRaisesRegex(ValueError, "Ambiguous catalog identity"):
                artifacts.discover_runs(self.source, selection)
        self.assertEqual(set(artifacts.discover_runs(self.source, ["second-record"])[0]), {"second-record"})

    def test_no_primary_collision_is_not_arbitrarily_resolved(self):
        self.row("science", "first-record", "owner/retained-attempts/first")
        self.row("science", "second-record", "owner/retained-attempts/second")
        self.publish()
        with self.assertRaisesRegex(ValueError, "Ambiguous catalog identity"):
            artifacts.discover_runs(self.source)
        self.assertEqual(set(artifacts.discover_runs(self.source, ["first-record"])[0]), {"first-record"})

    def test_export_selected_primary_and_retained_preserves_authentic_identity(self):
        self.row("science", "primary-record", "science")
        self.row("science", "retained-record", "science/retained-attempts/attempt")
        for number, row in enumerate(self.rows):
            run = Path(row["current_path"])
            policy = f"# original source {number}\nclass Policy: pass\n".encode()
            self.put(run / "plan.json", {"run_id": "science", "f_starts": [{"seed": 1}]})
            self.put(run / "search-state.json", {"phase": "finished"})
            self.put(run / "final/freeze.json", {"candidate_sha": artifacts.digest(policy)})
            self.put(run / "final/result.json", {"episodes": [{"seed": 1, "status": "completed", "return": number}]})
            (run / "final/policy.py").write_bytes(policy)
            (run / "final/MODEL.md").write_bytes(f"Original retained note {number}\n".encode())
        self.publish()
        output = self.root / "portable"
        catalog = output / "results/catalog.json"
        self.put(catalog, {"runs": []})
        report = artifacts.export(self.source, output, catalog, "2000-01-01", ["science", "retained-record"])
        self.assertEqual(report["source_runs_at_export"], 2)
        for key, record in [("science", "primary-record"), ("retained-record", "retained-record")]:
            data = json.loads((output / "results/runs" / key / "artifact.json").read_text())
            self.assertEqual(data["run_id"], key)
            self.assertEqual(data["storage_identity"]["record_id"], record)
            self.assertEqual(data["storage_identity"]["run_id"], "science")
        self.assertNotEqual((output / "results/runs/science/policy/policy.py").read_bytes(),
                            (output / "results/runs/retained-record/policy/policy.py").read_bytes())
        self.assertEqual(artifacts.export(self.source, output, catalog, "2000-01-01",
                                         ["science", "retained-record"])["files_written"], 0)
        _, plans, absent, _ = notes.collect(self.source, "2000-01-01", ["science", "retained-record"])
        self.assertEqual({metadata["run_id"] for metadata, _ in plans}, {"science", "retained-record"})
        self.assertFalse(absent)
        for metadata, _ in plans:
            self.assertEqual(metadata["storage_identity"]["run_id"], "science")
            self.assertEqual(metadata["storage_identity"]["record_id"],
                             "primary-record" if metadata["run_id"] == "science" else "retained-record")


if __name__ == "__main__":
    unittest.main()
