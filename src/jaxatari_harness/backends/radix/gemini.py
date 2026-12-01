"""Gemini's Interactions API behind the harness's Responses items.

The learner loop keeps its history as Responses items, as on every other route. This module
translates one stateless Responses request into an Interactions request (`store: false`, the full
history resent each turn, as the other routes do) and the answer back into one terminal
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


def request(body, service_tier='standard'):
    """The Interactions request for one Responses request body (a dict), on the given service tier."""
    names, steps = {}, []
    for item in body['input']:
        kind = item.get('type')
        if STEP in item:
            steps.append(item[STEP])
            if kind == 'function_call':
                names[item['call_id']] = item['name']
        elif kind == 'message' and item.get('role') in ('user', 'developer', 'system'):
            steps.append({'type': 'user_input', 'content': [{'type': 'text', 'text': _text(item['content'])}]})
        elif kind == 'message' and item.get('role') == 'assistant':
            steps.append({'type': 'model_output', 'content': [{'type': 'text', 'text': _text(item['content'])}]})
        elif kind == 'function_call':
            names[item['call_id']] = item['name']
            steps.append({'type': 'function_call', 'id': item['call_id'], 'name': item['name'],
                          'arguments': json.loads(item['arguments'] or '{}')})
        elif kind in ('function_call_output', 'custom_tool_call_output'):
            steps.append({'type': 'function_result', 'call_id': item['call_id'],
                          'name': names.get(item['call_id'], 'unknown'), 'result': _text(item['output'])})
        elif kind == 'reasoning':
            continue  # reasoning without a Gemini step has no signature to return
        else:
            raise ValueError('the Gemini route cannot send a ' + str(kind) + ' item')
    out = {'model': body['model'], 'input': steps, 'store': False,
           'generation_config': {'thinking_level': body['reasoning']['effort'], 'thinking_summaries': 'none'}}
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


def events(interaction):
    """Newline-terminated event messages: the raw interaction, then the terminal Responses event."""
    status = interaction.get('status')
    raw = json.dumps({'type': 'gemini.interaction', 'interaction': interaction}, separators=(',', ':'))
    if status in ('completed', 'requires_action'):
        response = {'status': 'completed', 'output': [_item(step) for step in interaction.get('steps') or []],
                    'usage': usage(interaction.get('usage'))}
        terminal = {'type': 'response.completed', 'response': response}
    elif status == 'incomplete':
        terminal = {'type': 'response.incomplete', 'response': {
            'status': 'incomplete', 'incomplete_details': {'reason': 'max_output_tokens'},
            'usage': usage(interaction.get('usage'))}}
    else:
        terminal = {'type': 'response.failed', 'response': {
            'status': 'failed', 'error': {'code': 'gemini_' + str(status), 'message': ''},
            'usage': usage(interaction.get('usage'))}}
    return (raw + '\n' + json.dumps(terminal, separators=(',', ':')) + '\n').encode()
