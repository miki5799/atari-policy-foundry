"""Source-parity checks for the three session profiles; no native execution."""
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
    "v3": "3d6c1ba04110cd77515e76f681e1dbb3984e7fac",
    "v301": "c3175adb24a8c14735f7804d7ffbfb933db88634",
    "v302": "dfdeb0549d52ab0c4e62b5e54df56cd3ffc32851",
}


def source(commit, path):
    return subprocess.check_output(["git", "-C", str(REPOSITORY), "show", f"{commit}:{path}"])


def profile(variant):
    return json.loads((PROFILES / f"{variant}-frostbite-source-v1.json").read_text())


def class_constants(module, name):
    """Evaluate only literal resource arithmetic, never import trusted runtime."""
    declared = next(node for node in ast.parse(module).body
                    if isinstance(node, ast.ClassDef) and node.name == name)
    expressions = {node.targets[0].id: node.value for node in declared.body
                   if isinstance(node, ast.Assign) and len(node.targets) == 1
                   and isinstance(node.targets[0], ast.Name)}
    return {key: eval(compile(ast.Expression(value), "resource-constant", "eval"),
                      {"__builtins__": {}}) for key, value in expressions.items()}


class SessionProfiles(unittest.TestCase):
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
                    records = [(filename, record) for filename, record in provenance["files"].items()]
                    records += [(None, record) for key, record in provenance.items() if key.startswith("source_")
                                and isinstance(record, dict)]
                    for filename, record in records:
                        content = source(commit, record["source_path"])
                        self.assertEqual(sha256(content).hexdigest(), record["sha256"])
                        if filename:
                            self.assertEqual((assets / filename).read_bytes(), content)
                        target = historical / Path(record["source_path"]).relative_to(PREFIX)
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(content)
                    namespace = {"__file__": str(historical / "prepare.py"),
                                 "__name__": "historical_exporter_for_parity"}
                    exec(compile((historical / "prepare.py").read_bytes(),
                                 str(historical / "prepare.py"), "exec"), namespace)
                    self.assertEqual(declared["capsule"]["public_files"], list(namespace["PUBLIC_FILES"]))
                    self.assertEqual(len(namespace["PUBLIC_FILES"]), 7)
                    # Only the exporter's inert coordinator-config interpreter
                    # path is replaced. No registry or runtime is accessed.
                    with patch.object(namespace["subprocess"], "check_output",
                                      return_value=str(REPOSITORY / ".git") + "\n"):
                        namespace["export"]("frostbite", root / name / "original", "parity-only")
                    recipe = ResolvedRecipe(canonical({"schema_version": 1, "profile": declared,
                                                       "model": "not-exported", "reasoning_effort": "not-exported"}))
                    # Catalog admission/core support are integrated by root;
                    # isolate the public export contract of these new assets.
                    with patch("jaxatari_harness.capsules.catalog", return_value={
                            name: {"file": name + ".json", "source_commit": commit}}):
                        capsule = root / name / "common-capsule"
                        actual = export(recipe, capsule)
                    original = root / name / "original"
                    self.assertEqual(actual, json.loads((original / "capsule-manifest.json").read_text()))
                    self.assertEqual(set(actual), set(namespace["PUBLIC_FILES"]))
                    for filename in actual:
                        self.assertEqual((capsule / filename).read_bytes(),
                                         (original / "capsule" / filename).read_bytes())
                    self.assertEqual((capsule / "MEMORY.md").read_bytes(), b"")

    def test_profile_declarations_follow_source_defaults_and_session_deltas(self):
        for variant, commit in PINS.items():
            with self.subTest(variant=variant):
                declared = profile(variant)
                original = json.loads(source(commit, declared["source_config"]))
                self.assertEqual(declared["source_commit"], commit)
                for field, old in (("learning_seconds", "learning_seconds"),
                                   ("learning_native_frames", "native_frame_budget"),
                                   ("final_max_decisions", "evaluation_max_decisions"),
                                   ("final_timeout_seconds", "evaluation_episode_timeout_seconds"),
                                   ("upstream_commit", "upstream_commit")):
                    self.assertEqual(declared[field], original[old])
                self.assertEqual(declared["panels"], {"exploration": original["development_seeds"]})
                self.assertEqual(declared["panels"]["exploration"], list(range(8)))
                self.assertEqual(declared["panel_contract"], {
                    "reusable_kind": "exploration", "max_reusable_seeds": 8,
                    "max_selection_seeds": 8, "max_protected_seeds": 8, "prerequisites": {}})
                self.assertEqual(declared["completion"], {
                    "required_artifacts": [], "required_folds": {}, "stop_certificate": "none"})
                self.assertFalse(declared["research_artifacts_required"])
                self.assertEqual(declared["public_api"], "sessions-v3")
                self.assertEqual(declared["policy_format"], "single-file")
                self.assertEqual(declared["capabilities"], [
                    "evaluation", "sessions", "public-history", "checkpoints", "probe"])
                self.assertEqual(declared["evaluation_protocol"], "pool-retained")
                self.assertEqual(declared["final_panel_size"], 20)
                self.assertEqual(declared["frozen_research_artifacts"], ["MEMORY.md", "LEARNING_REPORT.md"])
                supervisor = source(commit, PREFIX + "common/supervisor.py").decode()
                for filename in declared["frozen_research_artifacts"]:
                    self.assertIn(f'if (capsule/"{filename}").is_file():', supervisor)
                    self.assertIn(f'frozen/"{filename}"', supervisor)
                self.assertNotIn("continuation_metadata", declared)
                self.assertNotIn("parent_policy.py", declared["capsule"]["public_files"])
                self.assertIsNone(declared["startup_noops"])
                self.assertEqual(declared["native_seed_mapping"], "v4-split-first")
                self.assertEqual(declared["action_repeat"], 4)
                self.assertEqual(declared["sticky_probability"], .25)
                capacity = 512 if variant == "v302" else 256
                self.assertEqual(declared["history_capacity"], f"fixed-{capacity}mib")
                constants = class_constants(source(commit, PREFIX + "common/experiments.py"), "Experiments")
                self.assertEqual(constants["MAX_HISTORY_BYTES"], capacity * 1024**2)
                public = ast.parse(source(commit, PREFIX + "template/environment.py"))
                definitions = {node.name for node in public.body if isinstance(node, (ast.ClassDef, ast.FunctionDef))}
                asynchronous = {"Evaluation", "submit_evaluation"}.issubset(definitions)
                self.assertEqual(declared["asynchronous_evaluation"], asynchronous)
                self.assertEqual(asynchronous, variant != "v3")
                if asynchronous:
                    constants = class_constants(source(commit, PREFIX + "common/evaluations.py"), "Evaluations")
                    self.assertEqual(constants, {"WORKERS": 2, "MAX_JOBS": 32, "MAX_ACTIVE_JOBS": 4, "CHUNK": 64})
        self.assertEqual(source(PINS["v301"], PREFIX + "template/environment.py"),
                         source(PINS["v302"], PREFIX + "template/environment.py"))
        self.assertEqual(source(PINS["v301"], PREFIX + "common/evaluations.py"),
                         source(PINS["v302"], PREFIX + "common/evaluations.py"))


if __name__ == "__main__":
    unittest.main()
