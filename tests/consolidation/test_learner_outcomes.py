"""One outcome rule for every learner backend: which runs freeze a policy, how the run ends, how the
pinned custom S1/S2 scheduler classifies it, and which policies may be evaluated."""
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from jaxatari_harness import assessments
from jaxatari_harness.autonomous import frozen_outcome_class, outcome_class
from jaxatari_harness.backends.custom.transport import Exchange
from jaxatari_harness.configuration import compile_run
import test_custom_learner as learner
from test_custom_learner import DONE, Scripted, call, config, event, python, response

SCHEDULER = Path(__file__).resolve().parents[2] / 'research/jaxatari/studies/custom-s1-s2-20261118/scheduler.py'
SAVE_POLICY = python("from pathlib import Path\n"
                     "Path('policy.py').write_text('class Policy:\\n def act(self, observation): return 1\\n')")


def pinned_scheduler():
    """The custom S1/S2 study's scheduler as pinned; only its pure `classify` is used."""
    spec = importlib.util.spec_from_file_location('custom_s1_s2_scheduler', SCHEDULER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class OutcomeRule(unittest.TestCase):
    def test_classes_from_exit_deadline_and_submission(self):
        cases = [  # (exit code, deadline reached, submitted) -> class
            ((0, False, False), 'learner_exit'),   # Codex exits 0; custom model_stopped
            ((1, False, False), 'failed'),         # Codex exits 1; custom transport, account, limit stops
            ((-9, True, False), 'budget_stop'),    # killed at the deadline (Codex) / wall_deadline (custom)
            ((1, True, False), 'budget_stop'),
            ((-9, False, True), 'submitted'),      # Codex is killed after an accepted submission
            ((0, False, True), 'submitted'),
        ]
        for arguments, expected in cases:
            self.assertEqual(outcome_class(*arguments), expected, arguments)

    def test_freeze_records_including_custom_freezes_before_the_rule(self):
        completion = lambda reason, stop=None: {'completion': {'completion_reason': reason,
                                                               **({'learner_stop_reason': stop} if stop else {})}}
        cases = [
            (completion('accepted_submission'), 'submitted'),
            (completion('accepted_submission', 'accepted_submission'), 'submitted'),
            (completion('learner_exit'), 'learner_exit'),
            (completion('budget_stop'), 'budget_stop'),
            # Custom freezes made before 18 November 2026 after an unsuccessful stop.
            (completion('learner_interrupted', 'model_stopped'), 'learner_exit'),
            (completion('learner_interrupted', 'account_usage_limit'), 'failed'),
            (completion('learner_interrupted', 'transport_uncertain'), 'failed'),
            (completion('learner_interrupted', 'context_window_limit'), 'failed'),
            ({'learner_exit_code': 0}, None),  # freezes that predate completion records
        ]
        for freeze, expected in cases:
            self.assertEqual(frozen_outcome_class(freeze), expected, freeze)

    def test_pinned_scheduler_is_unchanged_and_importable(self):
        self.assertTrue(callable(pinned_scheduler().classify))


@unittest.skipUnless(sys.platform == 'darwin', 'custom sandbox requires macOS')
class CustomOutcomes(unittest.TestCase):
    """The custom learner saves a policy, then ends in each class; the run is then classified by the
    pinned S1/S2 scheduler from the records a registered run writes."""
    setUp, _run = learner.CustomLifecycle.setUp, learner.CustomLifecycle._run

    def finish(self, transport, label, **settings):
        try:
            self._run(compile_run(config(**settings)), transport, label)
            status = 'completed'
        except RuntimeError as error:
            self.assertRegex(str(error), r'^learner exited unsuccessfully before policy submission \(\w+\)$')
            status = 'failed'
        run = self.last_run
        # `terminal.execute_registered`: the lifecycle failed exactly when the run raised.
        (run.directory / 'terminal-report.json').write_text(json.dumps(
            {'lifecycle': {'status': status, 'owned_close_succeeded': True}}))
        code = 0 if status == 'completed' else 1
        return run, status, pinned_scheduler().classify('learn', run.directory, run.directory / 'no.log', code)

    def assert_evaluable(self, run, evaluable):
        if evaluable:
            assessments._policy(run.directory)
        else:
            self.assertFalse((run.private / 'frozen').exists())

    def test_normal_model_end_freezes_and_is_evaluated(self):
        run, status, classified = self.finish(Scripted(response(call('save', SAVE_POLICY)), response(DONE)), 'done')
        result = json.loads((run.private / 'result.json').read_text())
        self.assertEqual((status, classified), ('completed', 'frozen'))
        self.assertEqual((result['status'], result['learner_status'], result['completion']['learner_stop_reason']),
                         ('completed', 'succeeded', 'model_stopped'))
        freeze = json.loads((run.private / 'frozen/freeze.json').read_text())
        self.assertEqual((freeze['learner_exit_code'], frozen_outcome_class(freeze)), (0, 'learner_exit'))
        self.assert_evaluable(run, True)

    def test_account_and_transport_failures_freeze_nothing_and_are_not_counted(self):
        usage = Exchange('account_usage_limit', event('error', status=429,
                                                      error={'code': 'subscription_sharing_usage_limit_exceeded'}))
        cases = [('usage', [usage], 'quota'),
                 ('uncertain', [Exchange('transport_uncertain')] * 6, 'unresolved'),
                 ('invalid', [response(call('a', 'x'), call('a', 'x'))], 'unresolved')]
        for label, failures, expected in cases:
            with self.subTest(label=label), \
                    patch('jaxatari_harness.backends.custom.backend.retry_delay', return_value=0.01):
                run, status, classified = self.finish(Scripted(response(call('save', SAVE_POLICY)), *failures), label)
                self.assertEqual((status, classified), ('failed', expected))
                self.assertTrue((run.capsule / 'policy.py').is_file())  # saved, but not frozen
                self.assert_evaluable(run, False)

    def test_retry_backoff_past_the_deadline_is_a_budget_stop(self):
        transport = Scripted(response(call('save', SAVE_POLICY)), Exchange('transport_unavailable'))
        with patch('jaxatari_harness.backends.custom.backend.connection_delay', return_value=60):
            run, status, classified = self.finish(transport, 'deadline', budget={'frames': 500, 'seconds': 3})
        self.assertTrue(run.outcome.deadline_reached)
        self.assertEqual((status, classified, run.outcome.stop_reason), ('completed', 'frozen', 'wall_deadline'))
        freeze = json.loads((run.private / 'frozen/freeze.json').read_text())
        self.assertEqual(frozen_outcome_class(freeze), 'budget_stop')
        self.assert_evaluable(run, True)

    def test_policy_frozen_after_an_unsuccessful_stop_is_evaluable_only_as_a_diagnostic(self):
        run, _, _ = self.finish(Scripted(response(call('save', SAVE_POLICY)), response(DONE)), 'legacy')
        path = run.private / 'frozen/freeze.json'
        freeze = json.loads(path.read_text())
        # What the custom learner recorded before 18 November 2026 for an account usage limit.
        freeze['completion'] = {'completion_reason': 'learner_interrupted', 'status': 'saved',
                                'learner_stop_reason': 'account_usage_limit'}
        path.write_text(json.dumps(freeze))
        assessments._policy(run.directory)  # measurable
        self.assertEqual(assessments.learner_outcome(run.directory), 'failed')
        scored = {'held_out': True, 'scoring': {'primary_mean': 5.0}}
        self.assertIsNone(assessments.official_score({**scored, 'learner_outcome': 'failed'}))
        self.assertEqual(assessments.official_score({**scored, 'learner_outcome': 'submitted'}), 5.0)
        self.assertIsNone(assessments.official_score({**scored, 'held_out': False, 'learner_outcome': 'submitted'}))

if __name__ == '__main__':
    unittest.main()
