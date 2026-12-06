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

# The `codex-0.160` and `codex-0.160-direct` SIWC profiles send Codex 0.160's request metadata,
# warm the connection up with a `generate: false` request and fall back to HTTPS (`metadata.py`,
# `transport.py`).
CODEX_ROUTE = 'siwc-responses-ws-v3'
# Standard OpenAI Responses API over HTTPS SSE with bearer auth from a host environment
# variable (used when `learner.provider` is set on `codex-0.160-direct`).
HTTPS_ROUTE = 'https-responses-sse-v1'
# Other provider APIs, translated to and from Responses items and selected by
# `learner.provider.api`: Gemini's Interactions API (`gemini.py`), Claude's Messages API
# (`claude.py`) and OpenAI Chat Completions (`chat.py`, streamed where a gateway's Responses is not).
GEMINI_ROUTE = 'gemini-interactions-v1'
GEMINI_API = 'gemini-interactions'
CLAUDE_ROUTE = 'claude-messages-v1'
CLAUDE_API = 'claude-messages'
CHAT_ROUTE = 'chat-completions-v1'
CHAT_API = 'chat-completions'
# `learner.provider.api` -> (route, endpoint path below `base_url`); no `api` is OpenAI's Responses.
APIS = {None: (HTTPS_ROUTE, '/responses'), GEMINI_API: (GEMINI_ROUTE, '/interactions'),
        CLAUDE_API: (CLAUDE_ROUTE, '/messages'), CHAT_API: (CHAT_ROUTE, '/chat/completions')}
# Learner profiles:
# - `codex-0.160` and `codex-0.160-direct` reproduce Codex 0.160 (reference profiles).
# - The `apf-*` profiles are neutral-instruction study profiles using a caller-supplied tool surface:
#   L0 and L1 have no tools (the surface answers each reply), A native policy tools, B A plus a
#   non-login UnifiedExec shell, C A plus native game tools, D C plus the shell.
STUDY_PROFILES = ('apf-l0-prior', 'apf-l1-iterative', 'apf-a-native', 'apf-b-shell',
                  'apf-c-native-game', 'apf-d-shell-game')
PROFILES = ('codex-0.160', 'codex-0.160-v2', 'codex-0.160-direct', *STUDY_PROFILES)
DEFAULT_PROFILE = 'codex-0.160'
# The tool surface of a profile, recorded in the contract as `learner_tools`.
LEARNER_TOOLS = {
    'codex-0.160': 'codex-0.160-code-mode-v1',
    'codex-0.160-v2': 'codex-0.160-code-mode-v1',
    'codex-0.160-direct': 'codex-0.160-direct-v2',
    'apf-a-native': 'apf-a-native-v1',
    'apf-b-shell': 'apf-b-shell-v1',
    'apf-l0-prior': 'apf-l0-prior-v1',
    'apf-l1-iterative': 'apf-l1-iterative-v1',
    'apf-c-native-game': 'apf-c-native-game-v1',
    'apf-d-shell-game': 'apf-d-shell-game-v1',
}
LEGACY_TOOLS = 'codex-0.160-direct-v1'
# The `codex-0.160` profiles fall back to HTTPS after exhausted WebSocket retries and retry a
# 401 once after a permitted token refresh (`backend.py`, `transport.py`).
CODEX_RETRIES = 'codex-0.160-https-fallback'
# Standard HTTPS Responses providers also back off on transient HTTP 429 rate limits and retry
# failed streams 7 times at 1 s doubling to 64 s, outlasting short provider outages (v2).
HTTPS_RETRIES = 'https-responses-v2'
# Codex 0.160 has no request count or size limit, no limit on a received response, no tool
# timeout of its own (a model-chosen `yield_time_ms` only decides when a call returns) and no
# local cap on tool output beyond the unified exec buffer and token truncation that
# `unified_exec.py` reproduces. Its context is bounded by the model's token window
# (`codex_context.compaction_limit`), where it compacts (`compaction.py`). The private
# transcript is bounded for the host's disk like Codex's own learner event stream, by the fixed
# telemetry ceiling below, not by a limit of the learner. Every request is recorded in full, so a
# fast model fills it quadratically: King Kong C (3 December) reached 256 MiB after 41 minutes.
CODEX_TRANSCRIPT_BYTES = 2 * 1024**3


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
    stores it. `tools` is the tool surface of its profile (`LEARNER_TOOLS`)."""
    model: str
    reasoning_effort: str
    profile: str
    tools: str
    model_route: str
    model_retries: str
    compaction: str
    provider: dict | None = None

    @property
    def code_mode(self):
        return self.tools == LEARNER_TOOLS['codex-0.160']

    @property
    def uses_codex_context(self):
        return self.profile in ('codex-0.160', 'codex-0.160-v2', 'codex-0.160-direct')

    @property
    def allow_shell(self):
        return self.profile in ('codex-0.160', 'codex-0.160-v2', 'codex-0.160-direct', 'apf-b-shell', 'apf-d-shell-game')

    @property
    def allow_login_shell(self):
        return self.profile == 'codex-0.160-direct'

    @property
    def https_route(self):
        return self.model_route != CODEX_ROUTE


def parse_provider(value):
    """Validate a provider block: `base_url`, `env_key`, optionally `api` and, for Gemini,
    `service_tier` (`flex`, the default: half price, slower and sheddable, retried like an overload;
    or `standard`). Without `api` an OpenAI-compatible provider is reached through Chat Completions,
    an infrastructure choice rather than a setting: gateways such as TUDA GPT stream only there and
    send the model the same prompt. A recorded provider without `api` (runs before 3 December) keeps
    the Responses route when resumed."""
    if not isinstance(value, dict) or set(value) - {'api', 'service_tier'} != {'base_url', 'env_key'}:
        raise ValueError('learner.provider requires base_url and env_key, and optionally api and service_tier')
    if 'api' in value and value['api'] not in (GEMINI_API, CLAUDE_API):
        raise ValueError(f'learner.provider.api must be "{GEMINI_API}" or "{CLAUDE_API}"')
    api = value.get('api', CHAT_API)
    if 'service_tier' in value and (api != GEMINI_API or value['service_tier'] not in ('flex', 'standard')):
        raise ValueError('learner.provider.service_tier must be "flex" or "standard", on the Gemini route only')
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
    extra = {} if api is None else {'api': api}
    if api == GEMINI_API:
        extra['service_tier'] = value.get('service_tier', 'flex')
    return {'base_url': f'https://{netloc}{path}', 'env_key': env_key, **extra}


def endpoint_parts(base_url, api=None):
    """(host, port, tls, path) for a validated provider `base_url`."""
    parsed = urlsplit(base_url)
    path = parsed.path.rstrip('/') + APIS[api][1]
    return parsed.hostname, parsed.port or 443, True, path


def endpoint_url(base_url, api=None):
    return base_url.rstrip('/') + APIS[api][1]


def retries(learner_profile, provider=None):
    return HTTPS_RETRIES if provider is not None else CODEX_RETRIES


def route(learner_profile, provider=None):
    return CODEX_ROUTE if provider is None else APIS[provider.get('api')][0]


CUSTOM_CALL = 'custom_tool_call:'


def _tool_call(item, codex, standard=False, allowed_tools=None):
    """(name, payload) of one function call."""
    arguments = item.get('arguments')
    if allowed_tools is not None:
        allowed_namespaces = (None,) if standard else (None, 'functions')
        if '\x00' in arguments:
            raise InvalidResponse('Invalid function arguments')
        name, namespace = item.get('name'), item.get('namespace')
        if not isinstance(name, str) or not name or not isinstance(namespace, (str, type(None))):
            raise InvalidResponse('Invalid or nonserial function call')
        # A qualified name never matches an allowed tool, so the call is answered as unavailable.
        return name if namespace in allowed_namespaces else f'{namespace}.{name}', arguments
    if codex == 'code':
        from .code_mode import CALLS
        namespace = item.get('namespace')
        key = (None if namespace in (None, 'functions') else namespace, item.get('name'))
        if CALLS.get(key) != 'function':
            raise InvalidResponse('Invalid or nonserial function call')
        return item['name'], arguments
    from .unified_exec import NAMES, NAMESPACE as CODEX_NAMESPACE, STANDARD_NAMES
    allowed_names = STANDARD_NAMES if standard else NAMES
    allowed_namespaces = (None,) if standard else (None, CODEX_NAMESPACE)
    if item.get('name') not in allowed_names or item.get('namespace') not in allowed_namespaces:
        raise InvalidResponse('Invalid or nonserial function call')
    # Codex has no size limit on call arguments; only a NUL byte cannot reach an exec.
    if '\x00' in arguments:
        raise InvalidResponse('Invalid function arguments')
    return item['name'], arguments


def next_actions(response, used_call_ids, codex=True, standard=False, allowed_tools=None):
    """Validate the entire completed output before exposing any executable call:
    (items, [(call_id, tool name, raw arguments), ...]). `codex` is True (`codex-0.160-direct`)
    or 'code' (`codex-0.160`); `standard` selects standard Responses semantics for
    OpenAI-compatible gateways (non-encrypted reasoning items, flat function tools including
    JSON `apply_patch`, and multiple calls per response executed serially). When `allowed_tools`
    is provided, well-formed calls outside it are returned too; the caller answers them as
    unavailable. Freeform calls then carry the `CUSTOM_CALL` prefix and match no tool."""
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
        elif kind == 'compaction' and (not standard or 'claude' in item):
            # Server-side compaction (`compaction.py`): an opaque item (or Claude's summary block,
            # `claude.py`), kept in the history.
            if not standard and (not isinstance(item.get('encrypted_content'), str) or not item['encrypted_content']):
                raise InvalidResponse('Invalid compaction item')
        elif kind == 'function_call':
            call_id, arguments = item.get('call_id'), item.get('arguments')
            if ((actions and not standard and allowed_tools is None) or item.get('status', 'completed') != 'completed'
                    or not isinstance(call_id, str) or re.fullmatch(r'[A-Za-z0-9_-]{1,128}', call_id) is None
                    or call_id in seen_ids or not isinstance(arguments, str)):
                raise InvalidResponse('Invalid or nonserial function call')
            seen_ids.add(call_id)
            actions.append((call_id, *_tool_call(item, codex, standard=standard, allowed_tools=allowed_tools)))
        elif kind == 'custom_tool_call' and codex and not standard and allowed_tools is None:
            # Freeform tools: `apply_patch` (`codex-0.160-direct` SIWC) or `exec` (`codex-0.160`);
            # the raw text is the input.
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
        elif kind == 'custom_tool_call' and allowed_tools is not None:
            call_id, name, text = item.get('call_id'), item.get('name'), item.get('input')
            if ((actions and not standard and allowed_tools is None) or item.get('status', 'completed') != 'completed'
                    or not isinstance(call_id, str) or re.fullmatch(r'[A-Za-z0-9_-]{1,128}', call_id) is None
                    or call_id in seen_ids or not isinstance(name, str) or not name or not isinstance(text, str)):
                raise InvalidResponse('Invalid or nonserial custom tool call')
            seen_ids.add(call_id)
            actions.append((call_id, CUSTOM_CALL + name, text))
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


def request(config, history, session, identity=None, *, instructions=None, tools=None,
            context_management=None, summarize=None):
    """Build one logical Responses request: standard OpenAI Responses for OpenAI-compatible
    HTTPS providers, or Codex 0.160's Responses Lite shape for SIWC OpenAI routes.
    When explicit `instructions`/`tools` are supplied (caller-owned neutral surface), they
    replace the pinned Codex catalog instructions and tool list. `context_management` asks for
    server-side compaction; `summarize` (its `CompactionTurnMetadata`) makes the request a
    summary request, which declares no tools (`compaction.py`)."""
    from .codex_context import base_instructions
    if config.https_route:
        if tools is None:
            from .unified_exec import STANDARD_TOOLS as effective_tools
        else:
            effective_tools = list(tools)
        # Claude rejects a history with tool calls but no tools, and its thinking is bound to them:
        # its summary requests keep the tools and disable them (`claude.py`).
        keep = summarize is None or config.model_route == CLAUDE_ROUTE
        effective_instructions = (base_instructions(config.model, allow_fallback=True)
                                  if instructions is None else instructions)
        return {
            'model': config.model,
            'instructions': effective_instructions,
            'input': list(history),
            'tools': effective_tools if keep else [],
            'tool_choice': 'auto' if summarize is None else 'none' if keep else 'auto',
            'parallel_tool_calls': bool(tools) if (tools is not None and summarize is None) else False,
            'store': False, 'stream': True,
            'reasoning': {'effort': config.reasoning_effort},
            'prompt_cache_key': session,
            **({} if context_management is None else {'context_management': context_management}),
        }
    if summarize is not None:
        effective_tools = []
    elif tools is not None:
        # A tool-free surface (L0, L1) declares no tools, as a summary request does.
        effective_tools = ([{'type': 'namespace', 'name': 'functions', 'description': '', 'tools': list(tools)}]
                           if tools else [])
    elif config.code_mode:
        from .code_mode import TOOLS as effective_tools
    else:
        from .unified_exec import TOOLS as effective_tools
    effective_instructions = (base_instructions(config.model, allow_fallback=True)
                              if instructions is None else instructions)
    return {
        'model': config.model, 'input': [*_prefix(effective_instructions, effective_tools, session), *history],
        'tool_choice': 'auto',
        'parallel_tool_calls': bool(tools) if (tools is not None and summarize is None) else False,
        'store': False, 'stream': True,
        'reasoning': {'effort': config.reasoning_effort, 'context': 'all_turns'},
        'include': ['reasoning.encrypted_content'], 'prompt_cache_key': session,
        'text': {'verbosity': 'low'},
        **({} if context_management is None else {'context_management': context_management}),
        **({} if identity is None else {'client_metadata': metadata.client_metadata(
            identity, session, 'turn' if summarize is None else 'compaction', summarize)}),
    }
