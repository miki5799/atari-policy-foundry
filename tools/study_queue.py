#!/usr/bin/env python3
"""Run a study's learners from its plan, two at a time, and evaluate each frozen policy.

    tools/study_queue.py research/jaxatari/studies/<study>            # run in the foreground
    tools/study_queue.py research/jaxatari/studies/<study> --launchd  # install and start a launchd job

The study folder holds `plan.json`, the cell configs and a README; the queue re-reads the plan on
every loop, so cells and their order can be edited while it runs. Progress and logs go to
`.runs/_studies/<study>/`. A plan looks like:

    {"parallel": 2,
     "evaluation": {"config": "eval.json", "commit": "<40-char-sha>", "runner": "colab"},
     "cells": [{"name": "radix-seaquest-free", "game": "seaquest", "config": "radix-seaquest-free.json",
                "run_id": "radix-seaquest-free-20261120-a01", "backend": "radix",
                "commit": "<40-char-sha>", "python": ".venv/bin/python"}]}

`parallel` and `evaluation` are optional (`"evaluation": null` skips evaluation); a cell's own
`evaluation` object overrides the plan's fields for that cell. With `"open": true` the queue waits
for new cells instead of ending when the plan is done.
`commit` and `python` are per-cell and per-evaluation fields (not top-level plan fields):
a cell's `commit` defaults to committed local `main` when it starts, an evaluation's to the commit
its learner ran on, and `python` to the environment of that commit's `uv.lock`
(`.local/jaxatari/environments/`, created on first use). Leave `commit` out of pending cells and a
pin moved on main reaches each of them when it starts; running learners keep their own commit and
environment. Pin `commit` only where a cell must not follow main.

Usage gates (all optional): a cell starts only while at least `min_remaining` percent of the
5-hour usage window is left after reserving the plan's `reserve_per_learner` (default 15) for each
learner already running; an `alone` cell starts only when no learner runs. The queue takes the
first cell in plan order that passes, so main cells go first and cheaper probe cells (`alone`, a
lower `min_remaining`) fill the end of a window. With any gate in the plan the window is read
from the Codex app-server (no model call), and nothing starts while it cannot be read, while the
weekly window is above the plan's `max_weekly_used`, or after the plan's `launch_until` (ISO time).
A learner that ends without a policy after the machine slept for over a minute during it is
retried like a usage-limit stop; a run that fails before its learner launches gets a fresh
attempt, up to `START_TRIES`. A restarted queue follows learners an earlier queue left running.
Legacy `"package"` keys are rejected; replace
each with `"commit"` set to the commit SHA recorded in `.local/jaxatari/packages/<tag>.json`.
At most `parallel` learners run at once, also counting other queues through the shared run slots
(`.local/jaxatari/operations.json`), started at least `STAGGER` apart once the machine is awake
and online. A learner that stops on the plan's usage limit pauses launches (macOS notification)
until a minute after the reset time Codex names, or else until an ephemeral Codex prompt succeeds
(in a gated plan: until half of the 5-hour window is left),
and its cell is retried (resuming the interrupted run in place for radix when a transcript
exists, or else starting the next attempt number). Any other learner end is recorded and the
queue moves on; each frozen policy is reserved for evaluation and added to the shared evaluation
queue (`tools/evaluate.py queue --remote colab --open`, which must be running; held games such as
Venture are refused, see `HELD_GAMES`), and each completed run is compressed and uploaded in the background (`maintain_runs.py`).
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
import threading
import time

ROOT = Path(os.environ.get('JAXATARI_INSTALLATION_ROOT', Path(__file__).resolve().parents[1])).resolve()
CODEX = ROOT / '.local/codex/packages/standalone/releases/0.160.0-aarch64-apple-darwin/bin/codex'
CODEX_HOME = Path(os.environ.get('CODEX_HOME', Path.home() / '.codex'))
EVALUATION = {'config': 'eval.json', 'runner': 'colab'}
STAGGER = 120  # seconds between learner launches
PROBE_EVERY = 1800  # seconds between usage probes when no reset time is known
QUOTA_STOPS = {'account_usage_limit', 'account_usage_unavailable'}
RETRIED = {'quota', 'slept', 'interrupted', 'not_started'}  # learner outcomes whose cell is tried again
# `interrupted` is set by hand for a learner stopped by an operator mistake or a provider outage; like
# `slept` it is resumed (a run maintenance already compressed is restored first).
START_TRIES = 3  # a cell whose learner never started (e.g. a busy machine) gets this many attempts
RESERVE = 15  # percent of the 5-hour window kept back per running learner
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
    """`quota` for a usage-limit stop, `timed_out` for a wall-deadline freeze, else `frozen` or
    the learner's stop reason; `not_started` when the run failed before its learner launched."""
    private = directory / 'private'
    if directory.is_dir() and not (private / 'learner-launch.json').is_file():
        return 'not_started'
    stop = read(private / 'learner-status.json').get('stop_reason')
    if stop in QUOTA_STOPS or any('usage limit' in text for text in texts(directory)):
        return 'quota'
    if (private / 'frozen/freeze.json').is_file() and read(private / 'result.json').get('policy_sha256'):
        return 'timed_out' if stop == 'wall_deadline' else 'frozen'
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


def usage_status():
    """`(percent left of the 5-hour window, percent used of the weekly window, planType)` from the
    Codex app-server's `account/rateLimits/read` (no model call), or None when it cannot be read."""
    requests = [{'jsonrpc': '2.0', 'id': 1, 'method': 'initialize',
                 'params': {'clientInfo': {'name': 'apf-queue', 'version': '0'}}},
                {'jsonrpc': '2.0', 'method': 'initialized'},
                {'jsonrpc': '2.0', 'id': 2, 'method': 'account/rateLimits/read', 'params': {}}]
    try:
        # Without plugins: each start would clone the configured plugin marketplaces and leave the
        # copy in ~/.codex/.tmp/marketplaces/.staging (about 300 MB per read).
        process = subprocess.Popen([CODEX, 'app-server', '--disable', 'plugins'], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.DEVNULL, text=True,
                                   env=dict(os.environ, CODEX_HOME=str(CODEX_HOME)))
    except OSError:
        return None
    timer = threading.Timer(60, process.kill)  # a hung server ends the read as unreadable
    timer.start()
    try:
        process.stdin.write(''.join(json.dumps(r) + '\n' for r in requests))
        process.stdin.flush()
        for line in process.stdout:
            message = json.loads(line)
            if message.get('id') == 2:
                limits = message.get('result', {}).get('rateLimits', {})
                primary = limits.get('primary')
                secondary = limits.get('secondary')
                plan_type = limits.get('planType')
                left = 100 - primary['usedPercent'] if isinstance(primary, dict) else 100
                weekly = secondary['usedPercent'] if isinstance(secondary, dict) else 0
                return left, weekly, plan_type
    except (OSError, ValueError, KeyError, TypeError):
        return None
    finally:
        timer.cancel()
        process.kill()
        process.wait()
    return None


def usage_windows():
    """`(percent left of the 5-hour window, percent used of the weekly window)`, or None."""
    status = usage_status()
    return None if status is None else (status[0], status[1])


def notify(message):
    print(f'{now()} {message}', flush=True)
    subprocess.run(['osascript', '-e', f'display notification "{message}" with title "Atari Foundry queue"'],
                   check=False)


class Running:
    """A learner started by an earlier queue process, seen through its run's execution lease."""

    def __init__(self, directory):
        self.lock = Path(directory) / '.execution.lock'

    def poll(self):
        if not self.lock.is_file():
            return 0
        with self.lock.open('a+') as handle:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return None
            fcntl.flock(handle, fcntl.LOCK_UN)
            return 0

    @staticmethod
    def close():
        pass


class Queue:
    def __init__(self, study):
        self.study, self.state_dir = study, ROOT / '.runs/_studies' / study.name
        self.path = self.state_dir / 'progress.json'
        validate_plan(read(self.study / 'plan.json'))
        self.state = read(self.path) or {'attempts': []}
        self.children = {}  # run_id -> (process, row, log, cell, wall and monotonic start)
        cells = {c['name']: c for c in self.plan.get('cells', [])}
        for row in self.state['attempts']:  # reconcile from the records, including unfinished rows
            directory = Path(row['directory'])
            if row['phase'] == 'learn' and row['outcome'] == 'running' and Running(directory).poll() is None:
                # A learner left running by an earlier queue process is followed to its end.
                self.children[row['run_id']] = (Running(directory), row, Running, cells.get(row['cell']),
                                                time.time(), time.monotonic())
            elif row['phase'] == 'learn':
                outcome = learner_outcome(directory)
                # The records cannot tell a slept or interrupted learner from one without a policy;
                # an operator marks a provider stop `interrupted` to have it resumed.
                if outcome in ('frozen', 'timed_out') or row['outcome'] not in ('slept', 'interrupted'):
                    row['outcome'] = outcome
            elif row['outcome'] == 'running':
                row['outcome'] = evaluation_outcome(directory)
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
        """Cells whose learners so far all stopped on the usage limit, slept or never started (or that have none)."""
        return [c for c in self.plan.get('cells', []) if all(r['outcome'] in RETRIED for r in self.tries(c))
                and sum(r['outcome'] == 'not_started' for r in self.tries(c)) < START_TRIES]

    def gated(self):
        plan = self.plan
        return any(k in plan for k in ('launch_until', 'max_weekly_used')) or any(
            'min_remaining' in c or 'alone' in c for c in plan.get('cells', []))

    def launching(self):
        until = self.plan.get('launch_until')
        return until is None or time.time() < datetime.fromisoformat(until).timestamp()

    def next_cell(self, pending):
        """The first pending cell its usage gates allow now, or None."""
        if not self.gated():
            return pending[0]
        plan = self.plan
        if not self.launching() or (status := usage_status()) is None:
            return None
        left, weekly, plan_type = status
        if plan_type is not None and plan_type != 'plus':
            # Usage gates (5-hour window / weekly cap) apply to Plus subscriptions only.
            print(f"{now()} usage: plan={plan_type} (gates apply to plus only): {pending[0]['name']}", flush=True)
            return pending[0]
        if weekly > plan.get('max_weekly_used', 100):
            return None
        learners = self.learners()
        spare = left - plan.get('reserve_per_learner', RESERVE) * learners
        for cell in pending:
            if spare >= cell.get('min_remaining', 0) and not (cell.get('alone') and learners):
                print(f"{now()} usage: {left}% of 5 h left, {weekly}% of week used: {cell['name']}", flush=True)
                return cell
        return None

    def start(self, phase, cell, run_id, command, directory):
        row = {'phase': phase, 'cell': cell['name'], 'run_id': run_id, 'directory': str(directory),
               'started_at': now(), 'outcome': 'running'}
        self.state['attempts'].append(row)
        self.save()
        print(f"{row['started_at']} {phase} {run_id}", flush=True)
        log = (self.state_dir / f'{run_id}.log').open('a')
        process = subprocess.Popen([str(c) for c in command], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                                   env=dict(os.environ, JAXATARI_INSTALLATION_ROOT=str(ROOT), JAXATARI_AFTER_RUN='off'),
                                   start_new_session=True)  # stopping the launchd job must not stop its learners
        self.children[run_id] = (process, row, log, cell, time.time(), time.monotonic())

    def _resumable(self, cell, tries):
        """Return the last interrupted radix attempt if it has an uncompressed transcript to resume."""
        if cell['backend'] != 'radix' or not tries or tries[-1]['outcome'] not in RETRIED:
            return None
        directory = Path(tries[-1]['directory'])
        if ((directory / 'private/learner-launch.json').is_file()
                and any((directory / f'private/radix-transcript.jsonl{gz}').is_file() for gz in ('', '.gz'))
                and not (directory / 'private/frozen/freeze.json').is_file()):
            return tries[-1]
        return None

    def learn(self, cell):
        tries = self.tries(cell)
        commit = ['--commit', cell['commit']] if cell.get('commit') else []
        previous = self._resumable(cell, tries)
        if previous is not None:
            run_id, directory = previous['run_id'], Path(previous['directory'])
            command = [sys.executable, '-B', ROOT / 'tools/run.py', *commit, 'resume', directory]
            self.start('learn', cell, run_id, command, directory)
            self.last_launch = time.monotonic()
            return
        run_id = cell['run_id'].rsplit('-a', 1)[0] + f"-a{len(tries) + 1:02d}"
        args = [self.study / cell['config'], '--run-id', run_id]
        if cell['backend'] == 'codex':
            args += ['--learner', CODEX, '--learner-auth-home', CODEX_HOME]
        if cell.get('python'):
            args += ['--python', ROOT / cell['python']]
        command = [sys.executable, '-B', ROOT / 'tools/run.py', *commit, 'start', *args]
        self.start('learn', cell, run_id, command, ROOT / '.runs' / cell['game'] / run_id)
        self.last_launch = time.monotonic()

    def evaluate(self, cell, parent):
        plan = self.plan
        settings = plan.get('evaluation', EVALUATION)
        if settings is None:
            return
        settings = {**EVALUATION, **settings, **cell.get('evaluation', {})}
        # Without a pinned commit, a policy is evaluated from the commit it learned on.
        source = settings.get('commit') or read(Path(parent['directory']) / 'reservation.json').get('source_commit')
        commit = ['--commit', source] if source else []
        run_id = parent['run_id'] + '-eval'
        # A remote evaluation is reserved here and queued; the evaluation queue (`tools/evaluate.py queue`)
        # shares the runner's sessions among all studies. Without a runner it plays locally right away.
        command = [sys.executable, '-B', ROOT / 'tools/evaluate.py', *commit,
                   'reserve' if settings.get('runner') else 'start',
                   self.study / settings['config'], '--run', parent['directory'], '--evaluation-id', run_id]
        if settings.get('python'):
            command += ['--python', ROOT / settings['python']]
        if settings.get('runner'):
            command += ['--enqueue']
        self.start('evaluate', cell, run_id, command, Path(parent['directory']).parent / run_id)

    def maintain(self, directory):
        """Compress and upload a finished learner run in the background (a no-op unless it completed)."""
        with (self.state_dir / f'{directory.name}-maintenance.log').open('a') as log:
            subprocess.Popen([ROOT / '.venv/bin/python', '-B', ROOT / 'tools/maintain_runs.py', directory,
                              '--retries', '3'], cwd=ROOT, stdin=subprocess.DEVNULL, stdout=log,
                             stderr=subprocess.STDOUT, start_new_session=True,
                             env=dict(os.environ, JAXATARI_INSTALLATION_ROOT=str(ROOT)))

    def collect(self):
        for run_id, (process, row, log, cell, wall, awake) in list(self.children.items()):
            code = process.poll()
            if code is None:
                continue
            log.close()
            del self.children[run_id]
            directory = Path(row['directory'])
            row['outcome'] = learner_outcome(directory) if row['phase'] == 'learn' else evaluation_outcome(directory)
            if row['phase'] == 'evaluate' and code == 0 and row['outcome'] == 'missing_score':
                row['outcome'] = 'queued'
            slept = round((time.time() - wall) - (time.monotonic() - awake))
            if slept > 60:
                row['slept_seconds'] = slept
                if row['phase'] == 'learn' and row['outcome'] not in ('frozen', 'timed_out', 'quota'):
                    row['outcome'] = 'slept'
                notify(f"{run_id} ended after the machine slept {slept} s during it: {row['outcome']}")
            row.update(exit_code=code, ended_at=now())
            self.save()
            print(f"{run_id}: {row['outcome']}", flush=True)
            if row['phase'] == 'learn' and row['outcome'] in ('frozen', 'timed_out'):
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
        return sum(1 for child in self.children.values() if child[1]['phase'] == 'learn')

    def resume_if_usable(self):
        if self.pause_until is None or time.time() < self.pause_until or self.learners():
            return
        # Radix stops name no reset time: a gated plan waits for a fresh window (half of it or more left)
        # and reads it every 5 minutes; other plans ask the model every PROBE_EVERY.
        if self.gated():
            status = usage_status()
            usable = status is not None and ((status[2] is not None and status[2] != 'plus') or status[0] >= 50)
        else:
            usable = usage_available()
        if usable:
            self.pause_until = None
            notify('Usage available again; learning resumes')
        else:
            self.pause_until = time.time() + (300 if self.gated() else PROBE_EVERY)

    def run(self):
        self.state['complete'] = False
        self.save()
        while (self.pending() and self.launching()) or self.children or self.plan.get('open'):
            self.collect()
            self.resume_if_usable()
            pending = self.pending()  # a cell with a running learner is not pending
            stagger = self.plan.get('stagger', STAGGER)
            if (pending and self.pause_until is None and self.learners() < self.plan.get('parallel', 2)
                    and free_run_slots() > 0 and time.monotonic() - self.last_launch >= stagger):
                wait_until_ready(min(60, stagger))
                cell = self.next_cell(pending)
                if cell is None:
                    self.last_launch = time.monotonic()  # gates closed: look again after stagger
                elif free_run_slots() > 0:
                    self.learn(cell)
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
		<string>/usr/bin/caffeinate</string><string>-i</string><string>-s</string>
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
	<key>KeepAlive</key><dict><key>SuccessfulExit</key><false/></dict>
	<key>ThrottleInterval</key><integer>300</integer>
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
