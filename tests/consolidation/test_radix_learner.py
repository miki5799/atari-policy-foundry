"""Synthetic provider and simulator through the registered radix harness path."""
import base64
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from dataclasses import replace
from pathlib import Path
import shlex
import sqlite3
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from jaxatari_harness import assessments, completion, preparation, storage
from jaxatari_harness.autonomous import AutonomousRun
from jaxatari_harness.backends.radix import context, siwc, unified_exec
from jaxatari_harness.backends.radix_backend import RadixBackend
from jaxatari_harness.backends.radix.transport import Exchange, HTTPSResponsesAPI
from jaxatari_harness.backends.factory import build_backend
from jaxatari_harness.configuration import compile_run
from jaxatari_harness.execution import execute
from jaxatari_harness.launcher import execute_directory
from test_experiment_contract import Evaluator, Policy, Runtime, SOURCE


CONTINUATION = {'type': 'reasoning', 'id': 'rs_fixture', 'summary': [],
                'encrypted_content': 'opaque-fixture'}


def config(**overrides):
    return {'task': {'game': 'seaquest'}, 'objective': {'metric': 'horizon_return', 'frames': 8},
            'learner': {'backend': 'radix', 'model': 'gpt-6.1-sol', 'reasoning': 'xhigh',
                        'profile': 'codex-0.160-direct'},
            'starts': {'train': 1, 'validation_panels': 1, 'validation_size': 1},
            'tests': {'frames': 8}, 'budget': {'frames': 500, 'seconds': 10}, **overrides}


def call(name, command):
    return {'type': 'function_call', 'id': 'fc_' + name, 'name': 'exec_command', 'call_id': 'call_' + name,
            'namespace': unified_exec.NAMESPACE, 'status': 'completed',
            'arguments': json.dumps({'cmd': command, 'login': False})}


def response(*items, **fields):
    payload = {'id': 'resp_fixture', 'status': 'completed', 'model': 'gpt-6.1-sol',
        'output': list(items), 'usage': {'input_tokens': 100, 'output_tokens': 25, 'total_tokens': 125},
        **fields}
    return Exchange('terminal_response', event('response.' + payload['status'], response=payload))


def event(kind, **fields):
    """One received event message as recorded: JSON terminated by a newline."""
    return context.wire({'type': kind, **fields}) + b'\n'


def python(source):
    return shlex.join(['python3', '-c', source])


def records(path):
    return [json.loads(line) for line in path.read_text().splitlines()]




class Pending:
    def __init__(self, value, ready=lambda: True):
        self.value, self.ready, self.closed = value, ready, False

    def poll(self):
        return self.value if self.ready() else None

    def close(self):
        self.closed = True


class Scripted:
    def __init__(self, *replies):
        self.replies, self.requests, self.sessions = replies, [], []

    def prepare(self):
        pass

    def start(self, body, *, session, **_):
        index = len(self.requests)
        self.sessions.append(session)
        self.requests.append(json.loads(body))
        reply = self.replies[index]
        pending = reply if isinstance(reply, Pending) else Pending(reply)
        pending.value = replace(pending.value, sent=body)
        return pending

    def close(self):
        self.closed = True


@unittest.skipUnless(sys.platform == 'darwin', 'radix sandbox requires macOS')
class RadixLifecycle(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.protected = self.root / 'protected'
        self.protected.write_text('protected fixture')
        self.identity = {'synthetic': True, 'simulator': compile_run(config()).contract['simulator'],
                         'files': {'/fixture/upstream/runtime.py': 'c' * 64}, 'packages': {},
                         'python_sha256': hashlib.sha256(Path(sys.executable).read_bytes()).hexdigest()}

    def _run(self, recipe, transport, label, *, policy_factory=Policy):
        backend = RadixBackend(sys.executable, [self.protected], transport=transport)
        run = self.last_run = AutonomousRun(self.root / label, backend, runtime=Runtime(),
                                            policy_factory=policy_factory, identity_provider=lambda: self.identity)
        result = execute(recipe, run)
        return run, result, records(run.private / 'radix-transcript.jsonl')

    def test_registered_run_async_progress_finish_and_independent_evaluation(self):
        recipe = compile_run(config())
        registry = self.root / '.local/jaxatari/run-registry.json'
        storage.atomic_json(registry, {'next_seed': 100_000_000, 'runs': {}})
        storage.atomic_json(self.root / '.runs/index.json', {'schema': 'foundry-run-index-v1', 'records': []})
        source = {'path': str(self.root), 'manifest_sha256': 'b' * 64}
        real_codex = storage.install_root() / '.local/codex'
        (self.root / '.local').mkdir(parents=True, exist_ok=True)
        (self.root / '.local/codex').symlink_to(real_codex)
        install = self.enterContext
        install(patch.object(storage, 'install_root', return_value=self.root))
        for module in (preparation, assessments):
            install(patch.object(module, 'qualified_source', return_value=(self.root, 'a' * 40)))
            install(patch.object(module, '_package_identity', return_value=source))
        install(patch('jaxatari_harness.identity.snapshot', return_value=self.identity))
        auth_root = self.root.parent / (self.root.name + '-auth')
        auth_root.mkdir(mode=0o700)
        self.addCleanup(auth_root.rmdir)
        install(patch.dict('os.environ', {siwc.HOME_ENV: str(auth_root), 'OPENAI_API_KEY': 'synthetic-ignored'}))
        install(patch('jaxatari_harness.backends.radix.transport._account_runtime', return_value={'synthetic': True}))
        with self.assertRaisesRegex(ValueError, 'Sign in with ChatGPT'):
            preparation.reserve(recipe, 'toy-radix', python=sys.executable)
        self.assertEqual(json.loads(registry.read_text()), {'next_seed': 100_000_000, 'runs': {}})
        account = auth_root / 'connection.json'
        self.addCleanup(account.unlink, missing_ok=True)
        siwc._save(auth_root, account.name, {'schema': 1, 'registration': 'c' * 32, 'client_id': 'oaiapp_fixture',
            'subject': 'synthetic-subject', 'access_token': 'synthetic-do-not-export', 'refresh_token': 'synthetic-refresh',
            'expires_at': int(time.time()) + 3600, 'refresh_at': int(time.time()), 'scopes': [siwc.GRANT]})
        with patch.dict('os.environ', {'OPENAI_API_KEY': 'synthetic-ignored'}):
            directory = preparation.reserve(recipe, 'toy-radix', python=sys.executable)
            record = json.loads((directory / 'reservation.json').read_text())
            self.assertNotIn('synthetic-do-not-export', json.dumps(record))
            self.assertNotIn('synthetic-subject', json.dumps(record))
            self.assertEqual(record['radix_runtime']['registration'], 'c' * 32)
            self.assertNotIn('learner_executable', record)
            self.assertIsInstance(build_backend(recipe, record, [self.protected]), RadixBackend)
            with patch('jaxatari_harness.backends.radix.transport.runtime_identity', return_value={'changed': True}):
                with self.assertRaisesRegex(ValueError, 'reserved radix runtime changed'):
                    preparation.load_reserved(directory)
            prepare = python(
                "from pathlib import Path\nimport lab, json, os\n"
                "assert 'FOUNDRY_SIWC_HOME' not in os.environ and 'OPENAI_API_KEY' not in os.environ\n"
                "path = Path('policy'); path.mkdir()\n"
                f"(path / 'policy.py').write_text({SOURCE!r})\n"
                "(path / 'actions.py').write_text('action = 1\\n')\n"
                "job = lab.test(train=[0])\n"
                "assert job['status'] != 'completed'\n"
                "Path('job').write_text(job['job'])\n"
                "print(json.dumps({'job': job['job'], 'status': job['status']}))")
            private, capsule = directory / 'private', directory / 'capsule'
            # The second response cannot proceed until the owner drains and
            # persists the asynchronous broker job during this model wait.
            original_stage = completion.stage_policy
            stage_called = []

            def stage(source_capsule, destination, **kwargs):
                self.assertFalse((source_capsule / 'late').exists())
                self.assertEqual((source_capsule / 'policy/actions.py').read_text(), 'action = 1\n')
                stage_called.append(True)
                return original_stage(source_capsule, destination, **kwargs)

            retrieve = python("from pathlib import Path; import lab, json; print(json.dumps(lab.job_result(Path('job').read_text())))")
            late_command = "import time; from pathlib import Path; time.sleep(.8); Path('late').write_text('late')"
            finish = python(
                "import subprocess, sys, time, lab; from pathlib import Path\n"
                f"subprocess.Popen([sys.executable, '-S', '-c', {late_command!r}], start_new_session=True, "
                "stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\n"
                "time.sleep(.2); lab.finish(); Path('policy/actions.py').write_text('action = 2\\n')")

            def async_job_settled():
                path = private / 'public-history.sqlite'
                with sqlite3.connect(path.as_uri() + '?mode=ro', uri=True) as db:
                    return db.execute('SELECT count(*) FROM evaluations').fetchone()[0] == 1

            exchange = Scripted(response(CONTINUATION, call('prepare', prepare)),
                Pending(response(call('retrieve', retrieve)), async_job_settled),
                response(call('finish', finish)))
            backend = RadixBackend(sys.executable, [self.protected], transport=exchange)
            with patch.object(completion, 'stage_policy', side_effect=stage):
                result = execute_directory(directory, backend=backend, runtime=Runtime(), policy_factory=Policy,
                                           identity_provider=lambda: self.identity)
            time.sleep(.65)
            self.assertFalse((capsule / 'late').exists())
        self.assertEqual(stage_called, [True])
        self.assertEqual(result['learner_status'], 'submitted')
        self.assertEqual(result['completion']['learner_stop_reason'], 'accepted_submission')
        transcript = records(private / 'radix-transcript.jsonl')
        tools = [record for record in transcript if record['kind'] == 'tool_result']
        later = exchange.requests[1]['input'][5:]
        self.assertEqual(exchange.requests[1]['input'][:5], exchange.requests[0]['input'][:5])
        self.assertEqual(later[0], CONTINUATION)
        self.assertEqual(later[1], call('prepare', prepare))
        self.assertEqual(later[2], {'type': 'function_call_output', 'call_id': 'call_prepare',
                                    'output': tools[0]['model_history_output']})
        settled = json.loads(tools[1]['model_history_output'].split('Output:\n', 1)[1])
        self.assertEqual(settled['status'], 'completed')
        self.assertEqual(settled['policy_sha256'], result['policy_sha256'])
        self.assertIsNone(tools[2]['model_history_output'])
        exchanges = [r for r in transcript if r['kind'] == 'model_exchange']
        self.assertEqual([json.loads(base64.b64decode(r['sent_b64'])) for r in exchanges], exchange.requests)
        self.assertEqual(transcript[0]['request_sha256'],
                         hashlib.sha256(context.wire(exchange.requests[0])).hexdigest())
        receipts = records(private / 'telemetry-v2/events.jsonl')
        self.assertTrue(any(row['type'] == 'policy_submitted' for row in receipts))
        self.assertTrue(any(row['correlation'].get('tool_call_id') == 'call_prepare' and
                            row['type'] == 'mailbox_request_received' for row in receipts))
        assessment = assessments.reserve({'metric': 'horizon_return', 'frames': 8, 'starts': {'fresh': 1}},
                                         directory, 'toy-radix-assessment', python=sys.executable)
        evaluator = Evaluator()
        assessments.execute(assessment, evaluator=evaluator, identity_provider=lambda: self.identity)
        self.assertEqual(evaluator.digest, result['policy_sha256'])

    def test_codex_retries_send_the_same_request_and_execute_no_partial_action(self):
        tool = call('forbidden', 'touch unexpectedly_executed')
        done = {'type': 'message', 'role': 'assistant', 'status': 'completed',
                'content': [{'type': 'output_text', 'text': 'done'}]}
        failures = [
            Exchange('stream_interrupted', event('response.output_item.done', item=tool)),
            response(tool, status='incomplete', incomplete_details={'reason': 'max_output_tokens'}),
            Exchange('terminal_response', event('response.failed', response={
                'status': 'failed', 'error': {'code': 'server_error', 'message': 'retry'}})),
            Exchange('stream_idle_timeout'),
            Exchange('transport_unavailable'),
        ]
        transport = Scripted(*failures, response(done))
        with patch('jaxatari_harness.backends.radix.backend.retry_delay', return_value=0.01), \
                patch('jaxatari_harness.backends.radix.backend.connection_delay', return_value=0.01):
            run, result, transcript = self._run(compile_run(config()), transport, 'retries')
        self.assertEqual(result['completion']['learner_stop_reason'], 'model_stopped')
        self.assertEqual(len(transport.requests), 6)
        self.assertEqual(len({json.dumps(r, sort_keys=True) for r in transport.requests}), 1)
        self.assertFalse((run.capsule / 'unexpectedly_executed').exists())
        exchanges = [row for row in transcript if row['kind'] == 'model_exchange']
        self.assertEqual([(row['attempt'], row['try_number']) for row in exchanges], [(1, n) for n in range(1, 7)])
        retries = [row for row in transcript if row['kind'] == 'model_retry']
        self.assertEqual([row['retry_kind'] for row in retries], ['stream'] * 4 + ['connection'])
        self.assertEqual(retries[-1]['stream_retries'], 4)

    def test_https_provider_key_reaches_only_the_provider(self):
        provider = {'base_url': 'https://gateway.example.invalid/openai', 'env_key': 'TEST_RADIX_PROVIDER_KEY'}
        recipe = compile_run(config(learner={'backend': 'radix', 'model': 'gateway/example-model', 'reasoning': 'medium',
                                             'profile': 'codex-0.160-direct', 'provider': provider}))
        storage.atomic_json(self.root / '.local/jaxatari/run-registry.json', {'next_seed': 100_000_000, 'runs': {}})
        storage.atomic_json(self.root / '.runs/index.json', {'schema': 'foundry-run-index-v1', 'records': []})
        (self.root / '.local/codex').symlink_to(storage.install_root() / '.local/codex')
        install = self.enterContext
        install(patch.object(storage, 'install_root', return_value=self.root))
        install(patch.object(preparation, 'qualified_source', return_value=(self.root, 'a' * 40)))
        install(patch.object(preparation, '_package_identity',
                             return_value={'path': str(self.root), 'manifest_sha256': 'b' * 64}))
        install(patch('jaxatari_harness.identity.snapshot', return_value=self.identity))
        secret = 'synthetic-bearer-secret-987654'
        finish = python(
            "from pathlib import Path; import lab, os\n"
            "assert 'TEST_RADIX_PROVIDER_KEY' not in os.environ and 'OPENAI_API_KEY' not in os.environ\n"
            "Path('policy').mkdir()\n"
            f"Path('policy/policy.py').write_text({SOURCE!r})\n"
            "Path('policy/actions.py').write_text('action = 1\\n')\n"
            "lab.finish()\n")
        seen = []

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                self.rfile.read(int(self.headers.get('Content-Length', '0')))
                seen.append(self.headers.get('Authorization'))
                item = {'type': 'function_call', 'id': 'fc_1', 'call_id': 'call-1', 'name': 'exec_command',
                        'status': 'completed', 'arguments': json.dumps({'cmd': finish, 'login': False})}
                chunk = b'data: ' + context.wire({'type': 'response.completed', 'response': {
                    'id': 'resp_1', 'status': 'completed', 'model': 'gateway/example-model', 'output': [item],
                    'usage': {'input_tokens': 50, 'output_tokens': 10, 'total_tokens': 60}}}) + b'\n\n'
                self.send_response(200)
                self.send_header('Content-Type', 'text/event-stream')
                self.send_header('Content-Length', str(len(chunk)))
                self.end_headers()
                self.wfile.write(chunk)

        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        with patch.dict('os.environ', {'TEST_RADIX_PROVIDER_KEY': secret, 'OPENAI_API_KEY': 'ignored'}):
            directory = preparation.reserve(recipe, 'toy-https-radix', python=sys.executable)
            transport = HTTPSResponsesAPI(base_url=provider['base_url'], env_key=provider['env_key'],
                                          interpreter=sys.executable,
                                          endpoint=('127.0.0.1', server.server_address[1], False, '/openai/responses'))
            backend = RadixBackend(sys.executable, [self.protected], provider=recipe.contract['model_provider'],
                                   transport=transport)
            result = execute_directory(directory, backend=backend, runtime=Runtime(), policy_factory=Policy,
                                       identity_provider=lambda: self.identity)
        self.assertEqual(result['completion']['learner_stop_reason'], 'accepted_submission')
        self.assertEqual(seen, ['Bearer ' + secret])
        for path in directory.rglob('*'):
            if path.is_file():
                self.assertNotIn(secret.encode(), path.read_bytes(), path)

    def _compacting(self, label, *replies, **learner):
        """One run whose first response already reaches the compaction threshold."""
        recipe = compile_run(config(learner={**config()['learner'], **learner}))
        transport = Scripted(*replies)
        with patch('jaxatari_harness.backends.radix.codex_context.compaction_limit', return_value=100):
            self._run(recipe, transport, label)
        return transport, [row for row in records(self.last_run.private / 'radix-transcript.jsonl')
                           if row['kind'] in ('compaction', 'compaction_failed')]

    def test_compaction_keeps_the_opening_and_replaces_the_rest(self):
        # A compaction that loses the task or the summary goes unnoticed long into a run.
        def said(text):
            return {'type': 'message', 'role': 'assistant', 'status': 'completed',
                    'content': [{'type': 'output_text', 'text': text}]}

        small = {'usage': {'input_tokens': 1, 'output_tokens': 1, 'total_tokens': 2}}
        first = response(CONTINUATION, call('a', 'true'))
        transport, rows = self._compacting('summary', first, response(said('state A')), response(said('done'), **small),
                                           compaction='codex-summary')
        opening, summarizing, after = (request['input'] for request in transport.requests)
        self.assertEqual(summarizing[0]['tools'], [])
        self.assertEqual(summarizing[1:len(opening)], opening[1:])
        self.assertEqual(after[:-1], opening)
        self.assertIn('state A', after[-1]['content'][0]['text'])
        self.assertEqual([row['method'] for row in rows], ['codex-summary'])

        # The opencode checkpoint also holds the newest items; a later one updates it and drops it.
        transport, rows = self._compacting('opencode', first, response(said('## Objective\n- A')),
                                           response(CONTINUATION, call('b', 'echo tail')),
                                           response(said('no template')), response(said('## Objective\n- B')),
                                           response(said('done'), **small), compaction='opencode')
        opening, after = transport.requests[0]['input'], transport.requests[5]['input']
        self.assertEqual(after[:-1], opening)
        checkpoint = after[-1]['content'][0]['text']
        self.assertTrue('- B' in checkpoint and 'echo tail' in checkpoint and '- A' not in checkpoint)
        self.assertIn('Update the existing checkpoint', transport.requests[3]['input'][-1]['content'][0]['text'])
        self.assertIn('did not fill in', transport.requests[4]['input'][-1]['content'][0]['text'])
        self.assertEqual([row['method'] for row in rows], ['opencode', 'opencode'])

        # An empty summary is asked for once more and never replaces the history.
        _, rows = self._compacting('empty', first, response(said(' ')), response(said('')), compaction='codex-summary')
        self.assertEqual([(row['kind'], row['failure']) for row in rows], [('compaction_failed', 'compaction_failed')])

        # Server side: from the compaction item on, with the call whose output is still to come,
        # and recorded also when the same response ends the run.
        opaque = {'type': 'compaction', 'encrypted_content': 'opaque'}
        transport, rows = self._compacting('server', response(CONTINUATION, call('a', 'true'), opaque),
                                           response(opaque, said('done')))
        opening, after = (request['input'] for request in transport.requests)
        self.assertEqual(after[:len(opening)], opening)
        self.assertEqual([item['type'] for item in after[len(opening):]],
                         ['function_call', 'compaction', 'function_call_output'])
        self.assertEqual(transport.requests[0]['context_management'], [{'type': 'compaction', 'compact_threshold': 100}])
        self.assertEqual([row['method'] for row in rows], ['server', 'server'])

        # Claude pauses after its summary: the run goes on from the opening and that summary; a
        # missing summary is followed by an `opencode` one, asked with the tools disabled.
        claude = {'profile': 'codex-0.160-direct', 'provider': {
            'base_url': 'https://api.anthropic.com/v1', 'env_key': 'ANTHROPIC_API_KEY', 'api': 'claude-messages'}}
        plain = {**call('a', 'true'), 'namespace': None}
        paused = response({'type': 'compaction', 'claude': {'type': 'compaction', 'content': 'state S'}})
        transport, rows = self._compacting('claude', response(plain), paused, response(said('done')), **claude)
        opening, after = transport.requests[0]['input'], transport.requests[2]['input']
        self.assertEqual(after[:-1], opening)
        self.assertIn('state S', after[-1]['content'][0]['text'])
        self.assertEqual([row['method'] for row in rows], ['server'])
        missing = response({'type': 'compaction', 'claude': {'type': 'compaction', 'content': None}})
        transport, rows = self._compacting('claude-missing', response(plain), missing,
                                           response(said('## Objective\n- A')), response(said('done')), **claude)
        self.assertEqual((transport.requests[2]['tool_choice'], len(transport.requests[2]['tools']) > 0), ('none', True))
        self.assertIn('- A', transport.requests[3]['input'][-1]['content'][0]['text'])
        self.assertEqual([(row['method'], row['server_summary_missing']) for row in rows], [('opencode', 2)])

        # A paused compaction interrupted before its replacement (a crash, or a failed `opencode`
        # summary after a missing one) is resumed by sending its request again.
        recipe = compile_run(config(learner={**config()['learner'], **claude}))
        transport, _ = self._compacting('claude-cut', response(plain), paused, response(said('done')), **claude)
        path = self.last_run.private / 'radix-transcript.jsonl'
        lines = path.read_text().splitlines(keepends=True)
        path.write_text(''.join(lines[:next(i for i, line in enumerate(lines) if '"compacted"' in line) + 1]))
        self.assertEqual(self._resumed('claude-cut', recipe).requests[0]['input'], transport.requests[1]['input'])
        transport, _ = self._compacting('claude-failed', response(plain), missing,
                                        Exchange('http_rejected', http_status=400), **claude)
        self.assertEqual(self._resumed('claude-failed', recipe).requests[0]['input'], transport.requests[1]['input'])

    def _resumed(self, label, recipe):
        """Resume the run `label` (`launcher.execute_directory` with `resume=True`); its first request."""
        backend = RadixBackend(sys.executable, [self.protected], transport=Scripted(response()))
        backend.resume = True
        run = AutonomousRun(self.root / label, backend, runtime=Runtime(), policy_factory=Policy,
                            identity_provider=lambda: self.identity, resume=True)
        with patch('jaxatari_harness.backends.radix.codex_context.compaction_limit', return_value=100):
            execute(recipe, run)
        return backend.agent.transport


class ChatRoute(unittest.TestCase):
    def test_streamed_turn_goes_back_as_the_same_assistant_message(self):
        # What the gateway's Responses wrapper sends (prompt tokens matched exactly on 3 December):
        # reasoning returns as `reasoning_content`, beside the turn's text and tool calls.
        from jaxatari_harness.backends.radix import chat
        stream, chunks = chat.Stream(), [
            {'id': 'c1', 'choices': [{'index': 0, 'delta': {'role': 'assistant', 'reasoning_content': 'think'}}]},
            {'id': 'c1', 'choices': [{'index': 0, 'delta': {'content': 'Looking.'}}]},
            {'id': 'c1', 'choices': [{'index': 0, 'delta': {'tool_calls': [
                {'index': 0, 'id': 'call-1', 'type': 'function', 'function': {'name': 'get_status', 'arguments': '{'}}]}}]},
            {'id': 'c1', 'choices': [{'index': 0, 'delta': {'tool_calls': [{'index': 0, 'function': {'arguments': '}'}}]},
                                      'finish_reason': 'tool_calls'}]},
            {'id': 'c1', 'choices': [], 'usage': {'prompt_tokens': 9, 'completion_tokens': 4,
                                                  'completion_tokens_details': {'reasoning_tokens': 1}}}]
        for chunk in chunks:
            self.assertIsNone(stream.feed(json.dumps(chunk).encode()))
        response = json.loads(stream.feed(b'[DONE]'))['response']
        self.assertEqual(response['usage']['output_tokens_details'], {'reasoning_tokens': 1})
        history = [{'type': 'message', 'role': 'user', 'content': [{'type': 'input_text', 'text': 'go'}]},
                   *response['output'], {'type': 'function_call_output', 'call_id': 'call-1', 'output': 'ok'}]
        self.assertEqual(chat.messages(history, 'rules'), [
            {'role': 'system', 'content': 'rules'}, {'role': 'user', 'content': 'go'},
            {'role': 'assistant', 'content': 'Looking.', 'reasoning_content': 'think', 'tool_calls': [
                {'id': 'call-1', 'type': 'function', 'function': {'name': 'get_status', 'arguments': '{}'}}]},
            {'role': 'tool', 'tool_call_id': 'call-1', 'content': 'ok'}])

    def test_a_credential_split_over_two_deltas_aborts_the_exchange(self):
        # Each chunk holds only part of the token; the assembled answer would hold all of it.
        from jaxatari_harness.backends.radix import chat, transport
        secret = 'synthetic-bearer-secret-987654'
        chunks = [{'id': 'c1', 'choices': [{'index': 0, 'delta': {'content': secret[:12]}}]},
                  {'id': 'c1', 'choices': [{'index': 0, 'delta': {'content': secret[12:]}, 'finish_reason': 'stop'}]},
                  {'id': 'c1', 'choices': [], 'usage': {'prompt_tokens': 9, 'completion_tokens': 4}}]
        stream = b''.join(b'data: ' + json.dumps(chunk).encode() + b'\n\n' for chunk in chunks) + b'data: [DONE]\n\n'

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                self.rfile.read(int(self.headers.get('Content-Length', '0')))
                self.send_response(200)
                self.send_header('Content-Type', 'text/event-stream')
                self.send_header('Content-Length', str(len(stream)))
                self.end_headers()
                self.wfile.write(stream)

        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        link = transport._Link(('127.0.0.1', server.server_address[1], False), 'session')
        body = context.wire({'model': 'm', 'input': [], 'reasoning': {'effort': 'high'}})
        exchange = transport._https(link, secret, body, None, time.monotonic() + 30, lambda *_: None, 30, None,
                                    path=chat.PATH, translate=chat)
        self.assertEqual(exchange.outcome, 'credential_echo')
        self.assertNotIn(secret.encode(), exchange.payload or b'')

    def test_missing_usage_is_unknown_not_zero(self):
        # A zero total would reset the context estimate and delay compaction.
        from jaxatari_harness.backends.radix import chat
        for reported in (None, {'prompt_tokens': 9}):
            stream = chat.Stream()
            stream.feed(json.dumps({'id': 'c1', 'choices': [{'index': 0, 'delta': {'content': 'ok'},
                                                              'finish_reason': 'stop'}]}).encode())
            if reported:
                stream.feed(json.dumps({'id': 'c1', 'choices': [], 'usage': reported}).encode())
            self.assertNotIn('usage', json.loads(stream.feed(b'[DONE]'))['response'])
