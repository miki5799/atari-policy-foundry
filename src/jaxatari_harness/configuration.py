"""Grouped research inputs and one defaults resolver; evaluations are configured separately."""
from copy import deepcopy
from hashlib import sha256

import json

from .installation import SIMULATORS, simulator
from .recipes import ResolvedRecipe, canonical
from .resources import game_spec, public_assets
from .scoring import validate_return
from .tool_offers import OFFERS

# Strong policies can keep scoring well past 108K frames, the usual Atari cap
# (Frostbite broad8 Rollout, Kangaroo). A capped score can also mean a stuck policy,
# so inspect capped episodes. Ask the user before changing it.
DEFAULT_EPISODE_CAP_FRAMES = 800_000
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


# Games whose evaluations wait for a research decision. Only an explicit request (`--allow-held`)
# with an evaluation config written for the game (`"game": "<game>"`, which older configs lack) runs one.
HELD_GAMES = {'venture': 'slow policies outlive the per-episode timeout; cap and timeout are undecided'}


def check_held(game, config, allow, *, reserved=False):
    """Refuse an evaluation of a held game unless explicitly requested with a config naming it.

    Executing an existing reservation (`reserved`) needs only the explicit request."""
    if game not in HELD_GAMES or (reserved and allow):
        return
    if not allow:
        raise SystemExit(f'{game} evaluations are held ({HELD_GAMES[game]}); request one explicitly '
                         f'with --allow-held and a config containing "game": "{game}"')
    if (config or {}).get('game') != game:
        raise SystemExit(f'{game} evaluations need a config written for {game} ("game": "{game}"); '
                         'older configs are not accepted')


def validate_evaluation(value):
    _object(value, {'metric', 'starts', 'frames', 'cap_frames', 'sticky', 'startup', 'mods', 'simulator', 'game'},
            {'metric'}, label='evaluation')
    result = {'starts': {'fresh': 20}, **deepcopy(value)}
    _return({key: result[key] for key in ('metric', 'frames') if key in result}, 'evaluation')
    if result['metric'] == 'episode_return':
        result['cap_frames'] = _aligned_frames(
            result.get('cap_frames', DEFAULT_EPISODE_CAP_FRAMES), 'evaluation.cap_frames')
    elif 'cap_frames' in result:
        raise ValueError('evaluation.cap_frames is only for episode_return')
    starts = result['starts']
    if not isinstance(starts, dict) or len(starts) != 1:
        raise ValueError('evaluation starts requires fresh count, development selection or explicit panel')
    kind, count = next(iter(starts.items()))
    if kind == 'panel':
        if (not isinstance(count, list) or not count
                or any(type(s) is not int or not 100_000_000 <= s < 2**32 for s in count)
                or len(set(count)) != len(count)):
            raise ValueError('evaluation panel requires distinct held-out uint32 seeds')
        result['starts'] = {'panel': list(count)}
    elif kind in ('fresh', 'development'):
        _positive(count, 'evaluation episode count')
    else:
        raise ValueError('evaluation starts must be fresh or development count, or panel')
    if 'sticky' in result and (type(result['sticky']) not in (int,float) or not 0 <= result['sticky'] <= 1):
        raise ValueError('invalid evaluation sticky probability')
    if 'startup' in result:
        _choice(result['startup'], ('none', 'noops'), 'evaluation.startup')
    if 'simulator' in result:
        _choice(result['simulator'], tuple(SIMULATORS), 'evaluation.simulator')
    if 'mods' in result:
        mods = result['mods']
        if not isinstance(mods, list) or not mods or any(not isinstance(m, str) or not m.strip() for m in mods):
            raise ValueError('evaluation.mods must be a nonempty list of mod names')
        result['mods'] = list(mods)
    return result


INSTRUCTIONS = ('free', 'model', 'repair', 'hypothesis')
# What each neutral study profile may use: the broker offer, the feedback and the learner transport.
# L0 and L1 have no learner tools: the host submits (L0) or tests and reports (L1) every reply.
STUDY_CONDITIONS = {
    'apf-l0-prior': ('none', 'blind', 'host'),
    'apf-l1-iterative': ('policy-tests', 'trajectory', 'host'),
    'apf-a-native': ('policy-tests', 'trajectory', 'native'),
    'apf-b-shell': ('policy-tests', 'trajectory', 'native+shell'),
    'apf-c-native-game': ('interactive', 'trajectory', 'native'),
    'apf-d-shell-game': ('interactive', 'trajectory', 'native+shell'),
}


def startup_protocol(game, mode):
    return {'activation': game_spec(game).get('activation'),
            'noop_native_frames': [0, 30] if mode == 'noops' else None,
            'seed_protocol': 'atari-wrapper-v1'}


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
    validate_return(value['metric'], value.get('frames'), label=label)
    if 'frames' in value and value['metric'] == 'episode_return':
        raise ValueError(label + '.frames is only for horizon_return')
    return dict(value)


def _aligned_frames(value, label):
    _positive(value, label)
    if value % 4:
        raise ValueError(label + ' must be divisible by action repeat four')
    return value


def _learner(config, contract):
    options = _section(config, 'learner', {'backend': 'codex', 'reasoning': 'xhigh'},
                       allowed={'backend', 'model', 'reasoning', 'context', 'transport', 'context_view',
                                'profile', 'provider', 'compaction'})
    backend = _choice(options['backend'], ('codex', 'opencode', 'radix'), 'learner.backend')
    if backend == 'radix':
        from .backends.radix.compaction import default_method, parse_method
        from .backends.radix.context import (route, retries, PROFILES, STUDY_PROFILES, DEFAULT_PROFILE,
                                              LEARNER_TOOLS, allowed_model, parse_provider)
        _object(config['learner'], {'backend', 'model', 'reasoning', 'transport', 'profile', 'provider',
                                    'compaction'},
                {'model', 'reasoning'}, label='radix harness')
        learner_profile = _choice(options.get('profile', DEFAULT_PROFILE), PROFILES, 'learner.profile')
        provider = parse_provider(options['provider']) if 'provider' in options else None
        if provider is not None and learner_profile not in ('codex-0.160-direct', *STUDY_PROFILES):
            raise ValueError('learner.provider requires learner.profile "codex-0.160-direct" or an APF study profile')
        model = options['model']
        if not allowed_model(model):
            raise ValueError('radix harness requires an explicit Responses API model ID')
        reasoning = _choice(options['reasoning'], ('none', 'minimal', 'low', 'medium', 'high', 'xhigh', 'max'),
                            'learner.reasoning')
        if provider is not None and provider.get('api') == 'claude-messages':
            from .backends.radix.claude import EFFORTS
            _choice(reasoning, EFFORTS, 'learner.reasoning on the Claude route')
        if learner_profile in STUDY_PROFILES:
            tools, feedback, transport = STUDY_CONDITIONS[learner_profile]
            if contract['tools'] != tools or contract['feedback'] != feedback or contract['test_mode'] != 'sync':
                raise ValueError(f'{learner_profile} requires tools="{tools}", feedback="{feedback}", tests.mode="sync"')
            if tools == 'interactive' and contract['panels'].get('fresh'):
                raise ValueError(learner_profile + ' requires fixed starts')  # game_reset takes Train start IDs
            if learner_profile == 'apf-l1-iterative' and (contract['test_frames'] == 'chosen'
                                                          or contract['panels'].get('fresh')
                                                          or contract['panels'].get('validation')):
                raise ValueError('apf-l1-iterative requires fixed starts, starts.validation_panels=0 '
                                 'and a fixed tests.frames')
            expected_transport = transport
            if 'transport' in options and options['transport'] != expected_transport:
                raise ValueError(learner_profile + ' requires learner.transport=' + expected_transport)
            contract.update(backend=backend, model=model, reasoning_effort=reasoning, transport=expected_transport,
                            model_route=route(learner_profile, provider), model_retries=retries(learner_profile, provider),
                            learner_profile=learner_profile, learner_limits={},
                            learner_tools=LEARNER_TOOLS[learner_profile],
                            policy_format='single-file', selection='submitted-or-last-tested',
                            information_projection='study-v1')
        else:
            _choice(options.get('transport', 'shell'), ('shell',), 'learner.transport')
            contract.update(backend=backend, model=model, reasoning_effort=reasoning, transport='shell',
                            model_route=route(learner_profile, provider), model_retries=retries(learner_profile, provider),
                            learner_profile=learner_profile, learner_limits={},
                            learner_tools=LEARNER_TOOLS[learner_profile])
        model_route = contract['model_route']
        contract['compaction'] = parse_method(options.get('compaction', default_method(model_route)), model_route)
        if provider is not None:
            contract['model_provider'] = provider
        return
    if {'profile', 'provider', 'compaction'} & options.keys():
        raise ValueError('learner.profile, learner.provider and learner.compaction require radix')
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
    if tools == 'none':
        if feedback != 'blind':
            raise ValueError('tools="none" has no feedback; set feedback="blind"')
    elif tools != 'policy-tests' and feedback != 'trajectory':
        raise ValueError('interactive tools require trajectory feedback')
    instructions = _choice(config.get('instructions', 'free'), INSTRUCTIONS, 'instructions')
    if ((instructions == 'repair' and tools not in ('instruments', 'hypotheses'))
            or (instructions == 'hypothesis' and tools != 'hypotheses')):
        raise ValueError('instructions require the corresponding experiment tools')
    journal = _choice(config.get('journal', 'off'), ('off', 'notes', 'structured'), 'journal')
    if journal == 'structured' and tools == 'policy-tests':
        raise ValueError('structured journal requires interactive tools')
    # Learners choose each test's length by default; a fixed length stays selectable.
    tests = _section(config, 'tests', {'mode': 'sync' if tools in ('policy-tests', 'none') else 'async',
                                      'frames': 'chosen'})
    mode = _choice(tests['mode'], ('sync', 'async'), 'tests.mode')
    if tools in ('policy-tests', 'none') and mode != 'sync':
        raise ValueError(tools + ' requires synchronous execution')
    frames = tests['frames']
    if frames != 'chosen':
        _aligned_frames(frames, 'tests.frames')
    contract.update(id=tools, selection='learner-submitted', tools=tools, feedback=feedback,
                    instructions=instructions, journal=journal, test_mode=mode, test_frames=frames,
                    objective=_return(config.get('objective'), 'objective'), panels=_development(config),
                    policy_format='python-bundle')
    _learner(config, contract)


def _search(config, contract):
    _object(config, {'task', 'search', 'learner', 'budget'}, {'task', 'search'})
    arm = _choice(config['search'], ('independent', 'revision'), 'search')
    from .controllers.search_contracts import PANEL_FRAMES, search_contract
    search = contract['search_contract'] = search_contract('R' if arm == 'revision' else 'S')
    contract.update(id='search-' + arm, backend='codex', selection=search['selection'],
                    generation_tools=[], policy_format='python-bundle', test_frames=PANEL_FRAMES,
                    objective={'metric': 'horizon_return', 'frames': PANEL_FRAMES})
    options = _section(config, 'learner', DEFAULT_LEARNER)
    if any(not isinstance(value, str) or not value.strip() for value in options.values()):
        raise ValueError('nonempty learner model and reasoning required')
    contract.update(model=options['model'], reasoning_effort=options['reasoning'])


def compile_run(config):
    _object(config, {'task', 'learner', 'tools', 'feedback', 'instructions', 'journal', 'starts',
                     'tests', 'objective', 'budget', 'search'}, {'task'})
    task = config['task']
    _object(task, {'game', 'sticky', 'startup', 'simulator'}, {'game'}, 'task')
    game = task['game']
    sticky = task.get('sticky', 0.0)
    if type(sticky) not in (int, float) or not 0 <= sticky <= 1:
        raise ValueError('task.sticky must be a probability')
    mode = _choice(task.get('startup', 'noops'), ('none', 'noops'), 'task.startup')
    name = _choice(task.get('simulator', 'jaxtari-v1'), tuple(SIMULATORS), 'task.simulator')
    startup = startup_protocol(game, mode)
    search = 'search' in config
    budget = _section(config, 'budget', DEFAULT_BUDGET)
    for key, value in budget.items():
        _positive(value, 'budget.' + key)
    contract = {
        'game': game, 'controller': 'controlled-search' if search else 'autonomous',
        'action_repeat': 4, 'sticky_probability': sticky, 'simulator': name,
        'startup': startup,
        'learning_native_frames': budget['frames'], 'learning_seconds': budget['seconds'],
    }
    simulator(contract)  # refuses an unsupported choice
    if search:
        _search(config, contract)
    else:
        _autonomous(config, contract)
    for name, path in public_assets(contract).items():
        if not path.is_file():
            raise ValueError('required capsule resource unavailable: ' + name + ' for ' + game)
    return ResolvedRecipe(canonical({'schema_version': 3, 'contract': contract}))
