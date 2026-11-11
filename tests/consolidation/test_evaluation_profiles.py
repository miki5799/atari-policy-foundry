"""Only evaluation profile differences; fake policies/runtime, no game frames."""
from pathlib import Path
import sqlite3
import tempfile
import time
from types import SimpleNamespace
import unittest

from jaxatari_harness.capabilities.evaluations import Evaluations
from jaxatari_harness.capabilities.experiments import ExperimentError


class FakeRuntime:
    def fork(self):
        return FakeRuntime()

    def reset(self, seed):
        self.total_native_frames = 0
        return {"objects": [], "episode_step": 0}

    def step(self, action):
        self.total_native_frames += 4
        return dict(observation={"objects": [], "episode_step": self.total_native_frames // 4},
                    reward=1, terminated=self.total_native_frames == 8, truncated=False,
                    termination_reason="game_over")


class FakePool:
    def shutdown(self, *, wait):
        pass


class EvaluationProfiles(unittest.TestCase):
    def make_evaluations(self, protected):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        trace, events, settlements = [], [], []
        database = sqlite3.connect(":memory:")
        database.execute("CREATE TABLE evaluations (id TEXT PRIMARY KEY, body TEXT)")
        self.addCleanup(database.close)
        broker = SimpleNamespace(
            profile={}, protected_folds=protected,
            development_folds=SimpleNamespace(reusable_kind="exploration" if protected else "development_pool"), deadline=time.time() + 60, frame_budget=100_000,
            private=Path(temporary.name), experiments=SimpleNamespace(db=database),
            finish_request=None, durable=None, telemetry=None,
            runtime=FakeRuntime(), generation=0,
        )

        def selection(kind, seeds, *, claim=False):
            trace.append(("selection", kind, claim))
            return SimpleNamespace(name=kind + "-1", seeds=(8,))

        def seeds(values):
            trace.append(("seeds", values))
            return [0] if values is None else values

        def policy(source):
            trace.append(("policy", source))

            class Policy:
                def reset(self):
                    trace.append(("reset", source))
                    if source == "invalid":
                        raise ValueError("private diagnostic")

                def act(self, observation):
                    return 1

                def close(self):
                    trace.append(("close", source))

            return Policy()

        broker.development_selection = selection
        broker.select_seeds = seeds
        broker.event = events.append
        broker.status = lambda: {"generation": broker.generation}
        broker.reset_runtime = lambda runtime, seed, request: runtime.reset(seed)
        broker.reserve = lambda count, request: count * 4
        broker.settle = lambda reserved, used, *, failed=False: settlements.append((reserved, used, failed))
        evaluations = Evaluations(broker, policy)
        # The original shared scheduler/queue is unchanged. Advance its worker
        # explicitly here so these checks need neither threads nor polling.
        evaluations.pool = FakePool()
        evaluations._schedule = lambda: None
        evaluations._deliver = lambda job, seed, payload: None
        self.addCleanup(evaluations.close)
        return broker, evaluations, trace, events, settlements

    def test_protected_preflight_finishes_before_claim_and_failure_preserves_fold(self):
        broker, evaluations, trace, events, _ = self.make_evaluations(True)
        request = dict(source="invalid", fold="validation-a", max_decisions=3)
        with self.assertRaisesRegex(ExperimentError, "protected fold not consumed"):
            evaluations.submit(request, "request")
        self.assertEqual(trace, [("selection", "validation-a", False),
                                 ("policy", "invalid"), ("reset", "invalid"), ("close", "invalid")])
        self.assertEqual(evaluations.jobs, {})
        self.assertEqual(events, [])
        trace.clear()
        result = evaluations.submit(dict(request, source="valid"), "request")
        self.assertEqual(trace, [("selection", "validation-a", False),
                                 ("policy", "valid"), ("reset", "valid"), ("close", "valid"),
                                 ("selection", "validation-a", True)])
        self.assertEqual((result["fold"], result["seeds"], result["max_decisions"]),
                         ("validation-a-1", [8], 3))
        self.assertNotIn("max_steps", result)

    def test_invalid_limits_and_active_quota_are_rejected_before_protected_claim(self):
        _, evaluations, trace, _, _ = self.make_evaluations(True)
        request = dict(source="valid", fold="validation-a", max_decisions=0)
        with self.assertRaisesRegex(ExperimentError, "invalid decision limit"):
            evaluations.submit(request, "request")
        self.assertEqual(trace, [("selection", "validation-a", False)])
        trace.clear()
        evaluations.MAX_ACTIVE_JOBS = 0
        with self.assertRaisesRegex(ExperimentError, "active evaluation quota"):
            evaluations.submit(dict(request, max_decisions=3), "request")
        self.assertEqual(trace, [("selection", "validation-a", False)])

    def test_exploration_and_rich_submissions_both_preflight(self):
        for protected in (True, False):
            with self.subTest(protected=protected):
                _, evaluations, trace, _, _ = self.make_evaluations(protected)
                key = "max_decisions" if protected else "max_steps"
                with self.assertRaisesRegex(ExperimentError, "initialization/reset failed"):
                    evaluations.submit(dict(source="invalid", **{key: 3}), "request")
                self.assertEqual(trace[-3:], [("policy", "invalid"), ("reset", "invalid"),
                                               ("close", "invalid")])
                self.assertEqual(evaluations.jobs, {})
