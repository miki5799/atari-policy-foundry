"""The complete model-facing logical request, independent of launch credentials and transport framing.

Contains code ported from OpenAI Codex 0.160.0 (`codex-rs`, Apache-2.0; see `LICENSE-codex` and
`NOTICE` in this directory), modified for this harness: the Responses Lite request
shape and fields (`core/src/client.rs` `build_responses_request`).
"""
from dataclasses import dataclass
import json
import re
import uuid

from . import metadata

ROUTE = 'siwc-responses-ws-v2'
# The `codex-0.160` profile also sends Codex 0.160's request metadata, warms the connection up
# with a `generate: false` request and falls back to HTTPS (`metadata.py`, `transport.py`);
# contracts of earlier runs and the `minimal` profile keep `ROUTE`.
CODEX_ROUTE = 'siwc-responses-ws-v3'
# Learner profiles: `codex-0.160` gives the model Codex 0.160's base instructions, opening
# context and the tools Codex 0.160 shows gpt-6.1-sol: code mode (`exec`, `wait`, run by the
# pinned `codex-code-mode-host`, `code_mode.py`) and its direct-only tools. `codex-0.160-direct`
# has the same instructions with the unified exec tools and `apply_patch` as direct function tools
# (`unified_exec.py`). `minimal` is the original short instructions and the single
# `capsule_shell` tool. Contracts without the field (earlier runs) are `minimal`.
PROFILES = ('codex-0.160', 'codex-0.160-direct', 'minimal')
DEFAULT_PROFILE = 'codex-0.160'
CODEX_PROFILES = ('codex-0.160', 'codex-0.160-direct')
# The tool surface of a Codex profile, recorded in the contract as `learner_tools`. Contracts of
# the `codex-0.160` profile without the field (runs before code mode) had the direct unified exec
# tools with the first `apply_patch` (`codex-0.160-direct-v1`: a whole-patch dry run, a 60 s
# bound, Codex's error texts only for parse, duplicate and delete errors).
LEARNER_TOOLS = {'codex-0.160': 'codex-0.160-code-mode-v1', 'codex-0.160-direct': 'codex-0.160-direct-v2'}
LEGACY_TOOLS = 'codex-0.160-direct-v1'
# Retry policy of model requests: Codex 0.160's (`events.retry_kind`). Contracts without
# this field (earlier runs) ended at the first stream or connection failure.
RETRIES = 'codex-0.160'
# The `codex-0.160` profile also falls back to HTTPS after exhausted WebSocket retries and
# retries a 401 once after a permitted token refresh (`backend.py`, `transport.py`).
CODEX_RETRIES = 'codex-0.160-https-fallback'
LIMITS = {
    'requests': (128, 1, 2048),
    'request_bytes': (1024**2, 1024, 16 * 1024**2),
    'response_bytes': (512 * 1024, 1024, 8 * 1024**2),
    'tool_seconds': (30, 1, 120),
    'tool_output_bytes': (48 * 1024, 256, 256 * 1024),
    'transcript_bytes': (64 * 1024**2, 4096, 512 * 1024**2),
}
# Codex 0.160 has no request count or size limit, no limit on a received response, no tool
# timeout of its own (a model-chosen `yield_time_ms` only decides when a call returns) and no
# local cap on tool output beyond the unified exec buffer and token truncation that
# `unified_exec.py` reproduces. Its context is bounded by the model's token window
# (`codex_context.compaction_limit`), where it compacts (`compaction.py`). The `codex-0.160`
# profile therefore has none of these limits; `minimal` contracts keep them. The private transcript is bounded for the host's disk
# like Codex's own learner event stream, by the fixed telemetry ceiling below, not by a limit
# of the learner.
NOT_IN_CODEX = ('requests', 'request_bytes', 'response_bytes', 'tool_seconds', 'tool_output_bytes',
                'transcript_bytes')
CODEX_TRANSCRIPT_BYTES = 256 * 1024**2  # `native_stdout_bytes` of the telemetry profile

INSTRUCTIONS = (
    'Work in the fresh experiment capsule. Read AGENTS.md, RUN.md, CONDITIONS.md, and TOOLS.md first. '
    'Use capsule_shell to work with capsule files and the public experiment client. '
    'Write the selected executable policy and submit it with python3 finish.py. '
    'Your final message does not submit a policy.'
)
TOOL = {
    'type': 'function',
    'name': 'capsule_shell',
    'description': 'Run a shell command in the experiment capsule and return bounded combined output.',
    'strict': True,
    'parameters': {
        'type': 'object', 'properties': {'command': {'type': 'string'}},
        'required': ['command'], 'additionalProperties': False,
    },
}
NAMESPACE = 'capsule'
COMMAND_BYTES = 64 * 1024


class InvalidResponse(ValueError):
    pass


def _unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise InvalidResponse('Repeated JSON member')
    return result


def decode(payload):
    def reject_constant(value):
        raise InvalidResponse('Nonfinite JSON value')

    try:
        return json.loads(payload.decode('utf-8'), object_pairs_hook=_unique_fields, parse_constant=reject_constant)
    except (ValueError, RecursionError) as error:
        raise InvalidResponse('Invalid response JSON') from error


@dataclass(frozen=True)
class Config:
    """Everything the harness needs to know about one learner, independent of how the caller
    stores it. `tools` is the tool surface of a Codex profile (`LEARNER_TOOLS`) and None for
    `minimal`; `limits` holds only the limits the profile has (`NOT_IN_CODEX`)."""
    model: str
    reasoning_effort: str
    profile: str
    tools: str | None
    limits: dict
    model_route: str
    model_retries: str

    @property
    def codex(self):
        return self.tools is not None

    @property
    def code_mode(self):
        return self.tools == LEARNER_TOOLS['codex-0.160']

    def limit(self, name):
        """One learner limit; None where the profile has none (an unbounded response)."""
        if name == 'transcript_bytes':
            return self.limits.get(name, CODEX_TRANSCRIPT_BYTES)
        return self.limits.get(name)


def retries(learner_profile):
    return CODEX_RETRIES if learner_profile in CODEX_PROFILES else RETRIES


def route(learner_profile):
    return CODEX_ROUTE if learner_profile in CODEX_PROFILES else ROUTE


def _tool_call(item, codex):
    """(name, payload) of one function call: raw arguments for Codex tools, the command otherwise."""
    arguments = item.get('arguments')
    if codex == 'code':
        from .code_mode import CALLS
        namespace = item.get('namespace')
        key = (None if namespace in (None, 'functions') else namespace, item.get('name'))
        if CALLS.get(key) != 'function':
            raise InvalidResponse('Invalid or nonserial function call')
        return item['name'], arguments
    if codex:
        from .unified_exec import NAMES, NAMESPACE as CODEX_NAMESPACE
        if item.get('name') not in NAMES or item.get('namespace') not in (None, CODEX_NAMESPACE):
            raise InvalidResponse('Invalid or nonserial function call')
        # Codex has no size limit on call arguments; only a NUL byte cannot reach an exec.
        if '\x00' in arguments:
            raise InvalidResponse('Invalid function arguments')
        return item['name'], arguments
    if item.get('name') != TOOL['name'] or item.get('namespace') != NAMESPACE:
        raise InvalidResponse('Invalid or nonserial function call')
    try:
        args = decode(arguments.encode())
        command = args.get('command') if isinstance(args, dict) and set(args) == {'command'} else None
        if (not isinstance(command, str) or not command.strip() or '\x00' in command
                or len(command.encode()) > COMMAND_BYTES):
            raise InvalidResponse('Invalid shell command')
    except UnicodeError as error:
        raise InvalidResponse('Invalid function argument encoding') from error
    return item['name'], command


def next_action(response, used_call_ids, codex=False):
    """Validate the entire completed output before exposing any executable call:
    (items, None) or (items, (call_id, tool name, command or raw arguments)). `codex` is False
    (`minimal`), True (`codex-0.160-direct`) or 'code' (`codex-0.160`)."""
    items = response.get('output')
    if not isinstance(items, list) or not items:
        raise InvalidResponse('Completed response requires output items')
    action = None
    for item in items:
        if not isinstance(item, dict):
            raise InvalidResponse('Invalid output item')
        kind = item.get('type')
        if kind == 'reasoning':
            if not isinstance(item.get('encrypted_content'), str) or not item['encrypted_content']:
                raise InvalidResponse('Missing stateless reasoning continuation')
        elif kind == 'message':
            content = item.get('content')
            if (item.get('role') != 'assistant' or item.get('status') != 'completed'
                    or not isinstance(content, list) or any(
                        not isinstance(part, dict) or part.get('type') not in ('output_text', 'refusal')
                        or not isinstance(part.get('text' if part['type'] == 'output_text' else 'refusal'), str)
                        for part in content)):
                raise InvalidResponse('Invalid assistant message')
        elif kind == 'compaction' and codex:
            # Server-side compaction (`compaction.py`): an opaque item, kept in the history.
            if not isinstance(item.get('encrypted_content'), str) or not item['encrypted_content']:
                raise InvalidResponse('Invalid compaction item')
        elif kind == 'function_call':
            call_id, arguments = item.get('call_id'), item.get('arguments')
            if (action is not None or item.get('status', 'completed') != 'completed'
                    or not isinstance(call_id, str) or re.fullmatch(r'[A-Za-z0-9_-]{1,128}', call_id) is None
                    or call_id in used_call_ids or not isinstance(arguments, str)):
                raise InvalidResponse('Invalid or nonserial function call')
            action = (call_id, *_tool_call(item, codex))
        elif kind == 'custom_tool_call' and codex:
            # Freeform tools: `apply_patch` (`codex-0.160-direct`) or `exec` (`codex-0.160`); the
            # raw text is the input.
            from .patch_tool import NAME as PATCH
            from .code_mode import PUBLIC_TOOL_NAME
            from .unified_exec import NAMESPACE as CODEX_NAMESPACE
            call_id, text = item.get('call_id'), item.get('input')
            if (action is not None or item.get('status', 'completed') != 'completed'
                    or not isinstance(call_id, str) or re.fullmatch(r'[A-Za-z0-9_-]{1,128}', call_id) is None
                    or call_id in used_call_ids or not isinstance(text, str)
                    or item.get('name') != (PUBLIC_TOOL_NAME if codex == 'code' else PATCH)
                    or item.get('namespace') not in (None, CODEX_NAMESPACE)):
                raise InvalidResponse('Invalid or nonserial custom tool call')
            action = (call_id, item['name'], text)
        else:
            raise InvalidResponse('Unexpected output item type')
    return items, action


def allowed_model(value):
    # A Responses identifier has no provider prefix. Model access and reasoning
    # compatibility are checked by a separately authorized live qualification.
    return isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}', value) is not None


def wire(value):
    return json.dumps(value, ensure_ascii=True, separators=(',', ':'), allow_nan=False).encode()


def initial_history():
    return [{'role': 'user', 'content': 'Begin the policy discovery task in the capsule.'}]


def _prefix(instructions, tools, session):
    """Codex 0.160's Responses Lite prefix (`client.rs` `build_responses_request`): the tools as
    an `additional_tools` developer item and the base instructions as a developer message,
    each with an ID derived from the session and its own content, instead of the
    `tools` and `instructions` fields."""
    namespace = uuid.uuid5(uuid.NAMESPACE_OID, session)
    listed = json.dumps(tools, separators=(',', ':'))
    items = [{'type': 'additional_tools', 'id': f'at_{uuid.uuid5(namespace, listed)}',
              'role': 'developer', 'tools': tools}]
    if instructions:
        items.append({'type': 'message', 'id': f'msg_{uuid.uuid5(namespace, instructions)}', 'role': 'developer',
                      'content': [{'type': 'input_text', 'text': instructions}]})
    return items


def request(config, history, session, identity=None, *, compaction=None, tools=None, context_management=None):
    """The request fields Codex 0.160 sends for a `use_responses_lite` model with
    `default_verbosity: low` and `default_reasoning_summary: none` (gpt-6.1-sol in the
    pinned catalog). With an `identity` (the `codex-0.160` profile) the request also carries
    Codex's `client_metadata` (`metadata.py`); a local compaction request (`compaction.py`) passes
    its `CompactionTurnMetadata` as `compaction` and declares `tools=[]`, and server-side
    compaction is asked for with `context_management`."""
    if config.profile in CODEX_PROFILES:
        from .codex_context import base_instructions
        if config.code_mode:
            from .code_mode import TOOLS
        else:
            from .unified_exec import TOOLS
        instructions, tools = base_instructions(config.model), TOOLS if tools is None else tools
    else:
        instructions = INSTRUCTIONS
        tools = [{'type': 'namespace', 'name': NAMESPACE, 'description': 'Public experiment capsule tools.',
                  'tools': [TOOL]}]
    return {
        'model': config.model, 'input': [*_prefix(instructions, tools, session), *history],
        'tool_choice': 'auto', 'parallel_tool_calls': False, 'store': False, 'stream': True,
        'reasoning': {'effort': config.reasoning_effort, 'context': 'all_turns'},
        'include': ['reasoning.encrypted_content'], 'prompt_cache_key': session,
        'text': {'verbosity': 'low'},
        **({} if context_management is None else {'context_management': context_management}),
        **({} if identity is None else {'client_metadata': metadata.client_metadata(
            identity, session, 'turn' if compaction is None else 'compaction', compaction)}),
    }
