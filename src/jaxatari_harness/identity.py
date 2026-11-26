"""Source and dependency-lock identity, checked at run boundaries.

The lock pins the simulator and every Python dependency; the running
environment must match it. Sprite assets and the interpreter build are
installation prerequisites and are not hashed. Not called on imports or recipe
inspection.
"""
import hashlib
from pathlib import Path
import sys

from .installation import LOCK, require_locked_environment
from .runtime_package import MANIFEST, available


def snapshot():
    repository = Path(__file__).resolve().parents[2]
    require_locked_environment(LOCK)
    identity = {
        'lock_sha256': hashlib.sha256(LOCK.read_bytes()).hexdigest(),
        'python': sys.version,
        'limitation': 'Source commit and dependency lock; sprite assets and interpreter build are not hashed.',
    }
    if (repository / MANIFEST).is_file():
        identity['source_commit'] = available(repository)['source_commit']
    return identity
