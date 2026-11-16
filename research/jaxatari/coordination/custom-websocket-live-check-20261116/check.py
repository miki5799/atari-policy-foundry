"""Bounded live check of the custom learner's WebSocket transport (no game, no capsule).

Questions, each answered from provider-reported events only:
1. Does the SIWC route accept the final `response.create` message (no `stream` field)?
2. Does the next request continue on the same connection with only the new items?
3. How much of the input is cached as the conversation grows?
4. Does the connection and its continuation survive idle gaps like long tool calls?

One conversation through the real `ResponsesAPI` worker: at most 10 requests, `gpt-6.1-sol` at
low effort, synthetic tool outputs (about 1.5k tokens each) instead of command execution. Idle
gaps of 150 s after request 3 and 420 s after request 6. The check stops at the first outcome
other than a completed response. Results hold counts and outcomes only: no tokens, no
response content, no encrypted reasoning.

Usage: check.py <unix start time>   (waits until then; `now` starts at once)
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
from jaxatari_harness.backends.custom.events import completed_response  # noqa: E402
from jaxatari_harness.backends.custom.siwc import account_home, authorized_connection  # noqa: E402
from jaxatari_harness.backends.custom.transport import ResponsesAPI  # noqa: E402

CONTRACT = {'model': 'gpt-6.1-sol', 'reasoning_effort': 'low'}
REQUESTS = 10
GAPS = {3: 150, 6: 420}
RESPONSE_BYTES = 4 * 1024**2
TIMEOUT = 300
RESULTS = HERE / 'results.jsonl'
SUMMARY = HERE / 'summary.json'


def tool_output(step):
    lines = [f'synthetic-check step {step} line {n:03d}: frame={n * 37 % 1000:03d} '
             f'reward={(n * 11) % 7} lives={3 - n % 3} note=placeholder output for transport check'
             for n in range(80)]
    return '\n'.join(lines)


def record(row):
    with RESULTS.open('a') as handle:
        handle.write(json.dumps(row) + '\n')
    print(json.dumps(row), flush=True)


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    if sys.argv[1] != 'now':
        while (remaining := float(sys.argv[1]) - time.time()) > 0:
            time.sleep(min(remaining, 30))
    if RESULTS.exists():
        raise SystemExit('results.jsonl exists; this check runs once.')
    head = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(['git', '-C', str(ROOT), 'status', '--porcelain', '--', 'src'],
                           capture_output=True, text=True).stdout.strip()
    session = str(uuid.uuid4())
    record({'kind': 'start', 'at': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'source_commit': head,
            'src_dirty': bool(dirty), 'route': context.ROUTE, **CONTRACT})
    api = ResponsesAPI(authorized_connection(account_home())['registration'])
    history, used, rows = context.initial_history(), set(), []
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
            if failure:
                # Keep only the provider's error code/type, never the event bodies.
                errors = [json.loads(m) for m in exchange.payload.splitlines() if b'"error"' in m]
                row['provider_errors'] = [{k: (e.get('error') or {}).get(k) if isinstance(e.get('error'), dict)
                                           else e.get(k) for k in ('type', 'code')} for e in errors][:3]
            rows.append(row)
            record(row)
            if failure:
                break
            items, action = context.next_action(response, used)
            history += items
            if action is None:
                history.append({'role': 'user', 'content': 'Continue with the next step.'})
            else:
                used.add(action[0])
                history.append({'type': 'function_call_output', 'call_id': action[0], 'output': tool_output(number)})
            if number in GAPS:
                record({'kind': 'idle', 'after': number, 'seconds': GAPS[number]})
                time.sleep(GAPS[number])
    finally:
        api.close()
    done = [r for r in rows if r['outcome'] == 'completed']
    later = [r for r in done if r['number'] > 1 and r['input_tokens']]
    summary = {
        'requests': len(rows), 'completed': len(done), 'stop': rows[-1]['outcome'] if rows else None,
        'connections_opened': sum(r['connection'] == 'opened' for r in rows),
        'incremental': sum(bool(r['incremental']) for r in rows),
        'after_idle': [{k: r[k] for k in ('number', 'connection', 'incremental', 'outcome')}
                       for r in rows if r['number'] - 1 in GAPS],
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
