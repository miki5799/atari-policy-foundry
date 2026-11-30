#!/usr/bin/env python3
"""Resolve and start research runs from committed local main, or an explicit Git commit.

When a started or executed run ends completed, two background processes follow it
and never change its state: compression and upload (`maintain_runs.py`, with retries)
and an independent evaluation (`evaluate.py start`, by default with
configs/evaluations/fresh.json on a GitHub `ubuntu-24.04` runner). `--evaluation none`
skips the evaluation and `--evaluation-runner local` plays it on this machine. Their
logs go to `.runs/_control/background/`. JAXATARI_AFTER_RUN=off skips both (the study
queue does its own).
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
EVALUATION = 'configs/evaluations/fresh.json'
RUNNER = 'ubuntu-24.04'


def background(name, command, directory, cwd):
    from jaxatari_harness.storage import install_root
    logs = install_root(ROOT) / '.runs/_control/background'
    logs.mkdir(parents=True, exist_ok=True)
    with (logs / f'{directory.name}-{name}.log').open('a') as log:
        subprocess.Popen([str(part) for part in command], cwd=cwd, stdin=subprocess.DEVNULL,
                         stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    print(f'{name} continues in the background: {log.name}', flush=True)


def follow_up(directory, args):
    """Start upload and evaluation of a completed run; neither touches the run's state."""
    from jaxatari_harness.storage import install_root
    directory = Path(directory).resolve()
    report = directory / 'terminal-report.json'
    if os.environ.get('JAXATARI_AFTER_RUN') == 'off' or not report.is_file():
        return
    if json.loads(report.read_text()).get('maintenance', {}).get('stage') != 'pending':
        return  # not completed and closed: raw files stay, nothing is evaluated
    checkout = install_root(ROOT)
    background('maintenance', [sys.executable, '-B', checkout / 'tools/maintain_runs.py', directory,
                               '--retries', '3'], directory, checkout)
    if args.evaluation == 'none':
        return
    evaluation = checkout / EVALUATION if args.evaluation is None else Path(args.evaluation).resolve()
    resumes = directory / 'private/resumes.json'
    # A resumed run's policy is new; the evaluation of the policy it had before keeps its id.
    evaluation_id = (f'{directory.name}-r{len(json.loads(resumes.read_text()))}-eval' if resumes.is_file()
                     else directory.name + '-eval')
    command = [sys.executable, '-B', ROOT / 'tools/evaluate.py', 'start', evaluation,
               '--run', directory, '--evaluation-id', evaluation_id, '--python', sys.executable]
    if args.evaluation_runner != 'local':
        command += ['--remote', args.evaluation_runner]
    background('evaluation', command, directory, checkout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--commit', help='Git revision to run from; default committed local main')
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
    command = commands.add_parser('resume', help='Continue an interrupted radix run with a fresh time limit '
                                  '(default source: committed local main, or --commit)')
    command.add_argument('directory', type=Path)
    for name in ('start', 'execute', 'resume'):
        commands.choices[name].add_argument('--evaluation', default=None,
            help='Evaluation config run after a completed run (default configs/evaluations/fresh.json), or none')
        commands.choices[name].add_argument('--evaluation-runner', default=RUNNER,
            help='GitHub runner label for that evaluation, or local')
    args = parser.parse_args()
    from jaxatari_harness.launcher import dispatch, execute_directory
    if dispatch(ROOT, 'run.py', sys.argv[1:], commit=args.commit,
                reserved=args.directory if args.command == 'execute' else None,
                python=getattr(args, 'python', None)):
        return
    if args.command in ('execute', 'resume'):
        execute_directory(args.directory, resume=args.command == 'resume')
        follow_up(args.directory, args)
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
    learner = None if backend == 'radix' else args.learner or default
    if backend == 'radix' and args.learner is not None:
        raise ValueError('--learner is for external learner backends')
    if backend != 'radix' and not learner:
        raise ValueError('Learner executable unavailable: ' + backend)
    run_id = args.run_id or datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-') + uuid4().hex[:8]
    from jaxatari_harness.preparation import reserve
    directory = reserve(recipe, run_id, executable=learner, python=args.python or sys.executable,
                        auth_file=args.auth_file, learner_auth_home=args.learner_auth_home)
    print(directory, flush=True)
    if args.command == 'start':
        execute_directory(directory)
        follow_up(directory, args)


if __name__ == '__main__':
    main()
