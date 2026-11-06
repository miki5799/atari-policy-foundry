from jaxatari_harness.configuration import method_profile
from jaxatari_harness.resources import asset as resource_asset, text as resource_text
"""Pure pinned Foundation scoring differential; no JAX, game, model or registry."""
import ast
from copy import deepcopy
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace
import unittest

from jaxatari_harness import evaluation_foundation as scoring


ROOT = Path(__file__).resolve().parents[2]
COMMON = "research/jaxatari/scaffolds/common/"
PI = "fd486b4123f311013165729f5a72da6d80f045a0"
JOURNAL = "9e4afc0452305f2cf712a25a36833309c4c8a6ac"
HASHES = {
    "result_contract.py": "fbb600d6ad6d0edeb5b053217bb158fea94866e8d0c20ef6f5458af53f123c8f",
    "scoring_contract.py": "16d3080d0d5b4e19262c659b0740dbd069631247426993fef623bd83c60abdbd",
}
PROFILE_NAMES = ("pi-foundation-frostbite-source-v1",
                 "foundation-voluntary-journal-frostbite-source-v1")


@lru_cache(None)
def source(pin, filename):
    return subprocess.check_output(["git", "-C", str(ROOT), "show", pin + ":" + COMMON + filename])


@lru_cache(None)
def reference(pin=PI):
    namespace = {"__name__": "pinned_pure_foundation_scoring"}
    for filename in HASHES:
        tree = ast.parse(source(pin, filename))
        # Combine the two pure modules without adding a global import alias.
        tree.body = [node for node in tree.body if not
                     (isinstance(node, ast.ImportFrom) and node.module == "result_contract")]
        exec(compile(tree, "<pinned-" + filename + ">", "exec"), namespace)
    return namespace


def profile(name):
    return method_profile("foundation-voluntary-journal", "frostbite")


def native_config(selected, seeds):
    if "foundation_contract" in selected:
        config = deepcopy(selected["foundation_contract"])
    else:
        config = dict(selected, evaluation_max_decisions=selected["final_max_decisions"])
    return dict(config, game=selected["game"], evaluation_seeds=seeds)


def assignment(node, name):
    return isinstance(node, ast.Assign) and any(
        isinstance(target, ast.Name) and target.id == name for target in node.targets)


@lru_cache(None)
def source_summary_block(pin):
    tree = ast.parse(source(pin, "supervisor.py"))
    for node in ast.walk(tree):
        for statements in vars(node).values():
            if not isinstance(statements, list):
                continue
            start = next((i for i, statement in enumerate(statements)
                          if assignment(statement, "results")
                          and isinstance(statement.value, ast.ListComp)
                          and isinstance(statement.value.elt, ast.Call)
                          and isinstance(statement.value.elt.func, ast.Name)
                          and statement.value.elt.func.id == "scored_episode"), None)
            if start is None:
                continue
            stop = next(i for i in range(start, len(statements))
                        if isinstance(statements[i], ast.Expr)
                        and isinstance(statements[i].value, ast.Call)
                        and isinstance(statements[i].value.func, ast.Name)
                        and statements[i].value.func.id == "write_json")
            final_scoring = next(item for item in tree.body
                                 if isinstance(item, ast.FunctionDef) and item.name == "final_scoring")
            return compile(ast.Module(body=[final_scoring, *statements[start:stop]], type_ignores=[]),
                           "<pinned-pure-foundation-summary>", "exec")
    raise AssertionError("Pinned supervisor summary block not found")


def original_summary(pin, rows, selected, seeds, *, unchanged=True, learner_status="succeeded"):
    # Execute only the exact aggregate block. Runtime identity/time are inert
    # inputs; no supervisor imports, processes, evaluation or output writes run.
    namespace = dict(reference(pin), results=deepcopy(rows), seeds=seeds,
                     config=native_config(selected, seeds), continuation=None,
                     runtime_identity=lambda: "same", base="same" if unchanged else "different",
                     sha=lambda _: "frozen", frozen=Path("inert-frozen"),
                     freeze={"policy_sha256": "frozen"}, utc=lambda _: "inert-time",
                     time=SimpleNamespace(time=lambda: 0),
                     timed_out=learner_status == "deadline_interrupted",
                     child=SimpleNamespace(returncode=0 if learner_status == "succeeded" else 1))
    exec(source_summary_block(pin), namespace)
    return {key: value for key, value in namespace["summary"].items()
            if key not in {"run_kind", "finished_at", "limitation"}}


def natural(seed=101, value=4.0, **changes):
    return dict({"seed": seed, "status": "completed", "outcome": "game_over", "return": value,
                 "native_frames": 3, "decisions": 1}, **changes)


def horizon(seed=102, value=12.0, **changes):
    return dict({"seed": seed, "status": "censored", "outcome": "decision_guard", "return": value,
                 "native_frames": 200000, "decisions": 50000}, **changes)


class FoundationScoring(unittest.TestCase):
    def test_pinned_modules_and_ported_function_asts_match(self):
        actual = {node.name: ast.dump(node, include_attributes=False)
                  for node in ast.parse(Path(scoring.__file__).read_text()).body
                  if isinstance(node, ast.FunctionDef)}
        for filename, digest in HASHES.items():
            data = source(PI, filename)
            self.assertEqual(sha256(data).hexdigest(), digest)
            self.assertEqual(data, source(JOURNAL, filename))
            for node in ast.parse(data).body:
                if isinstance(node, ast.FunctionDef):
                    self.assertEqual(actual[node.name], ast.dump(node, include_attributes=False))

    def test_episode_dimensions_and_native_accounting_match_source(self):
        fixtures = [natural(), horizon(), natural(native_frames=4),
                    natural(native_frames=0), natural(native_frames=5), natural(decisions=True),
                    horizon(native_frames=199999), natural(status="failed"),
                    natural(status="censored"), natural(execution_status="unknown"),
                    natural(semantic_conflict=True), natural(valid_completed_return=False),
                    natural(value=True), natural(value=float("inf")), natural(value=None),
                    natural(error="worker failed"), natural(technical_status="interrupted"),
                    natural(scoring_errors="invalid"), natural(scoring_contract={}),
                    natural(outcome="operational_timeout"), natural(outcome="user_cancelled"),
                    natural(outcome="simulator_error"), natural(outcome=None, status="running"),
                    natural(outcome="natural_terminal"), horizon(outcome="frame_horizon")]
        kwargs = dict(native_frame_horizon=200000, max_decisions=50000)
        for row in fixtures:
            with self.subTest(row=row):
                self.assertEqual(scoring.dimensions(row), reference()["dimensions"](row))
                self.assertEqual(scoring.scored_episode(row, **kwargs),
                                 reference()["scored_episode"](row, **kwargs))
        self.assertTrue(scoring.scored_episode(natural(), **kwargs)["scoring_eligible"])
        self.assertTrue(scoring.scored_episode(horizon(), **kwargs)["scoring_eligible"])
        self.assertEqual(scoring.dimensions(natural(status="failed"))["episode_end"],
                         "conflicting_end_evidence")

    def test_complete_panel_primary_and_incomplete_diagnostics_match_source(self):
        complete = [natural(), horizon()]
        fixtures = [complete, complete[:1], [], [complete[0], complete[0]],
                    complete + [natural(103)], [natural(seed=True), horizon()],
                    [natural(), horizon(native_frames=199999)],
                    [natural(), horizon(outcome="operational_timeout")]]
        kwargs = dict(expected_seeds=[101, 102], native_frame_horizon=200000, max_decisions=50000)
        for rows in fixtures:
            with self.subTest(rows=rows):
                actual = scoring.scored_panel(rows, **kwargs)
                self.assertEqual(actual, reference()["scored_panel"](rows, **kwargs))
                if rows == complete:
                    self.assertEqual(actual["scoring"]["primary_mean"], 8.0)
                    self.assertEqual(actual["scoring"]["valid_n"], 2)
                else:
                    self.assertIsNone(actual["scoring"]["primary_mean"])
                    self.assertEqual(actual["scoring"]["status"], "incomplete")
        partial = scoring.scored_panel(complete[:1], **kwargs)
        self.assertEqual(partial["scoring"]["available_case_mean"], 4.0)
        changed = scoring.scored_panel(complete, frozen_policy_unchanged=False, **kwargs)
        self.assertIsNone(changed["scoring"]["primary_mean"])
        self.assertEqual(changed, reference()["scored_panel"](
            complete, frozen_policy_unchanged=False, **kwargs))

    def test_configuration_and_panel_start_rejections_match_source(self):
        for bounds in ((8, 2, 4), (7, 2, 4), (8, 2, 2), (True, 2, 4), (8, 0, 4)):
            with self.subTest(bounds=bounds):
                if bounds == (8, 2, 4):
                    self.assertEqual(scoring.contract(*bounds), reference()["contract"](*bounds))
                else:
                    for implementation in (scoring.contract, reference()["contract"]):
                        with self.assertRaises(ValueError):
                            implementation(*bounds)
        for seeds in ([], (101,), [101, 101], [True], [-1], [2**32]):
            for implementation in (scoring.scored_panel, reference()["scored_panel"]):
                with self.subTest(seeds=seeds), self.assertRaises(ValueError):
                    implementation([], expected_seeds=seeds, native_frame_horizon=8, max_decisions=2)
        for name in PROFILE_NAMES:
            selected = profile(name)
            config = selected.get("foundation_contract", selected)
            config["scoring_contract"]["revision"] = "undeclared-change"
            with self.subTest(profile=name), self.assertRaisesRegex(ValueError, "explicit"):
                scoring.summarize([], profile=selected, expected_seeds=[101])

    def test_profile_summaries_match_exact_supervisor_aggregate_blocks(self):
        seeds = [101, 102]
        fixtures = [([horizon(), natural()], seeds, True, "succeeded"),
                    ([natural()], seeds, True, "deadline_interrupted"),
                    ([natural(), horizon(outcome="operational_timeout")], seeds, True, "failed"),
                    ([natural(), natural()], seeds, True, "succeeded"),
                    ([natural(), horizon()], seeds, False, "succeeded"),
                    ([natural(101 + i, i * i) for i in range(20)], list(range(101, 121)), True, "succeeded")]
        for name, pin in zip(PROFILE_NAMES, (PI, JOURNAL)):
            selected = profile(name)
            for rows, starts, unchanged, learner in fixtures:
                before = deepcopy(rows)
                with self.subTest(profile=name, rows=len(rows), unchanged=unchanged, learner=learner):
                    actual = scoring.summarize(rows, profile=selected, expected_seeds=starts,
                        frozen_policy_unchanged=unchanged, learner_status=learner)
                    self.assertEqual(actual, original_summary(pin, rows, selected, starts,
                        unchanged=unchanged, learner_status=learner))
                    self.assertEqual(rows, before)
                    self.assertEqual([row["seed"] for row in actual["episodes"]],
                                     sorted(row["seed"] for row in rows))
        selected = dict(profile(PROFILE_NAMES[0]), game="unreferenced-game")
        result = scoring.summarize([natural()], profile=selected, expected_seeds=[101],
                                   learner_status="succeeded")
        self.assertEqual(result, original_summary(PI, [natural()], selected, [101]))
        self.assertEqual(result["hns_reference_status"], "unavailable; raw return only")

    def test_reporting_and_learner_failures_preserve_gameplay_score(self):
        rows = [natural(reporting_status="failed", cleanup_error="worker cleanup"), horizon()]
        kwargs = dict(expected_seeds=[101, 102], native_frame_horizon=200000, max_decisions=50000,
                      learner_status="failed", reporting_errors=["export failed"])
        result = scoring.scored_panel(rows, **kwargs)
        self.assertEqual(result, reference()["scored_panel"](rows, **kwargs))
        self.assertEqual(result["scoring"]["primary_mean"], 8.0)
        self.assertEqual(result["gameplay_status"], "completed")
        self.assertEqual(result["learner_status"], "failed")
        self.assertEqual(result["reporting_status"], "failed")
        self.assertEqual(result["reporting_errors"], ["export failed", "seed 101: worker cleanup"])
        failed = scoring.reporting_failure(result, "later presentation failed")
        self.assertEqual(failed["scoring"], result["scoring"])
        self.assertEqual(result["reporting_errors"], ["export failed", "seed 101: worker cleanup"])


if __name__ == "__main__":
    unittest.main()
