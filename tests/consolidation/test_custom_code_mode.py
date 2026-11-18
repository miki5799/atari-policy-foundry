"""The custom learner's `codex-0.160` profile: Codex 0.160's code mode, run by the pinned host.

Expected texts come from the Codex 0.160 sources named in `code_mode.py` and from loopback captures
of the pinned Codex executable (see `CodexCapture`)."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from jaxatari_harness.backends.custom import apply_patch, code_mode, code_mode_host, codex_context, context
from jaxatari_harness.backends.sandbox_tools import SEATBELT
from jaxatari_harness.configuration import compile_run
import test_custom_learner as learner
from test_custom_learner import Scripted, config, response

PINNED = apply_patch.codex_path().exists() and code_mode_host.host_path().exists()


def code_config():
    settings = config()
    settings['learner'].pop('profile')
    return settings


def exec_call(name, source):
    return {'type': 'custom_tool_call', 'id': 'ctc_' + name, 'call_id': 'call_' + name, 'name': 'exec',
            'status': 'completed', 'input': source}


def function_call(name, tool, namespace=None, **arguments):
    item = {'type': 'function_call', 'id': 'fc_' + name, 'name': tool, 'call_id': 'call_' + name,
            'status': 'completed', 'arguments': json.dumps(arguments)}
    if namespace:
        item['namespace'] = namespace
    return item


DONE = {'type': 'message', 'role': 'assistant', 'status': 'completed',
        'content': [{'type': 'output_text', 'text': 'done'}]}


class CodeModeSurface(unittest.TestCase):
    def test_contract_records_code_mode_and_earlier_contracts_stay_direct(self):
        contract = compile_run(code_config()).contract
        self.assertEqual((contract['learner_profile'], contract['learner_tools']),
                         ('codex-0.160', 'codex-0.160-code-mode-v1'))
        direct = code_config()
        direct['learner']['profile'] = 'codex-0.160-direct'
        direct = compile_run(direct).contract
        self.assertEqual((direct['learner_tools'], direct['model_route']), ('codex-0.160-direct-v2', 'siwc-responses-ws-v3'))
        earlier = {k: v for k, v in contract.items() if k != 'learner_tools'}
        self.assertEqual(context.learner_tools(earlier), 'codex-0.160-direct-v1')
        self.assertNotIn('learner_tools', compile_run(config()).contract)
        request = context.request(contract, [], 'session-fixture')
        self.assertEqual(request['input'][0]['tools'], code_mode.TOOLS)
        self.assertEqual([[t['name'] for t in ns['tools']] for ns in code_mode.TOOLS],
                         [['exec', 'wait', 'request_user_input_async'], ['sleep']])

    def test_exec_description_and_typescript_declarations(self):
        description = code_mode.EXEC['description']
        self.assertTrue(description.startswith('Run JavaScript code to orchestrate/compose tool calls\n'))
        self.assertIn('Defaults to 30000 ms.', description)
        self.assertIn('### `apply_patch`\nThe `apply_patch` tool can be used to edit files. This is a FREEFORM tool, '
                      'so do not wrap the patch in JSON.\n\nexec tool declaration:\n```ts\ndeclare const tools: '
                      '{ apply_patch(input: string): Promise<unknown>; };\n```', description)
        self.assertIn('## clock\nTools for reading and waiting on time.\n\n### `clock__curr_time`\n'
                      'Return the current time in UTC.\n\nexec tool declaration:\n```ts\ndeclare const tools: '
                      '{ clock__curr_time(args: {}): Promise<{\n  // Current UTC time formatted as YYYY-MM-DD HH:MM:SS '
                      'UTC.\n  current_time: string;\n}>; };\n```', description)
        # Our Codex runs set allow_login_shell=false: exec_command has no `login` parameter.
        self.assertNotIn('login?:', description)
        self.assertIn('  sandbox_permissions?: "use_default" | "require_escalated";\n', description)
        self.assertEqual([t['name'] for t in code_mode.host_tool_definitions()],
                         ['apply_patch', 'clock__curr_time', 'exec_command', 'view_image', 'write_stdin'])

    def test_exec_source_pragma(self):
        self.assertEqual(code_mode.parse_exec_source('text(1)'), ('text(1)', None, None))
        self.assertEqual(code_mode.parse_exec_source('  // @exec: {"yield_time_ms": 5, "max_output_tokens": 7}\nx'),
                         ('x', 5, 7))
        for source, message in [
                ('  \n', 'exec expects raw JavaScript source text (non-empty).'),
                ('// @exec: {"foo":1}\ntext(1)', 'exec pragma only supports `yield_time_ms` and `max_output_tokens`; '
                                                 'got `foo`'),
                ('// @exec: {}\n  ', 'exec pragma must be followed by JavaScript source on subsequent lines'),
                ('// @exec: [1]\nx', 'exec pragma must be a JSON object with supported fields'),
                ('// @exec: {"yield_time_ms": 9007199254740992}\nx',
                 'exec pragma field `yield_time_ms` must be a non-negative safe integer')]:
            with self.assertRaises(ValueError) as caught:
                code_mode.parse_exec_source(source)
            self.assertTrue(str(caught.exception).startswith(message), str(caught.exception))

    def test_result_formatting_and_truncation(self):
        result = {'Result': {'cell_id': '1', 'content_items': [], 'error_text': None,
                             'code_mode_host_duration_ns': 49_000_000}}
        self.assertEqual(code_mode.runtime_output(result, None, .049), 'Script completed\nWall time 0.0 seconds\nOutput:\n')
        failed = {'Result': {'cell_id': '5', 'content_items': [{'type': 'input_text', 'text': 'a'}],
                             'error_text': 'Error: boom', 'code_mode_host_duration_ns': 1}}
        self.assertEqual(code_mode.runtime_output(failed, None, .25), [
            {'type': 'input_text', 'text': 'Script failed\nWall time 0.3 seconds\nOutput:\n'},
            {'type': 'input_text', 'text': 'a'}, {'type': 'input_text', 'text': 'Script error:\nError: boom'}])
        running = {'Yielded': {'cell_id': '4', 'content_items': [{'type': 'input_text', 'text': 'start'}],
                               'code_mode_host_duration_ns': 1}}
        self.assertEqual(code_mode.runtime_output(running, None, .5)[0]['text'],
                         'Script running with cell ID 4\nWall time 0.5 seconds\nOutput:\n')
        # The capture of `text("a".repeat(150)); ...` with `max_output_tokens: 50`.
        items = [{'type': 'input_text', 'text': c * 150} for c in 'abc']
        self.assertEqual(code_mode.truncate_code_mode_result(items, 50)[0]['text'],
                         'Warning: truncated output (original token count: 113)\nTotal output lines: 3\n\n'
                         + 'a' * 100 + '…63 tokens truncated…' + 'c' * 100)
        # codex-rs code_mode/mod.rs `truncated_text_output_starts_with_warning`.
        self.assertEqual(code_mode.truncate_code_mode_result([{'type': 'input_text', 'text': '0123456789' * 4}], 5),
                         [{'type': 'input_text', 'text': 'Warning: truncated output (original token count: 10)\n'
                                                         'Total output lines: 1\n\n0123456789…5 tokens truncated…0123456789'}])


class NestedResults(unittest.TestCase):
    def test_unified_exec_result_object_and_omission_marker(self):
        from jaxatari_harness.backends.custom import unified_exec
        buffer = unified_exec._Buffer()
        buffer.extend(b'h' * (unified_exec.BUFFER_BYTES // 2) + b'x' * 10 + b't' * (unified_exec.BUFFER_BYTES // 2))
        raw, omitted, total = buffer.take()
        self.assertEqual((omitted, total), (10, unified_exec.BUFFER_BYTES + 10))
        self.assertIn(b'h\n... 10 bytes omitted ...\nt', raw)
        result = unified_exec.code_mode_result(b'hi\n', 0, 3, 0.5, None, exit_code=0)
        self.assertEqual(list(result), ['chunk_id', 'wall_time_seconds', 'exit_code', 'original_token_count', 'output'])
        self.assertEqual(result['output'], 'hi\n')
        running = unified_exec.code_mode_result(b'x' * 40, 0, 40, 1.0, 2, session_id=42)
        self.assertEqual(running['session_id'], 42)
        self.assertTrue(running['output'].startswith('Warning: truncated output (original token count: 10)\n'
                                                     'Total output lines: 1\n\n'))

    def test_serde_argument_errors(self):
        from jaxatari_harness.backends.custom import arguments
        from jaxatari_harness.backends.custom.unified_exec import ToolError
        cases = [('{}', arguments.EXEC_COMMAND_FIELDS, 'missing field `cmd` at line 1 column 2'),
                 ('{"cmd":5}', arguments.EXEC_COMMAND_FIELDS, 'invalid type: integer `5`, expected a string at line 1 '
                                                              'column 8'),
                 ('{"session_id":"x"}', arguments.WRITE_STDIN_FIELDS, 'invalid type: string "x", expected i32 at line 1 '
                                                                      'column 17'),
                 ('{"yield_time_ms": 5}', arguments.WAIT_FIELDS, 'missing field `cell_id` at line 1 column 20')]
        for text, fields, message in cases:
            with self.assertRaises(ToolError) as caught:
                arguments.parse(text, fields)
            self.assertEqual(str(caught.exception), 'failed to parse function arguments: ' + message)
        self.assertEqual(arguments.parse('{"cmd":"ls","bogus":1}', arguments.EXEC_COMMAND_FIELDS)['cmd'], 'ls')
        # Denied unknown fields are reported where their name ends, also when the value holds a colon.
        for text, column in (('{"duration_ms":1,"note":"a:b"}', 23), ('{"note" : {"x": "1:2"}}', 7)):
            with self.assertRaises(ToolError) as caught:
                arguments.parse(text, arguments.SLEEP_FIELDS, deny_unknown=True)
            self.assertEqual(str(caught.exception), 'failed to parse function arguments: unknown field `note`, '
                                                    f'expected `duration_ms` at line 1 column {column}')


class Framing(unittest.TestCase):
    def test_length_prefixed_json_frames(self):
        frame = code_mode_host.encode({'type': 'operation/cancel', 'id': 3})
        self.assertEqual(frame[:4], len(frame[4:]).to_bytes(4, 'little'))
        reader = code_mode_host.FrameReader()
        self.assertEqual(reader.feed(frame[:6]), [])
        self.assertEqual(reader.feed(frame[6:] + frame), [{'type': 'operation/cancel', 'id': 3}] * 2)
        with self.assertRaises(ValueError):
            code_mode_host.FrameReader().feed((code_mode_host.MAX_FRAME_BYTES + 1).to_bytes(4, 'little'))


@unittest.skipUnless(sys.platform == 'darwin' and PINNED, 'requires the pinned Codex 0.160 host on macOS')
class PinnedHost(unittest.TestCase):
    def test_sandboxed_host_round_trip_with_concurrent_nested_calls_and_notifications(self):
        identity = code_mode_host.host_identity()
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        profile = root / 'host.sb'
        profile.write_text(code_mode_host.host_profile(identity['path']))
        calls = []

        class Later:
            def __init__(self, invocation):
                self.invocation, self.polls = invocation, 0

            def poll(self):
                self.polls += 1
                if self.polls < 3:
                    return None
                if not isinstance(self.invocation['input'], dict):
                    return 'error', 'tool `t` expects a JSON object for arguments'
                if self.invocation['input'].get('fail'):
                    return 'error', 'nested failure text'
                return 'ok', {'echo': self.invocation['input']}

        def dispatch(invocation):
            calls.append(invocation)
            return Later(invocation)

        host = code_mode_host.HostSession(identity['path'], profile, dispatch)
        self.addCleanup(host.close)
        tools = [{'name': 't', 'tool_name': {'name': 't', 'namespace': None}, 'description': 'd', 'kind': 'function',
                  'input_schema': None, 'output_schema': None}]
        source = ('const r = await Promise.allSettled([tools.t({a: 1}), tools.t({fail: true})]);\n'
                  'notify("note"); text(r[0].value); text(String(r[1].reason));\n'
                  'try { await tools.t("x") } catch (e) { text(e) }')

        def finish(pending):
            while pending.poll() is None:
                host.pump()
            return pending.poll()

        status, value = finish(host.execute('call_1', tools, source, 30_000, None))
        self.assertEqual(status, 'ok')
        body = value['Result']
        self.assertEqual(body['cell_id'], '1')
        self.assertEqual([item['text'] for item in body['content_items']],
                         ['{"echo":{"a":1}}', 'nested failure text', 'tool `t` expects a JSON object for arguments'])
        self.assertEqual([c['runtime_tool_call_id'] for c in calls[:2]], ['tool-1', 'tool-2'])
        self.assertEqual(host.take_notifications(), [('call_1', 'note')])
        # A cell that yields keeps running; wait returns its completion; unknown cells fail.
        status, value = finish(host.execute('call_2', [], 'text("a"); yield_control(); '
                                            'await new Promise(r => setTimeout(r, 300)); text("b")', 30_000, None))
        self.assertEqual(list(value), ['Yielded'])
        status, value = finish(host.wait('2', 5_000))
        self.assertEqual(value['Result']['content_items'], [{'type': 'input_text', 'text': 'b'}])
        status, value = finish(host.wait('99', 10_000))
        self.assertEqual(value['Result']['error_text'], 'exec cell 99 not found')
        # The script cannot reach the file system or network of its own: only nested tools exist.
        status, value = finish(host.execute('call_3', [], 'text(typeof require); text(typeof fetch)', 30_000, None))
        self.assertEqual([i['text'] for i in value['Result']['content_items']], ['undefined', 'undefined'])

    def test_host_profile_denies_files_and_processes(self):
        identity = code_mode_host.host_identity()
        text = code_mode_host.host_profile(identity['path'])
        self.assertIn('(deny default)', text)
        self.assertNotIn('process-fork', text)
        self.assertNotIn('file-write', text)


class _Provider(BaseHTTPRequestHandler):
    """A loopback Responses endpoint for the pinned Codex executable: records each request and
    answers from a script of output items, then ends the turn."""

    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['content-length'])))
        server = self.server
        server.requests.append(body)
        items = [] if body.get('generate') is False else (
            server.script.pop(0) if server.script else [DONE | {'id': 'msg_done'}])
        events = [{'type': 'response.created', 'response': {'id': 'resp'}}]
        events += [{'type': 'response.output_item.done', 'item': item} for item in items]
        events.append({'type': 'response.completed', 'response': {'id': 'resp', 'output': items, 'usage': {
            'input_tokens': 1, 'input_tokens_details': {'cached_tokens': 0}, 'output_tokens': 1,
            'output_tokens_details': {'reasoning_tokens': 0}, 'total_tokens': 2}}})
        self.send_response(200)
        self.send_header('content-type', 'text/event-stream')
        self.end_headers()
        self.wfile.write(''.join(f'event: {e["type"]}\ndata: {json.dumps(e)}\n\n' for e in events).encode())


@unittest.skipUnless(sys.platform == 'darwin' and PINNED, 'requires the pinned Codex 0.160 executable on macOS')
class CodexCapture(unittest.TestCase):
    """Runs the pinned Codex 0.160 against a loopback provider with our Codex backend's flags (the
    network outside localhost is denied by Seatbelt; no account is used) and compares what it
    shows the model with the custom learner's code-mode surface."""

    def test_tools_and_nested_tool_metadata_equal_pinned_codex(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        home, capsule = root / 'home', root / 'capsule'
        home.mkdir()
        capsule.mkdir()
        server = ThreadingHTTPServer(('127.0.0.1', 0), _Provider)
        server.requests, server.script = [], [[exec_call('meta', 'text(ALL_TOOLS)')]]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        outer = root / 'outer.sb'
        outer.write_text('(version 1)\n(allow default)\n(deny network-outbound)\n'
                         '(allow network-outbound (remote ip "localhost:*"))\n(allow network-outbound (remote unix-socket))\n')
        catalog = root / 'catalog.json'
        shutil.copyfile(codex_context.CATALOG, catalog)
        port = server.server_address[1]
        flags = ['-c', 'approval_policy="never"', '-c', 'web_search="disabled"', '-c', 'project_doc_max_bytes=0',
                 '-c', 'sandbox_mode="danger-full-access"', '-c', 'allow_login_shell=false',
                 '-c', 'shell_environment_policy.experimental_use_profile=false',
                 *[a for f in ('plugins', 'remote_plugin', 'apps', 'hooks', 'multi_agent', 'image_generation',
                               'computer_use', 'browser_use', 'goals') for a in ('--disable', f)],
                 '--enable', 'skip_host_skill_discovery', '-c', 'skills.include_instructions=false',
                 '-c', 'tools.experimental_request_user_input.enabled=false',
                 '-c', f'model_catalog_json="{catalog}"', '-c', 'model="gpt-6.1-sol"',
                 '-c', 'model_reasoning_effort="xhigh"', '-c', 'model_provider="loopback"',
                 '-c', f'model_providers.loopback={{name="loopback",base_url="http://127.0.0.1:{port}/v1",'
                       'wire_api="responses",requires_openai_auth=false,supports_websockets=false,'
                       'stream_max_retries=0,request_max_retries=0}']
        result = subprocess.run(
            [SEATBELT, '-f', str(outer), str(apply_patch.codex_path()), 'exec', '--ignore-user-config', '--ignore-rules',
             '--skip-git-repo-check', '-C', str(capsule), *flags, '--json', '-'],
            input=b'Go', capture_output=True, timeout=120,
            env={'HOME': str(home), 'CODEX_HOME': str(home), 'PATH': '/usr/bin:/bin'})
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
        first, last = server.requests[0], server.requests[-1]
        listed = next(item for item in first['input'] if item['type'] == 'additional_tools')
        self.assertEqual(listed['tools'], code_mode.TOOLS)
        output = next(item for item in last['input'] if item.get('type') == 'custom_tool_call_output')['output']
        metadata = json.loads(output[1]['text'])
        self.assertEqual(metadata, [{'name': t['name'], 'description': t['description']}
                                    for t in code_mode.host_tool_definitions()])


@unittest.skipUnless(sys.platform == 'darwin' and PINNED, 'requires the pinned Codex 0.160 executables on macOS')
class CodeModeLifecycle(unittest.TestCase):
    setUp, _run = learner.CustomLifecycle.setUp, learner.CustomLifecycle._run

    def test_exec_cells_nested_tools_wait_and_companion_tools(self):
        patch = '*** Begin Patch\\n*** Add File: notes.txt\\n+one\\n+two\\n*** End Patch'
        bad = '*** Begin Patch\\n*** Update File: notes.txt\\n@@\\n-zzz\\n+q\\n*** Update File: gone.txt\\n@@\\n-y\\n+q\\n*** End Patch'
        transport = Scripted(
            response(exec_call('first', 'text(await tools.exec_command({cmd: "printf hi; pwd"}));\n'
                                        f'text(await tools.apply_patch("{patch}"));\n'
                                        'text(await tools.exec_command({cmd: "cat notes.txt", max_output_tokens: 1}));\n'
                                        'try { await tools.exec_command({cmd: "ls", login: true}) } catch (e) { text(e) }\n'
                                        'try { await tools.write_stdin({session_id: 7}) } catch (e) { text(e) }\n'
                                        'notify("hello");')),
            response(exec_call('patch', f'await tools.apply_patch("{bad}");')),
            response(exec_call('slow', '// @exec: {"yield_time_ms": 300}\ntext("start");\n'
                                       'const r = await tools.exec_command({cmd: "sleep 1; echo later"});\n'
                                       'text(r.output);')),
            response(function_call('wait', 'wait', cell_id='3', yield_time_ms=10_000)),
            response(exec_call('pragma', '// @exec: {"foo": 1}\ntext(1)')),
            response(function_call('sleep', 'sleep', 'clock', duration_ms=10)),
            response(function_call('ask', 'request_user_input_async', questions=[{'title': 'Q?', 'options': ['a']}])),
            response(function_call('badwait', 'wait', yield_time_ms=5)),
            response(DONE))
        run, result, transcript = self._run(compile_run(code_config()), transport, 'code')
        self.assertEqual(result['completion']['learner_stop_reason'], 'model_stopped')
        history = transport.requests[-1]['input']
        out = {}
        for item in history:
            if item.get('type') in ('custom_tool_call_output', 'function_call_output'):
                out.setdefault(item['call_id'], []).append(item)
        first, note = out['call_first']
        self.assertEqual(note, {'type': 'custom_tool_call_output', 'call_id': 'call_first', 'name': 'exec',
                                'output': 'hello'})
        texts = [part['text'] for part in first['output']]
        self.assertRegex(texts[0], r'^Script completed\nWall time \d+\.\d seconds\nOutput:\n$')
        shell = json.loads(texts[1])
        self.assertEqual((shell['exit_code'], shell['output'], shell['original_token_count']),
                         (0, f'hi{run.capsule}\n', (len(f'hi{run.capsule}\n'.encode()) + 3) // 4))
        self.assertRegex(shell['chunk_id'], '^[0-9a-f]{6}$')
        self.assertEqual(texts[2], '{}')
        self.assertTrue(json.loads(texts[3])['output'].startswith('Warning: truncated output (original token count: 2)'))
        self.assertEqual(texts[4], 'login shell is disabled by config; omit `login` or set it to false.')
        self.assertEqual(texts[5], 'write_stdin failed: Unknown process id 7')
        self.assertEqual((run.capsule / 'notes.txt').read_text(), 'one\ntwo\n')
        # Codex verifies every hunk before applying any and reports the first failing one.
        self.assertEqual(out['call_patch'][0]['output'][1]['text'],
                         'Script error:\napply_patch verification failed: Failed to find expected lines in '
                         f'{run.capsule}/notes.txt:\nzzz')
        slow = out['call_slow'][0]['output']
        self.assertTrue(slow[0]['text'].startswith('Script running with cell ID 3\n'))
        self.assertEqual(slow[1]['text'], 'start')
        waited = out['call_wait'][0]['output']
        self.assertTrue(waited[0]['text'].startswith('Script completed\n'))
        self.assertEqual(waited[1]['text'], 'later\n')
        self.assertEqual(out['call_wait'][0]['type'], 'function_call_output')
        self.assertEqual(out['call_pragma'][0]['output'],
                         'exec pragma only supports `yield_time_ms` and `max_output_tokens`; got `foo`')
        self.assertRegex(out['call_sleep'][0]['output'], r'^Wall time: 0\.0\d{3} seconds\nSleep completed\.$')
        self.assertEqual(out['call_ask'][0]['output'], '{"accepted":true}')
        self.assertEqual(out['call_badwait'][0]['output'],
                         'failed to parse function arguments: missing field `cell_id` at line 1 column 20')
        nested = [row for row in transcript if row['kind'] == 'nested_tool_result']
        self.assertEqual(nested[0]['tool'], {'name': 'exec_command', 'namespace': None})
        launch = json.loads((run.private / 'learner-launch.json').read_text())
        self.assertEqual(launch['learner_tools'], 'codex-0.160-code-mode-v1')
        preflight = json.loads((run.private / 'learner-python-preflight.json').read_text())
        self.assertEqual(preflight['code_mode_host']['sha256'], code_mode_host.HOST_SHA256)


if __name__ == '__main__':
    unittest.main()
