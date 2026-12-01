"""Gemini's Interactions API behind the harness's Responses items.

The learner loop keeps its history as Responses items, as on every other route. This module
translates a Responses request into an Interactions request and the answer back into one terminal
`response.completed` event. Each output item carries the Gemini step it came from under `gemini`,
and that step is sent back verbatim, so thought signatures reach later turns unchanged.
"""
import hashlib
import json

PATH = '/interactions'
STEP = 'gemini'  # key of the verbatim Gemini step on a translated output item


def _text(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return ''.join(part.get('text', '') for part in content if isinstance(part, dict)
                       and part.get('type') in ('input_text', 'output_text', 'text'))
    return json.dumps(content)


def _tool(tool):
    """A Responses function tool as an Interactions function declaration (no `strict`)."""
    if tool.get('type') != 'function':
        raise ValueError('the Gemini route declares function tools only')
    return {key: tool[key] for key in ('type', 'name', 'description', 'parameters') if key in tool}


def request(body, service_tier='standard', *, previous=None):
    """The Interactions request for one Responses request body (a dict), on the given service tier.
    When `previous` matches the request's non-input fields and input prefix, only the new suffix is
    sent with `previous_interaction_id`; otherwise the full history is sent."""
    items = body['input']
    fields = {k: v for k, v in body.items() if k not in ('input', 'client_metadata')}
    delta, prev_id = None, None
    if isinstance(previous, dict) and previous.get('fields') == fields and previous.get('id'):
        known = len(previous['input']) + len(previous['output'])
        if (len(items) > known and items[:len(previous['input'])] == previous['input']
                and items[len(previous['input']):known] == previous['output']):
            delta, prev_id = items[known:], previous['id']
    names = {item['call_id']: item['name'] for item in items
             if item.get('type') == 'function_call' and 'call_id' in item and 'name' in item}

    def _steps(source):
        built = []
        for item in source:
            kind = item.get('type')
            if STEP in item:
                built.append(item[STEP])
            elif kind == 'message' and item.get('role') in ('user', 'developer', 'system'):
                built.append({'type': 'user_input', 'content': [{'type': 'text', 'text': _text(item['content'])}]})
            elif kind == 'message' and item.get('role') == 'assistant':
                built.append({'type': 'model_output', 'content': [{'type': 'text', 'text': _text(item['content'])}]})
            elif kind == 'function_call':
                built.append({'type': 'function_call', 'id': item['call_id'], 'name': item['name'],
                              'arguments': json.loads(item['arguments'] or '{}')})
            elif kind in ('function_call_output', 'custom_tool_call_output'):
                built.append({'type': 'function_result', 'call_id': item['call_id'],
                              'name': names.get(item['call_id'], 'unknown'), 'result': _text(item['output'])})
            elif kind == 'reasoning':
                continue  # reasoning without a Gemini step has no signature to return
            else:
                raise ValueError('the Gemini route cannot send a ' + str(kind) + ' item')
        return built

    steps = _steps(delta) if delta is not None else _steps(items)
    if delta is not None and not steps:
        prev_id = None
        steps = _steps(items)
    out = {'model': body['model'], 'input': steps, 'store': True,
           'generation_config': {'thinking_level': body['reasoning']['effort'], 'thinking_summaries': 'none'}}
    if prev_id is not None:
        out['previous_interaction_id'] = prev_id
    if service_tier == 'flex':
        out['service_tier'] = 'flex'
    if body.get('instructions'):
        out['system_instruction'] = body['instructions']
    if body.get('tools'):
        out['tools'] = [_tool(tool) for tool in body['tools']]
    return out


def _id(prefix, step):
    return prefix + hashlib.sha256(json.dumps(step, sort_keys=True).encode()).hexdigest()[:24]


def _item(step):
    kind = step.get('type')
    if kind == 'thought':
        item = {'type': 'reasoning', 'id': _id('rs_', step),
                'summary': [{'type': 'summary_text', 'text': part.get('text', '')}
                            for part in step.get('summary') or [] if isinstance(part, dict)]}
        if step.get('signature'):
            item['encrypted_content'] = step['signature']
    elif kind == 'model_output':
        item = {'type': 'message', 'id': _id('msg_', step), 'role': 'assistant', 'status': 'completed',
                'content': [{'type': 'output_text', 'text': _text(step.get('content'))}]}
    elif kind == 'function_call':
        item = {'type': 'function_call', 'id': _id('fc_', step), 'call_id': step.get('id'),
                'name': step.get('name'), 'arguments': json.dumps(step.get('arguments') or {}),
                'status': 'completed'}
    else:
        raise ValueError('unexpected Gemini step ' + str(kind))
    item[STEP] = step
    return item


def usage(reported):
    """Responses usage: thinking counts as output, as Gemini bills it."""
    reported = reported if isinstance(reported, dict) else {}
    thought = reported.get('total_thought_tokens') or 0
    output = (reported.get('total_output_tokens') or 0) + thought
    found = {'input_tokens': reported.get('total_input_tokens') or 0, 'output_tokens': output,
             'input_tokens_details': {'cached_tokens': reported.get('total_cached_tokens') or 0},
             'output_tokens_details': {'reasoning_tokens': thought}}
    found['total_tokens'] = reported.get('total_tokens') or found['input_tokens'] + output
    return found


def _error(interaction, status):
    errors = interaction.get('errors')
    first = next((e for e in errors if isinstance(e, dict)), None) if isinstance(errors, list) else None
    if first is None and isinstance(interaction.get('error'), dict):
        first = interaction['error']
    code = first.get('code') if first and isinstance(first.get('code'), str) and first.get('code') else None
    message = first.get('message') if first and isinstance(first.get('message'), str) else ''
    return {'code': code or 'gemini_' + str(status), 'message': message}


def parse(interaction):
    """Return `(event_bytes, completed_output)` for one Interactions response."""
    status = interaction.get('status')
    raw = json.dumps({'type': 'gemini.interaction', 'interaction': interaction}, separators=(',', ':'))
    output = None
    if status in ('completed', 'requires_action'):
        output = [_item(step) for step in interaction.get('steps') or []]
        response = {'status': 'completed', 'output': output, 'usage': usage(interaction.get('usage'))}
        terminal = {'type': 'response.completed', 'response': response}
    elif status == 'incomplete':
        error = _error(interaction, status)
        reason = error['code'] if error['code'] != 'gemini_incomplete' else 'max_output_tokens'
        terminal = {'type': 'response.incomplete', 'response': {
            'status': 'incomplete', 'incomplete_details': {'reason': reason},
            'usage': usage(interaction.get('usage'))}}
    else:
        terminal = {'type': 'response.failed', 'response': {
            'status': 'failed', 'error': _error(interaction, status),
            'usage': usage(interaction.get('usage'))}}
    return (raw + '\n' + json.dumps(terminal, separators=(',', ':')) + '\n').encode(), output


def events(interaction):
    """Newline-terminated event messages: the raw interaction, then the terminal Responses event."""
    return parse(interaction)[0]
