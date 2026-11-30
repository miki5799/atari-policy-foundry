"""One source resolution and execution path for every supported new start."""
import json
from pathlib import Path
import subprocess
import sys

from . import storage
from .runtime_package import MANIFEST, available, select


def _without_commit(arguments):
    result = []
    items = iter(arguments)
    for item in items:
        if item == '--commit':
            next(items, None)
        elif item.startswith('--commit='):
            continue
        else:
            result.append(item)
            result.extend(items)
            break
    return result


def dispatch(repository, script, arguments, *, commit=None, reserved=None, python=None):
    """Enter an immutable runtime before interpreting research configuration."""
    repository = Path(repository).resolve()
    if (repository / MANIFEST).is_file():
        available(repository)
        return False
    root = storage.install_root(repository)
    if reserved is not None:
        row = json.loads((Path(reserved) / 'reservation.json').read_text())
        if 'source_package' not in row:
            raise ValueError('Historical reservations are not adopted by the new launcher')
    if reserved is not None and commit is None:
        # Default: the reserving snapshot. `--commit REF` executes with another revision;
        # `assessments._execute` then checks that it plays the same evaluation.
        source = Path(row['source_package']['path']).resolve()
        if not source.is_relative_to((root / '.local').resolve()):
            raise ValueError('Reserved source is outside this installation')
        available(source, commit=row['source_commit'])
    else:
        source, _ = select(root, commit, repository=repository)
    from .installation import framework_environment
    if reserved is not None and commit is None: python = row['python']
    selected_python = Path(python).absolute() if python else root / '.venv/bin/python'
    if not selected_python.is_file():
        if python: raise ValueError('Selected Python unavailable')
        selected_python = Path(sys.executable)
    result = subprocess.run([str(selected_python), '-B', str(source / 'tools' / script), *_without_commit(arguments)],
                            env=framework_environment(root, packaged=True))
    if result.returncode:
        raise SystemExit(result.returncode)
    return True


def _execute_directory(directory, *, backend=None, runtime=None, policy_factory=None,
                      identity_provider=None, resume=False):
    """Shared registered lifecycle; dependency injection is for synthetic checks."""
    from .preparation import load_reserved
    from .backends.factory import build_backend
    from .autonomous import AutonomousRun
    from .terminal import execute_registered
    from .installation import install_root, simulator_sources
    directory = Path(directory).resolve()
    recipe, reservation = load_reserved(directory, resume=resume)
    p = recipe.contract
    if identity_provider is None:
        from .identity import snapshot
        identity_provider = snapshot
    if p['controller'] == 'controlled-search':
        from .controllers.search import SearchRun
        from .controllers.search_generation import FreshCodexGenerator
        provider = identity_provider
        search_identity = lambda: {**provider(), 'source_commit': reservation['source_commit']}
        run = SearchRun(directory, backend or FreshCodexGenerator(p, reservation['generation_config']),
            reservation=reservation, identity_provider=search_identity,
            runtime=runtime, policy_factory=policy_factory)
    else:
        backend = backend or build_backend(recipe, reservation,
            [Path(__file__).resolve(), install_root()/'PROJECT_STATE.md', *simulator_sources()])
        if resume:
            from .preparation import qualified_source
            backend.resume = True
            resume = {'source_commit': qualified_source()[1]}
        run = AutonomousRun(directory, backend,
            reservation=reservation, runtime=runtime, policy_factory=policy_factory,
            identity_provider=identity_provider, resume=resume)
    # Evaluation is a separate, explicitly configured step (tools/evaluate.py).
    return execute_registered(recipe, run, reservation)


def execute_directory(directory, **dependencies):
    """Run a reserved run, or (`resume=True`) continue an interrupted radix run."""
    from .operations import capacity, run_lease
    with run_lease(directory), capacity():
        return _execute_directory(directory, **dependencies)
