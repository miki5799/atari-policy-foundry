"""Exact A-family declarations and public exports; no learner/game/registry."""
import ast
from functools import lru_cache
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
    "a": "b53e682acf40af69c83e21990441b2845e2fa9d4",
    "a3": "0984344320d9ba98e50a3689e336b71072adbc31",
    "a31": "45a5d44027ecaac03b5efebb2e175abeae26891c",
    "a32": "5bf7f669a7a6cdc128c3db3031f3c51c844e436e",
}


@lru_cache(None)
def source(commit, path):
    return subprocess.check_output(["git", "-C", str(REPOSITORY), "show", f"{commit}:{path}"])


def profile(variant):
    return json.loads((PROFILES / f"{variant}-frostbite-source-v1.json").read_text())


class AFamilyProfiles(unittest.TestCase):
    def test_public_exports_match_each_exact_source_exporter(self):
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
                    records = list(provenance["files"].items())
                    records += [(key, record) for key, record in provenance.items()
                                if key.startswith("source_") and isinstance(record, dict)]
                    for filename, record in records:
                        content = source(commit, record["source_path"])
                        self.assertEqual(sha256(content).hexdigest(), record["sha256"])
                        if filename in provenance["files"]:
                            self.assertEqual((assets / filename).read_bytes(), content)
                        target = historical / Path(record["source_path"]).relative_to(PREFIX)
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(content)
                    namespace = {"__file__": str(historical / "prepare.py"),
                                 "__name__": "source_export_for_parity"}
                    exec(compile((historical / "prepare.py").read_bytes(),
                                 str(historical / "prepare.py"), "exec"), namespace)
                    self.assertIn("frostbite", namespace["GAMES"])
                    self.assertEqual(declared["capsule"]["public_files"], list(namespace["PUBLIC_FILES"]))
                    # export() only; never invoke source start()/reserve().
                    with patch.object(namespace["subprocess"], "check_output",
                                      return_value=str(REPOSITORY / ".git") + "\n"):
                        namespace["export"]("frostbite", root / name / "original", "parity-only")
                    recipe = ResolvedRecipe(canonical({"schema_version": 1, "profile": declared,
                        "model": "not-exported", "reasoning_effort": "not-exported"}))
                    with patch("jaxatari_harness.capsules.catalog", return_value={
                            name: {"file": name + ".json", "source_commit": commit}}):
                        capsule = root / name / "shared"
                        manifest = export(recipe, capsule)
                    original = root / name / "original"
                    self.assertEqual(manifest, json.loads((original / "capsule-manifest.json").read_text()))
                    self.assertEqual(len(manifest), 6)
                    self.assertEqual(set(path.name for path in capsule.iterdir()), set(namespace["PUBLIC_FILES"]))
                    for filename in manifest:
                        self.assertEqual((capsule / filename).read_bytes(),
                                         (original / "capsule" / filename).read_bytes())

    def test_method_defaults_panels_api_and_final_exceptions_are_explicit(self):
        for variant, commit in PINS.items():
            with self.subTest(variant=variant):
                declared = profile(variant)
                original = json.loads(source(commit, declared["source_config"]))
                assets = PROFILES / "assets" / declared["id"]
                provenance = json.loads((assets / "PROVENANCE.json").read_text())
                self.assertEqual(declared["source_commit"], commit)
                self.assertEqual(declared["panels"], original["development_folds"])
                for field, old in (("learning_seconds", "learning_seconds"),
                                   ("learning_native_frames", "native_frame_budget"),
                                   ("final_max_decisions", "evaluation_max_decisions"),
                                   ("final_timeout_seconds", "evaluation_episode_timeout_seconds"),
                                   ("upstream_commit", "upstream_commit")):
                    self.assertEqual(declared[field], original[old])
                self.assertEqual(declared["learning_seconds"], 7200)
                self.assertEqual(declared["learning_native_frames"], 20_000_000 if variant == "a31" else 1_000_000)
                self.assertEqual(declared["final_max_decisions"], 5_000_000 if variant == "a31" else 200_000)
                self.assertEqual(declared["action_repeat"], 4)
                self.assertEqual(declared["sticky_probability"], .25 if variant == "a" else 0)
                self.assertIsNone(declared["startup_noops"])
                self.assertEqual(declared["native_seed_mapping"], "v4-split-first")
                self.assertEqual(declared["final_panel_size"], 20)
                self.assertEqual(declared["policy_format"], "single-file")
                self.assertEqual(declared["selection"], "learner-submitted")
                self.assertEqual(declared["history_capacity"], "fixed-512mib")
                self.assertEqual(declared["panel_contract"], profile("a")["panel_contract"])
                self.assertEqual(declared["completion"], {"required_artifacts": [],
                    "required_folds": {"validation-a": 1, "validation-b": 1}, "stop_certificate": "none"})
                self.assertFalse(declared["research_artifacts_required"])
                self.assertEqual(declared["readiness"], "development-assembly-not-production-qualified")
                self.assertEqual(declared["post_final_identity_drift"], "report-limitations")
                broker = ast.parse(source(commit, PREFIX + "common/broker.py"))
                dispatch = next(node for node in ast.walk(broker)
                                if isinstance(node, ast.FunctionDef) and node.name == "public_dispatch")
                methods = next(ast.literal_eval(node.value) for node in dispatch.body
                               if isinstance(node, ast.Assign) and any(
                                   isinstance(target, ast.Name) and target.id == "methods" for target in node.targets))
                self.assertEqual("history" in methods["experiment"], "public-history" in declared["capabilities"])
                self.assertEqual(declared["public_api"], "baseline-a" if variant == "a" else "baseline-a2")
                self.assertEqual(set(declared["capabilities"]), {"evaluation", "sessions"} |
                                 (set() if variant == "a" else {"public-history"}))
                supervisor = ast.parse(source(commit, PREFIX + "common/supervisor.py"))
                self.assertEqual(declared["hns_reference_status_field"], any(
                    isinstance(node, ast.Constant) and node.value == "hns_reference_status"
                    for node in ast.walk(supervisor)))
                frozen = [ast.literal_eval(node.iter) for node in ast.walk(supervisor)
                          if isinstance(node, ast.For) and isinstance(node.iter, ast.Tuple)
                          and all(isinstance(item, ast.Constant) and isinstance(item.value, str) for item in node.iter.elts)
                          and any(item.value == "LEARNING_REPORT.md" for item in node.iter.elts)]
                self.assertIn(tuple(declared["frozen_research_artifacts"]), frozen)
                self.assertEqual(provenance["method_contract"]["final_seed_rule"],
                                 {"count": 20, "distinct": True, "development_overlap": False})
                if variant != "a":
                    functions = [node for node in supervisor.body if isinstance(node, ast.FunctionDef)
                                 and node.name in ("validate_final_seeds", "validate_action_protocol")]
                    namespace = {"ACTION_REPEAT": 4, "STICKY_PROBABILITY": 0}
                    exec(compile(ast.Module(body=functions, type_ignores=[]), "<pinned-A-final-gates>", "exec"), namespace)
                    native_config = {**original, "evaluation_seeds": list(range(1000, 1020))}
                    namespace["validate_action_protocol"](native_config)
                    namespace["validate_final_seeds"](native_config, set(range(24)))
                    with self.assertRaises(ValueError):
                        namespace["validate_final_seeds"]({**native_config, "evaluation_seeds": [0]}, set(range(24)))
                    namespace["validate_final_seeds"]({**native_config, "game": "kangaroo", "evaluation_seeds": [0]}, set(range(24)))
                    self.assertEqual(provenance["method_contract"]["source_family_final_exception"],
                        {"game": "kangaroo", "sticky_probability": 0, "exact_seeds": [0], "development_overlap": True})

    def test_a32_keeps_exact_private_start_context_and_a3_budget(self):
        declared = profile("a32")
        context = declared["learner_context"]
        self.assertEqual(context["kind"], "isolated-codex-a32")
        self.assertEqual(context["cli_version"], "codex-cli 0.160.0")
        asset = PROFILES / "assets" / declared["id"]
        provenance = json.loads((asset / "PROVENANCE.json").read_text())
        self.assertEqual(provenance["method_contract"]["derived_from"], "570687ae75f6370c764607b6ab82dcd361785637")
        for key in ("model_catalog", "source_adapter"):
            record = context[key]
            actual = (asset / record["asset"]).read_bytes()
            self.assertEqual(actual, source(PINS["a32"], record["source_path"]))
            self.assertEqual(sha256(actual).hexdigest(), record["sha256"])
            self.assertNotIn(record["asset"], declared["capsule"]["public_files"])
        catalog = json.loads((asset / context["model_catalog"]["asset"]).read_text())
        self.assertEqual({model["slug"] for model in catalog["models"]}, {"gpt-6.1-sol", "gpt-5.6-sol"})
        self.assertTrue(all(model["multi_agent_version"] is None for model in catalog["models"]))
        self.assertEqual(declared["learning_native_frames"], profile("a3")["learning_native_frames"])
        self.assertNotEqual(declared["learning_native_frames"], profile("a31")["learning_native_frames"])


if __name__ == "__main__":
    unittest.main()
