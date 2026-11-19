#!/usr/bin/env python3
"""Execute the custom-learner S1/S2 block-one queue through the shared Foundry launchers.

Derived from the pinned scheduler of `interactive-access-20261116` (S1/S2 with Codex). Changes:
the learner is the custom backend (no Codex executable or Codex home is passed); a quota stop
is also recognized from the custom learner's stop reason; instead of fixed retry times a quota
pause lasts one Codex usage window (5 h 5 min) after the failed attempt, and a second
consecutive quota stop of the same slot pauses the queue until an operator resumes it;
every launch first waits until the machine is awake and online (`wait_until_ready`).
Evaluations run on a GitHub-hosted Linux runner (`tools/evaluate.py --remote`) as background
processes started right after each frozen learner, so they never hold up the next learner;
the queue completes once every dispatched evaluation has returned.
"""
from datetime import datetime, timedelta, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import time

CONFIG = Path(__file__).resolve().parent
ROOT = Path(os.environ.get('JAXATARI_STUDY_ROOT', CONFIG.parents[3])).resolve()
STATE = ROOT / '.runs/_studies/custom-s1-s2-20261118'
# The locked .venv (`uv sync --locked`): package r3 requires the environment to match uv.lock.
PYTHON = ROOT / '.venv/bin/python'
# Remote evaluation needs a package with `--remote` whose commit is on GitHub, and the locked .venv.
EVAL_PACKAGE = ROOT / '.local/jaxatari/packages/mod-transfer-remote-20261117'
EVAL_PYTHON = ROOT / '.venv/bin/python'
RUNNER = 'ubuntu-24.04'
QUOTA_WINDOW = timedelta(hours=5, minutes=5)
QUOTA_STOPS = {'account_usage_limit', 'account_usage_unavailable'}
QUOTA = re.compile(
    r'usage\s+limit|\brate[_ -]limit(?:[_ -]exceeded| reached)?\b|'
    r'\binsufficient[_ ]quota\b|\bquota (?:has been )?exceeded\b|'
    r'(?:status(?: code)?|HTTP)[: =]+429\b|\btoo many requests\b',
    re.IGNORECASE,
)


def read(path):
    return json.loads(path.read_text()) if path.is_file() else {}


def write(path, value):
    scratch = path.with_suffix('.tmp')
    with scratch.open('w') as stream:
        json.dump(value, stream, indent=2)
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())
    scratch.replace(path)


def now():
    return datetime.now(timezone.utc)


def wait_until(target):
    while (remaining := (target - now()).total_seconds()) > 0:
        time.sleep(min(30, remaining))


def online():
    try:
        socket.create_connection(('api.openai.com', 443), timeout=10).close()
        return True
    except OSError:
        return False


def wait_until_ready(settle=60):
    """Wait until the provider is reachable at both ends of `settle` seconds without a sleep in
    between. On macOS `time.monotonic` stops while the machine sleeps and the wall clock does not,
    so a short maintenance (dark) wake, as on battery at night, does not count as awake."""
    while True:
        wall, awake = time.time(), time.monotonic()
        if online():
            time.sleep(settle)
            slept = (time.time() - wall) - (time.monotonic() - awake)
            if slept < 5 and online():
                return
        print(f'{now().isoformat()} waiting: machine asleep or provider unreachable', flush=True)
        time.sleep(settle)


def quota_failure(directory, logfile):
    private = directory / 'private'
    if read(private / 'learner-status.json').get('stop_reason') in QUOTA_STOPS:
        return True
    for path in [logfile, private / 'learner-stderr.log', private / 'failure.json']:
        if path.is_file() and QUOTA.search(path.read_text(errors='replace')):
            return True
    events = private / 'learner-events.jsonl'
    if events.is_file():
        with events.open() as stream:
            for line in stream:
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                item = event.get('item') or {}
                if event.get('type') in ('error', 'turn.failed') or item.get('type') == 'error':
                    if QUOTA.search(line):
                        return True
    return False


def classify(phase, directory, logfile, code):
    private = directory / 'private'
    report = read(directory / 'terminal-report.json')
    result = read(private / 'result.json')
    if phase == 'evaluate':
        return 'scored' if result.get('scoring', {}).get('primary_mean') is not None else 'missing_score'
    lifecycle = report.get('lifecycle', {})
    if lifecycle and not lifecycle.get('owned_close_succeeded'):
        return 'unresolved'
    if (code == 0 and lifecycle.get('status') == 'completed' and result.get('policy_sha256')
            and (private / 'frozen/freeze.json').is_file()):
        return 'frozen'
    if quota_failure(directory, logfile):
        return 'quota'
    if code == 0 and result.get('policy_status') == 'no_evaluable_policy':
        return 'no_policy'
    learner = read(private / 'learner-status.json')
    if not learner or learner.get('learner_started') is False or learner.get('state') == 'preflight_failed':
        return 'launch_error'
    return 'unresolved'


class Queue:
    def __init__(self, plan, package):
        self.plan = plan
        self.package = package
        self.path = STATE / 'progress.json'
        fingerprint = hashlib.sha256()
        for path in sorted([*CONFIG.glob('*.json'), Path(__file__)]):
            fingerprint.update(path.name.encode() + b'\0' + path.read_bytes())
        digest = fingerprint.hexdigest()
        self.state = read(self.path) or {
            'plan_sha256': digest, 'start_at': plan['start_at'], 'attempts': [], 'pause': None,
        }
        if self.state['plan_sha256'] != digest:
            raise RuntimeError('Study plan or scheduler changed after progress was recorded')
        self.children = {}  # evaluation run_id -> (process, row, log handle)
        if any(row['outcome'] == 'running' and row['phase'] == 'learn' for row in self.state['attempts']):
            raise RuntimeError('Previous launch did not record closure, reconcile it before resuming')

    def save(self):
        write(self.path, self.state)

    def wait_if_paused(self):
        pause = self.state['pause']
        if pause is None:
            return True
        if pause['until'] is None:
            return False
        wait_until(datetime.fromisoformat(pause['until']))
        self.state['pause'] = None
        self.save()
        return True

    def pause(self, row):
        ended = datetime.fromisoformat(row['ended_at'])
        previous = [r for r in self.attempts('learn', row['slot']) if r is not row]
        repeated = row['outcome'] == 'quota' and previous and previous[-1]['outcome'] == 'quota'
        retry_at = ended + QUOTA_WINDOW if row['outcome'] == 'quota' and not repeated else None
        self.state['pause'] = {
            'after': row['run_id'],
            'reason': row['outcome'],
            'until': retry_at.isoformat() if retry_at else None,
        }
        self.save()
        print(f"Paused: {self.state['pause']}", flush=True)

    def attempts(self, phase, slot):
        return [row for row in self.state['attempts'] if row['phase'] == phase and row['slot'] == slot]

    def launch(self, phase, slot, cell, parent=None):
        wait_until_ready()
        game = cell.split('-', 1)[0]
        number = len(self.attempts(phase, slot)) + 1
        run_id = f'{slot}-a{number:02d}' if parent is None else f"{parent['run_id']}-eval"
        directory = ROOT / '.runs' / game / run_id
        logfile = STATE / f'{run_id}.log'
        if phase == 'learn':
            script = 'run.py'
            args = [CONFIG / f'{cell}.json', '--run-id', run_id]
        else:
            script = 'evaluate.py'
            args = [CONFIG / 'eval.json', '--run', parent['directory'], '--evaluation-id', run_id]
        command = [PYTHON, '-B', self.package / 'tools' / script, 'start',
                   *args, '--python', PYTHON]
        row = {'phase': phase, 'slot': slot, 'run_id': run_id, 'directory': str(directory),
               'started_at': now().isoformat(), 'outcome': 'running'}
        self.state['attempts'].append(row)
        self.save()
        print(f"{row['started_at']} {phase} {run_id}", flush=True)
        with logfile.open('x') as log:
            environment = dict(os.environ, JAXATARI_INSTALLATION_ROOT=str(ROOT))
            result = subprocess.run(command, cwd=ROOT, env=environment, stdout=log, stderr=subprocess.STDOUT)
        outcome = classify(phase, directory, logfile, result.returncode)
        row.update(outcome=outcome, exit_code=result.returncode, ended_at=now().isoformat())
        # Commit a failed learner and its pause together so restart cannot skip a hold.
        if phase == 'learn' and outcome != 'frozen':
            self.pause(row)
        else:
            self.save()
        print(f'{run_id}: {outcome}', flush=True)
        return row

    def evaluate(self, slot, parent):
        """Start one remote evaluation in the background; a reserved one is re-attached."""
        run_id = f"{parent['run_id']}-eval"
        directory = Path(parent['directory']).parent / run_id
        if directory.is_dir():
            args = ['execute', directory, '--remote', RUNNER]
        else:
            args = ['start', CONFIG / 'eval.json', '--run', parent['directory'], '--evaluation-id', run_id,
                    '--remote', RUNNER]
        rows = [r for r in self.attempts('evaluate', slot) if r['outcome'] == 'running']
        row = rows[0] if rows else {'phase': 'evaluate', 'slot': slot, 'run_id': run_id, 'directory': str(directory),
                                    'started_at': now().isoformat(), 'outcome': 'running', 'runner': RUNNER}
        if not rows:
            self.state['attempts'].append(row)
        self.save()
        print(f"{now().isoformat()} evaluate {run_id} on {RUNNER}", flush=True)
        log = (STATE / f'{run_id}.log').open('a')
        environment = dict(os.environ, JAXATARI_INSTALLATION_ROOT=str(ROOT))
        process = subprocess.Popen([EVAL_PYTHON, '-B', EVAL_PACKAGE / 'tools/evaluate.py', *args], cwd=ROOT,
                                   env=environment, stdout=log, stderr=subprocess.STDOUT)
        self.children[run_id] = (process, row, log)

    def collect(self, wait=False):
        """Record finished evaluations; with `wait`, block until all have returned."""
        for run_id, (process, row, log) in list(self.children.items()):
            code = process.wait() if wait else process.poll()
            if code is None:
                continue
            log.close()
            del self.children[run_id]
            row.update(outcome=classify('evaluate', Path(row['directory']), None, code), exit_code=code,
                       ended_at=now().isoformat())
            self.save()
            print(f"{run_id}: {row['outcome']}", flush=True)

    def compress_if_needed(self):
        if shutil.disk_usage(ROOT).free >= 8 * 1024**3:
            return
        for row in self.state['attempts']:
            if row['outcome'] not in ('frozen', 'scored', 'no_policy'):
                continue
            directory = Path(row['directory'])
            report_path = directory / 'terminal-report.json'
            report = read(report_path)
            maintenance = report.get('maintenance', {})
            if maintenance.get('stage') != 'pending':
                continue
            try:
                files = archival.compress_terminal(directory, writers_closed=True)
            except Exception as error:
                maintenance['errors'].append({'stage': 'pending', 'error_type': type(error).__name__,
                                              'message': str(error)[:1000], 'at': now().isoformat()})
                print(f"Compression failed for {row['run_id']}: {error}", flush=True)
            else:
                report['compression'] = {'status': 'completed', 'files': files}
                maintenance['stage'] = 'compressed'
            maintenance['updated_at'] = now().isoformat()
            storage.atomic_json(report_path, report)
            if row['phase'] == 'learn':
                reservation = read(directory / 'reservation.json')
                recipe = ResolvedRecipe(canonical(read(directory / 'recipe.json')))
                run_metadata.publish_terminal_report(recipe, reservation, directory, report, repository=ROOT)
            if shutil.disk_usage(ROOT).free >= 8 * 1024**3:
                break

    def run(self):
        self.save()
        start = datetime.fromisoformat(self.plan['start_at'])
        if start > now():
            print(f'Waiting for first launch at {start.isoformat()}', flush=True)
            wait_until(start)
        for block in self.plan['blocks']:
            for cell in block['cells']:
                slot = f"custom-{block['id']}-{cell}-20261118"
                while True:
                    self.collect()
                    attempts = self.attempts('learn', slot)
                    if attempts and attempts[-1]['outcome'] in ('frozen', 'no_policy'):
                        evaluations = self.attempts('evaluate', slot)
                        if attempts[-1]['outcome'] == 'frozen' and (
                                not evaluations or evaluations[-1]['outcome'] == 'running'):
                            self.evaluate(slot, attempts[-1])
                        break
                    if not self.wait_if_paused():
                        self.collect(wait=True)
                        return
                    self.compress_if_needed()
                    self.launch('learn', slot, cell)
        self.collect(wait=True)
        self.state['complete'] = True
        self.save()


def main():
    global archival, run_metadata, storage, ResolvedRecipe, canonical
    plan = read(CONFIG / 'plan.json')
    packages = ROOT / '.local/jaxatari/packages'
    receipt = read(packages / (plan['package'] + '.json'))
    if receipt.get('commit') != plan['source_commit']:
        raise RuntimeError('Study package is missing or does not match the declared commit')
    package = ROOT / receipt['path']
    sys.path.insert(0, str(package / 'src'))
    from jaxatari_harness import archival, run_metadata, storage
    from jaxatari_harness.recipes import ResolvedRecipe, canonical
    from jaxatari_harness.runtime_package import select

    verified, _ = select(ROOT, plan['package'])
    if verified != package.resolve():
        raise RuntimeError('Study package path differs from the verified tag')

    os.umask(0o077)
    STATE.mkdir(parents=True, exist_ok=True)
    with (STATE / 'scheduler.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        Queue(plan, verified).run()


if __name__ == '__main__':
    main()
