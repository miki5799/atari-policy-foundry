"""Scripted end-to-end checks of the L0, L1, C and D study arms (issue #64).

Guards what a live run would not show: which tools each arm can call, what the host puts in
L0/L1 context, and that every game frame of C and D is charged to the learning budget.
"""
from hashlib import sha256
import json
import shlex
import sys
import unittest

from jaxatari_harness.configuration import compile_run

import test_progressive_ab as ab
from test_progressive_ab import (CONTINUATION, Scripted, VALID_POLICY_V1, VALID_POLICY_V2, done_message, fn_call,
                                 response, study_config)

HOST_STARTS = {'train': 2, 'validation_panels': 0}


def fenced(source):
    return done_message('Here is the policy.\n\n```python\n' + source + '```\n')


class Dynamic(Scripted):
    """Scripted replies that may be built from the request, for handles the broker draws at random."""

    def start(self, body, **kwargs):
        index = len(self.requests)
        if callable(self.replies[index]):
            replies = list(self.replies)
            replies[index] = replies[index](json.loads(body))
            self.replies = tuple(replies)
        return super().start(body, **kwargs)


def last_output(request):
    return json.loads(request['input'][-1]['output'])


class SixConditions(unittest.TestCase):
    setUp = ab.ProgressiveABQualification.setUp
    _run = ab.ProgressiveABQualification._run
    _tool_outputs = ab.ProgressiveABQualification._tool_outputs

    def test_l0_submits_the_reply_once_without_tools(self):
        recipe = compile_run(study_config('apf-l0-prior', tools='none', feedback='blind', starts=HOST_STARTS,
                                          tests={'mode': 'sync', 'frames': 'chosen'}))
        transport = Scripted(response(CONTINUATION, fenced(VALID_POLICY_V1)))
        _, result, _ = self._run(recipe, transport, 'l0')
        self.assertEqual(len(transport.requests), 1)
        self.assertEqual(transport.requests[0]['input'][0]['tools'], [])
        self.assertEqual(result['completion']['selection_source'], 'explicit_submission')
        self.assertEqual(result['policy_sha256'], sha256(VALID_POLICY_V1.encode()).hexdigest())
        self.assertEqual(result['completion']['tested_candidate_count'], 0)

        _, malformed, _ = self._run(recipe, Scripted(response(CONTINUATION, done_message('no code'))), 'l0-bad')
        self.assertEqual(malformed['policy_status'], 'no_evaluable_policy')

    def test_l1_host_tests_each_reply_and_reports_the_worst_trajectory(self):
        recipe = compile_run(study_config('apf-l1-iterative', starts=HOST_STARTS))
        transport = Scripted(response(CONTINUATION, fenced(VALID_POLICY_V1)), response(fenced(VALID_POLICY_V2)),
                             response(done_message('SUBMIT')))
        _, result, _ = self._run(recipe, transport, 'l1')
        self.assertTrue(all(r['input'][0]['tools'] == [] for r in transport.requests))
        report = transport.requests[1]['input'][-1]
        self.assertEqual(report['role'], 'user')
        text = report['content'][0]['text']
        self.assertTrue(text.startswith('Tested `policy.py`:\n\n```python\n' + VALID_POLICY_V1 + '```'))
        self.assertIn('"fold":"train"', text)
        trajectory = json.loads(text.rsplit('\n\n', 1)[1])['rows']
        self.assertEqual(['next_observation' in row for row in trajectory], [False] * 5 + [True])
        self.assertIn('Trajectory of the lowest-return episode (Train start 0, 6 rows): all rows.', text)
        self.assertEqual(result['completion']['selection_source'], 'explicit_submission')
        self.assertEqual(result['completion']['tested_candidate_count'], 2)
        self.assertEqual(result['policy_sha256'], sha256(VALID_POLICY_V2.encode()).hexdigest())

        # The fixed test no longer fits: learning ends and the last tested policy is used.
        short = compile_run(study_config('apf-l1-iterative', starts=HOST_STARTS, budget={'frames': 150, 'seconds': 30}))
        _, stopped, _ = self._run(short, Scripted(response(CONTINUATION, fenced(VALID_POLICY_V1)),
                                                  response(fenced(VALID_POLICY_V2)),
                                                  response(fenced(VALID_POLICY_V1))), 'l1-budget')
        self.assertEqual(stopped['completion']['learner_stop_reason'], 'frame_budget')
        self.assertEqual(stopped['completion']['selection_source'], 'last_tested_candidate')
        self.assertEqual(stopped['policy_sha256'], sha256(VALID_POLICY_V2.encode()).hexdigest())

    def _explorer_script(self, extra=None):
        handles = {}

        def after(name, build):
            def reply(request):
                handles[name] = last_output(request)
                return response(build())
            return reply

        return handles, Dynamic(
            response(CONTINUATION, fn_call('w1', 'write_policy', {'content': VALID_POLICY_V1})),
            response(fn_call('o', 'game_open', {})),
            after('open', lambda: fn_call('r', 'game_reset', {'session': handles['open']['session'], 'start': 0})),
            after('reset', lambda: fn_call('s', 'game_step', {'session': handles['open']['session'],
                                                               'actions': ['FIRE', 2]})),
            after('step', lambda: fn_call('c', 'game_clone', {'session': handles['open']['session']})),
            after('clone', lambda: fn_call('ro', 'game_rollout', {'session': handles['open']['session'],
                                                                   'decisions': 10})),
            after('rollout', lambda: fn_call('rs', 'game_restore', {'session': handles['open']['session'],
                                                                     'checkpoint': handles['clone']['checkpoint']})),
            after('restore', lambda: fn_call('h', 'read_history', {'history': handles['restore']['history']})),
            after('history', lambda: extra or fn_call('sub', 'submit_policy', {})),
            *([response(fn_call('sub', 'submit_policy', {}))] if extra else []),
        )

    def _check_explorer(self, handles, run, result):
        reset, step, rollout = handles['reset'], handles['step'], handles['rollout']
        self.assertEqual(step['rewards'], [10.0, 20.0])
        self.assertEqual((rollout['steps'], rollout['rewards'], rollout['terminated']), (3, [10.0] * 3, True))
        self.assertEqual((handles['restore']['decisions'], handles['restore']['continuation']), (2, 'exact'))
        self.assertEqual([row['action'] for row in handles['history']['rows'][1:]], [1, 2])
        budget = json.loads((run.private / 'result.json').read_text())['learning_budget']
        self.assertEqual(budget['charged_native_frames'], reset['startup_native_frames'] + 4 * 5)
        self.assertEqual(result['policy_sha256'], sha256(VALID_POLICY_V1.encode()).hexdigest())

    def test_c_native_game_tools_without_shell(self):
        recipe = compile_run(study_config('apf-c-native-game', tools='interactive'))
        handles, transport = self._explorer_script()
        run, result, _ = self._run(recipe, transport, 'c')
        names = [t['name'] for t in transport.requests[0]['input'][0]['tools'][0]['tools']]
        self.assertEqual(names[7:], ['game_open', 'game_reset', 'game_observe', 'game_step', 'game_rollout',
                                     'game_clone', 'game_restore', 'game_release', 'game_close'])
        self._check_explorer(handles, run, result)

    @unittest.skipUnless(sys.platform == 'darwin', 'Variant D Seatbelt shell requires macOS')
    def test_d_shell_reaches_the_same_sessions_and_budget(self):
        recipe = compile_run(study_config('apf-d-shell-game', tools='interactive'))
        script = shlex.join(['python3', '-c',
            'import environment\n'
            'with environment.Environment() as env:\n'
            '    env.reset(1)\n'
            '    row = env.step("FIRE")\n'
            '    assert set(row) == {"observation", "action", "next_observation", "reward", "terminated",\n'
            '                        "truncated", "native_frames"}, row\n'
            '    print("shell_step", row["reward"], env.history_id)\n'])
        handles, transport = self._explorer_script(fn_call('sh', 'exec_command', {'cmd': script}))
        run, result, transcript = self._run(recipe, transport, 'd')
        names = [t['name'] for t in transport.requests[0]['input'][0]['tools'][0]['tools']]
        self.assertEqual(names[-2:], ['exec_command', 'write_stdin'])
        self.assertIn('shell_step 10.0', self._tool_outputs(transcript)[-2][1])
        budget = json.loads((run.private / 'result.json').read_text())['learning_budget']
        # The shell episode pays its startup and one decision on the same ledger and history.
        self.assertGreaterEqual(budget['charged_native_frames'], handles['reset']['startup_native_frames'] + 4 * 6)
        self.assertEqual(budget['charged_native_frames'], budget['public_history_native_frames'])


if __name__ == '__main__':
    unittest.main()
