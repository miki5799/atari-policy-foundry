"""The tools behind Codex 0.160's code mode in the custom learner: the nested tools a script calls
through `codex-code-mode-host`, and the direct tools `wait`, `clock.sleep` and
`request_user_input_async`.

Contains code ported from OpenAI Codex 0.160.0 (`codex-rs`, Apache-2.0; see `LICENSE-codex` and
`NOTICE` in this directory), modified for this harness:

- `core/src/tools/code_mode/mod.rs` (`submit_nested_tool`, `build_nested_tool_payload`): payload
  checks and their error texts.
- `core/src/tools/code_mode/wait_handler.rs`: `wait` and `terminate`.
- `core/src/tools/handlers/sleep.rs`, `request_user_input_async.rs`, `current_time.rs`,
  `view_image.rs`: arguments, results and error texts.
"""
import base64
import os
import time

from . import arguments as schema
from .apply_patch import Deadline
from .code_mode import MAX_SLEEP_DURATION_MS, PUBLIC_TOOL_NAME
from .unified_exec import ToolError

# Image signatures `image::load_from_memory` recognises among common formats.
_IMAGE_MAGIC = (b'\x89PNG\r\n\x1a\n', b'\xff\xd8\xff', b'GIF87a', b'GIF89a', b'BM', b'II*\x00', b'MM\x00*')


class Done:
    """A nested call that finished when it was dispatched."""

    def __init__(self, status, value):
        self.outcome = (status, value)

    def poll(self):
        return self.outcome


class UnifiedCall:
    """A nested `exec_command` or `write_stdin`; a cancelled call leaves its process running, as
    Codex stores the process before waiting for its output."""

    def __init__(self, pending, finish, record):
        self.pending, self.finish, self.record = pending, finish, record
        self.outcome = None

    def poll(self):
        if self.outcome is None:
            reason = self.pending.poll()
            if reason is not None:
                value, raw, record = self.finish(reason)
                self.record(raw, record)
                self.outcome = ('ok', value)
        return self.outcome

    def cancel(self):
        pass


def _tool_label(tool_name):
    return tool_name['name'] if tool_name.get('namespace') is None else f'{tool_name["namespace"]}.{tool_name["name"]}'


def _function_arguments(invocation):
    """`serialize_function_tool_arguments`."""
    value = invocation.get('input')
    if value is None:
        return '{}'
    if not isinstance(value, dict):
        raise ToolError(f'tool `{_tool_label(invocation["tool_name"])}` expects a JSON object for arguments')
    return schema.compact(value)


class NestedTools:
    """Answers the host's `tool/invoke` requests with Codex's code-mode results."""

    def __init__(self, capsule, unified, patcher, record):
        self.capsule, self.unified, self.patcher, self.record = capsule, unified, patcher, record

    def dispatch(self, invocation):
        tool = invocation['tool_name']
        name, namespace = tool['name'], tool.get('namespace')
        started = time.monotonic()
        try:
            if namespace is None and name == PUBLIC_TOOL_NAME:
                raise ToolError(f'{PUBLIC_TOOL_NAME} cannot invoke itself')
            if invocation['tool_kind'] == 'freeform':
                if not isinstance(invocation.get('input'), str):
                    raise ToolError(f'tool `{_tool_label(tool)}` expects a string input')
                if (namespace, name) != (None, 'apply_patch'):
                    raise ToolError(f'unsupported call: {_tool_label(tool)}')
                value, raw, record = self.patcher.apply(invocation['input'], structured=True)
                self.record(invocation, raw, record, time.monotonic() - started)
                return Done(*value)
            arguments = _function_arguments(invocation)
            if namespace is None and name in ('exec_command', 'write_stdin'):
                pending, finish = self.unified.begin(name, self.unified.parse(name, arguments), structured=True)
                return UnifiedCall(pending, finish,
                                   lambda raw, record: self.record(invocation, raw, record,
                                                                   time.monotonic() - started))
            if (namespace, name) == ('clock', 'curr_time'):
                return Done('ok', {'current_time': time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())})
            if namespace is None and name == 'view_image':
                return Done('ok', self.view_image(arguments))
            raise ToolError(f'unsupported call: {_tool_label(tool)}')
        except ToolError as error:
            self.record(invocation, b'', {'error': str(error)}, time.monotonic() - started)
            return Done('error', str(error))
        except Deadline:
            # The run ends at its deadline; the cell is closed with it.
            self.record(invocation, b'', {'stop': 'wall_deadline'}, time.monotonic() - started)
            return Done('error', 'stopped at the learning deadline')

    def view_image(self, arguments):
        """`ViewImageHandler::handle_call` for a model with image input and original detail. Paths
        outside the capsule are refused; the file itself is read, as Codex reads it, through the
        capsule sandbox (`ApplyPatch.read`), so a symlink changed after the check reaches no more
        than the learner's own commands can. Codex resizes the image when it enters the history
        (not reproduced)."""
        args = schema.parse(arguments, schema.VIEW_IMAGE_FIELDS)
        detail = args.get('detail')
        if detail not in (None, 'high', 'original'):
            raise ToolError('view_image.detail only supports `high` or `original`; omit `detail` for default high '
                            f'resized behavior, got `{detail}`')
        if args.get('environment_id') is not None:
            raise ToolError('view_image is unavailable in this session')
        path = os.path.join(self.capsule, args['path'])
        real = os.path.realpath(path)
        if not (real == str(self.capsule) or real.startswith(str(self.capsule) + os.sep)):
            raise ToolError(f'unable to locate image at `{path}`: Operation not permitted (os error 1)')
        try:
            os.stat(path)
        except OSError as error:
            raise ToolError(f'unable to locate image at `{path}`: {os.strerror(error.errno)} (os error {error.errno})')
        if not os.path.isfile(path):
            raise ToolError(f'image path `{path}` is not a file')
        data, = self.patcher.read([path])
        if data is None:
            raise ToolError(f'image path `{path}` is not a file')
        if isinstance(data, int):
            raise ToolError(f'unable to read image at `{path}`: {os.strerror(data)} (os error {data})')
        if not (data.startswith(_IMAGE_MAGIC) or (data[:4] == b'RIFF' and data[8:12] == b'WEBP')):
            raise ToolError('unable to process image: invalid or unsupported image data')
        return {'image_url': 'data:application/octet-stream;base64,' + base64.b64encode(data).decode(),
                'detail': 'original' if detail == 'original' else 'high'}


def sleep_arguments(arguments):
    args = schema.parse(arguments, schema.SLEEP_FIELDS, deny_unknown=True)
    if not 1 <= args['duration_ms'] <= MAX_SLEEP_DURATION_MS:
        raise ToolError(f'duration_ms must be between 1 and {MAX_SLEEP_DURATION_MS}')
    return args['duration_ms']


def sleep_output(seconds, interrupted):
    message = 'Sleep interrupted by new input.' if interrupted else 'Sleep completed.'
    return f'Wall time: {seconds:.4f} seconds\n{message}'


def request_user_input(arguments):
    """`RequestUserInputAsyncHandler`: validate, show nothing (no user is attached), accept. The
    messages for malformed questions are this harness's; Codex reports serde's."""
    args = schema.parse(arguments, schema.REQUEST_USER_INPUT_FIELDS, deny_unknown=True)
    questions = args['questions']
    for index, question in enumerate(questions):
        if not isinstance(question, dict) or not isinstance(question.get('title'), str) \
                or set(question) - {'title', 'options'}:
            raise ToolError('failed to parse function arguments: invalid question at index ' + str(index))
        options = question.get('options')
        if options is not None and (not isinstance(options, list) or not all(isinstance(o, str) for o in options)):
            raise ToolError('failed to parse function arguments: invalid options at index ' + str(index))
    if not questions:
        raise ToolError('questions must not be empty')
    for question in questions:
        if not question['title'].strip():
            raise ToolError('question titles must not be empty')
        options = question.get('options')
        if options is not None and (not options or any(not option.strip() for option in options)):
            raise ToolError('options must contain at least one non-empty answer')
    return '{"accepted":true}'


def wait_arguments(arguments):
    """`ExecWaitArgs`: (cell_id, yield_time_ms, max_tokens, terminate)."""
    args = schema.parse(arguments, schema.WAIT_FIELDS)
    return (args['cell_id'], args.get('yield_time_ms', 10_000), args.get('max_tokens'),
            bool(args.get('terminate', False)))


def notification_item(call_id, text):
    """`CoreTurnHost::notify`: an extra exec output, truncated like a tool output in the history."""
    from .code_mode import history_output
    return {'type': 'custom_tool_call_output', 'call_id': call_id, 'name': PUBLIC_TOOL_NAME,
            'output': history_output(text)}
