"""Launch the S1 custom counterpart once and summarize provider-reported usage."""
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path.home() / 'dev/atari_policy_foundry_mirror'
STATE = Path(__file__).resolve().parent
STUDY = ROOT / '.runs/_studies/interactive-access-20261116'
PACKAGE = ROOT / '.local/jaxatari/packages/custom-harness-qualification-20261115-r1'
REFERENCE = ROOT / '.runs/seaquest/s1-b1-seaquest-free-20261116-a02'
RUN_ID = 'seaquest-custom-s1-free-20261116-01'
RUN = ROOT / '.runs/seaquest' / RUN_ID
COMMAND = [sys.executable, '-B', str(PACKAGE / 'tools/run.py')]
ENV = dict(os.environ, JAXATARI_INSTALLATION_ROOT=str(ROOT))
PRICE_SOURCE = 'https://developers.openai.com/api/docs/models/gpt-6.1-sol'
METRICS = ('input_tokens', 'cached_input_tokens', 'output_tokens',
           'reasoning_output_tokens', 'total_tokens')


def verify():
    sys.path.insert(0, str(PACKAGE / 'src'))
    from jaxatari_harness.runtime_package import verify as verify_package

    verify_package(PACKAGE, commit='74f23333288416a83f52bdc17afa62b35aecf33c',
                   manifest_sha256='cbfac7997178b06b10311ad0a4de6e1f75067e981dc8882569c3ffbd1961da0e')
    old = json.loads((REFERENCE / 'recipe.json').read_text())['contract']
    result = subprocess.check_output([*COMMAND, 'inspect', STATE / 'seaquest-free.json'], env=ENV)
    new = json.loads(result)['contract']
    transport_fields = {'backend', 'context', 'learner_limits', 'model_route', 'transport'}
    differences = {key for key in old.keys() | new.keys() if old.get(key) != new.get(key)}
    if old['backend'] != 'codex' or new['backend'] != 'custom' or differences != transport_fields:
        raise ValueError(f'Unexpected changes from the completed S1 contract: {sorted(differences)}')


def usage_report():
    attempts = {}
    transcript = RUN / 'private/custom-transcript.jsonl'
    if transcript.is_file():
        with transcript.open() as stream:
            for line in stream:
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    if not line.endswith('\n'):
                        break
                    raise
                if row['kind'] == 'model_request':
                    attempts.setdefault(row['attempt'], {})
                if row['kind'] == 'model_exchange' and row['usage']['origin'] == 'transport_reported':
                    attempts[row['attempt']] = row['usage']['metrics']
    rows = list(attempts.values())
    totals = {key: sum(row[key] for row in rows if row.get(key) is not None) for key in METRICS}
    missing = {key: sum(row.get(key) is None for row in rows) for key in METRICS}
    uncached = 0
    lower = upper = 0.0
    priced = 0
    for row in rows:
        incoming, cached, output = (row.get(key) for key in
                                    ('input_tokens', 'cached_input_tokens', 'output_tokens'))
        cache_known = incoming is not None and cached is not None and 0 <= cached <= incoming
        if cache_known:
            uncached += incoming - cached
        if incoming is None or output is None:
            continue
        input_scale, output_scale = (2, 1.5) if incoming > 272_000 else (1, 1)
        low_cache = cached if cache_known else incoming
        high_cache = cached if cache_known else 0
        lower += ((2 * (incoming - low_cache) + 0.10 * low_cache) * input_scale
                  + 10 * output * output_scale) / 1_000_000
        upper += ((2 * (incoming - high_cache) + 0.10 * high_cache) * input_scale
                  + 10 * output * output_scale) / 1_000_000
        priced += 1
    return {
        'run_id': RUN_ID, 'model': 'gpt-6.1-sol', 'logged_attempts': len(rows),
        'reported_token_sums': {**totals, 'derived_uncached_input_tokens': uncached},
        'attempts_missing_metric': missing,
        'api_equivalent_usd_for_priced_attempts': {
            'lower': round(lower, 6) if priced else None,
            'upper': round(upper, 6) if priced else None,
            'priced_attempts': priced, 'unpriced_attempts': len(rows) - priced,
            'pricing_source': PRICE_SOURCE, 'rates_date': '2026-11-16',
            'tier': 'standard', 'cache_write_charges_included': False,
        },
    }


def main():
    mode = sys.argv[1:]
    if mode == ['--usage']:
        print(json.dumps(usage_report(), indent=2))
        return 0
    if mode not in (['--verify'], ['--start']):
        raise SystemExit('Usage: launch.py --verify | --start | --usage')
    verify()
    if mode == ['--verify']:
        return 0
    os.umask(0o077)
    with (STUDY / 'scheduler.lock').open('r+') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        state = json.loads((STUDY / 'progress.json').read_text())
        if any(row['outcome'] == 'running' for row in state['attempts']):
            raise ValueError('The original study has an unresolved running attempt.')
        with (STATE / 'attempt.json').open('x') as claim:
            json.dump({'run_id': RUN_ID}, claim)
        code = None
        try:
            result = subprocess.run([*COMMAND, 'start', STATE / 'seaquest-free.json',
                                     '--run-id', RUN_ID, '--python', sys.executable], env=ENV)
            code = result.returncode
            return code
        finally:
            report = {**usage_report(), 'launcher_exit_code': code}
            path = STATE / 'usage.json'
            temporary = path.with_suffix('.tmp')
            temporary.write_text(json.dumps(report, indent=2) + '\n')
            temporary.replace(path)


if __name__ == '__main__':
    raise SystemExit(main())
