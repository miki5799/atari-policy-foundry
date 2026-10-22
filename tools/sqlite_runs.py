#!/usr/bin/env python3
"""Archive proven closed runs or query history via a scoped read-only cache."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from jaxatari_harness import storage
from jaxatari_harness.sqlite_archive import open_sqlite
from jaxatari_harness.sqlite_maintenance import archive_closed


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repository', default=str(Path(__file__).resolve().parents[1]))
    sub = p.add_subparsers(dest='command', required=True)
    a = sub.add_parser('archive')
    a.add_argument('--apply', action='store_true')
    a.add_argument('--run-id')
    a.add_argument('--report', type=Path)
    a.add_argument('--run-list', type=Path, help='Frozen JSON list of eligible run IDs')
    q = sub.add_parser('query')
    q.add_argument('database', type=Path)
    q.add_argument('sql')
    q.add_argument('--max-rows', type=int, default=100)
    args = p.parse_args()
    if args.command == 'archive':
        result = archive_closed(args.repository, run_id=args.run_id, apply=args.apply,
                                run_ids=json.loads(args.run_list.read_text()) if args.run_list else None)
        if args.report:
            storage.atomic_json(args.report, result)
        print(json.dumps(result, indent=2))
        return int(any(row['status'] == 'error' for row in result['runs']))
    if not 1 <= args.max_rows <= 10000:
        p.error('--max-rows must be 1..10000')
    with open_sqlite(args.database, repository=args.repository) as db:
        rows = db.execute(args.sql).fetchmany(args.max_rows)
        print(json.dumps(rows, default=lambda x: {'blob_bytes': len(x)}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
