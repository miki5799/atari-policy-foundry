#!/usr/bin/env python3
"""Inspect or execute an independent evaluation, without altering the learning run."""
from datetime import datetime, timezone
from uuid import uuid4
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from jaxatari_harness.configuration import validate_evaluation


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', help='Explicit fixed runtime tag')
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ('inspect', 'reserve', 'start'):
        command = commands.add_parser(name)
        command.add_argument('config', type=Path)
        if name != 'inspect':
            command.add_argument('--run', type=Path, required=True)
            command.add_argument('--evaluation-id')
            command.add_argument('--python')
    command = commands.add_parser('execute')
    command.add_argument('directory', type=Path)
    for name in ('start', 'execute'):
        commands.choices[name].add_argument(
            '--remote', metavar='RUNNER', help='GitHub-hosted runner label that plays the episodes, e.g. macos-15')
    args = parser.parse_args()
    from jaxatari_harness.launcher import dispatch
    if dispatch(Path(__file__).resolve().parents[1], 'evaluate.py', sys.argv[1:], tag=args.package,
                reserved=args.directory if args.command == 'execute' else None,
                python=getattr(args, 'python', None)):
        return
    if args.command == 'execute':
        from jaxatari_harness.assessments import execute
        print(json.dumps(execute(args.directory, remote=args.remote), indent=2))
        return
    config = validate_evaluation(json.loads(args.config.read_text()))
    if args.command == 'inspect':
        print(json.dumps(config, indent=2))
        return
    from jaxatari_harness.assessments import reserve, execute
    evaluation_id = args.evaluation_id or 'evaluation-' + datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-') + uuid4().hex[:8]
    directory = reserve(config, args.run, evaluation_id, python=args.python or sys.executable)
    print(directory, flush=True)
    if args.command == 'start':
        print(json.dumps(execute(directory, remote=args.remote), indent=2))


if __name__ == '__main__':
    main()
