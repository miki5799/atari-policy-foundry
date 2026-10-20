"""Shared Foundation/Pi rendering against inert exact source exporters."""
from functools import lru_cache
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from jaxatari_harness.capsules import export
from jaxatari_harness.recipes import ResolvedRecipe, canonical


ROOT = Path(__file__).resolve().parents[2]
PROFILES = ROOT / "configs/scaffolds"
PREFIX = "research/jaxatari/scaffolds/"
JOURNAL = "foundation-voluntary-journal-frostbite-source-v1"
PI_FOUNDATION = "pi-foundation-frostbite-source-v1"
PI_HISTORY = ("pi-v1-frostbite-source-v1", "pi-events-v2-frostbite-source-v1")
ISOLATED_MODULES = ("learner_context", "storage_contract", "scoring_contract",
                    "result_contract", "telemetry_contract", "telemetry")
STORAGE_SOURCES = ("learner_context.py", "storage_contract.py", "durable_broker.py",
                   "broker.py", "experiments.py", "supervisor.py", "evaluations.py",
                   "result_contract.py", "scoring_contract.py")


@lru_cache(None)
def source(commit, path):
    return subprocess.check_output(["git", "-C", str(ROOT), "show", commit + ":" + path])


def declared(name):
    return json.loads((PROFILES / (name + ".json")).read_text())


def shared_export(profile, destination, *, assets_root=None):
    recipe = ResolvedRecipe(canonical({"schema_version": 1, "profile": profile,
        "model": "private-model-marker", "reasoning_effort": "private-effort-marker"}))
    # Capsule parity does not admit either Foundation composition to execution.
    with patch("jaxatari_harness.capsules.catalog", return_value={profile["id"]: {
            "file": profile["id"] + ".json", "source_commit": profile["source_commit"]}}):
        return export(recipe, destination, assets_root=assets_root)


def original_export(root, profile):
    """Execute the exact export/configuration with only inert Git path answers.

    Pi's source Codex path renders the same public files without its private SDK
    inspection. No source start/reservation function is called. Source dependency
    files are retained for hashing but runtime/game modules are never imported.
    """
    name = profile["id"]
    assets = PROFILES / "assets" / name
    metadata = json.loads((assets / "PROVENANCE.json").read_text())
    commit = profile.get("source_runtime_commit", profile["source_commit"])
    historical = root / name / "source"
    historical.mkdir(parents=True)
    records = [*metadata["files"].values(), metadata["source_config"], metadata["source_exporter"]]
    for record in records:
        path = record["source_path"]
        raw = source(record.get("source_commit", commit), path)
        if sha256(raw).hexdigest() != record.get("source_sha256", record["sha256"]):
            raise AssertionError("source fixture identity mismatch: " + path)
        destination = historical / Path(path).relative_to(PREFIX)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(raw)
    foundation = name in (JOURNAL, PI_FOUNDATION)
    if foundation:
        paths = {"common/" + filename for filename in STORAGE_SOURCES}
        if name == JOURNAL:
            paths.update(metadata["exporter_source_closure"])
        for path in paths:
            destination = historical / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(source(commit, PREFIX + path))
    namespace = {"__name__": "inert_source_export_for_capsule_parity",
                 "__file__": str(historical / "prepare.py")}
    previous_path = sys.path[:]
    previous_modules = {name: sys.modules.pop(name) for name in ISOLATED_MODULES if name in sys.modules}
    try:
        exec(compile((historical / "prepare.py").read_bytes(), str(historical / "prepare.py"), "exec"), namespace)
        def inert_git(arguments, **kwargs):
            if "--abbrev-ref" in arguments:
                return "HEAD\n"
            if "--git-common-dir" in arguments:
                return str(root / "unused-git") + "\n"
            if arguments[-1] == "HEAD":
                return commit + "\n"
            raise AssertionError("unexpected source subprocess: " + repr(arguments))
        resources = {}
        if foundation:
            resources["codex_executable"] = "/usr/bin/false"
        if name == JOURNAL:
            resources.update(instrumented=True, telemetry_log_bytes=1073741824,
                             telemetry_event_slots=65536, telemetry_streams=32)
        with patch.object(namespace["subprocess"], "check_output", side_effect=inert_git), \
             patch.dict(os.environ, {"CODEX_HOME": str(root / "unused-auth-home")}):
            config = namespace["export"]("frostbite", root / name / "original", "source-parity-only", **resources)
        public = {path.name: path.read_bytes() for path in (root / name / "original/capsule").iterdir()}
        if name == JOURNAL:
            record = metadata["source_journal_instruction"]
            public["RUN.md"] += source(record["source_commit"], record["source_path"])
        return public, config
    finally:
        sys.path[:] = previous_path
        for name in ISOLATED_MODULES:
            sys.modules.pop(name, None)
        sys.modules.update(previous_modules)


class FoundationCapsules(unittest.TestCase):
    def test_both_foundation_compositions_equal_exact_source_exports(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name in (JOURNAL, PI_FOUNDATION):
                with self.subTest(profile=name):
                    profile = declared(name)
                    expected, config = original_export(root, profile)
                    capsule = root / name / "shared/capsule"
                    manifest = shared_export(profile, capsule)
                    self.assertEqual({path.name: path.read_bytes() for path in capsule.iterdir()}, expected)
                    self.assertEqual(manifest, {filename: sha256(data).hexdigest() for filename, data in expected.items()})
                    self.assertEqual(set(manifest), set(profile["capsule"]["public_files"]))
                    self.assertEqual(len(manifest), 6)
                    self.assertEqual({path.name for path in capsule.parent.iterdir()}, {"capsule"})
                    contract = profile.get("foundation_contract", profile)
                    self.assertEqual(contract["storage_contract"], config["storage_contract"])
                    self.assertEqual(contract["final_episode_native_frames"], config["final_episode_native_frames"])
                    self.assertEqual(contract["final_panel_size"], config["final_panel_size"])
                    tools = expected["TOOLS.md"]
                    self.assertEqual(tools.count(b"This export selects jaxatari-baseline-A3.2-foundation.1:"), 1)
                    self.assertEqual(b"This export also selects" in tools, name == JOURNAL)
                    for data in expected.values():
                        self.assertNotIn(b"{{FINAL_EPISODE_NATIVE_FRAMES}}", data)
                        self.assertNotIn(b"{{FINAL_PANEL_SIZE}}", data)
                        self.assertNotIn(b"private-model-marker", data)
                        self.assertNotIn(b"private-effort-marker", data)

    def test_pi_v1_and_events_v2_resolve_history_token_like_exact_source_exporters(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name in PI_HISTORY:
                with self.subTest(profile=name):
                    profile = declared(name)
                    self.assertEqual(profile["public_history_bytes"], 536870912)
                    self.assertIn(b"{{PUBLIC_HISTORY_BYTES}}", (PROFILES / "assets" / name / "TOOLS.md").read_bytes())
                    expected, config = original_export(root, profile)
                    capsule = root / name / "shared/capsule"
                    manifest = shared_export(profile, capsule)
                    self.assertEqual({path.name: path.read_bytes() for path in capsule.iterdir()}, expected)
                    self.assertEqual(manifest, {filename: sha256(data).hexdigest() for filename, data in expected.items()})
                    self.assertEqual(len(manifest), 15)
                    self.assertNotIn(b"{{PUBLIC_HISTORY_BYTES}}", expected["TOOLS.md"])
                    self.assertIn(b"536870912", expected["TOOLS.md"])
                    self.assertEqual(config["native_frame_budget"], 100000)
                    self.assertNotIn("pi_pre_reservation_identity", config)

    def test_missing_or_inconsistent_source_resources_fail_before_capsule_creation(self):
        cases = []
        profile = declared(PI_FOUNDATION)
        del profile["source_exporter_contract"]
        cases.append((profile, "explicit source export contract"))
        profile = declared(JOURNAL)
        del profile["foundation_contract"]
        cases.append((profile, "requires foundation_contract"))
        profile = declared(JOURNAL)
        profile["source_exporter_contract"] = "foundation-v1"
        cases.append((profile, "distinct source export composition"))
        profile = declared(PI_FOUNDATION)
        profile["final_max_decisions"] += 1
        cases.append((profile, "differs from profile: final_episode_native_frames"))
        profile = declared(PI_FOUNDATION)
        profile["storage_contract"]["history_rows"] += 1
        cases.append((profile, "hash mismatch: storage_contract"))
        profile = declared(JOURNAL)
        profile["foundation_contract"]["telemetry_contract"]["streams"] += 1
        cases.append((profile, "hash mismatch: telemetry_contract"))
        profile = declared(JOURNAL)
        profile["foundation_contract"]["scaffold_version"] = "changed-composition"
        cases.append((profile, "exact source composition"))
        profile = declared(PI_HISTORY[0])
        del profile["public_history_bytes"]
        cases.append((profile, "requires explicit public_history_bytes"))
        profile = declared(PI_HISTORY[1])
        profile["public_history_bytes"] = True
        cases.append((profile, "positive integer required: public_history_bytes"))
        with tempfile.TemporaryDirectory() as temporary:
            for index, (profile, reason) in enumerate(cases):
                with self.subTest(profile=profile["id"], reason=reason):
                    destination = Path(temporary) / str(index)
                    with self.assertRaisesRegex(ValueError, reason):
                        shared_export(profile, destination)
                    self.assertFalse(destination.exists())


if __name__ == "__main__":
    unittest.main()
