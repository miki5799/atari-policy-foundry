"""One-level composition of supported methods from shared research components."""
from copy import deepcopy
import json

from . import resources


def merge(target, values):
    """Merge mappings; lists and scalar values are complete declarations."""
    for key, value in values.items():
        if isinstance(value, dict) and isinstance(target.get(key), dict):
            merge(target[key], value)
        else:
            target[key] = deepcopy(value)
    return target


def names():
    return json.loads((resources.ROOT / 'configs/methods/catalog.json').read_text())['methods']


def profile(name, game):
    if name not in names():
        raise ValueError('unknown experiment profile: ' + str(name))
    resources.game_spec(game)
    root = resources.ROOT / 'configs/methods'
    declaration = json.loads((root / (name + '.json')).read_text())
    result = {}
    for group in ('tools', 'instructions', 'validation', 'learner'):
        component = declaration[group]
        if not isinstance(component, str) or not component.isidentifier():
            raise ValueError('invalid method component: ' + group)
        merge(result, json.loads((root / 'components' / group / (component + '.json')).read_text()))
    merge(result, declaration['parameters'])
    merge(result, declaration.get('game_overrides', {}).get(game, {}))
    result['game'] = game
    capsule = result['capsule']
    if result['controller'] == 'autonomous':
        capsule['resources']['finish.py'] = 'configs/scaffolds/templates/finish.py'
    capsule['public_files'] = [key for key in capsule['resources']
                               if key != 'SCHEMA.md' and not key.startswith('trusted/')]
    for field in ('GAME.md', 'SCHEMA.md'):
        if field in capsule['resources'] and not resources.asset(result, field).is_file():
            capsule['resources'][field] = f'configs/games/{{{{GAME}}}}/{field}'
    return result
