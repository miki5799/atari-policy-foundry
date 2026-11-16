"""One source resolution and execution path for every supported new start."""
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import time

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
                      identity_provider=None):
    """Shared registered lifecycle; dependency injection is for synthetic checks."""
    from .preparation import load_reserved
    from .backends.factory import build_backend
    from .autonomous import AutonomousRun
    from .terminal import execute_registered
    from .installation import install_root, local_root
    directory = Path(directory).resolve()
    recipe, reservation = load_reserved(directory)
    if backend is None and runtime is None and policy_factory is None and identity_provider is None:
        from .dashboard import open_run_dashboard
        open_run_dashboard(reservation['run_id'], directory=directory)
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
            [Path(__file__).resolve(), install_root()/'PROJECT_STATE.md', local_root()/'upstream/pyproject.toml'])
        run = AutonomousRun(directory, backend,
            reservation=reservation, runtime=runtime, policy_factory=policy_factory,
            identity_provider=identity_provider)
    # Evaluation is a separate, explicitly configured step (tools/evaluate.py).
    return execute_registered(recipe, run, reservation)


def execute_directory(directory, **dependencies):
    from .operations import capacity, run_lease
    with run_lease(directory), capacity():
        return _execute_directory(directory, **dependencies)


def _now_iso():
    return datetime.now(timezone.utc).isoformat()


def parse_start_at(value):
    """Parse an ISO-8601 start timestamp into UTC."""
    text = value.strip()
    if text.endswith('Z'):
        text = text[:-1] + '+00:00'
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        local_tz = datetime.now().astimezone().tzinfo
        parsed = parsed.replace(tzinfo=local_tz)
    return parsed.astimezone(timezone.utc)


def _pid_alive(pid):
    if type(pid) is not int or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def _write_launch_state(directory, payload):
    storage.atomic_json(Path(directory) / 'launch-state.json', payload)


def _read_json_optional(path):
    path = Path(path)
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def launch_background(directory, *, start_at=None, repository=None):
    """Spawn an independent local worker to execute a reserved run directory."""
    directory = Path(directory).resolve()
    reservation = json.loads((directory / 'reservation.json').read_text())
    if (directory / 'capsule').exists() or (directory / 'private').exists():
        raise ValueError('run already started; no implicit retry or resume')
    start_dt = parse_start_at(start_at) if start_at else None
    start_iso = start_dt.isoformat() if start_dt is not None else None
    is_scheduled = start_dt is not None and start_dt > datetime.now(timezone.utc)
    log_path = directory / 'launcher.log'
    state = {
        'schema': 'jaxatari-launch-state-v1',
        'run_id': reservation['run_id'],
        'directory': str(directory),
        'log_path': str(log_path),
        'mode': 'background',
        'state': 'scheduled' if is_scheduled else 'starting',
        'scheduled_start_at': start_iso,
        'created_at': _now_iso(),
        'pid': None,
    }
    _write_launch_state(directory, state)
    tool_root = Path(repository).resolve() if repository is not None else Path(__file__).resolve().parents[2]
    command = [sys.executable, '-B', str(tool_root / 'tools/run.py'), 'execute', str(directory)]
    if start_iso is not None:
        command.extend(['--start-at', start_iso])
    with log_path.open('a', encoding='utf-8') as log_handle:
        child = subprocess.Popen(
            command,
            cwd=str(tool_root),
            env=os.environ.copy(),
            stdin=subprocess.DEVNULL,
            stdout=log_handle,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    state['pid'] = child.pid
    _write_launch_state(directory, state)
    return state


def execute_with_schedule(directory, *, start_at=None):
    """Wait until optional start_at, then run the standard registered lifecycle."""
    directory = Path(directory).resolve()
    existing = _read_json_optional(directory / 'launch-state.json')
    reservation = _read_json_optional(directory / 'reservation.json')
    run_id = reservation.get('run_id') or existing.get('run_id') or directory.name
    log_path = existing.get('log_path') or str(directory / 'launcher.log')
    start_dt = parse_start_at(start_at) if start_at else None
    start_iso = start_dt.isoformat() if start_dt is not None else existing.get('scheduled_start_at')
    state = {
        'schema': 'jaxatari-launch-state-v1',
        'run_id': run_id,
        'directory': str(directory),
        'log_path': log_path,
        'mode': existing.get('mode', 'foreground'),
        'state': 'scheduled',
        'scheduled_start_at': start_iso,
        'created_at': existing.get('created_at') or _now_iso(),
        'pid': os.getpid(),
    }
    if start_dt is not None:
        while True:
            remaining = (start_dt - datetime.now(timezone.utc)).total_seconds()
            if remaining <= 0:
                break
            _write_launch_state(directory, state)
            time.sleep(min(remaining, 1.0))
    state.update({'state': 'running', 'started_at': _now_iso(), 'pid': os.getpid()})
    _write_launch_state(directory, state)
    succeeded = False
    error_info = None
    try:
        result = execute_directory(directory)
        succeeded = True
        return result
    except BaseException as error:
        error_info = {'error_type': type(error).__name__, 'message': str(error)[:500]}
        raise
    finally:
        state.update({
            'state': 'finished',
            'finished_at': _now_iso(),
            'succeeded': succeeded,
        })
        if error_info is not None:
            state['error'] = error_info
        _write_launch_state(directory, state)


def resolve_run_directory(target, *, repository=None):
    """Resolve a run directory from a path or authoritative run_id in .runs/index.json."""
    candidate = Path(target)
    if candidate.is_dir():
        return candidate.resolve()
    root = storage.install_root(repository)
    index = json.loads((root / '.runs/index.json').read_text())
    matches = [row for row in index.get('records', []) if isinstance(row, dict) and row.get('run_id') == target]
    if len(matches) != 1 or not matches[0].get('current_path'):
        raise ValueError(f'Run directory not found for {target}')
    resolved = Path(matches[0]['current_path']).resolve()
    if not resolved.is_dir():
        raise ValueError(f'Catalog path missing for {target}: {resolved}')
    return resolved


def _execution_locked(directory):
    lock_path = Path(directory) / '.execution.lock'
    if not lock_path.exists():
        return False
    with lock_path.open('a+') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
        else:
            fcntl.flock(lock, fcntl.LOCK_UN)
            return False


def run_status(directory):
    """Report run lifecycle state: scheduled, running, finished, or reserved."""
    directory = Path(directory).resolve()
    reservation = _read_json_optional(directory / 'reservation.json')
    launch_state = _read_json_optional(directory / 'launch-state.json')
    terminal = _read_json_optional(directory / 'terminal-report.json')
    private_status = _read_json_optional(directory / 'private/status.json')
    run_id = reservation.get('run_id') or launch_state.get('run_id') or directory.name
    log_path = launch_state.get('log_path') or (str(directory / 'launcher.log') if (directory / 'launcher.log').is_file() else None)
    locked = _execution_locked(directory)
    if terminal:
        state = 'finished'
    elif locked or (launch_state.get('state') == 'running' and _pid_alive(launch_state.get('pid'))):
        state = 'running'
    elif launch_state.get('state') in ('scheduled', 'starting') and _pid_alive(launch_state.get('pid')):
        state = 'scheduled'
    elif launch_state.get('state') == 'finished':
        state = 'finished'
    else:
        state = 'reserved'
    return {
        'run_id': run_id,
        'directory': str(directory),
        'log_path': log_path,
        'state': state,
        'scheduled_start_at': launch_state.get('scheduled_start_at'),
        'pid': launch_state.get('pid'),
        'learner_state': private_status.get('state'),
        'lifecycle_status': (terminal.get('lifecycle') or {}).get('status') if terminal else None,
        'scientific_status': (terminal.get('scientific_result') or {}).get('recorded_status') if terminal else None,
    }
