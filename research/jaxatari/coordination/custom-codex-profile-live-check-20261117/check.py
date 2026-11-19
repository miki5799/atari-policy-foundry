"""Bounded live check of the `codex-0.160` learner profile on route `siwc-responses-ws-v2`
(no game, no capsule, no command execution).

Questions, each answered from provider-reported events only:
1. Does the SIWC route accept the v2 request (Responses Lite prefix with an `additional_tools`
   developer item, `stream: true`, `reasoning.context: all_turns`, `text.verbosity: low`)?
2. Does the model call Codex's `exec_command` / `write_stdin` tools in a form the custom
   learner accepts (`context.next_action(..., codex=True)`)?
3. Does continuation stay incremental on one connection, and how much input is cached?

One conversation through the real `ResponsesAPI` worker: at most 8 requests, `gpt-6.1-sol` at
low effort, the real Codex opening for a nonexistent placeholder capsule path, and synthetic
tool outputs in Codex's `response_text` format instead of executing anything. No idle gaps
(measured on 2026-11-16). Stops at the first outcome other than a completed response.
Results hold counts, tool names and argument keys only: no tokens, no commands, no response
content, no encrypted reasoning.

Usage: check.py
"""
import json
from pathlib import Path
import subprocess
import sys
import time
import uuid

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from jaxatari_harness.backends.custom import context  # noqa: E402
from jaxatari_harness.backends.custom.codex_context import opening  # noqa: E402
from jaxatari_harness.backends.custom.events import completed_response  # noqa: E402
from jaxatari_harness.backends.custom.siwc import account_home, authorized_connection  # noqa: E402
from jaxatari_harness.backends.custom.transport import ResponsesAPI  # noqa: E402
from jaxatari_harness.backends.custom.unified_exec import response_text  # noqa: E402

CONTRACT = {'model': 'gpt-6.1-sol', 'reasoning_effort': 'low', 'learner_profile': 'codex-0.160'}
REQUESTS = 8
RESPONSE_BYTES = 4 * 1024**2
TIMEOUT = 300
CAPSULE = '/private/var/empty/live-check-capsule'
RESULTS = HERE / 'results.jsonl'
SUMMARY = HERE / 'summary.json'


def tool_output(step, name):
    lines = [f'synthetic-check step {step} line {n:03d}: placeholder output for a transport check; '
             f'no capsule exists in this check, the task cannot be carried out' for n in range(40)]
    raw = ('\n'.join(lines) + '\n').encode()
    return response_text(raw, 0, 0.05, 10_000, exit_code=0)


def record(row):
    with RESULTS.open('a') as handle:
        handle.write(json.dumps(row) + '\n')
    print(json.dumps(row), flush=True)


def main():
    if RESULTS.exists():
        raise SystemExit('results.jsonl exists; this check runs once.')
    head = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(['git', '-C', str(ROOT), 'status', '--porcelain', '--', 'src'],
                           capture_output=True, text=True).stdout.strip()
    session = str(uuid.uuid4())
    record({'kind': 'start', 'at': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'source_commit': head,
            'src_dirty': bool(dirty), 'route': context.ROUTE, **CONTRACT})
    api = ResponsesAPI(authorized_connection(account_home())['registration'])
    history = opening(CONTRACT['model'], CAPSULE, {'base_prefix': sys.base_prefix})
    used, rows = set(), []
    try:
        for number in range(1, REQUESTS + 1):
            body = context.wire(context.request(CONTRACT, history, session))
            started = time.monotonic()
            pending = api.start(body, response_bytes=RESPONSE_BYTES, timeout=TIMEOUT, session=session)
            while (exchange := pending.poll()) is None:
                time.sleep(.005)
            response, failure = completed_response(exchange, RESPONSE_BYTES)
            usage = (response or {}).get('usage') or {}
            events = [json.loads(m).get('type') for m in exchange.payload.splitlines() if m.startswith(b'{')]
            row = {'kind': 'request', 'number': number, 'outcome': failure or 'completed',
                   'transport_outcome': exchange.outcome, 'http_status': exchange.http_status,
                   'connection': exchange.connection, 'incremental': exchange.incremental,
                   'full_request_bytes': len(body), 'sent_bytes': len(exchange.sent),
                   'seconds': round(time.monotonic() - started, 2),
                   'input_tokens': usage.get('input_tokens'),
                   'cached_tokens': (usage.get('input_tokens_details') or {}).get('cached_tokens'),
                   'output_tokens': usage.get('output_tokens'), 'event_types': sorted(set(events))}
            action = None
            if failure:
                errors = [json.loads(m) for m in exchange.payload.splitlines() if b'"error"' in m]
                row['provider_errors'] = [{k: (e.get('error') or {}).get(k) if isinstance(e.get('error'), dict)
                                           else e.get(k) for k in ('type', 'code')} for e in errors][:3]
            else:
                row['output_items'] = [item.get('type') for item in response.get('output') or []]
                try:
                    items, action = context.next_action(response, used, codex=True)
                except context.InvalidResponse as error:
                    row['outcome'] = 'invalid_response'
                    row['invalid'] = str(error)
                    row['calls'] = [{'name': i.get('name'), 'namespace': i.get('namespace')}
                                    for i in response.get('output') or [] if i.get('type') == 'function_call']
                    failure = 'invalid_response'
                else:
                    if action:
                        try:
                            keys = sorted(json.loads(action[2]))
                        except ValueError:
                            keys = 'unparseable'
                        row['call'] = {'name': action[1], 'argument_keys': keys}
            rows.append(row)
            record(row)
            if failure:
                break
            history += items
            if action is None:
                history.append({'role': 'user', 'content': 'Continue with the next step.'})
            else:
                used.add(action[0])
                history.append({'type': 'function_call_output', 'call_id': action[0],
                                'output': tool_output(number, action[1])})
    finally:
        api.close()
    done = [r for r in rows if r['outcome'] == 'completed']
    later = [r for r in done if r['number'] > 1 and r['input_tokens']]
    summary = {
        'requests': len(rows), 'completed': len(done), 'stop': rows[-1]['outcome'] if rows else None,
        'connections_opened': sum(r['connection'] == 'opened' for r in rows),
        'incremental': sum(bool(r['incremental']) for r in rows),
        'tool_calls': [r['call']['name'] for r in done if r.get('call')],
        'cached_share_requests_2_plus': round(sum(r['cached_tokens'] or 0 for r in later)
                                              / max(1, sum(r['input_tokens'] for r in later)), 3),
        'requests_with_cache_hit': sum((r['cached_tokens'] or 0) > 0 for r in later),
        'input_tokens': sum(r['input_tokens'] or 0 for r in done),
        'output_tokens': sum(r['output_tokens'] or 0 for r in done),
    }
    SUMMARY.write_text(json.dumps(summary, indent=2) + '\n')
    record({'kind': 'summary', **summary})


if __name__ == '__main__':
    main()
