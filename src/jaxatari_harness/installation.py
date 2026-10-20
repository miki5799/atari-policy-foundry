"""Resolve the existing shared installation; never initialize a registry."""
from pathlib import Path
import subprocess
import os


from .storage import install_root as _install_root


def install_root(repository=None):
    return _install_root(repository or Path(__file__).resolve().parents[2])


def local_root():
    # Existing override concerns simulator/assets, never the run registry.
    return Path(os.environ.get("JAXATARI_INSTALL_ROOT", str(install_root() / ".local/jaxatari"))).resolve()
