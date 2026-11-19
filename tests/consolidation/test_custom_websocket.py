"""The persistent WebSocket worker against a loopback fake provider (no network, synthetic account)."""
import base64
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import socket
import struct
import sys
import tempfile
from threading import Thread, Timer
import time
import unittest
from unittest.mock import patch

from jaxatari_harness.backends.custom import context, metadata, siwc, wsclient
from jaxatari_harness.backends.custom.transport import ResponsesAPI
from jaxatari_harness.autonomous import AutonomousRun
from jaxatari_harness.backends.custom.backend import CustomBackend
from jaxatari_harness.configuration import compile_run
from jaxatari_harness.execution import execute
from test_custom_learner import CONTINUATION, call, config, records
from test_experiment_contract import Policy, Runtime

SESSION = '11111111-2222-4333-8444-555555555555'
TOKEN = 'synthetic-do-not-export'


def completed(identifier, *output, **response):
    return {'type': 'response.completed', 'response': {'id': identifier, 'status': 'completed',
            'output': list(output), 'usage': {'input_tokens': 10, 'output_tokens': 2}, **response}}


class FakeProvider:
    """Accepts WebSocket upgrades and answers each client message from a script.

    `script` holds one list of actions per received message (across connections):
    ('send', event, fragments, ping), ('close',) for a close frame, ('drop',) for a cut socket,
    ('vanish',) to drop the connection silently: nothing reaches the idle client, and the next
    message it sends on that connection is answered by a reset (the 23:27 live observation).
    """

    def __init__(self, script, reject=None):
        self.script, self.reject = list(script), reject
        self.handshakes, self.messages, self.connections, self.pongs = [], [], 0, 0
        self.listener = socket.socket()
        self.listener.bind(('127.0.0.1', 0))
        self.listener.listen()
        self.port = self.listener.getsockname()[1]
        self.sockets = []
        Thread(target=self._accept, daemon=True).start()

    def close(self):
        self.listener.close()
        for sock in self.sockets:
            sock.close()

    def _accept(self):
        while True:
            try:
                sock, _ = self.listener.accept()
            except OSError:
                return
            self.sockets.append(sock)
            Thread(target=self._serve, args=(sock,), daemon=True).start()

    def _read(self, sock, count):
        data = b''
        while len(data) < count:
            chunk = sock.recv(count - len(data))
            if not chunk:
                raise EOFError
            data += chunk
        return data

    def _serve(self, sock):
        try:
            head = b''
            while b'\r\n\r\n' not in head:
                chunk = sock.recv(4096)
                if not chunk:
                    return
                head += chunk
            lines = head.split(b'\r\n\r\n')[0].decode().split('\r\n')
            headers = {n.lower(): v.strip() for n, _, v in (line.partition(':') for line in lines[1:])}
            self.handshakes.append({'line': lines[0], **headers})
            reject = self.reject(headers) if callable(self.reject) else self.reject
            if reject:
                body = json.dumps(reject[1]).encode()
                sock.sendall(f'HTTP/1.1 {reject[0]} X\r\nContent-Length: {len(body)}\r\n\r\n'.encode() + body)
                return
            accept = base64.b64encode(hashlib.sha1((headers['sec-websocket-key'] +
                                                    wsclient.GUID).encode()).digest()).decode()
            sock.sendall(('HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
                          f'Sec-WebSocket-Accept: {accept}\r\n\r\n').encode())
            self.connections += 1
            number = self.connections
            vanished = False
            while True:
                first, second = self._read(sock, 2)
                size = second & 127
                if size == 126:
                    size = struct.unpack('!H', self._read(sock, 2))[0]
                elif size == 127:
                    size = struct.unpack('!Q', self._read(sock, 8))[0]
                mask = self._read(sock, 4)
                data = bytes(b ^ mask[i % 4] for i, b in enumerate(self._read(sock, size)))
                opcode = first & 15
                if opcode == 10:
                    self.pongs += 1
                if opcode in (8, 10):
                    continue
                self.messages.append((number, json.loads(data)))
                if vanished:
                    sock.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack('ii', 1, 0))
                    sock.close()
                    return
                actions = self.script.pop(0) if self.script else []
                for action in actions:
                    if action[0] == 'send':
                        self._send(sock, json.dumps(action[1]).encode(), *action[2:])
                    elif action[0] == 'close':
                        sock.sendall(b'\x88\x02\x03\xe8')
                    elif action[0] == 'idle_ping':  # a keepalive while the client has nothing in flight
                        Timer(action[1], lambda s=sock: s.sendall(self._frame(9, b'keepalive'))).start()
                    elif action[0] == 'vanish':
                        vanished = True
                    elif action[0] == 'drop':
                        sock.close()
                        return
        except (OSError, EOFError):
            pass

    def _frame(self, opcode, data, fin=True):
        size = len(data)
        head = bytes([(0x80 if fin else 0) | opcode])
        head += bytes([size]) if size < 126 else bytes([126]) + struct.pack('!H', size) if size < 65536 \
            else bytes([127]) + struct.pack('!Q', size)
        return head + data

    def _send(self, sock, data, fragments=1, ping=False):
        step = max(1, -(-len(data) // fragments))
        pieces = [data[i:i + step] for i in range(0, len(data), step)]
        for index, piece in enumerate(pieces):
            opcode = 1 if index == 0 else 0
            sock.sendall(self._frame(opcode, piece, fin=index == len(pieces) - 1))
            if ping and index == 0:
                sock.sendall(self._frame(9, b'ping'))


def request_body(history, effort='low'):
    return context.wire(context.request({'model': 'gpt-6.1-sol', 'reasoning_effort': effort}, history, SESSION))


class Account:
    """Synthetic account home, fake provider and a driver for one worker exchange."""

    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(patch.dict('os.environ', {siwc.HOME_ENV: str(self.home)}))
        self.save(TOKEN)

    def save(self, token, refresh_in=0):
        siwc._save(self.home, 'connection.json', {'schema': 1, 'registration': 'c' * 32, 'client_id': 'oaiapp_fixture',
            'subject': 'synthetic-subject', 'access_token': token, 'refresh_token': 'synthetic-refresh',
            'expires_at': int(time.time()) + 3600, 'refresh_at': int(time.time()) + refresh_in, 'scopes': [siwc.GRANT]})

    def provider(self, script, **options):
        server = FakeProvider(script, **options)
        self.addCleanup(server.close)
        api = ResponsesAPI('c' * 32, endpoint=('127.0.0.1', server.port, False), interpreter=sys.executable)
        self.addCleanup(api.close)
        return server, api

    def exchange(self, api, body, response_bytes=64 * 1024):
        pending = api.start(body, response_bytes=response_bytes, timeout=10, session=SESSION)
        end = time.time() + 10
        while (result := pending.poll()) is None:
            self.assertLess(time.time(), end)
            time.sleep(.002)
        return result


class WebSocketTransport(Account, unittest.TestCase):
    def test_incremental_continuation_headers_fragments_and_pings(self):
        first, second = call('a', 'printf one'), call('b', 'printf two')
        server, api = self.provider([
            [('send', {'type': 'response.output_text.delta', 'delta': 'x'}),
             ('send', completed('resp_1', CONTINUATION, first), 3, True)],
            [('send', completed('resp_2', second), 2)],
            [('send', completed('resp_3', first))],
        ])
        history = context.initial_history()
        one = self.exchange(api, request_body(history))
        self.assertEqual(one.outcome, 'terminal_response')
        self.assertEqual((one.connection, one.incremental), ('opened', False))
        handshake = server.handshakes[0]
        self.assertEqual(handshake['line'], 'GET /v1/responses HTTP/1.1')
        self.assertEqual((handshake['authorization'], handshake['session-id']), ('Bearer ' + TOKEN, SESSION))
        self.assertEqual(handshake['openai-beta'], 'responses_websockets=2026-02-06')
        sent = server.messages[0][1]
        self.assertEqual((sent['type'], sent['input'][2:], sent['prompt_cache_key']), ('response.create', history, SESSION))
        self.assertNotIn('previous_response_id', sent)
        self.assertIs(sent['stream'], True)
        self.assertEqual(json.loads(one.sent), sent)
        events = [json.loads(line) for line in one.payload.splitlines()]
        self.assertEqual([e['type'] for e in events], ['response.output_text.delta', 'response.completed'])
        history += [CONTINUATION, first, {'type': 'function_call_output', 'call_id': 'call_a', 'output': 'ok'}]
        two = self.exchange(api, request_body(history))
        self.assertEqual((two.connection, two.incremental), ('reused', True))
        sent = server.messages[1][1]
        self.assertEqual((sent['input'], sent['previous_response_id']), (history[-1:], 'resp_1'))
        self.assertLess(len(two.sent), len(request_body(history)))
        # A changed non-input field cannot continue: the full history goes out again.
        history += [second, {'type': 'function_call_output', 'call_id': 'call_b', 'output': 'ok'}]
        three = self.exchange(api, request_body(history, effort='high'))
        self.assertEqual((three.connection, three.incremental), ('reused', False))
        sent = server.messages[2][1]
        self.assertEqual(sent['input'][2:], history)
        self.assertNotIn('previous_response_id', sent)
        self.assertEqual(len(server.handshakes), 1)

    def test_idle_ping_is_answered_and_continuation_survives(self):
        # Without an idle pong a real provider may close the socket during a long tool call,
        # forcing the next request to resend the full history on a new connection.
        first = call('a', 'printf one')
        server, api = self.provider([[('send', completed('resp_1', first)), ('idle_ping', .1)],
                                     [('send', completed('resp_2', first))]])
        history = context.initial_history()
        self.exchange(api, request_body(history))
        end = time.time() + 5
        while server.pongs == 0:
            self.assertLess(time.time(), end, 'idle ping was not answered before the next request')
            time.sleep(.02)
        history += [first, {'type': 'function_call_output', 'call_id': 'call_a', 'output': 'ok'}]
        two = self.exchange(api, request_body(history))
        self.assertEqual((two.connection, two.incremental), ('reused', True))
        self.assertEqual(len(server.handshakes), 1)

    def test_closed_idle_connection_and_new_token_reconnect_with_full_history(self):
        first = call('a', 'printf one')
        server, api = self.provider([
            [('send', completed('resp_1', first)), ('close',)], [('send', completed('resp_2', first))],
            [('send', completed('resp_3', first))]])
        history = context.initial_history()
        self.exchange(api, request_body(history))
        time.sleep(.3)
        history += [first, {'type': 'function_call_output', 'call_id': 'call_a', 'output': 'ok'}]
        two = self.exchange(api, request_body(history))
        self.assertEqual((two.connection, two.incremental), ('opened', False))
        self.assertEqual(server.messages[1][1]['input'][2:], history)
        self.assertNotIn('previous_response_id', server.messages[1][1])
        self.assertEqual(len(server.handshakes), 2)
        self.save('synthetic-renewed-token')
        history += [first, {'type': 'function_call_output', 'call_id': 'call_a', 'output': 'again'}]
        three = self.exchange(api, request_body(history))
        self.assertEqual((three.connection, three.incremental), ('opened', False))
        self.assertEqual(server.handshakes[2]['authorization'], 'Bearer synthetic-renewed-token')

    def test_outcomes_are_never_partial_results(self):
        call_a = call('a', 'touch forbidden')
        usage = {'type': 'error', 'status': 429, 'error': {'code': 'subscription_sharing_usage_limit_exceeded'}}
        cases = [
            ('stream_interrupted', [('send', {'type': 'response.output_item.done', 'item': call_a}), ('drop',)], 64 * 1024),
            ('stream_interrupted', [('send', {'type': 'response.output_item.done', 'item': call_a}), ('close',)], 64 * 1024),
            ('response_limit', [('send', {'type': 'response.output_text.delta', 'delta': 'x' * 4000}, 4)], 1024),
            ('account_usage_limit', [('send', usage)], 64 * 1024),
            ('provider_error', [('send', {'type': 'error', 'error': {'code': 'other'}})], 64 * 1024),
            ('invalid_stream', [('send', {'type': 'response.completed', 'response': {'status': 'failed'}})], 64 * 1024),
        ]
        for outcome, actions, limit in cases:
            with self.subTest(outcome=outcome, actions=actions[-1][0]):
                server, api = self.provider([actions])
                result = self.exchange(api, request_body(context.initial_history()), limit)
                self.assertEqual(result.outcome, outcome)
                self.assertLessEqual(len(result.payload), limit)
                self.assertTrue(result.sent)

    def test_handshake_rejection_maps_to_account_outcomes(self):
        for status, body, outcome in ((401, {}, 'account_auth_rejected'),
                                      (429, {'error': {'code': 'subscription_sharing_usage_limit_exceeded'}},
                                       'account_usage_limit'), (302, {}, 'http_rejected')):
            with self.subTest(status=status):
                _, api = self.provider([], reject=(status, body))
                result = self.exchange(api, request_body(context.initial_history()))
                self.assertEqual((result.outcome, result.http_status, result.sent), (outcome, status, b''))

    def test_cancel_kills_worker_and_unreachable_provider_is_not_dispatched(self):
        server, api = self.provider([[]])
        pending = api.start(request_body(context.initial_history()), response_bytes=1024, timeout=10, session=SESSION)
        deadline = time.time() + 5
        while not pending.sent and time.time() < deadline:
            pending.poll()
            time.sleep(.005)
        self.assertTrue(pending.sent)
        process = api.process
        pending.close()
        self.assertIsNotNone(process.poll())
        self.assertIsNone(api.process)
        server.close()
        _, other = self.provider([])
        other.endpoint = ('127.0.0.1', server.port, False)
        self.assertEqual(self.exchange(other, request_body(context.initial_history())).outcome, 'transport_unavailable')


@unittest.skipUnless(sys.platform == 'darwin', 'custom sandbox requires macOS')
class WebSocketRun(Account, unittest.TestCase):
    """The real worker and fake provider through the backend loop and its private evidence."""

    def run_backend(self, script, label, limits=None):
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        protected = root / 'protected'
        protected.write_text('protected fixture')
        identity = {'synthetic': True, 'upstream_commit': compile_run(config()).contract['upstream_commit'],
                    'files': {'/fixture/upstream/runtime.py': 'c' * 64},
                    'packages': {}, 'python_sha256': hashlib.sha256(Path(sys.executable).read_bytes()).hexdigest()}
        server, api = self.provider(script)
        settings = config()
        settings['learner']['limits'] = limits or {}
        backend = CustomBackend(sys.executable, [protected], transport=api)
        run = AutonomousRun(root / label, backend, runtime=Runtime(), policy_factory=Policy,
                            identity_provider=lambda: identity)
        try:
            result = execute(compile_run(settings), run)
        except RuntimeError as error:  # an unsuccessful learner end fails the run, as in Codex
            result = error
        return server, run, result, records(run.private / 'custom-transcript.jsonl')

    def test_run_sends_deltas_and_records_exact_messages(self):
        done = {'type': 'message', 'role': 'assistant', 'status': 'completed',
                'content': [{'type': 'output_text', 'text': 'done'}]}
        server, run, result, transcript = self.run_backend([
            [('send', completed('resp_1', CONTINUATION, call('a', 'printf one')))],
            [('send', completed('resp_2', call('b', 'printf two')))],
            [('send', completed('resp_3', done))]], 'delta')
        self.assertEqual(result['completion']['learner_stop_reason'], 'model_stopped')
        exchanges = [row for row in transcript if row['kind'] == 'model_exchange']
        self.assertEqual([row['incremental'] for row in exchanges], [False, True, True])
        self.assertEqual([row['connection'] for row in exchanges], ['opened', 'reused', 'reused'])
        sent = [base64.b64decode(row['sent_b64']) for row in exchanges]
        self.assertEqual([json.loads(raw) for raw in sent], [m for _, m in server.messages])
        self.assertEqual([m.get('previous_response_id') for _, m in server.messages], [None, 'resp_1', 'resp_2'])
        self.assertLess(len(sent[2]), len(sent[0]) + 2048)
        requests = [row for row in transcript if row['kind'] == 'model_request']
        self.assertGreater(requests[2]['request_bytes'], requests[0]['request_bytes'])
        self.assertNotIn(TOKEN.encode(), (run.private / 'custom-transcript.jsonl').read_bytes())
        launch = json.loads((run.private / 'learner-launch.json').read_text())
        self.assertEqual(server.handshakes[0]['session-id'], launch['session_id'])
        self.assertEqual(len(server.handshakes), 1)

    def test_disconnect_and_oversize_response_execute_no_tool(self):
        tool = call('forbidden', 'touch unexpectedly_executed')
        cases = [('response_limit', [('send', completed('resp_1', tool, padding='x' * 4000), 3)],
                  {'response_bytes': 1024}),
                 ('account_usage_limit', [('send', {'type': 'error', 'status': 429,
                  'error': {'code': 'subscription_sharing_usage_limit_exceeded'}})], {})]
        for index, (stop, actions, limits) in enumerate(cases):
            with self.subTest(stop=stop):
                server, run, result, transcript = self.run_backend([actions], f'stop{index}', limits)
                self.assertEqual((result['status'], result['completion']['learner_stop_reason']),
                                 ('completed_with_limitations', stop))
                self.assertFalse((run.private / 'frozen').exists())  # nothing was saved
                self.assertFalse((run.capsule / 'unexpectedly_executed').exists())
                self.assertEqual(len(server.messages), 1)
                self.assertFalse(any(row['kind'] == 'tool_started' for row in transcript))


@unittest.skipUnless(sys.platform == 'darwin', 'custom sandbox requires macOS')
class CodexRetries(Account, unittest.TestCase):
    """Codex 0.160 retry semantics through the real worker and backend loop."""

    run_backend = WebSocketRun.run_backend

    def test_retry_classification_and_delays_follow_codex(self):
        from jaxatari_harness.backends.custom.events import retry_delay, retry_kind
        from jaxatari_harness.backends.custom.transport import Exchange
        error = lambda **fields: Exchange('provider_error', context.wire({'type': 'error', **fields}) + b'\n')
        cases = [
            (Exchange('http_rejected', http_status=503), 'stream'),
            (Exchange('http_rejected', http_status=500), 'stream'),
            (Exchange('http_rejected', http_status=503, error_code='server_is_overloaded'), None),
            (Exchange('http_rejected', http_status=429), None),
            (Exchange('http_rejected', http_status=400), None),
            (Exchange('account_auth_rejected', http_status=401), None),
            (Exchange('transport_unavailable'), 'connection'),
            (Exchange('response_limit', b'x'), None),
            (Exchange('credential_echo'), None),
            (error(error={'code': 'websocket_connection_limit_reached'}), 'stream'),
            (error(error={'code': 'previous_response_not_found'}), 'stream'),
            (error(status=429, error={'type': 'usage_limit_reached'}), None),
            (error(status=502, error={'code': 'bad_gateway'}), 'stream'),
        ]
        for exchange, kind in cases:
            with self.subTest(exchange=exchange):
                self.assertEqual(retry_kind(exchange), kind)
        limited = error(error={'code': 'rate_limit_exceeded', 'message': 'Please try again in 1.5s.'})
        self.assertEqual(retry_kind(limited), 'stream')
        self.assertEqual(retry_delay(limited, 1), 1.5)
        self.assertTrue(0.18 <= retry_delay(Exchange('stream_interrupted'), 1) <= 0.22)
        self.assertTrue(1.44 <= retry_delay(Exchange('stream_interrupted'), 4) <= 1.76)

    def test_silently_dropped_idle_connection_retries_full_history_on_new_connection(self):
        tool = call('a', 'printf one')
        done = {'type': 'message', 'role': 'assistant', 'status': 'completed',
                'content': [{'type': 'output_text', 'text': 'done'}]}
        # Request 2 continues on the vanished connection, gets a reset, and is retried.
        server, run, result, transcript = self.run_backend([
            [('send', completed('resp_1', CONTINUATION, tool)), ('vanish',)],
            [('send', completed('resp_2', done))]], 'vanish')
        self.assertEqual(result['completion']['learner_stop_reason'], 'model_stopped')
        exchanges = [row for row in transcript if row['kind'] == 'model_exchange']
        self.assertEqual([(r['attempt'], r['try_number'], r['connection'], r['incremental']) for r in exchanges],
                         [(1, 1, 'opened', False), (2, 1, 'reused', True), (2, 2, 'opened', False)])
        self.assertIn(exchanges[1]['transport_outcome'], ('stream_interrupted', 'transport_uncertain'))
        retry = next(row for row in transcript if row['kind'] == 'model_retry')
        self.assertEqual((retry['attempt'], retry['after_try'], retry['retry_kind']), (2, 1, 'stream'))
        self.assertEqual(len(server.handshakes), 2)
        (_, first), (_, lost), (connection, again) = server.messages
        self.assertEqual(lost['previous_response_id'], 'resp_1')
        self.assertEqual(connection, 2)
        self.assertNotIn('previous_response_id', again)
        self.assertEqual(again['input'][:len(first['input'])], first['input'])
        self.assertEqual(len(again['input']), len(first['input']) + 3)
        self.assertEqual(sum(row['kind'] == 'tool_started' for row in transcript), 1)

    def test_dropped_stream_executes_no_tool_and_is_retried(self):
        tool = call('forbidden', 'touch unexpectedly_executed')
        done = {'type': 'message', 'role': 'assistant', 'status': 'completed',
                'content': [{'type': 'output_text', 'text': 'done'}]}
        server, run, result, transcript = self.run_backend([
            [('send', {'type': 'response.output_item.done', 'item': tool}), ('drop',)],
            [('send', completed('resp_1', done))]], 'drop')
        self.assertEqual(result['completion']['learner_stop_reason'], 'model_stopped')
        self.assertFalse((run.capsule / 'unexpectedly_executed').exists())
        self.assertEqual([m['input'] for _, m in server.messages][0], [m['input'] for _, m in server.messages][1])
        self.assertFalse(any(row['kind'] == 'tool_started' for row in transcript))

    def test_stalled_stream_times_out_and_retries(self):
        done = {'type': 'message', 'role': 'assistant', 'status': 'completed',
                'content': [{'type': 'output_text', 'text': 'done'}]}
        server, api = self.provider([[('send', {'type': 'response.created', 'response': {'id': 'r'}})],
                                     [('send', completed('resp_1', done))]])
        api.stream_idle = 0.3
        stalled = self.exchange(api, request_body(context.initial_history()))
        self.assertEqual(stalled.outcome, 'stream_idle_timeout')
        again = self.exchange(api, request_body(context.initial_history()))
        self.assertEqual((again.outcome, again.connection, again.incremental), ('terminal_response', 'opened', False))


CODEX = {'model': 'gpt-6.1-sol', 'reasoning_effort': 'low', 'learner_profile': 'codex-0.160'}


def codex_meta(**fields):
    return {'identity': metadata.new_identity('c' * 32, 'gpt-6.1-sol', 'low', 1_000), 'warmup_items': 2,
            'transport': 'websocket', **fields}


def codex_body(meta, history):
    return context.wire(context.request(CODEX, history, SESSION, meta['identity']))


class CodexMetadata(Account, unittest.TestCase):
    """Request metadata, warm-up, sticky token, HTTPS fallback and 401 recovery of the `codex-0.160` profile."""

    def exchange(self, api, body, meta=None):
        pending = api.start(body, response_bytes=None, timeout=10, session=SESSION, meta=meta)
        end = time.time() + 10
        while (result := pending.poll()) is None:
            self.assertLess(time.time(), end)
            time.sleep(.002)
        return result

    def test_warmup_metadata_headers_and_sticky_token(self):
        sticky = {'type': 'response.metadata', 'headers': {'X-Codex-Turn-State': 'sticky-token'}}
        server, api = self.provider([
            [('send', sticky), ('send', completed('resp_warm'))],
            [('send', completed('resp_1', CONTINUATION, call('a', 'printf one')))],
            [('send', completed('resp_2', call('b', 'printf two')))],
        ])
        meta, history = codex_meta(), context.initial_history()
        one = self.exchange(api, codex_body(meta, history), meta)
        self.assertEqual((one.outcome, one.connection, one.incremental, one.transport),
                         ('terminal_response', 'reused', True, 'websocket'))
        self.assertEqual(one.warmup['outcome'], 'completed')
        self.assertEqual(json.loads(one.warmup_sent), server.messages[0][1])
        warm, first = server.messages[0][1], server.messages[1][1]
        self.assertIs(warm['generate'], False)
        self.assertEqual(warm['input'], context.request(CODEX, [], SESSION)['input'])
        self.assertEqual(json.loads(warm['client_metadata']['x-codex-turn-metadata'])['request_kind'], 'prewarm')
        self.assertNotIn('turn_id', warm['client_metadata'])
        # The first request continues from the warm-up and carries the run's metadata and sticky token.
        self.assertEqual((first['previous_response_id'], first['input']), ('resp_warm', history))
        self.assertNotIn('generate', first)
        sent = first['client_metadata']
        self.assertEqual((sent['session_id'], sent['thread_id'], sent['x-codex-turn-state']),
                         (SESSION, SESSION, 'sticky-token'))
        self.assertEqual(sent['turn_id'], meta['identity']['turn_id'])
        self.assertEqual(json.loads(sent['x-codex-turn-metadata'])['request_kind'], 'turn')
        self.assertTrue(sent['x-codex-ws-stream-request-start-ms'].isdigit())
        handshake = server.handshakes[0]
        self.assertEqual((handshake['originator'], handshake['user-agent']),
                         (metadata.ORIGINATOR, metadata.USER_AGENT))
        self.assertNotIn('codex', handshake['originator'] + handshake['user-agent'])
        self.assertEqual([handshake[n] for n in ('session-id', 'thread-id', 'x-client-request-id')], [SESSION] * 3)
        self.assertEqual((handshake['x-codex-routing-hint'], handshake['x-codex-window-id']),
                         ('model=gpt-6.1-sol', SESSION + ':0'))
        self.assertEqual(handshake['openai-beta'], 'responses_websockets=2026-02-06')
        history += [CONTINUATION, call('a', 'printf one'), {'type': 'function_call_output', 'call_id': 'call_a',
                                                           'output': 'ok'}]
        two = self.exchange(api, codex_body(meta, history), meta)
        self.assertEqual((two.warmup, two.connection, two.incremental), (None, 'reused', True))
        later = server.messages[2][1]
        self.assertEqual((later['previous_response_id'], later['client_metadata']['x-codex-turn-state']),
                         ('resp_1', 'sticky-token'))
        self.assertEqual(len(server.handshakes), 1)

    def test_failed_warmup_does_not_end_the_run_and_resets_routing_state(self):
        sticky = {'type': 'response.metadata', 'headers': {'x-codex-turn-state': 'dropped-with-the-session'}}
        server, api = self.provider([[('send', sticky), ('drop',)], [('send', completed('resp_1', call('a', 'printf')))]])
        meta, history = codex_meta(), context.initial_history()
        one = self.exchange(api, codex_body(meta, history), meta)
        self.assertEqual((one.outcome, one.connection, one.incremental), ('terminal_response', 'opened', False))
        self.assertNotEqual(one.warmup['outcome'], 'completed')
        first = server.messages[1][1]
        self.assertEqual(len(server.handshakes), 2)
        self.assertNotIn('previous_response_id', first)
        self.assertEqual(first['input'], context.request(CODEX, history, SESSION)['input'])
        self.assertNotIn('x-codex-turn-state', first['client_metadata'])

    def test_turn_state_only_from_response_metadata_events(self):
        token = lambda event: metadata.turn_state(json.dumps(event).encode())
        self.assertEqual(token({'type': 'response.metadata', 'headers': {'X-CODEX-TURN-STATE': 'a'}}), 'a')
        self.assertIsNone(token({'type': 'response.created', 'headers': {'x-codex-turn-state': 'a'}}))
        self.assertIsNone(token({'type': 'response.metadata', 'headers': {'x-codex-turn-state': ''}}))

    def test_rejected_token_is_replaced_once_and_otherwise_stands(self):
        # Another process stores a newer token while this one is rejected: the request goes out again.
        def reject(headers):
            if headers['authorization'] == 'Bearer ' + TOKEN:
                self.save('synthetic-newer-token')
                return 401, {}
        server, api = self.provider([[('send', completed('resp_warm'))], [('send', completed('resp_1', call('a', 'x')))]],
                                    reject=reject)
        meta = codex_meta()
        result = self.exchange(api, codex_body(meta, context.initial_history()), meta)
        self.assertEqual(result.outcome, 'terminal_response')
        self.assertEqual(server.handshakes[-1]['authorization'], 'Bearer synthetic-newer-token')
        # Before the token's earliest refresh time SIWC allows no refresh: the 401 stands, once.
        self.save(TOKEN, refresh_in=600)
        server, api = self.provider([], reject=(401, {}))
        result = self.exchange(api, codex_body(meta, context.initial_history()), meta)
        self.assertEqual((result.outcome, result.http_status), ('account_auth_rejected', 401))
        self.assertEqual(len(server.handshakes), 2)  # the warm-up attempt and the request itself

    def test_https_transport_posts_the_full_request_and_streams_events(self):
        seen, tokens = [], iter(['route-token', None])
        done = completed('resp_h', call('a', 'x'))

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = self.rfile.read(int(self.headers['Content-Length']))
                seen.append((self.path, dict(self.headers), json.loads(body), body))
                self.send_response(200)
                self.send_header('Content-Type', 'text/event-stream')
                if (token := next(tokens)):
                    self.send_header('x-codex-turn-state', token)
                self.end_headers()
                for event in ({'type': 'response.created', 'response': {'id': 'resp_h'}}, done):
                    self.wfile.write(b'event: ' + event['type'].encode() + b'\ndata: ' + json.dumps(event).encode()
                                     + b'\n\n')

            def log_message(self, *_):
                pass

        server = HTTPServer(('127.0.0.1', 0), Handler)
        Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        api = ResponsesAPI('c' * 32, endpoint=('127.0.0.1', server.server_address[1], False), interpreter=sys.executable)
        self.addCleanup(api.close)
        meta, history = codex_meta(transport='https'), context.initial_history()
        body = codex_body(meta, history)
        one = self.exchange(api, body, meta)
        self.assertEqual((one.outcome, one.transport, one.incremental, one.warmup), ('terminal_response', 'https',
                                                                                      False, None))
        path, headers, sent, raw = seen[0]
        self.assertEqual((path, raw, one.sent), ('/v1/responses', body, body))
        self.assertEqual((headers['Authorization'], headers['Accept'], headers['originator']),
                         ('Bearer ' + TOKEN, 'text/event-stream', metadata.ORIGINATOR))
        self.assertTrue(sent['stream'] and sent['store'] is False)
        self.assertEqual([k for k in ('type', 'previous_response_id', 'generate') if k in sent], [])
        self.assertEqual(headers['session-id'], SESSION)
        self.assertNotIn('x-codex-turn-state', headers)
        self.assertEqual([json.loads(m)['type'] for m in one.payload.splitlines()],
                         ['response.created', 'response.completed'])
        self.exchange(api, body, meta)
        self.assertEqual(seen[1][1]['x-codex-turn-state'], 'route-token')  # issued by the first answer

    def https_provider(self, answer):
        """A loopback HTTPS-transport provider; `answer(authorization)` gives (status, events)."""
        seen = []

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers['Content-Length']))
                seen.append(self.headers['Authorization'])
                status, events = answer(self.headers['Authorization'])
                body = b''.join(b'data: ' + json.dumps(e).encode() + b'\n\n' for e in events) if status == 200 \
                    else json.dumps({'error': {'code': 'invalid_token'}}).encode()
                self.send_response(status)
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_):
                pass

        server = HTTPServer(('127.0.0.1', 0), Handler)
        Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        api = ResponsesAPI('c' * 32, endpoint=('127.0.0.1', server.server_address[1], False), interpreter=sys.executable)
        self.addCleanup(api.close)
        return seen, api

    def test_https_401_is_retried_once_with_a_renewed_token_and_both_attempts_are_recorded(self):
        def answer(authorization):
            if authorization == 'Bearer ' + TOKEN:
                self.save('synthetic-newer-token')  # another process stored a newer token meanwhile
                return 401, []
            return 200, [completed('resp_h', call('a', 'x'))]

        seen, api = self.https_provider(answer)
        meta = codex_meta(transport='https')
        body = codex_body(meta, context.initial_history())
        result = self.exchange(api, body, meta)
        self.assertEqual((result.outcome, result.transport, result.sent), ('terminal_response', 'https', body))
        self.assertEqual(seen, ['Bearer ' + TOKEN, 'Bearer synthetic-newer-token'])
        # The rejected attempt was transmitted too; it stays on record next to the final one.
        self.assertEqual(result.rejected_attempts, ({'transport': 'https', 'connection': 'opened',
                                                     'http_status': 401, 'sent_bytes': len(body)},))

    def test_https_401_without_a_permitted_refresh_stands_after_one_attempt(self):
        self.save(TOKEN, refresh_in=600)
        seen, api = self.https_provider(lambda authorization: (401, []))
        meta = codex_meta(transport='https')
        result = self.exchange(api, codex_body(meta, context.initial_history()), meta)
        self.assertEqual((result.outcome, result.http_status, result.transport, result.rejected_attempts),
                         ('account_auth_rejected', 401, 'https', ()))
        self.assertEqual(seen, ['Bearer ' + TOKEN])
