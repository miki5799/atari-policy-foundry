"""Client of Codex 0.160's JavaScript runtime, the pinned `codex-code-mode-host` executable.

Contains code ported from OpenAI Codex 0.160.0 (`codex-rs`, Apache-2.0; see `LICENSE-codex`
and `NOTICE` in this directory), modified for this harness:

- `code-mode-protocol/src/host/{mod,codec,message,payload,types}.rs`: protocol version 1, frames
  of a four-byte little-endian length and a JSON payload of at most 64 MiB, the message shapes.
- `code-mode/src/remote_session/connection.rs` and `connection/driver/*.rs`: the handshake (one
  supported version, no required and two optional capabilities, 30 s startup timeout), one
  session `session-1` opened without cell limits, request IDs counting from 1, and Codex's
  error texts for a failed connection.
- `core/src/tools/code_mode/delegate.rs`: nested tool calls run concurrently and answer with the
  tool's code-mode result or its error text; notifications are delivered and queued for the
  history; a cancelled call is dropped without an answer.

Codex spawns the host as an unsandboxed child in its own process group. Here the host runs under
a deny-default Seatbelt profile (`host_profile`): it may execute and read only its own file, read
the root directory entry and the metadata that resolves the local time zone, and read sysctl
values; it has no other file access, no network, and cannot start processes. The script reaches
the capsule only through the nested tools this harness answers.
"""
import hashlib
import json
import os
import signal
import struct
import subprocess
import time
from pathlib import Path

from ..sandbox_tools import SEATBELT

HOST_SHA256 = '679eedaea70529aa1cffc9bc0a0788c186412663544fa76c09d63b57f383a65a'
MAX_FRAME_BYTES = 64 * 1024 * 1024
STARTUP_SECONDS = 30  # LOCAL_HOST_STARTUP_TIMEOUT
SESSION_ID = 'session-1'
CAPABILITIES = ['session-cell-execution-resource-limits', 'yield-observation']
STDERR_BYTES = 64 * 1024


def host_path():
    from .apply_patch import codex_path
    return codex_path().parent / 'codex-code-mode-host'


def host_identity():
    """The `codex-code-mode-host` of the pinned Codex 0.160.0 release, checked by SHA-256. The
    host has no version flag; it ships beside the pinned `codex` executable, whose version and
    digest `apply_patch.executable_identity` checks."""
    from .apply_patch import executable_identity
    codex = executable_identity()
    path = host_path().resolve(strict=True)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != HOST_SHA256 or path.parent != Path(codex['path']).parent:
        raise ValueError('code mode requires the pinned codex-code-mode-host of ' + codex['version'] + ' at '
                         + str(host_path()))
    return {'path': str(path), 'sha256': digest, 'release_codex': codex}


def host_profile(path):
    q = json.dumps
    return '\n'.join([
        '(version 1)', '(deny default)',
        f'(allow process-exec (literal {q(str(path))}))',
        f'(allow file-read* (literal {q(str(path))}) (literal "/"))',
        # The local time zone, as the unsandboxed host in Codex sees it (`/etc/localtime`).
        '(allow file-read-metadata (literal "/etc") (literal "/private") (literal "/private/etc")'
        ' (literal "/etc/localtime") (literal "/private/etc/localtime"))',
        '(allow sysctl-read)',
        '(deny network*)',
    ]) + '\n'


def encode(message):
    payload = json.dumps(message, ensure_ascii=False, separators=(',', ':')).encode()
    if len(payload) > MAX_FRAME_BYTES:
        raise ValueError(f'code-mode IPC frame length {len(payload)} exceeds {MAX_FRAME_BYTES} bytes')
    return struct.pack('<I', len(payload)) + payload


class FrameReader:
    """Incremental decoder of length-prefixed JSON frames."""

    def __init__(self):
        self.buffer = bytearray()

    def feed(self, data):
        self.buffer += data
        messages = []
        while len(self.buffer) >= 4:
            length = struct.unpack('<I', self.buffer[:4])[0]
            if length > MAX_FRAME_BYTES:
                raise ValueError(f'code-mode IPC frame length {length} exceeds {MAX_FRAME_BYTES} bytes')
            if len(self.buffer) < 4 + length:
                break
            payload = bytes(self.buffer[4:4 + length])
            del self.buffer[:4 + length]
            try:
                messages.append(json.loads(payload))
            except ValueError as error:
                raise ValueError(f'failed to decode code-mode IPC frame: {error}') from None
        return messages


class HostError(RuntimeError):
    """The connection failed; the message is the model-visible error Codex would report."""


class Pending:
    """One operation awaiting the host's answer; `result` is ('ok', value) or ('error', text)."""

    def __init__(self, kind, started):
        self.kind, self.started, self.result = kind, started, None
        self.cell_id = None

    def poll(self):
        return self.result


class HostSession:
    """The run's code-mode session on one sandboxed host process.

    `dispatch(invocation)` starts a nested tool call and returns an object whose `poll()` gives
    None while it runs and then ('ok', json value) or ('error', text); `cancel()` is optional."""

    def __init__(self, path, profile, dispatch, *, environment=None):
        self.dispatch = dispatch
        self.reader = FrameReader()
        self.next_id = 1
        self.pending = {}
        self.calls = {}
        self.notifications = []
        self.closed_cells = set()
        self.failure = None
        self.stderr = bytearray()
        self.process = subprocess.Popen([SEATBELT, '-f', str(profile), str(path)], stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=environment or {},
                                        start_new_session=True, close_fds=True)
        for stream in (self.process.stdout, self.process.stderr):
            os.set_blocking(stream.fileno(), False)
        try:
            self._handshake()
        except BaseException:
            self.close()
            raise

    # --- transport -------------------------------------------------------------------------------
    def _send(self, message):
        if self.failure is not None:
            raise HostError(self.failure)
        try:
            self.process.stdin.write(encode(message))
            self.process.stdin.flush()
        except (BrokenPipeError, OSError) as error:
            self._fail(f'failed to write code-mode host message: {error}')
            raise HostError(self.failure) from None

    def _read(self):
        messages = []
        try:
            while True:
                block = os.read(self.process.stderr.fileno(), 65536)
                if not block:
                    break
                self.stderr = (self.stderr + block)[-STDERR_BYTES:]
        except BlockingIOError:
            pass
        try:
            while True:
                block = os.read(self.process.stdout.fileno(), 1 << 20)
                if not block:
                    code = self.process.poll()
                    self._fail('code-mode host exited with status ' + (
                        f'exit status: {code}' if code is not None and code >= 0 else f'signal: {-(code or 0)}'))
                    break
                messages += self.reader.feed(block)
        except BlockingIOError:
            pass
        except ValueError as error:
            self._fail(str(error))
        return messages

    def _fail(self, reason):
        if self.failure is None:
            self.failure = reason
        for pending in self.pending.values():
            if pending.result is None:
                pending.result = ('error', self.failure)
        self.pending.clear()

    def _handshake(self):
        self._send({'type': 'connection/hello', 'supportedVersions': [1], 'requiredCapabilities': [],
                    'optionalCapabilities': CAPABILITIES})
        deadline = time.monotonic() + STARTUP_SECONDS
        ready = None
        while ready is None:
            for message in self._read():
                if message.get('type') == 'connection/ready' and message.get('selectedVersion') == 1:
                    ready = message
                elif message.get('type') == 'connection/rejected':
                    raise HostError(f'code-mode host rejected the handshake: {message.get("reason")}')
                else:
                    raise HostError(f'code-mode host returned an invalid handshake response: {message}')
            if self.failure is not None:
                raise HostError('code-mode host exited during handshake')
            if ready is None and time.monotonic() >= deadline:
                raise HostError('timed out negotiating with the code-mode host')
            if ready is None:
                time.sleep(.002)
        self.capabilities = ready.get('capabilities', [])
        opened = self._request({'method': 'session/open', 'sessionId': SESSION_ID}, 'open')
        while opened.result is None:
            self.pump()
            if opened.result is None and time.monotonic() >= deadline:
                raise HostError('timed out opening the code-mode session')
            time.sleep(.002)
        if opened.result[0] != 'ok':
            raise HostError(opened.result[1])

    def _request(self, request, kind):
        identifier = self.next_id
        self.next_id += 1
        pending = Pending(kind, time.monotonic())
        self.pending[identifier] = pending
        self._send({'type': 'operation/request', 'id': identifier, 'request': request})
        return pending

    # --- operations ------------------------------------------------------------------------------
    def execute(self, tool_call_id, enabled_tools, source, yield_time_ms, max_output_tokens):
        """Start a cell; the result is ('ok', runtime response) from `execute/initialResponse`."""
        return self._request({'method': 'session/execute', 'sessionId': SESSION_ID, 'request': {
            'tool_call_id': tool_call_id, 'enabled_tools': enabled_tools, 'source': source,
            'yield_time_ms': yield_time_ms, 'max_output_tokens': max_output_tokens}}, 'execute')

    def wait(self, cell_id, yield_time_ms):
        return self._request({'method': 'session/wait', 'sessionId': SESSION_ID, 'request': {
            'cell_id': cell_id, 'yield_time_ms': yield_time_ms}}, 'wait')

    def terminate(self, cell_id):
        return self._request({'method': 'session/terminate', 'sessionId': SESSION_ID, 'cellId': cell_id}, 'wait')

    def take_notifications(self):
        notes, self.notifications = self.notifications, []
        return notes

    def pump(self):
        """Process the host's messages and advance nested tool calls; never blocks."""
        if self.failure is None:
            for message in self._read():
                try:
                    self._handle(message)
                except HostError:
                    break  # the failure is recorded and every pending operation answered with it
        for identifier, call in list(self.calls.items()):
            outcome = call.poll()
            if outcome is None:
                continue
            del self.calls[identifier]
            status, value = outcome
            result = ({'status': 'ok', 'value': {'type': 'tool/result', 'result': value}} if status == 'ok'
                      else {'status': 'error', 'message': value})
            if self.failure is None:
                try:
                    self._send({'type': 'delegate/response', 'id': identifier, 'result': result})
                except HostError:
                    pass

    def _handle(self, message):
        kind = message.get('type')
        if kind == 'operation/response':
            pending = self.pending.get(message['id'])
            if pending is None:
                return self._fail(f'code-mode host returned unknown request ID {message["id"]}')
            result = message['result']
            if result['status'] != 'ok':
                del self.pending[message['id']]
                pending.result = ('error', result['message'])
                return
            value = result['value']
            if pending.kind == 'execute' and value.get('type') == 'execution/started':
                pending.cell_id = value['cellId']  # the initial response follows
                return
            del self.pending[message['id']]
            if pending.kind == 'wait' and value.get('type') == 'wait/completed':
                (_, response), = value['outcome'].items()  # LiveCell or MissingCell
                pending.result = ('ok', response)
            elif pending.kind == 'open' and value.get('type') == 'session/ready':
                pending.result = ('ok', value)
            else:
                pending.result = ('error', 'code-mode host returned an invalid cell response')
        elif kind == 'execute/initialResponse':
            pending = self.pending.pop(message['id'], None)
            if pending is None:
                return self._fail('code-mode host returned initial response for unknown request ID '
                                  f'{message["id"]}')
            result = message['result']
            pending.result = ('ok', result['value']) if result['status'] == 'ok' else ('error', result['message'])
        elif kind == 'delegate/request':
            request = message['request']
            if request['type'] == 'notification/send':
                if request['text'].strip():
                    self.notifications.append((request['callId'], request['text']))
                self._send({'type': 'delegate/response', 'id': message['id'],
                            'result': {'status': 'ok', 'value': {'type': 'notification/delivered'}}})
            else:
                self.calls[message['id']] = self.dispatch(request['invocation'])
        elif kind == 'delegate/cancel':
            call = self.calls.pop(message['id'], None)
            if call is not None and hasattr(call, 'cancel'):
                call.cancel()
        elif kind == 'cell/closed':
            self.closed_cells.add(message['cellId'])
        else:
            self._fail(f'code-mode host sent an unexpected message: {kind}')

    def close(self):
        """Shut the session and the host down; any cell still running ends with it."""
        for call in self.calls.values():
            if hasattr(call, 'cancel'):
                call.cancel()
        self.calls.clear()
        try:
            if self.failure is None and self.process.poll() is None:
                self._send({'type': 'operation/request', 'id': self.next_id,
                            'request': {'method': 'session/shutdown', 'sessionId': SESSION_ID}})
            self.process.stdin.close()
        except (HostError, OSError, ValueError):
            pass
        try:
            self.process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(self.process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            self.process.wait()
        for stream in (self.process.stdout, self.process.stderr):
            stream.close()
