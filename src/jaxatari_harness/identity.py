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


def snapshot():
    package=Path(__file__).resolve().parent
    repository=package.parents[1]
    from .runtime_package import MANIFEST, available
    manifest = repository / MANIFEST
    require_locked_environment(LOCK)
    package_identity = {}
    if manifest.is_file():
        selected = available(repository)
        package_identity = {'runtime_package': {'source_commit': selected['source_commit'],
            'manifest_sha256': hashlib.sha256(manifest.read_bytes()).hexdigest()}}
        hashes = {str(repository / name): record['sha256'] for name, record in selected['files'].items()}
        hashes[str(manifest)] = package_identity['runtime_package']['manifest_sha256']
    else:
        paths = [*package.rglob('*.py'), *(repository/'configs').rglob('*')]
        hashes = {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(set(paths)) if p.is_file()}
    return {**package_identity,'files':hashes,
            'lock_sha256':hashlib.sha256(LOCK.read_bytes()).hexdigest(),
            'python':sys.version,
            'limitation':'Source files and dependency lock; sprite assets and interpreter build are not hashed.'}
