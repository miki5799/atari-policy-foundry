"""Resolve the existing shared installation; never initialize a registry."""
from pathlib import Path
import os


from .storage import install_root as _install_root


def install_root(repository=None):
    return _install_root(repository or Path(__file__).resolve().parents[2])


def local_root():
    # Existing override concerns simulator/assets, never the run registry.
    return Path(os.environ.get("JAXATARI_INSTALL_ROOT", str(install_root() / ".local/jaxatari"))).resolve()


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
