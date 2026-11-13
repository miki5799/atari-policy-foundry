#!/usr/bin/env python3
"""Compress and upload finished runs, separately from the runs themselves.

Each run's progress is recorded in the `maintenance` field of its
terminal-report.json and, for learning runs, in the run catalog. A failed step
is logged there and retried on the next call; it never changes the run's result.
"""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from jaxatari_harness import maintenance, run_metadata, storage
from jaxatari_harness.recipes import ResolvedRecipe, canonical


def pending(root):
    index = json.loads((root / '.runs/index.json').read_text())
    for record in index.get('records', []):
        directory = Path(record.get('current_path') or '')
        report = directory / 'terminal-report.json'
        if report.is_file():
            stage = json.loads(report.read_text()).get('maintenance', {}).get('stage')
            if stage in ('pending', 'compressed'):
                yield directory


def publisher(directory, repository):
    reservation = json.loads((directory / 'reservation.json').read_text())
    if reservation.get('kind') == 'evaluation':
        return None  # evaluations keep their record in terminal-report.json
    recipe = ResolvedRecipe(canonical(json.loads((directory / 'recipe.json').read_text())))
    return lambda report: run_metadata.publish_terminal_report(
        recipe, reservation, directory, report, repository=repository)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directories', nargs='*', type=Path, help='Finished run or evaluation directories')
    parser.add_argument('--pending', action='store_true', help='All catalogued runs with unfinished maintenance')
    parser.add_argument('--repository', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    root = storage.install_root(args.repository)
    directories = [path.resolve() for path in args.directories]
    if args.pending:
        directories += list(pending(root))
    if not directories:
        parser.error('name run directories or pass --pending')
    summary = {}
    for directory in directories:
        before = json.loads((directory / 'terminal-report.json').read_text())['maintenance']
        errors_before = len(before['errors'])
        state = maintenance.maintain(directory, repository=root, publish=publisher(directory, root))
        summary[str(directory)] = {'stage': state['stage'], 'new_errors': state['errors'][errors_before:]}
    print(json.dumps(summary, indent=2))
    return int(any(row['new_errors'] for row in summary.values()))


if __name__ == '__main__':
    raise SystemExit(main())
