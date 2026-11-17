"""Codex 0.160's unified exec tools (`exec_command`, `write_stdin`) on the capsule Seatbelt.

Restated from `codex-rs` `core/src/unified_exec`, `core/src/tools/handlers/shell_spec.rs`,
`core/src/tools/context.rs` and `utils/string/src/truncate.rs`. A command runs until it exits
or its yield time passes; a running command keeps going and is reached again through its
session ID. Output reaches the model as Codex's plain-text response, middle-truncated by
approximate tokens (4 bytes each).
"""
import json
import os
import random
import signal
import subprocess
import time
from pathlib import Path

from ..sandbox_tools import SEATBELT, CapsuleCommand, tool_environment

SHELL = '/bin/zsh'  # the login shell of the machine Codex runs on; Codex launches it with -lc
MIN_YIELD_MS, MAX_YIELD_MS, MIN_EMPTY_YIELD_MS = 250, 30_000, 5_000
MAX_EMPTY_YIELD_MS = 300_000  # DEFAULT_MAX_BACKGROUND_TERMINAL_TIMEOUT_MS
EXEC_YIELD_MS, WRITE_YIELD_MS = 10_000, 250
DEFAULT_MAX_OUTPUT_TOKENS = 10_000
POLICY_TOKENS = 10_000  # catalog truncation_policy {"mode": "tokens", "limit": 10000}
BUFFER_BYTES = 1024 * 1024  # UNIFIED_EXEC_OUTPUT_MAX_BYTES, kept as head and tail
MAX_PROCESSES = 64
ENVIRONMENT = {'NO_COLOR': '1', 'TERM': 'dumb', 'LANG': 'C.UTF-8', 'LC_CTYPE': 'C.UTF-8', 'LC_ALL': 'C.UTF-8',
               'COLORTERM': '', 'PAGER': 'cat', 'GIT_PAGER': 'cat', 'GH_PAGER': 'cat', 'CODEX_CI': '1'}
INTERRUPT = '\x03'


def _string(description):
    return {'type': 'string', 'description': description}


def _number(description):
    return {'type': 'number', 'description': description}


def _boolean(description):
    return {'type': 'boolean', 'description': description}


def _object(properties, required):
    return {'type': 'object', 'properties': dict(sorted(properties.items())), 'required': required,
            'additionalProperties': False}


_APPROVALS = {
    'sandbox_permissions': {'type': 'string', 'description': 'Per-command sandbox override. Defaults to '
                            '`use_default`; use `require_escalated` for unsandboxed execution.',
                            'enum': ['use_default', 'require_escalated']},
    'justification': _string('User-facing approval question for `require_escalated`; omit otherwise.'),
    'prefix_rule': {'type': 'array', 'description': 'Reusable approval prefix for `cmd`, only with '
                    '`sandbox_permissions: "require_escalated"`; for example ["git", "pull"].',
                    'items': {'type': 'string'}},
}
_OUTPUT_TOKENS = _number('Output token budget. Defaults to 10000 tokens; larger requests may be capped by policy.')
# `create_exec_command_tool` (macOS: shell parameter, login shell allowed, no permission requests).
EXEC_COMMAND = {
    'type': 'function', 'name': 'exec_command',
    'description': 'Runs a command in a PTY, returning output or a session ID for ongoing interaction.',
    'strict': False,
    'parameters': _object({
        'cmd': _string('Shell command to execute.'),
        'workdir': _string('Working directory for the command. Defaults to the turn cwd.'),
        'tty': _boolean('True allocates a PTY for the command; false or omitted uses plain pipes.'),
        'yield_time_ms': _number('Wait before yielding output. Defaults to 10000 ms; effective range is 250-30000 ms.'),
        'max_output_tokens': _OUTPUT_TOKENS,
        'shell': _string("Shell binary to launch. Defaults to the user's default shell."),
        'login': _boolean('True runs the shell with -l/-i semantics; false disables them. Defaults to true.'),
        **_APPROVALS}, ['cmd']),
}
WRITE_STDIN = {
    'type': 'function', 'name': 'write_stdin',
    'description': 'Writes characters to an existing unified exec session and returns recent output.',
    'strict': False,
    'parameters': _object({
        'session_id': _number('Identifier of the running unified exec session.'),
        'chars': _string('Bytes to write to stdin. Defaults to empty, which polls without writing.'),
        'yield_time_ms': _number('Wait before yielding output. Non-empty writes default to 250 ms and cap at '
                                 '30000 ms; empty polls wait 5000-300000 ms by default.'),
        'max_output_tokens': _OUTPUT_TOKENS}, ['session_id']),
}
# Codex's Responses Lite form puts plain function tools and freeform tools into the `functions`
# namespace (`create_tools_json_for_responses_lite`), in registration order: unified exec, then
# `apply_patch` (`tools/spec_plan.rs`).
from .patch_tool import TOOL as APPLY_PATCH  # noqa: E402
TOOLS = [{'type': 'namespace', 'name': 'functions', 'description': '',
          'tools': [EXEC_COMMAND, WRITE_STDIN, APPLY_PATCH]}]
NAMESPACE = 'functions'
NAMES = ('exec_command', 'write_stdin')


class ToolError(ValueError):
    """Reported to the model as the tool output, as Codex's `RespondToModel` errors are."""


# --- Codex's approximate-token middle truncation -------------------------------------------

def approx_tokens(byte_count):
    return (byte_count + 3) // 4


def _truncate_middle(text, max_bytes):
    data = text.encode()
    if max_bytes == 0:
        return f'…{approx_tokens(len(data))} tokens truncated…'
    if len(data) <= max_bytes:
        return text
    left_budget = max_bytes // 2
    tail_start = len(data) - (max_bytes - left_budget)
    prefix_end, suffix_start, index, started = 0, len(data), 0, False
    for char in text:
        end = index + len(char.encode())
        if end <= left_budget:
            prefix_end = end
        elif index >= tail_start and not started:
            suffix_start, started = index, True
        index = end
    suffix_start = max(suffix_start, prefix_end)
    marker = f'…{approx_tokens(len(data) - max_bytes)} tokens truncated…'
    return data[:prefix_end].decode() + marker + data[suffix_start:].decode()


def truncate_tokens(text, max_tokens):
    if not text or (max_tokens > 0 and len(text.encode()) <= 4 * max_tokens):
        return text
    return _truncate_middle(text, 4 * max_tokens)


def formatted_truncate(text, max_tokens):
    if len(text.encode()) <= 4 * max_tokens:
        return text
    return (f'Warning: truncated output (original token count: {approx_tokens(len(text.encode()))})\n'
            f'Total output lines: {len(text.splitlines())}\n\n{truncate_tokens(text, max_tokens)}')


def _omission_marker(omitted):
    return f'... {omitted} bytes omitted ...'


def _with_omission(text, omitted, max_tokens):
    if not omitted:
        return formatted_truncate(text, max_tokens)
    marker = _omission_marker(omitted)
    if len(text.encode()) <= 4 * max_tokens:
        return text if marker in text else f'{marker}\n{text}'
    truncated = truncate_tokens(text, max_tokens)
    notice = '' if marker in truncated else f'{marker}\n'
    return (f'Warning: truncated output (original token count: {approx_tokens(len(text.encode()))})\n'
            f'{notice}\n{truncated}')


def response_text(raw, omitted, wall, max_output_tokens, *, exit_code=None, session_id=None):
    """`ExecCommandToolOutput::response_text` for one collected chunk."""
    sections = [f'Chunk ID: {"".join(random.choice("0123456789abcdef") for _ in range(6))}',
                f'Wall time: {wall:.4f} seconds']
    if exit_code is not None:
        sections.append(f'Process exited with code {exit_code}')
    if session_id is not None:
        sections.append(f'Process running with session ID {session_id}')
    sections.append(f'Original token count: {approx_tokens(len(raw) + omitted)}')
    sections.append('Output:')
    header = '\n'.join(sections)
    text = raw.decode('utf-8', 'replace')
    tokens = min(max_output_tokens, POLICY_TOKENS)
    budget = max(0, int(POLICY_TOKENS * 1.2) * 4 - len(header.encode()) - 1)
    output = _with_omission(text, omitted, tokens)
    while len(output.encode()) > budget and tokens > 0:
        tokens = max(0, tokens - approx_tokens(len(output.encode()) - budget))
        output = _with_omission(text, omitted, tokens)
    return f'{header}\n{output}'


# --- processes ----------------------------------------------------------------------------------

class _Buffer:
    """HeadTailBuffer: keeps the first and last half of at most BUFFER_BYTES per collection."""

    def __init__(self):
        self.head, self.tail, self.omitted = bytearray(), bytearray(), 0

    def extend(self, data):
        room = BUFFER_BYTES // 2 - len(self.head)
        if room > 0:
            self.head += data[:room]
            data = data[room:]
        self.tail += data
        if len(self.tail) > BUFFER_BYTES // 2:
            cut = len(self.tail) - BUFFER_BYTES // 2
            self.omitted += cut
            del self.tail[:cut]

    def take(self):
        raw, omitted = bytes(self.head + self.tail), self.omitted
        self.head, self.tail, self.omitted = bytearray(), bytearray(), 0
        return raw, omitted


class Session(CapsuleCommand):
    """One unified exec process: no runtime or output limit; output drained per tool call."""

    def __init__(self, capsule, profile, argv, *, cwd, tty):
        self.output_bytes = None
        self.start = time.monotonic()
        self.deadline = None
        self.buffer = _Buffer()
        self.last_used = time.monotonic()
        self.tty = tty
        environment = {**tool_environment(capsule), **ENVIRONMENT, 'SHELL': SHELL}
        if tty:
            master, slave = os.openpty()
            try:
                self.process = subprocess.Popen(
                    [SEATBELT, '-f', str(profile), *argv], cwd=cwd, env=environment, start_new_session=True,
                    stdin=slave, stdout=slave, stderr=slave, close_fds=True)
            except BaseException:
                os.close(master)
                raise
            finally:
                os.close(slave)
            self.process.stdout = os.fdopen(master, 'rb', buffering=0)
        else:
            self.process = subprocess.Popen(
                [SEATBELT, '-f', str(profile), *argv], cwd=cwd, env=environment, start_new_session=True,
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, close_fds=True)
        self.owned = {}
        self.next_observation = self.start
        self.output = bytearray()
        self.result = None
        try:
            os.set_blocking(self.process.stdout.fileno(), False)
            self._observe()
        except BaseException:
            self.close('launch_failure')
            raise

    def poll(self):
        if self.result is not None:
            return self.result
        now = time.monotonic()
        if now >= self.next_observation:
            self._observe()
        try:
            block = os.read(self.process.stdout.fileno(), 65536)
        except BlockingIOError:
            return None
        except OSError:  # EIO: the PTY's last writer closed
            block = b''
        if not block:
            return self.close('exited', grace=True)
        self.buffer.extend(block)
        return None

    def write(self, chars):
        if not self.tty:
            raise ToolError('stdin is closed for this session; rerun exec_command with tty=true to keep stdin open')
        data = chars.encode()
        while data:
            try:
                data = data[os.write(self.process.stdout.fileno(), data):]
            except BlockingIOError:
                time.sleep(.005)
            except OSError:
                raise ToolError('failed to write to stdin') from None


class Collect:
    """A pending tool call: collects one session's output until it exits or the yield passes."""

    def __init__(self, session, yield_ms):
        self.session = session
        session.collect_started = time.monotonic()
        self.deadline = session.collect_started + yield_ms / 1000

    def poll(self):
        if self.session.poll() is not None:
            # Output already in the pipe at exit has been read by the final poll.
            return 'exited'
        return 'yielded' if time.monotonic() >= self.deadline else None

    def close(self, reason):
        return reason


def _number_arg(args, name, default):
    value = args.get(name, default)
    if value is None:
        return default
    if type(value) not in (int, float) or value != value or value < 0:
        raise ToolError(f'failed to parse function arguments: invalid {name}')
    return int(value)


class UnifiedExec:
    """The run's unified exec sessions under the capsule's Seatbelt profile."""

    def __init__(self, capsule, profile):
        self.capsule, self.profile = Path(capsule), profile
        self.sessions = {}

    def parse(self, name, arguments):
        """Validate one call before anything runs; returns the decoded arguments."""
        try:
            args = json.loads(arguments)
        except ValueError:
            raise ToolError('failed to parse function arguments') from None
        if not isinstance(args, dict):
            raise ToolError('failed to parse function arguments')
        if name == 'exec_command':
            if not isinstance(args.get('cmd'), str) or not args['cmd'].strip():
                raise ToolError('missing command line for unified exec request')
            for field in ('workdir', 'shell', 'justification', 'sandbox_permissions'):
                if field in args and args[field] is not None and not isinstance(args[field], str):
                    raise ToolError(f'failed to parse function arguments: invalid {field}')
            if args.get('sandbox_permissions') == 'require_escalated':
                # approval_policy "never": Codex rejects escalation requests outright.
                raise ToolError('approval policy is Never; reject command — you cannot ask for escalated '
                                'permissions if the approval policy is Never')
        else:
            if type(args.get('session_id')) not in (int, float):
                raise ToolError('failed to parse function arguments: missing session_id')
            if 'chars' in args and args['chars'] is not None and not isinstance(args['chars'], str):
                raise ToolError('failed to parse function arguments: invalid chars')
        return args

    def begin(self, name, args):
        """Start the call; returns (pending, finish) where finish(reason) gives the model text."""
        if name == 'exec_command':
            return self._exec(args)
        return self._write(args)

    def _exec(self, args):
        workdir = Path(args.get('workdir') or self.capsule)
        workdir = workdir if workdir.is_absolute() else self.capsule / workdir
        shell = args.get('shell') or SHELL
        login = args.get('login', True) is not False
        argv = [shell, '-lc' if login else '-c', args['cmd']]
        yield_ms = min(max(_number_arg(args, 'yield_time_ms', EXEC_YIELD_MS), MIN_YIELD_MS), MAX_YIELD_MS)
        tokens = _number_arg(args, 'max_output_tokens', DEFAULT_MAX_OUTPUT_TOKENS)
        self._prune()
        try:
            session = Session(self.capsule, self.profile, argv, cwd=workdir, tty=args.get('tty') is True)
        except OSError as error:
            raise ToolError(f'Failed to create unified exec process: {error}') from None
        identifier = self._allocate()
        self.sessions[identifier] = session
        return Collect(session, yield_ms), lambda reason: self._finish(identifier, tokens, reason)

    def _write(self, args):
        identifier = int(args['session_id'])
        session = self.sessions.get(identifier)
        if session is None:
            raise ToolError(f'Unknown process id {identifier}')
        chars = args.get('chars') or ''
        if chars:
            session.write(chars)
        requested = max(_number_arg(args, 'yield_time_ms', WRITE_YIELD_MS), MIN_YIELD_MS)
        yield_ms = min(max(requested, MIN_EMPTY_YIELD_MS), MAX_EMPTY_YIELD_MS) if not chars \
            else min(requested, MAX_YIELD_MS)
        tokens = _number_arg(args, 'max_output_tokens', DEFAULT_MAX_OUTPUT_TOKENS)
        session.last_used = time.monotonic()
        return Collect(session, yield_ms), lambda reason: self._finish(identifier, tokens, reason)

    def _finish(self, identifier, tokens, reason):
        session = self.sessions[identifier]
        raw, omitted = session.buffer.take()
        wall = time.monotonic() - session.collect_started
        if session.result is not None:
            del self.sessions[identifier]
            text = response_text(raw, omitted, wall, tokens, exit_code=session.result['exit_code'])
        else:
            text = response_text(raw, omitted, wall, tokens, session_id=identifier)
        record = {'session_id': identifier, 'stop': reason, 'raw_bytes': len(raw), 'omitted_bytes': omitted,
                  'exit_code': session.result['exit_code'] if session.result else None,
                  'running': session.result is None}
        return text, raw, record

    def _allocate(self):
        while True:
            identifier = random.randrange(1_000, 100_000)
            if identifier not in self.sessions:
                return identifier

    def _prune(self):
        """At MAX_PROCESSES Codex terminates the least recently used session."""
        if len(self.sessions) < MAX_PROCESSES:
            return
        oldest = min(self.sessions, key=lambda key: self.sessions[key].last_used)
        self.sessions.pop(oldest).close('pruned')

    def pump(self):
        """Drain every session's output into its buffer, as Codex's output readers do."""
        for session in self.sessions.values():
            session.poll()

    def close(self):
        for session in list(self.sessions.values()):
            session.close('run_end')
        self.sessions.clear()
