"""The custom learner's `codex-0.160-direct` profile: Codex's prompt, opening context and unified exec tools
as direct function tools (the `codex-0.160` code-mode profile is tested in `test_custom_code_mode.py`)."""
import json
from pathlib import Path
import sys
import unittest

from unittest.mock import patch

from jaxatari_harness.backends.custom import codex_context, context, unified_exec
from jaxatari_harness.backends.custom.transport import Exchange
from jaxatari_harness.backends.custom.unified_exec import formatted_truncate, response_text, truncate_tokens
from jaxatari_harness.backends.foundation_codex_context import PROMPT
from jaxatari_harness.configuration import compile_run
import test_custom_learner as learner
from test_custom_learner import Scripted, config, response


def codex_config(**overrides):
    settings = config(**overrides)
    settings['learner']['profile'] = 'codex-0.160-direct'
    return settings


def call(name, tool, **arguments):
    return {'type': 'function_call', 'id': 'fc_' + name, 'name': tool, 'call_id': 'call_' + name,
            'namespace': 'functions', 'status': 'completed', 'arguments': json.dumps(arguments)}


DONE = {'type': 'message', 'role': 'assistant', 'status': 'completed',
        'content': [{'type': 'output_text', 'text': 'done'}]}


class CodexTruncation(unittest.TestCase):
    """Cases from codex-rs `utils/string/src/truncate/tests.rs` and `code_mode/mod.rs`."""

    def test_matches_codex_examples(self):
        self.assertEqual(truncate_tokens('short output', 100), 'short output')
        self.assertEqual(truncate_tokens('abcdef', 0), '…2 tokens truncated…')
        self.assertEqual(truncate_tokens('😀' * 10 + '\nsecond line with text\n', 8),
                         '😀😀😀😀…8 tokens truncated… line with text\n')
        self.assertEqual(formatted_truncate('0123456789' * 4, 5),
                         'Warning: truncated output (original token count: 10)\nTotal output lines: 1\n\n'
                         '0123456789…5 tokens truncated…0123456789')

    def test_response_header(self):
        text = response_text(b'hi\n', 0, 0.12345, 10_000, exit_code=0)
        lines = text.split('\n')
        self.assertRegex(lines[0], r'^Chunk ID: [0-9a-f]{6}$')
        self.assertEqual(lines[1:], ['Wall time: 0.1235 seconds', 'Process exited with code 0',
                                     'Original token count: 1', 'Output:', 'hi', ''])
        running = response_text(b'', 0, 1, 10_000, session_id=4242)
        self.assertIn('Process running with session ID 4242\nOriginal token count: 0\nOutput:\n', running)
        big = response_text(b'x' * 200_000, 0, 1, 10_000, exit_code=0)
        self.assertLessEqual(len(big.encode()), 48_000)
        self.assertIn('Warning: truncated output (original token count: 50000)', big)
        small = response_text(b'y' * 4_000, 0, 1, 100, exit_code=0)
        self.assertIn('…900 tokens truncated…', small)


class CodexProfileContract(unittest.TestCase):
    def test_default_profile_sends_codex_instructions_tools_and_opening(self):
        contract = compile_run(codex_config()).contract
        self.assertEqual((contract['learner_profile'], contract['learner_tools']),
                         ('codex-0.160-direct', 'codex-0.160-direct-v2'))
        capsule = Path('/fixture/capsule')
        identity = {'base_prefix': '/fixture/python'}
        history = codex_context.opening(contract['model'], capsule, identity, today='2026-11-16',
                                        timezone='Europe/Berlin')
        request = context.request(contract, history, 'session-fixture')
        listed, instructions, permissions, environment, prompt = request['input']
        self.assertEqual(listed['tools'], unified_exec.TOOLS)
        self.assertEqual([t['name'] for t in listed['tools'][0]['tools']], ['exec_command', 'write_stdin', 'apply_patch'])
        patch_tool = listed['tools'][0]['tools'][2]
        self.assertEqual((patch_tool['type'], patch_tool['format']['syntax']), ('custom', 'lark'))
        catalog = json.loads(codex_context.CATALOG.read_text())
        template = next(m for m in catalog['models'] if m['slug'] == 'gpt-6.1-sol')['model_messages']
        self.assertEqual(instructions['content'][0]['text'], template['instructions_template'])
        self.assertEqual(len(instructions['content'][0]['text']), 21_769)
        texts = [part['text'] for part in permissions['content']]
        self.assertTrue(texts[0].startswith('<permissions instructions>\nFilesystem sandboxing'))
        self.assertIn(' The writable root is `/fixture/capsule`.', texts[0])
        self.assertIn('- path `/fixture/python/lib/python3.12/site-packages`', texts[0])
        self.assertEqual(texts[1], f'<collaboration_mode>{template["collaboration_modes"]["default"]}'
                                   '</collaboration_mode>')
        env = environment['content'][0]['text']
        self.assertTrue(env.startswith('<environment_context>\n  <cwd>/fixture/capsule</cwd>\n  <shell>zsh</shell>\n'
                                       '  <current_date>2026-11-16</current_date>\n  <timezone>Europe/Berlin'))
        self.assertEqual((prompt['role'], prompt['content'][0]['text']), ('user', PROMPT))

    def test_codex_calls_are_accepted_and_others_rejected(self):
        ok = {'id': 'r', 'status': 'completed', 'output': [call('a', 'exec_command', cmd='ls')]}
        _, action = context.next_action(ok, set(), codex=True)
        self.assertEqual(action, ('call_a', 'exec_command', json.dumps({'cmd': 'ls'})))
        bare = {**call('b', 'write_stdin', session_id=1)}
        bare.pop('namespace')
        self.assertEqual(context.next_action({'output': [bare]}, set(), codex=True)[1][1], 'write_stdin')
        shell = {'type': 'function_call', 'name': 'capsule_shell', 'namespace': 'capsule', 'call_id': 'call_c',
                 'status': 'completed', 'arguments': '{"command":"ls"}'}
        with self.assertRaises(context.InvalidResponse):
            context.next_action({'output': [shell]}, set(), codex=True)

    def test_no_request_limits_and_codex_context_threshold(self):
        limits = compile_run(codex_config()).contract['learner_limits']
        self.assertFalse(set(context.NOT_IN_CODEX) & set(limits))
        for name in context.NOT_IN_CODEX:
            settings = codex_config()
            settings['learner']['limits'] = {name: context.LIMITS[name][0]}
            with self.assertRaises(ValueError):
                compile_run(settings)
        minimal = compile_run(config()).contract
        self.assertEqual(minimal['learner_limits']['requests'], 128)
        self.assertEqual(context.limit(minimal, 'response_bytes'), 512 * 1024)
        self.assertEqual(limits, {})
        contract = compile_run(codex_config()).contract
        self.assertEqual((context.limit(contract, 'response_bytes'), context.limit(contract, 'transcript_bytes')),
                         (None, context.CODEX_TRANSCRIPT_BYTES))
        # Codex has no size limit on call arguments.
        big = {'id': 'r', 'status': 'completed', 'output': [call('a', 'exec_command', cmd='x' * 100_000)]}
        self.assertEqual(context.next_action(big, set(), codex=True)[1][1], 'exec_command')
        # 90 % of gpt-6.1-sol's 272,000-token catalog window, as `auto_compact_token_limit`.
        self.assertEqual(codex_context.compaction_limit('gpt-6.1-sol'), 244_800)
        self.assertEqual(codex_context.context_tokens(100, [{'output': 'x' * 30}]), 100 + 11)  # 43 bytes


class Recording(Scripted):
    """A scripted provider that notes the transport each request was sent on."""

    def __init__(self, *replies):
        super().__init__(*replies)
        self.transports = []

    def start(self, body, *, session, meta=None, **_):
        self.transports.append(meta and meta['transport'])
        return super().start(body, session=session)


@unittest.skipUnless(sys.platform == 'darwin', 'custom sandbox requires macOS')
class CodexProfileLifecycle(unittest.TestCase):
    setUp, _run, _failed = learner.CustomLifecycle.setUp, learner.CustomLifecycle._run, learner.CustomLifecycle._failed

    def outputs(self, transcript):
        return {row['call_id']: row['model_history_output'] for row in transcript if row['kind'] == 'tool_result'}

    def test_apply_patch_matches_codex_verification_and_output(self):
        def patch(name, text):
            return {'type': 'custom_tool_call', 'id': 'ctc_' + name, 'call_id': 'call_' + name,
                    'name': 'apply_patch', 'status': 'completed', 'input': text}
        ok = '*** Begin Patch\n*** Add File: notes/a.txt\n+one\n+two\n*** End Patch'
        update = '*** Begin Patch\n*** Update File: notes/a.txt\n@@\n-two\n+three\n*** End Patch'
        # The second hunk cannot match: Codex verifies first, so the first hunk is not applied either.
        atomic = ('*** Begin Patch\n*** Add File: notes/b.txt\n+x\n*** Update File: notes/a.txt\n@@\n'
                  '-missing\n+y\n*** End Patch')
        # Codex checks hunk by hunk: the missing update target (hunk 2) comes before the repeat (hunk 3).
        order = ('*** Begin Patch\n*** Update File: notes/a.txt\n@@\n-one\n+uno\n*** Update File: q.txt\n@@\n-z\n'
                 '+y\n*** Add File: notes/a.txt\n+y\n*** End Patch')
        # Verification reads under the capsule sandbox: a protected file cannot serve as an oracle.
        hidden = f'*** Begin Patch\n*** Update File: {self.protected}\n@@\n-protected fixture\n+x\n*** End Patch'
        transport = Scripted(response(patch('ok', ok)), response(patch('update', update)),
                             response(patch('atomic', atomic)), response(patch('bad', 'not a patch')),
                             response(patch('gone', '*** Begin Patch\n*** Delete File: gone.txt\n*** End Patch')),
                             response(patch('order', order)), response(patch('hidden', hidden)),
                             response(patch('nul', '*** Begin Patch\n*** Add File: n.bin\n+a\x00b\n*** End Patch')),
                             response(DONE))
        run, result, transcript = self._run(compile_run(codex_config()), transport, 'patch')
        self.assertEqual(result['completion']['learner_stop_reason'], 'model_stopped')
        out = self.outputs(transcript)
        self.assertRegex(out['call_ok'], r'^Exit code: 0\nWall time: [0-9.]+ seconds\nOutput:\n'
                                         r'Success. Updated the following files:\nA notes/a.txt\n$')
        self.assertEqual((run.capsule / 'notes/a.txt').read_text(), 'one\nthree\n')
        self.assertTrue(out['call_atomic'].startswith('apply_patch verification failed: Failed to find expected '
                                                      f'lines in {run.capsule}/notes/a.txt'))
        self.assertFalse((run.capsule / 'notes/b.txt').exists())
        self.assertEqual(out['call_bad'], "apply_patch verification failed: invalid patch: The first line of "
                                          "the patch must be '*** Begin Patch'")
        self.assertEqual(out['call_gone'], f'apply_patch verification failed: Failed to read {run.capsule}/gone.txt: '
                                           'No such file or directory (os error 2)')
        self.assertEqual(out['call_order'], f'apply_patch verification failed: Failed to read file to update '
                                            f'{run.capsule}/q.txt: No such file or directory (os error 2)')
        self.assertEqual(out['call_hidden'], 'apply_patch verification failed: Failed to read file to update '
                                             f'{self.protected}: Operation not permitted (os error 1)')
        self.assertEqual((run.capsule / 'n.bin').read_bytes(), b'a\x00b\n')
        later = transport.requests[1]['input']
        self.assertEqual(later[-1]['type'], 'custom_tool_call_output')

    def test_run_ends_where_codex_would_compact(self):
        near = {'input_tokens': 244_000, 'output_tokens': 790, 'total_tokens': 244_790}  # +~30 for the tool output
        transport = Scripted(response(call('first', 'exec_command', cmd='printf ok'), usage=near),
                             response(DONE))
        # Codex 0.160 would compact here and continue; this learner has no compaction, so the run
        # ends as an implementation limit: unsuccessfully, like any other learner failure.
        _, transcript = self._failed(compile_run(codex_config()), transport, 'context', 'context_window_limit')
        self.assertEqual(len(transport.requests), 1)
        self.assertEqual(len([r for r in transcript if r['kind'] == 'tool_started']), 1)

    def test_contract_routes_and_request_metadata(self):
        self.assertEqual((compile_run(codex_config()).contract['model_route'],
                          compile_run(codex_config()).contract['model_retries']),
                         ('siwc-responses-ws-v3', 'codex-0.160-https-fallback'))
        self.assertEqual((compile_run(config()).contract['model_route'], compile_run(config()).contract['model_retries']),
                         ('siwc-responses-ws-v2', 'codex-0.160'))
        transport = Recording(response(call('first', 'exec_command', cmd='printf ok')), response(DONE))
        run, _, transcript = self._run(compile_run(codex_config()), transport, 'metadata')
        sent = transport.requests[0]['client_metadata']
        launch = json.loads((run.private / 'learner-launch.json').read_text())
        self.assertEqual((sent['session_id'], sent['thread_id'], sent['turn_id']),
                         (launch['session_id'], launch['session_id'], launch['request_identity']['turn_id']))
        self.assertEqual(sent, transport.requests[1]['client_metadata'])
        self.assertEqual(transport.transports, ['websocket', 'websocket'])

    def test_exhausted_stream_retries_and_upgrade_required_fall_back_to_https_for_the_session(self):
        interrupted = Exchange('stream_interrupted')
        with patch('jaxatari_harness.backends.custom.backend.retry_delay', return_value=0):
            transport = Recording(*[interrupted] * 6, response(call('first', 'exec_command', cmd='printf ok')),
                                  response(DONE))
            _, result, transcript = self._run(compile_run(codex_config()), transport, 'exhausted')
            self.assertEqual(result['completion']['learner_stop_reason'], 'model_stopped')
            self.assertEqual(transport.transports, ['websocket'] * 6 + ['https'] * 2)
            retries = [(r['retry_kind'], r['stream_retries']) for r in transcript if r['kind'] == 'model_retry']
            self.assertEqual(retries, [('stream', n) for n in range(1, 6)] + [('fallback', 0)])
            transport = Recording(Exchange('http_rejected', http_status=426), response(DONE))
            self._run(compile_run(codex_config()), transport, 'upgrade')
            self.assertEqual(transport.transports, ['websocket', 'https'])
            # The minimal profile has no HTTPS transport: five retries, then the failure ends the run.
            transport = Recording(*[interrupted] * 6, response(DONE))
            self._failed(compile_run(config()), transport, 'minimal', 'stream_interrupted')
            self.assertEqual(transport.transports, [None] * 6)

    def test_unified_exec_sessions_stdin_and_errors(self):
        transport = Scripted(
            response(call('quick', 'exec_command', cmd='printf one')),
            response(call('slow', 'exec_command', cmd='sleep 0.6; echo later', yield_time_ms=250)),
            response(call('poll', 'write_stdin', session_id=0, yield_time_ms=5000)),
            response(call('tty', 'exec_command', cmd='read x; echo got $x', tty=True, yield_time_ms=500)),
            response(call('write', 'write_stdin', session_id=0, chars='abc\n', yield_time_ms=1000)),
            response(call('escalate', 'exec_command', cmd='ls', sandbox_permissions='require_escalated')),
            response(call('unknown', 'write_stdin', session_id=7)),
            response(call('background', 'exec_command', cmd='sleep 30', yield_time_ms=250)),
            response(DONE))
        original = transport.start
        sessions = []

        def scripted_start(body, **kwargs):
            # Requests 3 and 5 address the session ID reported in the latest output, as the model would.
            index = len(transport.requests)
            outputs = [item['output'] for item in json.loads(body)['input'] if item.get('type') == 'function_call_output']
            sessions.extend(int(text.split('Process running with session ID ')[1].split('\n')[0])
                            for text in outputs[len(sessions):] if 'Process running with session ID' in text)
            reply = transport.replies[index]
            if index in (2, 4):
                event = json.loads(reply.payload.decode())
                arguments = json.loads(event['response']['output'][0]['arguments'])
                arguments['session_id'] = sessions[-1] if sessions else 0
                event['response']['output'][0]['arguments'] = json.dumps(arguments)
                transport.replies = list(transport.replies)
                transport.replies[index] = response(*event['response']['output'])
            return original(body, **kwargs)

        transport.start = scripted_start
        run, result, transcript = self._run(compile_run(codex_config()), transport, 'unified')
        self.assertEqual(result['completion']['learner_stop_reason'], 'model_stopped')
        out = self.outputs(transcript)
        self.assertIn('Process exited with code 0', out['call_quick'])
        self.assertTrue(out['call_quick'].endswith('Output:\none'))
        self.assertIn('Process running with session ID', out['call_slow'])
        self.assertIn('Process exited with code 0', out['call_poll'])
        self.assertTrue(out['call_poll'].endswith('later\n'))
        self.assertIn('got abc', out['call_write'])
        self.assertEqual(out['call_escalate'], 'approval policy is Never; reject command — you cannot ask for '
                                               'escalated permissions if the approval policy is Never')
        self.assertEqual(out['call_unknown'], 'write_stdin failed: Unknown process id 7')
        self.assertIn('Process running with session ID', out['call_background'])
        # The background `sleep 30` ended with the run: no process still runs in the capsule.
        import subprocess
        listing = subprocess.run(['/bin/ps', '-axo', 'command='], capture_output=True, text=True).stdout
        self.assertFalse([line for line in listing.splitlines() if 'sleep 30' in line and str(run.capsule) in line])
        started = [row for row in transcript if row['kind'] == 'tool_started']
        self.assertEqual(len(started), 8)
        launch = json.loads((run.private / 'learner-launch.json').read_text())
        self.assertEqual(launch['learner_profile'], 'codex-0.160-direct')
        sent = transport.requests[0]['input']
        self.assertEqual(sent[0]['type'], 'additional_tools')
        self.assertEqual(sent[4]['content'][0]['text'], PROMPT)
        self.assertIn(f'<cwd>{run.capsule}</cwd>', sent[3]['content'][0]['text'])


if __name__ == '__main__':
    unittest.main()
