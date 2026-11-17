"""Codex 0.160's code mode as the model sees it for gpt-6.1-sol (`tool_mode: code_mode_only`).

Contains code copied or ported from OpenAI Codex 0.160.0 (`codex-rs`, Apache-2.0; see
`LICENSE-codex` and `NOTICE` in this directory), modified for this harness:

- `code-mode-protocol/src/description.rs`: the exec and wait description templates and the
  image helper text (verbatim), `parse_exec_source` with its error texts,
  `build_exec_tool_description`, `normalize_code_mode_identifier`, `render_code_mode_sample`.
- `code-mode-protocol/src/json_schema_types.rs`: `render_json_schema_to_typescript`, without
  local `$ref` expansion and render budgets, which the nested schemas here never reach.
- `core/src/tools/code_mode/execute_spec.rs` (exec grammar), `wait_spec.rs`, `mod.rs`
  (`handle_runtime_response`, `format_script_status`, `truncate_code_mode_result`), `output.rs`
  (result header).
- `core/src/tools/handlers/shell_spec.rs` (unified exec output schema), `view_image_spec.rs`,
  `current_time.rs`, `sleep.rs`, `request_user_input_async.rs`; `prompts/src/model_messages.rs`
  (request_user_input_async description).
- `core/src/tools/spec_plan.rs` (nested tool order, namespace merge),
  `utils/output-truncation/src/lib.rs` (content item truncation).

The JavaScript itself runs in Codex's own runtime, the pinned `codex-code-mode-host`
(`code_mode_host.py`); this module is the tool surface and the output formatting around it.
"""
import json

from .patch_tool import NAME as PATCH_NAME, TOOL as PATCH_TOOL
from .unified_exec import WRITE_STDIN, exec_command_tool, truncate_tokens

PUBLIC_TOOL_NAME, WAIT_TOOL_NAME = 'exec', 'wait'
CODE_MODE_PRAGMA_PREFIX = '// @exec:'
DEFAULT_EXEC_YIELD_TIME_MS = 30_000  # code-mode-protocol `runtime.rs`; sent with every execute
DEFAULT_WAIT_YIELD_TIME_MS = 10_000
DEFAULT_MAX_OUTPUT_TOKENS = 10_000   # `resolve_max_tokens(None)`
POLICY_TOKENS = 10_000               # catalog truncation_policy {"mode": "tokens", "limit": 10000}
HISTORY_TOKENS = 12_000              # `with_serialization_allowance`: the policy times 1.2
MAX_JS_SAFE_INTEGER = (1 << 53) - 1
EXEC_COMMAND = exec_command_tool(allow_login_shell=False)  # our Codex runs: allow_login_shell=false

# --- description.rs (verbatim) ------------------------------------------------------------------
LEGACY_IMAGE_HELPER_DESCRIPTION = '`image(imageUrlOrItem: string | { image_url: string; detail?: "auto" | "low" | "high" | "original" | null } | ImageContent, detail?: "auto" | "low" | "high" | "original" | null)`: Appends an image item. `image_url` should be a base64-encoded `data:` URL. To forward an MCP tool image, pass an individual `ImageContent` block from `result.content`, for example `image(result.content[0])`. MCP image blocks may request detail with `_meta: { "codex/imageDetail": "original" }`. When provided, the second `detail` argument overrides any detail embedded in the first argument.'  # noqa: E501
EXEC_DESCRIPTION_TEMPLATE = '''Run JavaScript code to orchestrate/compose tool calls
- Evaluates the provided JavaScript code in a fresh V8 isolate as an async module.
- All nested tools are available on the global `tools` object, for example `await tools.exec_command(...)`. Tool names are exposed as normalized JavaScript identifiers, for example `await tools.mcp__ologs__get_profile(...)`.
- Nested tool methods take either a string or an object as their input argument.
- Nested tools return either an object or a string, based on the description.
- Runs raw JavaScript -- no Node, no file system, no network access, no console.
- Accepts raw JavaScript source text, not JSON, quoted strings, or markdown code fences.
- You may optionally start the tool input with a first-line pragma like `// @exec: {"yield_time_ms": 10000, "max_output_tokens": 1000}`.
- `yield_time_ms` asks `exec` to yield early if the script is still running. Defaults to {{ default_exec_yield_time_ms }} ms.
- `max_output_tokens` sets the token budget for direct `exec` results. Defaults to 10000 tokens.
- When the JS code is fully evaluated, the isolate's lifetime ends and unawaited promises are silently discarded.

- Global helpers:
- `exit()`: Immediately ends the current script successfully (like an early return from the top level).
- `text(value: string | number | boolean | undefined | null)`: Appends a text item. Non-string values are stringified with `JSON.stringify(...)` when possible.
- {{ image_helper }}
- `audio(audioUrlOrItem: string | { audio_url: string } | AudioContent)`: Appends an audio item. `audio_url` should be a base64-encoded `data:` URL. To forward an MCP tool audio block, pass an individual `AudioContent` block from `result.content`, for example `audio(result.content[0])`.
- `generatedImage(result: { image_url: string; output_hint?: string })`: Appends an image-generation result and its optional output hint. HTTP(S) URLs are not supported.
- `store(key: string, value: any)`: stores a serializable value under a string key for later `exec` calls in the same session.
- `load(key: string)`: returns the stored value for a string key, or `undefined` if it is missing.
- `notify(value: string | number | boolean | undefined | null)`: immediately injects an extra `custom_tool_call_output` for the current `exec` call. Values are stringified like `text(...)`.
- `setTimeout(callback: () => void, delayMs?: number)`: schedules a callback to run later and returns a timeout id. Pending timeouts do not keep `exec` alive by themselves; await an explicit promise if you need to wait for one.
- `clearTimeout(timeoutId?: number)`: cancels a timeout created by `setTimeout`.
- `ALL_TOOLS`: metadata for the enabled nested tools as `{ name, description }` entries.
- `yield_control()`: yields the accumulated output to the model immediately while the script keeps running.'''  # noqa: E501
WAIT_DESCRIPTION_TEMPLATE = '''- Use `wait` only after `exec` returns `Script running with cell ID ...`.
- `cell_id` identifies the running `exec` cell to resume.
- `yield_time_ms` controls how long to wait for more output before yielding again. Defaults to 10000 ms.
- `max_tokens` limits how much new output this wait call returns. Defaults to 10000 tokens.
- `terminate: true` stops the running cell; false or omitted waits for output.
- `wait` returns only the new output since the last yield, or the final completion or termination result for that cell.
- If the cell is still running, `wait` may yield again with the same `cell_id`.
- If the cell has already finished, `wait` returns the completed result and closes the cell.'''

# --- execute_spec.rs (verbatim grammar) ---------------------------------------------------------
CODE_MODE_FREEFORM_GRAMMAR = r'''
start: pragma_source | plain_source
pragma_source: PRAGMA_LINE NEWLINE SOURCE
plain_source: SOURCE

PRAGMA_LINE: /[ \t]*\/\/ @exec:[^\r\n]*/
NEWLINE: /\r?\n/
SOURCE: /[\s\S]+/
'''


# --- json_schema_types.rs -----------------------------------------------------------------------

def normalize_code_mode_identifier(tool_key):
    identifier = ''.join(
        ch if ch in '_$' or (ch.isascii() and (ch.isalpha() if index == 0 else ch.isalnum())) else '_'
        for index, ch in enumerate(tool_key))
    return identifier or '_'


def _literal(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))


def _property_name(name):
    return name if normalize_code_mode_identifier(name) == name else json.dumps(name, ensure_ascii=False)


def render_json_schema_to_typescript(schema):
    if schema is True:
        return 'unknown'
    if schema is False:
        return 'never'
    if not isinstance(schema, dict):
        return 'unknown'
    if 'const' in schema:
        return _literal(schema['const'])
    if isinstance(schema.get('enum'), list) and schema['enum']:
        return ' | '.join(_literal(value) for value in schema['enum'])
    for key in ('anyOf', 'oneOf'):
        if isinstance(schema.get(key), list) and schema[key]:
            return ' | '.join(render_json_schema_to_typescript(v) for v in schema[key])
    if isinstance(schema.get('allOf'), list) and schema['allOf']:
        parts = [render_json_schema_to_typescript(v) for v in schema['allOf']]
        return ' & '.join(f'({p})' if ' | ' in p else p for p in parts)
    kind = schema.get('type')
    if isinstance(kind, list):
        rendered = [_type_keyword(schema, k) for k in kind if isinstance(k, str)]
        if rendered:
            return ' | '.join(rendered)
    if isinstance(kind, str):
        return _type_keyword(schema, kind)
    if {'properties', 'additionalProperties', 'required'} & schema.keys():
        return _object(schema)
    if 'items' in schema or 'prefixItems' in schema:
        return _array(schema)
    return 'unknown'


def _type_keyword(schema, kind):
    return {'string': 'string', 'number': 'number', 'integer': 'number', 'boolean': 'boolean',
            'null': 'null'}.get(kind) or (_array(schema) if kind == 'array' else
                                          _object(schema) if kind == 'object' else 'unknown')


def _array(schema):
    if 'items' in schema:
        return f'Array<{render_json_schema_to_typescript(schema["items"])}>'
    if isinstance(schema.get('prefixItems'), list) and schema['prefixItems']:
        return '[' + ', '.join(render_json_schema_to_typescript(i) for i in schema['prefixItems']) + ']'
    return 'unknown[]'


def _additional_properties(schema, properties, prefix):
    if 'additionalProperties' in schema:
        extra = schema['additionalProperties']
        if extra is False:
            return []
        kind = 'unknown' if extra is True else render_json_schema_to_typescript(extra)
        return [f'{prefix}[key: string]: {kind};']
    return [f'{prefix}[key: string]: unknown;'] if not properties else []


def _object(schema):
    required = [r for r in schema.get('required') or [] if isinstance(r, str)]
    properties = schema.get('properties') if isinstance(schema.get('properties'), dict) else {}
    ordered = sorted(properties.items())

    def prop(name, value):
        optional = '' if name in required else '?'
        return f'{_property_name(name)}{optional}: {render_json_schema_to_typescript(value)};'

    if any(isinstance(v, dict) and isinstance(v.get('description'), str) and v['description'] for _, v in ordered):
        lines = ['{']
        for name, value in ordered:
            description = value.get('description') if isinstance(value, dict) else None
            if isinstance(description, str):
                lines += [f'  // {line.strip()}' for line in description.splitlines() if line.strip()]
            lines.append('  ' + prop(name, value))
        lines += _additional_properties(schema, properties, '  ')
        lines.append('}')
        return '\n'.join(lines)
    lines = [prop(name, value) for name, value in ordered] + _additional_properties(schema, properties, '')
    return '{ ' + ' '.join(lines) + ' }' if lines else '{}'


# --- the nested tools (`collect_code_mode_tool_definitions`) ------------------------------------

UNIFIED_EXEC_OUTPUT_SCHEMA = {  # shell_spec.rs `unified_exec_output_schema`
    'type': 'object',
    'properties': {
        'chunk_id': {'type': 'string', 'description': 'Chunk identifier included when the response reports one.'},
        'wall_time_seconds': {'type': 'number', 'description': 'Elapsed wall time spent waiting for output in seconds.'},
        'exit_code': {'type': 'number', 'description': 'Process exit code when the command finished during this call.'},
        'session_id': {'type': 'number', 'description': 'Session identifier to pass to write_stdin when the process is '
                                                         'still running.'},
        'original_token_count': {'type': 'number', 'description': 'Approximate token count before output truncation.'},
        'output': {'type': 'string', 'description': 'Command output text, possibly truncated.'},
    },
    'required': ['wall_time_seconds', 'output'], 'additionalProperties': False,
}
VIEW_IMAGE = {  # view_image_spec.rs with can_request_original_image_detail, no environment id
    'name': 'view_image',
    'description': 'View a local image file from the filesystem when visual inspection is needed. Use this for '
                   'images already available on disk.',
    'parameters': {'type': 'object', 'properties': {
        'detail': {'type': 'string', 'enum': ['high', 'original'],
                   'description': 'Image detail level. Defaults to `high`; use `original` to preserve exact '
                                  'resolution.'},
        'path': {'type': 'string', 'description': 'Local filesystem path to an image file.'}},
        'required': ['path'], 'additionalProperties': False},
    'output_schema': {'type': 'object', 'properties': {
        'image_url': {'type': 'string', 'description': 'Data URL for the loaded image.'},
        'detail': {'type': 'string', 'enum': ['high', 'original'],
                   'description': 'Image detail hint returned by view_image. Returns `high` for default resized '
                                  'behavior or `original` when original resolution is preserved.'}},
        'required': ['image_url', 'detail'], 'additionalProperties': False},
}
CLOCK_NAMESPACE = {'name': 'clock', 'description': 'Tools for reading and waiting on time.'}
CURR_TIME = {  # current_time.rs
    'name': 'curr_time', 'description': 'Return the current time in UTC.',
    'parameters': {'type': 'object', 'properties': {}, 'additionalProperties': False},
    'output_schema': {'type': 'object', 'properties': {
        'current_time': {'type': 'string', 'description': 'Current UTC time formatted as YYYY-MM-DD HH:MM:SS UTC.'}},
        'required': ['current_time'], 'additionalProperties': False},
}
MAX_SLEEP_DURATION_MS = 12 * 60 * 60 * 1000
SLEEP = {  # sleep.rs `create_sleep_tool`
    'type': 'function', 'name': 'sleep',
    'description': 'Pause execution for a specified duration. The sleep ends early when new input arrives for the '
                   'active turn. Returns the elapsed wall-clock time.',
    'strict': False,
    'parameters': {'type': 'object', 'properties': {'duration_ms': {
        'type': 'number',
        'description': f'How long to sleep in milliseconds. Must be between 1 and {MAX_SLEEP_DURATION_MS}.'}},
        'required': ['duration_ms'], 'additionalProperties': False},
}
REQUEST_USER_INPUT_ASYNC = {  # request_user_input_async.rs, prompts/src/model_messages.rs
    'type': 'function', 'name': 'request_user_input_async',
    'description': 'Ask the user one or more questions during ongoing work. Use this tool only to request missing '
                   'information, preferences, constraints, clarification, or approval. The tool returns immediately '
                   'without ending the turn or waiting for a reply; any reply arrives asynchronously as a new user '
                   'message. Keep questions concise, self-contained, and easy to understand, using a level of detail '
                   'appropriate to the user and task. The UI always allows a free-text answer, including when '
                   'suggested options are provided. A preselected option is not submitted automatically.',
    'strict': False,
    'parameters': {'type': 'object', 'properties': {'questions': {
        'type': 'array',
        'description': 'One or more self-contained questions to present together, in display order.',
        'items': {'type': 'object', 'properties': {
            'options': {'type': 'array',
                        'description': 'Suggested answers, in display order. Put the recommended answer first; the '
                                       'first option is preselected by default. The user can select one option or '
                                       'enter a free-text answer. Do not include an Other option or a free-text '
                                       'placeholder; the UI provides free-text input automatically. Omit options for '
                                       'a free-text-only question.',
                        'items': {'type': 'string'}, 'minItems': 1},
            'title': {'type': 'string', 'description': 'The complete question shown to the user, including any '
                                                       'context needed to answer it.'}},
            'required': ['title'], 'additionalProperties': False},
        'minItems': 1}}, 'required': ['questions'], 'additionalProperties': False},
}
WAIT = {  # wait_spec.rs `create_wait_tool(None, None)`
    'type': 'function', 'name': WAIT_TOOL_NAME,
    'description': f'Waits on a yielded `{PUBLIC_TOOL_NAME}` cell and returns new output or completion.\n'
                   + WAIT_DESCRIPTION_TEMPLATE.strip(),
    'strict': False,
    'parameters': {'type': 'object', 'properties': {
        'cell_id': {'type': 'string', 'description': 'Identifier of the running exec cell.'},
        'max_tokens': {'type': 'number', 'description': 'Output token budget for this wait call. Defaults to 10000 '
                                                        'tokens.'},
        'terminate': {'type': 'boolean', 'description': 'True stops the running exec cell; false or omitted waits for '
                                                        'output.'},
        'yield_time_ms': {'type': 'number', 'description': 'Wait before yielding more output. Defaults to 10000 ms.'}},
        'required': ['cell_id'], 'additionalProperties': False},
}


def _definition(name, description, kind, input_schema=None, output_schema=None, namespace=None, tool=None):
    return {'name': name, 'tool_name': {'name': tool or name, 'namespace': namespace}, 'description': description,
            'kind': kind, 'input_schema': input_schema, 'output_schema': output_schema}


# The nested tools Codex 0.160 enables for gpt-6.1-sol under our Codex backend's configuration,
# in `compare_code_mode_tools` order: tools without a namespace by name, then each namespace.
NESTED_TOOLS = [
    _definition(PATCH_NAME, PATCH_TOOL['description'], 'freeform'),
    _definition('exec_command', EXEC_COMMAND['description'], 'function', EXEC_COMMAND['parameters'],
                UNIFIED_EXEC_OUTPUT_SCHEMA),
    _definition('view_image', VIEW_IMAGE['description'], 'function', VIEW_IMAGE['parameters'],
                VIEW_IMAGE['output_schema']),
    _definition('write_stdin', WRITE_STDIN['description'], 'function', WRITE_STDIN['parameters'],
                UNIFIED_EXEC_OUTPUT_SCHEMA),
    _definition('clock__curr_time', CURR_TIME['description'], 'function', CURR_TIME['parameters'],
                CURR_TIME['output_schema'], namespace='clock', tool='curr_time'),
]
NAMESPACE_DESCRIPTIONS = {'clock': CLOCK_NAMESPACE['description']}


def render_code_mode_sample(definition):
    """`render_code_mode_sample_for_definition`: the description with its TypeScript declaration."""
    if definition['kind'] == 'function':
        input_name = 'args'
        input_type = (render_json_schema_to_typescript(definition['input_schema'])
                      if definition['input_schema'] is not None else 'unknown')
    else:
        input_name, input_type = 'input', 'string'
    output_type = (render_json_schema_to_typescript(definition['output_schema'])
                   if definition['output_schema'] is not None else 'unknown')
    declaration = (f'declare const tools: {{ {normalize_code_mode_identifier(definition["name"])}'
                   f'({input_name}: {input_type}): Promise<{output_type}>; }};')
    return f'{definition["description"]}\n\nexec tool declaration:\n```ts\n{declaration}\n```'


def build_exec_tool_description(enabled_tools=NESTED_TOOLS, namespaces=NAMESPACE_DESCRIPTIONS,
                                default_exec_yield_time_ms=DEFAULT_EXEC_YIELD_TIME_MS):
    """`build_exec_tool_description` for `code_mode_only`, visible image detail, no deferred tools,
    no MCP tools and no catalog overrides (the pinned catalog has no `code_mode` messages)."""
    sections = [EXEC_DESCRIPTION_TEMPLATE
                .replace('{{ default_exec_yield_time_ms }}', str(default_exec_yield_time_ms))
                .replace('{{ image_helper }}', LEGACY_IMAGE_HELPER_DESCRIPTION)]
    nested, current = [], None
    for tool in enabled_tools:
        namespace = tool['tool_name']['namespace'] if tool['tool_name']['namespace'] in namespaces else None
        if namespace != current:
            if namespace is not None and namespaces[namespace].strip():
                nested.append(f'## {namespace}\n{namespaces[namespace].strip()}')
            current = namespace
        global_name = normalize_code_mode_identifier(tool['name'])
        heading = f'### `{global_name}`' if global_name == tool['name'] else f'### `{global_name}` (`{tool["name"]}`)'
        sample = render_code_mode_sample(tool).strip()
        nested.append(f'{heading}\n{sample}' if sample else heading)
    if nested:
        sections.append('\n\n'.join(nested))
    return '\n\n'.join(sections)


def host_tool_definitions():
    """The `enabled_tools` of every execute request (`execute_handler.rs`): sorted by name, each
    description augmented with its declaration (and its namespace description,
    `IndirectNamespacePrefixes::apply_code_mode`), schemas omitted."""
    tools = []
    for tool in sorted(NESTED_TOOLS, key=lambda t: t['name']):
        description = render_code_mode_sample(tool)
        namespace = tool['tool_name']['namespace']
        if namespace in NAMESPACE_DESCRIPTIONS:
            description = f'{NAMESPACE_DESCRIPTIONS[namespace]}\n\n{description}'
        tools.append({**tool, 'description': description, 'input_schema': None, 'output_schema': None})
    return tools


EXEC = {'type': 'custom', 'name': PUBLIC_TOOL_NAME, 'description': build_exec_tool_description(),
        'format': {'type': 'grammar', 'syntax': 'lark', 'definition': CODE_MODE_FREEFORM_GRAMMAR}}
# The model-visible tools in Codex's Responses Lite form (`merge_into_namespaces`): `exec` and
# `wait` lead the default namespace (`prepend_trusted`), then the direct-only tools; the clock
# namespace holds only `sleep`, because `curr_time` is reachable only from code mode.
TOOLS = [{'type': 'namespace', 'name': 'functions', 'description': '',
          'tools': [EXEC, WAIT, REQUEST_USER_INPUT_ASYNC]},
         {'type': 'namespace', **CLOCK_NAMESPACE, 'tools': [SLEEP]}]
# (namespace, name) of every call the model may make.
CALLS = {(None, PUBLIC_TOOL_NAME): 'custom', (None, WAIT_TOOL_NAME): 'function',
         (None, 'request_user_input_async'): 'function', ('clock', 'sleep'): 'function'}


def parse_exec_source(text):
    """`parse_exec_source`: (code, yield_time_ms, max_output_tokens) or ValueError(model text)."""
    if not text.strip():
        raise ValueError('exec expects raw JavaScript source text (non-empty). Provide JS only, optionally with '
                         'first-line `// @exec: {"yield_time_ms": 10000, "max_output_tokens": 1000}`.')
    first, _, rest = text.partition('\n')
    trimmed = first.lstrip()
    if not trimmed.startswith(CODE_MODE_PRAGMA_PREFIX):
        return text, None, None
    if not rest.strip():
        raise ValueError('exec pragma must be followed by JavaScript source on subsequent lines')
    directive = trimmed[len(CODE_MODE_PRAGMA_PREFIX):].strip()
    shape = ('exec pragma must be a JSON object with supported fields `yield_time_ms` and '
             '`max_output_tokens`')
    if not directive:
        raise ValueError(shape)
    try:
        value = json.loads(directive)
    except ValueError as error:
        # serde_json's own message differs in wording; the prefix is Codex's.
        raise ValueError('exec pragma must be valid JSON with supported fields `yield_time_ms` and '
                         f'`max_output_tokens`: {error}') from None
    if not isinstance(value, dict):
        raise ValueError(shape)
    for key in value:
        if key not in ('yield_time_ms', 'max_output_tokens'):
            raise ValueError(f'exec pragma only supports `yield_time_ms` and `max_output_tokens`; got `{key}`')
    parsed = {}
    for key in ('yield_time_ms', 'max_output_tokens'):
        item = value.get(key)
        if item is None:
            parsed[key] = None
        elif type(item) is not int or item < 0 or item >= 1 << 64:
            raise ValueError('exec pragma fields `yield_time_ms` and `max_output_tokens` must be non-negative safe '
                             f'integers: invalid value for `{key}`')
        elif item > MAX_JS_SAFE_INTEGER:
            raise ValueError(f'exec pragma field `{key}` must be a non-negative safe integer')
        else:
            parsed[key] = item
    return rest, parsed['yield_time_ms'], parsed['max_output_tokens']


# --- results (`handle_runtime_response`, `output.rs`, output truncation) --------------------------

def approx_token_count(text):
    return (len(text.encode()) + 3) // 4


def rust_line_count(text):
    """`str::lines().count()`."""
    return text.count('\n') + (0 if not text or text.endswith('\n') else 1)


def formatted_truncate_text(text, tokens):
    if len(text.encode()) <= 4 * tokens:
        return text
    return (f'Warning: truncated output (original token count: {approx_token_count(text)})\n'
            f'Total output lines: {rust_line_count(text)}\n\n{truncate_tokens(text, tokens)}')


def truncate_items(items, tokens):
    """`truncate_function_output_items_with_policy` with a token policy (images pass through)."""
    out, remaining, omitted = [], tokens, 0
    for item in items:
        if item['type'] != 'input_text':
            out.append(item)
            continue
        text = item['text']
        if not text:
            continue
        if remaining == 0:
            omitted += 1
            continue
        cost = approx_token_count(text)
        if cost <= remaining:
            out.append(item)
            remaining -= cost
        else:
            snippet = truncate_tokens(text, remaining)
            if snippet:
                out.append({'type': 'input_text', 'text': snippet})
            else:
                omitted += 1
            remaining = 0
    if omitted:
        out.append({'type': 'input_text', 'text': f'[omitted {omitted} text items ...]'})
    return out


def truncate_code_mode_result(items, max_output_tokens):
    tokens = DEFAULT_MAX_OUTPUT_TOKENS if max_output_tokens is None else max_output_tokens
    if all(item['type'] == 'input_text' for item in items):
        combined = '\n'.join(item['text'] for item in items)
        if not items or len(combined.encode()) <= 4 * tokens:
            return items
        return [{'type': 'input_text', 'text': formatted_truncate_text(combined, tokens)}]
    return truncate_items(items, tokens)


def _content_item(item):
    """`into_function_call_output_content_items`: images carry Codex's default detail."""
    if item['type'] == 'input_image':
        return {'type': 'input_image', 'image_url': item['image_url'], 'detail': item.get('detail') or 'high'}
    return dict(item)


def runtime_output(response, max_output_tokens, wall_seconds):
    """The model-visible output of one exec or wait result: `handle_runtime_response`, the
    `CodeModeToolOutput` header, `function_tool_response` (a lone text item becomes a string)
    and the history truncation every recorded tool output receives."""
    (kind, body), = response.items()
    if kind == 'Yielded':
        status = f'Script running with cell ID {body["cell_id"]}'
    elif kind == 'Terminated':
        status = 'Script terminated'
    else:
        status = 'Script completed' if body.get('error_text') is None else 'Script failed'
    items = [_content_item(item) for item in body['content_items']]
    if kind == 'Result' and body.get('error_text') is not None:
        items.append({'type': 'input_text', 'text': f'Script error:\n{body["error_text"]}'})
    items = truncate_code_mode_result(items, max_output_tokens)
    seconds = int(wall_seconds * 10 + 0.5) / 10  # f32 `round()`: half away from zero
    items.insert(0, {'type': 'input_text', 'text': f'{status}\nWall time {seconds:.1f} seconds\nOutput:\n'})
    return history_output(items)


def history_output(items):
    """`record_item_with_metadata`: tool outputs enter the history truncated to 12,000 tokens."""
    if isinstance(items, str):
        return truncate_tokens(items, HISTORY_TOKENS)
    items = truncate_items(items, HISTORY_TOKENS)
    if len(items) == 1 and items[0]['type'] == 'input_text':
        return items[0]['text']
    return items
