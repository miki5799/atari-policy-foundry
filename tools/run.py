#!/usr/bin/env python3
"""Resolve and start research runs from committed local main, or a fixed package tag."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', help='Explicit fixed runtime tag; otherwise committed local main')
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('offers')
    for name in ('inspect', 'export', 'reserve', 'start'):
        command = commands.add_parser(name)
        command.add_argument('config', type=Path)
        if name == 'export': command.add_argument('output', type=Path)
        if name in ('reserve', 'start'):
            command.add_argument('--run-id')
            command.add_argument('--learner', help='Learner executable; default selected backend on PATH')
            command.add_argument('--python', help='Simulator/evaluator Python; default current interpreter')
            command.add_argument('--auth-file', type=Path, help='OpenCode/search credentials')
            command.add_argument('--learner-auth-home', type=Path)
        if name == 'start':
            command.add_argument('--background', action='store_true', help='Detach execution into a local background process')
            command.add_argument('--start-at', help='Optional ISO-8601 start timestamp (implies delayed execution)')
    command = commands.add_parser('execute')
    command.add_argument('directory', type=Path)
    command.add_argument('--start-at', help='Optional ISO-8601 start timestamp')
    command = commands.add_parser('status', help='Show scheduled, running, or finished state for a run')
    command.add_argument('target', help='Run ID or run directory path')
    command = commands.add_parser('usage', help='Show live or final token usage and API-equivalent cost report')
    command.add_argument('target', help='Run ID or run directory path')
    command = commands.add_parser('package', help='Publish an explicitly selectable alternative once')
    command.add_argument('tag')
    command.add_argument('--commit', default='main')
    args = parser.parse_args()
    if args.command == 'package':
        from jaxatari_harness.installation import install_root
        from jaxatari_harness.runtime_package import publish
        print(json.dumps(publish(install_root(ROOT), args.commit, args.tag), indent=2))
        return
    from jaxatari_harness.launcher import (
        dispatch, execute_with_schedule, launch_background, parse_start_at,
        resolve_run_directory, run_status,
    )
    if dispatch(ROOT, 'run.py', sys.argv[1:], tag=args.package,
                reserved=args.directory if args.command == 'execute' else None,
                python=getattr(args, 'python', None)):
        return
    if args.command == 'execute':
        execute_with_schedule(args.directory, start_at=args.start_at)
        return
    if args.command == 'status':
        print(json.dumps(run_status(resolve_run_directory(args.target)), indent=2))
        return
    if args.command == 'usage':
        from jaxatari_harness.usage import build_usage_report
        print(json.dumps(build_usage_report(resolve_run_directory(args.target)), indent=2))
        return
    from jaxatari_harness.configuration import compile_run
    from jaxatari_harness.tool_offers import OFFERS
    if args.command == 'offers':
        print(json.dumps(OFFERS, indent=2)); return
    recipe = compile_run(json.loads(args.config.read_text()))
    if args.command == 'inspect':
        print(json.dumps(recipe.as_dict(), indent=2)); return
    if args.command == 'export':
        from jaxatari_harness.capsules import export
        print(json.dumps(export(recipe, args.output), indent=2)); return
    profile = recipe.contract
    backend = profile['backend']
    learner = args.learner or shutil.which(backend)
    if not learner:
        raise ValueError('Learner executable unavailable: ' + backend)
    run_id = args.run_id or datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-') + uuid4().hex[:8]
    if args.command == 'start' and args.start_at:
        parse_start_at(args.start_at)
    from jaxatari_harness.preparation import reserve
    directory = reserve(recipe, run_id, executable=learner, python=args.python or sys.executable,
                        auth_file=args.auth_file, learner_auth_home=args.learner_auth_home)
    if args.command == 'start' and args.background:
        launched = launch_background(directory, start_at=args.start_at)
        print(json.dumps(launched, indent=2), flush=True)
        return
    print(directory, flush=True)
    if args.command == 'start':
        execute_with_schedule(directory, start_at=args.start_at)


if __name__ == '__main__':
    main()
