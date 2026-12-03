"""OpenAI Chat Completions behind the harness's Responses items.

TUDA GPT's gateway (LiteLLM) wraps Chat Completions in its Responses endpoint, which sends nothing
until an answer is complete and gives up with HTTP 504 after about 10 minutes (3 December). Its
Chat Completions endpoint streams, so a working model is visible from its first token and a stalled
request is retried within a minute. The learner loop keeps its history as Responses items, as on
every other route: this module translates a Responses request into the Chat Completions request
and the streamed chunks back into Responses items and one terminal event. Reasoning is sent back
as the assistant message's `reasoning_content`.
"""
import json

PATH = '/chat/completions'
HEADER_SECONDS = 60  # a streaming answer starts with its first token
IDLE_SECONDS = 60  # reasoning, text and tool calls all stream


def headers(token):
    return {'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json', 'Accept': 'text/event-stream'}


def _text(content):
    if isinstance(content, str):
        return content
    return ''.join(part.get('text', '') for part in content or () if isinstance(part, dict))


def messages(items, instructions=None):
    """Chat messages for Responses items: one assistant message per model turn, holding its
    reasoning, text and tool calls; each tool output its own `tool` message."""
    built = [{'role': 'system', 'content': instructions}] if instructions else []
    turn = None

    def assistant(reasoning=False):
        nonlocal turn
        if turn is None or reasoning and (turn.get('content') or turn.get('tool_calls')):
            turn = {'role': 'assistant', 'content': None}
            built.append(turn)
        return turn

    for item in items:
        kind = item.get('type')
        if kind == 'reasoning':
            text = _text(item.get('content')) or _text(item.get('summary'))
            if text:
                message = assistant(reasoning=True)
                message['reasoning_content'] = message.get('reasoning_content', '') + text
        elif kind == 'message' and item.get('role') == 'assistant':
            text = _text(item.get('content'))
            if text:
                message = assistant()
                message['content'] = (message['content'] or '') + text
        elif kind == 'message':
            turn = None
            built.append({'role': 'system' if item.get('role') in ('system', 'developer') else 'user',
                          'content': _text(item.get('content'))})
        elif kind == 'function_call':
            assistant().setdefault('tool_calls', []).append({
                'id': item['call_id'], 'type': 'function',
                'function': {'name': item['name'], 'arguments': item['arguments'] or '{}'}})
        elif kind in ('function_call_output', 'custom_tool_call_output'):
            turn = None
            built.append({'role': 'tool', 'tool_call_id': item['call_id'], 'content': _text(item['output'])})
        else:
            raise ValueError('the Chat Completions route cannot send a ' + str(kind) + ' item')
    return built


def request(body):
    """The Chat Completions request for one Responses request body (a dict)."""
    if any(tool.get('type') != 'function' for tool in body.get('tools') or ()):
        raise ValueError('the Chat Completions route declares function tools only')
    out = {'model': body['model'], 'messages': messages(body['input'], body.get('instructions')),
           'stream': True, 'stream_options': {'include_usage': True},
           'reasoning_effort': body['reasoning']['effort'],
           # LiteLLM would otherwise merge the reasoning into the text
           'merge_reasoning_content_in_choices': False}
    if body.get('prompt_cache_key'):
        # LiteLLM answers an identical request from its cache; `user` is part of the key, so one
        # run's answers never reach another run.
        out['user'] = body['prompt_cache_key']
    if body.get('tools'):
        out['tools'] = [{'type': 'function', 'function': {
            'name': tool['name'], 'description': tool.get('description', ''), 'parameters': tool['parameters'],
            **({'strict': tool['strict']} if 'strict' in tool else {})}} for tool in body['tools']]
        out['tool_choice'] = body.get('tool_choice', 'auto')
        out['parallel_tool_calls'] = body.get('parallel_tool_calls', False)
    return out


def usage(reported):
    """Responses usage for the stream's usage chunk, or None without both counts: a missing count
    is unknown, not zero, so the context estimate for compaction is kept."""
    reported = reported if isinstance(reported, dict) else {}
    found = {'input_tokens': reported.get('prompt_tokens'), 'output_tokens': reported.get('completion_tokens')}
    if not all(type(count) is int and count >= 0 for count in found.values()):
        return None
    found['total_tokens'] = found['input_tokens'] + found['output_tokens']
    cached = (reported.get('prompt_tokens_details') or {}).get('cached_tokens')
    if type(cached) is int:
        found['input_tokens_details'] = {'cached_tokens': cached}
    reasoning = (reported.get('completion_tokens_details') or {}).get('reasoning_tokens')
    if type(reasoning) is int:
        found['output_tokens_details'] = {'reasoning_tokens': reasoning}
    return found


class Stream:
    """Assembles one streamed chat completion. `feed(data)` takes each event's data, `[DONE]`
    included, and returns the terminal Responses event (bytes) at the end, or an `error` event
    for the provider's own error chunk."""

    def __init__(self):
        self.id, self.reasoning, self.text, self.calls, self.finish, self.usage = None, '', '', {}, None, None

    def feed(self, data):
        if data == b'[DONE]':
            return json.dumps(self.terminal(), separators=(',', ':')).encode()
        chunk = json.loads(data)
        if chunk.get('error'):
            error = chunk['error'] if isinstance(chunk['error'], dict) else {'message': str(chunk['error'])}
            return json.dumps({'type': 'error', 'error': error}, separators=(',', ':')).encode()
        self.id = self.id or chunk.get('id')
        self.usage = chunk.get('usage') or self.usage
        for choice in chunk.get('choices') or ():
            delta = choice.get('delta') or {}
            self.reasoning += delta.get('reasoning_content') or ''
            self.text += delta.get('content') or ''
            for call in delta.get('tool_calls') or ():
                found = self.calls.setdefault(call['index'], {'id': None, 'name': '', 'arguments': ''})
                function = call.get('function') or {}
                found['id'] = call.get('id') or found['id']
                found['name'] += function.get('name') or ''
                found['arguments'] += function.get('arguments') or ''
            self.finish = choice.get('finish_reason') or self.finish
        return None

    def terminal(self):
        found = usage(self.usage)
        found = {} if found is None else {'usage': found}
        if self.finish in ('stop', 'tool_calls'):
            output, name = [], self.id or 'chat'
            if self.reasoning:
                output.append({'type': 'reasoning', 'id': 'rs_' + name, 'summary': [],
                               'content': [{'type': 'reasoning_text', 'text': self.reasoning}]})
            if self.text:
                output.append({'type': 'message', 'id': 'msg_' + name, 'role': 'assistant', 'status': 'completed',
                               'content': [{'type': 'output_text', 'text': self.text, 'annotations': []}]})
            for index in sorted(self.calls):
                call = self.calls[index]
                output.append({'type': 'function_call', 'id': f'fc_{name}_{index}', 'call_id': call['id'],
                               'name': call['name'], 'arguments': call['arguments'], 'status': 'completed'})
            return {'type': 'response.completed', 'response': {'id': name, 'status': 'completed', 'output': output,
                                                               **found}}
        if self.finish in ('length', 'content_filter'):
            reason = 'max_output_tokens' if self.finish == 'length' else 'content_filter'
            return {'type': 'response.incomplete', 'response': {
                'status': 'incomplete', 'incomplete_details': {'reason': reason}, **found}}
        return {'type': 'response.failed', 'response': {
            'status': 'failed', 'error': {'code': 'chat_' + str(self.finish), 'message': ''}, **found}}
