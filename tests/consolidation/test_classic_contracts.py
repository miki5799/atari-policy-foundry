"""Classic-source panel/gate differences, using only synthetic local evidence."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest

from jaxatari_harness.contracts import (
    CompletionError, DevelopmentPanels, PanelError,
    normalize_completion_contract, stop_certificate_required,
    validate_completion, validate_stop_certificate,
)


ROOT = Path(__file__).resolve().parents[2]
SOURCES = {
    "v4": "98577979e7df84e2a47184a0d013ef7a005cec17",
    "v41-early": "f9a970ffd1e250a838a9d18b89466e9d122a756d",
    "v42": "7861abd8d8350eadded7097b1cf868de57d2190c",
    "v5": "7e3d819e4d2dc83de55a1b1937ca270519da4211",
    "v51": "c98f62d4ed37a8bb3712993f07c6bc58498e4eb4",
    "v512": "ba74edb92c03af6e72a9211c4f5883757cdac4ee",
    "v52": "6b16431706f7fd5aa723be18794ed5010e074ea0",
}


def source(name, leaf):
    return subprocess.check_output(
        ["git", "show", SOURCES[name] + ":research/jaxatari/scaffolds/" + leaf],
        cwd=ROOT, text=True)


def source_folds(name):
    """Load only the stdlib-only pinned fold state machine, never its runtime."""
    module = types.ModuleType("classic_contract_source_" + name.replace("-", "_"))
    sys.modules[module.__name__] = module
    try:
        exec(compile(source(name, "common/folds.py"), module.__name__, "exec"), module.__dict__)
    finally:
        del sys.modules[module.__name__]
    return module


def source_stop(name):
    """Extract pure validators without importing supervisor or any game/backend."""
    tree = ast.parse(source(name, "common/supervisor.py"))
    selected = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in ("stop_certificate_required", "validate_stop_certificate"):
            selected.append(node)
        elif isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in
                ("STOP_ROOT_FIELDS", "STOP_EXPERIMENT_FIELDS") for t in node.targets):
            selected.append(node)
    namespace = {"json": json, "Path": Path}
    exec(compile(ast.Module(body=selected, type_ignores=[]), "pinned-stop", "exec"), namespace)
    return namespace


def classic_contract():
    return {"required_artifacts": ["MODEL.md", "FRONTIERS.md"],
            "required_folds": {"model-validation": 1, "promotion": 1},
            "stop_certificate": "conditional"}


def certificate():
    return {
        "decision": "stop", "reason": "x" * 80,
        "unresolved_high_value_uncertainties": [],
        "candidate_experiments": [{"experiment": "a distinguishing test",
            "estimated_native_frames": 0, "expected_information": "a transition",
            "reason_not_run": "the alternative is already excluded"}],
    }


class ClassicContracts(unittest.TestCase):
    def test_declarations_match_all_pinned_classic_state_machines(self):
        # Repeated source code is checked once; seven pins reduce to three
        # genuinely different state machines/default panels.
        observed = set()
        for name in SOURCES:
            text = source(name, "common/folds.py")
            digest = sha256(text.encode()).hexdigest()
            if digest in observed:
                continue
            observed.add(digest)
            with self.subTest(source=name):
                original = source_folds(name)
                old = original.DevelopmentFolds()
                new = DevelopmentPanels(original.DEFAULT_DEVELOPMENT_FOLDS,
                    reusable_kind="exploration", max_reusable_seeds=32 if name == "v52" else 8,
                    prerequisites={} if name == "v52" else {"promotion": ["model-validation"]})
                self.assertEqual(new.all_seeds(), original.all_development_seeds())
                self.assertEqual(new.snapshot(), old.snapshot())
                for method, kind, seeds in [
                    ("preview", "promotion", None), ("claim", "exploration", [0, 7]),
                    ("preview", "model-validation", None), ("claim", "model-validation", None),
                    ("claim", "promotion", []), ("claim", "model-validation", None),
                    ("claim", "promotion", None), ("claim", "promotion", None),
                ]:
                    def outcome(machine):
                        try:
                            result = getattr(machine, method)(kind, seeds)
                            return result.kind, result.name, result.seeds
                        except ValueError:
                            return "rejected"
                    self.assertEqual(outcome(new), outcome(old))
                    self.assertEqual(new.snapshot(), old.snapshot())
        self.assertEqual(len(observed), 3)

    def test_capacity_is_distinct_from_request_limit_and_names_are_wire_names(self):
        config = {"exploration": list(range(32)), "promotion": [list(range(32, 40))]}
        panels = DevelopmentPanels(config, reusable_kind="exploration", max_reusable_seeds=32)
        self.assertEqual(panels.claim("promotion").seeds, tuple(range(32, 40)))
        self.assertEqual(panels.claim(seeds=[31]).name, "exploration")
        with self.assertRaises(PanelError):
            panels.claim(seeds=list(range(9)))
        with self.assertRaises(PanelError):
            DevelopmentPanels(config, reusable_kind="exploration")
        config["exploration"].append(40)
        with self.assertRaises(PanelError):
            DevelopmentPanels(config, reusable_kind="exploration", max_reusable_seeds=32)
        renamed = DevelopmentPanels({"development_pool": [2, 4]},
            reusable_kind="development_pool")
        self.assertEqual(renamed.preview().kind, "development_pool")
        self.assertEqual(renamed.preview().name, "development_pool")
        with self.assertRaises(PanelError):
            DevelopmentPanels({"exploration": [True]})
        with self.assertRaises(PanelError):
            DevelopmentPanels({"exploration": [0], "promotion": [[0]]})
        with self.assertRaisesRegex(PanelError, "cycles"):
            DevelopmentPanels({"exploration": [0], "a": [[1]], "b": [[2]]},
                prerequisites={"a": ["b"], "b": ["a"]})

    def test_source_stop_validators_and_threshold_boundaries_are_preserved(self):
        # Original v4 uses generic missing-field diagnostics; successors list
        # required fields. Accepted content and thresholds are otherwise equal.
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "STOP.json"
            for name in ("v4", "v41-early", "v42", "v5", "v51", "v512"):
                original = source_stop(name)
                style = "generic" if name == "v4" else "enumerated"
                good = certificate()
                examples = [good, {**good, "extra": "permitted"},
                    {**good, "candidate_experiments": []}, {**good, "reason": "x" * 79},
                    {**good, "decision": "continue"}, {**good, "unresolved_high_value_uncertainties": [""]},
                    {**good, "candidate_experiments": [{**good["candidate_experiments"][0], "estimated_native_frames": True}]},
                    {**good, "candidate_experiments": [{}]}, {}]
                for value in examples:
                    path.write_text(json.dumps(value))
                    def outcome(call):
                        try:
                            return "accepted", call()
                        except RuntimeError as exc:
                            return "rejected", str(exc)
                    self.assertEqual(outcome(lambda: validate_stop_certificate(path, field_errors=style)),
                        outcome(lambda: original["validate_stop_certificate"](path)))
                for charged, seconds, code in ((900, 600, 0), (901, 600, 0),
                        (900, 599.9, 0), (900, 600, 1), (0, 900, -15)):
                    budget = {"native_frame_budget": 1000, "charged_native_frames": charged,
                              "seconds_remaining": seconds}
                    self.assertEqual(stop_certificate_required(budget, code),
                        original["stop_certificate_required"](budget, code))
            path.write_text("invalid json")
            with self.assertRaisesRegex(CompletionError, "valid STOP"):
                validate_stop_certificate(path)

    def test_completion_checks_changed_bytes_and_claims_before_conditional_stop(self):
        panels = DevelopmentPanels({"exploration": [0], "model-validation": [[1]], "promotion": [[2]]},
            reusable_kind="exploration", prerequisites={"promotion": ["model-validation"]})
        budget = {"native_frame_budget": 1000, "charged_native_frames": 0, "seconds_remaining": 600}
        with tempfile.TemporaryDirectory() as temp:
            capsule = Path(temp)
            initial = {}
            for name in ("MODEL.md", "FRONTIERS.md"):
                (capsule / name).write_bytes(b"template")
                initial[name] = sha256(b"template").hexdigest()
            def check(code=0, contract=None):
                return validate_completion(capsule, initial_artifact_hashes=initial, budget=budget,
                    learner_exit_code=code, panels=panels, contract=contract or classic_contract())
            with self.assertRaisesRegex(CompletionError, "MODEL.md"):
                check()
            (capsule / "MODEL.md").write_bytes(b"")  # Historical gate allows any changed bytes.
            (capsule / "FRONTIERS.md").write_text("updated")
            with self.assertRaisesRegex(CompletionError, "model-validation"):
                check()
            panels.claim("model-validation")
            with self.assertRaisesRegex(CompletionError, "promotion"):
                check()
            panels.claim("promotion")
            with self.assertRaisesRegex(CompletionError, "valid STOP"):
                check()
            (capsule / "STOP.json").write_text(json.dumps(certificate()))
            result = check()
            self.assertTrue(result["stop_certificate_required"])
            self.assertEqual(set(result["research_artifacts"]), {"MODEL.md", "FRONTIERS.md"})
            (capsule / "STOP.json").unlink()
            self.assertFalse(check(code=1)["stop_certificate_required"])
            budget["charged_native_frames"] = 901
            self.assertFalse(check()["stop_certificate_required"])
            (capsule / "FRONTIERS.md").unlink()
            with self.assertRaisesRegex(CompletionError, "FRONTIERS.md"):
                check(code=1)

    def test_capability_search_omits_all_research_gates_explicitly(self):
        panels = DevelopmentPanels({"exploration": list(range(16)), "promotion": [list(range(16, 24))]},
            reusable_kind="exploration", max_reusable_seeds=32)
        contract = {"required_artifacts": [], "required_folds": {}, "stop_certificate": "none"}
        with tempfile.TemporaryDirectory() as temp:
            result = validate_completion(temp, initial_artifact_hashes={}, budget={},
                learner_exit_code=0, panels=panels.snapshot(), contract=contract)
        self.assertEqual(result["research_artifacts"], {})
        self.assertFalse(result["stop_certificate_required"])
        self.assertIsNone(result["stop_certificate"])
        self.assertEqual(panels.snapshot()["promotion"]["folds_consumed"], 0)
        for malformed in ({"required_artifacts": ["../MODEL.md"]},
                {"required_folds": {"promotion": True}}, {"stop_certificate": "always"},
                {"typo": "silently disabling a gate would change the method"}):
            with self.assertRaises(ValueError):
                normalize_completion_contract(malformed)


if __name__ == "__main__":
    unittest.main()
