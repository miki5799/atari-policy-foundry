"""Lossless closed-run SQLite archives and bounded, scoped read-only access."""
from contextlib import contextmanager
import fcntl
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile

from . import storage

CHUNK = 1024 * 1024
DATABASES = ('public-history.sqlite', 'budget-ledger.sqlite')


def fingerprint(path):
    s = path.stat()
    return s.st_ino, s.st_size, s.st_mtime_ns


def sidecars(path):
    return [Path(str(path) + suffix) for suffix in ('-wal', '-shm', '-journal')
            if Path(str(path) + suffix).exists()]


def ensure_standalone(path):
    # Do not checkpoint or modify original evidence. Nonempty WAL/journal is
    # deferred to its owner; even an empty sidecar is conservatively deferred.
    if sidecars(path):
        raise ValueError('SQLite sidecars present; owner must close/checkpoint first: ' + str(path))
    with path.open('rb') as f:
        if f.read(16) != b'SQLite format 3\x00':
            raise ValueError('Invalid SQLite header: ' + str(path))


def compress_database(path, *, writers_closed):
    if writers_closed is not True:
        raise ValueError('Explicit writer closure required')
    path = Path(path)
    if path.is_symlink() or any(p.is_symlink() for p in path.parents):
        raise ValueError('Symlink archive path')
    archive = Path(str(path) + '.gz')
    receipt = Path(str(archive) + '.manifest.json')
    if not path.exists():
        return None
    ensure_standalone(path)
    before = fingerprint(path)
    if archive.is_symlink() or receipt.is_symlink():
        raise ValueError('Symlink archive/receipt')
    fd, name = tempfile.mkstemp(prefix='.' + path.name + '.', dir=path.parent)
    temporary = Path(name)
    try:
        digest = hashlib.sha256()
        with path.open('rb') as original, os.fdopen(fd, 'wb') as output:
            os.fchmod(output.fileno(), path.stat().st_mode & 0o777)
            with gzip.GzipFile(filename='', fileobj=output, mode='wb', compresslevel=6, mtime=0) as out:
                for block in iter(lambda: original.read(CHUNK), b''):
                    digest.update(block)
                    out.write(block)
            output.flush()
            os.fsync(output.fileno())
        restored = hashlib.sha256()
        with gzip.open(temporary, 'rb') as source:
            for block in iter(lambda: source.read(CHUNK), b''):
                restored.update(block)
        if digest.digest() != restored.digest():
            raise ValueError('SQLite gzip roundtrip mismatch')
        ensure_standalone(path)
        if fingerprint(path) != before:
            raise ValueError('SQLite changed during archival')
        if archive.exists():
            existing = hashlib.sha256()
            with gzip.open(archive, 'rb') as source:
                for block in iter(lambda: source.read(CHUNK), b''):
                    existing.update(block)
            if existing.digest() != digest.digest():
                raise ValueError('Conflicting SQLite archive')
        else:
            os.link(temporary, archive)
        record = dict(schema='sqlite-gzip-v1', path=path.name, sha256=digest.hexdigest(),
                      original_bytes=before[1], compressed_bytes=archive.stat().st_size)
        # Durable receipt before original removal; interrupted publication is retryable.
        storage.atomic_json(receipt, record)
        ensure_standalone(path)
        if fingerprint(path) != before:
            raise ValueError('SQLite changed before removal')
        path.unlink()
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
        return record
    finally:
        temporary.unlink(missing_ok=True)


def compress_sqlite(directory, *, writers_closed):
    records = []
    for name in DATABASES:
        path = Path(directory) / 'private' / name
        record = compress_database(path, writers_closed=writers_closed)
        if record:
            record['path'] = 'private/' + name
            records.append(record)
    return records


@contextmanager
def open_sqlite(path, *, repository=None, cache_root=None, max_bytes=2 * 1024**3):
    """Read-only connection. Gzip is inflated on demand, streamed, then removed.

    One cache lease at a time bounds disk occupancy. No retained database copy.
    Old gzip archives without receipts remain readable (gzip CRC verified).
    """
    resolved = storage.resolve_path(path, repository, allow_remote=True)
    if resolved.suffix != '.gz':
        connection = sqlite3.connect(resolved.as_uri() + '?mode=ro', uri=True)
        try:
            connection.execute('PRAGMA query_only=ON')
            yield connection
        finally:
            connection.close()
        return
    cache = Path(cache_root) if cache_root else storage.install_root(repository) / '.local/jaxatari/sqlite-read-cache'
    cache.mkdir(parents=True, exist_ok=True, mode=0o700)
    if cache.is_symlink():
        raise ValueError('Symlink cache directory')
    with (cache / 'lease.lock').open('a+b') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        # Exclusive lease means files from an interrupted prior reader are stale.
        for stale in cache.glob('reader-*'):
            if stale.is_dir() and not stale.is_symlink():
                shutil.rmtree(stale)
        with tempfile.TemporaryDirectory(prefix='reader-', dir=cache) as folder:
            target = Path(folder) / 'history.sqlite'
            manifest_path = Path(str(resolved) + '.manifest.json')
            manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else None
            available = shutil.disk_usage(cache).free - 128 * CHUNK
            limit = min(max_bytes, available)
            download_bytes = manifest['compressed_bytes'] if not resolved.exists() and manifest else 0
            if manifest and manifest['original_bytes'] + download_bytes > limit:
                raise ValueError('SQLite exceeds read-cache or available-disk limit')
            if not resolved.exists():
                from .hf_archive import download_verified
                resolved = download_verified(manifest, Path(folder) / 'download')
            digest = hashlib.sha256()
            size = 0
            with gzip.open(resolved, 'rb') as source, target.open('wb') as out:
                for block in iter(lambda: source.read(CHUNK), b''):
                    size += len(block)
                    if size + download_bytes > limit:
                        raise ValueError('SQLite exceeds read-cache or available-disk limit')
                    digest.update(block)
                    out.write(block)
            if manifest and (size != manifest['original_bytes'] or digest.hexdigest() != manifest['sha256']):
                raise ValueError('SQLite archive identity mismatch')
            ensure_standalone(target)
            connection = sqlite3.connect(target.as_uri() + '?mode=ro&immutable=1', uri=True)
            try:
                connection.execute('PRAGMA query_only=ON')
                yield connection
            finally:
                connection.close()
