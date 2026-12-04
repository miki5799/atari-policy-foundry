"""ChatGPT plan usage Responses over one persistent WebSocket in a cancellable host process.

Contains code ported from OpenAI Codex 0.160.0 (`codex-rs`, Apache-2.0; see `LICENSE-codex` and
`NOTICE` in this directory), modified for this harness: the WebSocket connect
timeout, stream idle timeout, `generate: false` prewarm, sticky routing token, HTTPS fallback
and 401 recovery (`core/src/client.rs`, `core/src/session/startup_prewarm.rs`,
`codex-api/src/endpoint/responses_websocket.rs`, `model-provider-info`).
"""
from dataclasses import dataclass
import http.client
import json
import os
from pathlib import Path
import queue
import re
import socket
import subprocess
import sys
import threading
import time

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from jaxatari_harness.backends.radix.siwc import (
    AccountError, SETUP_REQUIREMENTS, access_token, account_home, authorized_connection,
)
from jaxatari_harness.backends.radix import chat, claude, metadata, wsclient
from jaxatari_harness.backends.radix.context import CHAT_API, CLAUDE_API, CODEX_ROUTE, GEMINI_API, endpoint_parts, endpoint_url, wire
from jaxatari_harness.backends.radix.events import STREAM_IDLE_SECONDS, provider_error, scan


HOST = 'api.openai.com'
PATH = '/v1/responses'
ENDPOINT = (HOST, 443, True)
BETA = 'responses_websockets=2026-02-06'
CLEAN_ENV = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8'}
HEADER_BYTES = 512
REQUEST_HEADER_BYTES = 8192  # a request frame's header line, with the run's request metadata
# `type`, `previous_response_id`, `generate`, the server's turn state and the start time around the logical request
WIRE_SLACK = 32 * 1024
# Codex 0.160's WebSocket connect timeout (`DEFAULT_WEBSOCKET_CONNECT_TIMEOUT_MS`): it bounds every
# connection handshake and the startup prewarm of the codex-0.160 profile. A timed-out connect is a
# connection failure and is retried as one.
CONNECT_SECONDS = 15
# From sending a request to its response headers. TUDA GPT buffers a whole response before its
# headers (3 December), so this bounds generation: L1 answers of 40,000 tokens take about 5 minutes.
HEADER_SECONDS = 600
CODE = re.compile(r'[A-Za-z0-9_.-]{1,64}')
IDLE_POLL = 0.5  # seconds between checks for server pings while no request is in flight


@dataclass(frozen=True)
class Exchange:
    """`payload` holds the received event messages, each terminated by a newline.
    `sent` is the exact message put on the wire (delta or full request)."""
    outcome: str
    payload: bytes = b''
    http_status: int | None = None
    sent: bytes = b''
    connection: str | None = None
    incremental: bool | None = None
    error_code: str | None = None  # `error.code` (or `type`) of a rejected handshake body
    transport: str | None = None  # 'websocket' or 'https' (the `codex-0.160` profile's fallback)
    warmup: dict | None = None  # outcome and seconds of the `generate: false` warm-up before this exchange
    warmup_sent: bytes = b''  # the warm-up message actually sent
    # Earlier attempts of this exchange that were transmitted and answered with 401 before the one
    # forced token renewal: transport, connection, HTTP status and size of what was sent.
    rejected_attempts: tuple = ()
    retry_after: float | None = None
    # Seconds from sending an HTTPS request to its first streamed event, and the longest pause
    # between two events (until the end or the idle timeout): what tells a slow stream from a hung one.
    first_event_seconds: float | None = None
    max_gap_seconds: float | None = None


def _account_runtime(home):
    from ..learner_runtime import python_identity
    interpreter = home / 'venv/bin/python'
    try:
        identity = python_identity(interpreter)
        probe = subprocess.check_output([str(interpreter), '-I', '-B', '-c',
            'import importlib.metadata as m,json,sys,jwt,cryptography,ssl; print(json.dumps({"prefix":sys.prefix,'
            '"packages":{name:m.version(name) for name in sys.argv[1:]},"ssl":ssl.OPENSSL_VERSION,'
            '"certificate_file":ssl.get_default_verify_paths().cafile}))', *SETUP_REQUIREMENTS],
            env=CLEAN_ENV, text=True, timeout=10, stderr=subprocess.DEVNULL)
        dependencies = json.loads(probe)
    except (OSError, ValueError, subprocess.SubprocessError):
        raise AccountError('SIWC needs its separate setup interpreter and pinned dependencies') from None
    if dependencies['prefix'] != str(home / 'venv') or dependencies['packages'] != SETUP_REQUIREMENTS:
        raise AccountError('SIWC setup interpreter or pinned dependencies changed')
    from ..learner_runtime import sha
    certificate = dependencies['certificate_file']
    if certificate is not None:
        dependencies['certificate_sha256'] = sha(certificate)
    return {'interpreter': identity, 'dependencies': dependencies}


def runtime_identity(contract, python, repository):
    from ..learner_runtime import python_identity, sha
    from ..sandbox_tools import SEATBELT
    if sys.platform != 'darwin':
        raise ValueError('Radix harness requires macOS Seatbelt')
    if contract.get('model_route') != CODEX_ROUTE:
        provider = contract['model_provider']
        if not os.environ.get(provider['env_key'], '').strip():
            raise ValueError('Missing required API key environment variable: ' + provider['env_key'])
        return {'python': python_identity(python), 'host_platform': os.uname().release,
                'seatbelt_sha256': sha(SEATBELT), 'endpoint': endpoint_url(provider['base_url'], provider.get('api')),
                'env_key': provider['env_key'], 'route': contract['model_route'], 'model': contract['model'],
                'reasoning_effort': contract['reasoning_effort']}
    home = account_home()
    if home.is_relative_to(repository):
        raise AccountError('SIWC credentials must be outside the Foundry installation')
    row = authorized_connection(home)
    return {'python': python_identity(python), 'account_runtime': _account_runtime(home),
            'registration': row['registration'], 'host_platform': os.uname().release,
            'seatbelt_sha256': sha(SEATBELT), 'endpoint': 'wss://' + HOST + PATH,
            'route': contract['model_route'], 'model': contract['model'],
            'reasoning_effort': contract['reasoning_effort']}


class HTTPSResponsesAPI:
    """HTTPS Responses worker authenticated with a host environment variable."""

    def __init__(self, *, base_url, env_key, interpreter, endpoint=None, api=None, service_tier='standard'):
        self.base_url = base_url
        self.env_key = env_key
        self.api = api or 'responses'
        self.service_tier = service_tier
        self.protected_path = None
        self.endpoint = endpoint or endpoint_parts(base_url, api)  # host, port, tls, path
        self.interpreter = Path(interpreter)
        self.process = None
        self.session = None
        self.stream_idle = STREAM_IDLE_SECONDS  # shortened only by tests

    def prepare(self):
        if not os.environ.get(self.env_key, '').strip():
            raise ValueError('Missing required API key environment variable: ' + self.env_key)

    def start(self, body, *, response_bytes, timeout, session, meta=None):
        if self.process is not None and (self.process.poll() is not None or self.session != session):
            self.close()
        if self.process is None:
            token = os.environ.get(self.env_key, '').strip()
            if not token:
                raise ValueError('Missing required API key environment variable: ' + self.env_key)
            host, port, tls, path = self.endpoint
            self.process = subprocess.Popen(
                [str(self.interpreter), '-I', '-B', str(Path(__file__).resolve()), '--https-env',
                 self.env_key, session, host, str(port), 'tls' if tls else 'plain', path, self.api, self.service_tier],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                env={**CLEAN_ENV, self.env_key: token}, close_fds=True)
            self.session = session
            for pipe in (self.process.stdin, self.process.stdout):
                os.set_blocking(pipe.fileno(), False)
        return PendingExchange(self, body, response_bytes, timeout, meta)

    def close(self):
        process, self.process = self.process, None
        if process is not None:
            process.kill()
            try:
                process.wait(timeout=5)
            finally:
                process.stdin.close()
                process.stdout.close()


class ResponsesAPI:
    """Owns one long-lived worker per run. The worker holds the connection and the access token."""

    def __init__(self, registration, *, endpoint=ENDPOINT, interpreter=None):
        self.registration = registration
        self.home = account_home()
        self.protected_path = self.home / 'connection.json'
        self.endpoint = endpoint  # host, port, TLS: overridden only by tests against a loopback server
        self.interpreter = interpreter or self.home / 'venv/bin/python'
        self.process = None
        self.session = None
        self.stream_idle = STREAM_IDLE_SECONDS  # shortened only by tests

    def prepare(self):
        authorized_connection(self.home, self.registration)

    def start(self, body, *, response_bytes, timeout, session, meta=None):
        if self.process is not None and (self.process.poll() is not None or self.session != session):
            self.close()
        if self.process is None:
            host, port, tls = self.endpoint
            self.process = subprocess.Popen(
                [str(self.interpreter), '-I', '-B', str(Path(__file__).resolve()), str(self.home),
                 self.registration, session, host, str(port), 'tls' if tls else 'plain'],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                env=CLEAN_ENV, close_fds=True)
            self.session = session
            for pipe in (self.process.stdin, self.process.stdout):
                os.set_blocking(pipe.fileno(), False)
        return PendingExchange(self, body, response_bytes, timeout, meta)

    def close(self):
        process, self.process = self.process, None
        if process is not None:
            process.kill()
            try:
                process.wait(timeout=5)
            finally:
                process.stdin.close()
                process.stdout.close()


class PendingExchange:
    """One request/response on the worker pipes, advanced by non-blocking polls.

    A `dispatch` frame attests that the request is about to go on the wire, so a worker that
    stops after it leaves the provider's acceptance uncertain. At most one attempt is open at a
    time: after Codex's 401 recovery the worker first closes the rejected attempt with a
    `rejected` frame, and its token renewal may then dispatch the request once more."""

    def __init__(self, api, body, response_bytes, timeout, meta=None):
        self.api, self.process = api, api.process
        header = json.dumps({'length': len(body), 'response_bytes': response_bytes, 'meta': meta,
                             'timeout': max(0.001, timeout), 'stream_idle': api.stream_idle}).encode() + b'\n'
        self.frame, self.written = header + body, 0
        self.raw = bytearray()
        self.sent_limit = len(body) + WIRE_SLACK
        self.response_bytes = response_bytes  # None: no limit on the received events
        self.dispatch = None
        self.sent = b''
        self.warmup = self.warmup_sent = None
        self.renewed = False
        self.rejected = []

    def _protocol_error(self):
        self.close()
        return Exchange('transport_protocol_error', sent=self.sent)

    def _frames(self):
        """Parse worker frames: a header line, then a binary body of the declared length."""
        while True:
            end = self.raw.find(b'\n')
            if end < 0:
                return 'more' if len(self.raw) < HEADER_BYTES else 'bad'
            try:
                header = json.loads(self.raw[:end])
                size = header['sent_length' if header['frame'] == 'dispatch' else 'length']
                limit = self.response_bytes if header['frame'] == 'result' else self.sent_limit
                if (header['frame'] not in ('dispatch', 'rejected', 'result', 'warmup') or type(size) is not int or size < 0
                        or limit is not None and size > limit):
                    return 'bad'
            except (ValueError, KeyError, TypeError):
                return 'bad'
            if len(self.raw) < end + 1 + size:
                return 'more'
            body = bytes(self.raw[end + 1:end + 1 + size])
            del self.raw[:end + 1 + size]
            if header['frame'] == 'warmup':
                if self.warmup is not None or self.dispatch is not None or not isinstance(header.get('outcome'), str) \
                        or len(header['outcome']) > 64 or type(header.get('seconds')) not in (int, float):
                    return 'bad'
                self.warmup, self.warmup_sent = {'outcome': header['outcome'], 'seconds': header['seconds']}, body
                continue
            if header['frame'] == 'dispatch':
                if (self.dispatch is not None or header.get('connection') not in ('opened', 'reused')
                        or header.get('transport') not in ('websocket', 'https', 'gemini-interactions')):
                    return 'bad'
                self.dispatch, self.sent = header, body
                continue
            if header['frame'] == 'rejected':
                # Closes the open attempt after a 401; a WebSocket handshake 401 had none.
                if self.renewed or size != 0 or header.get('http_status') != 401:
                    return 'bad'
                self.renewed = True
                if self.dispatch is not None:
                    self.rejected.append({'transport': self.dispatch['transport'],
                                          'connection': self.dispatch['connection'],
                                          'http_status': 401, 'sent_bytes': len(self.sent)})
                self.dispatch, self.sent = None, b''
                continue
            if self.raw or not isinstance(header.get('outcome'), str):
                return 'bad'
            code = header.get('error_code')
            if code is not None and (not isinstance(code, str) or not CODE.fullmatch(code)):
                return 'bad'
            timing = [header.get('retry_after'), header.get('first_event_seconds'), header.get('max_gap_seconds')]
            if any(value is not None and (type(value) not in (int, float) or value < 0) for value in timing):
                return 'bad'
            self.result = Exchange(header['outcome'], body, header.get('http_status'), self.sent,
                                   (self.dispatch or {}).get('connection'), (self.dispatch or {}).get('incremental'),
                                   code, (self.dispatch or {}).get('transport'), self.warmup, self.warmup_sent or b'',
                                   tuple(self.rejected), *timing)
            return 'done'

    def poll(self):
        process = self.process
        if self.written < len(self.frame):
            try:
                self.written += os.write(process.stdin.fileno(), memoryview(self.frame)[self.written:])
            except BlockingIOError:
                pass
            except BrokenPipeError:
                self.written = len(self.frame)
        try:
            block = os.read(process.stdout.fileno(), 65536)
        except BlockingIOError:
            return None
        if not block:
            # A worker that stops after dispatch cannot say whether the provider accepted the request.
            self.close()
            return Exchange('transport_uncertain' if self.dispatch else 'transport_protocol_error', sent=self.sent)
        self.raw.extend(block)
        if self.response_bytes is not None and len(self.raw) > self.sent_limit + self.response_bytes + 4 * HEADER_BYTES:
            return self._protocol_error()
        state = self._frames()
        if state == 'bad':
            return self._protocol_error()
        return self.result if state == 'done' else None

    def close(self):
        """Cancelling a request ends the worker and with it the connection."""
        if self.api.process is self.process:
            self.api.close()


def _retry_after(value):
    if not value:
        return None
    try:
        seconds = float(value.strip())
    except ValueError:
        return None
    return seconds if 0 <= seconds <= 3600 else None


def _rejected(error, *, retry_after=None):
    outcome = 'account_auth_rejected' if error.status in (401, 403) else 'http_rejected'
    code = None
    try:
        detail = json.loads(error.body)
    except ValueError:
        detail = None
    if isinstance(detail, dict):
        if error.status in (400, 401, 403, 429, 503):
            outcome = provider_error(detail, outcome)
        found = detail.get('error')
        if isinstance(found, dict):
            found = found.get('code') or found.get('type')
        code = found if isinstance(found, str) and CODE.fullmatch(found) else None
    return Exchange(outcome, http_status=error.status, error_code=code, retry_after=retry_after)


class _Link:
    """The worker's connection plus what the provider last completed on it, and the run's
    sticky-routing token (`x-codex-turn-state`, `codex-0.160` profile only)."""

    def __init__(self, endpoint, session):
        self.endpoint, self.session = endpoint, session
        self.connection = self.token = self.last = self.turn_state = None
        self.warmed = False

    def drop(self):
        connection, self.connection, self.last = self.connection, None, None
        if connection is not None:
            connection.close()

    def connect(self, token, deadline, meta=None, kind='turn'):
        host, port, tls = self.endpoint
        headers = {'Authorization': 'Bearer ' + token, 'OpenAI-Beta': BETA, 'session-id': self.session}
        if meta is not None:
            headers.update(metadata.headers(meta['identity'], self.session, kind))
        self.connection = wsclient.Connection(host, port, tls, PATH, headers, deadline)
        self.token = token
        if meta is not None:
            self.keep_turn_state(self.connection.response_headers.get(metadata.TURN_STATE))

    def keep_turn_state(self, value):
        """Codex's per-turn `OnceLock`: the first token the server issues stays for the run."""
        if value and self.turn_state is None and len(value) <= metadata.TURN_STATE_BYTES:
            self.turn_state = value

    def message(self, request, kind='turn', *, items=None, generate=None):
        """Codex-style continuation: only the new items when this connection's last
        completed response and every non-input field still match, else the full request.
        `client_metadata` is not compared, as in Codex; the worker adds the server's
        turn state and the request start time to it."""
        items = request['input'] if items is None else items
        fields = {name: value for name, value in request.items() if name not in ('input', 'client_metadata')}
        last, delta = self.last, None
        if last is not None and last['fields'] == fields:
            known = len(last['input']) + len(last['output'])
            if (len(items) > known and items[:len(last['input'])] == last['input']
                    and items[len(last['input']):known] == last['output']):
                delta = items[known:]
        message = {'type': 'response.create', **fields, 'input': items if delta is None else delta}
        if 'client_metadata' in request:
            sent = dict(request['client_metadata'])
            if self.turn_state is not None:
                sent[metadata.TURN_STATE] = self.turn_state
            sent['x-codex-ws-stream-request-start-ms'] = str(int(time.time() * 1000))
            message['client_metadata'] = sent
        if generate is False:
            message['generate'] = False
        if delta is not None:
            message['previous_response_id'] = last['id']
        return wire(message), delta is not None, fields, items


def _read(link, token, deadline, response_bytes, stream_idle, events):
    """Receive one response's event messages into `events` until a terminal event:
    (outcome, response). Codex's 300 s stream idle timeout applies to every message."""
    outcome, response = 'stream_interrupted', None
    try:
        while True:
            idle = time.monotonic() + stream_idle
            try:
                data = link.connection.message(None if response_bytes is None else response_bytes - len(events) - 1,
                                              min(deadline, idle))
            except socket.timeout:
                if idle < deadline and time.monotonic() >= idle:
                    return 'stream_idle_timeout', None
                raise
            if b'\n' in data:
                return 'invalid_stream', None
            if token.encode() in data:
                return 'credential_echo', None
            events += data + b'\n'
            link.keep_turn_state(metadata.turn_state(data))
            stream = scan(data)
            if stream is not None:
                return stream.outcome, stream.response
    except wsclient.MessageLimit:
        outcome = 'response_limit'
    except wsclient.Closed:
        outcome = 'stream_interrupted'
    except wsclient.ProtocolError:
        outcome = 'invalid_stream'
    except OSError:
        # The host cannot know whether the provider accepted or charged this request.
        outcome = 'transport_uncertain'
    return outcome, response


def _completed(response):
    identifier = response.get('id') if response is not None else None
    return (response is not None and response.get('status') == 'completed' and isinstance(identifier, str)
            and re.fullmatch(r'[A-Za-z0-9_-]{1,128}', identifier) is not None
            and isinstance(response.get('output'), list))


def _warmup(link, token, request, meta, deadline, emit):
    """Codex's `generate: false` prewarm (`client.rs` `prewarm_websocket`, `session/startup_prewarm.rs`):
    a `response.create` with the request's fixed prefix and no generation, sent once before the
    first request and awaited, so the first request continues from its response. It is one attempt
    bounded by the WebSocket connect timeout; a failure discards the connection and the run's
    routing state, and the first request then connects on its own."""
    started = time.monotonic()
    limit = min(deadline, started + CONNECT_SECONDS)
    prefix = request['input'][:meta['warmup_items']]
    sent = b''
    outcome = 'failed'
    try:
        link.connect(token, limit, meta, 'prewarm')
        warm = {**request, 'client_metadata': metadata.client_metadata(meta['identity'], link.session, 'prewarm')}
        sent, _, fields, items = link.message(warm, items=prefix, generate=False)
        link.connection.send_text(sent, limit)
        events = bytearray()
        outcome, response = _read(link, token, limit, None, STREAM_IDLE_SECONDS, events)
        if outcome == 'terminal_response' and _completed(response):
            link.last = {'fields': fields, 'input': items, 'output': response['output'], 'id': response['id']}
            outcome = 'completed'
        elif outcome == 'terminal_response':
            outcome = 'not_completed'
    except wsclient.Rejected as error:
        outcome = 'rejected_%d' % error.status
    except (OSError, wsclient.ProtocolError):
        outcome = 'transport_error'
    if outcome != 'completed':
        link.drop()
        link.turn_state = None
    emit({'frame': 'warmup', 'outcome': outcome, 'seconds': round(time.monotonic() - started, 2),
          'length': len(sent)}, sent)


def _roundtrip(link, token, body, response_bytes, deadline, emit, stream_idle=STREAM_IDLE_SECONDS, meta=None):
    if meta is not None and meta.get('transport') == 'https':
        return _https(link, token, body, response_bytes, deadline, emit, stream_idle, meta)
    try:
        request = json.loads(body)
    except ValueError:
        return Exchange('transport_protocol_error')
    if meta is not None and not link.warmed:
        link.warmed = True
        _warmup(link, token, request, meta, deadline, emit)
    connection = link.connection
    if connection is not None and (link.token != token or not connection.alive()):
        link.drop()
    opened = link.connection is None
    if opened:
        limit = deadline if meta is None else min(deadline, time.monotonic() + CONNECT_SECONDS)
        try:
            link.connect(token, limit, meta)
        except wsclient.Rejected as error:
            return _rejected(error)
        except (OSError, wsclient.ProtocolError):
            return Exchange('transport_unavailable')
    try:
        message, incremental, fields, items = link.message(request)
    except (ValueError, KeyError, TypeError):
        return Exchange('transport_protocol_error')
    emit({'frame': 'dispatch', 'sent_length': len(message), 'connection': 'opened' if opened else 'reused',
          'incremental': incremental, 'transport': 'websocket'}, message)
    events = bytearray()
    outcome, response = 'stream_interrupted', None
    try:
        link.connection.send_text(message, deadline)
    except OSError:
        outcome = 'transport_uncertain'
    else:
        outcome, response = _read(link, token, deadline, response_bytes, stream_idle, events)
    if outcome == 'credential_echo':
        link.drop()
        return Exchange('credential_echo')
    if outcome == 'terminal_response' and _completed(response):
        link.last = {'fields': fields, 'input': items, 'output': response['output'], 'id': response['id']}
    else:
        link.drop()  # nothing but a completed response may be continued
    return Exchange(outcome, bytes(events))


def _https(link, token, body, response_bytes, deadline, emit, stream_idle, meta, *, path=PATH, translate=None):
    """HTTPS POST (`stream: true`) answered by an SSE stream.
    Used both for Codex's HTTPS fallback and directly by generic HTTPS Responses providers. With
    `translate` (the module `claude.py` or `chat.py`), the body is sent in that API's form and the
    stream (Claude's; not Chat Completions' per-token chunks) is recorded, followed by the terminal
    Responses event assembled from it."""
    link.drop()
    host, port, tls = link.endpoint
    headers = {'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json',
               'Accept': 'text/event-stream'}
    assembled, waited = None, HEADER_SECONDS
    if translate is not None:
        try:
            body = wire(translate.request(json.loads(body)))
        except (ValueError, KeyError, TypeError):
            return Exchange('transport_protocol_error')
        headers, assembled = translate.headers(token), translate.Stream()
        waited = getattr(translate, 'HEADER_SECONDS', HEADER_SECONDS)
        stream_idle = min(stream_idle, getattr(translate, 'IDLE_SECONDS', stream_idle))
    if meta is not None:
        headers.update(metadata.headers(meta['identity'], link.session, 'turn'))
        if link.turn_state is not None:
            headers[metadata.TURN_STATE] = link.turn_state
    # Connecting and sending wait at most as long as the headers may take: after a network outage a
    # connection that stalls before the request is sent otherwise waits until the deadline (4 December).
    connection = (http.client.HTTPSConnection if tls else http.client.HTTPConnection)(
        host, port, timeout=max(0.001, min(deadline - time.monotonic(), waited)))
    try:
        connection.connect()
    except OSError:
        connection.close()
        return Exchange('transport_unavailable')
    sock = connection.sock  # `getresponse` detaches it from a connection that will close
    emit({'frame': 'dispatch', 'sent_length': len(body), 'connection': 'opened', 'incremental': False,
          'transport': 'https'}, body)
    events = bytearray()
    outcome = 'stream_interrupted'
    sent = first = last = None
    gap = 0.0
    try:
        connection.request('POST', path, body, headers)
        sent = time.monotonic()
        # A provider that accepts the request but never answers (TUDA GPT, 2 December) is retried after HEADER_SECONDS
        sock.settimeout(max(0.001, min(deadline - time.monotonic(), waited)))
        try:
            answer = connection.getresponse()
        except socket.timeout:
            if time.monotonic() < deadline:
                return Exchange('stream_idle_timeout', max_gap_seconds=round(time.monotonic() - sent, 3))
            raise
        if answer.status != 200:
            return _rejected(wsclient.Rejected(answer.status, answer.read(16384)),
                             retry_after=_retry_after(answer.getheader('Retry-After')))
        if meta is not None:
            link.keep_turn_state(answer.getheader(metadata.TURN_STATE))
        pending = []
        while True:
            idle = time.monotonic() + stream_idle
            sock.settimeout(max(0.001, min(deadline, idle) - time.monotonic()))
            try:
                line = answer.readline()
            except socket.timeout:
                if idle < deadline and time.monotonic() >= idle:
                    outcome = 'stream_idle_timeout'
                    break
                raise
            if not line:
                break
            line = line.rstrip(b'\r\n')
            if line.startswith(b'data:'):
                now = time.monotonic()
                first = now - sent if first is None else first
                gap, last = max(gap, now - (last or now)), now
                pending.append(line[5:].lstrip(b' '))
            if line or not pending:
                continue
            data, pending = b'\n'.join(pending), []
            if data == b'[DONE]' and translate is not chat:  # Chat Completions ends with it
                break
            if b'\n' in data:
                outcome = 'invalid_stream'
                break
            if token.encode() in data:
                return Exchange('credential_echo')
            if response_bytes is not None and len(events) + len(data) + 1 > response_bytes:
                outcome = 'response_limit'
                break
            if translate is not chat:  # a chat chunk per token would fill the transcript; its answer is kept
                events += data + b'\n'
            if assembled is not None:
                try:
                    terminal = assembled.feed(data)
                except (ValueError, KeyError, TypeError, AttributeError):
                    outcome = 'invalid_stream'
                    break
                if terminal is None:
                    continue
                if token.encode() in terminal:  # assembled from deltas the check above saw only in parts
                    return Exchange('credential_echo')
                if terminal is not data:  # the provider's own `error` event is already recorded
                    events += terminal + b'\n'
                data = terminal
            stream = scan(data)
            if stream is not None:
                outcome = stream.outcome
                break
    except wsclient.Rejected as error:
        return _rejected(error)
    except (http.client.HTTPException, OSError):
        outcome = 'transport_uncertain'
    finally:
        connection.close()
    if sent is not None and outcome != 'terminal_response':  # the pause the stream ended in counts too
        gap = max(gap, time.monotonic() - (last or sent))
    return Exchange(outcome, bytes(events), first_event_seconds=None if first is None else round(first, 3),
                    max_gap_seconds=None if sent is None else round(gap, 3))


GEMINI_REQUEST_SECONDS = 1800  # one unstreamed Interactions call (Flex targets 1-15 min); a hung call is retried after it


def _gemini(link, token, body, response_bytes, deadline, emit, path, service_tier):
    """One Interactions call (`gemini.py`), answered as Responses event messages."""
    from jaxatari_harness.backends.radix import gemini
    host, port, tls = link.endpoint
    try:
        body_dict = json.loads(body)
        payload = gemini.request(body_dict, service_tier, previous=link.last)
        sent = wire(payload)
    except (ValueError, KeyError, TypeError):
        link.last = None
        return Exchange('transport_protocol_error')
    incremental = 'previous_interaction_id' in payload
    deadline = min(deadline, time.monotonic() + GEMINI_REQUEST_SECONDS)
    connection = (http.client.HTTPSConnection if tls else http.client.HTTPConnection)(
        host, port, timeout=max(0.001, deadline - time.monotonic()))
    try:
        connection.connect()
    except OSError:
        connection.close()
        return Exchange('transport_unavailable')
    emit({'frame': 'dispatch', 'sent_length': len(sent), 'connection': 'opened', 'incremental': incremental,
          'transport': 'gemini-interactions'}, sent)
    try:
        connection.request('POST', path, sent, {'x-goog-api-key': token, 'Content-Type': 'application/json'})
        answer = connection.getresponse()
        data = answer.read(None if response_bytes is None else response_bytes + 1)
        if answer.status == 402:  # prepaid credits used up: every later request fails the same way
            link.last = None
            return Exchange('http_rejected', http_status=402, error_code='credit_balance_exhausted')
        if answer.status != 200:
            if answer.status not in (429, 503):
                link.last = None
            retry_after = _retry_after(answer.getheader('Retry-After'))
            if incremental and answer.status == 400 and b'interaction' in data[:16384].lower():
                return Exchange('http_rejected', http_status=400, error_code='previous_response_not_found',
                                retry_after=retry_after)
            return _rejected(wsclient.Rejected(answer.status, data[:16384]), retry_after=retry_after)
    except socket.timeout:
        link.last = None
        return Exchange('stream_idle_timeout')
    except (http.client.HTTPException, OSError):
        link.last = None
        return Exchange('transport_uncertain')
    finally:
        connection.close()
    if token.encode() in data:
        link.last = None
        return Exchange('credential_echo')
    try:
        interaction = json.loads(data)
        events, output = gemini.parse(interaction)
    except (ValueError, TypeError, AttributeError):
        link.last = None
        return Exchange('invalid_stream', data[:16384])
    if response_bytes is not None and len(events) > response_bytes:
        link.last = None
        return Exchange('response_limit')
    interaction_id = interaction.get('id') if isinstance(interaction, dict) else None
    if output is not None and isinstance(interaction_id, str) and interaction_id:
        fields = {k: v for k, v in body_dict.items() if k not in ('input', 'client_metadata')}
        link.last = {'id': interaction_id, 'fields': fields, 'input': body_dict['input'], 'output': output}
    else:
        link.last = None
    return Exchange('terminal_response', events)


def _requests(stdin, inbox):
    """Reader thread: framed requests from the host, then None at end or on bad framing."""
    try:
        while True:
            line = stdin.readline(REQUEST_HEADER_BYTES + 1)
            if not line.endswith(b'\n') or len(line) > REQUEST_HEADER_BYTES:
                return
            request = json.loads(line)
            body = stdin.read(request['length'])
            if len(body) != request['length']:
                return
            inbox.put((request, body))
    except (OSError, ValueError, KeyError, TypeError):
        return
    finally:
        inbox.put(None)


def _idle(link):
    """Between requests (the learner's tool calls), answer server pings so the connection
    and its continuation survive; drop it once the peer closes or sends anything else."""
    if link.connection is not None and not link.connection.alive():
        link.drop()


def _worker():
    if sys.argv[1] == '--https-env':
        env_key, session, host, port, mode, path = sys.argv[2:8]
        api = sys.argv[8] if len(sys.argv) > 8 else 'responses'
        service_tier = sys.argv[9] if len(sys.argv) > 9 else 'standard'
        https_env = True
    else:
        home, registration, session, host, port, mode = sys.argv[1:7]
        path, https_env = PATH, False
    link = _Link((host, int(port), mode == 'tls'), session)
    if mode != 'tls' and host != '127.0.0.1':
        return
    stdout = sys.stdout.buffer
    inbox = queue.Queue()
    threading.Thread(target=_requests, args=(sys.stdin.buffer, inbox), daemon=True).start()

    def emit(header, payload=b''):
        stdout.write(json.dumps(header).encode() + b'\n' + payload)
        stdout.flush()

    try:
        while True:
            try:
                received = inbox.get(timeout=IDLE_POLL)
            except queue.Empty:
                _idle(link)
                continue
            if received is None:
                return
            request, body = received
            deadline = time.monotonic() + request['timeout']
            meta = request.get('meta')
            if https_env:
                token = os.environ.get(env_key, '').strip()
                if not token:
                    result = Exchange('account_access_unavailable')
                elif time.monotonic() >= deadline:
                    result = Exchange('not_dispatched')
                elif api == GEMINI_API:
                    result = _gemini(link, token, body, request['response_bytes'], deadline, emit, path, service_tier)
                else:
                    idle = request.get('stream_idle', STREAM_IDLE_SECONDS)
                    idle = idle if type(idle) in (int, float) and 0 < idle <= STREAM_IDLE_SECONDS else STREAM_IDLE_SECONDS
                    result = _https(link, token, body, request['response_bytes'], deadline, emit, idle, None, path=path,
                                    translate={CLAUDE_API: claude, CHAT_API: chat}.get(api))
            else:
                try:
                    token = access_token(Path(home), registration, timeout=request['timeout'])
                except (AccountError, OSError, ImportError):
                    result = Exchange('account_access_unavailable')
                else:
                    if time.monotonic() >= deadline:
                        result = Exchange('not_dispatched')
                    else:
                        idle = request.get('stream_idle', STREAM_IDLE_SECONDS)
                        idle = idle if type(idle) in (int, float) and 0 < idle <= STREAM_IDLE_SECONDS else STREAM_IDLE_SECONDS
                        result = _roundtrip(link, token, body, request['response_bytes'], deadline, emit, idle, meta)
                        if meta is not None and result.outcome == 'account_auth_rejected' and result.http_status == 401:
                            # Codex's 401 recovery: one forced token refresh, then the request again.
                            # SIWC permits a refresh only from the token's `earliest_refresh_at`;
                            # before it the rejection stands.
                            try:
                                renewed = access_token(Path(home), registration, timeout=request['timeout'],
                                                       rejected=token)
                            except (AccountError, OSError, ImportError):
                                renewed = None
                            if renewed is not None and renewed != token and time.monotonic() < deadline:
                                emit({'frame': 'rejected', 'http_status': 401, 'length': 0})
                                result = _roundtrip(link, renewed, body, request['response_bytes'], deadline, emit,
                                                    idle, meta)
                    if result.outcome != 'terminal_response':
                        link.drop()
            emit({'frame': 'result', 'outcome': result.outcome, 'http_status': result.http_status,
                  'error_code': result.error_code, 'retry_after': result.retry_after,
                  'first_event_seconds': result.first_event_seconds, 'max_gap_seconds': result.max_gap_seconds,
                  'length': len(result.payload)}, result.payload)
    finally:
        link.drop()


if __name__ == '__main__':
    _worker()
