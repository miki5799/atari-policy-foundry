"""Post-run archival of centrally catalogued, proven closed runs."""
import fcntl
import json
import gzip
import hashlib
from pathlib import Path
import subprocess

from . import storage
from .sqlite_archive import DATABASES, compress_sqlite, sidecars
from . import hf_archive


def closure(root, record):
    directory = Path(record['current_path'])
    receipt = directory / 'terminal-report.json'
    if receipt.is_file():
        report = json.loads(receipt.read_text())
        lifecycle = report.get('lifecycle', {})
        if (report.get('run_id') == record.get('run_id')
                and lifecycle.get('status') == 'completed'
                and lifecycle.get('owned_close_succeeded') is True
                and report.get('scientific_result', {}).get('recorded_status') in
                    ('completed', 'completed_with_limitations')):
            return 'terminal-report-owned-close'
        return None
    # Historical migration explicitly recorded quiescence. An old "learning"
    # status alone never qualifies; require a terminal historical status as well.
    if (record.get('current_writer_state', {}).get('value') == 'closed_at_migration'
            and record.get('status', {}).get('value') in
                ('completed', 'failed', 'cancelled_by_user', 'cancelled-by-user',
                 'cancelled_without_final_evaluation')):
        return 'migration-closed-terminal-record'
    return None


def archive_closed(repository, *, run_id=None, apply=False, run_ids=None):
    root = storage.install_root(repository)
    control = root / '.runs/_control'
    control.mkdir(exist_ok=True)
    results = []
    with (control / 'sqlite-archive.lock').open('a+b') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        index = json.loads((root / '.runs/index.json').read_text())
        for record in index.get('records', []):
            if run_ids is not None and record.get('run_id') not in run_ids:
                continue
            if run_id and record.get('run_id') != run_id:
                continue
            value = record.get('current_path')
            if not value:
                continue
            directory = Path(value)
            if not directory.is_relative_to(root / '.runs') or directory.is_symlink():
                continue
            paths = [directory / 'private' / name for name in DATABASES]
            present = [p for p in paths if p.is_file()]
            history = directory / 'private/public-history.sqlite.gz'
            remote_candidate = history.is_file() and hf_archive.config(root).get('enabled')
            if not present and not remote_candidate:
                continue
            evidence = closure(root, record)
            row = dict(run_id=record.get('run_id'), path=str(directory), closure=evidence)
            if not evidence:
                row.update(status='skipped', reason='no-terminal-closure-proof')
            elif any(sidecars(p) for p in paths):
                row.update(status='skipped', reason='sqlite-sidecars-present')
            elif not apply:
                row.update(status='eligible', bytes=sum(p.stat().st_size for p in present) + (history.stat().st_size if remote_candidate else 0))
            else:
                # This maintenance runs on the designated macOS research host.
                # A missing/failed lsof cannot establish absence of open access.
                check = subprocess.run(['/usr/sbin/lsof', '-F', 'p', '--', *map(str, present + ([history] if remote_candidate else []))],
                                       capture_output=True, text=True)
                if check.returncode != 1 or check.stdout.strip() or check.stderr.strip():
                    row.update(status='skipped', reason='open-access-or-lsof-inconclusive')
                elif closure(root, record) != evidence:
                    row.update(status='skipped', reason='closure-changed')
                else:
                    try:
                        files = compress_sqlite(directory, writers_closed=True)
                        prior = directory / 'sqlite-archive-report.json'
                        existing = json.loads(prior.read_text()).get('files', []) if prior.exists() else []
                        by_path = {item['path']: item for item in existing + files}
                        receipt = dict(schema='closed-run-sqlite-archive-v1', run_id=record.get('run_id'),
                                       closure=evidence, files=list(by_path.values()))
                        storage.atomic_json(prior, receipt)
                        row.update(status='archived', files=files)
                        if history.exists() and hf_archive.config(root).get('enabled'):
                            marker = Path(str(history) + '.manifest.json')
                            if marker.exists():
                                manifest = json.loads(marker.read_text())
                            else:
                                # Old migration gzip archives have no per-file manifest.
                                logical = hashlib.sha256()
                                size = 0
                                with gzip.open(history, 'rb') as stream:
                                    for block in iter(lambda: stream.read(1024*1024), b''):
                                        logical.update(block)
                                        size += len(block)
                                manifest = dict(schema='sqlite-gzip-v1', path='public-history.sqlite',
                                    sha256=logical.hexdigest(), original_bytes=size,
                                    compressed_bytes=history.stat().st_size)
                            # Recheck evidence immediately before the offload.
                            if closure(root, record) != evidence:
                                raise ValueError('Closure changed before remote upload')
                            allocated = history.stat().st_blocks * 512
                            row['remote'] = hf_archive.upload_verified(history, manifest,
                                game=record['game'], run_id=record['run_id'],
                                source_commit=record.get('source_commit'), repository=root)
                            row['freed_allocated_bytes'] = allocated
                            row['status'] = 'offloaded'
                    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
                        row.update(status='error', error=str(error))
            results.append(row)
    return dict(schema='sqlite-maintenance-v1', applied=apply, runs=results)
