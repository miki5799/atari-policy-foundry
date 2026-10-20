"""New profile/assets parity against exact historical exporters; no game or run."""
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
SOURCE_PREFIX = "research/jaxatari/scaffolds/"
PINS = {
    "v413-frostbite-source-v1": "bdca59ecd22f612bdbbcba28b57cf141cf48a11b",
    "v414-frostbite-source-v1": "523a1016dcf3d2c14b3f406e4f2e2c7af36c9069",
}


def source(commit, path):
    return subprocess.check_output(["git", "-C", str(REPOSITORY), "show", f"{commit}:{path}"])


class DiscoveryHypothesesProfiles(unittest.TestCase):
    def test_exact_assets_and_rendering_match_both_pinned_exporters(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for profile_id, commit in PINS.items():
                with self.subTest(profile=profile_id):
                    profile = json.loads((PROFILES / f"{profile_id}.json").read_text())
                    self.assertEqual(profile["source_commit"], commit)
                    assets = PROFILES / "assets" / profile_id
                    provenance = json.loads((assets / "PROVENANCE.json").read_text())
                    self.assertEqual(provenance["profile_id"], profile_id)
                    self.assertEqual(provenance["source_commit"], commit)
                    historical = root / profile_id / "historical-source"
                    historical.mkdir(parents=True)
                    # Populate the original exporter layout from source bytes,
                    # independently of the copied common-package asset bytes.
                    for filename, record in provenance["files"].items():
                        content = source(commit, record["source_path"])
                        self.assertEqual((assets / filename).read_bytes(), content)
                        self.assertEqual(sha256(content).hexdigest(), record["sha256"])
                        relative = Path(record["source_path"]).relative_to(SOURCE_PREFIX)
                        target = historical / relative
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(content)
                    for key in ("source_config", "source_exporter"):
                        record = provenance[key]
                        content = source(commit, record["source_path"])
                        self.assertEqual(sha256(content).hexdigest(), record["sha256"])
                        (historical / Path(record["source_path"]).name).write_bytes(content)
                    namespace = {"__file__": str(historical / "prepare.py"),
                                 "__name__": "historical_exporter_for_capsule_parity"}
                    exec(compile((historical / "prepare.py").read_bytes(),
                                 str(historical / "prepare.py"), "exec"), namespace)
                    self.assertEqual(profile["capsule"]["public_files"], list(namespace["PUBLIC_FILES"]))
                    # The exporter only needs this Git answer to write an inert
                    # interpreter path into its temporary coordinator config.
                    # No authoritative registry or shared run path is consulted.
                    with patch.object(namespace["subprocess"], "check_output",
                                      return_value=str(REPOSITORY / ".git") + "\n"):
                        namespace["export"]("frostbite", root / profile_id / "original", "parity-only")
                    original = root / profile_id / "original"
                    recipe = ResolvedRecipe(canonical({"schema_version": 1, "profile": profile,
                                                       "model": "not-exported", "reasoning_effort": "not-exported"}))
                    # Root owns actual contract admission/catalog integration.
                    # This fixture isolates only the new capsule asset binding.
                    with patch("jaxatari_harness.capsules.catalog", return_value={
                            profile_id: {"file": f"{profile_id}.json", "source_commit": commit}}):
                        capsule = root / profile_id / "common-capsule"
                        actual = export(recipe, capsule)
                    expected = json.loads((original / "capsule-manifest.json").read_text())
                    self.assertEqual(actual, expected)
                    self.assertEqual(set(actual), set(profile["capsule"]["public_files"]))
                    self.assertEqual(len(actual), 17)
                    for filename in actual:
                        self.assertEqual((capsule / filename).read_bytes(), (original / "capsule" / filename).read_bytes())
                    self.assertEqual((capsule / "MEMORY.md").read_bytes(), b"")

    def test_profiles_keep_the_two_public_methods_distinct(self):
        profiles = {name: json.loads((PROFILES / f"{name}.json").read_text()) for name in PINS}
        v413, v414 = profiles.values()
        self.assertEqual(v413["public_api"], "discovery-v413")
        self.assertEqual(v414["public_api"], "hypotheses-v414")
        for profile, present, absent in ((v413, "discovery", "hypotheses"), (v414, "hypotheses", "discovery")):
            self.assertEqual(profile["panels"], {"development_pool": list(range(24))})
            self.assertIn(present, profile["capabilities"])
            self.assertNotIn(absent, profile["capabilities"])
            files = profile["capsule"]["public_files"]
            self.assertIn(present + ".py", files)
            self.assertNotIn(absent + ".py", files)
            self.assertEqual(profile["policy_format"], "python-bundle")
            self.assertEqual(profile["sticky_probability"], 0)
            self.assertFalse(profile["research_artifacts_required"])
            self.assertEqual(profile["readiness"], "development-assembly-not-production-qualified")


if __name__ == "__main__":
    unittest.main()
