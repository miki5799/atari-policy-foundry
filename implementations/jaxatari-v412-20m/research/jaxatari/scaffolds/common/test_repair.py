"""Scientific failure cases, through the actual public broker protocol."""
import json
import unittest
import test_support as fixtures
from repair import record_case, run_cases, test_decisions


class Policy:
    def __init__(self, action=1): self.action, self.n = action, 0
    def reset(self): self.n = 0
    def act(self, obs): self.n += 1; return self.action


class RepairTests(unittest.TestCase):
    setUp = fixtures.SessionFixture.setUp
    exchange = fixtures.SessionFixture.exchange
    env = fixtures.SessionFixture.env

    def test_saved_case_replay_regression_versions_and_no_checkpoint_leak(self):
        env = self.env(); env.reset(0); list(env.actions([1, 2]))
        case = record_case(env, name="case", seed=0, test="goal", test_version="1", versions={"policy": "1"})
        case = json.loads(json.dumps(case))
        tests = {"goal": {"version": "1", "contract": dict(max_steps=2,
            success=lambda c: c["cumulative_reward"] >= 1,
            violation=lambda c: c["step"] == 1 and c["cumulative_reward"] == 0)}}
        factories = {"old": Policy, "new": lambda: Policy(0)}
        def run(cases): return list(run_cases(env, cases, factories, tests, versions={"old": "1", "new": "2"}, baseline="old"))
        report = run([case])[0]
        self.assertEqual(report["summary"]["regressions"], 1)
        self.assertEqual(report["setup_native_frames"], 8)
        self.assertEqual(self.b.completed_frames, 24)  # original + replay + two branches
        self.assertEqual(len(self.e.checkpoints), 0)
        wrong = dict(case, actions=[0, 0])
        reports = run([wrong, dict(case, test_version="2"), case])
        self.assertEqual([r["outcome"] for r in reports], ["unknown", "unknown", "tested"])
        self.assertEqual(reports[0]["reason"], "setup_mismatch")
        self.assertIn("version mismatch", reports[1]["error"])
        self.assertEqual(len(self.e.checkpoints), 0)

    def test_decision_misranking_overlap_and_unobserved_alternative(self):
        env = self.env(); env.reset(0); cp = env.clone()
        report = test_decisions(env, cp, {"a": [0, 0], "b": [1, 1]}, {"a": 3, "b": 1}, model_version="m1")
        self.assertEqual((report["summary"]["wrong"], report["observed_regret"]), (1, 2))
        uncertain = test_decisions(env, cp, {"a": [0], "b": [1]}, {"a": [0, 2], "b": [0, 2]}, model_version="m1")
        self.assertEqual(uncertain["summary"]["unknown"], 1)
        cp.release(); env.reset(0, max_steps=1); cp = env.clone(); calls = []
        report = test_decisions(env, cp, {"a": [0, 0], "b": [1, 1]}, {"a": 0, "b": 2},
                                model_version="m1", measure=lambda *args: calls.append(1))
        self.assertEqual(calls, [])
        self.assertIsNone(report["observed_regret"])
        self.assertEqual(report["summary"]["unknown"], 1)
        cp.release()
