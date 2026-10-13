"""Essential scientific invariants through the real public protocol; toy dynamics only."""
import json
import unittest
import test_support as fixtures
from instruments import compare_evaluations, test_predictions, find_state, run_contract, compare_policies, compare_actions, index_events, history_page, page


class Policy:
    def __init__(self, action=1):
        self.action, self.n = action, 0

    def act(self, observation):
        self.n += 1
        return self.action


class TerminalToy(fixtures.ToyRuntime):
    def step(self, action):
        row = super().step(action)
        if self.index == 2:
            self._done = True
            row.update(terminated=True, truncated=False, termination_reason="game_over")
        return row


class InstrumentTests(unittest.TestCase):
    setUp = fixtures.SessionFixture.setUp
    exchange = fixtures.SessionFixture.exchange
    env = fixtures.SessionFixture.env


    def test_evaluation_pairs_match_by_seed_and_exclude_censored_or_missing_episodes(self):
        def result(values):
            return dict(status="completed", policy_sha256="test", seeds=list(range(5)), max_steps=10,
                        episodes=[dict(seed=i, status="completed", outcome="game_over", **{"return":v})
                                  for i, v in enumerate(values)])
        baseline, candidate = result([1, 2, 3, 4, 5]), result([2, 1, 3, 999, 999])
        candidate["episodes"][3]["outcome"] = "decision_guard"
        candidate["episodes"].pop()
        candidate["episodes"].reverse()
        report = compare_evaluations(baseline, candidate)
        self.assertEqual(report["summary"], dict(improved=1, worsened=1, unchanged=1,
                                               incomplete=2, mean_delta_complete_pairs=0))
        self.assertEqual([r["delta"] for r in report["rows"]], [1, -1, 0, None, None])
        for changes in (dict(max_steps=9), dict(seeds=[0]), dict(status="running")):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                compare_evaluations(baseline, {**candidate, **changes})

    def test_contract_outcomes_and_handoff(self):
        # Successful last-step arrival, delayed violation, incomplete evidence and natural end.
        cases = [(3, 3, 2, None, 99, False, "pass", 5),
                 (1, 2, 3, 3, 99, False, "fail", 3),
                 (2, 4, 0, None, 2, False, "unknown", 2),
                 (99, 1, 0, None, 99, False, "unknown", 1),
                 (99, 4, 0, None, 99, True, "fail", 2),
                 (2, 4, 0, None, 99, True, "pass", 2),
                 (1, 4, 3, None, 99, True, "unknown", 2)]
        for goal, horizon, handoff, failure, guard, terminal, outcome, steps in cases:
            with self.subTest(outcome=outcome, goal=goal, handoff=handoff, terminal=terminal):
                self.b.runtime = self.e.runtime = TerminalToy() if terminal else fixtures.ToyRuntime()
                env = self.env(); env.reset(0, max_steps=guard)
                result = run_contract(env, Policy(), success=lambda c: c["step"] == goal,
                                      violation=lambda c: c["step"] == failure,
                                      max_steps=horizon, handoff_steps=handoff)
                self.assertEqual((result["outcome"], result["steps"]), (outcome, steps))
                env.close()

    def test_paired_arrivals_copy_memory_and_charge_all_branches(self):
        env = self.env()
        policies = {"a": Policy(0), "b": Policy(1)}
        for seed in (0, 1):
            env.reset(seed); cp = env.clone()
            try:
                report = compare_policies(env, cp, policies, memory_provenance={"a": "reset", "b": "reset"},
                                          success=lambda c: c["cumulative_reward"] > 0, max_steps=2)
                self.assertEqual(report["trials"][1]["versus_baseline"], "unknown")
                self.assertEqual([len(list(env.history(history=t["history"]))) for t in report["trials"]], [3, 2])
                self.assertEqual([p.n for p in policies.values()], [0, 0])
            finally:
                cp.release()
        self.assertEqual(self.b.completed_frames, 24)
        self.assertEqual(self.b.charged_frames, 24)


    def test_prediction_preflight_and_unreached_horizon(self):
        env = self.env(); env.reset(0, max_steps=2); cp = env.clone()
        for value in ({"probability": 2}, {"value": 0, "tolerance": float("nan")}, float("inf")):
            with self.assertRaises(ValueError): test_predictions(env, cp, [1], {1: {"reward": value}})
        self.assertEqual(self.b.completed_frames, 0)
        calls = []
        def measure(initial, rows):
            calls.append(len(rows))
            return {"position": len(rows)}
        report = test_predictions(env, cp, [1]*4, {1: {"position": 1}, 4: {"position": 2}}, measure=measure)
        self.assertEqual(calls, [1])
        self.assertEqual(report["horizons"][1]["scores"]["position"]["status"], "unknown")
        self.assertEqual(self.b.completed_frames, 8)

    def test_events_merge_and_keep_exact_fixed_evidence(self):
        env = self.env(); env.reset(0); list(env.actions([0, 1, 1, 0, 0, 0, 0, 1]))
        events = index_events(env, before=1, after=1)
        self.assertEqual(events["summary"]["windows"], 2)
        window = events["windows"][0]
        self.assertEqual((window["start"], window["stop"], window["event_count"]), (1, 5, 2))
        self.assertFalse(events["windows"][1]["post_complete"])
        env.step(1)
        view = history_page(env, history=events["history"], start=window["start"], stop=window["stop"])
        self.assertEqual(view["rows"], list(env.history(history=events["history"], start=1, stop=5)))
        self.assertNotIn("objects", repr(events))
        self.assertEqual(json.loads(json.dumps(events))["windows"], events["windows"])
        self.assertEqual(len(list(env.history(history=events["history"]))), 9)
        self.assertTrue(page(events["windows"], limit=1)["next_start"] == 1)


    def test_byte_bounded_pages_never_skip_large_rows(self):
        env = self.env(); env.reset(0)
        for _ in range(4): env.step(0, annotation={"text": "ä"*80})
        env.step(0, annotation={"text": "x"*4000})
        rows, cursor = [], 0
        while True:
            view = history_page(env, start=cursor, max_bytes=2048)
            self.assertLessEqual(len(json.dumps(view, ensure_ascii=False).encode()), 2048)
            rows.extend(view["rows"])
            if view["blocked_index"] is not None:
                self.assertEqual((view["blocked_index"], view["next_start"]), (5, 5))
                break
            self.assertGreater(view["next_start"], cursor)
            cursor = view["next_start"]
        self.assertEqual(rows, list(env.history(stop=5)))
        self.assertEqual(history_page(env, start=5, fields=["action"])["rows"], [{"index": 5, "action": 0}])
