"""Only the new profile-specific policy interface/freeze differences.

Sandbox checks run trivial policies without importing a simulator or a model.
"""
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest

from jaxatari_harness.policies import (
    PolicyError, PolicyProcess, freeze_policy, verify_frozen_policy,
)


OBSERVATION = {"objects": [], "episode_step": 0}
MAKE_ONLY = '''
class Candidate:
    def act(self, observation):
        return "FIRE"
def make_policy():
    return Candidate()
'''
BOTH_FACTORIES = '''
class Policy:
    def act(self, observation):
        return 2
class Candidate:
    def act(self, observation):
        return "RIGHT"
def make_policy():
    return Candidate()
'''
STRING_POLICY = '''
import os
import sys
os.environ["POLICY_CONTRACT"] = "python-bundle"
sys.argv[2] = "python-bundle"
class Policy:
    def act(self, observation):
        return "FIRE"
'''


class FreezeContracts(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.capsule = self.root / "capsule"
        self.capsule.mkdir()

    def test_a2_preserves_bytes_and_ignores_other_policy_directory(self):
        source = b'\xef\xbb\xbf# UTF-8 and CRLF: \xc3\xa9\r\nclass Policy:\r\n    pass\r\n'
        (self.capsule / "policy.py").write_bytes(source)
        (self.capsule / "policy").mkdir()
        frozen = self.root / "frozen"
        manifest = freeze_policy(self.capsule, frozen, policy_contract="single-file")
        self.assertEqual((frozen / "policy.py").read_bytes(), source)
        self.assertEqual(manifest["format"], "single-file")
        self.assertEqual(manifest["packed_sha256"], hashlib.sha256(source).hexdigest())
        self.assertTrue(verify_frozen_policy(frozen, manifest))
        with self.assertRaisesRegex(ValueError, "exactly one"):
            freeze_policy(self.capsule, self.root / "rich-default")
        (frozen / "policy.py").write_bytes(source + b"# changed\n")
        self.assertFalse(verify_frozen_policy(frozen, manifest))

    def test_a2_file_eligibility_and_exact_byte_budget(self):
        path = self.capsule / "policy.py"
        (self.capsule / "policy").mkdir()
        with self.assertRaisesRegex(ValueError, "non-symlink policy.py"):
            freeze_policy(self.capsule, self.root / "missing", policy_contract="single-file")
        actual = self.root / "actual.py"
        actual.write_bytes(b"# policy\n")
        path.symlink_to(actual)
        with self.assertRaisesRegex(ValueError, "non-symlink policy.py"):
            freeze_policy(self.capsule, self.root / "symlink", policy_contract="single-file")
        path.unlink()
        path.write_bytes(b"#" * 200_001)
        with self.assertRaisesRegex(ValueError, "budget exceeded"):
            freeze_policy(self.capsule, self.root / "oversize", policy_contract="single-file")
        self.assertFalse((self.root / "oversize").exists())
        path.write_bytes(b"#" * 200_000)
        manifest = freeze_policy(self.capsule, self.root / "limit", policy_contract="single-file")
        self.assertTrue(verify_frozen_policy(self.root / "limit", manifest))

    def test_rich_default_keeps_directory_bundle(self):
        directory = self.capsule / "policy"
        directory.mkdir()
        (directory / "policy.py").write_text(MAKE_ONLY)
        manifest = freeze_policy(self.capsule, self.root / "rich")
        self.assertEqual(manifest["format"], "python-source-bundle-v1")
        self.assertTrue(verify_frozen_policy(self.root / "rich", manifest))


@unittest.skipUnless(sys.platform == "darwin" and Path("/usr/bin/sandbox-exec").is_file(),
                     "actual policy interface checks require macOS Seatbelt")
class WorkerContracts(unittest.TestCase):
    def test_default_rich_accepts_factory_and_action_name_a2_requires_policy(self):
        with PolicyProcess(MAKE_ONLY) as worker:
            worker.reset()
            self.assertEqual(worker.act(OBSERVATION), 1)
        with self.assertRaises(PolicyError) as caught:
            PolicyProcess(MAKE_ONLY, policy_contract="single-file")
        self.assertEqual(caught.exception.category, "interface")

    def test_profile_selects_factory_precedence(self):
        for contract, action in (("single-file", 2), ("python-bundle", 3)):
            with self.subTest(contract=contract), PolicyProcess(BOTH_FACTORIES, policy_contract=contract) as worker:
                worker.reset()
                self.assertEqual(worker.act(OBSERVATION), action)

    def test_a2_rejects_action_name_despite_source_argv_and_environment_change(self):
        with PolicyProcess(STRING_POLICY, policy_contract="single-file") as worker:
            worker.reset()
            with self.assertRaises(PolicyError):
                worker.act(OBSERVATION)


if __name__ == "__main__":
    unittest.main()
