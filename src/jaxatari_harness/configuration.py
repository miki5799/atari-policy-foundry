"""Grouped research inputs, one defaults resolver, independent evaluations."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from .recipes import ResolvedRecipe, canonical, validate_profile
from .resources import ROOT, game_spec

DEFAULT_BUDGET = {'frames': 1_000_000, 'seconds': 7200}
DEFAULT_LEARNER = {'model': 'gpt-6.1-sol', 'reasoning': 'xhigh'}
DEFAULT_OPENCODE_MODEL = 'openai/gpt-5.6-sol'


def digest(value):
    return sha256(canonical(value).encode()).hexdigest()


def _object(value, allowed, required=(), label='configuration'):
    if not isinstance(value, dict) or set(value) - set(allowed) or set(required) - set(value):
        raise ValueError(f'{label}: allowed fields {sorted(allowed)}, required {sorted(required)}')


def _positive(value, name):
    if type(value) is not int or value <= 0:
        raise ValueError(name + ' must be a positive integer')


def method_names():
    return json.loads((ROOT / 'configs/methods/catalog.json').read_text())['methods']


def method_profile(name, game):
    if name not in method_names():
        raise ValueError('unknown experiment profile: ' + str(name))
    game_spec(game)
    declaration = json.loads((ROOT / 'configs/methods' / (name + '.json')).read_text())
    profile = deepcopy(declaration['contract'])
    profile.update(deepcopy(declaration['game_overrides'].get(game, {})))
    for key in declaration.get('game_removed', {}).get(game, []):
        profile.pop(key, None)
    profile['game'] = game
    # Preserve method-local vocabulary; all new games use the common game documents.
    for field in ('GAME.md', 'SCHEMA.md'):
        from .resources import asset
        try:
            present = asset(profile, field).is_file()
        except KeyError:
            continue
        if not present:
            profile['capsule']['resources'][field] = f'configs/games/{{{{GAME}}}}/{field}'
    return profile


def validate_evaluation(value):
    _object(value, {'starts', 'frames', 'sticky', 'startup'}, label='evaluation')
    result = {'starts': {'fresh': 20}, 'frames': 800_000, **deepcopy(value)}
    _positive(result['frames'], 'evaluation.frames')
    if result['frames'] % 4:
        raise ValueError('evaluation frames must be divisible by action repeat four')
    starts = result['starts']
    if not isinstance(starts, dict) or len(starts) != 1:
        raise ValueError('evaluation starts requires fresh count OR development selection')
    kind, count = next(iter(starts.items()))
    if kind not in ('fresh', 'fixed', 'development'):
        raise ValueError('evaluation starts must be fresh, fixed or development count')
    _positive(count, 'evaluation episode count')
    if 'sticky' in result and (type(result['sticky']) not in (int,float) or not 0 <= result['sticky'] <= 1):
        raise ValueError('invalid evaluation sticky probability')
    if result.get('startup', 'none') not in ('none', 'natural'):
        raise ValueError('evaluation startup must be none or natural')
    return result


def validate_run(value):
    _object(value, {'task', 'learner', 'experiment', 'feedback', 'workflow', 'learning', 'budget', 'evaluation'}, {'task'})
    result = deepcopy(value)
    _object(result['task'], {'game', 'sticky', 'startup'}, {'game'}, 'task')
    game_spec(result['task']['game'])
    result.setdefault('experiment', {'profile': 'a32'})
    _object(result['experiment'], {'profile', 'rollout_frames'}, {'profile'}, 'experiment')
    backend = method_profile(result['experiment']['profile'], result['task']['game'])['backend']
    result['learner'] = {**DEFAULT_LEARNER, **({'model': DEFAULT_OPENCODE_MODEL} if backend == 'opencode' else {}), **result.get('learner', {})}
    _object(result['learner'], {'model', 'reasoning', 'backend', 'context', 'transport', 'context_view'}, {'model', 'reasoning'}, 'learner')
    for k in ('model', 'reasoning'):
        if not isinstance(result['learner'][k], str) or not result['learner'][k].strip():
            raise ValueError('explicit model and reasoning required')
    result.setdefault('workflow', {})
    _object(result['workflow'], {'validation'}, label='workflow')
    result.setdefault('learning', {})
    _object(result['learning'], {'variation', 'breadth'}, label='learning')
    if result['learning'].get('variation', 'native') not in ('fixed', 'native'):
        raise ValueError('learning.variation must be fixed or native')
    if result['learning'].get('variation') == 'native' and game_spec(result['task']['game']).get('native_variation') is False:
        raise ValueError('game has no relevant native seed variation; choose fixed learning')
    if 'breadth' in result['learning']:
        _positive(result['learning']['breadth'], 'learning.breadth')
    result['budget'] = {**DEFAULT_BUDGET, **result.get('budget', {})}
    _object(result['budget'], DEFAULT_BUDGET, label='budget')
    for k,v in result['budget'].items(): _positive(v, 'budget.' + k)
    if 'feedback' in result:
        _object(result['feedback'], {'mode'}, {'mode'}, 'feedback')
        if result['feedback']['mode'] not in ('blind', 'scalar', 'trajectory'):
            raise ValueError('unsupported feedback mode')
    if result.get('evaluation') is not None:
        result['evaluation'] = validate_evaluation(result['evaluation'])
    return result


def compile_run(config):
    config = validate_run(config)
    name = config['experiment']['profile']
    if 'feedback' in config:
        if name not in ('evaluate-blind', 'evaluate-scalar', 'evaluate-trajectory'):
            raise ValueError('feedback selection requires evaluate-only profile')
        name = 'evaluate-' + config['feedback']['mode']
        config['experiment']['profile'] = name
    p = method_profile(name, config['task']['game'])
    if 'evaluation' not in config:
        config['evaluation'] = validate_evaluation({'starts': {'fixed' if game_spec(p['game']).get('native_variation') is False else 'fresh': p['final_panel_size']}, 'frames': p['final_max_decisions'] * 4})
    if p['controller'] == 'controlled-search' and p['game'] != 'kingkong':
        raise ValueError('current external search brief supports kingkong only')
    p.update(learning_seconds=config['budget']['seconds'], learning_native_frames=config['budget']['frames'])
    if 'sticky' in config['task']:
        p['sticky_probability'] = config['task']['sticky']
    if 'startup' in config['task']:
        if config['task']['startup'] not in ('none', 'natural'):
            raise ValueError('startup must be none or natural')
        natural = config['task']['startup'] == 'natural'
        p['startup_noops'] = {'min': 0, 'max': 30, 'distribution': 'uniform', 'seed_xor': 2776244262} if natural else None
        p['native_seed_mapping'] = 'direct' if natural else 'v4-split-first'
        if natural and p['sticky_probability']:
            raise ValueError('natural startup and sticky actions are separate dynamics conditions')
    learner = config['learner']
    if 'backend' in learner and learner['backend'] != p['backend']:
        raise ValueError('choose an explicit supported backend profile')
    if 'context' in learner:
        if p['backend'] != 'codex' or p.get('source_runtime_commit'):
            raise ValueError('context override requires the ordinary Codex adapter')
        if learner['context'] == 'original': p.pop('learner_context', None)
        elif learner['context'] == 'isolated':
            p['learner_context'] = method_profile('a32', p['game'])['learner_context']
            p['capsule']['resources'].update({k:v for k,v in method_profile('a32',p['game'])['capsule']['resources'].items() if k.startswith('trusted/')})
        else: raise ValueError('context must be original or isolated')
    if 'transport' in learner or 'context_view' in learner:
        if p['backend'] != 'opencode': raise ValueError('OpenCode options require OpenCode')
        options = p['backend_options']
        if learner.get('transport', options['transport']) != options['transport']:
            raise ValueError('select opencode-shell or opencode-native to change tool transport')
        if 'context_view' in learner: options['context_profile'] = learner['context_view']
    if config['workflow'].get('validation') == 'none':
        kind = p['panel_contract']['reusable_kind']
        p['panels'] = {kind: p['panels'][kind]}
        p['panel_contract']['prerequisites'] = {}
        p['completion']['required_folds'] = {}
    elif config['workflow'].get('validation', 'method') != 'method':
        raise ValueError('validation must be method or none')
    if config['learning']:
        if p.get('information_contract') or p['controller'] == 'controlled-search':
            raise ValueError('this feedback/controller protocol fixes development panel sizes')
        kind = p['panel_contract']['reusable_kind']
        breadth = 1 if config['learning'].get('variation') == 'fixed' else config['learning'].get('breadth', len(p['panels'][kind]))
        if config['learning'].get('variation') == 'fixed' and config['learning'].get('breadth', 1) != 1:
            raise ValueError('fixed development variation requires breadth one')
        # Protected panels follow the reusable pool; no seed lists are public input.
        cursor = breadth
        p['panels'][kind] = list(range(breadth))
        for group, folds in p['panels'].items():
            if group != kind:
                for i,fold in enumerate(folds):
                    folds[i] = list(range(cursor, cursor+len(fold))); cursor += len(fold)
        p['panel_contract']['max_reusable_seeds'] = max(breadth, p['panel_contract']['max_reusable_seeds'])
        p['panel_contract']['max_selection_seeds'] = max(breadth, p['panel_contract']['max_selection_seeds'])
    if 'rollout_frames' in config['experiment']:
        n = config['experiment']['rollout_frames']; _positive(n, 'rollout_frames')
        if n % 4 or p.get('interaction_contract', {}).get('arm') != 'rollout':
            raise ValueError('rollout_frames requires rollout profile and repeat-four alignment')
        p['interaction_contract']['rollout_max_decisions'] = n // 4
        p['interaction_contract']['kind'] = 'bounded-access-v1'
    # Infrastructure capacities are generated from the effective budget, never user fields.
    p['history_capacity'] = 'per-million-frames' if not p.get('storage_contract') and not p.get('foundation_contract') else p['history_capacity']
    if p.get('storage_contract') or p.get('foundation_contract'):
        from .foundation_storage import storage_contract
        from .foundation_telemetry import telemetry_contract
        target = p.get('foundation_contract', p)
        target['storage_contract'] = storage_contract.profile(p['learning_native_frames'])
        target['storage_contract_sha256'] = storage_contract.identity(target['storage_contract'])
        target['public_history_bytes'] = target['storage_contract']['history_bytes']
        if target.get('telemetry_contract'):
            target['telemetry_contract'] = telemetry_contract.profile(p['learning_native_frames'])
            target['telemetry_contract_sha256'] = telemetry_contract.identity(target['telemetry_contract'])
        if target is not p:
            target['native_frame_budget'] = p['learning_native_frames']; target['learning_seconds'] = p['learning_seconds']
    if p['backend'] == 'opencode' and p['backend_options']['transport'] == 'native':
        bridge = p['backend_options']['bridge_contract']; bridge['folds'] = list(p['panels'])
        bridge['exploration_seeds'] = p['panels']['exploration']
    if p.get('paper_profile'):
        p['paper_profile'].update(development_frames=p['learning_native_frames'], prefinal_seconds=p['learning_seconds'])
    from .resources import asset
    for logical in p['capsule']['resources']:
        if not asset(p, logical).is_file():
            raise ValueError('Required capsule component unavailable: ' + logical + ' for ' + p['game'])
    validate_profile(p)
    return ResolvedRecipe(canonical({'schema_version': 2, 'run': config, 'profile': p,
        'model': learner['model'], 'reasoning_effort': learner['reasoning']}))
