"""Selected source/assets/interpreter identity, matching the legacy scope.

Not a complete OS or dependency-file freeze. Called at run boundaries, not on
imports or recipe inspection.
"""
import hashlib
import importlib.metadata
from pathlib import Path
import subprocess
import sys
from .installation import local_root


def snapshot():
    import platformdirs
    package=Path(__file__).resolve().parent
    repository=package.parents[1]
    upstream=local_root()/'upstream'
    from .runtime_package import MANIFEST, available
    manifest = repository / MANIFEST
    paths = [] if manifest.is_file() else [*package.rglob('*.py'), *(repository/'configs').rglob('*')]
    tracked=subprocess.check_output(['git','-C',str(upstream),'ls-files','-z'],text=True).split('\0')
    paths.extend(upstream/name for name in tracked if name)
    assets=Path(platformdirs.user_data_dir('jaxatari'))
    paths.extend((assets/'sprites').rglob('*'))
    paths.extend((assets/'states').rglob('*'))
    hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(set(paths)) if p.is_file()}
    package_identity = {}
    if manifest.is_file():
        selected = available(repository)
        package_identity = {'runtime_package': {'source_commit': selected['source_commit'],
            'manifest_sha256': hashlib.sha256(manifest.read_bytes()).hexdigest()}}
        hashes.update({str(repository / name): record['sha256'] for name, record in selected['files'].items()})
        hashes[str(manifest)] = package_identity['runtime_package']['manifest_sha256']
    git = ['git', '-C', str(upstream)]
    return {**package_identity,'files':hashes,
            'upstream_commit':subprocess.check_output([*git, 'rev-parse', 'HEAD'],text=True).strip(),
            'upstream_clean':not subprocess.check_output([*git, 'status', '--porcelain', '--untracked-files=normal']),
            'python':sys.version,'python_sha256':hashlib.sha256(Path(sys.executable).resolve().read_bytes()).hexdigest(),
            'packages':dict(sorted((d.metadata['Name'],d.version) for d in importlib.metadata.distributions())),
            'limitation':'Selected source/assets/interpreter hashes and package metadata; not full dependency bytes or OS.'}
