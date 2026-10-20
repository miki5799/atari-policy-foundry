"""Explicit public transport declarations; no policy or scientific gate logic."""
from copy import deepcopy

OPERATIONS = frozenset({'status', 'evaluate', 'evaluation_job', 'history', 'probe',
                        'validate_submission', 'write_stop', 'research_extension'})
RPC = {'status': {'status': [None]}, 'evaluate': {'evaluation': ['submit']},
       'evaluation_job': {'evaluation': ['result', 'cancel', 'release']},
       'history': {'experiment': ['history']}, 'probe': {'probe': [None]},
       'validate_submission': {'status': [None]}}
JOURNAL_HOOKS = ('append-only-research-records', 'exact-source-submission', 'accepted-source-freeze')
TOOL_NAMES = {operation: 'research_' + operation for operation in OPERATIONS}
TOOL_NAMES['evaluate'] = 'research_evaluate'
TOOL_NAMES['research_extension'] = 'research'


def bridge_contract(value):
    """Return only fields consumed by the immutable public bridge/plugin."""
    keys = {'operations', 'folds', 'exploration_seeds', 'required_research_artifacts',
            'stop_rule', 'research_methods'}
    if not isinstance(value, dict) or set(value) - keys:
        raise ValueError('native bridge requires an explicit public bridge_contract')
    result = deepcopy(value)
    for key in ('operations', 'folds', 'exploration_seeds', 'required_research_artifacts'):
        if not isinstance(result.get(key), list):
            raise ValueError('bridge_contract requires ' + key)
    operations = result['operations']
    if (not operations or len(set(operations)) != len(operations)
            or not set(operations) <= OPERATIONS):
        raise ValueError('unknown or duplicate native bridge operation')
    folds = result['folds']
    if (any(not isinstance(item, str) or not item for item in folds)
            or len(set(folds)) != len(folds)
            or ('evaluate' in operations and 'exploration' not in folds)):
        raise ValueError('invalid public development fold contract')
    seeds = result['exploration_seeds']
    if (any(type(seed) is not int or not 0 <= seed < 2**32 for seed in seeds)
            or len(set(seeds)) != len(seeds) or ('evaluate' in operations and not seeds)):
        raise ValueError('invalid public exploration seeds')
    for name in result['required_research_artifacts']:
        if not isinstance(name, str) or not name or '/' in name or '\\' in name or name in ('.', '..'):
            raise ValueError('research artifact names must be capsule-local filenames')
    if result.get('stop_rule') not in ('v4-voluntary', 'none'):
        raise ValueError('native bridge requires an explicit stop_rule')
    if 'write_stop' in operations and result['stop_rule'] != 'v4-voluntary':
        raise ValueError('write_stop requires its historical v4 rule')
    methods = result.setdefault('research_methods', [])
    if (not isinstance(methods, list) or any(method not in ('declare', 'result', 'context', 'submit') for method in methods)
            or len(set(methods)) != len(methods)
            or bool(methods) != ('research_extension' in operations)):
        raise ValueError('research extension requires its separate method contract')
    return result


def required_rpc(contract):
    result = {}
    for operation in contract['operations']:
        for op, methods in RPC.get(operation, {}).items():
            result.setdefault(op, set()).update(methods)
    # Context projection is public status for integrated mode, public journal
    # context for full/compact. Both are explicit requests, never private reads.
    if contract['research_methods']:
        result['research'] = set(contract['research_methods'])
    return result


def validate_broker_contract(contract, broker, *, context_profile='legacy'):
    """An advertisement is an interface declaration, not functional evidence."""
    advertised = getattr(broker, 'public_contract', None)
    if not isinstance(advertised, dict):
        raise ValueError('native OpenCode requires broker.public_contract advertisement')
    if not set(contract['folds']) <= set(advertised.get('folds', [])):
        raise ValueError('native bridge requires unsupported development folds')
    needed = required_rpc(contract)
    if context_profile == 'legacy':
        needed.setdefault('status', set()).add(None)
    for op, methods in needed.items():
        if not methods <= set(advertised.get('rpc', {}).get(op, [])):
            raise ValueError('native bridge requires unsupported public RPC: ' + op)
    if contract['research_methods'] and not set(JOURNAL_HOOKS) <= set(advertised.get('journal_hooks', [])):
        raise ValueError('journal tools require separate broker journal/submission/freeze hooks')
