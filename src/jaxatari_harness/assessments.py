"""Independent evaluations of immutable policies on fixed reserved panels.

No learner, study membership, parent metadata edits, or silent seed replacement.
An immutable panel is reserved once; execution attempts against that panel are
tracked explicitly and never advance the seed cursor.
"""
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import shutil
import sys
import tempfile
import time

from . import storage, run_metadata
from .configuration import digest, startup_protocol, validate_evaluation
from .installation import SIMULATORS, simulator
from .preparation import qualified_source, _package_identity
from .recipes import ResolvedRecipe, canonical
from .scoring import start_conditions


def _now():
    return datetime.now(timezone.utc).isoformat()


def _read(path):
    return json.loads(Path(path).read_text())


def _sha(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def _policy(run):
    from .policies import verify_frozen_policy
    run = Path(run).resolve()
    original = _read(run / 'recipe.json')
    if original.get('schema_version') != 3:
        raise ValueError('only policies frozen under the current run contract can be evaluated')
    freeze = _read(run / 'private/frozen/freeze.json')
    manifest = freeze['policy_manifest']
    frozen = run / 'private/frozen'
    if digest(original) != freeze['recipe_sha256'] or not verify_frozen_policy(frozen, manifest):
        raise ValueError('parent recipe or frozen policy changed')
    policy = frozen / 'policy.py'
    if _sha(policy) != freeze['policy_sha256']:
        raise ValueError('parent policy changed')
    return original, policy, freeze['policy_sha256']


def learner_outcome(run):
    """The outcome class of the learner run that froze the evaluated policy
    (`autonomous.frozen_outcome_class`); None for freezes without completion records."""
    from .autonomous import frozen_outcome_class
    return frozen_outcome_class(_read(Path(run) / 'private/frozen/freeze.json'))


DIAGNOSTIC_OUTCOMES = ('failed', 'budget_stop')


def official_score(result):
    """The analysis-time inclusion rule: the primary mean of a complete held-out panel whose
    learner run neither failed nor timed out; None otherwise. Policies frozen after a failure
    (`learner_outcome: failed`) or wall timeout (`learner_outcome: budget_stop`) are still
    evaluated, but marked `diagnostic_only` unless an analysis explicitly opts them in."""
    if result.get('learner_outcome') in DIAGNOSTIC_OUTCOMES or not result.get('held_out'):
        return None
    return result['scoring']['primary_mean']


def reserve(config, run, evaluation_id, *, python):
    config = validate_evaluation(config)
    root, commit = qualified_source()
    run = Path(run).resolve()
    if not run.is_relative_to((root / '.runs').resolve()):
        raise ValueError('parent must be retained in this installation')
    original, policy, policy_hash = _policy(run)
    outcome = learner_outcome(run)
    if outcome in DIAGNOSTIC_OUTCOMES:
        label = 'timed out' if outcome == 'budget_stop' else 'failed'
        print(f'note: the learner run {label}; this evaluation is diagnostic only (learner_outcome: {outcome}) '
              'and excluded from official comparisons', file=sys.stderr)
    from .identity import snapshot
    identity = snapshot()  # the evaluator environment must match uv.lock
    python = Path(python).absolute()
    if python != Path(sys.executable).absolute():
        raise ValueError('selected evaluator Python differs from the checked interpreter')
    contract = deepcopy(original['contract'])
    game = contract['game']
    if config.get('game', game) != game:
        raise ValueError(f"evaluation config is written for {config['game']}, not {game}")
    # The simulator the parent learned with, unless the evaluation names the other one.
    contract['simulator'] = config.get('simulator') or simulator(contract)
    contract.pop('upstream_commit', None)
    package = SIMULATORS[simulator(contract)]
    # Always the current start protocol, keeping the parent's NOOP choice unless
    # the evaluation names one; the contract records which protocol ran.
    inherited = 'none' if contract['startup']['noop_native_frames'] is None else 'noops'
    contract['startup'] = startup_protocol(game, config.get('startup', inherited))
    if config.get('mods'):
        if game not in import_module(package + '.core').MOD_MODULES:
            raise ValueError('unsupported game for mods: ' + game)
        contract['mods'] = list(config['mods'])
    directory = storage.run_path(game, evaluation_id, root)
    with storage.starts_lock(root):
        storage.require_new_run_id(game, evaluation_id, root)
        if directory.exists():
            raise ValueError('evaluation directory already exists')
        registry = _read(root / '.local/jaxatari/run-registry.json')
        kind, count = next(iter(config['starts'].items()))
        if kind == 'fresh':
            seeds = list(storage.take_seeds(registry, count))
        elif kind == 'panel':
            if any(s >= registry.get('next_seed', 0) for s in count):
                raise ValueError('shared evaluation panel seeds must already be allocated in the registry')
            seeds = list(count)
        else:
            seeds = contract['panels'].get('train', [])[:count]
            if len(seeds) != count:
                raise ValueError('diagnostic episode count exceeds reusable parent starts')
        if 'sticky' in config: contract['sticky_probability'] = config['sticky']
        frame_limit = config.get('frames', config.get('cap_frames'))
        contract.update(final_panel_size=len(seeds), final_max_decisions=frame_limit // contract['action_repeat'],
                        final_timeout_seconds=7200, evaluation_contract=config)
        recipe = {'schema_version': 3, 'contract': contract}
        record = {'run_id': evaluation_id, 'game': game, 'path': str(directory),
            'kind': 'evaluation', 'status': 'reserved', 'source_commit': commit,
            'source_package': _package_identity(),
            'parent': str(run), 'policy_path': str(policy), 'policy_sha256': policy_hash,
            'parent_recipe_sha256': digest(original), 'recipe_sha256': digest(recipe),
            'config_sha256': digest(config), 'evaluation_seeds': seeds,
            'python': str(python), 'python_target': str(python.resolve()), 'python_sha256': _sha(python),
            'runtime_sha256': digest(identity)}
        registry['runs'][evaluation_id] = record
        storage.atomic_json(root / '.local/jaxatari/run-registry.json', registry)
        # Any failure after allocation retains the claim, including zero-frame failures.
        directory.mkdir(parents=True, exist_ok=False)
        for name, value in {'evaluation': config, 'reservation': record, 'recipe': recipe}.items():
            storage.atomic_json(directory / (name + '.json'), value)
        storage.atomic_json(directory / 'private/runtime-before.json', identity)
        storage.atomic_json(directory / 'private/status.json', {'state': 'reserved'})
        run_metadata.register_evaluation(recipe, record, directory, state='reserved', repository=root)
    return directory


def incomplete(root=None):
    """Evaluations without an official full-panel score: failed, interrupted or still running
    attempts and panels scored `completed_with_limitations` (no primary mean). Each is retried on
    its reserved seeds, policy and configuration by `tools/evaluate.py execute DIRECTORY`; a
    subset mean is never promoted."""
    root = Path(root) if root is not None else storage.install_root()
    rows = []
    for path in sorted((root / '.runs').glob('*/*/reservation.json')):
        record = _read(path)
        if record.get('kind') != 'evaluation':
            continue
        directory = path.parent
        status = _read(directory / 'private/status.json') if (directory / 'private/status.json').is_file() else {}
        result = _read(directory / 'private/result.json') if (directory / 'private/result.json').is_file() else {}
        scoring = result.get('scoring', {})
        if status.get('state') == 'completed' and (scoring.get('primary_mean') is not None or not result.get('held_out')):
            continue
        attempts = _read(directory / 'private/attempts.json') if (directory / 'private/attempts.json').is_file() else []
        runner = next((a['remote'].get('runner') for a in reversed(attempts) if isinstance(a.get('remote'), dict)), None)
        if runner is None and (directory / 'private/remote.json').is_file():
            runner = _read(directory / 'private/remote.json').get('runner')
        rows.append({'run_id': record['run_id'], 'directory': str(directory), 'state': status.get('state'),
                     'valid_n': scoring.get('valid_n'), 'panel_size': len(record['evaluation_seeds']),
                     'attempts': len(attempts), 'error': status.get('message'),
                     'retry': 'tools/evaluate.py execute ' + str(directory) + (' --remote ' + runner if runner else '')})
    return rows


def _archive_prior_attempt(directory, attempts, keep_remote=False):
    """Preserve any existing top-level episode/result files under attempts/ before a retry;
    `keep_remote` leaves the remote job in place for the retry to reattach to."""
    prev_num = max(1, len(attempts))
    prev_id = f'attempt-{prev_num:02d}'
    prev_dir = directory / 'attempts' / prev_id
    prev_dir.mkdir(parents=True, exist_ok=True)
    episodes = directory / 'episodes'
    if episodes.exists():
        target = prev_dir / 'episodes'
        if target.exists():
            shutil.rmtree(episodes)
        else:
            shutil.move(str(episodes), str(target))
    for name in ('result.json', 'status.json', 'remote.json'):
        src = directory / 'private' / name
        if src.is_file() and not (prev_dir / name).exists():
            shutil.copy2(src, prev_dir / name)
    if (directory / 'private/remote.json').is_file() and not keep_remote:
        (directory / 'private/remote.json').unlink()
    if not attempts:
        prev_status = _read(directory / 'private/status.json')
        attempts.append({
            'attempt': 1, 'attempt_id': prev_id,
            'state': prev_status.get('state', 'failed'),
            'archived_from_top_level': True,
            'path': str(prev_dir),
        })


def _execute(directory, *, evaluator=None, identity_provider=None, rerun=False):
    from .remote import DispatchedRemote
    directory = Path(directory).absolute()
    root, commit = qualified_source()
    record = _read(directory / 'reservation.json')
    # Any package may execute a reservation: the evaluation is fixed by the simulator
    # and the frozen inputs checked below. The reserving record stays as it is; each
    # attempt records what executed it.
    same_package = record['source_package'] == _package_identity()
    executed_with = {'source_commit': commit, **_package_identity()}
    if directory != storage.run_path(record['game'], record['run_id'], root):
        raise ValueError('evaluation owner changed')
    config, recipe = (_read(directory / (name + '.json')) for name in ('evaluation', 'recipe'))
    runtime = _read(directory / 'private/runtime-before.json')
    simulator(recipe['contract'])  # refuses a simulator this package does not know
    if (digest(config) != record['config_sha256'] or digest(recipe) != record['recipe_sha256']
            or digest(runtime) != record['runtime_sha256']):
        raise ValueError('evaluation inputs changed')
    if same_package:
        if (_sha(record['python']) != record['python_sha256']
                or str(Path(record['python']).resolve()) != record['python_target']):
            raise ValueError('evaluation inputs changed')
        evaluator_python = record['python']
    else:
        # Another package plays with its own locked interpreter; the attempt records it.
        evaluator_python = str(Path(sys.executable).absolute())
        executed_with['python'] = evaluator_python
        executed_with['python_sha256'] = _sha(evaluator_python)
    original, policy, policy_hash = _policy(record['parent'])
    if (digest(original) != record['parent_recipe_sha256'] or str(policy) != record['policy_path']
            or policy_hash != record['policy_sha256']):
        raise ValueError('selected parent policy changed')
    from .identity import snapshot
    identity_provider = identity_provider or snapshot
    identity = identity_provider()  # the executing environment must match its own uv.lock
    if same_package and identity != runtime:
        raise ValueError('reserved evaluator environment changed')
    attempts_path = directory / 'private/attempts.json'
    with storage.starts_lock(root):
        registry = _read(root / '.local/jaxatari/run-registry.json')
        registered = registry['runs'].get(record['run_id'])
        if not isinstance(registered, dict) or {**registered, 'status': 'reserved'} != {**record, 'status': 'reserved'}:
            raise ValueError('evaluation already attempted or registry binding changed')
        status = _read(directory / 'private/status.json')
        attempts = _read(attempts_path) if attempts_path.is_file() else []
        prior_completed = status.get('state') == 'completed' and (directory / 'private/result.json').is_file()
        if prior_completed and not rerun:
            raise ValueError('evaluation already attempted; pass --rerun for a reproducibility attempt')
        resuming_dispatched = (
            not prior_completed and bool(attempts)
            and attempts[-1].get('state') in ('dispatched', 'evaluating')
            and (directory / 'private/remote.json').is_file()
            and not (directory / 'episodes').exists()
        )
        if resuming_dispatched:
            attempt_entry = attempts[-1]
            attempt_entry['state'] = 'evaluating'
            # A job dispatched before provenance was recorded is not attributed to the package that reattaches.
            attempt_entry.setdefault('executed_with', 'unknown')
            attempt_dir = Path(attempt_entry['path'])
        else:
            if attempts and attempts[-1].get('state') in ('evaluating', 'dispatched'):
                attempts[-1].update(state='interrupted', finished_at=_now())
            # A failed attempt whose remote job was dispatched retries that job: the evaluator
            # downloads it when it succeeded (a dropped connection lost only the download) and
            # dispatches a new one otherwise.
            reattach = (not prior_completed and bool(attempts) and attempts[-1].get('state') == 'failed'
                        and not (directory / 'episodes').exists())
            if not prior_completed and (status.get('state') != 'reserved' or (directory / 'episodes').exists()):
                _archive_prior_attempt(directory, attempts, keep_remote=reattach)
            if prior_completed and (directory / 'private/remote.json').is_file():
                # A rerun must not reattach to the completed attempt's job; that attempt keeps the record.
                kept = Path(attempts[-1]['path']) / 'remote.json' if attempts else None
                if kept is not None and not kept.is_file():
                    shutil.move(directory / 'private/remote.json', kept)
                else:
                    (directory / 'private/remote.json').unlink()
            attempt_num = len(attempts) + 1
            attempt_id = f'attempt-{attempt_num:02d}'
            attempt_dir = directory / 'attempts' / attempt_id
            attempt_dir.mkdir(parents=True, exist_ok=True)
            attempt_entry = {
                'attempt': attempt_num, 'attempt_id': attempt_id,
                'started_at': _now(), 'state': 'evaluating',
                'reproducibility_rerun': bool(prior_completed),
                'executed_with': executed_with,
                'path': str(attempt_dir),
            }
            attempts.append(attempt_entry)
        if registered.get('status') != 'consumed':
            registry['runs'][record['run_id']]['status'] = 'consumed'
            storage.atomic_json(root / '.local/jaxatari/run-registry.json', registry)
        storage.atomic_json(attempts_path, attempts)
        if not prior_completed:
            storage.atomic_json(directory / 'private/status.json', {
                'state': 'evaluating', 'attempt': attempt_entry['attempt'],
                'attempt_id': attempt_entry['attempt_id'],
            })
    target_episodes = (attempt_dir / 'episodes') if prior_completed else (directory / 'episodes')
    try:
        from .execution import FrozenPolicy
        from .evaluation import SubprocessFinalEvaluator
        evaluator = evaluator or SubprocessFinalEvaluator(evaluator_python)
        result = evaluator.evaluate(ResolvedRecipe(canonical(recipe)),
            FrozenPolicy(str(policy), policy_hash, recipe['contract']['policy_format']),
            record['evaluation_seeds'], target_episodes)
        if identity_provider() != identity or _sha(policy) != policy_hash:
            raise ValueError('policy or evaluator environment changed during evaluation')
        held_out = ('fresh' in config['starts']) or ('panel' in config['starts'])
        result['held_out'] = held_out
        if not held_out:
            result['scoring']['primary_mean'] = None
            result['scoring'].pop('checkpoint_means', None)
        outcome = learner_outcome(record['parent'])
        result.update(starts=start_conditions(recipe['contract'], record['evaluation_seeds']),
                      policy_sha256=policy_hash, learner_outcome=outcome,
                      diagnostic_only=outcome in DIAGNOSTIC_OUTCOMES,
                      attempt=attempt_entry['attempt'], attempt_id=attempt_entry['attempt_id'])
        state = result.get('status', 'completed')
        storage.atomic_json(attempt_dir / 'result.json', result)
        if (directory / 'private/remote.json').is_file():
            shutil.copy2(directory / 'private/remote.json', attempt_dir / 'remote.json')
        attempt_entry.update(
            state=state, finished_at=_now(),
            valid_n=result['scoring']['valid_n'],
            primary_mean=result['scoring']['primary_mean'],
            result_path=str(attempt_dir / 'result.json'),
            episodes_path=str(target_episodes),
        )
        if prior_completed:
            reported = _read(directory / 'private/result.json')
            attempt_entry['matches_reported_primary_mean'] = (
                result['scoring']['primary_mean'] == reported['scoring']['primary_mean']
            )
            storage.atomic_json(attempts_path, attempts)
            return result
        storage.atomic_json(directory / 'private/result.json', result)
        storage.atomic_json(directory / 'private/status.json', {
            'state': state, 'attempt': attempt_entry['attempt'], 'attempt_id': attempt_entry['attempt_id'],
        })
        storage.atomic_json(attempts_path, attempts)
    except DispatchedRemote as dispatched:
        attempt_entry.update(state='dispatched', remote=dispatched.remote_info)
        storage.atomic_json(attempts_path, attempts)
        if not prior_completed:
            storage.atomic_json(directory / 'private/status.json', {
                'state': 'evaluating', 'attempt': attempt_entry['attempt'],
                'attempt_id': attempt_entry['attempt_id'], 'remote': dispatched.remote_info,
            })
        return {'status': 'dispatched', 'run_id': record['run_id'],
                'attempt': attempt_entry['attempt'], 'attempt_id': attempt_entry['attempt_id'],
                'remote': dispatched.remote_info}
    except BaseException as error:
        attempt_entry.update(state='failed', finished_at=_now(),
                             error=type(error).__name__, message=str(error))
        storage.atomic_json(attempts_path, attempts)
        if not prior_completed:
            storage.atomic_json(directory / 'private/status.json', {
                'state': 'failed', 'attempt': attempt_entry['attempt'],
                'attempt_id': attempt_entry['attempt_id'],
                'error': type(error).__name__, 'message': str(error),
            })
            try:
                run_metadata.register_evaluation(recipe, record, directory, state='failed', repository=root)
            except BaseException as reporting_error:
                error.add_note('Evaluation reporting also failed: ' + str(reporting_error)[:300])
        raise
    from . import maintenance
    from .terminal import _error
    report = {'schema': 'jaxatari-core-terminal-report-v2', 'run_id': record['run_id'],
              'scientific_result': {'returned': True, 'recorded_status': state},
              'metadata': {'status': 'pending'},
              'compression': {'status': 'not_started'}, 'upload': {'status': 'not_started'},
              'maintenance': maintenance.initial(lifecycle_succeeded=True, closed=True, result={'status': state}),
              'errors': []}
    try:
        run_metadata.register_evaluation(recipe, record, directory, state=state, result=result, repository=root)
        report['metadata'] = {'status': 'completed'}
    except Exception as error:
        report['metadata'] = {'status': 'failed'}
        report['errors'].append(_error('metadata', error))
    report['reporting_status'] = 'failed' if report['errors'] else 'completed'
    storage.atomic_json(directory / 'terminal-report.json', report)
    return result


def execute(directory, *, remote=None, detach=False, rerun=False, evaluator=None, identity_provider=None):
    """`remote` names a remote runner (`ubuntu-24.04`, `macos-15`, or `colab`) that plays the episodes."""
    if rerun and detach:
        # A later --rerun would start another attempt rather than collect the detached one.
        raise ValueError('a reproducibility rerun cannot be detached; watch it to the end')
    from contextlib import nullcontext
    from .operations import run_lease, capacity
    from .preparation import REPOSITORY
    from .runtime_package import MANIFEST
    if evaluator is None and identity_provider is None and not (REPOSITORY / MANIFEST).is_file():
        record = _read(Path(directory) / 'reservation.json')
        pkg = Path(record['source_package']['path']).resolve()
        from .installation import framework_environment
        cmd = [record['python'], '-B', str(pkg / 'tools/evaluate.py'), 'execute', str(Path(directory).resolve())]
        if remote:
            cmd += ['--remote', remote]
        if detach:
            cmd.append('--detach')
        if rerun:
            cmd.append('--rerun')
        out = subprocess.check_output(cmd, env=framework_environment(storage.install_root(), packaged=True), text=True)
        return json.loads(out[out.find('{'):])
    if remote:
        from .remote import remote_evaluator
        evaluator = remote_evaluator(remote, detach=detach)
    with run_lease(directory), (nullcontext() if remote else capacity()):
        return _execute(directory, evaluator=evaluator, identity_provider=identity_provider, rerun=rerun)


DEFAULT_QUEUE_PATH = '.runs/_control/evaluation-queue.json'


def _queue_file(status_file=None):
    return Path(status_file).resolve() if status_file else (storage.install_root() / DEFAULT_QUEUE_PATH).resolve()


from contextlib import contextmanager
import fcntl
import os
import signal
import subprocess


@contextmanager
def _queue_lock(path):
    path = Path(path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = path.with_name(path.name + '.lock')
    with lock_path.open('a+') as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def _lease_held(directory):
    lock_file = Path(directory) / '.execution.lock'
    if not lock_file.is_file():
        return False
    with lock_file.open('a+') as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            fcntl.flock(handle, fcntl.LOCK_UN)
            return False
        except BlockingIOError:
            return True


def _local_slot_free():
    """Return True when at least one local run slot is free (no active learner/evaluation)."""
    root = storage.install_root() / '.local/jaxatari'
    path = root / 'operations.json'
    settings = json.loads(path.read_text()) if path.is_file() else {}
    count = settings.get('max_parallel_runs', 1)
    for i in range(max(1, count)):
        slot = root / f'run-slot-{i}.lock'
        slot.parent.mkdir(parents=True, exist_ok=True)
        with slot.open('a+') as handle:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                fcntl.flock(handle, fcntl.LOCK_UN)
                return True
            except BlockingIOError:
                continue
    return False


def _claim_age(item):
    claimed_at = item.get('claimed_at')
    return (datetime.now(timezone.utc) - datetime.fromisoformat(claimed_at)).total_seconds() if claimed_at else 999


def _sync_queue_state(queue_path, directories=(), *, remote=None, max_parallel=None,
                      local_window=None, max_local=None):
    """Synchronize the persistent queue file with disk state under `_queue_lock`."""
    existing = _read(queue_path) if queue_path.is_file() else {}
    items_by_dir = {}
    for row in existing.get('items', []):
        items_by_dir[str(Path(row['directory']).resolve())] = dict(row)
    for section, state_name in (('completed', 'completed'), ('active', 'active'), ('pending', 'pending')):
        for entry in existing.get(section, []):
            d_str = str(Path(entry['directory'] if isinstance(entry, dict) else entry).resolve())
            items_by_dir.setdefault(d_str, {'directory': d_str, 'run_id': Path(d_str).name, 'state': state_name})
    for d in directories:
        d_path = Path(d).resolve()
        d_str = str(d_path)
        items_by_dir.setdefault(d_str, {'directory': d_str, 'run_id': d_path.name, 'state': 'pending'})
    for d_str, item in items_by_dir.items():
        d_path = Path(d_str)
        status = _read(d_path / 'private/status.json') if (d_path / 'private/status.json').is_file() else {}
        st = status.get('state')
        if st == 'completed' and (d_path / 'private/result.json').is_file():
            res = _read(d_path / 'private/result.json')
            item.update(state='completed', primary_mean=res['scoring']['primary_mean'],
                        host=(res.get('host') or {}).get('provider', 'local'))
        elif _lease_held(d_path):
            item.update(state='active', worker=item.get('worker') or 'local')
        elif st == 'evaluating' and (d_path / 'private/remote.json').is_file() and not (d_path / 'episodes').exists():
            rem = _read(d_path / 'private/remote.json')
            if rem.get('provider') != 'colab':
                item.update(state='active', worker=rem.get('provider', 'github-actions') + ':' + rem.get('runner', ''),
                            remote=rem)
            elif item.get('state') == 'active' and _claim_age(item) > 120:
                # No process watches this Colab session any more; executing again reattaches to it.
                item.update(state='pending', worker=None)
        elif item.get('state') == 'active' and st == 'failed' and _claim_age(item) > 120:
            # Its process ended without the queue seeing it (the queue restarted): try again.
            item.update(state='pending', worker=None)
        elif item.get('state') == 'active' and st in ('reserved', None):
            # Keep a freshly claimed slot active for up to 120s while its worker initializes.
            if _claim_age(item) > 120:
                item.update(state='pending', worker=None)
    items = list(items_by_dir.values())
    summary = {
        'updated_at': _now(),
        'remote': remote if remote is not None else existing.get('remote'),
        'max_parallel': max_parallel if max_parallel is not None else existing.get('max_parallel', 4),
        'local_window': local_window if local_window is not None else existing.get('local_window'),
        'max_local': max_local if max_local is not None else existing.get('max_local', 1),
        'items': items,
        'completed': [{'directory': i['directory'], 'run_id': i['run_id'],
                       'primary_mean': i.get('primary_mean'), 'worker': i.get('worker') or i.get('host')}
                      for i in items if i.get('state') == 'completed'],
        'active': [{'directory': i['directory'], 'run_id': i['run_id'],
                    'worker': i.get('worker'), 'remote': i.get('remote')}
                   for i in items if i.get('state') == 'active'],
        'pending': [i['directory'] for i in items if i.get('state') == 'pending'],
        'failed': [{'directory': i['directory'], 'run_id': i['run_id'], 'error': i.get('error')}
                   for i in items if i.get('state') == 'failed'],
    }
    storage.atomic_json(queue_path, summary)
    return summary


def enqueue(directories, *, status_file=None, retry_failed=False):
    """Add reserved evaluation directories to the persistent shared queue."""
    queue_path = _queue_file(status_file)
    with _queue_lock(queue_path):
        state = _sync_queue_state(queue_path, directories)
        if retry_failed:
            for item in state['items']:
                if item.get('state') == 'failed':
                    item.update(state='pending', error=None, worker=None)
            storage.atomic_json(queue_path, state)
            state = _sync_queue_state(queue_path)
        return state


def _game(directory):
    path = Path(directory) / 'reservation.json'
    return _read(path).get('game') if path.is_file() else None


def expected_seconds(game, recent=10):
    """Median duration of the game's last completed evaluation attempts, or None without any."""
    rows = []
    for path in (storage.install_root() / '.runs' / str(game)).glob('*-eval/private/attempts.json'):
        for row in _read(path):
            if row.get('state') == 'completed' and row.get('finished_at'):
                rows.append((row['finished_at'], (datetime.fromisoformat(row['finished_at'])
                                                   - datetime.fromisoformat(row['started_at'])).total_seconds()))
    durations = sorted(seconds for _, seconds in sorted(rows)[-recent:])
    return durations[len(durations) // 2] if durations else None


def claim_next(*, worker='local', status_file=None, fastest_first=False):
    """Atomically claim the next pending evaluation from the shared queue (held games are skipped).

    `fastest_first` orders by the game's recent evaluation durations (unknown games last)."""
    from .configuration import HELD_GAMES
    queue_path = _queue_file(status_file)
    with _queue_lock(queue_path):
        state = _sync_queue_state(queue_path)
        items = state['items']
        if fastest_first:
            expected = {g: expected_seconds(g) for g in {_game(i['directory']) for i in items
                                                          if i.get('state') == 'pending'}}
            items = sorted(items, key=lambda i: expected.get(_game(i['directory'])) or float('inf'))
        for item in items:
            if item.get('state') == 'pending' and _game(item['directory']) in HELD_GAMES:
                item.update(state='held')
                continue
            if item.get('state') == 'pending' and not _lease_held(item['directory']):
                item.update(state='active', worker=worker, claimed_at=_now())
                storage.atomic_json(queue_path, state)
                _sync_queue_state(queue_path)
                return Path(item['directory'])
        storage.atomic_json(queue_path, state)
        return None


def _mark_queue_item(queue_path, directory, **fields):
    d_str = str(Path(directory).resolve())
    with _queue_lock(queue_path):
        state = _sync_queue_state(queue_path)
        for item in state['items']:
            if item['directory'] == d_str:
                item.update(**fields)
        storage.atomic_json(queue_path, state)
        return _sync_queue_state(queue_path)


def _in_local_window(window):
    if not window:
        return True
    start_str, end_str = window.split('-', 1)
    sh, sm = map(int, start_str.split(':'))
    eh, em = map(int, end_str.split(':'))
    now = datetime.now().time()
    start_m, end_m, now_m = sh * 60 + sm, eh * 60 + em, now.hour * 60 + now.minute
    return (start_m <= now_m < end_m) if start_m <= end_m else (now_m >= start_m or now_m < end_m)


def pull(*, remote=None, local_window=None, batch=False, status_file=None):
    """Triggered worker: dynamically claim and execute one (or a window batch of) evaluations."""
    queue_path = _queue_file(status_file)
    worker = f'remote:{remote}' if remote else 'local'
    ran = []
    while True:
        if not remote and local_window and not _in_local_window(local_window):
            break
        if not remote and not _local_slot_free():
            break
        target = claim_next(worker=worker, status_file=queue_path)
        if target is None:
            break
        try:
            res = execute(target, remote=remote)
            _mark_queue_item(queue_path, target,
                             state='completed' if res.get('status') == 'completed' else 'failed',
                             finished_at=_now())
            ran.append({'directory': str(target), 'run_id': target.name, 'status': res.get('status'),
                        'primary_mean': res.get('scoring', {}).get('primary_mean')})
        except Exception as exc:
            _mark_queue_item(queue_path, target, state='failed', error=str(exc), finished_at=_now())
            ran.append({'directory': str(target), 'run_id': target.name, 'status': 'failed', 'error': str(exc)})
        if not batch:
            break
    return {'worker': worker, 'executed': ran}


COLAB_HOST = 'colab.research.google.com'
TRIES = 3  # attempts per queued evaluation before it is marked failed
STEP_SECONDS = 600  # local evaluations run this long below critical memory pressure before one more starts
# Failure messages that mean Colab itself is unavailable (no CLI, no session, session lost).
UNREACHABLE = ('not installed', "'new'", 'unreachable')


def _colab_reachable():
    """The Colab CLI is installed and Google's Colab endpoint answers."""
    import socket
    from .remote import ColabEvaluator
    if not Path(ColabEvaluator.CLI).is_file():
        return False
    try:
        socket.create_connection((COLAB_HOST, 443), timeout=10).close()
        return True
    except OSError:
        return False


def _memory_pressure():
    """macOS memory pressure level: 1 normal, 2 warning, 4 critical (1 where unavailable)."""
    try:
        return int(subprocess.run(['sysctl', '-n', 'kern.memorystatus_vm_pressure_level'],
                                  capture_output=True, text=True, timeout=10).stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        return 1


def _current_commit(root, directory):
    """Committed main when its uv.lock matches the reservation's commit, else None.

    A remote evaluation then gets main's fixes to remote handling (the reserving snapshot may predate them);
    `_execute` still checks that the evaluation played is the reserved one."""
    source = _read(Path(directory) / 'reservation.json').get('source_commit')
    head = subprocess.run(['git', 'rev-parse', 'main'], cwd=root, capture_output=True, text=True).stdout.strip()
    same = source and head and subprocess.run(['git', 'diff', '--quiet', source, head, '--', 'uv.lock'],
                                              cwd=root, capture_output=True).returncode == 0
    return head if same else None


def _spawn(root, directory, remote=None):
    """Execute one queued evaluation in a child process, keeping the Mac awake while it runs."""
    log_path = directory / 'private/local-queue.log'
    log_path.parent.mkdir(parents=True, exist_ok=True)
    commit = _current_commit(root, directory) if remote else None
    with log_path.open('ab') as log_stream:
        proc = subprocess.Popen(
            [sys.executable, '-B', str(root / 'tools/evaluate.py'), *(['--commit', commit] if commit else []),
             'execute', str(directory), *(['--remote', remote] if remote else [])],
            stdin=subprocess.DEVNULL, stdout=log_stream, stderr=subprocess.STDOUT, cwd=root, start_new_session=True)
    awake = None
    if sys.platform == 'darwin' and Path('/usr/bin/caffeinate').is_file():
        awake = subprocess.Popen(['/usr/bin/caffeinate', '-i', '-w', str(proc.pid)],
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return {'proc': proc, 'awake': awake, 'remote': remote, 'started': time.monotonic()}


def queue(directories=(), *, remote=None, max_parallel=4, local_window=None,
          max_local=4, window_end='finish', status_file=None, poll_seconds=20, keep_open=False):
    """Run the shared evaluation queue; one process owns it (a second one returns at once).

    With `remote='colab'` the queue keeps up to `max_parallel` Colab sessions busy, one evaluation
    each. While Colab is unreachable (no CLI or network for three polls in a row, or two evaluations failing
    in setup within an hour) it evaluates locally instead, fastest games first, starting with one at a time and adding one
    after every STEP_SECONDS at normal memory pressure, up to `max_local`; critical pressure lowers
    the limit again. A failed evaluation returns to the queue until it has had TRIES attempts.
    `local_window` (HH:MM-HH:MM) also allows local evaluations inside that daily window."""
    from .remote import remote_runs
    queue_path = _queue_file(status_file)
    queue_path.parent.mkdir(parents=True, exist_ok=True)
    owner = queue_path.with_name(queue_path.name + '.owner').open('a+')
    try:
        fcntl.flock(owner, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return {'status': f'another queue process owns {queue_path}'}
    with _queue_lock(queue_path):
        state = _sync_queue_state(queue_path, directories, remote=remote, max_parallel=max_parallel,
                                  local_window=local_window, max_local=max_local)
    children = {}  # d_str -> _spawn() record
    root = storage.install_root()
    colab = remote == 'colab'
    colab_down_until, setup_failures, misses = 0.0, [], 0
    local_limit, last_step = 1, time.monotonic()

    def log(message):
        print(f'{_now()} {message}', file=sys.stderr, flush=True)

    while True:
        # 1. Reap finished children; a failure goes back to the queue until it has had TRIES attempts.
        for d_str, child in list(children.items()):
            code = child['proc'].poll()
            if (code is None and not child['remote'] and local_window and window_end == 'stop'
                    and not _in_local_window(local_window) and not (colab and time.monotonic() < colab_down_until)):
                os.killpg(child['proc'].pid, signal.SIGTERM)
                child['proc'].wait()
                code = 'stopped'
            if code is None:
                continue
            if child['awake']:
                child['awake'].terminate()
            del children[d_str]
            d_path = Path(d_str)
            status = _read(d_path / 'private/status.json') if (d_path / 'private/status.json').is_file() else {}
            if code == 'stopped':
                _mark_queue_item(queue_path, d_str, state='pending', worker=None, claimed_at=None)
            elif status.get('state') == 'completed':
                _mark_queue_item(queue_path, d_str, state='completed', finished_at=_now())
                log(f"{d_path.name}: completed on {child['remote'] or 'local'}")
            else:
                with _queue_lock(queue_path):
                    tries = next((i.get('tries', 0) for i in _sync_queue_state(queue_path)['items']
                                  if i['directory'] == d_str), 0) + 1
                error = status.get('message') or f'exit {code}'
                if child['remote'] == 'colab' and any(k in str(error) for k in UNREACHABLE):
                    setup_failures.append(time.monotonic())
                _mark_queue_item(queue_path, d_str, state='pending' if tries < TRIES else 'failed', tries=tries,
                                 error=str(error)[:500], worker=None, claimed_at=None, finished_at=_now())
                log(f"{d_path.name}: failed on {child['remote'] or 'local'} (try {tries}/{TRIES}): {str(error)[:200]}")

        # 2. Colab health: fall back to local evaluation for 30 minutes when it looks unreachable.
        if colab and time.monotonic() >= colab_down_until:
            setup_failures = [t for t in setup_failures if time.monotonic() - t < 3600]
            # One failed connection is a blip (12:52 on 8 December); three polls in a row are an outage.
            misses = 0 if _colab_reachable() else misses + 1
            if len(setup_failures) >= 2 or misses >= 3:
                colab_down_until, setup_failures, misses = time.monotonic() + 1800, [], 0
                log('Colab unreachable; evaluating locally for 30 min')
        colab_ok = colab and time.monotonic() >= colab_down_until

        # 3. GitHub-hosted runners: reconcile finished workflow runs, then dispatch up to max_parallel.
        if remote and not colab:
            with _queue_lock(queue_path):
                state = _sync_queue_state(queue_path)
            remote_active = [Path(i['directory']) for i in state['items']
                             if i.get('state') == 'active' and i['directory'] not in children
                             and (Path(i['directory']) / 'private/remote.json').is_file()]
            if remote_active:
                by_id = {r['databaseId']: r for r in remote_runs(50)}
                for d in list(remote_active):
                    info = _read(d / 'private/remote.json') if (d / 'private/remote.json').is_file() else {}
                    run = by_id.get(info.get('database_id'))
                    if run and run.get('status') == 'completed':
                        remote_active.remove(d)
                        try:
                            res = execute(d, remote=remote)
                            _mark_queue_item(queue_path, d, finished_at=_now(),
                                             state='completed' if res.get('status') == 'completed' else 'failed')
                        except Exception as exc:
                            _mark_queue_item(queue_path, d, state='failed', error=str(exc), finished_at=_now())
            while len(remote_active) < max_parallel:
                d = claim_next(worker=f'remote:{remote}', status_file=queue_path)
                if d is None:
                    break
                try:
                    res = execute(d, remote=remote, detach=True)
                    if res.get('status') == 'dispatched':
                        remote_active.append(d)
                    else:
                        _mark_queue_item(queue_path, d, finished_at=_now(), error=str(res.get('status')),
                                         state='completed' if res.get('status') == 'completed' else 'failed')
                except Exception as exc:
                    _mark_queue_item(queue_path, d, state='failed', error=str(exc), finished_at=_now())

        # 4. Colab: one session per evaluation, at most max_parallel at once.
        with _queue_lock(queue_path):
            state = _sync_queue_state(queue_path)
        # Sessions of an earlier queue process count too: their evaluations hold the lease.
        sessions = max(sum(1 for c in children.values() if c['remote'] == 'colab'),
                       sum(1 for i in state['items'] if i.get('state') == 'active' and i.get('worker') == 'colab'))
        while colab_ok and sessions < max_parallel:
            d = claim_next(worker='colab', status_file=queue_path)
            if d is None:
                break
            children[str(d)] = _spawn(root, d, 'colab')
            sessions += 1
            log(f'{d.name}: started on Colab')

        # 5. Local: only without a remote, inside the local window, or while Colab is unreachable.
        local = sum(1 for c in children.values() if not c['remote'])
        if local:
            level = _memory_pressure()
            if level >= 4 and local_limit > 1:
                local_limit, last_step = max(1, local - 1), time.monotonic()
                log(f'memory pressure critical; at most {local_limit} local evaluations')
            elif (level < 4 and local >= local_limit < max_local
                  and time.monotonic() - last_step >= STEP_SECONDS):
                local_limit, last_step = local_limit + 1, time.monotonic()
                log(f'memory pressure below critical; trying {local_limit} local evaluations')
        allowed = (not remote or (colab and not colab_ok)
                   or (bool(local_window) and _in_local_window(local_window)))
        while allowed and local < local_limit and _local_slot_free():
            d = claim_next(worker='local', status_file=queue_path, fastest_first=True)
            if d is None:
                break
            children[str(d)] = _spawn(root, d)
            local += 1
            last_step = time.monotonic()
            log(f'{d.name}: started locally ({local} of at most {local_limit})')

        with _queue_lock(queue_path):
            state = _sync_queue_state(queue_path)
        if not keep_open and not state['pending'] and not state['active'] and not children:
            return state
        time.sleep(poll_seconds)
