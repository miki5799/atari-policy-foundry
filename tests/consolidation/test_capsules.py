"""Pinned source export parity and capsule isolation; no learner or game access."""
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from jaxatari_harness.capsules import export
from jaxatari_harness.recipes import resolve


# Manifests from the exact source prepare.py exporters, with their original
# Frostbite config defaults (7200 seconds / 1000000 native frames).
EXPECTED = {
    "a2-frostbite-source-v1": {
        "AGENTS.md": "3f5337e6a57813f1dd7da76a5e6c0aa273eef4cff8efb037065f6ff0082a8fd7",
        "GAME.md": "3ee869e631f80078f141132a408ac787c94ad8a85daee353c2c7df77e8d986cc",
        "RUN.md": "e5fff3e974add22ee2fee89f1d40a04044b0c18f3f3f8dd6c31f81da14208a3c",
        "TOOLS.md": "de3d571eb469e89fbdb7afb576bd106264ecf8043a8966804a9a6ac4c0f901ee",
        "environment.py": "e8905ad02d5f0ff812749afb3ffd94dac4c4c523643436f5ab23a6c7b9e89be7",
        "lab.py": "eb5924815c3e554bac7eb90a57a3a36021985ddc106a2c2a5f80bc70666bd957"
    },
    "v412-frostbite-source-v1": {
        "AGENTS.md": "c11542c6069cff5dc02fe0df16c46d1cb3812b4cbccfb4569c3676dde9a89a42",
        "FRONTIERS.md": "fd41ea2652166ae15533dde04d60eb52701888d7795812599fba0b42e3ecef70",
        "GAME.md": "8ba1419cf3db6bb9f487babfeda04e9109431a0b6e5b22aa78109981cba01e49",
        "INSTRUMENTS.md": "ecbfb57a246983cded6b93f02406fe4d399f11508beb513d4f168f8464676c69",
        "MEMORY.md": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "MODEL.md": "745357c7f6a3cbb0684b2ef975f6172bc30255e8e5ea5bd1dbccb71ce136323a",
        "REPAIR.md": "af7afcda36c4eb60bdf1edc123c3bfb97dfc6f312d517327369f152f2b853747",
        "RUN.md": "531340f229a6c728832f16f9b947afb72439a66d6996b856cafd82b9db4aac69",
        "STOP.json": "b982904a47b33b0f2cc018b5e4bd859426fdb8d04fd8369585e1a78fa3c95a40",
        "TOOLS.md": "8779213a6910c8a74ccc5c5d5a0d920bc079fc7b49ccf482725b4f3850f20ef5",
        "environment.py": "ec3ed00054e380d7bc872095e4d233dc6a46b773527787a3fe5839054391f228",
        "instruments.py": "9b10a9812bdc4b917d217ae71670f1375086d532b5acb12cec31c2a34f988358",
        "lab.py": "e0feb00336c24604f4aa178e1ab16f202ca8641c3e73ba325d346740e1b1ba15",
        "policy_bundle.py": "1959f6e83009d985680c20e469fa4ac846b21a9b40cefad3e2b0ef026af59f7a",
        "repair.py": "ea4c5769724e1a7a7c8027082399d771d918e8cbbe0d0a1f15b7e651b9b1d942"
    }
}


class PublicCapsules(unittest.TestCase):
    def test_exact_source_exports_without_coordinator_inputs(self):
        with tempfile.TemporaryDirectory() as temp:
            for profile_id, expected in EXPECTED.items():
                with self.subTest(profile=profile_id):
                    recipe = resolve(profile_id, model="private-model-marker",
                                     reasoning_effort="private-reasoning-marker")
                    capsule = Path(temp) / profile_id / "capsule"
                    manifest = export(recipe, capsule)
                    self.assertEqual(manifest, expected)
                    self.assertEqual({p.name for p in capsule.iterdir()}, set(expected))
                    self.assertEqual({p.name for p in capsule.parent.iterdir()}, {"capsule"})
                    for name, digest in expected.items():
                        content = (capsule / name).read_bytes()
                        self.assertEqual(sha256(content).hexdigest(), digest)
                        self.assertNotIn(b"private-model-marker", content)
                        self.assertNotIn(b"private-reasoning-marker", content)
                    if "MEMORY.md" in expected:
                        self.assertEqual((capsule / "MEMORY.md").read_bytes(), b"")
                    with self.assertRaisesRegex(ValueError, "must be absent"):
                        export(recipe, capsule)


if __name__ == "__main__":
    unittest.main()
