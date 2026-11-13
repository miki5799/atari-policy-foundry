"""Storage quotas for the broker's public history and budget ledger.

Quotas scale with the learning frame budget. They are checked before a run
starts and before every request, so a run stops cleanly with a quota error
instead of filling the disk in the middle of an experiment.
"""
import hashlib
import json
from pathlib import Path
import shutil

MiB = 1024**2
GiB = 1024**3
DATABASE_HEADROOM = 64 * MiB  # room for one more request's rows and SQLite journal pages


class StorageQuotaError(ValueError):
    pass


def profile(frames):
    if type(frames) is not int or frames <= 0:
        raise ValueError('Positive native-frame budget required')
    # Sized from real runs: the largest 1M-frame run (Ms. Pac-Man) wrote 0.55 GiB of
    # public history. Quotas leave about twice that, plus SQLite overhead.
    pilot = frames <= 100_000
    scale = max(1, (frames + 999_999) // 1_000_000)
    return dict(schema='foundry-bounded-storage-v3', learning_frame_ceiling=frames,
                history_bytes=256 * MiB if pilot else GiB * scale,
                history_rows=frames + 4096, history_branches=4096,
                ledger_reservations=frames,
                database_bytes=512 * MiB if pilot else 1536 * MiB * scale)


def validate(config, frames):
    if config != profile(frames):
        raise ValueError('Storage contract differs from the selected bounded revision')
    return config


def identity(config):
    return hashlib.sha256(json.dumps(config, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def database_size(private):
    private = Path(private)
    return sum(path.stat().st_size for name in ('public-history.sqlite', 'budget-ledger.sqlite')
               for suffix in ('', '-journal', '-wal', '-shm')
               if (path := private / (name + suffix)).is_file())


def ensure_database_capacity(private, config, *, startup=False):
    if database_size(private) + DATABASE_HEADROOM > config['database_bytes']:
        raise StorageQuotaError('declared physical broker database quota reached')
    required = config['database_bytes'] + DATABASE_HEADROOM if startup else DATABASE_HEADROOM
    existing = Path(private)
    while not existing.exists():
        existing = existing.parent
    if shutil.disk_usage(existing).free < required:
        raise StorageQuotaError('insufficient free disk for declared broker database reserve')
