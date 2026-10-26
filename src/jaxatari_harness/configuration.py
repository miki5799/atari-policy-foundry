"""Small scientific configurations; effective execution details are generated.

No study IDs, source pins, timeouts or policy packaging choices are user inputs.
Legacy recipes are split without modifying their owners and can be restored
byte-for-byte at the canonical JSON level. No simulator imports or reservations.
"""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from .recipes import ResolvedRecipe, canonical

ROOT = Path(__file__).resolve().parents[2]
GAMES = {'frostbite', 'seaquest', 'kingkong', 'donkeykong', 'kangaroo', 'mspacman'}
METHODS = {
    'interactive': 'baseline-a2',
    'rollout': 'baseline-a2',
    'sessions': 'sessions-v3',
    'system-identification': 'classic-v4',
}


def digest(value):
    return sha256(canonical(value).encode()).hexdigest()


def _object(value, fields, required, name):
    if not isinstance(value, dict) or set(value) - set(fields) or set(required) - set(value):
        raise ValueError(f'{name}: expected fields {sorted(fields)}, required {sorted(required)}')


def _positive(value, name):
    if type(value) is not int or value <= 0:
        raise ValueError(name + ' must be a positive integer')


def _seeds(value, name):
    if (not isinstance(value, list) or not value or
            any(type(seed) is not int or not 0 <= seed < 100000000 for seed in value) or
            len(value) != len(set(value))):
        raise ValueError(name + ' requires distinct development seeds below the exclusive namespace')


def validate_run(value):
    """Closed four-section input. Validation folds remain a learning condition."""
    _object(value, {'task', 'learner', 'method', 'budget'},
            {'task', 'learner', 'method', 'budget'}, 'run')
    task, learner, method, budget = (value[k] for k in ('task', 'learner', 'method', 'budget'))
    _object(task, {'game', 'starts', 'sticky'}, {'game', 'starts'}, 'task')
    if not isinstance(task['game'], str) or task['game'] not in GAMES:
        raise ValueError('unsupported game')
    _seeds(task['starts'], 'task.starts')
    sticky = task.get('sticky', 0)
    if type(sticky) not in (int, float) or not 0 <= sticky <= 1:
        raise ValueError('task.sticky must be between zero and one')
    _object(learner, {'model', 'reasoning'}, {'model', 'reasoning'}, 'learner')
    if any(not isinstance(v, str) or not v.strip() for v in learner.values()):
        raise ValueError('explicit model and reasoning required')
    _object(method, {'profile', 'validation', 'rollout_frames'}, {'profile'}, 'method')
    if not isinstance(method['profile'], str) or method['profile'] not in METHODS:
        raise ValueError('new runs support interactive, rollout, sessions, system-identification')
    validation = method.get('validation', {})
    if not isinstance(validation, dict):
        raise ValueError('method.validation must map names to protected folds')
    seen = set(task['starts'])
    for name, folds in validation.items():
        if name not in {'validation-a', 'validation-b', 'model-validation', 'promotion'} or not isinstance(folds, list) or not folds:
            raise ValueError('unsupported validation group')
        for fold in folds:
            _seeds(fold, 'validation fold')
            if seen.intersection(fold):
                raise ValueError('learning and protected starts must be disjoint')
            seen.update(fold)
    names = set(validation)
    permitted = ({'model-validation', 'promotion'} if method['profile'] == 'system-identification'
                 else set() if method['profile'] == 'sessions' else {'validation-a', 'validation-b'})
    if names and names != permitted:
        raise ValueError('validation must contain both groups of this method')
    if method['profile'] == 'system-identification' and not names:
        raise ValueError('system-identification requires model-validation and promotion')
    if 'rollout_frames' in method and method['profile'] != 'rollout':
        raise ValueError('rollout_frames belongs only to rollout')
    if method['profile'] == 'rollout':
        frames = method.get('rollout_frames', 100000)
        _positive(frames, 'method.rollout_frames')
        if frames % 4:
            raise ValueError('rollout_frames must be divisible by action repeat four')
    _object(budget, {'frames', 'seconds'}, {'frames'}, 'budget')
    for key, number in budget.items():
        _positive(number, 'budget.' + key)
    return deepcopy(value)


def validate_evaluation(value):
    _object(value, {'starts', 'frames'}, {'starts', 'frames'}, 'evaluation')
    _positive(value['frames'], 'evaluation.frames')
    if value['frames'] % 4:
        raise ValueError('evaluation.frames must be divisible by action repeat four')
    starts = value['starts']
    if not isinstance(starts, dict) or len(starts) != 1:
        raise ValueError('evaluation.starts requires fresh count OR development seeds')
    if set(starts) == {'fresh'}:
        _positive(starts['fresh'], 'starts.fresh')
    elif set(starts) == {'development'}:
        _seeds(starts['development'], 'starts.development')
    else:
        raise ValueError('evaluation.starts requires fresh OR development')
    return deepcopy(value)


def compile_run(config):
    """Generate the existing broker representation, with no final evaluation.

    The representation is private runtime material, not another editable schema.
    Public source files and private A3.2 context retain their pinned identities.
    """
    config = validate_run(config)
    task, learner, method, budget = (config[k] for k in ('task', 'learner', 'method', 'budget'))
    game, name = task['game'], method['profile']
    asset_family = {'sessions': 'v3', 'system-identification': 'v4'}.get(name, 'a32')
    asset_id = f'{asset_family}-{game}-source-v1'
    source = ROOT / 'configs/scaffolds' / (asset_id + '.json')
    if not source.is_file():
        raise ValueError('method/game source assets are unavailable')
    original = json.loads(source.read_text())
    context = json.loads((ROOT / 'configs/scaffolds' / f'a32-{game}-source-v1.json').read_text())
    # Explicitly fixed implementation defaults, recorded for every new run.
    folds = deepcopy(method.get('validation', {}))
    panels = {'exploration': task['starts'], **folds}
    prerequisites = {}
    if folds:
        before, after = ('model-validation', 'promotion') if name == 'system-identification' else ('validation-a', 'validation-b')
        prerequisites = {after: [before]}
    profile = {
        'id': f'run-{name}-{game}', 'schema_version': 1,
        'source_commit': original['source_commit'], 'game': game,
        'controller': 'autonomous', 'backend': 'codex',
        'public_api': METHODS[name], 'capabilities': original['capabilities'],
        'policy_format': 'single-file', 'selection': 'learner-submitted',
        'action_repeat': 4, 'sticky_probability': task.get('sticky', 0),
        'startup_noops': None, 'native_seed_mapping': 'v4-split-first',
        'learning_seconds': budget.get('seconds', 7200),
        'learning_native_frames': budget['frames'],
        'panels': panels,
        'panel_contract': {'reusable_kind': 'exploration',
            'max_reusable_seeds': len(task['starts']),
            'max_selection_seeds': max([len(task['starts']), *(len(f) for fs in folds.values() for f in fs)]),
            'max_protected_seeds': max([1, *(len(f) for fs in folds.values() for f in fs)]),
            'prerequisites': prerequisites},
        'completion': {'required_artifacts': ['MODEL.md', 'FRONTIERS.md'] if name == 'system-identification' else [],
            'required_folds': {group: 1 for group in folds},
            'stop_certificate': 'conditional' if name == 'system-identification' else 'none'},
        'research_artifacts_required': name == 'system-identification',
        'history_capacity': 'fixed-512mib', 'final_panel_size': 0,
        'final_max_decisions': 200000, 'final_timeout_seconds': 7200,
        'capsule': {'assets': asset_id, 'public_files': original['capsule']['public_files']},
        'learner_context': {**context['learner_context'], 'assets': context['capsule']['assets']},
        'upstream_commit': context['upstream_commit'],
        'frozen_research_artifacts': ['MEMORY.md', 'MODEL.md', 'FRONTIERS.md', 'STOP.json', 'LEARNING_REPORT.md'],
        'return_aggregation': 'bounded-complete-panel-primary',
        'resource_contract': 'native-frames-primary-wall-safety-v1',
    }
    if name in {'interactive', 'rollout'}:
        profile['interaction_contract'] = {'kind': 'bounded-access-v1',
            'arm': 'free' if name == 'interactive' else 'rollout',
            'rollout_max_decisions': method.get('rollout_frames', 100000) // 4}
    if name == 'sessions':
        profile.update(asynchronous_evaluation=False, evaluation_protocol='pool-retained')
    return ResolvedRecipe(canonical({'schema_version': 2, 'run': config, 'profile': profile,
        'model': learner['model'], 'reasoning_effort': learner['reasoning']}))


def split_recipe(recipe, *, reservation=None):
    """Read-only historical view, including enough evidence for exact restoration.

    Unsupported historical methods stay descriptive here, not silently admitted
    to the new-run compiler. Exact replay keeps the original runtime contract.
    """
    if isinstance(recipe, ResolvedRecipe):
        recipe = recipe.as_dict()
    recipe = deepcopy(recipe)
    p = recipe['profile']
    interaction = p.get('interaction_contract', {})
    api = p['public_api']
    name = ('search-' + ('independent' if p.get('search_contract', {}).get('arm') == 'S' else 'revision')
            if p['controller'] == 'controlled-search' else
            'rollout' if interaction.get('arm') == 'rollout' else
            {'baseline-a2': 'interactive', 'baseline-a': 'interactive', 'sessions-v3': 'sessions',
             'classic-v4': 'system-identification', 'instruments-v412': 'repair',
             'discovery-v413': 'discovery', 'hypotheses-v414': 'hypotheses'}.get(api, api))
    if p.get('information_contract'):
        name = 'autonomous-' + p.get('paper_profile', {}).get('information', 'trajectory')
    reusable = p['panel_contract']['reusable_kind']
    method = {'profile': name}
    folds = {k: v for k, v in p['panels'].items() if k != reusable}
    if folds:
        method['validation'] = folds
    if interaction.get('arm') == 'rollout':
        method['rollout_frames'] = interaction['rollout_max_decisions'] * p['action_repeat']
    if p.get('search_contract'):
        method['candidates'] = p['search_contract']['k']
    task = {'game': p['game'], 'starts': p['panels'].get(reusable, [])}
    if p['sticky_probability']:
        task['sticky'] = p['sticky_probability']
    run = recipe.get('run', {'task': task,
        'learner': {'model': recipe['model'], 'reasoning': recipe['reasoning_effort']},
        'method': method, 'budget': {'frames': p['learning_native_frames'], 'seconds': p['learning_seconds']}})
    evaluation = None if p['final_panel_size'] == 0 else {
        'starts': {'fresh': p['final_panel_size']},
        'frames': p['final_max_decisions'] * p['action_repeat']}
    runtime = {'schema': 'run-runtime-v1', 'recipe_sha256': digest(recipe),
        'effective_recipe': recipe,
        'notes': ['Historical view: effective_recipe is authoritative, including omitted defaults and gates.',
                  'A fresh count describes the reservation role, not proof of stochastic gameplay.']}
    if reservation is not None:
        runtime['reservation'] = deepcopy(reservation)
    return {'run': deepcopy(run), 'evaluation': evaluation, 'runtime': runtime}


def restore_recipe(parts):
    runtime = parts['runtime']
    recipe = runtime['effective_recipe']
    if digest(recipe) != runtime['recipe_sha256']:
        raise ValueError('effective recipe changed')
    expected = split_recipe(recipe)
    if parts['run'] != expected['run'] or parts['evaluation'] != expected['evaluation']:
        raise ValueError('scientific view changed; this is no longer an exact historical reconstruction')
    return ResolvedRecipe(canonical(recipe))
