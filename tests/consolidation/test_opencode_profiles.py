"""Exact OpenCode shell/native profiles; no backend/model/game execution."""
import ast
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from jaxatari_harness.backends.opencode import public_bridge
from jaxatari_harness.backends.opencode.contracts import (
    bridge_contract, required_rpc, validate_broker_contract,
)
from jaxatari_harness.capsules import export
from jaxatari_harness.recipes import ResolvedRecipe, canonical


REPOSITORY = Path(__file__).resolve().parents[2]
PROFILES = REPOSITORY / "configs/scaffolds"
PREFIX = "research/jaxatari/scaffolds/"
V4 = "98577979e7df84e2a47184a0d013ef7a005cec17"
PINS = {
    "shell": "5d9ba0dbdabe24a3c684c89417d7b740a8e2104a",
    "native": "9f7292a71dc5723d5111aaa5f4ab491994a02e0f",
}


@lru_cache(None)
def source(commit, path):
    return subprocess.check_output(["git", "-C", str(REPOSITORY), "show", f"{commit}:{path}"])


def profile(transport):
    return json.loads((PROFILES / f"opencode-{transport}-frostbite-source-v1.json").read_text())


def class_constants(module, name):
    tree = ast.parse(module)
    declared = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == name)
    return {node.targets[0].id: eval(compile(ast.Expression(node.value), "source-resource", "eval"),
                                   {"__builtins__": {}})
            for node in declared.body if isinstance(node, ast.Assign) and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)}


class OpenCodeProfiles(unittest.TestCase):
    def test_public_assets_and_rendered_capsules_match_each_pinned_exporter(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for transport, commit in PINS.items():
                with self.subTest(transport=transport):
                    declared = profile(transport)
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
                        target = historical / Path(record["source_path"]).relative_to(PREFIX)
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(content)
                    namespace = {"__file__": str(historical / "prepare.py"),
                                 "__name__": "opencode_source_export_for_parity"}
                    exec(compile((historical / "prepare.py").read_bytes(),
                                 str(historical / "prepare.py"), "exec"), namespace)
                    self.assertEqual(declared["capsule"]["public_files"], list(namespace["PUBLIC_FILES"]))
                    # Only the inert private-config Git/Python path is replaced.
                    # Original exporter does not start any backend or simulator.
                    with patch.object(namespace["subprocess"], "check_output",
                                      return_value=str(REPOSITORY / ".git") + "\n"):
                        namespace["export"]("frostbite", root / name / "original", "parity-only")
                    recipe = ResolvedRecipe(canonical({"schema_version": 1, "profile": declared,
                        "model": "not-exported", "reasoning_effort": "not-exported"}))
                    # Root owns catalog/resolver admission; isolate export here.
                    with patch("jaxatari_harness.capsules.catalog", return_value={
                            name: {"file": name + ".json", "source_commit": commit}}):
                        capsule = root / name / "shared"
                        manifest = export(recipe, capsule)
                    original = root / name / "original"
                    self.assertEqual(manifest, json.loads((original / "capsule-manifest.json").read_text()))
                    self.assertEqual(len(manifest), 10)
                    self.assertEqual(set(path.name for path in capsule.iterdir()), set(namespace["PUBLIC_FILES"]))
                    self.assertNotIn("PROVENANCE.json", manifest)
                    for filename in manifest:
                        self.assertEqual((capsule / filename).read_bytes(),
                                         (original / "capsule" / filename).read_bytes())
                    self.assertEqual((capsule / "MEMORY.md").read_bytes(), b"")

    def test_profiles_keep_original_v4_core_and_only_public_native_bridge_contract(self):
        for transport, commit in PINS.items():
            with self.subTest(transport=transport):
                declared = profile(transport)
                original = json.loads(source(commit, declared["source_config"]))
                provenance = json.loads((PROFILES / "assets" / declared["id"] / "PROVENANCE.json").read_text())
                metadata = provenance["method_contract"]
                self.assertEqual(declared["source_commit"], commit)
                self.assertEqual(declared["backend"], "opencode")
                self.assertEqual(declared["public_api"], "classic-v4")
                self.assertEqual(declared["policy_format"], "single-file")
                self.assertEqual(declared["capabilities"], ["evaluation", "sessions", "public-history",
                    "checkpoints", "predictions", "probe"])
                self.assertEqual(declared["panels"], original["development_folds"])
                for field, old in (("learning_seconds", "learning_seconds"),
                                   ("learning_native_frames", "native_frame_budget"),
                                   ("final_max_decisions", "evaluation_max_decisions"),
                                   ("final_timeout_seconds", "evaluation_episode_timeout_seconds"),
                                   ("upstream_commit", "upstream_commit")):
                    self.assertEqual(declared[field], original[old])
                self.assertEqual(declared["completion"], {"required_artifacts": ["MODEL.md", "FRONTIERS.md"],
                    "required_folds": {"model-validation": 1, "promotion": 1},
                    "stop_certificate": "conditional", "stop_field_errors": "generic"})
                self.assertEqual(declared["panel_contract"]["prerequisites"], {"promotion": ["model-validation"]})
                self.assertEqual(declared["action_repeat"], 4)
                self.assertEqual(declared["sticky_probability"], .25)
                self.assertIsNone(declared["startup_noops"])
                self.assertEqual(declared["native_seed_mapping"], "v4-split-first")
                self.assertEqual(declared["history_capacity"], "fixed-512mib")
                self.assertFalse(metadata["journal"])
                self.assertEqual(metadata["observation_version"], original["observation_version"])
                self.assertEqual(metadata["original_v4_core_pin"], V4)
                for path in metadata["byte_identical_v4_modules"]:
                    self.assertEqual(source(commit, PREFIX + path), source(V4, PREFIX + path))
                experiments = class_constants(source(commit, PREFIX + "common/experiments.py"), "Experiments")
                evaluations = class_constants(source(commit, PREFIX + "common/evaluations.py"), "Evaluations")
                limits = metadata["source_runtime_limits"]
                for source_name, name in (("MAX_SESSIONS", "live_sessions"), ("MAX_CHECKPOINTS", "explicit_checkpoints"),
                                          ("MAX_HISTORY_BYTES", "history_bytes"), ("ACTION_CHUNK", "action_chunk"),
                                          ("PAGE_SIZE", "history_page")):
                    self.assertEqual(limits[name], experiments[source_name])
                for source_name, name in (("WORKERS", "evaluation_workers"), ("MAX_JOBS", "evaluation_jobs"),
                                          ("MAX_ACTIVE_JOBS", "active_evaluation_jobs")):
                    self.assertEqual(limits[name], evaluations[source_name])
                options = declared["backend_options"]
                self.assertEqual(options["transport"], transport)
                self.assertEqual(options["context_profile"], "legacy")
                if transport == "shell":
                    self.assertEqual(set(options), {"transport", "context_profile"})
                    self.assertEqual(metadata["expected_tool_names"], ["capsule_shell"])
                else:
                    raw = options["bridge_contract"]
                    self.assertEqual(set(raw), {"operations", "folds", "exploration_seeds",
                                               "required_research_artifacts", "stop_rule"})
                    contract = bridge_contract(raw)
                    self.assertEqual(contract["research_methods"], [])
                    self.assertEqual(contract["folds"], list(original["development_folds"]))
                    self.assertEqual(contract["exploration_seeds"], original["development_folds"]["exploration"])
                    self.assertEqual(contract["required_research_artifacts"], declared["completion"]["required_artifacts"])
                    self.assertEqual(contract["stop_rule"], "v4-voluntary")
                    self.assertEqual(metadata["expected_tool_names"], ["capsule_shell"] +
                                     ["research_" + operation for operation in contract["operations"]])
                    rpc = required_rpc(contract)
                    self.assertEqual(rpc, {"status": {None}, "evaluation": {"submit", "result", "cancel", "release"},
                                           "experiment": {"history"}, "probe": {None}})
                    broker = SimpleNamespace(public_contract={"folds": contract["folds"], "rpc": rpc})
                    validate_broker_contract(contract, broker)
                    del rpc["probe"]
                    with self.assertRaisesRegex(ValueError, "unsupported public RPC: probe"):
                        validate_broker_contract(contract, broker)

    def test_native_profile_routes_exact_public_requests_without_private_config(self):
        contract = bridge_contract(profile("native")["backend_options"]["bridge_contract"])
        with tempfile.TemporaryDirectory() as temporary:
            capsule = Path(temporary).resolve()
            policy = "class Policy:\n def act(self, observation): return 0\n"
            (capsule / "policy.py").write_text(policy)
            with patch.object(public_bridge, "CAPSULE", capsule), \
                 patch.object(public_bridge, "BRIDGE_CONTRACT", contract), \
                 patch.object(public_bridge, "exchange", side_effect=lambda request: request):
                request = public_bridge.dispatch("evaluate", {"fold": "promotion", "workers": 2})
                self.assertEqual(request, {"op": "evaluation", "method": "submit", "source": policy,
                    "fold": "promotion", "seeds": None, "max_decisions": 3000, "workers": 2})
                self.assertEqual(public_bridge.dispatch("history", {"history": "opaque", "count": 128}),
                    {"op": "experiment", "method": "history", "history": "opaque", "start": 0, "count": 128, "fields": None})
                self.assertEqual(public_bridge.dispatch("probe", {"checkpoint": "opaque", "actions": [[0] * 256]})["actions"], [[0] * 256])
                with self.assertRaisesRegex(ValueError, "1..256"):
                    public_bridge.dispatch("probe", {"checkpoint": "opaque", "actions": [[0] * 257]})
                # Historical native layer leaves branch-count validation to the
                # unchanged v4 broker; it neither widens nor silently trims it.
                self.assertEqual(len(public_bridge.dispatch("probe", {
                    "checkpoint": "opaque", "actions": [[0]] * 9})["actions"]), 9)
                with self.assertRaisesRegex(ValueError, "outside declared"):
                    public_bridge.dispatch("research_extension", {"op": "research", "method": "submit"})


if __name__ == "__main__":
    unittest.main()
