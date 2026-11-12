"""Grouped research inputs, one defaults resolver, independent evaluations."""
from copy import deepcopy
from hashlib import sha256

import json
import re

from .recipes import ResolvedRecipe, canonical
from .resources import game_spec, public_assets
from .tool_offers import OFFERS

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


def validate_evaluation(value):
    _object(value, {'metric', 'starts', 'frames', 'sticky', 'startup', 'upstream_commit'}, {'metric'}, label='evaluation')
    result = {'starts': {'fresh': 20}, **deepcopy(value)}
    if result['metric'] not in ('horizon_return', 'episode_return'):
        raise ValueError('evaluation.metric must be horizon_return or episode_return')
    if result['metric'] == 'horizon_return':
        _positive(result.get('frames'), 'evaluation.frames')
        if result['frames'] % 4:
            raise ValueError('evaluation frames must be divisible by action repeat four')
    elif 'frames' in result:
        raise ValueError('episode_return has no scoring frame horizon')
    starts = result['starts']
    if not isinstance(starts, dict) or len(starts) != 1:
        raise ValueError('evaluation starts requires fresh count OR development selection')
    kind, count = next(iter(starts.items()))
    if kind not in ('fresh', 'fixed', 'development'):
        raise ValueError('evaluation starts must be fresh, fixed or development count')
    _positive(count, 'evaluation episode count')
    if 'sticky' in result and (type(result['sticky']) not in (int,float) or not 0 <= result['sticky'] <= 1):
        raise ValueError('invalid evaluation sticky probability')
    if 'startup' in result:
        _choice(result['startup'], ('none', 'noops'), 'evaluation.startup')
    if 'upstream_commit' in result:
        commit = result['upstream_commit']
        if not isinstance(commit, str) or not re.fullmatch(r'[0-9a-f]{40}', commit):
            raise ValueError('evaluation.upstream_commit must be an exact installed Git commit')
    return result


INSTRUCTIONS = ('free', 'model', 'repair', 'hypothesis')
UPSTREAM_COMMIT = 'c805a3db961c9d1a503af5791b320965d337b02c'


def startup_protocol(game, mode):
    return {'activation': game_spec(game).get('activation'),
            'noop_native_frames': [1, 30] if mode == 'noops' else None,
            'seed_protocol': 'split-native-sticky-separate-noops-v1'}


def _choice(value, options, label):
    if value not in options:
        raise ValueError(label + ' must be one of ' + ', '.join(options))
    return value


def _section(config, name, defaults, *, allowed=None):
    value = config.get(name, {})
    _object(value, defaults if allowed is None else allowed, label=name)
    return {**defaults, **value}


def _return(value, label):
    _object(value, {'metric', 'frames'}, {'metric'}, label)
    _choice(value['metric'], ('horizon_return', 'episode_return'), label + '.metric')
    if value['metric'] == 'horizon_return':
        _aligned_frames(value.get('frames'), label + '.frames')
    elif 'frames' in value:
        raise ValueError(label + '.frames is only for horizon_return')
    return dict(value)


def _aligned_frames(value, label):
    _positive(value, label)
    if value % 4:
        raise ValueError(label + ' must be divisible by action repeat four')
    return value


def _learner(config, contract):
    options = _section(config, 'learner', {'backend': 'codex', 'reasoning': 'xhigh'},
                       allowed={'backend', 'model', 'reasoning', 'context', 'transport', 'context_view'})
    backend = _choice(options['backend'], ('codex', 'opencode'), 'learner.backend')
    model = options.get('model', DEFAULT_LEARNER['model'] if backend == 'codex' else DEFAULT_OPENCODE_MODEL)
    reasoning = options['reasoning']
    if any(not isinstance(value, str) or not value.strip() for value in (model, reasoning)):
        raise ValueError('nonempty learner model and reasoning required')
    contract.update(backend=backend, model=model, reasoning_effort=reasoning)
    if backend == 'codex':
        if {'transport', 'context_view'} & options.keys():
            raise ValueError('transport and context_view require OpenCode')
        _choice(options.get('context', 'foundation'), ('foundation',), 'learner.context')
        contract['context'] = 'foundation'
    else:
        if 'context' in options:
            raise ValueError('learner.context is a Codex setting')
        transport = _choice(options.get('transport', 'shell'), ('shell', 'native'), 'learner.transport')
        view = _choice(options.get('context_view', 'off'), ('off', 'snapshot'), 'learner.context_view')
        if view == 'snapshot' and transport != 'native':
            raise ValueError('learner.context_view snapshot requires native OpenCode transport')
        contract.update(transport=transport, context_view=view)


def _development(config):
    starts = _section(config, 'starts', {'mode': 'fixed'},
                      allowed={'mode', 'train', 'validation_panels', 'validation_size'})
    if _choice(starts.pop('mode'), ('fixed', 'fresh'), 'starts.mode') == 'fresh':
        if starts:
            raise ValueError('fresh starts have no fixed Train or Validation panels')
        return {'fresh': True}
    starts = {'train': 8, 'validation_panels': 4, 'validation_size': 4, **starts}
    train, count, size = starts['train'], starts['validation_panels'], starts['validation_size']
    _positive(train, 'starts.train')
    if type(count) is not int or count < 0:
        raise ValueError('starts.validation_panels must be a nonnegative integer')
    _positive(size, 'starts.validation_size')
    if train + count * size > 100_000:
        raise ValueError('too many declared development starts')
    return {'train': list(range(train)),
            **({'validation': [list(range(i, i + size)) for i in range(train, train + count * size, size)]}
               if count else {})}


def _autonomous(config, contract):
    tools = _choice(config.get('tools', 'free'), OFFERS, 'tools')
    feedback = _choice(config.get('feedback', 'trajectory'), ('blind', 'scalar', 'trajectory'), 'feedback')
    if tools != 'policy-tests' and feedback != 'trajectory':
        raise ValueError('interactive tools require trajectory feedback')
    instructions = _choice(config.get('instructions', 'free'), INSTRUCTIONS, 'instructions')
    if ((instructions == 'repair' and tools not in ('instruments', 'hypotheses'))
            or (instructions == 'hypothesis' and tools != 'hypotheses')):
        raise ValueError('instructions require the corresponding experiment tools')
    journal = _choice(config.get('journal', 'off'), ('off', 'notes', 'structured'), 'journal')
    if journal == 'structured' and tools == 'policy-tests':
        raise ValueError('structured journal requires interactive tools')
    tests = _section(config, 'tests', {'mode': 'sync' if tools == 'policy-tests' else 'async',
                                      'frames': 100_000 if tools == 'policy-tests' else 12_000})
    mode = _choice(tests['mode'], ('sync', 'async'), 'tests.mode')
    if tools == 'policy-tests' and mode != 'sync':
        raise ValueError('policy-tests requires synchronous execution')
    frames = tests['frames']
    if frames != 'chosen':
        _aligned_frames(frames, 'tests.frames')
    contract.update(id=tools, selection='learner-submitted', tools=tools, feedback=feedback,
                    instructions=instructions, journal=journal, test_mode=mode, test_frames=frames,
                    objective=_return(config.get('objective'), 'objective'), panels=_development(config),
                    policy_format='python-bundle')
    _learner(config, contract)


def _search(config, contract):
    _object(config, {'task', 'search', 'learner', 'budget', 'evaluation'}, {'task', 'search'})
    if contract['game'] != 'kingkong':
        raise ValueError('the retained external search brief requires kingkong')
    arm = _choice(config['search'], ('independent', 'revision'), 'search')
    from .controllers.search_contracts import PANEL_FRAMES
    search = contract['search_contract'] = {
        'arm': 'R' if arm == 'revision' else 'S',
        'k': 4, 'generation_stop_seconds': 900, 'A': 2, 'V': 3,
        'opportunity_accounting': 'debit-before-generation',
        'revision_input': 'own-previous-code-and-A-mean' if arm == 'revision' else 'none',
        'selection': 'external-best-V-mean-lowest-slot-tie',
        'failure_policy': 'retain-consumed-opportunities-no-replacement',
        'private_V_before_generation_ends': False,
    }
    contract.update(id='search-' + arm, backend='codex', selection=search['selection'],
                    generation_tools=[], policy_format='python-bundle',
                    tools='policy-tests', feedback='trajectory', test_mode='async',
                    test_frames=PANEL_FRAMES, journal='off',
                    objective={'metric': 'horizon_return', 'frames': PANEL_FRAMES})
    options = _section(config, 'learner', DEFAULT_LEARNER)
    if any(not isinstance(value, str) or not value.strip() for value in options.values()):
        raise ValueError('nonempty learner model and reasoning required')
    contract.update(model=options['model'], reasoning_effort=options['reasoning'])


def compile_run(config):
    _object(config, {'task', 'learner', 'tools', 'feedback', 'instructions', 'journal', 'starts',
                     'tests', 'objective', 'budget', 'evaluation', 'search'}, {'task'})
    task = config['task']
    _object(task, {'game', 'sticky', 'startup'}, {'game'}, 'task')
    game = task['game']
    sticky = task.get('sticky', 0.0)
    if type(sticky) not in (int, float) or not 0 <= sticky <= 1:
        raise ValueError('task.sticky must be a probability')
    mode = _choice(task.get('startup', 'noops'), ('none', 'noops'), 'task.startup')
    startup = startup_protocol(game, mode)
    search = 'search' in config
    budget = _section(config, 'budget', DEFAULT_BUDGET)
    for key, value in budget.items():
        _positive(value, 'budget.' + key)
    evaluation = config.get('evaluation')
    contract = {
        'game': game, 'controller': 'controlled-search' if search else 'autonomous',
        'action_repeat': 4, 'sticky_probability': sticky, 'upstream_commit': UPSTREAM_COMMIT,
        'startup': startup,
        'learning_native_frames': budget['frames'], 'learning_seconds': budget['seconds'],
        'evaluation': validate_evaluation(evaluation) if evaluation is not None else None,
    }
    if search:
        _search(config, contract)
    else:
        _autonomous(config, contract)
    for name, path in public_assets(contract).items():
        if not path.is_file():
            raise ValueError('required capsule resource unavailable: ' + name + ' for ' + game)
    return ResolvedRecipe(canonical({'schema_version': 3, 'contract': contract}))
