#!/usr/bin/env python3
"""Run the S1 free-tools learners for Frostbite, Donkey Kong and King Kong, two at a time.

Each cell names its backend's runtime package and interpreter: Codex reference cells use the
package of the original Codex S1/S2 study (`s1-s2-20261116`), custom cells the custom S1/S2
study's package (`custom-s1-s2-20261118-r3`). At most two learners run on this machine at once,
counting other queues through the shared run-slot locks (`.local/jaxatari/operations.json`,
`max_parallel_runs`); launches are at least `STAGGER` apart and each waits until the machine is
awake and online. A learner that stops on the plan's usage limit pauses the queue (macOS
notification) until one minute after the reset time Codex names, or, without one (weekly limit),
until an ephemeral Codex probe succeeds; the cell is then retried with the next attempt number.
Any other learner end is recorded and the queue moves on. Each frozen policy gets the study's fresh-start evaluation
on a GitHub-hosted Linux runner in the background.
"""
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import socket
import subprocess
import re
import tempfile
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
QUOTA_STOPS = {'account_usage_limit', 'account_usage_unavailable'}
# Codex: "You've hit your usage limit. ... try again at 4:18 PM." (a later day names the date)
RESET = re.compile(r'try again at (\d{1,2}:\d{2} [AP]M)\.')
PROBE_EVERY = 1800  # seconds between usage probes when no reset time is known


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
    """`quota` when the learner stopped on the plan's usage limit (custom stop reason or Codex's
    message), else `frozen` or the learner's stop reason."""
    private = directory / 'private'
    texts = [p.read_text(errors='replace') for p in (private / 'learner-events.jsonl', private / 'learner-stderr.log')
             if p.is_file()]
    stop = read(private / 'learner-status.json').get('stop_reason')
    if stop in QUOTA_STOPS or any('usage limit' in text for text in texts):
        return 'quota'
    if (private / 'frozen/freeze.json').is_file() and read(private / 'result.json').get('policy_sha256'):
        return 'frozen'
    return stop or 'no_policy'


def quota_reset(directory):
    """The reset time Codex names for the same day (the 5 h window), or None (weekly or unknown)."""
    for path in (directory / 'private/learner-events.jsonl', directory / 'private/learner-stderr.log'):
        match = RESET.search(path.read_text(errors='replace')) if path.is_file() else None
        if match:
            local = datetime.now().astimezone()
            clock = datetime.strptime(match.group(1), '%I:%M %p')
            reset = local.replace(hour=clock.hour, minute=clock.minute, second=0, microsecond=0)
            return reset if reset > local else None
    return None


def usage_available():
    """One ephemeral Codex prompt on the plan's account; it fails while the usage limit holds."""
    with tempfile.TemporaryDirectory() as scratch:
        try:
            result = subprocess.run([CODEX, 'exec', '--ephemeral', '--skip-git-repo-check', '-s', 'read-only',
                                     '-m', 'gpt-6.1-sol', '-c', 'model_reasoning_effort="low"',
                                     'Reply with the current UTC time only.'], cwd=scratch, capture_output=True,
                                    text=True, timeout=300, env=dict(os.environ, CODEX_HOME=str(CODEX_HOME)))
        except subprocess.TimeoutExpired:
            return False
    return result.returncode == 0 and 'usage limit' not in result.stdout + result.stderr


def notify(message):
    print(f'{now()} {message}', flush=True)
    subprocess.run(['osascript', '-e', f'display notification "{message}" with title "Atari Foundry queue"'],
                   check=False)


class Queue:
    def __init__(self, plan):
        self.plan, self.path = plan, STATE / 'progress.json'
        self.state = read(self.path) or {'attempts': []}
        if any(r['outcome'] == 'running' for r in self.state['attempts']):
            raise RuntimeError('A previous launch did not record its end; reconcile progress.json first')
        for row in self.state['attempts']:  # rows from before quota stops were recognized
            if row['phase'] == 'learn':
                row['outcome'] = learner_outcome(Path(row['directory']))
        self.children = {}  # run_id -> (process, row, log, cell)
        self.last_launch = -STAGGER
        self.pause_until = None  # set by a usage-limit stop; cleared by a successful usage probe
        learned = [r for r in self.state['attempts'] if r['phase'] == 'learn']
        if learned and learned[-1]['outcome'] == 'quota':
            self.pause(learned[-1]['run_id'], Path(learned[-1]['directory']))

    def save(self):
        write(self.path, self.state)

    def tries(self, cell):
        return [r for r in self.state['attempts'] if r['phase'] == 'learn' and r['cell'] == cell['name']]

    def pending(self):
        """Cells without a learner that ended for a reason other than the usage limit; a quota stop
        is retried with the next attempt number."""
        return [c for c in self.plan['cells'] if all(r['outcome'] == 'quota' for r in self.tries(c))]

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
        run_id = cell['run_id'].rsplit('-a', 1)[0] + f"-a{len(self.tries(cell)) + 1:02d}"
        args = [CONFIG / cell['config'], '--run-id', run_id]
        if cell['backend'] == 'codex':
            args += ['--learner', CODEX, '--learner-auth-home', CODEX_HOME]
        command = [python, '-B', ROOT / receipt['path'] / 'tools/run.py', 'start', *args, '--python', python]
        self.start('learn', cell, run_id, command, ROOT / '.runs' / cell['game'] / run_id)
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
            if row['phase'] == 'learn' and row['outcome'] == 'quota' and self.pause_until is None:
                self.pause(run_id, directory)

    def pause(self, run_id, directory):
        reset = quota_reset(directory)
        self.pause_until = reset.timestamp() + 60 if reset else time.time()  # else probe now, then every PROBE_EVERY
        notify(f"Usage limit hit ({run_id}); learning paused until "
               + (reset.strftime('%H:%M') + ' + 1 min' if reset else 'a usage probe succeeds (weekly or unknown reset)'))

    def learners(self):
        return sum(1 for _, row, _, _ in self.children.values() if row['phase'] == 'learn')

    def resume_if_usable(self):
        if self.pause_until is None or time.time() < self.pause_until or self.learners():
            return
        if usage_available():
            self.pause_until = None
            notify('Usage available again; learning resumes')
        else:
            self.pause_until = time.time() + PROBE_EVERY

    def run(self):
        while self.pending() or self.children:
            self.plan = read(CONFIG / 'plan.json') or self.plan  # edits to the order or cells apply live
            self.collect()
            self.resume_if_usable()
            running = {row['cell'] for _, row, _, _ in self.children.values() if row['phase'] == 'learn'}
            pending = [c for c in self.pending() if c['name'] not in running]
            if (pending and self.pause_until is None and self.learners() < MAX_PARALLEL
                    and free_run_slots() > 0 and time.monotonic() - self.last_launch >= STAGGER):
                wait_until_ready()
                if free_run_slots() > 0:
                    self.learn(pending[0])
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
