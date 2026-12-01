"""Classify Responses event messages up to a single terminal event.

Contains code ported from OpenAI Codex 0.160.0 (`codex-rs`, Apache-2.0; see `LICENSE-codex` and
`NOTICE` in this directory), modified for this harness: the retry classification and
delays (`core/src/responses_retry.rs`, `protocol/src/error.rs` `CodexErr::retry_delay`, the
`codex-api` error mapping and `model-provider-info` defaults).
"""
from dataclasses import dataclass
import random
import re

from ...foundation_telemetry.telemetry import usage
from .context import decode, InvalidResponse


TERMINALS = {'response.completed': 'completed', 'response.incomplete': 'incomplete',
             'response.failed': 'failed'}
ERRORS = {
    'context_length_exceeded': 'context_limit',
    'subscription_sharing_usage_limit_exceeded': 'account_usage_limit',
    'subscription_sharing_usage_unavailable': 'account_usage_unavailable',
    'insufficient_scope': 'account_permission_missing',
    'invalid_token': 'account_auth_rejected',
    'refusal': 'model_refusal',  # Claude's `stop_reason: refusal` (`claude.py`)
}


@dataclass(frozen=True)
class Stream:
    outcome: str
    payload: bytes
    response: dict | None = None


def provider_error(detail, default):
    if not isinstance(detail, dict):
        return default
    error = detail.get('error')
    code = error.get('code') if isinstance(error, dict) else error or detail.get('code')
    return ERRORS.get(code, default) if isinstance(code, str) else default


def scan(message):
    """Classify one event message: None while the response is still streaming."""
    try:
        event = decode(message)
    except InvalidResponse:
        return Stream('invalid_stream', message)
    if not isinstance(event, dict) or not isinstance(event.get('type'), str):
        return Stream('invalid_stream', message)
    kind = event['type']
    if kind == 'error':
        return Stream(provider_error(event, 'provider_error'), message)
    status = TERMINALS.get(kind)
    if status is None:
        return None
    response = event.get('response')
    if not isinstance(response, dict) or response.get('status') != status:
        return Stream('invalid_stream', message)
    return Stream('terminal_response', message, response)


def completed_response(exchange, limit):
    """Re-derive the outcome from the recorded newline-terminated event messages."""
    if limit is not None and len(exchange.payload) > limit:
        return None, 'response_limit'
    if exchange.outcome != 'terminal_response':
        return None, exchange.outcome
    messages = exchange.payload.split(b'\n')
    if messages.pop() != b'':
        return None, 'invalid_stream'
    for index, message in enumerate(messages):
        stream = scan(message)
        if stream is None:
            continue
        if stream.outcome != 'terminal_response' or index != len(messages) - 1:
            return None, 'invalid_stream'
        response = stream.response
        status = response.get('status')
        if status == 'completed':
            return response, None
        if status == 'incomplete':
            return response, 'incomplete_response'
        return response, provider_error(response, 'provider_failed')
    return None, 'stream_interrupted'


# Codex 0.160 retry decisions (`CodexErr::retry_delay`, `codex-api` error mapping), restated
# for the outcomes this transport reports. `stream` retries share a budget of
# STREAM_MAX_RETRIES with exponential backoff; `connection` failures retry without a
# count limit (feature `unbounded_connection_retries`, on by default) until the wall deadline.
STREAM, CONNECTION = 'stream', 'connection'
STREAM_MAX_RETRIES = 5  # model-provider-info DEFAULT_STREAM_MAX_RETRIES
# OpenAI-compatible HTTPS providers: 7 retries at 1, 2, ... 64 s (about 2 minutes) for every error
# (a 503 at 1, 2, 4 ... minutes, `retry_delay`),
# so an overloaded or cold gateway model (TUDA GPT answered 503s for minutes) does not end the run.
PROVIDER_STREAM_RETRIES = 7
STREAM_IDLE_SECONDS = 300  # model-provider-info DEFAULT_STREAM_IDLE_TIMEOUT_MS
RETRIED_TRANSPORT = {'stream_interrupted', 'invalid_stream', 'transport_uncertain', 'stream_idle_timeout'}
# Never retried by Codex: context window, quota, plan usage, policy and invalid-prompt
# failures; plus the SIWC account codes this route reports instead of Codex's. Codex also ends
# on `server_is_overloaded`; radix retries it after the server's wait (`retry_delay`), because a
# minutes-long provider overload otherwise ends a learning run for nothing the learner did.
TERMINAL_CODES = {
    'context_length_exceeded', 'insufficient_quota', 'credit_balance_exhausted',
    'organization_spend_limit_exceeded', 'project_spend_limit_exceeded', 'organization_usage_limit_exceeded',
    'usage_not_included', 'usage_limit_reached', 'cyber_policy', 'bio_policy',
    'misalignment_policy_violation', 'invalid_prompt', *ERRORS,
}
OVERLOADED = 'server_is_overloaded'
OVERLOAD_MAX_DELAY = 900.0  # the longest server-advised wait honoured for an overload
# Outcomes of our own bounds and checks, which Codex has no counterpart for.
NEVER_RETRIED = {'credential_echo', 'response_limit', 'transport_protocol_error', 'transport_launch_error',
                 'account_access_unavailable', 'not_dispatched', 'transport_interrupted'}
RETRIED_CODES = {'websocket_connection_limit_reached', 'previous_response_not_found'}


def _status_retry(status, code, *, retry_429=False):
    """Codex's mapping of an HTTP status (handshake or wrapped WebSocket error) to a retry.
    Standard HTTPS Responses providers (`retry_429=True`) also retry transient 429 rate limits
    unless the body carries a terminal quota/spend code."""
    if code in RETRIED_CODES:
        return STREAM
    if code in TERMINAL_CODES or status in (400, 401):
        # 400 invalid request; 401 needs a forced token refresh, which SIWC permits only at
        # its refresh time.
        return None
    if status == 429:
        return STREAM if retry_429 else None
    return STREAM if status is None or status >= 300 else None


def _error_fields(source):
    error = source.get('error') if isinstance(source, dict) else None
    error = error if isinstance(error, dict) else {}
    code = error.get('code') if isinstance(error.get('code'), str) else None
    kind = error.get('type') if isinstance(error.get('type'), str) else None
    return code, kind, error.get('message') if isinstance(error.get('message'), str) else ''


def _last_event(exchange):
    last = exchange.payload.rstrip(b'\n').rsplit(b'\n', 1)[-1] if exchange.payload else b''
    if not last:
        return None
    try:
        event = decode(last)
    except InvalidResponse:
        return 'invalid'
    return event if isinstance(event, dict) else 'invalid'


def retry_kind(exchange, *, retry_429=False):
    """`stream`, `connection` or None (terminal) for one failed exchange, as Codex decides it."""
    outcome = exchange.outcome
    if outcome in NEVER_RETRIED:
        return None
    if outcome == 'transport_unavailable':
        return CONNECTION
    if outcome in RETRIED_TRANSPORT:
        return STREAM
    if outcome in ('http_rejected', 'account_auth_rejected') and exchange.http_status is not None:
        return _status_retry(exchange.http_status, exchange.error_code, retry_429=retry_429)
    event = _last_event(exchange)
    if event == 'invalid':
        return STREAM
    if event is None:
        return None
    if event.get('type') == 'error':
        code, kind, _ = _error_fields(event)
        if code in RETRIED_CODES:
            return STREAM
        if code in TERMINAL_CODES or kind in TERMINAL_CODES:
            return None
        status = event.get('status', event.get('status_code'))
        return _status_retry(status if type(status) is int else None, code, retry_429=retry_429)
    response = event.get('response') if isinstance(event.get('response'), dict) else {}
    if event.get('type') == 'response.failed':
        code, _, _ = _error_fields(response)
        return None if code in TERMINAL_CODES else STREAM
    if event.get('type') == 'response.incomplete':
        # Codex retries every incomplete reason except `interrupted` (an ended turn) and
        # re-asks after `content_filter` with a guidance message this route does not add.
        details = response.get('incomplete_details')
        reason = details.get('reason') if isinstance(details, dict) else None
        return None if reason == 'interrupted' else STREAM
    return None


def _advised_wait(event):
    """The `retry-after` seconds an error event carries in its own headers, or None."""
    headers = event.get('headers') if isinstance(event.get('headers'), dict) else {}
    value = headers.get('retry-after', headers.get('Retry-After'))
    try:
        seconds = float(value)
    except (TypeError, ValueError):
        return None
    return seconds if seconds >= 0 else None


def retry_delay(exchange, retry, *, provider=False):
    """Server advice (`Retry-After` or "try again in 1.5s"), else exponential backoff. An overload
    waits as long as the server asks, up to OVERLOAD_MAX_DELAY, else at least a minute."""
    event = _last_event(exchange)
    if isinstance(event, dict):
        source = event.get('response') if event.get('type') == 'response.failed' else event
        code, kind, _ = _error_fields(source)
        if code == OVERLOADED or kind == 'overloaded_error':  # Anthropic's mid-stream overload (HTTP 200)
            advised = exchange.retry_after if getattr(exchange, 'retry_after', None) is not None \
                else _advised_wait(event)
            if advised is None:
                advised = 60.0 * 2 ** (retry - 1)
            return min(max(float(advised), 1.0), OVERLOAD_MAX_DELAY)
    if getattr(exchange, 'retry_after', None) is not None:
        cap = OVERLOAD_MAX_DELAY if provider and exchange.http_status in (503, 529) else 60.0
        return min(max(float(exchange.retry_after), 0.2), cap)
    if isinstance(event, dict):
        source = event.get('response') if event.get('type') == 'response.failed' else event
        code, _, message = _error_fields(source)
        found = re.search(r'(?i)try again in\s*(\d+(?:\.\d+)?)\s*(ms|s)\b', message)
        if code in ('rate_limit_exceeded', 'slow_down') and found:
            value = float(found.group(1))
            return value / 1000 if found.group(2).lower() == 'ms' else value
    if provider and exchange.http_status in (503, 529):
        # A provider at capacity (Gemini Flex sheds load with 503, Anthropic answers 529): wait as for an overload,
        # 1, 2, 4 ... minutes up to OVERLOAD_MAX_DELAY, so 7 retries span about an hour.
        return min(60.0 * 2 ** (retry - 1), OVERLOAD_MAX_DELAY)
    if provider:
        return 2.0 ** (retry - 1) * random.uniform(0.9, 1.1)
    if exchange.http_status == 429:
        # Spread 5 retries over ~62 s so a per-minute gateway rate limit (e.g. 30 rpm) can reset.
        return min(60.0, 2.0 * 2 ** (retry - 1) * random.uniform(0.9, 1.1))
    return 0.2 * 2 ** (retry - 1) * random.uniform(0.9, 1.1)


def connection_delay(retry):
    """Codex's reconnect wait: 5 s, doubling, at most 60 s."""
    return min(5 * 2 ** (retry - 1), 60)


def response_usage(response, synthetic):
    reported = (response or {}).get('usage')
    if not isinstance(reported, dict):
        return usage()
    values = {key: reported.get(key) for key in ('input_tokens', 'output_tokens', 'total_tokens')}
    for field, key, target in (('input_tokens_details', 'cached_tokens', 'cached_input_tokens'),
                               ('output_tokens_details', 'reasoning_tokens', 'reasoning_output_tokens')):
        sub = reported.get(field)
        if isinstance(sub, dict):
            values[target] = sub.get(key)
    values = {k: v for k, v in values.items() if type(v) is int and 0 <= v < 2**63}
    if 'input_tokens' in values and values.get('cached_input_tokens', -1) in range(values['input_tokens'] + 1):
        values['uncached_input_tokens'] = values['input_tokens'] - values['cached_input_tokens']
    origin = 'transport_synthetic' if synthetic else 'transport_reported'
    return usage(values, origin=origin)
