"""Exact minimal profiles and capsule exports; no learner, game or registry."""
import ast
from contextlib import nullcontext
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
    "v1": "8f3d70f325ee7faf2a3f914b39aea0651b71edd2",
    "v1-dense": "ddcadd376efe4cef80e6623c32183763a6ee36bf",
    "v2": "fd157da1fd88b0b2d412b1f1da1df73304790334",
}


@lru_cache(None)
def source(commit, path):
    return subprocess.check_output(["git", "-C", str(REPOSITORY), "show", f"{commit}:{path}"])


def profile(variant):
    return json.loads((PROFILES / f"{variant}-frostbite-source-v1.json").read_text())


def definition(tree, name):
    return next(node for node in ast.walk(tree)
                if isinstance(node, (ast.ClassDef, ast.FunctionDef)) and node.name == name)


class MinimalProfiles(unittest.TestCase):
    def test_public_assets_and_rendered_capsules_match_exact_source_exporters(self):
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
                    records += [(None, record) for key, record in provenance.items()
                                if key.startswith("source_") and isinstance(record, dict)]
                    for filename, record in records:
                        content = source(commit, record["source_path"])
                        self.assertEqual(sha256(content).hexdigest(), record["sha256"])
                        if filename:
                            self.assertEqual((assets / filename).read_bytes(), content)
                        if record["source_path"].startswith(PREFIX):
                            target = historical / Path(record["source_path"]).relative_to(PREFIX)
                            target.parent.mkdir(parents=True, exist_ok=True)
                            target.write_bytes(content)
                    namespace = {"__file__": str(historical / "prepare.py"),
                                 "__name__": "minimal_source_export_for_parity"}
                    exec(compile((historical / "prepare.py").read_bytes(),
                                 str(historical / "prepare.py"), "exec"), namespace)
                    self.assertEqual(declared["capsule"]["public_files"], list(namespace["PUBLIC_FILES"]))
                    # v2's exporter resolves only its inert private-config Python
                    # path here; this does not invoke supervisor preflight.
                    substitute = (patch.object(namespace["subprocess"], "check_output",
                                               return_value=str(REPOSITORY / ".git") + "\n")
                                  if "subprocess" in namespace else nullcontext())
                    with substitute:
                        namespace["export"]("frostbite", root / name / "original", "parity-only")
                    recipe = ResolvedRecipe(canonical({"schema_version": 1, "profile": declared,
                        "model": "not-exported", "reasoning_effort": "not-exported"}))
                    # Root separately admits/validates these new profiles. This
                    # check isolates their export contract from catalog changes.
                    with patch("jaxatari_harness.capsules.catalog", return_value={
                            name: {"file": name + ".json", "source_commit": commit}}):
                        capsule = root / name / "shared"
                        manifest = export(recipe, capsule)
                    original = root / name / "original"
                    self.assertEqual(manifest, json.loads((original / "capsule-manifest.json").read_text()))
                    self.assertEqual(len(manifest), 6)
                    self.assertEqual(set(path.name for path in capsule.iterdir()), set(namespace["PUBLIC_FILES"]))
                    self.assertNotIn("environment.py", manifest)
                    self.assertNotIn("PROVENANCE.json", manifest)
                    for filename in manifest:
                        self.assertEqual((capsule / filename).read_bytes(),
                                         (original / "capsule" / filename).read_bytes())
                    self.assertEqual((capsule / "MEMORY.md").read_bytes(), b"")

    def test_method_defaults_checkpoint_differences_and_final_contract(self):
        for variant, commit in PINS.items():
            with self.subTest(variant=variant):
                declared = profile(variant)
                original = json.loads(source(commit, declared["source_config"]))
                provenance = json.loads((PROFILES / "assets" / declared["id"] / "PROVENANCE.json").read_text())
                metadata = provenance["method_contract"]
                self.assertEqual(declared["source_commit"], commit)
                for field, old in (("learning_seconds", "learning_seconds"),
                                   ("learning_native_frames", "native_frame_budget"),
                                   ("final_max_decisions", "evaluation_max_decisions"),
                                   ("final_timeout_seconds", "evaluation_episode_timeout_seconds"),
                                   ("upstream_commit", "upstream_commit")):
                    self.assertEqual(declared[field], original[old])
                self.assertEqual(declared["panels"], {"exploration": original["development_seeds"]})
                self.assertEqual(declared["panels"]["exploration"], list(range(8)))
                self.assertEqual(declared["panel_contract"], {"reusable_kind": "exploration",
                    "max_reusable_seeds": 8, "max_selection_seeds": 8,
                    "max_protected_seeds": 8, "prerequisites": {}})
                self.assertEqual(declared["completion"], {"required_artifacts": [],
                    "required_folds": {}, "stop_certificate": "none"})
                self.assertFalse(declared["research_artifacts_required"])
                self.assertEqual(declared["public_api"], "minimal-v1")
                self.assertEqual(declared["capabilities"], ["evaluation", "probe"])
                self.assertEqual(declared["minimal_contract"], {
                    "checkpoint_windows": "fixed" if variant == "v1" else "selectable",
                    "isolated_preflight": variant == "v2"})
                self.assertNotIn("history_capacity", declared)
                self.assertEqual(declared["policy_format"], "single-file")
                self.assertEqual(declared["selection"], "learner-submitted")
                self.assertEqual(declared["return_aggregation"], "completed")
                self.assertEqual(declared["final_panel_size"], 20)
                self.assertEqual(declared["frozen_research_artifacts"], ["LEARNING_REPORT.md"])
                self.assertEqual(declared["post_final_identity_drift"], "report-limitations")
                self.assertIsNone(declared["startup_noops"])
                self.assertEqual(declared["native_seed_mapping"], "v4-split-first")
                runtime = ast.parse(source(commit, PREFIX + "common/runtime.py"))
                advance = definition(runtime, "make_advance")
                self.assertEqual([declared["action_repeat"], declared["sticky_probability"]],
                                 [ast.literal_eval(node) for node in advance.args.defaults])
                self.assertEqual(metadata["observation_version"], original["observation_version"])
                self.assertEqual(metadata["diagnostic_access"], original["diagnostic_access"])
                broker_text = source(commit, PREFIX + "common/broker.py").decode()
                broker = ast.parse(broker_text)
                constructor = definition(definition(broker, "Broker"), "__init__")
                runtime_call = next(node for node in ast.walk(constructor)
                                    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                                    and node.func.id == "Runtime")
                runtime_args = {node.arg: ast.literal_eval(node.value) for node in runtime_call.keywords}
                self.assertEqual(runtime_args["max_decisions"], metadata["runtime_limits"]["learning_max_decisions"])
                self.assertEqual(runtime_args["max_snapshots"], metadata["runtime_limits"]["snapshot_capacity"])
                self.assertTrue(runtime_args["training"])
                evaluate = definition(definition(broker, "Broker"), "evaluate")
                names = {node.id for node in ast.walk(evaluate) if isinstance(node, ast.Name)}
                self.assertEqual("validator" in names, declared["minimal_contract"]["isolated_preflight"])
                lab = ast.parse(source(commit, PREFIX + "template/lab.py"))
                arguments = {node.args[0].value for node in ast.walk(definition(lab, "build_parser"))
                             if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                             and node.func.attr == "add_argument" and node.args
                             and isinstance(node.args[0], ast.Constant)}
                self.assertEqual("--checkpoint-stride" in arguments, variant != "v1")
                self.assertEqual("--event-retention" in arguments, variant != "v1")
                self.assertEqual("--verbose" in arguments, variant == "v2")
                supervisor = source(commit, PREFIX + "common/supervisor.py").decode()
                self.assertIn('if (capsule/"LEARNING_REPORT.md").is_file():', supervisor)
                self.assertNotIn('frozen/"MEMORY.md"', supervisor)
                self.assertIn('policy.stat().st_size>200_000', supervisor)
                self.assertEqual(metadata["final_policy"]["max_source_bytes"], 200_000)
                self.assertEqual(metadata["final_seed_rule"], {
                    "count": 20, "distinct": True, "development_overlap": False})
                self.assertIn('len(seeds) != 20 or len(set(seeds)) != 20', supervisor)
                self.assertIn('s in range(8)', supervisor)
                self.assertIn("if len(values)==20:summary['completed_returns_iqm']=sum(values[5:15])/10", supervisor)
                self.assertEqual(metadata["scoring"]["iqm_completed_count"], 20)
                self.assertEqual(metadata["scoring"]["iqm_slice"], [5, 15])
                self.assertIn('if r.get(\'status\')==\'completed\'', supervisor)
                self.assertNotIn("hns", supervisor.lower())
                self.assertFalse(metadata["scoring"]["human_normalization"])
                if variant == "v2":
                    self.assertIn('learner_runtime.prepare(capsule', supervisor)
                    self.assertIn('Path(config["learner_python"]).absolute() != LOCAL / "venv/bin/python"', supervisor)
                    adapter = source(commit, PREFIX + "common/learner_runtime.py").decode()
                    self.assertIn('info["major_minor"] != [3, 12]', adapter)
                    self.assertIn('allow_login_shell=false', adapter)
                    self.assertIn('forbidden source readable:', adapter)
                    self.assertIn('verified-python-3.12', metadata["required_trusted_adapters"])

    def test_frostbite_sensor_branch_and_common_helpers_match_shared_core(self):
        shared = ast.parse((REPOSITORY / "src/jaxatari_harness/environments/projection.py").read_text())
        for commit in PINS.values():
            old = ast.parse(source(commit, PREFIX + "common/projection.py"))
            with self.subTest(commit=commit):
                for name in ("row", "obj", "hud"):
                    self.assertEqual(ast.dump(definition(old, name)), ast.dump(definition(shared, name)))
                def frostbite(tree):
                    return next(node.body for node in ast.walk(definition(tree, "pack"))
                                if isinstance(node, ast.If) and isinstance(node.test, ast.Compare)
                                and any(isinstance(item, ast.Constant) and item.value == "frostbite"
                                        for item in node.test.comparators))
                self.assertEqual([ast.dump(node) for node in frostbite(old)],
                                 [ast.dump(node) for node in frostbite(shared)])
                old_decode, shared_decode = definition(old, "decode"), definition(shared, "decode")
                # Shared games add category-specific sorting, but Frostbite
                # keeps the exact public row decoder and return shape.
                self.assertEqual(ast.dump(old_decode.body[1]), ast.dump(shared_decode.body[1]))
                self.assertEqual(ast.dump(old_decode.body[-1]), ast.dump(shared_decode.body[-1]))
                def categories(tree):
                    return next(ast.literal_eval(node.value) for node in tree.body
                                if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                                and node.targets[0].id == "CATEGORIES")
                old_categories = categories(old)
                self.assertEqual(categories(shared)[:len(old_categories)], old_categories)


if __name__ == "__main__":
    unittest.main()
