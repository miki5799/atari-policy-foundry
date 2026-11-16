"""Resolve the shared installation and its locked Python environment.

The simulator and every other Python dependency come from `uv.lock`; `uv sync`
creates the environment. Sprite assets live in JAXAtari's own user data
directory and are installed once by hand (see docs/SETUP.md).
"""
from pathlib import Path
import importlib.metadata
import json
import os
import re
import tomllib


from .storage import install_root as _install_root

SOURCE = Path(__file__).resolve().parents[2]
LOCK = SOURCE / 'uv.lock'


def install_root(repository=None):
    return _install_root(repository or SOURCE)


def local_root():
    # Shared run registry, packages and caches; never the Python environment.
    return Path(os.environ.get("JAXATARI_INSTALL_ROOT", str(install_root() / ".local/jaxatari"))).resolve()


def environment_python():
    """The interpreter of the environment that `uv sync` creates in the installation."""
    return install_root() / '.venv/bin/python'


def _normal(name):
    return re.sub(r'[-_.]+', '-', name).lower()


def locked_packages(lock=LOCK):
    """Locked versions by normalized name; the project itself is not a dependency."""
    data = tomllib.loads(Path(lock).read_text())
    packages = {}
    for package in data['package']:
        if 'version' in package and package.get('source', {}).get('virtual') != '.':
            packages.setdefault(_normal(package['name']), set()).add(package['version'])
    return packages


def locked_simulator_commit(lock=LOCK):
    """Exact JAXAtari commit pinned by the lock."""
    data = tomllib.loads(Path(lock).read_text())
    for package in data['package']:
        if package['name'] == 'jaxatari':
            source = package['source'].get('git', '')
            if '#' in source and re.fullmatch(r'[0-9a-f]{40}', source.rsplit('#', 1)[1]):
                return source.rsplit('#', 1)[1]
    raise ValueError('uv.lock must pin jaxatari to an exact Git commit')


def require_locked_environment(lock=LOCK):
    """Fail unless the running interpreter's packages are exactly the locked ones."""
    locked = locked_packages(lock)
    problems = []
    for distribution in importlib.metadata.distributions():
        name, version = _normal(distribution.metadata['Name']), distribution.version
        if version not in locked.get(name, ()):
            problems.append(f'{name}=={version}')
    try:
        simulator = importlib.metadata.distribution('jaxatari')
        direct = json.loads(simulator.read_text('direct_url.json') or '{}')
        commit = direct.get('vcs_info', {}).get('commit_id')
    except importlib.metadata.PackageNotFoundError:
        commit = None
    if commit != locked_simulator_commit(lock):
        problems.append(f'jaxatari commit {commit}')
    if problems:
        raise RuntimeError('Python environment differs from uv.lock (run `uv sync --locked`): '
                           + ', '.join(sorted(problems)))


def simulator_source():
    """Installed simulator package, used as a path the learner must not read."""
    import importlib.util
    spec = importlib.util.find_spec('jaxatari')
    if spec is None or spec.origin is None:
        raise RuntimeError('jaxatari is not installed in this environment')
    return Path(spec.origin)


def learner_environment(environment):
    """The private installation context is not a learner setting."""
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
