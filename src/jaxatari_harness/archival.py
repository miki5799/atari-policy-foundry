"""Lossless terminal-run compression after the supervisor closes owned writers.

No process discovery: the caller owns lifecycle completion. Small control files
remain directly readable; bulk JSON/JSONL uses the existing logical gzip reader.
"""
import gzip
import hashlib
import json
import os
from pathlib import Path
import tempfile

CONTROL_FILES = frozenset({
    'config.json', 'status.json', 'recipe.json', 'reservation.json', 'overview.json',
    'result.json', 'results.json', 'freeze.json', 'failure.json', 'run-identity.json',
    'archive.json', 'manifest.json', 'runtime-before.json', 'runtime-after.json',
    'run.json', 'study.json', 'capsule-manifest.json', 'policy-manifest.json',
    'public-history.sqlite.gz.manifest.json', 'budget-ledger.sqlite.gz.manifest.json',
    'sqlite-archive-report.json', 'runtime.json', 'evaluation.json',
    'learner-status.json', 'learner-launch.json', 'terminal-report.json', 'closure.json',
})
# Backend homes and policy sources stay byte-exact; neither compression nor upload touches them.
LOCAL_ONLY_PARTS = frozenset({'codex-home', 'opencode-host', 'policy-sources', 'frozen'})


def _digest(stream):
    digest = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b''):
        digest.update(chunk)
    return digest.hexdigest()


def compress_terminal(directory, *, writers_closed):
    """Verify logical bytes before removing originals; errors retain the source.

    Explicit closure is supplied by the owning supervisor, never inferred from
    a status filename. Auth/config state under codex-home is not archival data.
    """
    if writers_closed is not True:
        raise ValueError('Owned writers must be closed before compression')
    root = Path(directory).resolve(strict=True)
    records = []
    for source in sorted(root.rglob('*')):
        if (source.is_symlink() or not source.is_file()
                or source.suffix not in ('.json', '.jsonl')
                or source.name in CONTROL_FILES or source.name.endswith('.manifest.json')
                or LOCAL_ONLY_PARTS.intersection(source.relative_to(root).parts)):
            continue
        if any(parent.is_symlink() for parent in source.parents if parent != root):
            raise ValueError('Archive path traverses a symlink')
        destination = source.with_name(source.name + '.gz')
        if destination.is_symlink():
            raise ValueError('Archive destination must not be a symlink')
        before = source.stat()
        fd, temporary = tempfile.mkstemp(prefix='.' + source.name + '.', dir=source.parent)
        try:
            with source.open('rb') as original, os.fdopen(fd, 'wb') as output:
                os.fchmod(output.fileno(), before.st_mode & 0o777)
                expected = hashlib.sha256()
                with gzip.GzipFile(filename='', fileobj=output, mode='wb', compresslevel=6, mtime=0) as compressed:
                    for chunk in iter(lambda: original.read(1024 * 1024), b''):
                        expected.update(chunk)
                        compressed.write(chunk)
                output.flush()
                os.fsync(output.fileno())
            with gzip.open(temporary, 'rb') as restored:
                if _digest(restored) != expected.hexdigest():
                    raise ValueError('Compressed content differs from original')
            after = source.stat()
            if (before.st_ino, before.st_size, before.st_mtime_ns) != (after.st_ino, after.st_size, after.st_mtime_ns):
                raise ValueError('Source changed during terminal compression')
            if destination.exists():
                with gzip.open(destination, 'rb') as existing:
                    if _digest(existing) != expected.hexdigest():
                        raise ValueError('Existing gzip contains different logical bytes')
            else:
                # Atomic no-overwrite publication; a concurrent archive fails safely.
                os.link(temporary, destination)
            directory_fd = os.open(source.parent, os.O_RDONLY)
            try:
                os.fsync(directory_fd)
                source.unlink()
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
            records.append({'path': str(source.relative_to(root)),
                            'sha256': expected.hexdigest(), 'original_bytes': before.st_size,
                            'compressed_bytes': destination.stat().st_size})
        finally:
            Path(temporary).unlink(missing_ok=True)
    from .sqlite_archive import compress_sqlite
    records.extend(compress_sqlite(root, writers_closed=writers_closed))
    return records


def remove_owned_credentials(directory):
    """Called only after owned writers close; never follow a credential symlink."""
    removed = []
    root = Path(directory).resolve(strict=True)
    for path in root.rglob('auth.json'):
        relative = path.relative_to(root)
        if not {'codex-home', 'opencode-host'}.intersection(relative.parts):
            continue
        if path.is_symlink() or any(parent.is_symlink() for parent in path.parents if parent != root):
            raise ValueError('Credential cleanup cannot traverse symlinks')
        path.unlink()
        removed.append(str(relative))
    return removed


def upload_terminal(directory, reservation, *, repository=None):
    """Transfer only closed bulk archives; keep controls, policies and locators local."""
    from . import hf_archive
    if not hf_archive.config(repository).get('enabled'):
        return {'status': 'disabled'}
    root = Path(directory).resolve(strict=True)
    items = []
    for path in sorted(root.rglob('*.gz')):
        relative = path.relative_to(root)
        if (path.is_symlink() or any(parent.is_symlink() for parent in path.parents if parent != root)
                or LOCAL_ONLY_PARTS.intersection(relative.parts)
                or relative.as_posix() == 'private/radix-transcript.jsonl.gz'):
            continue
        # Only formats whose readers support the pinned remote locator.
        if not path.name.endswith(('.json.gz', '.jsonl.gz', '.sqlite.gz')):
            continue
        receipt = Path(str(path) + '.manifest.json')
        if receipt.exists():
            manifest = json.loads(receipt.read_text())
        else:
            with gzip.open(path, 'rb') as stream:
                digest = hashlib.sha256()
                size = 0
                for block in iter(lambda: stream.read(1024 * 1024), b''):
                    digest.update(block); size += len(block)
            manifest = {'schema': 'logical-gzip-v1', 'path': str(relative)[:-3],
                        'sha256': digest.hexdigest(), 'original_bytes': size,
                        'compressed_bytes': path.stat().st_size}
        items.append((path, manifest))
    # One commit per run: the Hub limits commit rates, and runs hold hundreds of small files.
    uploaded = hf_archive.upload_many(items, game=reservation['game'], run_id=reservation['run_id'],
                                      source_commit=reservation['source_commit'], repository=repository)
    return {'status': 'completed', 'files': uploaded}
