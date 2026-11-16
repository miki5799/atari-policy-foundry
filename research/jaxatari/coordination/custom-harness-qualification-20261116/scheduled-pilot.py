"""Run the adjusted Seaquest learning pilot once."""

from datetime import datetime
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
from zoneinfo import ZoneInfo


ROOT = Path.home() / 'dev/atari_policy_foundry_mirror'
STUDY = ROOT / '.runs/_studies/interactive-access-20261116'
STATE = Path(__file__).resolve().parent
PACKAGE = ROOT / '.local/jaxatari/packages/custom-harness-qualification-20261115-r1'
RECIPE = STATE / 'seaquest-free.json'
ZONE = ZoneInfo('Europe/Berlin')
START = datetime(2026, 11, 17, 8, tzinfo=ZONE)
CUTOFF = START.replace(minute=15)
RUN_ID = 'seaquest-custom-qualification-20261117-01'


def verify():
    sys.path.insert(0, str(PACKAGE / 'src'))
    from jaxatari_harness.runtime_package import verify as verify_package

    verify_package(PACKAGE, commit='74f23333288416a83f52bdc17afa62b35aecf33c',
                   manifest_sha256='cbfac7997178b06b10311ad0a4de6e1f75067e981dc8882569c3ffbd1961da0e')
    env = dict(os.environ, JAXATARI_INSTALLATION_ROOT=str(ROOT))
    command = [sys.executable, '-B', str(PACKAGE / 'tools/run.py')]
    subprocess.run([*command, 'inspect', str(RECIPE)], env=env, check=True,
                   stdout=subprocess.DEVNULL)
    return command, env


def main():
    if sys.argv[1:] == ['--verify']:
        verify()
        print('Pinned package and learner recipe verified.')
        return 0
    immediate = sys.argv[1:] == ['--start-now']
    if sys.argv[1:] and not immediate:
        raise SystemExit('Usage: scheduled-pilot.py [--verify | --start-now]')
    if not immediate and not START <= datetime.now(ZONE) < CUTOFF:
        print('Outside the approved launch window.')
        return 0
    os.umask(0o077)
    with (STUDY / 'scheduler.lock').open('r+') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        progress = json.loads((STUDY / 'progress.json').read_text())
        if any(row['outcome'] == 'running' for row in progress['attempts']):
            raise SystemExit('Study has an unresolved running attempt.')
        command, env = verify()
        if not immediate and not START <= datetime.now(ZONE) < CUTOFF:
            raise SystemExit('Launch window elapsed during preflight.')
        run_id = 'seaquest-custom-qualification-20261116-free-01' if immediate else RUN_ID
        try:
            with (STATE / 'attempt.json').open('x') as receipt:
                json.dump({'run_id': run_id, 'launched_at': datetime.now(ZONE).isoformat()}, receipt)
                receipt.write('\n')
                receipt.flush()
                os.fsync(receipt.fileno())
        except FileExistsError:
            print('This schedule already attempted the pilot.')
            return 0
        result = subprocess.run([*command, 'start', str(RECIPE), '--run-id', run_id,
                                 '--python', sys.executable], env=env, check=False)
        evidence = ROOT / '.runs/seaquest' / run_id
        print(f'Launcher exit {result.returncode}. Review the qualification evidence at {evidence}.')
        return result.returncode


if __name__ == '__main__':
    raise SystemExit(main())
