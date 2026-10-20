"""Small technical trajectory composition; no models, processes or registry."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from jaxatari_harness import completion
from jaxatari_harness.backends.foundation_instrumentation import composition_for
from jaxatari_harness.broker import Broker
from jaxatari_harness.capabilities.information import (
    InformationBoundary, PARENT_PROFILE_ID, TECHNICAL_PROFILE_ID, contract,
    technical_contract, validate_config,
)
from jaxatari_harness.capsules import export
from jaxatari_harness.foundation_storage import storage_contract as storage
from jaxatari_harness.foundation_telemetry import BoundedEventWriter, telemetry_contract
from jaxatari_harness.recipes import PROFILE_ROOT, ResolvedRecipe, canonical, resolve

from test_current_information import Policy, Runtime, SOURCE


class HorizonRuntime(Runtime):
    """Reach the requested guard with exactly four synthetic frames per step."""
    def step(self, action):
        result = super().step(action)
        result.update(terminated=False, truncated=self.index >= self.max_decisions,
                      termination_reason="decision_guard", episode_native_frames=4*self.index)
        return result


class QualificationAutonomous(unittest.TestCase):
    def profile(self):
        return json.loads((PROFILE_ROOT / (TECHNICAL_PROFILE_ID + ".json")).read_text())

    def test_small_information_contract_requires_exact_named_technical_profile(self):
        profile = self.profile()
        selected = profile["information_contract"]
        self.assertEqual(selected, technical_contract())
        boundary = InformationBoundary(selected, profile["panels"], 4000, profile=profile)
        self.assertEqual((boundary.max_decisions, boundary.frame_budget), (25, 4000))
        for changed in (None, {**profile, "technical_only": False},
                {**profile, "parent_profile": "other-profile"},
                {**profile, "learning_seconds": 901},
                {**profile, "id": PARENT_PROFILE_ID}):
            with self.subTest(profile=changed and changed.get("id")):
                with self.assertRaises(ValueError):
                    InformationBoundary(selected, profile["panels"], 4000, profile=changed)
        with self.assertRaises(ValueError):
            InformationBoundary(selected, profile["panels"], 100_000, profile=profile)
        scientific = json.loads((PROFILE_ROOT / (PARENT_PROFILE_ID + ".json")).read_text())
        self.assertEqual(scientific["information_contract"], contract("trajectory"))
        original = InformationBoundary(contract("trajectory"), scientific["panels"], 100_000)
        self.assertEqual((original.max_decisions, original.frame_budget), (2500, 100_000))
        config = {**composition_for(profile), **{key: deepcopy(profile[key]) for key in
            ("information_contract", "information_contract_sha256", "information_source_closure",
             "completion_contract")}, "development_folds": profile["panels"]}
        validate_config(config, profile=profile)
        with self.assertRaises(ValueError):
            validate_config(config)

    def test_named_recipe_exports_exact_technical_assets_and_resource_horizons(self):
        recipe = resolve(TECHNICAL_PROFILE_ID, model="gpt-6.1-sol", reasoning_effort="xhigh")
        profile = recipe.as_dict()["profile"]
        self.assertTrue(profile["technical_only"])
        self.assertEqual(profile["parent_profile"], PARENT_PROFILE_ID)
        self.assertEqual(profile["storage_contract"], storage.profile(4000))
        self.assertEqual(profile["storage_contract_sha256"], storage.identity(storage.profile(4000)))
        self.assertEqual(profile["telemetry_contract"], telemetry_contract.profile(4000))
        self.assertEqual(profile["telemetry_contract_sha256"], telemetry_contract.identity(telemetry_contract.profile(4000)))
        self.assertEqual((profile["learning_seconds"], profile["final_panel_size"],
            profile["final_max_decisions"], profile["final_timeout_seconds"],
            profile["scoring_contract"]["native_frame_horizon"]), (900, 2, 25, 180, 100))
        assets = PROFILE_ROOT / "assets" / TECHNICAL_PROFILE_ID
        provenance = json.loads((assets / "PROVENANCE.json").read_text())
        self.assertEqual(provenance["method_contract"]["source_composition"], profile)
        with tempfile.TemporaryDirectory() as directory:
            capsule = Path(directory) / "capsule"
            manifest = export(recipe, capsule)
            for name, digest in manifest.items():
                self.assertEqual((capsule / name).read_bytes(), (assets / name).read_bytes())
                self.assertEqual(hashlib.sha256((capsule / name).read_bytes()).hexdigest(), digest)
            instructions = (capsule / "RUN.md").read_text()
            self.assertIn("not discovery or research", instructions)
            self.assertIn("request('open')", instructions)
            self.assertIn("max_decisions=25", instructions)
            self.assertIn("history=handle", instructions)
            self.assertIn("python lab.py finish", instructions)

    def test_denied_interactive_request_preserves_receipt_then_full_panels_history_and_finish(self):
        profile = self.profile()
        recipe = ResolvedRecipe(canonical({"profile": profile}))
        with tempfile.TemporaryDirectory() as directory, patch.object(storage.shutil, "disk_usage",
                return_value=SimpleNamespace(free=32 * storage.GiB)):
            root = Path(directory).resolve()
            private = root / "private"
            private.mkdir()
            telemetry = BoundedEventWriter(private, profile["telemetry_contract"],
                profile["storage_contract"], identity={"fixture": "technical-qualification"})
            broker = Broker(recipe, root / "capsule", private, time.time()+30,
                runtime=HorizonRuntime(), policy_factory=Policy,
                runtime_identity={"fixture": "frozen"}, telemetry=telemetry)
            serial = 0
            def request(value):
                nonlocal serial
                serial += 1
                rid = format(serial, "032x")
                (broker.mailbox / "requests" / (rid+".json")).write_text(json.dumps(value))
                self.assertTrue(broker.poll_once())
                path = broker.mailbox / "responses" / (rid+".json")
                return rid, json.loads(path.read_text()) if path.exists() else None
            try:
                failed_id, denied = request(dict(op="experiment", method="open"))
                self.assertEqual(denied, {"ok": False, "error": "request_rejected_or_technical_error"})
                self.assertEqual(broker.information.attempts, {})
                self.assertEqual(broker.status()["charged_native_frames"], 0)
                with sqlite3.connect(private / "public-history.sqlite") as db:
                    row = db.execute("SELECT response FROM broker_receipts WHERE id=?", (failed_id,)).fetchone()
                self.assertIsNotNone(row)
                self.assertFalse(storage.decode(row[0])["ok"])
                for role, count in (("exploration", 2), ("validation-a", 4), ("validation-b", 4)):
                    _, reply = request(dict(op="evaluate", source=SOURCE, fold=role, max_decisions=25))
                    self.assertTrue(reply["ok"], reply)
                    result = reply["result"]
                    self.assertEqual(result["scoring"],
                        dict(status="complete", primary_mean=75.0, planned_denominator=count))
                    self.assertEqual(len(result["episodes"]), count)
                    self.assertTrue(all(row["decisions"] == 25 and row["native_frames"] == 100
                        and row["episode_end"] == "horizon" for row in result["episodes"]))
                handle = result["episodes"][0]["history"]
                _, history = request(dict(op="experiment", method="history", history=handle, start=0, count=128))
                self.assertTrue(history["ok"], history)
                self.assertEqual(history["result"]["total"], 26)
                self.assertEqual(broker.status()["charged_native_frames"], 1000)
                (broker.capsule / "policy.py").write_text(SOURCE)
                _, reply = request(dict(op="finish", protocol=completion.PROTOCOL,
                    policy_sha256=hashlib.sha256(SOURCE.encode()).hexdigest()))
                self.assertIsNone(reply)
                self.assertIsNotNone(broker.finish_request)
            finally:
                broker.close()
            self.assertEqual(completion.verify_closed(broker, broker.capsule)["state"], "ready-stopped-and-closed")


if __name__ == "__main__":
    unittest.main()
