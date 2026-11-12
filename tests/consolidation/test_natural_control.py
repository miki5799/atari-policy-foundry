"""Historical natural-control scoring with synthetic records only."""
import ast
from functools import lru_cache
import subprocess
from types import SimpleNamespace
import unittest

from jaxatari_harness import evaluation


PINS = {
    "v512": "ba74edb92c03af6e72a9211c4f5883757cdac4ee",
    "v52": "6b16431706f7fd5aa723be18794ed5010e074ea0",
}
STARTUP = {"min": 0, "max": 30, "distribution": "uniform", "seed_xor": 0xA57A_2026}


@lru_cache(None)
def pinned_file(version, name):
    return subprocess.check_output([
        "git", "show", PINS[version] + ":research/jaxatari/scaffolds/common/" + name,
    ], text=True)


def assignment_name(node, name):
    return isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets)


def score_statements(tree):
    # Execute only the pure aggregate block, never the supervisor or its imports.
    for node in ast.walk(tree):
        for value in vars(node).values():
            if not isinstance(value, list):
                continue
            start = next((i for i, statement in enumerate(value) if assignment_name(statement, "values")), None)
            if start is not None:
                stop = next(i for i in range(start, len(value)) if assignment_name(value[i], "summary"))
                return value[start:stop + 1]
    raise AssertionError("source scoring block not found")


def source_score(version, rows):
    tree = ast.parse(pinned_file(version, "supervisor.py"))
    constants = [node for node in tree.body if assignment_name(node, "HNS_REFERENCES")
                 or assignment_name(node, "HNS_REFERENCE_SOURCE")]
    namespace = dict(results=rows, seeds=[r["seed"] for r in rows], config={"game": "frostbite"},
                     unchanged=True, continuation=None, utc=lambda value: "synthetic-time",
                     time=SimpleNamespace(time=lambda: 0))
    exec(compile(ast.Module(body=constants + score_statements(tree), type_ignores=[]),
                 "<pinned-natural-scoring>", "exec"), namespace)
    return namespace["summary"]


def profile(version="v512"):
    return {"game": "frostbite", "final_max_decisions": 1, "policy_format": "single-file",
            "sticky_probability": 0, "action_repeat": 4, "startup_noops": STARTUP,
            "native_seed_mapping": "direct", "return_aggregation": "natural-only",
            "iqm_required_count": {"v512": 20, "v52": "at-least-four-natural"}[version],
            "hns_reference": {"random": 65.2, "human": 4334.7,
                "source": "https://github.com/google-deepmind/dqn_zoo/blob/master/dqn_zoo/atari_data.py"}}


class HistoricalNaturalControl(unittest.TestCase):
    def test_scoring_matches_each_pinned_supervisor(self):
        def natural_rows(count):
            return [{"seed": i, "status": "completed", "outcome": "game_over", "return": i * i + .5}
                    for i in range(count)]
        mixed = natural_rows(7) + [
            {"seed": 100, "status": "completed", "outcome": "decision_guard", "return": 10000},
            {"seed": 101, "status": "censored", "outcome": "operational_timeout", "return": 20000},
            {"seed": 102, "status": "failed", "return": 30000},
        ]
        for version in PINS:
            for rows in (natural_rows(100), natural_rows(20), mixed, natural_rows(3), []):
                with self.subTest(version=version, count=len(rows)):
                    expected = source_score(version, rows)
                    actual = evaluation.summarize(rows, profile=profile(version))
                    self.assertEqual(actual, {key: expected[key] for key in actual})
        self.assertEqual(evaluation.summarize(mixed)["completed_returns_mean"],
                         sum(row["return"] for row in mixed if row["status"] == "completed") / 8)
