"""Observed operational failures stay recoverable: a slow process listing, an incomplete evaluation
and a remote job that fails after uploading some episodes."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from jaxatari_harness import assessments, remote
from jaxatari_harness.backends import sandbox_tools


class ProcessListing(unittest.TestCase):
    def test_a_slow_listing_is_retried_not_fatal(self):
        calls = []

        def check_output(argv, **options):
            calls.append(options['timeout'])
            if len(calls) == 1:
                raise subprocess.TimeoutExpired(argv, options['timeout'])
            return '  10   1  501  10 Ss\n'

        with patch.object(sandbox_tools.subprocess, 'check_output', check_output):
            self.assertEqual(sandbox_tools._process_rows(), {10: (1, 501, 10, 'Ss')})
        self.assertEqual(len(calls), 2)
        self.assertGreater(calls[0], 1)  # issue #26 F2: 1 s was too short on a loaded host


class IncompleteEvaluations(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def evaluation(self, run_id, status, result=None, attempts=()):
        directory = self.root / '.runs/mspacman' / run_id
        (directory / 'private').mkdir(parents=True)
        (directory / 'reservation.json').write_text(json.dumps({'run_id': run_id, 'kind': 'evaluation',
                                                                'evaluation_seeds': [1, 2, 3]}))
        (directory / 'private/status.json').write_text(json.dumps(status))
        if result is not None:
            (directory / 'private/result.json').write_text(json.dumps(result))
        (directory / 'private/attempts.json').write_text(json.dumps(list(attempts)))
        return directory

    def test_failed_and_limited_panels_are_listed_with_their_retry(self):
        self.evaluation('scored', {'state': 'completed'}, {'held_out': True, 'scoring': {'primary_mean': 3.0}})
        failed = self.evaluation('failed', {'state': 'failed', 'message': 'gh run watch failed'},
                                 attempts=[{'state': 'failed', 'remote': {'runner': 'ubuntu-24.04'}}])
        self.evaluation('limited', {'state': 'completed_with_limitations'},
                        {'held_out': True, 'scoring': {'primary_mean': None, 'valid_n': 2}})
        rows = {row['run_id']: row for row in assessments.incomplete(self.root)}
        self.assertEqual(sorted(rows), ['failed', 'limited'])
        self.assertEqual(rows['failed']['retry'], f'tools/evaluate.py execute {failed} --remote ubuntu-24.04')
        self.assertEqual((rows['limited']['valid_n'], rows['limited']['panel_size']), (2, 3))


class PartialRemoteArtifacts(unittest.TestCase):
    def test_episodes_of_a_failed_remote_job_are_kept_as_attempt_evidence(self):
        output = Path(self.enterContext(tempfile.TemporaryDirectory())) / 'episodes'

        def gh(*args, **_):
            directory = Path(args[args.index('--dir') + 1])
            (directory / 'episodes').mkdir()
            (directory / 'episodes/seed-1.json').write_text('{}')

        note = remote._partial_download(gh, 7, output)
        self.assertEqual([p.name for p in output.iterdir()], ['seed-1.json'])
        self.assertIn('partial episodes kept', note)

        def unavailable(*args, **_):
            raise subprocess.CalledProcessError(1, ['gh', *args])

        self.assertIn('not retrieved', remote._partial_download(unavailable, 7, output.with_name('other')))


if __name__ == '__main__':
    unittest.main()
