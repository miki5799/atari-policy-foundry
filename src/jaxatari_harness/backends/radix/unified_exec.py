"""Codex 0.160's unified exec tools (`exec_command`, `write_stdin`) on the capsule Seatbelt.

Restated from `codex-rs` `core/src/unified_exec`, `core/src/tools/handlers/shell_spec.rs`,
`core/src/tools/context.rs` and `utils/string/src/truncate.rs`. A command runs until it exits
or its yield time passes; a running command keeps going and is reached again through its
session ID. Output reaches the model as Codex's plain-text response, middle-truncated by
approximate tokens (4 bytes each).

Contains code ported from OpenAI Codex 0.160.0 (`codex-rs`, Apache-2.0; see `LICENSE-codex` and
`NOTICE` in this directory), modified for this harness: the tool definitions
(`core/src/tools/handlers/shell_spec.rs`), sessions, output buffer, yields and limits
(`core/src/unified_exec/`), result texts and objects (`core/src/tools/context.rs`), error texts
(`core/src/unified_exec/errors.rs`, `core/src/tools/handlers/unified_exec*.rs`) and truncation
(`utils/string/src/truncate.rs`, `utils/output-truncation/src/lib.rs`).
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
# Neutral study profiles (`apf-b-shell`, `apf-d-shell-game`) wait longer before yielding so
# multi-second shell/test commands do not force repeated `write_stdin` polling turns.
STUDY_EXEC_YIELD_MS, STUDY_MAX_YIELD_MS, STUDY_EMPTY_YIELD_MS = 60_000, 300_000, 60_000
DEFAULT_MAX_OUTPUT_TOKENS = 10_000
POLICY_TOKENS = 10_000  # catalog truncation_policy {"mode": "tokens", "limit": 10000}
BUFFER_BYTES = 1024 * 1024  # UNIFIED_EXEC_OUTPUT_MAX_BYTES, kept as head and tail
MAX_PROCESSES = 64
ENVIRONMENT = {'NO_COLOR': '1', 'TERM': 'dumb', 'LANG': 'C.UTF-8', 'LC_CTYPE': 'C.UTF-8', 'LC_ALL': 'C.UTF-8',
               'COLORTERM': '', 'PAGER': 'cat', 'GIT_PAGER': 'cat', 'GH_PAGER': 'cat', 'CODEX_CI': '1'}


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


def exec_command_tool(allow_login_shell, *, include_approvals=True, study=False):
    """`create_exec_command_tool` (macOS: shell parameter, no permission requests). Our Codex
    backend runs with `allow_login_shell=false`, which removes the `login` parameter. Neutral
    study profiles also omit Codex-only approval/escalation fields (`include_approvals=False`)
    and use a longer default/maximum yield window (`study=True`)."""
    login = {'login': _boolean('True runs the shell with -l/-i semantics; false disables them. Defaults to true.')}
    yield_desc = (f'Wait before yielding output. Defaults to {STUDY_EXEC_YIELD_MS} ms; effective range is '
                  f'{MIN_YIELD_MS}-{STUDY_MAX_YIELD_MS} ms.' if study else
                  'Wait before yielding output. Defaults to 10000 ms; effective range is 250-30000 ms.')
    return {
        'type': 'function', 'name': 'exec_command',
        'description': 'Runs a command in a PTY, returning output or a session ID for ongoing interaction.',
        'strict': False,
        'parameters': _object({
            'cmd': _string('Shell command to execute.'),
            'workdir': _string('Working directory for the command. Defaults to the turn cwd.'),
            'tty': _boolean('True allocates a PTY for the command; false or omitted uses plain pipes.'),
            'yield_time_ms': _number(yield_desc),
            'max_output_tokens': _OUTPUT_TOKENS,
            'shell': _string("Shell binary to launch. Defaults to the user's default shell."),
            **(login if allow_login_shell else {}),
            **(_APPROVALS if include_approvals else {})}, ['cmd']),
    }


def write_stdin_tool(*, study=False):
    yield_desc = (f'Wait before yielding output. Non-empty writes default to 250 ms and cap at 30000 ms; '
                  f'empty polls default to {STUDY_EMPTY_YIELD_MS} ms (range {MIN_EMPTY_YIELD_MS}-'
                  f'{MAX_EMPTY_YIELD_MS} ms).' if study else
                  'Wait before yielding output. Non-empty writes default to 250 ms and cap at 30000 ms; '
                  'empty polls wait 5000-300000 ms by default.')
    return {
        'type': 'function', 'name': 'write_stdin',
        'description': 'Writes characters to an existing unified exec session and returns recent output.',
        'strict': False,
        'parameters': _object({
            'session_id': _number('Identifier of the running unified exec session.'),
            'chars': _string('Bytes to write to stdin. Defaults to empty, which polls without writing.'),
            'yield_time_ms': _number(yield_desc),
            'max_output_tokens': _OUTPUT_TOKENS}, ['session_id']),
    }


# The `codex-0.160-direct` profile keeps the login parameter it was introduced with; the
# code-mode profile matches our Codex runs (`allow_login_shell=false`).
EXEC_COMMAND = exec_command_tool(True)
WRITE_STDIN = write_stdin_tool()
# Codex's Responses Lite form puts plain function tools and freeform tools into the `functions`
# namespace (`create_tools_json_for_responses_lite`), in registration order: unified exec, then
# `apply_patch` (`tools/spec_plan.rs`).
from .patch_tool import FUNCTION_TOOL as APPLY_PATCH_FUNCTION, TOOL as APPLY_PATCH  # noqa: E402
TOOLS = [{'type': 'namespace', 'name': 'functions', 'description': '',
          'tools': [EXEC_COMMAND, WRITE_STDIN, APPLY_PATCH]}]
STANDARD_TOOLS = [EXEC_COMMAND, WRITE_STDIN, APPLY_PATCH_FUNCTION]
NAMESPACE = 'functions'
NAMES = ('exec_command', 'write_stdin')
STANDARD_NAMES = ('exec_command', 'write_stdin', 'apply_patch')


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


def rust_line_count(text):
    """`str::lines().count()`: lines end at `\n`; a final unterminated line counts."""
    return text.count('\n') + (0 if not text or text.endswith('\n') else 1)


def formatted_truncate(text, max_tokens):
    if len(text.encode()) <= 4 * max_tokens:
        return text
    return (f'Warning: truncated output (original token count: {approx_tokens(len(text.encode()))})\n'
            f'Total output lines: {rust_line_count(text)}\n\n{truncate_tokens(text, max_tokens)}')


def _omission_marker(omitted):
    return f'... {omitted} bytes omitted ...'  # `format_output_omission_marker`


def _with_omission(text, omitted, max_tokens, original):
    """`truncated_output_with_policy`: `text` already carries the omission marker between head and tail."""
    if not omitted:
        return formatted_truncate(text, max_tokens)
    marker = _omission_marker(omitted)
    if len(text.encode()) <= 4 * max_tokens:
        return text if marker in text else f'{marker}\n{text}'
    truncated = truncate_tokens(text, max_tokens)
    notice = '' if marker in truncated else f'{marker}\n'
    return f'Warning: truncated output (original token count: {original})\n{notice}\n{truncated}'


def chunk_id():
    return ''.join(random.choice('0123456789abcdef') for _ in range(6))  # `generate_chunk_id`


def response_text(raw, omitted, wall, max_output_tokens, *, total=None, exit_code=None, session_id=None):
    """`ExecCommandToolOutput::response_text` for one collected chunk (direct tools)."""
    original = approx_tokens(len(raw) + omitted if total is None else total)
    sections = [f'Chunk ID: {chunk_id()}', f'Wall time: {wall:.4f} seconds']
    if exit_code is not None:
        sections.append(f'Process exited with code {exit_code}')
    if session_id is not None:
        sections.append(f'Process running with session ID {session_id}')
    sections.append(f'Original token count: {original}')
    sections.append('Output:')
    header = '\n'.join(sections)
    text = raw.decode('utf-8', 'replace')
    tokens = min(max_output_tokens, POLICY_TOKENS)
    budget = max(0, int(POLICY_TOKENS * 1.2) * 4 - len(header.encode()) - 1)
    output = _with_omission(text, omitted, tokens, original)
    while len(output.encode()) > budget and tokens > 0:
        tokens = max(0, tokens - approx_tokens(len(output.encode()) - budget))
        output = _with_omission(text, omitted, tokens, original)
    return f'{header}\n{output}'


def code_mode_result(raw, omitted, total, wall, max_output_tokens, *, exit_code=None, session_id=None):
    """`ExecCommandToolOutput::code_mode_result`: the object a nested call returns to the script.
    Without `max_output_tokens` the collected output is returned untruncated."""
    original = approx_tokens(total)
    text = raw.decode('utf-8', 'replace')
    result = {'chunk_id': chunk_id(), 'wall_time_seconds': wall}
    if exit_code is not None:
        result['exit_code'] = exit_code
    if session_id is not None:
        result['session_id'] = session_id
    result['original_token_count'] = original
    result['output'] = text if max_output_tokens is None else _with_omission(text, omitted, max_output_tokens, original)
    return result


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
        """`to_bytes_with_omission_marker`: the marker sits between head and tail."""
        raw, omitted = bytes(self.head + self.tail), self.omitted
        if omitted:
            raw = bytes(self.head) + b'\n' + _omission_marker(omitted).encode() + b'\n' + bytes(self.tail)
        total = len(self.head) + len(self.tail) + omitted
        self.head, self.tail, self.omitted = bytearray(), bytearray(), 0
        return raw, omitted, total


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
        self.stdin = bytearray()  # written input the process has not taken yet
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
        if self.stdin:
            self.flush()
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
        """Queue the input; what the terminal does not take at once is written by later polls, so
        a process that does not read stdin never blocks the coordinator."""
        if not self.tty:
            raise ToolError('stdin is closed for this session; rerun exec_command with tty=true to keep stdin open')
        self.stdin += chars.encode()
        if not self.flush():
            raise ToolError('failed to write to stdin')

    def flush(self):
        """Write queued input without blocking; False if the terminal no longer accepts input."""
        while self.stdin:
            try:
                del self.stdin[:os.write(self.process.stdout.fileno(), self.stdin)]
            except BlockingIOError:
                return True
            except OSError:
                self.stdin.clear()
                return False
        return True


class Collect:
    """A pending tool call: collects one session's output until it exits or the yield passes. The
    yield window starts once written input has reached the terminal, as Codex awaits the write
    first; until then the call waits like any other pending one and ends at the run's deadline."""

    def __init__(self, session, yield_ms):
        self.session = session
        session.collect_started = time.monotonic()
        self.yield_seconds = yield_ms / 1000
        self.deadline = None if session.stdin else session.collect_started + self.yield_seconds

    def poll(self):
        if self.session.poll() is not None:
            # Output already in the pipe at exit has been read by the final poll.
            return 'exited'
        if self.deadline is None:
            if self.session.stdin:
                return None
            self.deadline = time.monotonic() + self.yield_seconds
        return 'yielded' if time.monotonic() >= self.deadline else None

    def close(self, reason):
        return reason


class UnifiedExec:
    """The run's unified exec sessions under the capsule's Seatbelt profile. `allow_login_shell`
    is Codex's config of the same name: False (our Codex runs, the code-mode profile) runs `zsh -c`
    and rejects `login: true`; True (the `codex-0.160-direct` profile) defaults to `zsh -lc`."""

    def __init__(self, capsule, profile, *, allow_login_shell=True, study=False):
        self.capsule, self.profile = Path(capsule), profile
        self.allow_login_shell = allow_login_shell
        self.study = study
        self.sessions = {}

    def parse(self, name, arguments):
        """Validate one call before anything runs (`parse_arguments`, `get_command`); returns
        the decoded arguments or raises ToolError with Codex's model-visible message."""
        from . import arguments as schema
        if name == 'exec_command':
            args = schema.parse(arguments, schema.EXEC_COMMAND_FIELDS)
            if args.get('login') is True and not self.allow_login_shell:
                raise ToolError('login shell is disabled by config; omit `login` or set it to false.')
            if args.get('sandbox_permissions') == 'require_escalated':
                # approval_policy "never": Codex rejects escalation requests outright.
                raise ToolError('approval policy is Never; reject command — you cannot ask for escalated '
                                'permissions if the approval policy is Never')
        else:
            args = schema.parse(arguments, schema.WRITE_STDIN_FIELDS)
        return args

    def begin(self, name, args, *, structured=False):
        """Start the call; returns (pending, finish) where finish(reason) gives (model value, raw,
        record): Codex's response text, or with `structured` the object a code-mode script receives."""
        if name == 'exec_command':
            return self._exec(args, structured)
        return self._write(args, structured)

    def _exec(self, args, structured):
        workdir = Path(args.get('workdir') or self.capsule)
        workdir = workdir if workdir.is_absolute() else self.capsule / workdir
        shell = args.get('shell') or SHELL
        login = args.get('login')
        login = self.allow_login_shell if login is None else login
        argv = [shell, '-lc' if login else '-c', args['cmd']]
        default_yield = STUDY_EXEC_YIELD_MS if self.study else EXEC_YIELD_MS
        max_yield = STUDY_MAX_YIELD_MS if self.study else MAX_YIELD_MS
        yield_ms = min(max(args.get('yield_time_ms', default_yield), MIN_YIELD_MS), max_yield)
        tokens = args.get('max_output_tokens')
        self._prune()
        try:
            session = Session(self.capsule, self.profile, argv, cwd=workdir, tty=args.get('tty') is True)
        except OSError as error:
            raise ToolError(f'exec_command failed: CreateProcess {{ message: {json.dumps(str(error))} }}') from None
        identifier = self._allocate()
        self.sessions[identifier] = session
        return Collect(session, yield_ms), lambda reason: self._finish(identifier, session, tokens, reason, structured)

    def _write(self, args, structured):
        identifier = args['session_id']
        session = self.sessions.get(identifier)
        if session is None:
            raise ToolError(f'write_stdin failed: Unknown process id {identifier}')
        chars = args.get('chars') or ''
        if chars:
            try:
                session.write(chars)
            except ToolError as error:
                raise ToolError(f'write_stdin failed: {error}') from None
        default_yield = STUDY_EMPTY_YIELD_MS if (self.study and not chars) else WRITE_YIELD_MS
        requested = max(args.get('yield_time_ms', default_yield), MIN_YIELD_MS)
        yield_ms = min(max(requested, MIN_EMPTY_YIELD_MS), MAX_EMPTY_YIELD_MS) if not chars \
            else min(requested, MAX_YIELD_MS)
        tokens = args.get('max_output_tokens')
        session.last_used = time.monotonic()
        return Collect(session, yield_ms), lambda reason: self._finish(identifier, session, tokens, reason, structured)

    def _finish(self, identifier, session, tokens, reason, structured=False):
        """Concurrent code-mode calls may collect the same session: the first to see it exit
        removes it, a later one still reports from the session it collected."""
        raw, omitted, total = session.buffer.take()
        wall = time.monotonic() - session.collect_started
        ended = session.result is not None
        if ended and self.sessions.get(identifier) is session:
            del self.sessions[identifier]
        status = {'exit_code': session.result['exit_code']} if ended else {'session_id': identifier}
        if structured:
            value = code_mode_result(raw, omitted, total, wall, tokens, **status)
        else:
            value = response_text(raw, omitted, wall, DEFAULT_MAX_OUTPUT_TOKENS if tokens is None else tokens,
                                  total=total, **status)
        record = {'session_id': identifier, 'stop': reason, 'raw_bytes': len(raw), 'omitted_bytes': omitted,
                  'exit_code': session.result['exit_code'] if ended else None, 'running': not ended}
        return value, raw, record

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
