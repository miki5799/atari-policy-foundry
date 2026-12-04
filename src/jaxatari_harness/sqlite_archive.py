"""Lossless closed-run SQLite archives."""
import gzip
import hashlib
import os
from pathlib import Path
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

