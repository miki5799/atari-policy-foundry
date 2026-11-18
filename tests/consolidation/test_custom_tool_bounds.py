"""Model-triggered tool operations of the custom learner's Codex profiles stay bounded by the
learning deadline, end their own processes, and read files only through the capsule sandbox."""
import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from jaxatari_harness.backends.custom import apply_patch, code_mode_tools
from jaxatari_harness.backends.custom.unified_exec import ToolError, UnifiedExec
from jaxatari_harness.backends.learner_runtime import python_identity
from jaxatari_harness.backends.sandbox_tools import sandbox_profile
from jaxatari_harness.configuration import compile_run
import test_custom_learner as learner
from test_custom_codex_profile import DONE, call, codex_config
from test_custom_learner import Scripted, response

try:
    PATCHER = apply_patch.executable_identity()['path']
except (OSError, ValueError, subprocess.SubprocessError):
    PATCHER = None
PNG = b'\x89PNG\r\n\x1a\n' + b'\0' * 16


def live(marker):
    """Processes whose command line names `marker` (a run-private path)."""
    rows = subprocess.run(['/bin/ps', '-axo', 'stat=,command='], capture_output=True, text=True).stdout
    return [line for line in rows.splitlines() if marker in line and not line.lstrip().startswith('Z')]


def until(pending, seconds):
    end = time.monotonic() + seconds
    while (result := pending.poll()) is None and time.monotonic() < end:
        time.sleep(.005)
    return result


@unittest.skipUnless(sys.platform == 'darwin' and PATCHER, 'requires macOS Seatbelt and the pinned Codex 0.160')
class Tools(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.capsule, self.private = self.root / 'capsule', self.root / 'private'
        for path in (self.capsule, self.capsule / '.tmp', self.private):
            path.mkdir()
        self.identity = python_identity(sys.executable)
        entry = apply_patch.install_entry_point(self.private, PATCHER)
        self.profile = self.private / 'capsule.sb'
        self.profile.write_text(sandbox_profile(self.capsule, self.identity, pty=True,
                                                executables=(PATCHER, str(entry))))
        self.unified = UnifiedExec(self.capsule, self.profile, allow_login_shell=False)
        self.addCleanup(self.unified.close)

    def patcher(self, seconds=30):
        return apply_patch.ApplyPatch(self.capsule, self.profile, self.private, self.identity, PATCHER,
                                      deadline=time.time() + seconds)

    def test_write_to_a_terminal_that_does_not_read_never_blocks_and_ends_with_the_session(self):
        pending, finish = self.unified.begin('exec_command', {'cmd': 'stty raw -echo; exec sleep 60', 'tty': True,
                                                              'yield_time_ms': 500})
        self.assertEqual(until(pending, 5), 'yielded')
        session_id = finish('yielded')[2]['session_id']
        session = self.unified.sessions[session_id]
        started = time.monotonic()
        pending, finish = self.unified.begin('write_stdin', {'session_id': session_id, 'chars': 'x' * 1_000_000,
                                                             'yield_time_ms': 250})
        self.assertLess(time.monotonic() - started, 1)  # the coordinator is not held by the write
        self.assertTrue(session.stdin)  # the terminal did not take it all
        self.assertIsNone(until(pending, 1))  # still writing: the yield window has not started
        self.unified.close()  # what the run's deadline or end does
        self.assertIsNotNone(session.process.returncode)
        self.assertEqual(live(str(self.capsule)), [])

    def test_written_input_reaches_a_reading_terminal_before_the_yield(self):
        pending, finish = self.unified.begin('exec_command', {'cmd': 'read x; echo got ${#x}', 'tty': True,
                                                              'yield_time_ms': 250})
        self.assertEqual(until(pending, 5), 'yielded')
        session_id = finish('yielded')[2]['session_id']
        pending, finish = self.unified.begin('write_stdin', {'session_id': session_id, 'chars': 'abc\n',
                                                             'yield_time_ms': 2000})
        self.assertEqual(until(pending, 5), 'exited')
        self.assertIn('got 3', finish('exited')[0])

    def test_two_collectors_of_one_session_both_report_its_exit(self):
        first, finish_first = self.unified.begin('exec_command', {'cmd': 'sleep 0.3; echo done', 'yield_time_ms': 5000},
                                                 structured=True)
        identifier = next(iter(self.unified.sessions))
        second, finish_second = self.unified.begin('write_stdin', {'session_id': identifier}, structured=True)
        self.assertEqual((until(first, 5), until(second, 10)), ('exited', 'exited'))
        values = [finish_first('exited')[0], finish_second('exited')[0]]
        self.assertEqual([value['exit_code'] for value in values], [0, 0])
        self.assertEqual(self.unified.sessions, {})

    def test_patch_targets_that_are_named_pipes_fail_verification_without_blocking(self):
        os.mkfifo(self.capsule / 'pipe')
        target = self.capsule / 'pipe'
        patcher = self.patcher()
        started = time.monotonic()
        update, _, _ = patcher.apply('*** Begin Patch\n*** Update File: pipe\n@@\n-a\n+b\n*** End Patch')
        delete, _, _ = patcher.apply('*** Begin Patch\n*** Delete File: pipe\n*** End Patch')
        self.assertLess(time.monotonic() - started, 10)
        self.assertEqual(update, f'apply_patch verification failed: Failed to read file to update {target}: '
                                 f'path `{target}` is not a file')
        self.assertEqual(delete, f'apply_patch verification failed: Failed to read {target}: '
                                 f'path `{target}` is not a file')

    def test_a_patch_blocked_on_a_named_pipe_is_killed_at_the_learning_deadline(self):
        os.mkfifo(self.capsule / 'pipe')
        patcher = self.patcher(seconds=2)
        started = time.monotonic()
        with self.assertRaises(apply_patch.Deadline):
            patcher.apply('*** Begin Patch\n*** Add File: pipe\n+x\n*** End Patch')
        self.assertLess(time.monotonic() - started, 5)
        self.assertEqual(live(str(self.private)), [])
        # An ordinary patch is unaffected.
        text, _, record = self.patcher().apply('*** Begin Patch\n*** Add File: a.txt\n+one\n*** End Patch')
        self.assertEqual((record['exit_code'], (self.capsule / 'a.txt').read_text()), (0, 'one\n'))
        self.assertTrue(text.startswith('Exit code: 0\n'))

    def nested(self):
        return code_mode_tools.NestedTools(self.capsule, self.unified, self.patcher(), lambda *_: None)

    def test_view_image_reads_capsule_images_and_refuses_escaping_symlinks(self):
        (self.capsule / 'real.png').write_bytes(PNG)
        (self.capsule / 'link.png').symlink_to(self.capsule / 'real.png')
        secret = self.root / 'secret.png'
        secret.write_bytes(PNG + b'secret')
        (self.capsule / 'escape.png').symlink_to(secret)
        tools = self.nested()
        for name in ('real.png', 'link.png'):
            shown = tools.view_image(json.dumps({'path': name}))
            self.assertEqual(shown['image_url'], 'data:application/octet-stream;base64,'
                             + base64.b64encode(PNG).decode())
        with self.assertRaisesRegex(ToolError, r'^unable to locate image at `.*escape\.png`: Operation not permitted'):
            tools.view_image(json.dumps({'path': 'escape.png'}))

    def test_view_image_symlink_swapped_after_validation_is_read_inside_the_sandbox(self):
        (self.capsule / 'real.png').write_bytes(PNG)
        link = self.capsule / 'img.png'
        link.symlink_to(self.capsule / 'real.png')
        secret = self.root / 'secret.png'
        secret.write_bytes(PNG + b'secret')
        pipe = self.capsule / 'pipe'
        os.mkfifo(pipe)
        tools = self.nested()
        for replacement, error in ((secret, r'^unable to read image at `.*img\.png`: Operation not permitted'),
                                   (pipe, r'^image path `.*img\.png` is not a file$')):
            with self.subTest(replacement=replacement.name):
                checked = os.path.isfile

                def swap(path, replacement=replacement):
                    result = checked(path)  # the last check before the read
                    link.unlink()
                    link.symlink_to(replacement)
                    return result

                with patch.object(code_mode_tools.os.path, 'isfile', swap):
                    with self.assertRaisesRegex(ToolError, error):
                        tools.view_image(json.dumps({'path': 'img.png'}))
                link.unlink()
                link.symlink_to(self.capsule / 'real.png')


@unittest.skipUnless(sys.platform == 'darwin' and PATCHER, 'requires macOS Seatbelt and the pinned Codex 0.160')
class DeadlineLifecycle(unittest.TestCase):
    setUp, _run = learner.CustomLifecycle.setUp, learner.CustomLifecycle._run

    def test_run_with_a_patch_blocked_on_a_named_pipe_ends_at_its_deadline(self):
        patch_call = {'type': 'custom_tool_call', 'id': 'ctc_add', 'call_id': 'call_add', 'name': 'apply_patch',
                      'status': 'completed', 'input': '*** Begin Patch\n*** Add File: pipe\n+x\n*** End Patch'}
        transport = Scripted(response(call('fifo', 'exec_command', cmd='mkfifo pipe')), response(patch_call),
                             response(DONE))
        started = time.monotonic()
        run, result, transcript = self._run(compile_run(codex_config(budget={'frames': 500, 'seconds': 4})),
                                            transport, 'fifo')
        self.assertLess(time.monotonic() - started, 30)
        self.assertTrue(run.outcome.deadline_reached)
        self.assertEqual(run.outcome.stop_reason, 'wall_deadline')
        self.assertEqual(len(transport.requests), 2)
        closed = [row for row in transcript if row['kind'] == 'tool_result' and row['call_id'] == 'call_add']
        self.assertEqual(closed[0]['stop'], 'wall_deadline')
        self.assertEqual(live(str(run.private)), [])


if __name__ == '__main__':
    unittest.main()
