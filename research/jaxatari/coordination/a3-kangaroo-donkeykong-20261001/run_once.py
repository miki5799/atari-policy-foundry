"""One-shot launchd-owned supervisor with process-bound awake protection."""
import argparse
import datetime
import json
import os
from pathlib import Path
import subprocess
import sys

def write(path, value):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, indent=2) + '\n')
    os.replace(temporary, path)

def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def main():
    parser = argparse.ArgumentParser()
    for name in ('config', 'source', 'tokens', 'manifest', 'report'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    root = args.config.parent
    with (root / 'one-shot.claim').open('x') as claim:
        claim.write(str(os.getpid()))
    record = {'wrapper_pid': os.getpid(), 'started_at': now(), 'state': 'starting'}
    with (root / 'supervisor.log').open('w') as output:
        supervisor = subprocess.Popen([
            sys.executable, str(args.source / 'research/jaxatari/scaffolds/common/supervisor.py'),
            '--config', str(args.config)], cwd=args.source, stdin=subprocess.DEVNULL,
            stdout=output, stderr=subprocess.STDOUT)
        awake = subprocess.Popen(['/usr/bin/caffeinate', '-i', '-s', '-w', str(supervisor.pid)],
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL)
        record.update(state='running', supervisor_pid=supervisor.pid, caffeinate_pid=awake.pid)
        write(root / 'lifecycle.json', record)
        exit_code = supervisor.wait()
        try:
            awake.wait(timeout=10)
        except subprocess.TimeoutExpired:
            awake.terminate()
            awake.wait(timeout=10)
    record.update(state='supervisor_exited', supervisor_exit_code=exit_code, finished_at=now())
    write(root / 'lifecycle.json', record)
    with (root / 'token-collection.log').open('w') as log:
        result = subprocess.run([sys.executable, str(args.tokens), '--manifest', str(args.manifest),
                                 '--output', str(args.report)], stdout=log, stderr=subprocess.STDOUT)
    record.update(token_collector_exit_code=result.returncode)
    write(root / 'lifecycle.json', record)
    return exit_code or result.returncode

if __name__ == '__main__':
    sys.exit(main())
