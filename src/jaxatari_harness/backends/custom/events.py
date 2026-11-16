"""Classify Responses event messages up to a single terminal event."""
from dataclasses import dataclass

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
    if len(exchange.payload) > limit:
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
    origin = 'transport_synthetic' if synthetic else 'transport_reported'
    return usage(values, origin=origin)
