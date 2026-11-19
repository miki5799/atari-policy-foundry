"""Execute the two-arm horizon pilot serially on the designated installation."""
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path.home() / 'dev/atari_policy_foundry_mirror'
STATE = Path(__file__).resolve().parent
PACKAGE = ROOT / '.local/jaxatari/packages/custom-harness-qualification-20261115-r1'
PREFIX = 'seaquest-custom-horizon-20261116'
ENV = dict(os.environ, JAXATARI_INSTALLATION_ROOT=str(ROOT))


def read(path):
    return json.loads(path.read_text())


def call(tool, *args, deadline=False, quiet=False):
    prefix = ['/opt/homebrew/bin/gtimeout', '--signal=INT', '300s'] if deadline else []
    subprocess.run([*prefix, sys.executable, '-B', PACKAGE / 'tools' / f'{tool}.py', *args],
                   env=ENV, check=True, stdout=subprocess.DEVNULL if quiet else None)


def verify():
    sys.path.insert(0, str(PACKAGE / 'src'))
    from jaxatari_harness.runtime_package import verify as verify_package

    verify_package(PACKAGE, commit='74f23333288416a83f52bdc17afa62b35aecf33c',
                   manifest_sha256='cbfac7997178b06b10311ad0a4de6e1f75067e981dc8882569c3ffbd1961da0e')
    fixed = read(STATE / 'fixed.json')
    chosen = read(STATE / 'chosen.json')
    expected = {**fixed, 'tests': {**fixed['tests'], 'frames': 'chosen'}}
    if fixed['tests'] != {'mode': 'sync', 'frames': 4000} or chosen != expected:
        raise ValueError('The recipes must differ only in test horizon.')
    for arm in ('chosen', 'fixed'):
        call('run', 'inspect', STATE / f'{arm}.json', quiet=True)
    call('evaluate', 'inspect', STATE / 'evaluation.json', quiet=True)


def execute():
    study = ROOT / '.runs/_studies/interactive-access-20261116'
    with (study / 'scheduler.lock').open('r+') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if any(row['outcome'] == 'running' for row in read(study / 'progress.json')['attempts']):
            raise ValueError('The S1/S2 queue has an unresolved running attempt.')
        with (STATE / 'attempt.json').open('x') as file:
            json.dump({'started_at': datetime.now(timezone.utc).isoformat()}, file)
            file.flush()
            os.fsync(file.fileno())
        accepted = []
        for arm in ('chosen', 'fixed'):
            run_id = f'{PREFIX}-{arm}-01'
            run = ROOT / '.runs/seaquest' / run_id
            call('run', 'start', STATE / f'{arm}.json', '--run-id', run_id, '--python', sys.executable)
            result = read(run / 'private/result.json')
            status = read(run / 'private/learner-status.json')
            report = read(run / 'terminal-report.json')
            budget = result['learning_budget']
            if (not report['lifecycle']['owned_close_succeeded'] or report['errors']
                    or budget['broker_close_errors'] or budget['telemetry_failure_type']):
                raise ValueError(f'{run_id}: lifecycle or accounting failure.')
            if result.get('completion', {}).get('status') == 'accepted' and result.get('policy_sha256'):
                accepted.append((arm, run, result['policy_sha256']))
            elif status['stop_reason'] not in {'wall_deadline', 'request_limit', 'model_stopped'}:
                raise ValueError(f'{run_id}: stopped at {status["stop_reason"]}.')
        for arm, run, policy_hash in accepted:
            evaluation_id = f'{PREFIX}-{arm}-eval-01'
            directory = ROOT / '.runs/seaquest' / evaluation_id
            call('evaluate', 'reserve', STATE / 'evaluation.json', '--run', run,
                 '--evaluation-id', evaluation_id, '--python', sys.executable)
            call('evaluate', 'execute', directory, deadline=True)
            result = read(directory / 'private/result.json')
            if (result['status'] != 'completed' or not result['held_out']
                    or result['policy_sha256'] != policy_hash or result['scoring']['primary_mean'] is None):
                raise ValueError(f'{evaluation_id}: held-out score or policy hash invalid.')
        print(f'Pilot finished with {len(accepted)} evaluated policies.')


if __name__ == '__main__':
    os.umask(0o077)
    if sys.argv[1:] not in (['--verify'], ['--start']):
        raise SystemExit('Usage: launch.py --verify | --start')
    verify()
    if sys.argv[1:] == ['--start']:
        execute()
