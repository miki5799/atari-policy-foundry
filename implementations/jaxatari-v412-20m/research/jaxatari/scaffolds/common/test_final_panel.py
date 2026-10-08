"""Synthetic export and final-contract checks; no environment or learner execution."""
import ast
import importlib.util
from pathlib import Path
import tempfile
import unittest

BASE = Path(__file__).resolve().parents[1]

class FinalPanelTests(unittest.TestCase):
    def setUp(self):
        tree = ast.parse((BASE / "common/supervisor.py").read_text())
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "validate_final_seeds")
        namespace = {}
        exec(compile(ast.Module(body=[fn], type_ignores=[]), "final-contract", "exec"), namespace)
        self.validate = namespace["validate_final_seeds"]

    def test_seed_zero_allowed_despite_development_overlap(self):
        self.validate({"game": "kangaroo", "sticky_probability": 0, "evaluation_seeds": [0]}, set(range(24)))
        for seeds in ([1], list(range(100, 120)), [0, 0], [False], []):
            with self.subTest(seeds=seeds), self.assertRaises(ValueError):
                self.validate({"game": "kangaroo", "sticky_probability": 0, "evaluation_seeds": seeds}, set(range(24)))

    def test_other_games_and_sticky_actions_keep_original_contract(self):
        for game, sticky in (("pong", 0), ("kangaroo", .25)):
            self.validate({"game": game, "sticky_probability": sticky, "evaluation_seeds": list(range(100, 120))}, set(range(24)))
            for seeds in ([0], [100] * 20, list(range(20))):
                with self.assertRaises(ValueError):
                    self.validate({"game": game, "sticky_probability": sticky, "evaluation_seeds": seeds}, set(range(24)))

    def test_real_exports_keep_learner_inputs_and_other_panels(self):
        spec = importlib.util.spec_from_file_location("final_panel_prepare", BASE / "prepare.py")
        prepare = importlib.util.module_from_spec(spec); spec.loader.exec_module(prepare)
        with tempfile.TemporaryDirectory() as directory:
            for game in ("kangaroo", next(g for g in prepare.GAMES if g != "kangaroo")):
                root = Path(directory) / game
                config = prepare.export(game, root, "final-panel-test-" + game)
                self.assertEqual(config["evaluation_seeds"], [0] if game == "kangaroo" else None)
                self.assertFalse((root / "private").exists())
                if "MEMORY.md" in prepare.PUBLIC_FILES:
                    self.assertEqual((root / "capsule/MEMORY.md").read_bytes(), b"")
                self.assertEqual({p.name for p in (root / "capsule").iterdir()}, set(prepare.PUBLIC_FILES))
                for name in prepare.PUBLIC_FILES:
                    if name == "GAME.md": continue
                    text = (BASE / "template" / name).read_text()
                    if "{{" not in text:
                        self.assertEqual((root / "capsule" / name).read_text(), text)

if __name__ == "__main__": unittest.main()
