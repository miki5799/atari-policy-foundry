"""Read-only run inspection, with coordinator-only evidence output; no simulator calls."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent

def read(path):
    return json.loads(path.read_text()) if path.exists() else {}

def main():
    report = {'at': dt.datetime.now(dt.timezone.utc).isoformat(), 'runs': []}
    pids = []
    expected = read(HERE / 'runtime-before.json')
    changed = [p for p, digest in expected['files'].items() if not Path(p).is_file() or hashlib.sha256(Path(p).read_bytes()).hexdigest() != digest]
    for run in read(HERE / 'launches.json'):
        root = Path(run['root'])
        private = root / 'private'
        status = read(private / 'status.json')
        lifecycle = read(root / 'lifecycle.json')
        launch = read(private / 'learner-launch.json')
        proof = read(private / 'learner-python-preflight.json').get('proof', {})
        events = []
        path = private / 'learner-events.jsonl'
        if path.exists():
            for line in path.read_text().splitlines():
                try:
                    events.append(json.loads(line))
                except ValueError:
                    pass
        commands = [e['item'] for e in events if e.get('type') == 'item.completed' and e.get('item', {}).get('type') == 'command_execution']
        native = [c for c in commands if any(token in c.get('command', '') for token in ['lab.py', 'from environment import'])]
        run_pids = {k: v for k, v in lifecycle.items() if k.endswith('_pid')}
        run_pids.update({k: status[k] for k in ['learner_pid'] if k in status})
        pids += list(run_pids.values())
        alive = {}
        for name, pid in run_pids.items():
            try:
                os.kill(pid, 0)
                alive[name] = True
            except ProcessLookupError:
                alive[name] = False
        before = read(private / 'runtime-before.json')
        report['runs'].append({'run_id': run['run_id'], 'game': run['game'], 'state': status.get('state', 'not-yet-started'), 'model': launch.get('model'), 'reasoning_effort': launch.get('reasoning_effort'), 'started_at': status.get('started_at'), 'learning_deadline': status.get('learning_deadline'), 'thread_id': next((e.get('thread_id') for e in events if e.get('type') == 'thread.started'), None), 'runtime_files_checked': len(expected['files']), 'changed_runtime_files': changed, 'supervisor_runtime_matches_prepared': before == expected, 'python_proof_results': proof.get('results'), 'completed_commands': len(commands), 'completed_native_cli_commands': len(native), 'native_command_exit_codes': [c.get('exit_code') for c in native], 'charged_native_frames': status.get('budget', {}).get('charged_native_frames'), 'pids': run_pids, 'processes_alive': alive, 'cli_errors': [e.get('error') or e.get('message') for e in events if e.get('type') in ['error', 'turn.failed']]})
    if pids:
        report['process_snapshot'] = subprocess.check_output(['ps', '-o', 'pid,ppid,etime,stat', '-p', ','.join(map(str, pids))], text=True)
    (HERE / 'startup-audit.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))

if __name__ == '__main__':
    main()
