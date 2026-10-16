#!/usr/bin/env python3
"""Explicit pure metadata qualification: no policy compilation or real factories."""
import contextlib
import copy
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import collector
from observer import ReturnObserver


def observation(step=0, *, x=32, y=100, oxygen=9, carried=1, lives=3, player=True, patrol=None):
    objects = [{"category": key, "value": value, "hud": True} for key, value in
               (("OxygenBar", oxygen), ("CollectedDivers", carried), ("Lives", lives))]
    if player:
        objects.append({"category": "Player", "x": x, "y": y, "width": 16, "height": 11, "hud": False})
    if patrol is not None:
        objects.append({"category": "SurfaceSubmarine", "x": patrol, "y": 46, "width": 8, "height": 8, "hud": False})
    return {"episode_step": step, "objects": objects}


class CannedRuntime:
    """One supplied metadata transition or exception; actual native effects=0."""
    def __init__(self, transition):
        self.transition = transition
        self.calls = 0

    def reset(self, seed):
        return observation()

    def step(self, action):
        self.calls += 1
        if isinstance(self.transition, BaseException):
            raise self.transition
        return copy.deepcopy(self.transition)


class CannedWorker:
    def __init__(self, close_error=None):
        self.close_error = close_error

    def reset(self):
        pass

    def act(self, obs):
        return 10  # Fixture constant; never executes a policy.

    def close(self):
        if self.close_error:
            raise self.close_error


def transition(frames=2, *, end="game_over"):
    return {"observation": observation(1), "reward": 7.0, "native_frames": frames,
            "terminated": end == "game_over", "truncated": end == "decision_guard", "termination_reason": end}


class PureChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="o13-pure-")
        self.addCleanup(self.temp.cleanup)
        self.output = Path(self.temp.name)
        self.binding = json.loads((HERE / "contract.json").read_bytes())
        self.binding["series_deadline_unix"] = 1000
        self.clock = type("Clock", (), {"time": staticmethod(lambda: 500), "monotonic": staticmethod(lambda: 500)})

    def collect(self, runtime, worker=None, **kwargs):
        return collector.collect_case(self.binding, {"scope": "unallocated pure canned metadata only"}, 0,
                                      self.output, runtime_factory=lambda _: runtime,
                                      worker_factory=lambda _: worker or CannedWorker(), clock=self.clock, **kwargs)

    def result(self):
        return json.loads((self.output / "case-0-original/result.json").read_bytes())

    def test_ablation_bytes(self):
        identity = collector.policy_identity()
        self.assertEqual(identity, self.binding["policy_sha256"])
        self.assertFalse(self.binding["execution_authorized"])
        self.assertEqual([c["seed"] for c in self.binding["cases"]], [100001796, 100001796, 100001797, 100001797])

    def test_retained_public_windows_against_independent_oracle(self):
        raw = subprocess.check_output(["git", "-C", str(collector.ROOT), "show",
              "2c9979a9fa36d96aaaf9c8ac8f6f307fe31c3a97:research/jaxatari/analyses/o13-publictrace-oracle-20261016/ORACLE.json"])
        self.assertEqual(hashlib.sha256(raw).hexdigest(), "e13cb5514698109f6f821c8aac6709e5902985afab94f074d4a13cd641ebd831")
        oracle = json.loads(raw)
        outcome_names = {"public-refill-success": "refill_success", "public-life-loss": "life_loss", "window-expired": "window_expired"}
        for case in oracle["cases"]:
            compressed = Path(case["source_trace"]).read_bytes()
            self.assertEqual(hashlib.sha256(compressed).hexdigest(), case["compressed_sha256"])
            rows = gzip.decompress(compressed).splitlines()
            observer = ReturnObserver()
            for decision, line in enumerate(rows[1:4097]):
                row = json.loads(line)
                observer.before(row["observation_before"], decision)
                observer.after(row["observation_before"], row["observation_after"], decision)
            actual = observer.finish("retained_prefix_end")["events"]
            self.assertEqual(len(actual), case["historical_activation_n"])
            for event, expected in zip(actual, case["activations"]):
                self.assertEqual(event["decision"], expected["input_index"])
                self.assertEqual(event["outcome"], outcome_names[expected["outcome"]])
                self.assertEqual(event["end_decision"], expected["outcome_transition_index"])
                self.assertEqual(event["transitions"], expected["actual_window_transitions"])
                self.assertEqual(event["minimum_public_refill_patrol_gap"], expected["minimum_public_patrol_gap"])
                self.assertEqual(event["surface_patrol_visible_samples"] + event["surface_patrol_absent_samples"], len(expected["refill_after_indices"]))
                self.assertEqual(event["player_absent_samples"], len(expected["missing_player_after_indices"]))

    def test_fixed_pairs_preserve_null_benefit_and_missingness(self):
        cases = [{**c, "return_eligible": True, "gameplay_status": "completed", "bounded_return": 7,
                  "confirmed_native_frames": 2, "uncertain_native_frames_upper_bound": 0} for c in self.binding["cases"]]
        self.assertEqual(collector.summarize_cases(cases)["mean_paired_delta"], 0)
        self.assertIsNone(collector.summarize_cases(cases[:3])["mean_paired_delta"])
        cases[1]["return_eligible"] = False
        self.assertEqual(collector.summarize_cases(cases)["complete_pair_n"], 1)
        with self.assertRaises(ValueError):
            collector.summarize_cases(cases + [cases[0]])

    def test_surface_cache_life_reset_and_missing_player(self):
        o = ReturnObserver()
        self.assertIsNone(o.before(observation(player=False, lives=2), 0))
        self.assertEqual(o.last_lives, 3)
        self.assertIsNotNone(o.before(observation(), 1))
        self.assertIsNone(o.before(observation(), 2))
        self.assertIsNotNone(o.before(observation(lives=4), 3))
        self.assertEqual(o.events[-1]["overlap_group"], o.events[0]["overlap_group"])
        self.assertIsNone(o.before(observation(y=46, oxygen=63, carried=0, lives=4), 4))
        self.assertFalse(o.surface)
        self.assertIsNotNone(o.before(observation(oxygen=20, carried=6, lives=4), 5))
        self.assertTrue(o.events[-1]["six_divers_trigger"])

    def test_window_256_includes_last_after_success_and_censor(self):
        for success in (True, False):
            o = ReturnObserver(); before = observation(); o.before(before, 0)
            for d in range(256):
                after = observation(d + 1, y=46, oxygen=63, carried=0) if success and d == 255 else observation(d + 1)
                o.after(before, after, d); before = after
            self.assertEqual(o.events[0]["outcome"], "refill_success" if success else "window_expired")
            self.assertEqual(o.events[0]["transitions"], 256)
        o = ReturnObserver(); o.before(observation(), 4095)
        o.after(observation(), observation(4096), 4095)
        self.assertEqual(o.finish("decision_guard")["events"][0]["outcome"], "right_censored")

    def test_bonus_then_loss_and_public_gap_na(self):
        o = ReturnObserver(); start = observation(); o.before(start, 0)
        o.after(start, observation(1, lives=4, player=False), 0)
        self.assertEqual(o.events[0]["outcome"], "open")
        self.assertEqual(o.events[0]["player_absent_samples"], 1)
        o.after(observation(1, lives=4), observation(2, lives=3, y=46, oxygen=63, carried=0), 1)
        self.assertEqual(o.events[0]["outcome"], "life_loss")
        n = ReturnObserver(); n.before(start, 0)
        n.after(start, observation(1, y=46, oxygen=62, carried=0), 0)
        self.assertIsNone(n.events[0]["minimum_public_refill_patrol_gap"])
        n.after(observation(1), observation(2, y=46, oxygen=63, carried=0, patrol=100), 1)
        self.assertEqual(n.events[0]["minimum_public_refill_patrol_gap"], 52)
        self.assertEqual(n.events[0]["surface_patrol_absent_samples"], 1)

    def test_confirmed_partial_repeat_natural_end(self):
        result = self.collect(CannedRuntime(transition(2)))
        self.assertEqual(result["confirmed_native_frames"], 2)
        self.assertEqual(result["uncertain_native_frames_upper_bound"], 0)
        self.assertIsNone(result["pending_effect"])
        self.assertEqual(result["bounded_return"], 7)
        self.assertTrue(result["return_eligible"])
        self.assertIsNone(result["charged_native_frames"])

    def test_pending_primary_survives_close_and_result_write(self):
        original = ArithmeticError("canned original step error")
        runtime = CannedRuntime(original)
        def fail_write(path, value):
            raise OSError("canned result persistence error")
        terminal = io.StringIO()
        with contextlib.redirect_stderr(terminal):
            with self.assertRaises(ArithmeticError) as caught:
                self.collect(runtime, CannedWorker(OSError("canned close error")), result_writer=fail_write)
        self.assertIs(caught.exception, original)
        result = json.loads(terminal.getvalue())["terminal_reporting_failure"]
        self.assertEqual(result["confirmed_native_frames"], 0)
        self.assertEqual(result["uncertain_native_frames_upper_bound"], 4)
        self.assertEqual(result["worker_closure"], "unknown")
        self.assertFalse(result["next_case_allowed"])
        self.assertEqual([e["phase"] for e in result["extra_errors"]], ["worker_close", "result_write"])
        self.assertEqual(runtime.calls, 1)
        self.assertIsNone(result["bounded_return"])

    def test_complete_gameplay_survives_close_failure_and_blocks_next(self):
        original = OSError("canned close failure")
        with self.assertRaises(OSError) as caught:
            self.collect(CannedRuntime(transition()), CannedWorker(original))
        self.assertIs(caught.exception, original)
        result = self.result()
        self.assertEqual(result["bounded_return"], 7)
        self.assertTrue(result["return_eligible"])
        self.assertEqual(result["reporting_status"], "pending_write_ack")
        self.assertEqual(result["technical_status"], "failed")
        self.assertEqual(result["cleanup_status"], "failed")
        called = []
        with self.assertRaises(ValueError):
            collector.collect_case(self.binding, {}, 1, self.output,
                                   runtime_factory=lambda _: called.append(True), worker_factory=None, clock=self.clock)
        self.assertFalse(called)

    def test_confirmed_gameplay_survives_observer_reporting_fault(self):
        original = ValueError("canned observer error after known endpoint")
        with patch.object(collector.ReturnObserver, "after", side_effect=original):
            with self.assertRaises(ValueError) as caught:
                self.collect(CannedRuntime(transition()))
        self.assertIs(caught.exception, original)
        result = self.result()
        self.assertEqual(result["confirmed_native_frames"], 2)
        self.assertEqual(result["bounded_return"], 7)
        self.assertTrue(result["return_eligible"])
        self.assertEqual(result["reporting_status"], "failed")

    def test_short_guard_and_expired_admission_are_not_completion(self):
        with self.assertRaises(ValueError):
            self.collect(CannedRuntime(transition(4, end="decision_guard")))
        result = self.result()
        self.assertIsNone(result["bounded_return"])
        self.assertFalse(result["return_eligible"])
        self.assertEqual(result["confirmed_native_frames"], 4)
        self.assertEqual(result["uncertain_native_frames_upper_bound"], 0)
        self.binding["series_deadline_unix"] = 499
        called = []
        with self.assertRaises(TimeoutError):
            collector.collect_case(self.binding, {}, 0, self.output / "expired",
                                   runtime_factory=lambda _: called.append(True), worker_factory=None, clock=self.clock)
        self.assertFalse(called)


if __name__ == "__main__":
    parser_args = sys.argv[1:]
    if parser_args:
        raise SystemExit("No runtime/backend/selection arguments; run this pinned pure file once")
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(PureChecks))
    forbidden = [n for n in sys.modules if n == "jax" or n.startswith("jaxatari") or n in ("policy_process", "policy_worker", "o13_frozen_runtime", "o13_frozen_policy_process")]
    print(json.dumps({"tests": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
                      "actual_policy_calls": 0, "actual_runtime_imports": 0, "native_frames": 0,
                      "models_auth_sdk_registry": 0, "forbidden_implementation_modules_loaded": forbidden,
                      "scope": "Pure source/observer/canned metadata callbacks only"}))
    raise SystemExit(not result.wasSuccessful() or bool(forbidden))
