"""Independent, one-shot evaluations of immutable policies in the shared registry.

No learner, study membership, parent metadata edits, implicit retries or reuse
of held-out seeds. Development diagnostics are explicitly separate evaluations.
"""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from . import storage
from .configuration import digest, validate_evaluation
from .preparation import qualified_source
from .recipes import ResolvedRecipe, canonical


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


def _environment(parent, current):
    """Require the same simulator/assets/interpreter, allow a new evaluator."""
    for key in ('upstream_commit', 'python_sha256', 'packages'):
        if key not in parent or parent[key] != current.get(key):
            raise ValueError('parent environment differs: ' + key)
    paths = {name: value for name, value in parent.get('files', {}).items()
             if any(part in name for part in ('/upstream/', '/sprites/', '/states/'))}
    if not paths:
        raise ValueError('parent simulator/asset identity is unavailable')
    current_paths = {name: value for name, value in current.get('files', {}).items()
                     if any(part in name for part in ('/upstream/', '/sprites/', '/states/'))}
    if current_paths != paths:
        raise ValueError('parent simulator or assets changed or relocated without matching identity')


def reserve(config, run, evaluation_id, *, python):
    config = validate_evaluation(config)
    root, commit = qualified_source()
    route = _read(root / '.local/jaxatari/run-storage-routing.json')['supported_sources'].get('evaluation', {})
    if route.get('commit') != commit:
        raise ValueError('independent evaluation requires its installed evaluation route')
    run = Path(run).resolve()
    if not run.is_relative_to((root / '.runs').resolve()):
        raise ValueError('parent must be retained in this installation')
    original, policy, policy_hash = _policy(run)
    from .identity import snapshot
    identity = snapshot()
    _environment(_read(run / 'private/runtime-before.json'), identity)
    python = Path(python).absolute()
    if _sha(python) != identity['python_sha256']:
        raise ValueError('selected evaluator Python differs from preflight interpreter')
    profile = deepcopy(original['profile'])
    profile.pop('foundation_contract', None)
    profile.pop('supplemental_final_development_seeds', None)
    game = profile['game']
    directory = storage.run_path(game, evaluation_id, root)
    with storage.starts_lock(root):
        storage.require_new_run_id(game, evaluation_id, root)
        if directory.exists():
            raise ValueError('evaluation directory already exists')
        registry = _read(root / '.local/jaxatari/run-registry.json')
        count = config['starts'].get('fresh', 0)
        cursor = registry['next_seed']
        if type(cursor) is not int or not 100000000 <= cursor <= 2**32 - count:
            raise ValueError('invalid or exhausted exclusive seed namespace')
        if count:
            seeds = list(range(cursor, cursor + count))
        else:
            seeds = config['starts']['development']
            kind = profile['panel_contract']['reusable_kind']
            if set(seeds) - set(profile['panels'][kind]):
                raise ValueError('diagnostic seeds must be reusable parent learning starts')
        from .evaluation_foundation import contract
        profile.update(final_panel_size=len(seeds), final_max_decisions=config['frames'] // 4,
            final_episode_native_frames=config['frames'], final_timeout_seconds=7200,
            return_aggregation='bounded-complete-panel-primary',
            scoring_contract=contract(config['frames'], config['frames'] // 4),
            resource_contract='native-frames-primary-wall-safety-v1')
        recipe = {'schema_version': 1, 'profile': profile,
            'model': original['model'], 'reasoning_effort': original['reasoning_effort']}
        record = {'run_id': evaluation_id, 'game': game, 'path': str(directory),
            'kind': 'evaluation', 'status': 'reserved', 'source_commit': commit,
            'parent': str(run), 'policy_path': str(policy), 'policy_sha256': policy_hash,
            'parent_recipe_sha256': digest(original), 'recipe_sha256': digest(recipe),
            'config_sha256': digest(config), 'evaluation_seeds': seeds,
            'python': str(python), 'python_target': str(python.resolve()), 'python_sha256': _sha(python),
            'runtime_sha256': digest(identity)}
        registry['next_seed'] = cursor + count
        registry['runs'][evaluation_id] = record
        storage.atomic_json(root / '.local/jaxatari/run-registry.json', registry)
        # Any failure after allocation retains the claim, including zero-frame failures.
        directory.mkdir(parents=True, exist_ok=False)
        for name, value in {'evaluation': config, 'reservation': record,
                'recipe': recipe, 'runtime': identity, 'status': {'state': 'reserved'}}.items():
            storage.atomic_json(directory / (name + '.json'), value)
        storage.register_run({**record, 'family': 'evaluation', 'current_path': str(directory),
            'record_type': 'evaluation', 'original_status': 'reserved'}, root)
    return directory


def execute(directory, *, evaluator=None, identity_provider=None):
    directory = Path(directory).absolute()
    root, commit = qualified_source()
    record = _read(directory / 'reservation.json')
    route = _read(root / '.local/jaxatari/run-storage-routing.json')['supported_sources'].get('evaluation', {})
    if record['source_commit'] != commit or route.get('commit') != commit:
        raise ValueError('reserved evaluator source changed')
    if directory != storage.run_path(record['game'], record['run_id'], root):
        raise ValueError('evaluation owner changed')
    config, recipe, runtime = (_read(directory / (name + '.json')) for name in ('evaluation', 'recipe', 'runtime'))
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
        if _read(directory / 'status.json') != {'state': 'reserved'}:
            raise ValueError('evaluation already attempted; no implicit retry')
        registry['runs'][record['run_id']]['status'] = 'consumed'
        storage.atomic_json(root / '.local/jaxatari/run-registry.json', registry)
        storage.atomic_json(directory / 'status.json', {'state': 'evaluating'})
    try:
        from .execution import FrozenPolicy
        from .evaluation import SubprocessFinalEvaluator
        evaluator = evaluator or SubprocessFinalEvaluator(record['python'])
        result = evaluator.evaluate(ResolvedRecipe(canonical(recipe)),
            FrozenPolicy(str(policy), policy_hash, recipe['profile']['policy_format']),
            record['evaluation_seeds'], directory / 'episodes')
        if identity_provider() != runtime or _sha(policy) != policy_hash:
            raise ValueError('policy or evaluator environment changed during evaluation')
        storage.atomic_json(directory / 'result.json', result)
        state = result.get('status', 'completed')
        storage.atomic_json(directory / 'status.json', {'state': state})
    except BaseException as error:
        storage.atomic_json(directory / 'status.json', {'state': 'failed',
            'error': type(error).__name__, 'message': str(error)})
        raise
    # Catalog reporting cannot turn a finished evaluation into a failed policy.
    storage.register_run({**record, 'family': 'evaluation', 'current_path': str(directory),
        'record_type': 'evaluation', 'original_status': state, 'result_path': str(directory / 'result.json')}, root)
    return result
