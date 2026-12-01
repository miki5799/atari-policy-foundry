"""Claude's Messages API behind the harness's Responses items.

The learner loop keeps its history as Responses items, as on every other route. This module
translates a Responses request into a Messages request and the streamed answer back into Responses
items and one terminal `response.completed` event. Each output item carries the Claude content
block it came from under `claude`, and that block is sent back verbatim, so thinking signatures
and compaction summaries reach later turns unchanged.

Provider-native behaviour kept on purpose (the model's own API, not a reproduction of another):
adaptive thinking at the run's effort with the thinking text omitted, the server's threshold
compaction with its own summarization prompt (`compaction.py`), and the conversation check of
preserved thinking enforced (`prefix_mismatch_behavior: "error"`), so an edited history fails
instead of silently losing reasoning. No server-side model fallbacks: the model is a contract field.
"""
import http.client
import json
import time

PATH = '/messages'
BLOCK = 'claude'  # key of the verbatim Messages content block on a translated item
VERSION = '2026-10-21'
BETAS = 'compact-2026-01-12,thinking-binding-controls-2026-08-01'
EFFORTS = ('low', 'medium', 'high', 'xhigh', 'max')
MAX_TOKENS = 128_000  # the output limit of current Claude models; one response, thinking included
# Threshold compaction pauses after the summary; the harness continues from the opening items and
# that summary (`compaction.py`), so no compaction block is ever sent back.
COMPACTION = 'compact_20260112'
THINKING = {'type': 'adaptive', 'block_binding': {'prefix_mismatch_behavior': 'error'}}


# Workload Identity Federation (WIF): without the route's API key, a job whose identity provider
# keeps a signed identity token in a file (GitHub Actions, `.github/workflows/learn.yml`) exchanges
# it for a short-lived access token. Names and request follow the SDKs; the workspace is optional.
FEDERATION = ('ANTHROPIC_FEDERATION_RULE_ID', 'ANTHROPIC_ORGANIZATION_ID', 'ANTHROPIC_SERVICE_ACCOUNT_ID',
              'ANTHROPIC_IDENTITY_TOKEN_FILE')
WORKSPACE = 'ANTHROPIC_WORKSPACE_ID'
TOKEN_PATH = '/v1/oauth/token'
RENEW_SECONDS = 120  # an access token is renewed this long before it expires


def federation(environ):
    """The WIF variables of `environ`, or None unless all required ones are set."""
    if not all(environ.get(name, '').strip() for name in FEDERATION):
        return None
    return {name: environ[name].strip() for name in (*FEDERATION, WORKSPACE) if environ.get(name, '').strip()}


class Federation:
    """The access token of a WIF exchange, renewed from the current identity token before it expires."""

    def __init__(self, variables, host, port):
        self.variables, self.host, self.port = variables, host, port
        self.token, self.expires = None, 0.0

    def access_token(self, timeout):
        if self.token is not None and time.monotonic() < self.expires - RENEW_SECONDS:
            return self.token
        with open(self.variables['ANTHROPIC_IDENTITY_TOKEN_FILE'], encoding='utf-8') as handle:
            assertion = handle.read().strip()
        grant = {'grant_type': 'urn:ietf:params:oauth:grant-type:jwt-bearer', 'assertion': assertion,
                 'federation_rule_id': self.variables['ANTHROPIC_FEDERATION_RULE_ID'],
                 'organization_id': self.variables['ANTHROPIC_ORGANIZATION_ID'],
                 'service_account_id': self.variables['ANTHROPIC_SERVICE_ACCOUNT_ID']}
        if WORKSPACE in self.variables:
            grant['workspace_id'] = self.variables[WORKSPACE]
        connection = http.client.HTTPSConnection(self.host, self.port, timeout=timeout)
        try:
            connection.request('POST', TOKEN_PATH, json.dumps(grant), {'Content-Type': 'application/json'})
            answer = connection.getresponse()
            reply = answer.read(65536)
        finally:
            connection.close()
        if answer.status != 200:
            raise OSError(f'WIF token exchange failed with HTTP {answer.status}')
        reply = json.loads(reply)
        self.token, self.expires = reply['access_token'], time.monotonic() + float(reply['expires_in'])
        return self.token


def headers(token):
    # A WIF access token (`sk-ant-oat…`) is a bearer token; an API key goes in `x-api-key`.
    auth = {'Authorization': 'Bearer ' + token} if token.startswith('sk-ant-oat') else {'x-api-key': token}
    return {**auth, 'anthropic-version': VERSION, 'anthropic-beta': BETAS,
            'Content-Type': 'application/json', 'Accept': 'text/event-stream'}


def _text(content):
    if isinstance(content, str):
        return content
    return ''.join(part.get('text', '') for part in content or () if isinstance(part, dict))


def _block(item):
    """(role, content block) of one Responses item, or None for an item Claude does not see."""
    if BLOCK in item:
        return 'assistant', item[BLOCK]
    kind = item.get('type')
    if kind == 'message':
        text = _text(item.get('content'))
        return (('assistant' if item.get('role') == 'assistant' else 'user', {'type': 'text', 'text': text})
                if text else None)
    if kind == 'function_call':
        return 'assistant', {'type': 'tool_use', 'id': item['call_id'], 'name': item['name'],
                             'input': json.loads(item['arguments'] or '{}')}
    if kind in ('function_call_output', 'custom_tool_call_output'):
        text = _text(item['output'])
        return 'user', {'type': 'tool_result', 'tool_use_id': item['call_id'], **({'content': text} if text else {})}
    if kind == 'reasoning':
        return None  # reasoning without a Claude block has no signature to return
    raise ValueError('the Claude route cannot send a ' + str(kind) + ' item')


def messages(items):
    """Messages for Responses items: consecutive blocks of one role form one message."""
    built = []
    for item in items:
        found = _block(item)
        if found is None:
            continue
        role, block = found
        if built and built[-1]['role'] == role:
            built[-1]['content'].append(block)
        else:
            built.append({'role': role, 'content': [block]})
    return built


def request(body):
    """The Messages request for one Responses request body (a dict)."""
    tools = [{'name': tool['name'], 'description': tool.get('description', ''), 'input_schema': tool['parameters']}
             for tool in body.get('tools') or ()]
    if any(tool.get('type') != 'function' for tool in body.get('tools') or ()):
        raise ValueError('the Claude route declares function tools only')
    out = {'model': body['model'], 'max_tokens': MAX_TOKENS, 'stream': True,
           'messages': messages(body['input']),
           'thinking': THINKING, 'output_config': {'effort': body['reasoning']['effort']},
           # A tool call (a policy test) can outlast the 5-minute cache.
           'cache_control': {'type': 'ephemeral', 'ttl': '1h'}}
    if body.get('instructions'):
        out['system'] = body['instructions']
    if tools:
        out['tools'] = tools
        # A summary request (`compaction.py`) keeps the tools, so the history's tool calls and
        # thinking stay valid, and disables them.
        out['tool_choice'] = ({'type': 'none'} if body.get('tool_choice') == 'none' else
                              {'type': 'auto', 'disable_parallel_tool_use': not body.get('parallel_tool_calls', True)})
    for edit in body.get('context_management') or ():
        if edit.get('type') == 'compaction':
            out['context_management'] = {'edits': [{
                'type': COMPACTION, 'trigger': {'type': 'input_tokens', 'value': edit['compact_threshold']},
                'pause_after_compaction': True}]}
    return out


def summary_missing(item):
    """A compaction item for which the server wrote no summary (its `content` is null)."""
    return item.get('type') == 'compaction' and BLOCK in item and item[BLOCK].get('content') is None


def _item(block):
    kind = block.get('type')
    if kind in ('thinking', 'redacted_thinking'):
        item = {'type': 'reasoning', 'summary': []}
    elif kind == 'text':
        item = {'type': 'message', 'role': 'assistant', 'status': 'completed',
                'content': [{'type': 'output_text', 'text': block.get('text', '')}]}
    elif kind == 'tool_use':
        item = {'type': 'function_call', 'call_id': block.get('id'), 'name': block.get('name'),
                'arguments': json.dumps(block.get('input')), 'status': 'completed'}
    elif kind == 'compaction':
        item = {'type': 'compaction'}
    else:
        raise ValueError('unexpected Claude content block ' + str(kind))
    item[BLOCK] = block
    return item


def usage(reported):
    """Responses usage: input counts cache reads and writes; with compaction, every iteration
    (the summary is billed), as `usage.iterations` reports them."""
    reported = reported if isinstance(reported, dict) else {}
    parts = reported.get('iterations') if isinstance(reported.get('iterations'), list) else [reported]

    def total(key):
        return sum(part.get(key) or 0 for part in parts if isinstance(part, dict))

    read = total('cache_read_input_tokens')
    found = {'input_tokens': total('input_tokens') + total('cache_creation_input_tokens') + read,
             'output_tokens': total('output_tokens'), 'input_tokens_details': {'cached_tokens': read}}
    found['total_tokens'] = found['input_tokens'] + found['output_tokens']
    return found


class Stream:
    """Assembles one streamed Message. `feed(data)` takes each event's data and returns the
    terminal Responses event (bytes) at the end, or the provider's own `error` event."""

    def __init__(self):
        self.message, self.blocks, self.partial = None, {}, {}

    def feed(self, data):
        event = json.loads(data)
        kind = event.get('type')
        if kind == 'error':
            return data
        if kind == 'message_start':
            self.message = event['message']
        elif kind == 'content_block_start':
            self.blocks[event['index']] = dict(event['content_block'])
        elif kind == 'content_block_delta':
            block, delta = self.blocks[event['index']], event['delta']
            step = delta.get('type')
            if step == 'text_delta':
                block['text'] = block.get('text', '') + delta['text']
            elif step == 'thinking_delta':
                block['thinking'] = block.get('thinking', '') + delta['thinking']
            elif step == 'signature_delta':
                block['signature'] = delta['signature']
            elif step == 'input_json_delta':
                self.partial[event['index']] = self.partial.get(event['index'], '') + delta['partial_json']
            elif step == 'compaction_delta':
                block['content'] = delta.get('content')
        elif kind == 'content_block_stop':
            if event['index'] in self.partial:
                self.blocks[event['index']]['input'] = json.loads(self.partial.pop(event['index']) or '{}')
        elif kind == 'message_delta':
            self.message.update(event.get('delta') or {})
            self.message['usage'] = {**(self.message.get('usage') or {}), **(event.get('usage') or {})}
        elif kind == 'message_stop':
            return json.dumps(self.terminal(), separators=(',', ':')).encode()
        return None

    def terminal(self):
        message = self.message
        reason = message.get('stop_reason')
        found = usage(message.get('usage'))
        compacted = any(block.get('type') == 'compaction' for block in self.blocks.values())
        if reason in ('tool_use', 'end_turn', 'stop_sequence', 'compaction') or compacted and reason == 'refusal':
            # A refused summary is a compaction without one (`summary_missing`), not a refused turn.
            output = [_item(self.blocks[index]) for index in sorted(self.blocks)]
            return {'type': 'response.completed', 'response': {'status': 'completed', 'output': output, 'usage': found}}
        if reason in ('max_tokens', 'pause_turn'):
            return {'type': 'response.incomplete', 'response': {
                'status': 'incomplete', 'incomplete_details': {'reason': reason}, 'usage': found}}
        code = {'refusal': 'refusal', 'model_context_window_exceeded': 'context_length_exceeded'}.get(reason, 'claude_' + str(reason))
        details = message.get('stop_details') or {}
        return {'type': 'response.failed', 'response': {
            'status': 'failed', 'error': {'code': code, 'message': str(details.get('category') or '')}, 'usage': found}}
