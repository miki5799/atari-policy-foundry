"""Independent, one-shot evaluations of immutable policies in the shared registry.

No learner, study membership, parent metadata edits, implicit retries or reuse
of held-out seeds. Development diagnostics are explicitly separate evaluations.
"""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from . import storage, run_metadata
from .configuration import digest, startup_protocol, validate_evaluation
from .preparation import qualified_source, _package_identity
from .recipes import ResolvedRecipe, canonical, recorded_contract
from .scoring import start_conditions


def _read(path):
    return json.loads(Path(path).read_text())


def _sha(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def _policy(run):
    from .policies import verify_frozen_policy
    run = Path(run).resolve()
    original = _read(run / 'recipe.json')
    freeze = _read(run / 'private/frozen/freeze.json')
    manifest = freeze['policy_manifest']
    frozen = run / 'private/frozen'
    if digest(original) != freeze['recipe_sha256'] or not verify_frozen_policy(frozen, manifest):
        raise ValueError('parent recipe or frozen policy changed')
    policy = frozen / 'policy.py'
    if _sha(policy) != freeze['policy_sha256']:
        raise ValueError('parent policy changed')
    return original, policy, freeze['policy_sha256']


def _environment(parent, current, requested_commit=None):
    """Match the training simulator or an explicitly selected transfer revision."""
    for key in ('python_sha256', 'packages'):
        if key not in parent or parent[key] != current.get(key):
            raise ValueError('parent environment differs: ' + key)
    old_commit = parent.get('upstream_commit')
    commit = requested_commit or old_commit
    if not old_commit or current.get('upstream_commit') != commit:
        raise ValueError('installed simulator does not match the evaluation revision')

    def simulator_files(identity):
        return {name: value for name, value in identity.get('files', {}).items()
                if any(part in name for part in ('/upstream/', '/sprites/', '/states/'))}

    before, now = simulator_files(parent), simulator_files(current)
    if not before or not now:
        raise ValueError('simulator or asset identity is unavailable')
    if commit != old_commit and current.get('upstream_clean') is not True:
        raise ValueError('transfer requires a clean committed simulator revision')
    if commit == old_commit and before != now:
        raise ValueError('parent simulator or assets changed without a transfer revision')
    return commit


def reserve(config, run, evaluation_id, *, python):
    config = validate_evaluation(config)
    root, commit = qualified_source()
    run = Path(run).resolve()
    if not run.is_relative_to((root / '.runs').resolve()):
        raise ValueError('parent must be retained in this installation')
    original, policy, policy_hash = _policy(run)
    from .identity import snapshot
    identity = snapshot()
    upstream = _environment(_read(run / 'private/runtime-before.json'), identity,
                            config.get('upstream_commit'))
    python = Path(python).absolute()
    if _sha(python) != identity['python_sha256']:
        raise ValueError('selected evaluator Python differs from preflight interpreter')
    contract = deepcopy(recorded_contract(original))
    contract['upstream_commit'] = upstream
    contract.pop('foundation_contract', None)
    contract.pop('supplemental_final_development_seeds', None)
    game = contract['game']
    if 'startup' in config:
        contract['startup'] = startup_protocol(game, config['startup'])
    elif 'startup' not in contract:
        raise ValueError('evaluation.startup must be explicit for a policy frozen before the current start protocol')
    contract.pop('startup_noops', None)
    contract.pop('native_seed_mapping', None)
    directory = storage.run_path(game, evaluation_id, root)
    with storage.starts_lock(root):
        storage.require_new_run_id(game, evaluation_id, root)
        if directory.exists():
            raise ValueError('evaluation directory already exists')
        registry = _read(root / '.local/jaxatari/run-registry.json')
        kind, count = next(iter(config['starts'].items()))
        if kind == 'fresh':
            seeds = list(storage.take_seeds(registry, count))
        else:
            reusable = contract.get('panel_contract', {}).get('reusable_kind', 'train')
            seeds = contract.get('panels', {}).get(reusable, [])[:count]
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


def _execute(directory, *, evaluator=None, identity_provider=None):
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
    with storage.starts_lock(root):
        registry = _read(root / '.local/jaxatari/run-registry.json')
        if registry['runs'].get(record['run_id']) != record:
            raise ValueError('evaluation already attempted or registry binding changed')
        if _read(directory / 'private/status.json') != {'state': 'reserved'}:
            raise ValueError('evaluation already attempted; no implicit retry')
        registry['runs'][record['run_id']]['status'] = 'consumed'
        storage.atomic_json(root / '.local/jaxatari/run-registry.json', registry)
        storage.atomic_json(directory / 'private/status.json', {'state': 'evaluating'})
    try:
        from .execution import FrozenPolicy
        from .evaluation import SubprocessFinalEvaluator
        evaluator = evaluator or SubprocessFinalEvaluator(record['python'])
        result = evaluator.evaluate(ResolvedRecipe(canonical(recipe)),
            FrozenPolicy(str(policy), policy_hash, recorded_contract(recipe)['policy_format']),
            record['evaluation_seeds'], directory / 'episodes')
        if identity_provider() != runtime or _sha(policy) != policy_hash:
            raise ValueError('policy or evaluator environment changed during evaluation')
        held_out = 'fresh' in config['starts']
        result['held_out'] = held_out
        if not held_out:
            result['scoring']['primary_mean'] = None
        result.update(starts=start_conditions(recorded_contract(recipe), record['evaluation_seeds']),
                      policy_sha256=policy_hash)
        storage.atomic_json(directory / 'private/result.json', result)
        state = result.get('status', 'completed')
        storage.atomic_json(directory / 'private/status.json', {'state': state})
    except BaseException as error:
        storage.atomic_json(directory / 'private/status.json', {'state': 'failed',
            'error': type(error).__name__, 'message': str(error)})
        try:
            run_metadata.register_evaluation(recipe, record, directory, state='failed', repository=root)
        except BaseException as reporting_error:
            error.add_note('Evaluation reporting also failed: ' + str(reporting_error)[:300])
        raise
    from . import archival
    from .terminal import TerminalReportingError, _error
    report = {'schema': 'jaxatari-core-terminal-report-v1', 'run_id': record['run_id'],
              'scientific_result': {'returned': True, 'recorded_status': state},
              'metadata': {'status': 'pending'}, 'compression': {'status': 'skipped'},
              'upload': {'status': 'skipped'}, 'errors': []}
    operational = []
    try:
        run_metadata.register_evaluation(recipe, record, directory, state=state, result=result, repository=root)
        report['metadata'] = {'status': 'completed'}
    except BaseException as error:
        operational.append('metadata')
        report['metadata'] = {'status': 'failed'}
        report['errors'].append(_error('metadata', error))
    if state in ('completed', 'completed_with_limitations') and not operational:
        try:
            report['compression'] = {'status': 'completed',
                'files': archival.compress_terminal(directory, writers_closed=True)}
        except BaseException as error:
            operational.append('compression')
            report['compression'] = {'status': 'failed'}
            report['errors'].append(_error('compression', error))
        if not operational:
            try:
                report['upload'] = archival.upload_terminal(directory, record, repository=root)
            except BaseException as error:
                operational.append('upload')
                report['upload'] = {'status': 'failed'}
                report['errors'].append(_error('upload', error))
    report['reporting_status'] = 'failed' if operational else 'completed'
    storage.atomic_json(directory / 'terminal-report.json', report)
    if operational:
        raise TerminalReportingError(operational, result)
    return result


def execute(directory, *, evaluator=None, identity_provider=None):
    from .operations import run_lease, capacity
    with run_lease(directory), capacity():
        return _execute(directory, evaluator=evaluator, identity_provider=identity_provider)
