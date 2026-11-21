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
from jaxatari_harness.backends.radix import codex_context, context, siwc, unified_exec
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
        self.identity = {'synthetic': True, 'upstream_commit': compile_run(config()).contract['upstream_commit'],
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

    def test_https_responses_provider_end_to_end_retries_429_and_isolates_env_key(self):
        provider = {'base_url': 'https://gateway.example.invalid/openai/', 'env_key': 'TEST_RADIX_PROVIDER_KEY'}
        with self.assertRaisesRegex(ValueError, 'learner.profile'):
            compile_run(config(learner={'backend': 'radix', 'model': 'gpt-6.1-sol', 'reasoning': 'xhigh',
                                        'profile': 'minimal'}))
        with self.assertRaisesRegex(ValueError, 'codex-0.160-direct'):
            compile_run(config(learner={'backend': 'radix', 'model': 'gwdg/glm-5.3-flash', 'reasoning': 'medium',
                                        'profile': 'codex-0.160', 'provider': provider}))
        recipe = compile_run(config(learner={'backend': 'radix', 'model': 'gwdg/glm-5.3-flash', 'reasoning': 'medium',
                                             'profile': 'codex-0.160-direct', 'provider': provider}))
        self.assertEqual(recipe.contract['model_route'], context.HTTPS_ROUTE)
        self.assertEqual(recipe.contract['model_retries'], context.HTTPS_RETRIES)
        self.assertEqual(recipe.contract['learner_tools'], context.LEARNER_TOOLS['codex-0.160-direct'])
        self.assertEqual(recipe.contract['learner_limits'], {})
        self.assertEqual(recipe.contract['model_provider'],
                         {'base_url': 'https://gateway.example.invalid/openai', 'env_key': 'TEST_RADIX_PROVIDER_KEY'})

        registry = self.root / '.local/jaxatari/run-registry.json'
        storage.atomic_json(registry, {'next_seed': 100_000_000, 'runs': {}})
        storage.atomic_json(self.root / '.runs/index.json', {'schema': 'foundry-run-index-v1', 'records': []})
        source = {'path': str(self.root), 'manifest_sha256': 'b' * 64}
        real_codex = storage.install_root() / '.local/codex'
        (self.root / '.local').mkdir(parents=True, exist_ok=True)
        (self.root / '.local/codex').symlink_to(real_codex)
        install = self.enterContext
        install(patch.object(storage, 'install_root', return_value=self.root))
        install(patch.object(preparation, 'qualified_source', return_value=(self.root, 'a' * 40)))
        install(patch.object(preparation, '_package_identity', return_value=source))
        install(patch('jaxatari_harness.identity.snapshot', return_value=self.identity))

        with patch.dict('os.environ', {}, clear=False):
            import os
            os.environ.pop('TEST_RADIX_PROVIDER_KEY', None)
            with self.assertRaisesRegex(ValueError, 'TEST_RADIX_PROVIDER_KEY'):
                preparation.reserve(recipe, 'toy-https-radix', python=sys.executable)

        secret = 'synthetic-bearer-secret-987654'
        seen = []
        policy_lines = ''.join('+' + line + '\n' for line in SOURCE.splitlines())
        patch_text = (
            '*** Begin Patch\n'
            '*** Add File: policy/policy.py\n'
            f'{policy_lines}'
            '*** Add File: policy/actions.py\n'
            '+action = 1\n'
            '*** End Patch\n'
        )
        finish_cmd = python(
            "import lab, os\n"
            "assert 'TEST_RADIX_PROVIDER_KEY' not in os.environ and 'OPENAI_API_KEY' not in os.environ\n"
            "lab.finish()\n")

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                length = int(self.headers.get('Content-Length', '0'))
                payload = json.loads(self.rfile.read(length))
                seen.append((self.path, self.headers.get('Authorization'), payload))
                if len(seen) == 1:
                    body = json.dumps({'error': {'code': 'rate_limit_exceeded', 'message': 'slow down'}}).encode()
                    self.send_response(429)
                    self.send_header('Content-Type', 'application/json')
                    self.send_header('Retry-After', '0.05')
                    self.send_header('Content-Length', str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                if len(seen) == 2:
                    items = [
                        {'type': 'reasoning', 'id': 'rs_plain', 'summary': [],
                         'content': [{'type': 'reasoning_text', 'text': 'think first'}]},
                        {'type': 'function_call', 'id': 'fc_1', 'call_id': 'chatcmpl-tool-1',
                         'name': 'apply_patch', 'status': 'completed',
                         'arguments': json.dumps({'input': patch_text})},
                        {'type': 'function_call', 'id': 'fc_2', 'call_id': 'chatcmpl-tool-2',
                         'name': 'exec_command', 'status': 'completed',
                         'arguments': json.dumps({'cmd': finish_cmd, 'login': False})},
                    ]
                else:
                    items = [{'type': 'message', 'id': 'msg_1', 'role': 'assistant', 'status': 'completed',
                              'content': [{'type': 'output_text', 'text': 'done'}]}]
                ev = {'type': 'response.completed', 'response': {
                    'id': f'resp_{len(seen)}', 'status': 'completed', 'model': 'gwdg/glm-5.3-flash',
                    'output': items, 'usage': {'input_tokens': 50, 'output_tokens': 10, 'total_tokens': 60},
                }}
                chunk = b'data: ' + context.wire(ev) + b'\n\n'
                self.send_response(200)
                self.send_header('Content-Type', 'text/event-stream')
                self.send_header('Content-Length', str(len(chunk)))
                self.end_headers()
                self.wfile.write(chunk)

        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.shutdown)
        self.addCleanup(server.server_close)
        port = server.server_address[1]

        with patch.dict('os.environ', {'TEST_RADIX_PROVIDER_KEY': secret, 'OPENAI_API_KEY': 'ignored'}):
            directory = preparation.reserve(recipe, 'toy-https-radix', python=sys.executable)
            record = json.loads((directory / 'reservation.json').read_text())
            self.assertNotIn(secret, json.dumps(record))
            self.assertEqual(record['radix_runtime']['endpoint'], 'https://gateway.example.invalid/openai/responses')
            self.assertEqual(record['radix_runtime']['env_key'], 'TEST_RADIX_PROVIDER_KEY')
            built = build_backend(recipe, record, [self.protected])
            self.assertIsInstance(built.agent.transport, HTTPSResponsesAPI)
            transport = HTTPSResponsesAPI(
                base_url=provider['base_url'], env_key=provider['env_key'], interpreter=sys.executable,
                endpoint=('127.0.0.1', port, False, '/openai/responses'))
            backend = RadixBackend(sys.executable, [self.protected], provider=recipe.contract['model_provider'],
                                   transport=transport)
            result = execute_directory(directory, backend=backend, runtime=Runtime(), policy_factory=Policy,
                                       identity_provider=lambda: self.identity)

        self.assertEqual(result['learner_status'], 'submitted')
        self.assertEqual(result['completion']['learner_stop_reason'], 'accepted_submission')
        self.assertEqual(len(seen), 2)
        path, auth, req_body = seen[0]
        self.assertEqual(path, '/openai/responses')
        self.assertEqual(auth, 'Bearer ' + secret)
        self.assertEqual(req_body['instructions'], codex_context.base_instructions('gpt-6.1-sol'))
        self.assertEqual(req_body['tools'], unified_exec.STANDARD_TOOLS)
        self.assertNotIn('client_metadata', req_body)
        raw_transcript = (directory / 'private/radix-transcript.jsonl').read_text()
        self.assertNotIn(secret, raw_transcript)
        self.assertNotIn(secret, (directory / 'private/learner-launch.json').read_text())
        retries = [row for row in records(directory / 'private/radix-transcript.jsonl') if row['kind'] == 'model_retry']
        self.assertEqual(len(retries), 1)
        self.assertEqual(retries[0]['retry_kind'], 'stream')


