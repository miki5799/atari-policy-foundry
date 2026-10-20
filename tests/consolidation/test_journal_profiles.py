"""Pinned journal capsule/source comparison; no game, model or registry access."""
import ast
from functools import lru_cache
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from jaxatari_harness.backends.opencode.contracts import (
    JOURNAL_HOOKS, TOOL_NAMES, bridge_contract, required_rpc, validate_broker_contract,
)
from jaxatari_harness.capsules import export
from jaxatari_harness.recipes import ResolvedRecipe, canonical


REPOSITORY = Path(__file__).resolve().parents[2]
PROFILES = REPOSITORY / "configs/scaffolds"
PREFIX = "research/jaxatari/scaffolds/"
STUDY_PATH = "research/jaxatari/studies/kingkong-journal-pilot-v2/"
JOURNAL = "73f2f88fbcb489520164a4e1b375e27313593260"
CONTEXT = "2722a5b53641e9954df2ba7812f389d8fdeab279"
STUDY = "edb8e4fbd39d0423b96964a44922a1d8d286f0d1"
FOUNDATION = "9e4afc0452305f2cf712a25a36833309c4c8a6ac"
CASES = {
    "opencode-journal-frostbite-source-v1": (JOURNAL, "integrated"),
    "opencode-journal-full-frostbite-source-v1": (CONTEXT, "full"),
    "opencode-journal-compact-frostbite-source-v1": (CONTEXT, "compact"),
    "foundation-voluntary-journal-frostbite-source-v1": (STUDY, None),
}


@lru_cache(None)
def source(commit, path):
    return subprocess.check_output(["git", "-C", str(REPOSITORY), "show", f"{commit}:{path}"])


def profile(name):
    return json.loads((PROFILES / (name + ".json")).read_text())


def provenance(name):
    return json.loads((PROFILES / "assets" / name / "PROVENANCE.json").read_text())


def original_export(root, name, metadata):
    """Run only the exact pure exporter with inert config paths and no auth read."""
    historical = root / name / "historical-source"
    historical.mkdir(parents=True)
    records = list(metadata["files"].values())
    records += [value for key, value in metadata.items()
                if key.startswith("source_") and isinstance(value, dict)]
    records += list(metadata.get("exporter_source_closure", {}).values())
    records += list(metadata.get("trusted_files", {}).values())
    for record in records:
        if not record["source_path"].startswith(PREFIX):
            continue
        content = source(record["source_commit"], record["source_path"])
        target = historical / Path(record["source_path"]).relative_to(PREFIX)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    namespace = {"__file__": str(historical / "prepare.py"),
                 "__name__": "journal_source_export_for_parity"}
    old_path = sys.path[:]
    isolated_modules = ("learner_context", "storage_contract", "telemetry_contract",
                        "telemetry", "scoring_contract", "result_contract")
    prior = {key: sys.modules.pop(key) for key in isolated_modules if key in sys.modules}
    try:
        exec(compile((historical / "prepare.py").read_bytes(), str(historical / "prepare.py"), "exec"), namespace)
        runtime_pin = metadata.get("source_runtime_commit", metadata["source_commit"])
        def git_config(arguments, **kwargs):
            if "--abbrev-ref" in arguments:
                return "HEAD\n"
            if "--git-common-dir" in arguments:
                return str(root / "inert-git") + "\n"
            if arguments[-1] == "HEAD":
                return runtime_pin + "\n"
            raise AssertionError("Exporter attempted unexpected subprocess: " + repr(arguments))
        resources = {}
        if metadata.get("source_runtime_commit"):
            resources = dict(codex_executable="/usr/bin/false", learning_frames=100000,
                safety_seconds=7200, final_episode_frames=200000, final_episodes=4,
                instrumented=True, telemetry_log_bytes=1073741824,
                telemetry_event_slots=65536, telemetry_streams=32)
        with patch.object(namespace["subprocess"], "check_output", side_effect=git_config), \
             patch.dict(os.environ, {"CODEX_HOME": str(root / "unused-auth-home")}):
            config = namespace["export"]("frostbite", root / name / "original", "parity-only", **resources)
        composition = namespace["contract_metadata"](config) if resources else None
        return root / name / "original" / "capsule", composition
    finally:
        sys.path[:] = old_path
        for key in isolated_modules:
            sys.modules.pop(key, None)
        sys.modules.update(prior)


def constants(data, class_name):
    declared = next(node for node in ast.parse(data).body
                    if isinstance(node, ast.ClassDef) and node.name == class_name)
    return {node.targets[0].id: eval(compile(ast.Expression(node.value), "source-limit", "eval"),
                                    {"__builtins__": {}})
            for node in declared.body if isinstance(node, ast.Assign) and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)}


class JournalProfiles(unittest.TestCase):
    def test_all_capsules_equal_original_exports_with_only_exact_foundation_run_append(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name, (commit, context) in CASES.items():
                with self.subTest(profile=name):
                    declared, metadata = profile(name), provenance(name)
                    assets = PROFILES / "assets" / name
                    self.assertEqual(declared["source_commit"], commit)
                    self.assertEqual(metadata["source_commit"], commit)
                    records = list(metadata["files"].items()) + list(metadata.get("trusted_files", {}).items())
                    for filename, record in records:
                        content = source(record["source_commit"], record["source_path"])
                        self.assertEqual(sha256(content).hexdigest(), record.get("source_sha256", record["sha256"]))
                        self.assertEqual(sha256((assets / filename).read_bytes()).hexdigest(), record["sha256"])
                        if "source_sha256" not in record:
                            self.assertEqual((assets / filename).read_bytes(), content)
                    for key, record in metadata.items():
                        if key.startswith("source_") and isinstance(record, dict):
                            self.assertEqual(sha256(source(record["source_commit"], record["source_path"])).hexdigest(), record["sha256"])
                    original, composition = original_export(root, name, metadata)
                    original_files = {path.name: path.read_bytes() for path in original.iterdir()}
                    if context is None:
                        self.assertEqual(composition, declared["foundation_contract"])
                        original_files["RUN.md"] += source(STUDY, STUDY_PATH + "JOURNAL_INSTRUCTION.txt")
                    recipe = ResolvedRecipe(canonical({"schema_version": 1, "profile": declared,
                        "model": "not-exported", "reasoning_effort": "not-exported"}))
                    # Catalog/resolver admission belongs to root integration.
                    with patch("jaxatari_harness.capsules.catalog", return_value={
                            name: {"file": name + ".json", "source_commit": commit}}):
                        capsule = root / name / "shared"
                        manifest = export(recipe, capsule)
                    self.assertEqual(set(manifest), set(declared["capsule"]["public_files"]))
                    self.assertEqual(manifest, {filename: sha256(content).hexdigest()
                                               for filename, content in original_files.items()})
                    self.assertEqual({path.name: path.read_bytes() for path in capsule.iterdir()}, original_files)
                    self.assertEqual(len(manifest), 8 if context else 6)
                    self.assertFalse(set(manifest) & {"PROVENANCE.json", "SOURCE_CONFIG.json", "SCHEMA.md"})
                    if context:
                        self.assertEqual((capsule / "MEMORY.md").read_bytes(), b"")
                        self.assertFalse(set(manifest) & {"MODEL.md", "FRONTIERS.md", "STOP.json"})

    def test_enforced_profiles_replace_v4_gates_and_declare_public_journal_transport(self):
        for name, (commit, context) in CASES.items():
            if context is None:
                continue
            with self.subTest(profile=name):
                declared, metadata = profile(name), provenance(name)["method_contract"]
                original = json.loads(source(commit, declared["source_config"]))
                self.assertEqual(declared["journal_contract"], "opencode-reimagined-v1")
                self.assertEqual(declared["journal_failure"], "descriptive-current-policy")
                self.assertEqual(declared["completion"], {"required_artifacts": [], "required_folds": {}, "stop_certificate": "none"})
                self.assertFalse(declared["research_artifacts_required"])
                self.assertEqual(declared["public_api"], "classic-v4")
                self.assertEqual(declared["panels"], original["development_folds"])
                self.assertEqual(declared["learning_native_frames"], original["native_frame_budget"])
                self.assertEqual(declared["learning_seconds"], original["learning_seconds"])
                self.assertEqual(declared["final_max_decisions"], original["evaluation_max_decisions"])
                self.assertEqual(declared["final_timeout_seconds"], original["evaluation_episode_timeout_seconds"])
                options = declared["backend_options"]
                self.assertEqual((options["transport"], options["context_profile"]), ("native", context))
                contract = bridge_contract(options["bridge_contract"])
                self.assertEqual(set(contract), {"operations", "folds", "exploration_seeds", "required_research_artifacts", "stop_rule", "research_methods"})
                self.assertEqual(contract["operations"], ["status", "evaluate", "evaluation_job", "history", "probe", "research_extension"])
                self.assertEqual(contract["research_methods"], ["declare", "result", "context", "submit"])
                self.assertEqual(contract["required_research_artifacts"], [])
                self.assertEqual(contract["stop_rule"], "none")
                self.assertEqual(metadata["expected_tool_names"], ["capsule_shell"] + [TOOL_NAMES[key] for key in contract["operations"]])
                advertised = {"folds": contract["folds"], "rpc": required_rpc(contract), "journal_hooks": list(JOURNAL_HOOKS)}
                validate_broker_contract(contract, SimpleNamespace(public_contract=advertised), context_profile=context)
                advertised["journal_hooks"].remove("accepted-source-freeze")
                with self.assertRaisesRegex(ValueError, "separate broker journal/submission/freeze hooks"):
                    validate_broker_contract(contract, SimpleNamespace(public_contract=advertised), context_profile=context)
                plugin = source(commit, PREFIX + "opencode_integration/plugin.mjs").decode()
                self.assertIn("delete integration.tools.research_validate_submission", plugin)
                self.assertIn("delete integration.tools.research_write_stop", plugin)
                if context == "integrated":
                    self.assertNotIn("CONTEXT_INSTRUCTION", plugin)
                    self.assertIn("JSON.stringify(projection)", plugin)
                else:
                    self.assertIn("output.system.push(CONTEXT_INSTRUCTION)", plugin)
                    self.assertIn("<public_research_snapshot>", plugin)
                    self.assertIn("projectContext(JSON.parse(answer.output), profile)", plugin)
                limits = metadata["source_runtime_limits"]
                experiments = constants(source(commit, PREFIX + "common/experiments.py"), "Experiments")
                evaluations = constants(source(commit, PREFIX + "common/evaluations.py"), "Evaluations")
                for old, key in [("MAX_SESSIONS", "live_sessions"), ("MAX_CHECKPOINTS", "explicit_checkpoints"),
                                 ("MAX_HISTORY_BYTES", "history_bytes"), ("ACTION_CHUNK", "action_chunk"), ("PAGE_SIZE", "history_page")]:
                    self.assertEqual(limits[key], experiments[old])
                for old, key in [("WORKERS", "evaluation_workers"), ("MAX_JOBS", "evaluation_jobs"), ("MAX_ACTIVE_JOBS", "active_evaluation_jobs")]:
                    self.assertEqual(limits[key], evaluations[old])
                supervisor = source(commit, PREFIX + "common/supervisor.py").decode()
                self.assertIn('policy=(private/"accepted-policy.py") if research and research.accepted else capsule/"policy.py"', supervisor)
                self.assertIn('"evaluation_role": "confirmatory_for_accepted_artifact" if certificate else "descriptive_contract_failure"', supervisor)
                self.assertIn('if not certificate: summary["status"] = "completed_with_limitations"', supervisor)
                self.assertEqual(metadata["freeze"]["unaccepted_exit_code_gate"], None)
                self.assertTrue(metadata["completion_replaces_v4_artifact_fold_and_stop_gates"])

    def test_foundation_is_instruction_only_over_exact_separately_declared_runtime_composition(self):
        name = "foundation-voluntary-journal-frostbite-source-v1"
        declared, metadata = profile(name), provenance(name)
        original = json.loads(source(STUDY, STUDY_PATH + "contract.json"))
        self.assertEqual(declared["journal_contract"], "foundation-voluntary-journal-v2")
        self.assertEqual(declared["source_runtime_commit"], original["runtime"]["source_commit"])
        self.assertEqual(declared["foundation_contract"], original["common_composition"])
        self.assertEqual(len(declared["foundation_contract"]), 22)
        self.assertEqual(declared["backend"], "codex")
        self.assertNotIn("backend_options", declared)
        self.assertNotIn("journal_failure", declared)
        self.assertFalse(metadata["method_contract"]["enforced"])
        self.assertFalse(metadata["method_contract"]["adds_public_tools"])
        self.assertFalse(metadata["method_contract"]["adds_automatic_context"])
        self.assertFalse(metadata["method_contract"]["adds_acceptance_or_stop_gates"])
        self.assertFalse(metadata["method_contract"]["changes_candidate_selection"])
        self.assertEqual(metadata["method_contract"]["only_journal_public_delta"], original["intervention"]["only_public_file_difference"])
        instruction = source(STUDY, STUDY_PATH + "JOURNAL_INSTRUCTION.txt")
        self.assertEqual(sha256(instruction).hexdigest(), original["intervention"]["instruction_sha256"])
        self.assertEqual(declared["completion"], {"required_artifacts": [],
            "required_folds": {"validation-a": 1, "validation-b": 1}, "stop_certificate": "none"})
        self.assertEqual(declared["termination_contract"], "verified-known-owned-tree-9e4")
        self.assertEqual(declared["learner_context"]["kind"], "isolated-codex-foundation-telemetry-9e4")
        self.assertEqual((declared["learning_native_frames"], declared["final_max_decisions"], declared["final_panel_size"]), (100000, 50000, 4))
        # The source study binds Kingkong; this separate representative profile
        # binds source-supported Frostbite without claiming allocation/evidence.
        self.assertEqual(metadata["method_contract"]["source_study_game"], "kingkong")
        self.assertEqual(declared["game"], "frostbite")
        for relative, record in metadata["exporter_source_closure"].items():
            self.assertEqual(record["source_commit"], FOUNDATION)
            self.assertEqual(record["source_path"], PREFIX + relative)
            self.assertEqual(record["sha256"], sha256(source(FOUNDATION, PREFIX + relative)).hexdigest())


if __name__ == "__main__":
    unittest.main()
