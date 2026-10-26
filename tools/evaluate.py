#!/usr/bin/env python3
"""Inspect or execute an independent evaluation, without altering the learning run."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from jaxatari_harness.configuration import validate_evaluation


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ('inspect', 'reserve', 'start'):
        command = commands.add_parser(name)
        command.add_argument('config', type=Path)
        if name != 'inspect':
            command.add_argument('--run', type=Path, required=True)
            command.add_argument('--evaluation-id', required=True)
            command.add_argument('--python', required=True)
    command = commands.add_parser('execute')
    command.add_argument('directory', type=Path)
    args = parser.parse_args()
    if args.command == 'execute':
        from jaxatari_harness.assessments import execute
        print(json.dumps(execute(args.directory), indent=2))
        return
    config = validate_evaluation(json.loads(args.config.read_text()))
    if args.command == 'inspect':
        print(json.dumps(config, indent=2))
        return
    from jaxatari_harness.assessments import reserve, execute
    directory = reserve(config, args.run, args.evaluation_id, python=args.python)
    print(directory, flush=True)
    if args.command == 'start':
        print(json.dumps(execute(directory), indent=2))


if __name__ == '__main__':
    main()
