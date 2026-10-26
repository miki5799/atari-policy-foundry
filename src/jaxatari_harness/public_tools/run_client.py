"""Public mailbox transport. This file is exported, never a simulator import."""
import argparse
import json
from pathlib import Path
import time
import uuid

CAPSULE = Path(__file__).resolve().parent


def local_path(value):
    path = (CAPSULE / value).resolve()
    if not path.is_relative_to(CAPSULE):
        raise ValueError('paths must stay inside the capsule')
    return path


def exchange(request):
    identifier = uuid.uuid4().hex
    requests = CAPSULE / 'mailbox/requests'
    responses = CAPSULE / 'mailbox/responses'
    requests.mkdir(parents=True, exist_ok=True)
    responses.mkdir(parents=True, exist_ok=True)
    destination = requests / (identifier + '.json')
    temporary = destination.with_suffix('.tmp')
    temporary.write_text(json.dumps(request) + '\n')
    temporary.replace(destination)
    response = responses / destination.name
    deadline = time.monotonic() + 1800
    while not response.exists():
        if time.monotonic() >= deadline:
            raise TimeoutError('Outstanding request; do not resubmit blindly: ' + str(response))
        time.sleep(.05)
    return json.loads(response.read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('status')
    evaluate = commands.add_parser('evaluate')
    evaluate.add_argument('--policy', default='policy.py')
    evaluate.add_argument('--fold', choices=['exploration', *GROUPS], default='exploration')
    evaluate.add_argument('--seeds', nargs='+', type=int)
    evaluate.add_argument('--max-decisions', type=int, default=ROLLOUT_DECISIONS or 3000)
    args = parser.parse_args()
    if args.command == 'status':
        request = {'op': 'status'}
    else:
        seeds = args.seeds or STARTS if args.fold == 'exploration' else None
        if args.fold == 'exploration' and (not seeds or set(seeds) - set(STARTS)):
            parser.error('choose permitted learning starts')
        if args.fold != 'exploration' and args.seeds is not None:
            parser.error('protected folds choose their own starts')
        request = {'op': 'evaluate', 'source': local_path(args.policy).read_text(),
            'fold': args.fold, 'seeds': seeds, 'max_decisions': args.max_decisions}
    print(json.dumps(exchange(request), indent=2))


if __name__ == '__main__':
    main()
