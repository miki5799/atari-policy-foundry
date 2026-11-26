#!/usr/bin/env python3
"""Run a study's learners from its plan, two at a time, and evaluate each frozen policy.

    tools/study_queue.py research/jaxatari/studies/<study>            # run in the foreground
    tools/study_queue.py research/jaxatari/studies/<study> --launchd  # install and start a launchd job

The study folder holds `plan.json`, the cell configs and a README; the queue re-reads the plan on
every loop, so cells and their order can be edited while it runs. Progress and logs go to
`.runs/_studies/<study>/`. A plan looks like:

    {"parallel": 2,
     "evaluation": {"config": "eval.json", "commit": "<40-char-sha>", "runner": "ubuntu-24.04"},
     "cells": [{"name": "radix-seaquest-free", "game": "seaquest", "config": "radix-seaquest-free.json",
                "run_id": "radix-seaquest-free-20261120-a01", "backend": "radix",
                "commit": "<40-char-sha>", "python": ".venv/bin/python"}]}

`parallel` and `evaluation` are optional (`"evaluation": null` skips evaluation).
`commit` and `python` are per-cell and per-evaluation fields (not top-level plan fields):
`python` defaults to `.venv/bin/python` and `commit` defaults to committed local `main`.
Pin an explicit commit SHA on every cell and evaluation in controlled studies so advancing
`main` mid-study cannot change the runtime. Legacy `"package"` keys are rejected; replace
each with `"commit"` set to the commit SHA recorded in `.local/jaxatari/packages/<tag>.json`.
At most `parallel` learners run at once, also counting other queues through the shared run slots
(`.local/jaxatari/operations.json`), started at least `STAGGER` apart once the machine is awake
and online. A learner that stops on the plan's usage limit pauses launches (macOS notification)
until a minute after the reset time Codex names, or else until an ephemeral Codex prompt succeeds,
and its cell is retried with the next attempt number. Any other learner end is recorded and the
queue moves on; each frozen policy is evaluated in the background, on a GitHub runner by default,
and each completed run is compressed and uploaded in the background (`maintain_runs.py`).
"""
import argparse
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
import time

ROOT = Path(os.environ.get('JAXATARI_INSTALLATION_ROOT', Path(__file__).resolve().parents[1])).resolve()
CODEX = ROOT / '.local/codex/packages/standalone/releases/0.160.0-aarch64-apple-darwin/bin/codex'
CODEX_HOME = Path.home() / '.codex'
EVALUATION = {'config': 'eval.json', 'python': '.venv/bin/python', 'runner': 'ubuntu-24.04'}
STAGGER = 120  # seconds between learner launches
PROBE_EVERY = 1800  # seconds between usage probes when no reset time is known
QUOTA_STOPS = {'account_usage_limit', 'account_usage_unavailable'}
RESET = re.compile(r'try again at (\d{1,2}:\d{2} [AP]M)\.')  # Codex names a later day with its date


def read(path):
    return json.loads(path.read_text()) if path.is_file() else {}


def now():
    return datetime.now(timezone.utc).isoformat()


def validate_plan(plan):
    """Reject legacy `package` keys and ambiguous top-level runtime fields."""
    if not isinstance(plan, dict):
        raise ValueError('study plan must be a JSON object')
    if 'package' in plan:
        tag = plan['package']
        raise ValueError(
            f'Legacy top-level "package" ({tag!r}) is no longer supported; set "commit" on each cell '
            f'and on "evaluation" to the commit SHA from .local/jaxatari/packages/{tag}.json')
    for key in ('commit', 'python'):
        if key in plan:
            raise ValueError(f'Top-level "{key}" is not supported; set "{key}" on each cell and/or "evaluation"')
    evaluation = plan.get('evaluation')
    if isinstance(evaluation, dict) and 'package' in evaluation:
        tag = evaluation['package']
        raise ValueError(
            f'Legacy evaluation "package" ({tag!r}) is no longer supported; replace it with "commit" '
            f'set to the commit SHA from .local/jaxatari/packages/{tag}.json')
    for cell in plan.get('cells', []):
        if isinstance(cell, dict) and 'package' in cell:
            tag = cell['package']
            name = cell.get('name', '<unnamed>')
            raise ValueError(
                f'Legacy cell "package" ({tag!r}) on {name} is no longer supported; replace it with '
                f'"commit" set to the commit SHA from .local/jaxatari/packages/{tag}.json')
    return plan


def online():
    try:
        socket.create_connection(('api.openai.com', 443), timeout=10).close()
        return True
    except OSError:
        return False


def wait_until_ready(settle=60):
    """Online at both ends of `settle` seconds with no sleep in between, so a short maintenance
    wake on battery does not start a run (`time.monotonic` stops while macOS sleeps)."""
    while True:
        wall, awake = time.time(), time.monotonic()
        if online():
            time.sleep(settle)
            if (time.time() - wall) - (time.monotonic() - awake) < 5 and online():
                return
        time.sleep(settle)


def free_run_slots():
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


def texts(directory):
    return [p.read_text(errors='replace') for p in (directory / 'private/learner-events.jsonl',
                                                     directory / 'private/learner-stderr.log') if p.is_file()]


def learner_outcome(directory):
    """`quota` for a usage-limit stop, else `frozen` or the learner's stop reason."""
    private = directory / 'private'
    stop = read(private / 'learner-status.json').get('stop_reason')
    if stop in QUOTA_STOPS or any('usage limit' in text for text in texts(directory)):
        return 'quota'
    if (private / 'frozen/freeze.json').is_file() and read(private / 'result.json').get('policy_sha256'):
        return 'frozen'
    return stop or 'no_policy'


def evaluation_outcome(directory):
    return 'scored' if read(directory / 'private/result.json').get('scoring', {}).get('primary_mean') is not None \
        else 'missing_score'


def quota_reset(directory):
    """The same-day reset time Codex names (the 5 h window), or None (weekly or unknown)."""
    for text in texts(directory):
        if match := RESET.search(text):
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
    def __init__(self, study):
        self.study, self.state_dir = study, ROOT / '.runs/_studies' / study.name
        self.path = self.state_dir / 'progress.json'
        validate_plan(read(self.study / 'plan.json'))
        self.state = read(self.path) or {'attempts': []}
        for row in self.state['attempts']:  # reconcile from the records, including unfinished rows
            directory = Path(row['directory'])
            if row['phase'] == 'learn':
                row['outcome'] = learner_outcome(directory)
            elif row['outcome'] == 'running':
                row['outcome'] = evaluation_outcome(directory)
        self.children = {}  # run_id -> (process, row, log, cell)
        self.last_launch = -STAGGER
        self.pause_until = None
        learned = [r for r in self.state['attempts'] if r['phase'] == 'learn']
        if learned and learned[-1]['outcome'] == 'quota':
            self.pause(learned[-1]['run_id'], Path(learned[-1]['directory']))

    @property
    def plan(self):
        return validate_plan(read(self.study / 'plan.json'))

    def save(self):
        scratch = self.path.with_suffix('.tmp')
        scratch.write_text(json.dumps(self.state, indent=2) + '\n')
        scratch.replace(self.path)

    def tries(self, cell):
        return [r for r in self.state['attempts'] if r['phase'] == 'learn' and r['cell'] == cell['name']]

    def pending(self):
        """Cells whose learners so far all stopped on the usage limit (or that have none)."""
        return [c for c in self.plan.get('cells', []) if all(r['outcome'] == 'quota' for r in self.tries(c))]

    def start(self, phase, cell, run_id, command, directory):
        row = {'phase': phase, 'cell': cell['name'], 'run_id': run_id, 'directory': str(directory),
               'started_at': now(), 'outcome': 'running'}
        self.state['attempts'].append(row)
        self.save()
        print(f"{row['started_at']} {phase} {run_id}", flush=True)
        log = (self.state_dir / f'{run_id}.log').open('a')
        process = subprocess.Popen([str(c) for c in command], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                                   env=dict(os.environ, JAXATARI_INSTALLATION_ROOT=str(ROOT), JAXATARI_AFTER_RUN='off'))
        self.children[run_id] = (process, row, log, cell)

    def learn(self, cell):
        python = ROOT / cell.get('python', '.venv/bin/python')
        run_id = cell['run_id'].rsplit('-a', 1)[0] + f"-a{len(self.tries(cell)) + 1:02d}"
        commit = ['--commit', cell['commit']] if cell.get('commit') else []
        args = [self.study / cell['config'], '--run-id', run_id]
        if cell['backend'] == 'codex':
            args += ['--learner', CODEX, '--learner-auth-home', CODEX_HOME]
        command = [python, '-B', ROOT / 'tools/run.py', *commit, 'start', *args, '--python', python]
        self.start('learn', cell, run_id, command, ROOT / '.runs' / cell['game'] / run_id)
        self.last_launch = time.monotonic()

    def evaluate(self, cell, parent):
        plan = self.plan
        settings = plan.get('evaluation', EVALUATION)
        if settings is None:
            return
        settings = {**EVALUATION, **settings}
        python = ROOT / settings['python']
        commit = ['--commit', settings['commit']] if settings.get('commit') else []
        run_id = parent['run_id'] + '-eval'
        command = [python, '-B', ROOT / 'tools/evaluate.py', *commit, 'start',
                   self.study / settings['config'], '--run', parent['directory'],
                   '--evaluation-id', run_id, '--python', python]
        if settings.get('runner'):
            command += ['--remote', settings['runner']]
        self.start('evaluate', cell, run_id, command, Path(parent['directory']).parent / run_id)

    def maintain(self, directory):
        """Compress and upload a finished learner run in the background (a no-op unless it completed)."""
        with (self.state_dir / f'{directory.name}-maintenance.log').open('a') as log:
            subprocess.Popen([ROOT / '.venv/bin/python', '-B', ROOT / 'tools/maintain_runs.py', directory,
                              '--retries', '3'], cwd=ROOT, stdin=subprocess.DEVNULL, stdout=log,
                             stderr=subprocess.STDOUT, start_new_session=True,
                             env=dict(os.environ, JAXATARI_INSTALLATION_ROOT=str(ROOT)))

    def collect(self):
        for run_id, (process, row, log, cell) in list(self.children.items()):
            code = process.poll()
            if code is None:
                continue
            log.close()
            del self.children[run_id]
            directory = Path(row['directory'])
            row['outcome'] = learner_outcome(directory) if row['phase'] == 'learn' else evaluation_outcome(directory)
            row.update(exit_code=code, ended_at=now())
            self.save()
            print(f"{run_id}: {row['outcome']}", flush=True)
            if row['phase'] == 'learn' and row['outcome'] == 'frozen':
                self.evaluate(cell, row)
            if row['phase'] == 'learn':
                self.maintain(directory)
            if row['phase'] == 'learn' and row['outcome'] == 'quota' and self.pause_until is None:
                self.pause(run_id, directory)

    def pause(self, run_id, directory):
        reset = quota_reset(directory)
        self.pause_until = reset.timestamp() + 60 if reset else time.time()  # else probe now, then periodically
        notify(f"Usage limit hit ({run_id}); learning paused until "
               + (reset.strftime('%H:%M') + ' + 1 min' if reset else 'a usage probe succeeds'))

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
            self.collect()
            self.resume_if_usable()
            pending = self.pending()  # a cell with a running learner is not pending
            if (pending and self.pause_until is None and self.learners() < self.plan.get('parallel', 2)
                    and free_run_slots() > 0 and time.monotonic() - self.last_launch >= STAGGER):
                wait_until_ready()
                if free_run_slots() > 0:
                    self.learn(pending[0])
            time.sleep(15)
        self.state['complete'] = True
        self.save()
        print(f'{now()} queue complete', flush=True)


def install(study):
    """Write the study's launchd job next to its progress and start it."""
    state = ROOT / '.runs/_studies' / study.name
    label = f'local.atari-foundry.{study.name}'
    plist = state / 'job.plist'
    plist.write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
	<key>Label</key><string>{label}</string>
	<key>ProgramArguments</key>
	<array>
		<string>/usr/bin/caffeinate</string><string>-i</string>
		<string>{sys.executable}</string><string>-u</string><string>-B</string>
		<string>{Path(__file__).resolve()}</string><string>{study}</string>
	</array>
	<key>EnvironmentVariables</key>
	<dict>
		<key>HOME</key><string>{Path.home()}</string>
		<key>PATH</key><string>/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin</string>
		<key>JAXATARI_INSTALLATION_ROOT</key><string>{ROOT}</string>
	</dict>
	<key>WorkingDirectory</key><string>{ROOT}</string>
	<key>RunAtLoad</key><true/>
	<key>StandardOutPath</key><string>{state}/launch.log</string>
	<key>StandardErrorPath</key><string>{state}/launch.error.log</string>
</dict>
</plist>
""")
    domain = f'gui/{os.getuid()}'
    subprocess.run(['launchctl', 'bootout', f'{domain}/{label}'], check=False, capture_output=True)
    subprocess.run(['launchctl', 'bootstrap', domain, plist], check=True)
    print(f'started {label}; progress and logs in {state}')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('study', type=Path, help='study folder with plan.json')
    parser.add_argument('--launchd', action='store_true', help='install and start a launchd job instead')
    args = parser.parse_args()
    study = args.study.resolve()
    state = ROOT / '.runs/_studies' / study.name
    state.mkdir(parents=True, exist_ok=True)
    if args.launchd:
        install(study)
        return
    os.umask(0o077)
    with (state / 'scheduler.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        Queue(study).run()


if __name__ == '__main__':
    main()
