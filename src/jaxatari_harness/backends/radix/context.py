"""The complete model-facing logical request, independent of launch credentials and transport framing.

Contains code ported from OpenAI Codex 0.160.0 (`codex-rs`, Apache-2.0; see `LICENSE-codex` and
`NOTICE` in this directory), modified for this harness: the Responses Lite request
shape and fields (`core/src/client.rs` `build_responses_request`).
"""
from dataclasses import dataclass
import json
import re
from urllib.parse import urlsplit
import uuid

from . import metadata

ROUTE = 'siwc-responses-ws-v2'
# The `codex-0.160` profile also sends Codex 0.160's request metadata, warms the connection up
# with a `generate: false` request and falls back to HTTPS (`metadata.py`, `transport.py`);
# contracts of earlier runs and the `minimal` profile keep `ROUTE`.
CODEX_ROUTE = 'siwc-responses-ws-v3'
# Provider-agnostic standard OpenAI Responses API over stateless HTTPS SSE with bearer auth
# from a host environment variable (no SIWC, no WebSocket prewarm, no Responses Lite framing).
HTTPS_ROUTE = 'https-responses-sse-v1'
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
# Standard HTTPS Responses providers also back off on transient HTTP 429 rate limits.
HTTPS_RETRIES = 'https-responses-v1'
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
# (`codex_context.compaction_limit`). The `codex-0.160` profile therefore has none of these
# limits; `minimal` contracts keep them. The private transcript is bounded for the host's disk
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
    provider: dict | None = None

    @property
    def codex(self):
        return self.tools is not None

    @property
    def code_mode(self):
        return self.tools == LEARNER_TOOLS['codex-0.160']

    @property
    def https_route(self):
        return self.model_route == HTTPS_ROUTE

    def limit(self, name):
        """One learner limit; None where the profile has none (an unbounded response)."""
        if name == 'transcript_bytes':
            return self.limits.get(name, CODEX_TRANSCRIPT_BYTES)
        return self.limits.get(name)


def parse_provider(value):
    """Validate a generic HTTPS Responses provider block (`base_url`, `env_key`)."""
    if not isinstance(value, dict) or set(value) != {'base_url', 'env_key'}:
        raise ValueError('learner.provider requires exactly base_url and env_key')
    raw_url, env_key = value['base_url'], value['env_key']
    if not isinstance(raw_url, str) or not raw_url.strip():
        raise ValueError('learner.provider.base_url must be a nonempty HTTPS URL')
    parsed = urlsplit(raw_url.strip())
    if (parsed.scheme != 'https' or not parsed.hostname or parsed.username is not None
            or parsed.password is not None or parsed.query or parsed.fragment):
        raise ValueError('learner.provider.base_url must be a plain https:// URL without credentials or query')
    try:
        port = parsed.port
    except ValueError as error:
        raise ValueError('learner.provider.base_url has an invalid port') from error
    path = parsed.path.rstrip('/')
    host = f'[{parsed.hostname}]' if ':' in parsed.hostname else parsed.hostname
    netloc = f'{host}:{port}' if port is not None else host
    if not isinstance(env_key, str) or re.fullmatch(r'[A-Z][A-Z0-9_]{0,63}', env_key) is None:
        raise ValueError('learner.provider.env_key must be an uppercase environment variable name')
    return {'base_url': f'https://{netloc}{path}', 'env_key': env_key}


def endpoint_parts(base_url):
    """(host, port, tls, responses_path) for a validated HTTPS Responses `base_url`."""
    parsed = urlsplit(base_url)
    path = parsed.path.rstrip('/') + '/responses'
    return parsed.hostname, parsed.port or 443, True, path


def endpoint_url(base_url):
    return base_url.rstrip('/') + '/responses'


def retries(learner_profile, provider=None):
    if provider is not None:
        return HTTPS_RETRIES
    return CODEX_RETRIES if learner_profile in CODEX_PROFILES else RETRIES


def route(learner_profile, provider=None):
    if provider is not None:
        return HTTPS_ROUTE
    return CODEX_ROUTE if learner_profile in CODEX_PROFILES else ROUTE


def _tool_call(item, codex, standard=False):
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
    expected_namespaces = (None,) if standard else (NAMESPACE,)
    if item.get('name') != TOOL['name'] or item.get('namespace') not in expected_namespaces:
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


def next_actions(response, used_call_ids, codex=False, standard=False):
    """Validate the entire completed output before exposing any executable call:
    (items, [(call_id, tool name, command or raw arguments), ...]). `codex` is False
    (`minimal`), True (`codex-0.160-direct`) or 'code' (`codex-0.160`); `standard` selects
    standard Responses semantics (non-encrypted reasoning items, un-namespaced flat tools,
    and multiple calls per response executed serially because some gateways ignore
    `parallel_tool_calls: false`)."""
    items = response.get('output')
    if not isinstance(items, list) or not items:
        raise InvalidResponse('Completed response requires output items')
    actions = []
    seen_ids = set(used_call_ids)
    for item in items:
        if not isinstance(item, dict):
            raise InvalidResponse('Invalid output item')
        kind = item.get('type')
        if kind == 'reasoning':
            if not standard and (not isinstance(item.get('encrypted_content'), str) or not item['encrypted_content']):
                raise InvalidResponse('Missing stateless reasoning continuation')
        elif kind == 'message':
            content = item.get('content')
            status = item.get('status', 'completed') if standard else item.get('status')
            if (item.get('role') != 'assistant' or status != 'completed'
                    or not isinstance(content, list) or any(
                        not isinstance(part, dict) or part.get('type') not in ('output_text', 'refusal')
                        or not isinstance(part.get('text' if part['type'] == 'output_text' else 'refusal'), str)
                        for part in content)):
                raise InvalidResponse('Invalid assistant message')
        elif kind == 'function_call':
            call_id, arguments = item.get('call_id'), item.get('arguments')
            if ((actions and not standard) or item.get('status', 'completed') != 'completed'
                    or not isinstance(call_id, str) or re.fullmatch(r'[A-Za-z0-9_-]{1,128}', call_id) is None
                    or call_id in seen_ids or not isinstance(arguments, str)):
                raise InvalidResponse('Invalid or nonserial function call')
            seen_ids.add(call_id)
            actions.append((call_id, *_tool_call(item, codex, standard=standard)))
        elif kind == 'custom_tool_call' and codex:
            # Freeform tools: `apply_patch` (`codex-0.160-direct`) or `exec` (`codex-0.160`); the
            # raw text is the input.
            from .patch_tool import NAME as PATCH
            from .code_mode import PUBLIC_TOOL_NAME
            from .unified_exec import NAMESPACE as CODEX_NAMESPACE
            call_id, text = item.get('call_id'), item.get('input')
            if (actions or item.get('status', 'completed') != 'completed'
                    or not isinstance(call_id, str) or re.fullmatch(r'[A-Za-z0-9_-]{1,128}', call_id) is None
                    or call_id in seen_ids or not isinstance(text, str)
                    or item.get('name') != (PUBLIC_TOOL_NAME if codex == 'code' else PATCH)
                    or item.get('namespace') not in (None, CODEX_NAMESPACE)):
                raise InvalidResponse('Invalid or nonserial custom tool call')
            seen_ids.add(call_id)
            actions.append((call_id, item['name'], text))
        else:
            raise InvalidResponse('Unexpected output item type')
    return items, actions


def allowed_model(value):
    # OpenAI Responses IDs (`gpt-6.1-sol`) or provider-prefixed gateway IDs (`gwdg/glm-5.3-flash`).
    # Model access and reasoning compatibility are checked by a separately authorized live qualification.
    return (isinstance(value, str)
            and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}', value) is not None
            and not value.endswith('/') and '//' not in value and '..' not in value)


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


def request(config, history, session, identity=None):
    """Build one logical Responses request: standard OpenAI Responses for the generic HTTPS route,
    or Codex 0.160's Responses Lite shape for SIWC OpenAI routes."""
    if config.https_route:
        return {
            'model': config.model, 'instructions': INSTRUCTIONS, 'input': list(history),
            'tools': [TOOL], 'tool_choice': 'auto', 'parallel_tool_calls': False,
            'store': False, 'stream': True, 'reasoning': {'effort': config.reasoning_effort},
            'prompt_cache_key': session,
        }
    if config.profile in CODEX_PROFILES:
        from .codex_context import base_instructions
        if config.code_mode:
            from .code_mode import TOOLS
        else:
            from .unified_exec import TOOLS
        instructions, tools = base_instructions(config.model), TOOLS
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
        **({} if identity is None else {'client_metadata': metadata.client_metadata(identity, session, 'turn')}),
    }
