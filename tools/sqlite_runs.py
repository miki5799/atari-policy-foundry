#!/usr/bin/env python3
"""Query a run's SQLite history read-only, downloading its archive if it was uploaded."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from jaxatari_harness.sqlite_archive import open_sqlite


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repository', default=str(Path(__file__).resolve().parents[1]))
    p.add_argument('database', type=Path)
    p.add_argument('sql')
    p.add_argument('--max-rows', type=int, default=100)
    args = p.parse_args()
    if not 1 <= args.max_rows <= 10000:
        p.error('--max-rows must be 1..10000')
    with open_sqlite(args.database, repository=args.repository) as db:
        rows = db.execute(args.sql).fetchmany(args.max_rows)
        print(json.dumps(rows, default=lambda x: {'blob_bytes': len(x)}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
