"""Read bounded Responses SSE bytes through a single terminal event."""
from dataclasses import dataclass
from io import BytesIO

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


def read_stream(source, limit):
    """A reader can return fragmented lines. Retain only bytes up to the cap."""
    received = bytearray()
    line = bytearray()
    event_name = None
    fields = []
    while True:
        block = source.readline(min(65536, limit + 1 - len(received)))
        if not block:
            return Stream('stream_interrupted', bytes(received))
        received.extend(block)
        if len(received) > limit:
            return Stream('response_limit', bytes(received[:limit]))
        line.extend(block)
        if not line.endswith(b'\n'):
            continue
        content = bytes(line).removesuffix(b'\n').removesuffix(b'\r')
        line.clear()
        if content:
            name, _, value = content.partition(b':')
            value = value.removeprefix(b' ')
            if name == b'data':
                fields.append(value)
            elif name == b'event':
                event_name = value
            continue
        if not fields:
            event_name = None
            continue
        data = b'\n'.join(fields)
        if data == b'[DONE]':
            return Stream('stream_interrupted', bytes(received))
        try:
            event = decode(data)
        except InvalidResponse:
            return Stream('invalid_stream', bytes(received))
        if not isinstance(event, dict) or not isinstance(event.get('type'), str):
            return Stream('invalid_stream', bytes(received))
        kind = event['type']
        if event_name not in (None, b'message') and event_name.decode('utf-8', 'replace') != kind:
            return Stream('invalid_stream', bytes(received))
        if kind == 'error':
            return Stream(provider_error(event, 'provider_error'), bytes(received))
        status = TERMINALS.get(kind)
        if status is not None:
            response = event.get('response')
            if not isinstance(response, dict) or response.get('status') != status:
                return Stream('invalid_stream', bytes(received))
            return Stream('terminal_response', bytes(received), response)
        fields.clear()
        event_name = None


def completed_response(exchange, limit):
    if len(exchange.payload) > limit:
        return None, 'response_limit'
    if exchange.outcome != 'terminal_response':
        return None, exchange.outcome
    stream = read_stream(BytesIO(exchange.payload), limit)
    if stream.outcome != 'terminal_response':
        return None, stream.outcome
    response = stream.response
    status = response.get('status')
    if status == 'completed':
        return response, None
    if status == 'incomplete':
        return response, 'incomplete_response'
    return response, provider_error(response, 'provider_failed')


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
