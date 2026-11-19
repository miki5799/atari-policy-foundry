#!/usr/bin/env python3
"""Run the S1 free-tools learners for Frostbite, Donkey Kong and King Kong, two at a time.

Each cell names its backend's runtime package and interpreter: Codex reference cells use the
package of the original Codex S1/S2 study (`s1-s2-20261116`), custom cells the custom S1/S2
study's package (`custom-s1-s2-20261118-r3`). At most two learners run on this machine at once,
counting other queues through the shared run-slot locks (`.local/jaxatari/operations.json`,
`max_parallel_runs`); launches are at least `STAGGER` apart and each waits until the machine is
awake and online. A learner that ends without a frozen policy is recorded and the queue moves on;
retries are the operator's decision. Each frozen policy gets the study's fresh-start evaluation
on a GitHub-hosted Linux runner in the background.
"""
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import socket
import subprocess
import time

CONFIG = Path(__file__).resolve().parent
ROOT = Path(os.environ.get('JAXATARI_STUDY_ROOT', CONFIG.parents[3])).resolve()
STATE = ROOT / '.runs/_studies/s1-free-games-20261119'
PACKAGES = ROOT / '.local/jaxatari/packages'
CODEX = ROOT / '.local/codex/packages/standalone/releases/0.160.0-aarch64-apple-darwin/bin/codex'
CODEX_HOME = Path.home() / '.codex'
EVAL_PACKAGE = PACKAGES / 'mod-transfer-remote-20261117'
EVAL_PYTHON = ROOT / '.venv/bin/python'
RUNNER = 'ubuntu-24.04'
MAX_PARALLEL = 2
STAGGER = 120  # seconds between learner launches


def read(path):
    return json.loads(path.read_text()) if path.is_file() else {}


def write(path, value):
    scratch = path.with_suffix('.tmp')
    scratch.write_text(json.dumps(value, indent=2) + '\n')
    scratch.replace(path)


def now():
    return datetime.now(timezone.utc).isoformat()


def online():
    try:
        socket.create_connection(('api.openai.com', 443), timeout=10).close()
        return True
    except OSError:
        return False


def wait_until_ready(settle=60):
    """Online at both ends of `settle` seconds with no sleep in between (see the custom S1/S2 scheduler)."""
    while True:
        wall, awake = time.time(), time.monotonic()
        if online():
            time.sleep(settle)
            if (time.time() - wall) - (time.monotonic() - awake) < 5 and online():
                return
        time.sleep(settle)


def free_run_slots():
    """Run slots that no learner or local evaluation holds, from any queue."""
    count = read(ROOT / '.local/jaxatari/operations.json').get('max_parallel_runs', 1)
    free = 0
    for i in range(count):
        with (ROOT / f'.local/jaxatari/run-slot-{i}.lock').open('a+') as handle:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                continue
            fcntl.flock(handle, fcntl.LOCK_UN)
            free += 1
    return free


def learner_outcome(directory):
    private = directory / 'private'
    if (private / 'frozen/freeze.json').is_file() and read(private / 'result.json').get('policy_sha256'):
        return 'frozen'
    return read(private / 'learner-status.json').get('stop_reason') or 'no_policy'


class Queue:
    def __init__(self, plan):
        self.plan, self.path = plan, STATE / 'progress.json'
        self.state = read(self.path) or {'attempts': []}
        if any(r['outcome'] == 'running' for r in self.state['attempts']):
            raise RuntimeError('A previous launch did not record its end; reconcile progress.json first')
        self.children = {}  # run_id -> (process, row, log, cell)
        self.last_launch = -STAGGER

    def save(self):
        write(self.path, self.state)

    def started(self, run_id):
        return any(r['run_id'] == run_id and r['phase'] == 'learn' for r in self.state['attempts'])

    def start(self, phase, cell, run_id, command, directory):
        row = {'phase': phase, 'cell': cell['name'], 'run_id': run_id, 'directory': str(directory),
               'started_at': now(), 'outcome': 'running'}
        self.state['attempts'].append(row)
        self.save()
        print(f"{row['started_at']} {phase} {run_id}", flush=True)
        log = (STATE / f'{run_id}.log').open('a')
        process = subprocess.Popen([str(c) for c in command], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                                   env=dict(os.environ, JAXATARI_INSTALLATION_ROOT=str(ROOT)))
        self.children[run_id] = (process, row, log, cell)

    def learn(self, cell):
        receipt = read(PACKAGES / (cell['package'] + '.json'))
        python = ROOT / cell['python']
        args = [CONFIG / cell['config'], '--run-id', cell['run_id']]
        if cell['backend'] == 'codex':
            args += ['--learner', CODEX, '--learner-auth-home', CODEX_HOME]
        command = [python, '-B', ROOT / receipt['path'] / 'tools/run.py', 'start', *args, '--python', python]
        self.start('learn', cell, cell['run_id'], command, ROOT / '.runs' / cell['game'] / cell['run_id'])
        self.last_launch = time.monotonic()

    def evaluate(self, cell, parent):
        run_id = parent['run_id'] + '-eval'
        command = [EVAL_PYTHON, '-B', EVAL_PACKAGE / 'tools/evaluate.py', 'start', CONFIG / 'eval.json',
                   '--run', parent['directory'], '--evaluation-id', run_id, '--remote', RUNNER]
        self.start('evaluate', cell, run_id, command, Path(parent['directory']).parent / run_id)

    def collect(self):
        for run_id, (process, row, log, cell) in list(self.children.items()):
            code = process.poll()
            if code is None:
                continue
            log.close()
            del self.children[run_id]
            directory = Path(row['directory'])
            if row['phase'] == 'learn':
                row['outcome'] = learner_outcome(directory)
            else:
                scoring = read(directory / 'private/result.json').get('scoring', {})
                row['outcome'] = 'scored' if scoring.get('primary_mean') is not None else 'missing_score'
            row.update(exit_code=code, ended_at=now())
            self.save()
            print(f"{run_id}: {row['outcome']}", flush=True)
            if row['phase'] == 'learn' and row['outcome'] == 'frozen':
                self.evaluate(cell, row)

    def learners(self):
        return sum(1 for _, row, _, _ in self.children.values() if row['phase'] == 'learn')

    def run(self):
        pending = [c for c in self.plan['cells'] if not self.started(c['run_id'])]
        while pending or self.children:
            self.collect()
            if (pending and self.learners() < MAX_PARALLEL and free_run_slots() > 0
                    and time.monotonic() - self.last_launch >= STAGGER):
                wait_until_ready()
                if free_run_slots() > 0:
                    self.learn(pending.pop(0))
            time.sleep(15)
        self.state['complete'] = True
        self.save()


def main():
    plan = read(CONFIG / 'plan.json')
    for cell in plan['cells']:
        if read(PACKAGES / (cell['package'] + '.json')).get('commit') != cell['source_commit']:
            raise RuntimeError(f"Package {cell['package']} is missing or not at {cell['source_commit']}")
    STATE.mkdir(parents=True, exist_ok=True)
    os.umask(0o077)
    with (STATE / 'scheduler.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        Queue(plan).run()


if __name__ == '__main__':
    main()
