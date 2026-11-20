"""Synthetic provider and simulator through the registered radix harness path."""
import base64
import hashlib
import json
from dataclasses import replace
from pathlib import Path
import shlex
import sqlite3
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from jaxatari_harness import assessments, completion, preparation, storage
from jaxatari_harness.autonomous import AutonomousRun
from jaxatari_harness.backends.radix import context, siwc
from jaxatari_harness.backends.radix_backend import RadixBackend
from jaxatari_harness.backends.radix.transport import Exchange
from jaxatari_harness.backends.factory import build_backend
from jaxatari_harness.configuration import compile_run
from jaxatari_harness.execution import execute
from jaxatari_harness.launcher import execute_directory
from test_experiment_contract import Evaluator, Policy, Runtime, SOURCE


CONTINUATION = {'type': 'reasoning', 'id': 'rs_fixture', 'summary': [],
                'encrypted_content': 'opaque-fixture'}


def config(**overrides):
    return {'task': {'game': 'seaquest'}, 'objective': {'metric': 'horizon_return', 'frames': 8},
            'learner': {'backend': 'radix', 'model': 'gpt-6.1-sol', 'reasoning': 'xhigh', 'profile': 'minimal'},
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


class RadixCompaction(unittest.TestCase):
    """A compaction fails silently if the task or the summary is lost, long after the run began."""

    def test_replacement_keeps_context_and_task_and_ends_with_the_compaction_or_summary(self):
        from jaxatari_harness.backends.radix import compaction
        context_items = [{'type': 'message', 'role': 'developer', 'content': []}, compaction.user_message('env')]
        task = compaction.user_message('task')
        opaque = {'type': 'compaction', 'encrypted_content': 'opaque'}
        later = {'type': 'compaction', 'encrypted_content': 'later'}
        output = [CONTINUATION, call('b', 'ls')]
        history = [*context_items, task, CONTINUATION, call('a', 'ls'), opaque, *output]
        # Server side: from the last compaction item on, and the call whose output is still to come.
        self.assertEqual(compaction.server_replacement(context_items, history, None),
                         [*context_items, task, opaque, *output])
        history = [*context_items, task, opaque, call('a', 'ls'), later]
        self.assertEqual(compaction.server_replacement(context_items, history, 4),
                         [*context_items, task, call('a', 'ls'), later])
        # Local: the summary of an earlier compaction is summarized again and not kept.
        summary = {'type': 'message', 'role': 'assistant', 'content': [{'type': 'output_text', 'text': 'so far'}]}
        text = compaction.summary({'output': [CONTINUATION, summary]})
        local = compaction.local_replacement(context_items, [*context_items, task, call('a', 'ls')], text)
        self.assertEqual(local, [*context_items, task, compaction.user_message(compaction.SUMMARY_PREFIX + '\nso far')])
        again = compaction.local_replacement(context_items, [*local, call('b', 'ls')], 'later')
        self.assertEqual(again, [*context_items, task, compaction.user_message(compaction.SUMMARY_PREFIX + '\nlater')])
