"""Only evaluation profile differences; fake policies/runtime, no game frames."""
from concurrent.futures import Future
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

    def test_invalid_limits_and_record_quota_are_rejected_before_protected_claim(self):
        _, evaluations, trace, _, _ = self.make_evaluations(True)
        request = dict(source="valid", fold="validation-a", max_decisions=0)
        with self.assertRaisesRegex(ExperimentError, "invalid decision limit"):
            evaluations.submit(request, "request")
        self.assertEqual(trace, [("selection", "validation-a", False)])
        trace.clear()
        evaluations.MAX_JOBS = 0
        with self.assertRaisesRegex(ExperimentError, "record quota"):
            evaluations.submit(dict(request, max_decisions=3), "request")
        self.assertEqual(trace, [("selection", "validation-a", False)])

    def test_exploration_and_rich_submission_skip_protected_preflight(self):
        for protected in (True, False):
            with self.subTest(protected=protected):
                _, evaluations, trace, _, _ = self.make_evaluations(protected)
                evaluations.MAX_JOBS = 0 if not protected else 32
                key = "max_decisions" if protected else "max_steps"
                result = evaluations.submit(dict(source="invalid", **{key: 3}), "request")
                expected = ([("selection", "exploration", False), ("selection", "exploration", True)]
                            if protected else [("seeds", None)])
                self.assertEqual(trace, expected)
                self.assertEqual(result[key], 3)
                self.assertEqual("fold" in result, protected)

    def test_completed_results_follow_profile_retention_and_counter_contract(self):
        for protected in (True, False):
            with self.subTest(protected=protected):
                broker, evaluations, _, events, settlements = self.make_evaluations(protected)
                limit_key, count_key = (("max_decisions", "decisions") if protected
                                        else ("max_steps", "steps"))
                submitted = evaluations.submit(dict(source="valid", **{limit_key: 3}), "request")
                token = submitted["job"]
                if protected:
                    with self.assertRaisesRegex(ExperimentError, "cancel and wait"):
                        evaluations.dispatch(dict(method="release", job=token), "request")
                job = evaluations.jobs[token]
                seed = job["pending"].pop()
                episode = evaluations._episode(job, seed)
                self.assertEqual(episode[count_key], 2)
                self.assertNotIn("steps" if protected else "decisions", episode)
                self.assertEqual(settlements, [(12, 8, False)])
                future = Future()
                future.set_result(episode)
                job["tasks"][seed] = future
                evaluations.pump()
                result = evaluations.result(token)
                self.assertEqual(result["status"], "completed")
                self.assertEqual(result["episodes"], [episode])
                stored = broker.experiments.db.execute("SELECT COUNT(*) FROM evaluations").fetchone()[0]
                self.assertEqual(stored, 0 if protected else 1)
                self.assertEqual(token in evaluations.jobs, protected)
                self.assertEqual(events[-1]["type"], "async_evaluation_completed" if protected
                                 else "evaluation_completed")
                evaluations.pump()
                self.assertEqual(len(events), 2)
                broker.generation = 1
                self.assertEqual(evaluations.result(token)["budget"], {"generation": 1})
                if protected:
                    self.assertIsNone(job["source"])
                    evaluations.MAX_JOBS = 1
                    with self.assertRaisesRegex(ExperimentError, "record quota"):
                        evaluations.submit(dict(source="valid", max_decisions=3), "request")
                    self.assertEqual(evaluations.dispatch(dict(method="release", job=token), "request"),
                                     {"released": True})
                    with self.assertRaisesRegex(ExperimentError, "unknown evaluation job"):
                        evaluations.result(token)
                else:
                    with self.assertRaisesRegex(ExperimentError, "unknown evaluation operation"):
                        evaluations.dispatch(dict(method="release", job=token), "request")
                    self.assertEqual(evaluations.cancel(token), {"cancellation_requested": False})


    def test_reusable_seed_jobs_can_be_retained_without_protected_folds(self):
        broker, old, _, _, _ = self.make_evaluations(False)
        broker.profile={'evaluation_protocol':'pool-retained'}
        evaluations=Evaluations(broker,old.policy_factory)
        evaluations.pool=FakePool();evaluations._schedule=lambda:None
        result=evaluations.submit({'source':'valid','seeds':[0],'max_decisions':1},'fixture')
        self.assertNotIn('fold',result);self.assertIn('max_decisions',result)
        token=result['job'];job=evaluations.jobs[token]
        job['pending']=[];job['rows']={0:{'result':{'seed':0,'status':'completed','return':1,'decisions':1}}}
        evaluations.pump()
        self.assertIn(token,evaluations.jobs)
        self.assertEqual(evaluations.result(token)['status'],'completed')
        self.assertEqual(evaluations.dispatch({'method':'release','job':token},'release'),{'released':True})
        self.assertNotIn(token,evaluations.jobs)

if __name__ == "__main__":
    unittest.main()
