"""One ChatGPT plan usage Responses POST in a cancellable host process."""
from dataclasses import dataclass
import http.client
import json
import os
from pathlib import Path
import ssl
import subprocess
import sys
import time

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from jaxatari_harness.backends.custom.siwc import (
    AccountError, SETUP_REQUIREMENTS, access_token, account_home, authorized_connection,
)
from jaxatari_harness.backends.custom.sse import provider_error, read_stream


HOST = 'api.openai.com'
PATH = '/v1/responses'
CLEAN_ENV = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8'}
HEADER_BYTES = 512


@dataclass(frozen=True)
class Exchange:
    outcome: str
    payload: bytes = b''
    http_status: int | None = None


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
            'seatbelt_sha256': sha(SEATBELT), 'endpoint': 'https://' + HOST + PATH,
            'route': contract['model_route'], 'model': contract['model'],
            'reasoning_effort': contract['reasoning_effort']}


class ResponsesAPI:
    def __init__(self, registration):
        self.registration = registration
        self.home = account_home()
        self.protected_path = self.home / 'connection.json'

    def prepare(self):
        authorized_connection(self.home, self.registration)

    def start(self, body, *, response_bytes, timeout, session):
        return PendingHTTP(self.home, self.registration, body, response_bytes, timeout, session)


class PendingHTTP:
    def __init__(self, home, registration, body, response_bytes, timeout, session):
        self.process = subprocess.Popen(
            [str(home / 'venv/bin/python'), '-I', '-B', str(Path(__file__).resolve()), str(len(body)),
             str(response_bytes), str(max(0.001, timeout)), str(home), registration, session],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            env=CLEAN_ENV, close_fds=True)
        self.sent = 0
        self.body = body
        self.raw = bytearray()
        self.limit = response_bytes + HEADER_BYTES
        for pipe in (self.process.stdin, self.process.stdout):
            os.set_blocking(pipe.fileno(), False)

    def poll(self):
        process = self.process
        if not process.stdin.closed:
            try:
                self.sent += os.write(process.stdin.fileno(), memoryview(self.body)[self.sent:])
            except BlockingIOError:
                pass
            except BrokenPipeError:
                process.stdin.close()
            if self.sent == len(self.body):
                process.stdin.close()
        try:
            block = os.read(process.stdout.fileno(), min(65536, self.limit + 1 - len(self.raw)))
        except BlockingIOError:
            return None
        if block:
            self.raw.extend(block)
            if len(self.raw) <= self.limit:
                return None
            self.close()
            return Exchange('transport_protocol_error')
        # The worker closes stdout only as it exits. Never accept an incomplete
        # pipe frame as evidence of a model response.
        try:
            process.wait(timeout=0.1)
            header, payload = self.raw.split(b'\n', 1)
            meta = json.loads(header)
            if (process.returncode != 0 or len(header) >= HEADER_BYTES
                    or len(payload) != meta['length']):
                return Exchange('transport_protocol_error')
            return Exchange(meta['outcome'], bytes(payload), meta.get('http_status'))
        except (ValueError, KeyError, subprocess.TimeoutExpired):
            return Exchange('transport_protocol_error')
        finally:
            self.close()

    def close(self):
        process = self.process
        process.kill()
        try:
            process.wait(timeout=5)
        finally:
            process.stdin.close()
            process.stdout.close()


def _post(body, key, session, response_bytes, timeout):
    """The worker never persists headers, provider errors, or credentials."""
    connection = http.client.HTTPSConnection(HOST, timeout=timeout, context=ssl.create_default_context())
    try:
        connection.request('POST', PATH, body=body, headers={
            'Authorization': 'Bearer ' + key,
            'Content-Type': 'application/json',
            'Accept': 'text/event-stream',
            'Accept-Encoding': 'identity',
            'session-id': session,
        })
        response = connection.getresponse()
        if response.status != 200:
            outcome = 'account_auth_rejected' if response.status in (401, 403) else 'http_rejected'
            if response.status in (400, 401, 403, 429, 503):
                try:
                    outcome = provider_error(json.loads(response.read(16384)), outcome)
                except ValueError:
                    pass
            return Exchange(outcome, http_status=response.status)
        content_type = response.getheader('Content-Type', '').partition(';')[0].strip().lower()
        if content_type and content_type != 'text/event-stream':
            return Exchange('invalid_stream', http_status=200)
        stream = read_stream(response, response_bytes)
        if key.encode() in stream.payload:
            return Exchange('credential_echo', http_status=200)
        return Exchange(stream.outcome, stream.payload, 200)
    except (OSError, http.client.HTTPException):
        # The host cannot know whether the provider accepted or charged this POST.
        return Exchange('transport_uncertain')
    finally:
        connection.close()


def _worker():
    length, limit = map(int, sys.argv[1:3])
    timeout = float(sys.argv[3])
    deadline = time.monotonic() + timeout
    body = sys.stdin.buffer.read(length + 1)
    if len(body) != length:
        return
    try:
        key = access_token(Path(sys.argv[4]), sys.argv[5], timeout=timeout)
    except (AccountError, OSError, ImportError):
        result = Exchange('account_access_unavailable')
    else:
        remaining = deadline - time.monotonic()
        result = _post(body, key, sys.argv[6], limit, remaining) if remaining > 0 else Exchange('not_dispatched')
    header = {'outcome': result.outcome, 'http_status': result.http_status, 'length': len(result.payload)}
    sys.stdout.buffer.write(json.dumps(header).encode() + b'\n' + result.payload)


if __name__ == '__main__':
    _worker()
