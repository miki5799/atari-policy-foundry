#!/usr/bin/env python3
"""Inspect or execute an independent evaluation, without altering the learning run."""
from datetime import datetime, timezone
from uuid import uuid4
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from jaxatari_harness.configuration import check_held, validate_evaluation


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--commit', help='Git revision to run from; default committed local main')
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ('inspect', 'reserve', 'start'):
        command = commands.add_parser(name)
        command.add_argument('config', type=Path)
        if name != 'inspect':
            command.add_argument('--run', type=Path, required=True)
            command.add_argument('--evaluation-id')
            command.add_argument('--python')
        if name == 'reserve':
            command.add_argument('--enqueue', action='store_true',
                                 help='Add the reservation to the shared evaluation queue (needs --evaluation-id)')
    command = commands.add_parser('execute')
    command.add_argument('directory', type=Path)
    for name in ('start', 'execute'):
        commands.choices[name].add_argument(
            '--remote', metavar='RUNNER', help='Where the episodes play: colab, or a GitHub-hosted runner label such as ubuntu-24.04')
        commands.choices[name].add_argument(
            '--detach', action='store_true', help='Dispatch remote job and return without waiting')
    command.add_argument('--rerun', action='store_true', help='Reproducibility rerun on an already completed panel')
    for name in ('reserve', 'start', 'execute'):
        commands.choices[name].add_argument(
            '--allow-held', action='store_true', help='Explicitly evaluate a held game (see HELD_GAMES)')
    queue_cmd = commands.add_parser('queue')
    queue_cmd.add_argument('directories', nargs='*', type=Path)
    queue_cmd.add_argument('--remote', metavar='RUNNER')
    queue_cmd.add_argument('--max-parallel', type=int, default=4)
    queue_cmd.add_argument('--local-window', metavar='HH:MM-HH:MM')
    queue_cmd.add_argument('--max-local', type=int, default=4,
                           help='Most local evaluations at once (0: none, also while Colab is down); the queue adds one at a time while memory allows')
    queue_cmd.add_argument('--open', action='store_true', help='Keep waiting for new items when the queue is empty')
    queue_cmd.add_argument('--window-end', choices=('finish', 'stop'), default='finish')
    queue_cmd.add_argument('--status-file', type=Path)
    queue_cmd.add_argument('--poll-seconds', type=int, default=20)
    enqueue_cmd = commands.add_parser('enqueue')
    enqueue_cmd.add_argument('directories', nargs='+', type=Path)
    enqueue_cmd.add_argument('--status-file', type=Path)
    enqueue_cmd.add_argument('--retry-failed', action='store_true')
    commands.add_parser('incomplete', help='List evaluations without an official score and how to retry them')
    pull_cmd = commands.add_parser('pull')
    pull_cmd.add_argument('--remote', metavar='RUNNER')
    pull_cmd.add_argument('--local-window', metavar='HH:MM-HH:MM')
    pull_cmd.add_argument('--batch', action='store_true')
    pull_cmd.add_argument('--status-file', type=Path)
    args = parser.parse_args()
    from jaxatari_harness.launcher import dispatch
    if args.command == 'incomplete':
        from jaxatari_harness.assessments import incomplete
        print(json.dumps(incomplete(), indent=2))
        return
    # Held games are checked here, in the working tree, so the rule also covers pinned older commits;
    # a runtime snapshot (which has a manifest) was entered through this check already.
    from jaxatari_harness.runtime_package import MANIFEST
    snapshot = (Path(__file__).resolve().parents[1] / MANIFEST).is_file()
    if not snapshot and args.command == 'execute':
        reservation = json.loads((args.directory / 'reservation.json').read_text())
        recorded = args.directory / 'config.json'
        check_held(reservation.get('game'), json.loads(recorded.read_text()).get('evaluation')
                   if recorded.is_file() else None, args.allow_held, reserved=True)
    elif not snapshot and args.command in ('reserve', 'start'):
        if args.command == 'reserve' and args.enqueue and not args.evaluation_id:
            parser.error('--enqueue needs --evaluation-id')
        check_held(json.loads((args.run / 'reservation.json').read_text()).get('game'),
                   json.loads(args.config.read_text()), args.allow_held)
    if args.command not in ('enqueue', 'pull', 'queue'):
        forwarded = [a for a in sys.argv[1:] if a not in ('--allow-held', '--enqueue')]
        if dispatch(Path(__file__).resolve().parents[1], 'evaluate.py', forwarded, commit=args.commit,
                    reserved=args.directory if args.command == 'execute' else None,
                    python=getattr(args, 'python', None)):
            if args.command == 'reserve' and args.enqueue:
                from jaxatari_harness.assessments import enqueue
                enqueue([args.run.resolve().parent / args.evaluation_id])
            return
    if args.command == 'execute':
        from jaxatari_harness.assessments import execute
        print(json.dumps(execute(args.directory, remote=args.remote, detach=args.detach, rerun=args.rerun), indent=2))
        return
    if args.command == 'enqueue':
        from jaxatari_harness.assessments import enqueue
        print(json.dumps(enqueue(args.directories, status_file=args.status_file,
                                 retry_failed=args.retry_failed), indent=2))
        return
    if args.command == 'pull':
        from jaxatari_harness.assessments import pull
        print(json.dumps(pull(remote=args.remote, local_window=args.local_window,
                              batch=args.batch, status_file=args.status_file), indent=2))
        return
    if args.command == 'queue':
        from jaxatari_harness.assessments import queue
        print(json.dumps(queue(args.directories, remote=args.remote, max_parallel=args.max_parallel,
                               local_window=args.local_window, max_local=args.max_local,
                               window_end=args.window_end, status_file=args.status_file,
                               poll_seconds=args.poll_seconds, keep_open=args.open), indent=2))
        return
    config = validate_evaluation(json.loads(args.config.read_text()))
    if args.command == 'inspect':
        print(json.dumps(config, indent=2))
        return
    from jaxatari_harness.assessments import reserve, execute
    evaluation_id = args.evaluation_id or 'evaluation-' + datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-') + uuid4().hex[:8]
    directory = reserve(config, args.run, evaluation_id, python=args.python or sys.executable)
    print(directory, flush=True)
    if args.command == 'reserve' and args.enqueue:
        from jaxatari_harness.assessments import enqueue
        enqueue([directory])
    if args.command == 'start':
        print(json.dumps(execute(directory, remote=args.remote, detach=args.detach), indent=2))


if __name__ == '__main__':
    main()
