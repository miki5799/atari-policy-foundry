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
            command.add_argument('--learner', help='Learner executable; default: the pinned Codex in .local/codex, other backends on PATH')
            command.add_argument('--python', help='Simulator/evaluator Python; default current interpreter')
            command.add_argument('--auth-file', type=Path, help='OpenCode/search credentials')
            command.add_argument('--learner-auth-home', type=Path)
    command = commands.add_parser('execute')
    command.add_argument('directory', type=Path)
    command = commands.add_parser('package', help='Publish an explicitly selectable alternative once')
    command.add_argument('tag')
    command.add_argument('--commit', default='main')
    args = parser.parse_args()
    if args.command == 'package':
        from jaxatari_harness.installation import install_root
        from jaxatari_harness.runtime_package import publish
        print(json.dumps(publish(install_root(ROOT), args.commit, args.tag), indent=2))
        return
    from jaxatari_harness.launcher import dispatch, execute_directory
    if dispatch(ROOT, 'run.py', sys.argv[1:], tag=args.package,
                reserved=args.directory if args.command == 'execute' else None,
                python=getattr(args, 'python', None)):
        return
    if args.command == 'execute':
        execute_directory(args.directory)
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
    # Codex learners use the project's pinned installation, never a Codex on PATH.
    from jaxatari_harness.codex_install import executable as pinned_codex
    default = str(pinned_codex()) if backend == 'codex' else shutil.which(backend)
    learner = None if backend == 'custom' else args.learner or default
    if backend == 'custom' and args.learner is not None:
        raise ValueError('--learner is for external learner backends')
    if backend != 'custom' and not learner:
        raise ValueError('Learner executable unavailable: ' + backend)
    run_id = args.run_id or datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-') + uuid4().hex[:8]
    from jaxatari_harness.preparation import reserve
    directory = reserve(recipe, run_id, executable=learner, python=args.python or sys.executable,
                        auth_file=args.auth_file, learner_auth_home=args.learner_auth_home)
    print(directory, flush=True)
    if args.command == 'start': execute_directory(directory)


if __name__ == '__main__':
    main()
