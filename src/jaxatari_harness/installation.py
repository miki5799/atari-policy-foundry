"""Resolve the shared installation and its locked Python environment.

The simulators and every other Python dependency come from `uv.lock`; `uv sync`
creates the environment. Sprite assets live in each simulator's own user data
directory and are installed once by hand (see docs/SETUP.md).
"""
from pathlib import Path
import fcntl
import hashlib
import importlib.metadata
import json
import os
import re
import shutil
import subprocess
import tomllib


from .storage import install_root as _install_root

SOURCE = Path(__file__).resolve().parents[2]
LOCK = SOURCE / 'uv.lock'


def install_root(repository=None):
    return _install_root(repository or SOURCE)


def local_root():
    # Shared run registry, packages and caches; never the Python environment.
    given = os.environ.get("JAXATARI_INSTALL_ROOT")
    return Path(given or install_root() / ".local/jaxatari").resolve()


def environment_python(lock=LOCK):
    """The interpreter of the environment for `lock`. Each lock has its own environment, so
    moving a pin on main leaves the runs and queued cells of earlier commits on theirs."""
    digest = hashlib.sha256(Path(lock).read_bytes()).hexdigest()[:12]
    return local_root() / 'environments' / digest / 'bin/python'


def ensure_environment(source):
    """Create the environment for the snapshot `source`'s `uv.lock` on first use, with the
    interpreter that `.venv` uses, and return its interpreter."""
    python = environment_python(Path(source) / 'uv.lock')
    if python.is_file():
        return python
    environment = python.parents[1]
    environment.parent.mkdir(parents=True, exist_ok=True)
    with (environment.parent / (environment.name + '.lock')).open('a') as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        if not python.is_file():
            uv = shutil.which('uv') or str(Path.home() / '.local/bin/uv')
            base = install_root() / '.venv/bin/python'
            interpreter = ['--python', str(base.resolve())] if base.is_file() else []
            subprocess.run([uv, 'sync', '--locked', '--project', str(source), *interpreter],
                           check=True, env=dict(os.environ, UV_PROJECT_ENVIRONMENT=str(environment)))
    return python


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


# The simulator a run names and the package that provides it. uv.lock says which
# upstream commit a name currently stands for, so a hotfix or release only moves the pin.
#
# When two pins count as identical, so that a name may move from one to the other.
# Compare only what can affect a run:
# - The games we use, their helper files, and the mods we evaluate with.
# - Shared code: environment.py, core.py, modification.py, rendering/, spaces.py.
# - The sprite pack. It is downloaded separately, so an identical commit doesn't guarantee
#   identical sprites. Donkey Kong's platforms are read from it.
# - JAX in our own lock, which must not change along with the pin.
# - wrappers.py: AtariWrapper runs our start NOOPs and sticky actions.
# Docs, detection and tests don't matter.
# If the diff is empty apart from irrelevant changes, move the name for everything. If one
# game that already has runs changed, only that game has a version boundary: moving the
# name would be wrong for it, so it needs a per-game exception, or the name must not move.
SIMULATORS = {'jaxtari-v1': 'jaxtari', 'jaxatari': 'jaxatari'}
# Kangaroo and Pong are the same game in both; Montezuma's sensor and the games added
# after jaxtari-v1 read jaxtari only.
V1_ONLY = ('kangaroo', 'pong', 'montezumarevenge', 'skiing', 'gravitar', 'venture',
           'bankheist', 'asteroids', 'enduro', 'breakout', 'phoenix')


def simulator(contract):
    """The simulator name of a contract; contracts without one predate jaxtari-v1."""
    game = contract['game']
    name = contract.get('simulator') or ('jaxtari-v1' if game in V1_ONLY else 'jaxatari')
    if name not in SIMULATORS or (game in V1_ONLY and name != 'jaxtari-v1'):
        raise ValueError(f'unsupported simulator for {game}: {name}')
    return name


def locked_simulators(lock=LOCK):
    """Simulator packages and the exact upstream commit the lock pins for each."""
    data = tomllib.loads(Path(lock).read_text())
    return {package['name']: package['source']['git'].rsplit('#', 1)[1]
            for package in data['package'] if package['name'] in SIMULATORS.values()}


def sprite_directory(package):
    """A simulator's own sprites; jaxtari would silently fall back to jaxatari's."""
    import platformdirs
    path = Path(platformdirs.user_data_dir(package)) / 'sprites'
    if not path.is_dir():
        raise RuntimeError(f'SPRITES NOT INSTALLED: run .venv/bin/python -m {package}.install_sprites')
    return path


def require_locked_environment(lock=LOCK):
    """Fail unless the running interpreter's packages are exactly the locked ones."""
    locked = locked_packages(lock)
    problems = []
    for distribution in importlib.metadata.distributions():
        name, version = _normal(distribution.metadata['Name']), distribution.version
        if version not in locked.get(name, ()):
            problems.append(f'{name}=={version}')
    for package, locked_commit in locked_simulators(lock).items():
        try:
            direct = json.loads(importlib.metadata.distribution(package).read_text('direct_url.json') or '{}')
            commit = direct.get('vcs_info', {}).get('commit_id')
        except importlib.metadata.PackageNotFoundError:
            commit = None
        if commit != locked_commit:
            problems.append(f'{package} commit {commit}')
    if problems:
        raise RuntimeError('Python environment differs from uv.lock (run `uv sync --locked`): '
                           + ', '.join(sorted(problems)))


def simulator_sources():
    """Installed simulator packages, used as paths the learner must not read."""
    import importlib.util
    return [Path(importlib.util.find_spec(package).origin) for package in SIMULATORS.values()]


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
