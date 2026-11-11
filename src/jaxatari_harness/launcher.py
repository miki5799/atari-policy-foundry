"""One source resolution and execution path for every supported new start."""
import json
from pathlib import Path
import subprocess
import sys

from . import storage
from .runtime_package import MANIFEST, available, select


def dispatch(repository, script, arguments, *, tag=None, reserved=None, python=None):
    """Enter an immutable runtime before interpreting research configuration."""
    repository = Path(repository).resolve()
    if (repository / MANIFEST).is_file():
        available(repository)
        if reserved is not None:
            row = json.loads((Path(reserved) / 'reservation.json').read_text())
            if Path(row['source_package']['path']).resolve() != repository:
                raise ValueError('Execution must use its reserved runtime')
        return False
    root = storage.install_root(repository)
    if reserved is not None:
        row = json.loads((Path(reserved) / 'reservation.json').read_text())
        if 'source_package' not in row:
            raise ValueError('Historical reservations are not adopted by the new launcher')
        source = Path(row['source_package']['path']).resolve()
        if not source.is_relative_to((root / '.local').resolve()):
            raise ValueError('Reserved source is outside this installation')
        available(source, commit=row['source_commit'])
    else:
        source, _ = select(root, tag)
    from .installation import framework_environment
    if reserved is not None: python = row['python']
    selected_python = Path(python).absolute() if python else root / '.local/jaxatari/venv/bin/python'
    if not selected_python.is_file():
        if python: raise ValueError('Selected Python unavailable')
        selected_python = Path(sys.executable)
    result = subprocess.run([str(selected_python), '-B', str(source / 'tools' / script), *arguments],
                            env=framework_environment(root, packaged=True))
    if result.returncode:
        raise SystemExit(result.returncode)
    return True


def _execute_directory(directory, *, backend=None, runtime=None, policy_factory=None,
                      identity_provider=None, evaluator=None):
    """Shared registered lifecycle; dependency injection is for synthetic checks."""
    from .preparation import load_reserved
    from .backends.factory import build_backend
    from .autonomous import AutonomousRun
    from .evaluation import SubprocessFinalEvaluator
    from .terminal import execute_registered
    from .installation import install_root, local_root
    directory = Path(directory).resolve()
    recipe, reservation = load_reserved(directory)
    p = recipe.as_dict()['profile']
    evaluator = evaluator or SubprocessFinalEvaluator(reservation['python'])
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
            [Path(__file__).resolve(), install_root()/'PROJECT_STATE.md', local_root()/'upstream/pyproject.toml'])
        run = AutonomousRun(directory, backend,
            reservation=reservation, runtime=runtime, policy_factory=policy_factory,
            identity_provider=identity_provider)
    result = execute_registered(recipe, run, reservation)
    protocol = recipe.as_dict().get('run', {}).get('evaluation')
    if (protocol and result.get('status') in ('completed', 'completed_with_limitations')
            and result.get('policy_status') != 'no_evaluable_policy'):
        from . import assessments
        evaluation = assessments.reserve(protocol, directory, reservation['run_id'] + '-evaluation',
                                         python=reservation['python'])
        assessments.execute(evaluation, evaluator=evaluator, identity_provider=identity_provider)
        storage.atomic_json(directory / 'evaluation-link.json', {'path': str(evaluation)})
    return result


def execute_directory(directory, **dependencies):
    from .operations import capacity, run_lease
    with run_lease(directory), capacity():
        return _execute_directory(directory, **dependencies)
