"""Exact new classic/natural profile assets; no simulator/model/registry access."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from jaxatari_harness.capsules import export
from jaxatari_harness.recipes import ResolvedRecipe, canonical


REPOSITORY = Path(__file__).resolve().parents[2]
PROFILES = REPOSITORY / "configs/scaffolds"
PREFIX = "research/jaxatari/scaffolds/"
PINS = {
    "v42": "7861abd8d8350eadded7097b1cf868de57d2190c",
    "v5": "7e3d819e4d2dc83de55a1b1937ca270519da4211",
    "v512": "ba74edb92c03af6e72a9211c4f5883757cdac4ee",
    "v52": "6b16431706f7fd5aa723be18794ed5010e074ea0",
}


def source(commit, path):
    return subprocess.check_output(["git", "-C", str(REPOSITORY), "show", f"{commit}:{path}"])


def profile(variant):
    return json.loads((PROFILES / f"{variant}-frostbite-source-v1.json").read_text())


class NaturalProfiles(unittest.TestCase):
    def test_public_assets_and_rendering_match_exact_source_exporters(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for variant, commit in PINS.items():
                with self.subTest(variant=variant):
                    declared = profile(variant)
                    name = declared["id"]
                    assets = PROFILES / "assets" / name
                    provenance = json.loads((assets / "PROVENANCE.json").read_text())
                    self.assertEqual(provenance["profile_id"], name)
                    self.assertEqual(provenance["source_commit"], commit)
                    historical = root / name / "historical-source"
                    historical.mkdir(parents=True)
                    for filename, record in provenance["files"].items():
                        content = source(commit, record["source_path"])
                        self.assertEqual((assets / filename).read_bytes(), content)
                        self.assertEqual(sha256(content).hexdigest(), record["sha256"])
                        target = historical / Path(record["source_path"]).relative_to(PREFIX)
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(content)
                    for key in ("source_config", "source_exporter", "source_runtime", "source_supervisor"):
                        record = provenance[key]
                        content = source(commit, record["source_path"])
                        self.assertEqual(sha256(content).hexdigest(), record["sha256"])
                        target = historical / Path(record["source_path"]).relative_to(PREFIX)
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(content)
                    namespace = {"__file__": str(historical / "prepare.py"),
                                 "__name__": "historical_exporter_for_parity"}
                    exec(compile((historical / "prepare.py").read_bytes(),
                                 str(historical / "prepare.py"), "exec"), namespace)
                    self.assertEqual(declared["capsule"]["public_files"], list(namespace["PUBLIC_FILES"]))
                    # Inert coordinator-config path only; this export neither
                    # reads nor writes the installation's registry or run store.
                    with patch.object(namespace["subprocess"], "check_output",
                                      return_value=str(REPOSITORY / ".git") + "\n"):
                        namespace["export"]("frostbite", root / name / "original", "parity-only")
                    recipe = ResolvedRecipe(canonical({"schema_version": 1, "profile": declared,
                                                       "model": "not-exported", "reasoning_effort": "not-exported"}))
                    # Admission remains root-owned; isolate just new asset export.
                    with patch("jaxatari_harness.capsules.catalog", return_value={
                            name: {"file": name + ".json", "source_commit": commit}}):
                        capsule = root / name / "common-capsule"
                        actual = export(recipe, capsule)
                    original = root / name / "original"
                    self.assertEqual(actual, json.loads((original / "capsule-manifest.json").read_text()))
                    self.assertEqual(set(actual), set(namespace["PUBLIC_FILES"]))
                    self.assertEqual(len(actual), 7 if variant == "v52" else 10)
                    for filename in actual:
                        self.assertEqual((capsule / filename).read_bytes(), (original / "capsule" / filename).read_bytes())
                    self.assertEqual((capsule / "MEMORY.md").read_bytes(), b"")

    def test_profiles_preserve_source_defaults_panels_completion_and_natural_differences(self):
        contract_records = json.loads((REPOSITORY / "src/jaxatari_harness/contracts/PROVENANCE.json").read_text())
        contracts = {record["source_variant"]: record for record in contract_records["sources"]}
        for variant, commit in PINS.items():
            with self.subTest(variant=variant):
                declared = profile(variant)
                original = json.loads(source(commit, declared["source_config"]))
                self.assertEqual(declared["source_commit"], commit)
                self.assertEqual(contracts[variant]["source_commit"], commit)
                self.assertEqual(declared["panels"], original["development_folds"])
                self.assertEqual(declared["panel_contract"], contracts[variant]["panel_contract"])
                self.assertEqual(declared["completion"], contracts[variant]["completion"])
                for field, old in (("learning_seconds", "learning_seconds"),
                                   ("learning_native_frames", "native_frame_budget"),
                                   ("final_max_decisions", "evaluation_max_decisions"),
                                   ("final_timeout_seconds", "evaluation_episode_timeout_seconds"),
                                   ("upstream_commit", "upstream_commit")):
                    self.assertEqual(declared[field], original[old])
                self.assertEqual(declared["final_panel_size"], 100 if variant == "v5" else 20)
                self.assertEqual(declared["policy_format"], "single-file")
                self.assertEqual(declared["public_api"], "classic-v4")
                self.assertNotIn("policy_bundle.py", declared["capsule"]["public_files"])
                self.assertEqual(declared["research_artifacts_required"], variant != "v52")
                self.assertEqual(declared["readiness"], "development-assembly-not-production-qualified")
                supervisor = ast.parse(source(commit, PREFIX + "common/supervisor.py"))
                frozen_lists = [ast.literal_eval(node.iter) for node in ast.walk(supervisor)
                                if isinstance(node, ast.For) and isinstance(node.iter, ast.Tuple)
                                and all(isinstance(item, ast.Constant) and isinstance(item.value, str) for item in node.iter.elts)
                                and any(item.value == "LEARNING_REPORT.md" for item in node.iter.elts)]
                self.assertIn(tuple(declared["frozen_research_artifacts"]), frozen_lists)
                if variant == "v42":
                    self.assertIsNone(declared["startup_noops"])
                    self.assertEqual(declared["native_seed_mapping"], "v4-split-first")
                    self.assertNotIn("return_aggregation", declared)
                else:
                    self.assertEqual(declared["startup_noops"], {**original["random_noop_start"], "seed_xor": 0xA57A2026})
                    self.assertEqual(declared["native_seed_mapping"], "direct")
                    self.assertEqual(declared["return_aggregation"], "natural-only")
                    expected_iqm = {"v5": 100, "v512": 20, "v52": "at-least-four-natural"}[variant]
                    self.assertEqual(declared["iqm_required_count"], expected_iqm)
                    self.assertEqual((declared["hns_reference"]["random"], declared["hns_reference"]["human"]), (65.2, 4334.7))
        v52 = profile("v52")
        self.assertEqual(set(v52["panels"]), {"exploration", "promotion"})
        self.assertEqual(len(v52["panels"]["exploration"]), 16)
        self.assertEqual(v52["panels"]["promotion"], [list(range(16, 24))])
        self.assertFalse({"MODEL.md", "FRONTIERS.md", "STOP.json"}.intersection(v52["capsule"]["public_files"]))
        self.assertEqual(profile("v512")["panels"]["model-validation"], [list(range(8, 12))])
        self.assertEqual(profile("v512")["panels"]["promotion"], [list(range(12, 16))])


if __name__ == "__main__":
    unittest.main()
