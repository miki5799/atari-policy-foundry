"""Codex's argument parsing errors for function tools (`parse_arguments` in codex-rs
`core/src/tools/handlers/mod.rs`: `failed to parse function arguments: {serde_json error}`).

Restates serde_json's messages for the argument structs of the custom learner's tools (codex-rs
0.160.0, Apache-2.0, see `LICENSE-codex`; modified): unknown fields are ignored unless the struct
denies them, the first ill-typed member in input order fails, missing required fields are
reported at the end of the object. Positions are those of the parsed text: the model's own
arguments for direct calls, the compact serialization for calls from code mode
(`serialize_function_tool_arguments`).
"""
import json

from .unified_exec import ToolError

_EXPECTED = {'string': 'a string', 'bool': 'a boolean', 'i32': 'i32', 'u64': 'u64', 'usize': 'usize',
             'strings': 'a sequence', 'sequence': 'a sequence'}
_RANGES = {'i32': (-(1 << 31), (1 << 31) - 1), 'u64': (0, (1 << 64) - 1), 'usize': (0, (1 << 64) - 1)}


def _unexpected(value):
    if value is None:
        return 'null'
    if isinstance(value, bool):
        return f'boolean `{"true" if value else "false"}`'
    if isinstance(value, int):
        return f'integer `{value}`'
    if isinstance(value, float):
        return f'floating point `{value!r}`'
    if isinstance(value, str):
        return f'string {json.dumps(value, ensure_ascii=False)}'
    return 'sequence' if isinstance(value, list) else 'map'


def _problem(kind, value):
    """None if `value` deserializes as `kind`, else serde's message."""
    if isinstance(kind, tuple):  # an enum of unit variants
        if not isinstance(value, str):
            return f'invalid type: {_unexpected(value)}, expected {kind[1]}'
        if value not in kind[0]:
            variants = ', '.join(f'`{v}`' for v in kind[0])
            return f'unknown variant `{value}`, expected {"one of " if len(kind[0]) > 1 else ""}{variants}'
        return None
    if kind == 'string':
        ok = isinstance(value, str)
    elif kind == 'bool':
        ok = isinstance(value, bool)
    elif kind in _RANGES:
        if isinstance(value, int) and not isinstance(value, bool):
            low, high = _RANGES[kind]
            return None if low <= value <= high else f'invalid value: integer `{value}`, expected {kind}'
        ok = False
    elif kind == 'strings':
        if not isinstance(value, list):
            ok = False
        else:
            bad = next((item for item in value if not isinstance(item, str)), None)
            return None if bad is None and all(isinstance(i, str) for i in value) else \
                f'invalid type: {_unexpected(bad)}, expected a string'
    else:
        ok = True
    return None if ok else f'invalid type: {_unexpected(value)}, expected {_EXPECTED[kind]}'


def _members(text):
    """(name, value, end offset of the value, end offset of the name) per member of a top-level
    JSON object, and the offset just past its closing brace."""
    decoder, ws = json.JSONDecoder(), ' \t\n\r'
    index = len(text) - len(text.lstrip(ws)) + 1
    members = []
    while True:
        while text[index] in ws + ',':
            index += 1
        if text[index] == '}':
            return members, index + 1
        name, index = decoder.raw_decode(text, index)
        key_end = index
        while text[index] in ws + ':':
            index += 1
        value, index = decoder.raw_decode(text, index)
        members.append((name, value, index, key_end))


def _at(text, offset):
    """serde_json's `line N column M` for a character offset (columns count bytes)."""
    before = text[:offset]
    line = before.count('\n') + 1
    return f'at line {line} column {len(before.rpartition(chr(10))[2].encode())}'


def parse(arguments, fields, *, deny_unknown=False):
    """Decode `arguments` (a JSON text) against `fields` = {name: (kind, required, optional)};
    `optional` fields accept null. Raises ToolError with Codex's message."""
    try:
        value = json.loads(arguments)
    except ValueError as error:
        raise ToolError(f'failed to parse function arguments: {error.msg.lower()} at line {error.lineno} '
                        f'column {error.colno}') from None
    if not isinstance(value, dict):
        raise ToolError(f'failed to parse function arguments: invalid type: {_unexpected(value)}, expected '
                        f'struct {_at(arguments, len(arguments.rstrip()))}')
    members, end = _members(arguments)
    for name, item, offset, key_end in members:
        if name not in fields:
            if deny_unknown:
                expected = ', '.join(f'`{f}`' for f in fields)
                raise ToolError(f'failed to parse function arguments: unknown field `{name}`, expected '
                                f'{"one of " if len(fields) > 1 else ""}{expected} {_at(arguments, key_end)}')
            continue
        kind, _, optional = fields[name]
        if item is None and optional:
            continue
        problem = _problem(kind, item)
        if problem is not None:
            raise ToolError(f'failed to parse function arguments: {problem} {_at(arguments, offset)}')
    for name, (_, required, _) in fields.items():
        if required and name not in value:
            raise ToolError(f'failed to parse function arguments: missing field `{name}` {_at(arguments, end)}')
    return value


def compact(value):
    """`serde_json::to_string` of a code-mode argument object."""
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))


SANDBOX_PERMISSIONS = (('use_default', 'require_escalated', 'with_additional_permissions'),
                       'enum SandboxPermissions')
EXEC_COMMAND_FIELDS = {
    'cmd': ('string', True, False), 'workdir': ('string', False, True), 'shell': ('string', False, True),
    'login': ('bool', False, True), 'tty': ('bool', False, False), 'yield_time_ms': ('u64', False, False),
    'timeout_ms': ('u64', False, True), 'max_output_tokens': ('usize', False, True),
    'sandbox_permissions': (SANDBOX_PERMISSIONS, False, True), 'justification': ('string', False, True),
    'prefix_rule': ('strings', False, True), 'environment_id': ('string', False, True),
}
WRITE_STDIN_FIELDS = {'session_id': ('i32', True, False), 'chars': ('string', False, False),
                      'yield_time_ms': ('u64', False, False), 'max_output_tokens': ('usize', False, True)}
WAIT_FIELDS = {'cell_id': ('string', True, False), 'yield_time_ms': ('u64', False, False),
               'max_tokens': ('usize', False, True), 'terminate': ('bool', False, False)}
SLEEP_FIELDS = {'duration_ms': ('u64', True, False)}
VIEW_IMAGE_FIELDS = {'path': ('string', True, False), 'environment_id': ('string', False, True),
                     'detail': ('string', False, True)}
REQUEST_USER_INPUT_FIELDS = {'questions': ('sequence', True, False)}
