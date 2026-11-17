"""Independent evaluations of immutable policies on fixed reserved panels.

No learner, study membership, parent metadata edits, or silent seed replacement.
An immutable panel is reserved once; execution attempts against that panel are
tracked explicitly and never advance the seed cursor.
"""
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import time

from . import storage, run_metadata
from .configuration import digest, startup_protocol, validate_evaluation
from .installation import locked_simulator_commit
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


def reserve(config, run, evaluation_id, *, python):
    config = validate_evaluation(config)
    root, commit = qualified_source()
    run = Path(run).resolve()
    if not run.is_relative_to((root / '.runs').resolve()):
        raise ValueError('parent must be retained in this installation')
    original, policy, policy_hash = _policy(run)
    from .identity import snapshot
    identity = snapshot()  # the evaluator environment must match uv.lock
    # Evaluate on the simulator the parent learned with; other dependency changes do not block.
    if original['contract'].get('upstream_commit') != locked_simulator_commit():
        raise ValueError('locked simulator commit differs from the parent run')
    python = Path(python).absolute()
    if python != Path(sys.executable).absolute():
        raise ValueError('selected evaluator Python differs from the checked interpreter')
    contract = deepcopy(original['contract'])
    game = contract['game']
    if 'startup' in config:
        contract['startup'] = startup_protocol(game, config['startup'])
    if config.get('mods'):
        import jaxatari.core as jaxatari_core
        if game not in jaxatari_core.MOD_MODULES:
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


def _archive_prior_attempt(directory, attempts):
    """Preserve any existing top-level episode/result files under attempts/ before a retry."""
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
    if (directory / 'private/remote.json').is_file():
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
    if record['source_commit'] != commit or record['source_package'] != _package_identity():
        raise ValueError('reserved evaluator source changed')
    if directory != storage.run_path(record['game'], record['run_id'], root):
        raise ValueError('evaluation owner changed')
    config, recipe = (_read(directory / (name + '.json')) for name in ('evaluation', 'recipe'))
    runtime = _read(directory / 'private/runtime-before.json')
    if (digest(config) != record['config_sha256'] or digest(recipe) != record['recipe_sha256']
            or digest(runtime) != record['runtime_sha256']
            or _sha(record['python']) != record['python_sha256']
            or str(Path(record['python']).resolve()) != record['python_target']):
        raise ValueError('evaluation inputs changed')
    original, policy, policy_hash = _policy(record['parent'])
    if (digest(original) != record['parent_recipe_sha256'] or str(policy) != record['policy_path']
            or policy_hash != record['policy_sha256']):
        raise ValueError('selected parent policy changed')
    from .identity import snapshot
    identity_provider = identity_provider or snapshot
    if identity_provider() != runtime:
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
            attempt_dir = Path(attempt_entry['path'])
        else:
            if attempts and attempts[-1].get('state') in ('evaluating', 'dispatched'):
                attempts[-1].update(state='interrupted', finished_at=_now())
            if not prior_completed and (status.get('state') != 'reserved' or (directory / 'episodes').exists()):
                _archive_prior_attempt(directory, attempts)
            attempt_num = len(attempts) + 1
            attempt_id = f'attempt-{attempt_num:02d}'
            attempt_dir = directory / 'attempts' / attempt_id
            attempt_dir.mkdir(parents=True, exist_ok=True)
            attempt_entry = {
                'attempt': attempt_num, 'attempt_id': attempt_id,
                'started_at': _now(), 'state': 'evaluating',
                'reproducibility_rerun': bool(prior_completed),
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
        evaluator = evaluator or SubprocessFinalEvaluator(record['python'])
        result = evaluator.evaluate(ResolvedRecipe(canonical(recipe)),
            FrozenPolicy(str(policy), policy_hash, recipe['contract']['policy_format']),
            record['evaluation_seeds'], target_episodes)
        if identity_provider() != runtime or _sha(policy) != policy_hash:
            raise ValueError('policy or evaluator environment changed during evaluation')
        held_out = ('fresh' in config['starts']) or ('panel' in config['starts'])
        result['held_out'] = held_out
        if not held_out:
            result['scoring']['primary_mean'] = None
        result.update(starts=start_conditions(recipe['contract'], record['evaluation_seeds']),
                      policy_sha256=policy_hash,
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
    """`remote` names a GitHub-hosted runner that plays the episodes; it holds no local run slot."""
    from contextlib import nullcontext
    from .operations import run_lease, capacity
    if remote:
        from .remote import GitHubEvaluator
        evaluator = GitHubEvaluator(remote, detach=detach)
    with run_lease(directory), (nullcontext() if remote else capacity()):
        return _execute(directory, evaluator=evaluator, identity_provider=identity_provider, rerun=rerun)


def _in_local_window(window):
    if not window:
        return True
    start_str, end_str = window.split('-', 1)
    sh, sm = map(int, start_str.split(':'))
    eh, em = map(int, end_str.split(':'))
    now = datetime.now().time()
    start_m, end_m, now_m = sh * 60 + sm, eh * 60 + em, now.hour * 60 + now.minute
    return (start_m <= now_m < end_m) if start_m <= end_m else (now_m >= start_m or now_m < end_m)


def queue(directories, *, remote=None, max_parallel=4, local_window=None, status_file=None, poll_seconds=20):
    """Progress through reserved evaluation directories without duplicate dispatch."""
    from .remote import remote_runs
    pending = [Path(d).resolve() for d in directories]
    active, completed, failed = [], [], []

    def publish():
        summary = {
            'updated_at': _now(), 'remote': remote, 'max_parallel': max_parallel,
            'local_window': local_window,
            'completed': [
                {'directory': str(d), 'run_id': d.name,
                 'primary_mean': _read(d / 'private/result.json')['scoring']['primary_mean']}
                for d in completed if (d / 'private/result.json').is_file()
            ],
            'active': [
                {'directory': str(d), 'run_id': d.name,
                 'remote': _read(d / 'private/remote.json') if (d / 'private/remote.json').is_file() else None}
                for d in active
            ],
            'pending': [str(d) for d in pending],
            'failed': failed,
        }
        if status_file:
            storage.atomic_json(Path(status_file), summary)
        return summary

    for d in list(pending):
        state = _read(d / 'private/status.json').get('state') if (d / 'private/status.json').is_file() else None
        if state == 'completed' and (d / 'private/result.json').is_file():
            pending.remove(d)
            completed.append(d)
        elif remote and state == 'evaluating' and (d / 'private/remote.json').is_file() and not (d / 'episodes').exists():
            pending.remove(d)
            active.append(d)

    while pending or active:
        if remote and active:
            by_id = {r['databaseId']: r for r in remote_runs(50)}
            for d in list(active):
                info = _read(d / 'private/remote.json') if (d / 'private/remote.json').is_file() else {}
                run = by_id.get(info.get('database_id'))
                if run and run.get('status') == 'completed':
                    active.remove(d)
                    try:
                        res = execute(d, remote=remote)
                        if res.get('status') == 'completed':
                            completed.append(d)
                        else:
                            failed.append({'directory': str(d), 'run_id': d.name, 'status': res.get('status')})
                    except Exception as exc:
                        failed.append({'directory': str(d), 'run_id': d.name, 'error': str(exc)})
        while pending and len(active) < (max_parallel if remote else 1):
            if not remote and not _in_local_window(local_window):
                break
            d = pending.pop(0)
            try:
                if remote:
                    res = execute(d, remote=remote, detach=True)
                    if res.get('status') == 'dispatched':
                        active.append(d)
                    elif res.get('status') == 'completed':
                        completed.append(d)
                    else:
                        failed.append({'directory': str(d), 'run_id': d.name, 'status': res.get('status')})
                else:
                    res = execute(d)
                    if res.get('status') == 'completed':
                        completed.append(d)
                    else:
                        failed.append({'directory': str(d), 'run_id': d.name, 'status': res.get('status')})
            except Exception as exc:
                failed.append({'directory': str(d), 'run_id': d.name, 'error': str(exc)})
        publish()
        if active or (pending and not remote and not _in_local_window(local_window)):
            time.sleep(poll_seconds)
        elif not pending:
            break
    return publish()
