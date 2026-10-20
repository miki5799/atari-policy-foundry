"""Exact v4/early-v4.1 public export parity; no runtime or model imports."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from jaxatari_harness.capsules import export
from jaxatari_harness.contracts import DevelopmentPanels, normalize_completion_contract
from jaxatari_harness.recipes import ResolvedRecipe, canonical


ROOT = Path(__file__).resolve().parents[2]
BASE = "research/jaxatari/scaffolds/"
PINS = {
    "v4-frostbite-source-v1": "98577979e7df84e2a47184a0d013ef7a005cec17",
    "v41-frostbite-source-v1": "f9a970ffd1e250a838a9d18b89466e9d122a756d",
}


def source(pin, path):
    return subprocess.check_output(["git", "show", pin + ":" + path], cwd=ROOT)


class ClassicCapsules(unittest.TestCase):
    def test_profiles_and_public_bytes_match_exact_source_exporters(self):
        with tempfile.TemporaryDirectory() as temp:
            for profile_id, pin in PINS.items():
                with self.subTest(profile=profile_id):
                    profile = json.loads((ROOT / "configs/scaffolds" / (profile_id + ".json")).read_text())
                    assets = ROOT / "configs/scaffolds/assets" / profile_id
                    provenance = json.loads((assets / "PROVENANCE.json").read_text())
                    self.assertEqual(profile["id"], profile_id)
                    self.assertEqual(profile["source_commit"], pin)
                    self.assertEqual(provenance["profile_id"], profile_id)
                    self.assertEqual(provenance["source_commit"], pin)
                    self.assertEqual(profile["source_config"], BASE + "games/frostbite/EXPERIMENT.json")
                    config_bytes = source(pin, profile["source_config"])
                    original_config = json.loads(config_bytes)
                    for profile_key, source_key in {
                        "game": "game", "learning_seconds": "learning_seconds",
                        "learning_native_frames": "native_frame_budget",
                        "final_max_decisions": "evaluation_max_decisions",
                        "final_timeout_seconds": "evaluation_episode_timeout_seconds",
                        "panels": "development_folds",
                    }.items():
                        self.assertEqual(profile[profile_key], original_config[source_key])
                    self.assertEqual(profile["final_panel_size"], 20)
                    self.assertEqual(profile["action_repeat"], 4)
                    self.assertEqual(profile["sticky_probability"], .25)
                    self.assertIsNone(profile["startup_noops"])
                    self.assertEqual(profile["native_seed_mapping"], "v4-split-first")
                    self.assertEqual(profile["policy_format"], "single-file")
                    self.assertTrue(profile["research_artifacts_required"])
                    panels = DevelopmentPanels(profile["panels"], **profile["panel_contract"])
                    self.assertEqual(panels.all_seeds(), frozenset(range(24)))
                    self.assertEqual(panels.prerequisites, {"promotion": ("model-validation",)})
                    completion = normalize_completion_contract(profile["completion"])
                    self.assertEqual(completion["required_artifacts"], ["MODEL.md", "FRONTIERS.md"])
                    self.assertEqual(completion["required_folds"], {"model-validation": 1, "promotion": 1})
                    self.assertEqual(completion["stop_certificate"], "conditional")
                    self.assertEqual(completion["stop_field_errors"],
                                     "generic" if profile_id.startswith("v4-") else "enumerated")

                    # Recreate only the source exporter's input tree, and run
                    # its exact pure exporter. Its sole Git command computes a
                    # disabled config path; substitute that path, not its public
                    # rendering or manifest logic. No runtime/registry is used.
                    fixture = Path(temp) / profile_id
                    original_base = fixture / "source"
                    original_base.mkdir(parents=True)
                    config_path = original_base / "games/frostbite/EXPERIMENT.json"
                    config_path.parent.mkdir(parents=True)
                    config_path.write_bytes(config_bytes)
                    for name, record in provenance["files"].items():
                        raw = source(pin, record["source_path"])
                        self.assertEqual((assets / name).read_bytes(), raw)
                        self.assertEqual(record["sha256"], sha256(raw).hexdigest())
                        target = original_base / record["source_path"].removeprefix(BASE)
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(raw)
                    prepare = source(pin, BASE + "prepare.py")
                    self.assertEqual(provenance["source_exporter"],
                        {"source_path": BASE + "prepare.py", "sha256": sha256(prepare).hexdigest()})
                    namespace = {"__name__": "classic_capsule_export_fixture",
                                 "__file__": str(original_base / "prepare.py")}
                    exec(compile(prepare, str(original_base / "prepare.py"), "exec"), namespace)
                    namespace["subprocess"] = SimpleNamespace(check_output=lambda *args, **kwargs: str(ROOT / ".git"))
                    namespace["export"]("frostbite", fixture / "original", "synthetic-capsule-parity")
                    original = fixture / "original/capsule"
                    original_files = {path.name: path.read_bytes() for path in original.iterdir()}
                    self.assertEqual(profile["capsule"]["public_files"], list(namespace["PUBLIC_FILES"]))
                    self.assertEqual(profile["capsule"]["assets"], profile_id)
                    self.assertEqual(provenance["public_files"], list(namespace["PUBLIC_FILES"]))
                    self.assertEqual(len(original_files), 10)

                    # Catalog/API activation belongs to the integration owner.
                    # This narrowly supplies only the exact pin registration
                    # required by the existing capsule exporter.
                    entry = {profile_id: {"file": profile_id + ".json", "source_commit": pin}}
                    recipe = ResolvedRecipe(canonical({"schema_version": 1, "profile": profile,
                        "model": "private-model-marker", "reasoning_effort": "private-reasoning-marker"}))
                    capsule = fixture / "new/capsule"
                    with patch("jaxatari_harness.capsules.catalog", return_value=entry):
                        manifest = export(recipe, capsule)
                    self.assertEqual({path.name: path.read_bytes() for path in capsule.iterdir()}, original_files)
                    self.assertEqual(manifest, {name: sha256(raw).hexdigest() for name, raw in original_files.items()})
                    self.assertEqual((capsule / "MEMORY.md").read_bytes(), b"")
                    for data in original_files.values():
                        self.assertNotIn(b"private-model-marker", data)
                        self.assertNotIn(b"private-reasoning-marker", data)
                    lab_source = (capsule / "lab.py").read_text()
                    self.assertEqual("def validate_stop_certificate(" in lab_source,
                                     profile_id == "v41-frostbite-source-v1")
                    self.assertIn("def test_predictions(", (capsule / "environment.py").read_text())


if __name__ == "__main__":
    unittest.main()
