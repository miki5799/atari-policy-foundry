"""Synthetic provider and simulator through the registered custom learner path."""
import base64
import hashlib
import json
from dataclasses import replace
from pathlib import Path
import shlex
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
import uuid
from unittest.mock import patch

from jaxatari_harness import assessments, completion, preparation, storage
from jaxatari_harness.autonomous import AutonomousRun
from jaxatari_harness.backends import sandbox_tools
from jaxatari_harness.backends.custom import context, siwc
from jaxatari_harness.backends.custom.backend import CustomBackend
from jaxatari_harness.backends.custom.events import completed_response
from jaxatari_harness.backends.custom.transport import Exchange
from jaxatari_harness.backends.factory import build_backend
from jaxatari_harness.backends.opencode import runtime as opencode
from jaxatari_harness.capsules import export
from jaxatari_harness.configuration import compile_run
from jaxatari_harness.execution import execute
from jaxatari_harness.launcher import execute_directory
from test_experiment_contract import Evaluator, Policy, Runtime, SOURCE


CONTINUATION = {'type': 'reasoning', 'id': 'rs_fixture', 'summary': [],
                'encrypted_content': 'opaque-fixture'}


def config(**overrides):
    return {'task': {'game': 'seaquest'}, 'objective': {'metric': 'horizon_return', 'frames': 8},
            'learner': {'backend': 'custom', 'model': 'gpt-6.1-sol', 'reasoning': 'xhigh', 'profile': 'minimal'},
            'starts': {'train': 1, 'validation_panels': 1, 'validation_size': 1},
            'tests': {'frames': 8}, 'budget': {'frames': 500, 'seconds': 10}, **overrides}


def call(name, command):
    return {'type': 'function_call', 'id': 'fc_' + name, 'name': 'capsule_shell', 'call_id': 'call_' + name,
            'namespace': context.NAMESPACE, 'status': 'completed', 'arguments': json.dumps({'command': command})}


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


DONE = {'type': 'message', 'role': 'assistant', 'status': 'completed',
        'content': [{'type': 'output_text', 'text': 'done'}]}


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


class CustomContract(unittest.TestCase):
    def test_explicit_contract_and_offline_capsule(self):
        settings = config()
        recipe = compile_run(settings)
        contract = recipe.contract
        self.assertEqual(contract['backend'], 'custom')
        self.assertEqual(contract['learner_limits']['requests'], 128)
        request = context.request(contract, context.initial_history(), 'session-fixture')
        # Codex 0.160's fields for gpt-6.1-sol (Responses Lite, low verbosity, all-turn reasoning).
        self.assertEqual((request['stream'], request['store'], request['parallel_tool_calls']), (True, False, False))
        self.assertFalse({'instructions', 'tools', 'truncation', 'max_output_tokens', 'previous_response_id'}
                         & request.keys())
        self.assertEqual(request['reasoning'], {'effort': 'xhigh', 'context': 'all_turns'})
        self.assertEqual(request['text'], {'verbosity': 'low'})
        listed, instructions, first = request['input']
        self.assertEqual((listed['type'], listed['role']), ('additional_tools', 'developer'))
        self.assertEqual(listed['tools'][0]['tools'], [context.TOOL])
        self.assertEqual((instructions['role'], instructions['content']),
                         ('developer', [{'type': 'input_text', 'text': context.INSTRUCTIONS}]))
        self.assertTrue(listed['id'].startswith('at_') and instructions['id'].startswith('msg_'))
        self.assertEqual(first, context.initial_history()[0])
        again = context.request(contract, context.initial_history(), 'session-fixture')['input'][:2]
        other = context.request(contract, context.initial_history(), 'other-session')['input'][:2]
        self.assertEqual(again, [listed, instructions])
        self.assertNotEqual(other[0]['id'], listed['id'])
        self.assertEqual(request['prompt_cache_key'], 'session-fixture')
        self.assertEqual(context.ROUTE, 'siwc-responses-ws-v2')
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            with patch('jaxatari_harness.backends.custom.transport.authorized_connection', side_effect=AssertionError):
                manifest = export(recipe, root / 'capsule')
            reference = compile_run({**settings, 'learner': {'backend': 'codex'}})
            self.assertEqual(manifest, export(reference, root / 'reference'))
        for options in ({'backend': 'custom', 'model': 'gpt-5.4'}, {'backend': 'custom', 'reasoning': 'high'},
                        {**settings['learner'], 'transport': 'native'},
                        {**settings['learner'], 'limits': {'requests': True}},
                        {**settings['learner'], 'limits': {'output_tokens': 8192}}):
            with self.assertRaises(ValueError):
                compile_run({**settings, 'learner': options})


@unittest.skipUnless(sys.platform == 'darwin', 'custom sandbox requires macOS')
class CustomLifecycle(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.protected = self.root / 'protected'
        self.protected.write_text('protected fixture')
        self.identity = {'synthetic': True, 'upstream_commit': compile_run(config()).contract['upstream_commit'],
                         'files': {'/fixture/upstream/runtime.py': 'c' * 64}, 'packages': {},
                         'python_sha256': hashlib.sha256(Path(sys.executable).read_bytes()).hexdigest()}

    def _run(self, recipe, transport, label, *, policy_factory=Policy):
        backend = CustomBackend(sys.executable, [self.protected], transport=transport)
        run = self.last_run = AutonomousRun(self.root / label, backend, runtime=Runtime(),
                                            policy_factory=policy_factory, identity_provider=lambda: self.identity)
        result = execute(recipe, run)
        return run, result, records(run.private / 'custom-transcript.jsonl')

    def _failed(self, recipe, transport, label, stop, **options):
        """A run the learner ended unsuccessfully: as a failed Codex process, the lifecycle fails
        and no policy is frozen; the custom stop reason stays on record."""
        with self.assertRaisesRegex(RuntimeError, rf'^learner exited unsuccessfully before policy submission '
                                                  rf'\({stop}\)$'):
            self._run(recipe, transport, label, **options)
        run = self.last_run
        self.assertEqual(json.loads((run.private / 'learner-status.json').read_text())['stop_reason'], stop)
        self.assertEqual(json.loads((run.private / 'status.json').read_text()), {'state': 'failed', 'phase': 'learn'})
        self.assertFalse((run.private / 'frozen').exists())
        return run, records(run.private / 'custom-transcript.jsonl')

    def test_registered_run_async_progress_finish_and_independent_evaluation(self):
        recipe = compile_run(config())
        registry = self.root / '.local/jaxatari/run-registry.json'
        storage.atomic_json(registry, {'next_seed': 100_000_000, 'runs': {}})
        storage.atomic_json(self.root / '.runs/index.json', {'schema': 'foundry-run-index-v1', 'records': []})
        source = {'path': str(self.root), 'manifest_sha256': 'b' * 64}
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
        install(patch('jaxatari_harness.backends.custom.transport._account_runtime', return_value={'synthetic': True}))
        with self.assertRaisesRegex(ValueError, 'Sign in with ChatGPT'):
            preparation.reserve(recipe, 'toy-custom', python=sys.executable)
        self.assertEqual(json.loads(registry.read_text()), {'next_seed': 100_000_000, 'runs': {}})
        account = auth_root / 'connection.json'
        self.addCleanup(account.unlink, missing_ok=True)
        siwc._save(auth_root, account.name, {'schema': 1, 'registration': 'c' * 32, 'client_id': 'oaiapp_fixture',
            'subject': 'synthetic-subject', 'access_token': 'synthetic-do-not-export', 'refresh_token': 'synthetic-refresh',
            'expires_at': int(time.time()) + 3600, 'refresh_at': int(time.time()), 'scopes': [siwc.GRANT]})
        with patch.dict('os.environ', {'OPENAI_API_KEY': 'synthetic-ignored'}):
            directory = preparation.reserve(recipe, 'toy-custom', python=sys.executable)
            record = json.loads((directory / 'reservation.json').read_text())
            self.assertNotIn('synthetic-do-not-export', json.dumps(record))
            self.assertNotIn('synthetic-subject', json.dumps(record))
            self.assertEqual(record['custom_runtime']['registration'], 'c' * 32)
            self.assertNotIn('learner_executable', record)
            self.assertIsInstance(build_backend(recipe, record, [self.protected]), CustomBackend)
            with patch('jaxatari_harness.backends.custom.transport.runtime_identity', return_value={'changed': True}):
                with self.assertRaisesRegex(ValueError, 'reserved custom runtime changed'):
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
            backend = CustomBackend(sys.executable, [self.protected], transport=exchange)
            with patch.object(completion, 'stage_policy', side_effect=stage):
                result = execute_directory(directory, backend=backend, runtime=Runtime(), policy_factory=Policy,
                                           identity_provider=lambda: self.identity)
            time.sleep(.65)
            self.assertFalse((capsule / 'late').exists())
        self.assertEqual(stage_called, [True])
        self.assertEqual(result['learner_status'], 'submitted')
        self.assertEqual(result['completion']['learner_stop_reason'], 'accepted_submission')
        transcript = records(private / 'custom-transcript.jsonl')
        tools = [record for record in transcript if record['kind'] == 'tool_result']
        later = exchange.requests[1]['input'][2:]
        self.assertEqual(exchange.requests[1]['input'][:2], exchange.requests[0]['input'][:2])
        self.assertEqual(later[:1], exchange.requests[0]['input'][2:])
        self.assertEqual(later[1], CONTINUATION)
        self.assertEqual(later[2], call('prepare', prepare))
        self.assertEqual(later[3], {'type': 'function_call_output', 'call_id': 'call_prepare',
                                    'output': tools[0]['model_history_output']})
        settled = json.loads(json.loads(tools[1]['model_history_output'])['output'])
        self.assertEqual(settled['status'], 'completed')
        self.assertEqual(settled['policy_sha256'], result['policy_sha256'])
        self.assertIsNone(tools[2]['model_history_output'])
        self.assertGreaterEqual(tools[2]['observed_descendants'], 1)
        exchanges = [r for r in transcript if r['kind'] == 'model_exchange']
        self.assertEqual([json.loads(base64.b64decode(r['sent_b64'])) for r in exchanges], exchange.requests)
        self.assertEqual(transcript[0]['request_sha256'],
                         hashlib.sha256(context.wire(exchange.requests[0])).hexdigest())
        receipts = records(private / 'telemetry-v2/events.jsonl')
        self.assertTrue(any(row['type'] == 'policy_submitted' for row in receipts))
        self.assertTrue(any(row['correlation'].get('tool_call_id') == 'call_prepare' and
                            row['type'] == 'mailbox_request_received' for row in receipts))
        assessment = assessments.reserve({'metric': 'horizon_return', 'frames': 8, 'starts': {'fresh': 1}},
                                         directory, 'toy-custom-assessment', python=sys.executable)
        evaluator = Evaluator()
        assessments.execute(assessment, evaluator=evaluator, identity_provider=lambda: self.identity)
        self.assertEqual(evaluator.digest, result['policy_sha256'])

    def test_interrupted_transport_preserves_projection_and_accounted_effects(self):
        recipe = compile_run(config(tools='policy-tests', feedback='scalar'))
        command = python(
            "from pathlib import Path\nimport json, lab, time\n"
            "rid = 'a'*32 + '.json'\n"
            "Path('mailbox/requests', rid).write_text(json.dumps({'op':'experiment','method':'open'}))\n"
            "reply = Path('mailbox/responses', rid)\n"
            "while not reply.exists(): time.sleep(.005)\n"
            "assert not json.loads(reply.read_text())['ok']\n"
            "Path('policy.py').write_text('class Policy:\\n def act(self, observation): return 1\\n')\n"
            "print(json.dumps(lab.test(validation=True)))")
        # Codex retries an uncertain stream five times before the turn fails.
        transport = Scripted(response(call('scalar', command)), *[Exchange('transport_uncertain')] * 6)
        with patch('jaxatari_harness.backends.custom.backend.retry_delay', return_value=0.01):
            run, transcript = self._failed(recipe, transport, 'scalar', 'transport_uncertain')
        self.assertEqual(len(transport.requests), 7)
        retries = [row for row in transcript if row['kind'] == 'model_retry']
        self.assertEqual([row['stream_retries'] for row in retries], [1, 2, 3, 4, 5])
        self.assertEqual({row['attempt'] for row in retries}, {2})
        self.assertFalse(run.outcome.deadline_reached)
        self.assertEqual(run.budget['completed_native_frames'], 11)
        shown = next(row['model_history_output'] for row in transcript if row['kind'] == 'tool_result')
        value = json.loads(json.loads(shown)['output'])
        self.assertNotIn('seeds', value)
        self.assertNotIn('history', value['episodes'][0])
        self.assertEqual(transcript[-1]['usage']['origin'], 'unobserved')
        self.assertTrue(all(n is None for n in transcript[-1]['usage']['metrics'].values()))

    def test_session_is_fresh_per_run_and_constant_within_it(self):
        sessions = []
        for label in ('first', 'second'):
            transport = Scripted(response(call(label + '1', 'printf a')), response(call(label + '2', 'printf b')),
                                 response(DONE))
            run, _, transcript = self._run(compile_run(config()), transport, label)
            self.assertEqual(len(transport.requests), 3)
            self.assertEqual(len({*transport.sessions}), 1)
            session = transport.sessions[0]
            self.assertEqual(str(uuid.UUID(session, version=4)), session)
            self.assertEqual({r['prompt_cache_key'] for r in transport.requests}, {session})
            self.assertEqual(json.loads((run.private / 'learner-launch.json').read_text())['session_id'], session)
            sent = [json.loads(base64.b64decode(r['sent_b64'])) for r in transcript if r['kind'] == 'model_exchange']
            self.assertEqual({r['prompt_cache_key'] for r in sent}, {session})
            sessions.append(session)
        self.assertNotEqual(*sessions)

    def test_response_limits_and_no_partial_action(self):
        tool = call('forbidden', 'touch unexpectedly_executed')
        cases = [
            ('invalid_response', {}, Scripted(response(tool, tool)), 1),
            ('invalid_response', {}, Scripted(response({**tool, 'namespace': 'wrong'})), 1),
            ('incomplete_response', {}, Scripted(response(tool, status='incomplete',
                 incomplete_details={'reason': 'interrupted'})), 1),
            ('response_limit', {'response_bytes': 1024}, Scripted(Exchange('response_limit', b'x' * 1024, 200)), 1),
            ('context_limit', {}, Scripted(Exchange('context_limit', http_status=400)), 1),
            ('transcript_limit', {'transcript_bytes': 4096}, Scripted(), 0),
            ('request_limit', {'requests': 1}, Scripted(response(call('test', 'printf ok'))), 1),
            ('request_bytes_limit', {'request_bytes': 1400}, Scripted(response(call('test', 'printf ok'))), 1),
        ]
        for index, (stop, limits, transport, attempts) in enumerate(cases):
            with self.subTest(stop=stop):
                settings = config()
                settings['learner']['limits'] = limits
                run, transcript = self._failed(compile_run(settings), transport, f'{stop}-{index}', stop)
                self.assertEqual(len(transport.requests), attempts)
                self.assertFalse(run.outcome.deadline_reached)
                self.assertFalse((run.capsule / 'unexpectedly_executed').exists())
                self.assertEqual(run.budget['charged_native_frames'], 0)
                if stop == 'incomplete_response':
                    self.assertEqual(transcript[-1]['usage']['metrics']['output_tokens'], 25)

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
        with patch('jaxatari_harness.backends.custom.backend.retry_delay', return_value=0.01), \
                patch('jaxatari_harness.backends.custom.backend.connection_delay', return_value=0.01):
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

    def test_codex_terminal_errors_are_not_retried(self):
        failed = lambda code: Exchange('terminal_response', event('response.failed', response={
            'status': 'failed', 'error': {'code': code}}))
        cases = [
            ('context_limit', failed('context_length_exceeded')),
            ('provider_failed', failed('server_is_overloaded')),
            ('provider_failed', failed('insufficient_quota')),
            ('account_usage_limit', Exchange('account_usage_limit', event('error', status=429,
                error={'code': 'subscription_sharing_usage_limit_exceeded'}))),
            ('account_auth_rejected', Exchange('account_auth_rejected', http_status=401)),
            ('http_rejected', Exchange('http_rejected', http_status=400)),
        ]
        for index, (stop, failure) in enumerate(cases):
            with self.subTest(stop=stop, index=index):
                transport = Scripted(failure)
                _, transcript = self._failed(compile_run(config()), transport, f'terminal-{index}', stop)
                self.assertEqual(len(transport.requests), 1)
                self.assertFalse(any(row['kind'] == 'model_retry' for row in transcript))

    def test_tool_timeout_output_and_wall_cancellation(self):
        settings = config(budget={'frames': 500, 'seconds': 2})
        settings['learner']['limits'] = {'tool_seconds': 1, 'tool_output_bytes': 256}
        waiting = Pending(response(), ready=lambda: False)
        transport = Scripted(response(call('overflow', python("print('z' * 4096)"))),
                             response(call('timeout', '/bin/sleep 20')), waiting)
        run, _, transcript = self._run(compile_run(settings), transport, 'wall')
        self.assertTrue(run.outcome.deadline_reached)
        self.assertTrue(waiting.closed)
        closed = [record for record in transcript if record['kind'] == 'tool_result']
        self.assertEqual([record['reason'] for record in closed], ['tool_output_limit', 'tool_timeout'])
        self.assertEqual(len(base64.b64decode(closed[0]['captured_b64'])), 256)
        self.assertEqual(closed[0]['observed_bytes'], 257)

    def test_tool_timeout_while_synchronous_test_settles(self):
        class SlowPolicy(Policy):
            def act(self, observation):
                time.sleep(.9)
                return super().act(observation)

        settings = config(tools='policy-tests', feedback='scalar')
        settings['learner']['limits'] = {'tool_seconds': 1}
        command = python(
            "from pathlib import Path\nimport lab, threading\n"
            "Path('policy.py').write_text('class Policy:\\n def act(self, observation): return 1\\n')\n"
            "threading.Timer(1.4, lambda: Path('late').touch()).start()\n"
            "lab.test(validation=True)")
        transport = Scripted(response(call('slow_test', command)), response(DONE))
        run, _, transcript = self._run(compile_run(settings), transport, 'slow', policy_factory=SlowPolicy)
        tool = next(row for row in transcript if row['kind'] == 'tool_result')
        self.assertEqual(tool['reason'], 'tool_timeout')
        self.assertFalse((run.capsule / 'late').exists())
        self.assertEqual(run.budget['completed_native_frames'], 11)

    def test_opencode_standalone_still_uses_existing_tool_contract(self):
        capsule = self.root / 'capsule'
        capsule.mkdir()
        traces = self.root / 'traces'
        profile = self.root / 'profile.sb'
        identity = opencode.python_identity(sys.executable)
        profile.write_text(opencode.sandbox_profile(capsule, identity))
        descriptor = self.root / 'descriptor.json'
        descriptor.write_text(json.dumps({
            'capsule': str(capsule), 'identity': identity,
            'profile': str(profile), 'profile_sha256': opencode.sha(profile),
            'adapter_sha256': opencode.sha(opencode.__file__),
            'sandbox_tools_sha256': opencode.sha(sandbox_tools.__file__),
            'active_tools_dir': str(self.root / 'active'), 'tool_trace_dir': str(traces),
        }))
        completed = subprocess.run([sys.executable, '-I', opencode.__file__, '--tool', str(descriptor)],
            input=json.dumps({'command': 'printf example'}), env=opencode.clean_host_environment(self.root, descriptor),
            text=True, stdout=subprocess.PIPE, check=True, timeout=10)
        result = json.loads(completed.stdout)
        self.assertEqual((result['exitCode'], result['output'], result['truncated']), (0, 'example', False))
