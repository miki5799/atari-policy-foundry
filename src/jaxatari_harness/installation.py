"""Resolve the existing shared installation; never initialize a registry."""
from pathlib import Path
import subprocess
import os
import re


from .storage import install_root as _install_root


def install_root(repository=None):
    return _install_root(repository or Path(__file__).resolve().parents[2])


def local_root():
    # Existing override concerns simulator/assets, never the run registry.
    return Path(os.environ.get("JAXATARI_INSTALL_ROOT", str(install_root() / ".local/jaxatari"))).resolve()


def source_path(root, entry):
    """One routing interpretation for the dispatcher, queue and source gate."""
    root = Path(root).resolve()
    commit = entry.get('commit', '')
    if not isinstance(commit, str) or not re.fullmatch('[0-9a-f]{40}', commit):
        raise ValueError('Runtime route requires an exact source commit')
    if 'package_path' not in entry:
        return root / '.local/jaxatari/sources' / commit
    configured = Path(entry['package_path'])
    candidate = configured if configured.is_absolute() else root / configured
    boundary = root / '.local'
    if not candidate.resolve().is_relative_to(boundary.resolve()):
        raise ValueError('Runtime package must be inside the installation .local directory')
    for path in (candidate, *candidate.parents):
        if path.is_symlink():
            raise ValueError('Runtime package route must not traverse a symlink')
        if path == root:
            break
    return candidate.resolve()


def resolve_source(root, entry):
    """Validate either a routed immutable package or the unchanged legacy pin."""
    from .runtime_package import verify
    source = source_path(root, entry)
    if 'package_path' in entry:
        expected = entry.get('package_manifest_sha256')
        if not isinstance(expected, str) or not re.fullmatch('[0-9a-f]{64}', expected):
            raise ValueError('Package route requires its exact manifest SHA-256')
        verify(source, commit=entry['commit'], manifest_sha256=expected)
    else:
        if not source.is_dir():
            raise ValueError('Pinned installation source is unavailable: ' + entry['commit'])
        actual = subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip()
        dirty = subprocess.check_output(['git', '-C', str(source), 'status', '--porcelain'], text=True)
        if actual != entry['commit'] or dirty.strip():
            raise ValueError('Pinned installation checkout has the wrong commit or was modified')
    relative = Path(entry['entrypoint'])
    if relative.is_absolute() or '..' in relative.parts or not (source / relative).is_file():
        raise ValueError('Invalid or unavailable scaffold entry point')
    return source, source / relative


def learner_environment(environment):
    """Framework routing context confers no learner environment or permissions."""
    return {key: value for key, value in environment.items()
            if key != 'JAXATARI_INSTALLATION_ROOT'}


def framework_environment(root, *, packaged):
    """Set internal package context only from an already explicit installation."""
    root = Path(root).resolve()
    inherited = os.environ.get('JAXATARI_INSTALLATION_ROOT')
    if inherited is not None and (not Path(inherited).is_absolute() or Path(inherited).resolve() != root):
        raise ValueError('Explicit installation conflicts with inherited framework context')
    environment = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    if packaged:
        environment['JAXATARI_INSTALLATION_ROOT'] = str(root)
    else:
        environment.pop('JAXATARI_INSTALLATION_ROOT', None)
    return environment
