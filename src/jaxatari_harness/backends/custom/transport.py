"""ChatGPT plan usage Responses over one persistent WebSocket in a cancellable host process."""
from dataclasses import dataclass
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
from jaxatari_harness.backends.custom.siwc import (
    AccountError, SETUP_REQUIREMENTS, access_token, account_home, authorized_connection,
)
from jaxatari_harness.backends.custom import wsclient
from jaxatari_harness.backends.custom.context import wire
from jaxatari_harness.backends.custom.events import STREAM_IDLE_SECONDS, provider_error, scan


HOST = 'api.openai.com'
PATH = '/v1/responses'
ENDPOINT = (HOST, 443, True)
BETA = 'responses_websockets=2026-02-06'
CLEAN_ENV = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8'}
HEADER_BYTES = 512
WIRE_SLACK = 512  # `type`, `previous_response_id` and framing around the logical request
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
        raise ValueError('Custom learner requires macOS Seatbelt')
    home = account_home()
    if home.is_relative_to(repository):
        raise AccountError('SIWC credentials must be outside the Foundry installation')
    row = authorized_connection(home)
    return {'python': python_identity(python), 'account_runtime': _account_runtime(home),
            'registration': row['registration'], 'host_platform': os.uname().release,
            'seatbelt_sha256': sha(SEATBELT), 'endpoint': 'wss://' + HOST + PATH,
            'route': contract['model_route'], 'model': contract['model'],
            'reasoning_effort': contract['reasoning_effort']}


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

    def start(self, body, *, response_bytes, timeout, session):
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
        return PendingExchange(self, body, response_bytes, timeout)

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
    """One request/response on the worker pipes, advanced by non-blocking polls."""

    def __init__(self, api, body, response_bytes, timeout):
        self.api, self.process = api, api.process
        header = json.dumps({'length': len(body), 'response_bytes': response_bytes,
                             'timeout': max(0.001, timeout), 'stream_idle': api.stream_idle}).encode() + b'\n'
        self.frame, self.written = header + body, 0
        self.raw = bytearray()
        self.sent_limit = len(body) + WIRE_SLACK
        self.response_bytes = response_bytes  # None: no limit on the received events
        self.dispatch = None
        self.sent = b''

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
                limit = self.sent_limit if header['frame'] == 'dispatch' else self.response_bytes
                if (header['frame'] not in ('dispatch', 'result') or type(size) is not int or size < 0
                        or limit is not None and size > limit):
                    return 'bad'
            except (ValueError, KeyError, TypeError):
                return 'bad'
            if len(self.raw) < end + 1 + size:
                return 'more'
            body = bytes(self.raw[end + 1:end + 1 + size])
            del self.raw[:end + 1 + size]
            if header['frame'] == 'dispatch':
                if self.dispatch is not None or header.get('connection') not in ('opened', 'reused'):
                    return 'bad'
                self.dispatch, self.sent = header, body
                continue
            if self.raw or not isinstance(header.get('outcome'), str):
                return 'bad'
            code = header.get('error_code')
            if code is not None and (not isinstance(code, str) or not CODE.fullmatch(code)):
                return 'bad'
            self.result = Exchange(header['outcome'], body, header.get('http_status'), self.sent,
                                   (self.dispatch or {}).get('connection'), (self.dispatch or {}).get('incremental'),
                                   code)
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


def _rejected(error):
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
    return Exchange(outcome, http_status=error.status, error_code=code)


class _Link:
    """The worker's connection plus what the provider last completed on it."""

    def __init__(self, endpoint, session):
        self.endpoint, self.session = endpoint, session
        self.connection = self.token = self.last = None

    def drop(self):
        connection, self.connection, self.last = self.connection, None, None
        if connection is not None:
            connection.close()

    def connect(self, token, deadline):
        host, port, tls = self.endpoint
        self.connection = wsclient.Connection(host, port, tls, PATH, {
            'Authorization': 'Bearer ' + token, 'OpenAI-Beta': BETA, 'session-id': self.session}, deadline)
        self.token = token

    def message(self, request):
        """Codex-style continuation: only the new items when this connection's last
        completed response and every non-input field still match, else the full request."""
        items = request['input']
        fields = {name: value for name, value in request.items() if name != 'input'}
        last, delta = self.last, None
        if last is not None and last['fields'] == fields:
            known = len(last['input']) + len(last['output'])
            if (len(items) > known and items[:len(last['input'])] == last['input']
                    and items[len(last['input']):known] == last['output']):
                delta = items[known:]
        message = {'type': 'response.create', **{n: v for n, v in request.items() if n != 'input'},
                   'input': items if delta is None else delta}
        if delta is not None:
            message['previous_response_id'] = last['id']
        return wire(message), delta is not None, fields, items


def _roundtrip(link, token, body, response_bytes, deadline, emit, stream_idle=STREAM_IDLE_SECONDS):
    connection = link.connection
    if connection is not None and (link.token != token or not connection.alive()):
        link.drop()
    opened = link.connection is None
    if opened:
        try:
            link.connect(token, deadline)
        except wsclient.Rejected as error:
            return _rejected(error)
        except (OSError, wsclient.ProtocolError):
            return Exchange('transport_unavailable')
    try:
        message, incremental, fields, items = link.message(json.loads(body))
    except (ValueError, KeyError, TypeError):
        return Exchange('transport_protocol_error')
    emit({'frame': 'dispatch', 'sent_length': len(message), 'connection': 'opened' if opened else 'reused',
          'incremental': incremental}, message)
    events = bytearray()
    outcome, response = 'stream_interrupted', None
    try:
        link.connection.send_text(message, deadline)
        while True:
            # Codex's stream idle timeout: no event for 300 s is a retryable stream error.
            idle = time.monotonic() + stream_idle
            try:
                data = link.connection.message(None if response_bytes is None else response_bytes - len(events) - 1,
                                              min(deadline, idle))
            except socket.timeout:
                if idle < deadline and time.monotonic() >= idle:
                    outcome = 'stream_idle_timeout'
                    break
                raise
            if b'\n' in data:
                outcome = 'invalid_stream'
                break
            if token.encode() in data:
                link.drop()
                return Exchange('credential_echo')
            events += data + b'\n'
            stream = scan(data)
            if stream is not None:
                outcome, response = stream.outcome, stream.response
                break
    except wsclient.MessageLimit:
        outcome = 'response_limit'
    except wsclient.Closed:
        outcome = 'stream_interrupted'
    except wsclient.ProtocolError:
        outcome = 'invalid_stream'
    except OSError:
        # The host cannot know whether the provider accepted or charged this request.
        outcome = 'transport_uncertain'
    identifier = response.get('id') if response is not None else None
    if (outcome == 'terminal_response' and response['status'] == 'completed' and isinstance(identifier, str)
            and re.fullmatch(r'[A-Za-z0-9_-]{1,128}', identifier) and isinstance(response.get('output'), list)):
        link.last = {'fields': fields, 'input': items, 'output': response['output'], 'id': identifier}
    else:
        link.drop()  # nothing but a completed response may be continued
    return Exchange(outcome, bytes(events))


def _requests(stdin, inbox):
    """Reader thread: framed requests from the host, then None at end or on bad framing."""
    try:
        while True:
            line = stdin.readline(HEADER_BYTES + 1)
            if not line.endswith(b'\n') or len(line) > HEADER_BYTES:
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
    home, registration, session, host, port, mode = sys.argv[1:7]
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
                    result = _roundtrip(link, token, body, request['response_bytes'], deadline, emit, idle)
                if result.outcome != 'terminal_response':
                    link.drop()
            emit({'frame': 'result', 'outcome': result.outcome, 'http_status': result.http_status,
                  'error_code': result.error_code, 'length': len(result.payload)}, result.payload)
    finally:
        link.drop()


if __name__ == '__main__':
    _worker()
