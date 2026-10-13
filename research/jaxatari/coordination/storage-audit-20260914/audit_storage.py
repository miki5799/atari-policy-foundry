#!/usr/bin/env python3
"""Read-only storage inventory; prints bounded metadata, never file contents.

Example: python3 audit_storage.py /path/to/repo/.local > /tmp/storage.json
No symlink traversal, deletion, compression, model calls or game execution.
Allocated bytes are st_blocks, not exclusive APFS reclaimability.
"""
import argparse
import collections
import datetime
import heapq
import json
import os
from pathlib import Path
import stat


def category(path):
    if '/.npm/_cacache/' in path:
        return 'npm_cache'
    if '/node_modules/' in path:
        return 'node_modules'
    if path.endswith('/plugin-events.jsonl'):
        return 'plugin_events'
    if '/responses/' in path and path.endswith('.request.json'):
        return 'request_bodies'
    if 'public-history.sqlite' in path:
        return 'history_sqlite'
    if '/mailbox/' in path:
        return 'mailbox'
    if '/tool-traces/' in path:
        return 'tool_traces'
    if '/venv/' in path:
        return 'shared_venv'
    if '/harness-analysis/' in path:
        return 'harness_sources'
    return 'other'


def scan(root):
    categories = collections.Counter()
    environments = collections.Counter()
    runs = collections.Counter()
    largest = []
    errors = []
    error_count = logical = allocated = count = 0

    def onerror(exc):
        nonlocal error_count
        error_count += 1
        if len(errors) < 20:
            errors.append({'path': str(exc.filename), 'type': type(exc).__name__})

    for base, dirs, files in os.walk(root, followlinks=False, onerror=onerror):
        dirs[:] = [d for d in dirs if not Path(base, d).is_symlink()]
        for name in files:
            file = Path(base, name)
            try:
                info = file.lstat()
            except OSError as exc:
                onerror(exc)
                continue
            if not stat.S_ISREG(info.st_mode):
                continue
            path = file.relative_to(root).as_posix()
            blocks = info.st_blocks * 512
            count += 1
            logical += info.st_size
            allocated += blocks
            categories[category('/' + path)] += blocks
            for marker in ('/.npm/_cacache/', '/node_modules/'):
                if marker in path:
                    environments[path.split(marker, 1)[0] + marker.rstrip('/')] += blocks
                    break
            if '/runs/' in path:
                parent, rest = path.rsplit('/runs/', 1)
                runs[parent + '/runs/' + rest.split('/', 1)[0]] += blocks
            heapq.heappush(largest, (blocks, path, info.st_size))
            if len(largest) > 35:
                heapq.heappop(largest)
    return {
        'schema': 1,
        'at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'root': str(root), 'file_count': count,
        'logical_bytes': logical, 'allocated_bytes': allocated,
        'scope': 'Metadata only. Symlinks skipped. st_blocks is not exclusive APFS disk usage. Concurrent writers can change this snapshot.',
        'categories_allocated_bytes': dict(categories.most_common()),
        'cache_dependency_directories': dict(environments.most_common()),
        'runs_allocated_bytes': dict(runs.most_common()),
        'largest_files': [dict(path=p, allocated_bytes=a, logical_bytes=n)
                          for a, p, n in sorted(largest, reverse=True)],
        'error_count': error_count, 'first_errors': errors,
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    if not root.is_dir():
        parser.error('root must be a directory')
    print(json.dumps(scan(root), indent=2))
