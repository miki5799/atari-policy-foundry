"""Public game documents, shared capsule files and private adapter assets."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = ROOT / 'configs/scaffolds/templates'
SHARED = ROOT / 'configs/learners/shared'
TRUSTED = {
    'trusted/learner-model-catalog.json': 'b7fef442e226-learner-model-catalog.json',
    'trusted/learner-context-qualification.json': '17060f391b86-learner-context-qualification.json',
    'trusted/learner_context.py': 'f597c68c7f16-learner_context.py',
}


def game_spec(game):
    if not isinstance(game, str) or not game.isidentifier():
        raise ValueError('invalid game identifier')
    return json.loads((ROOT / 'configs/games' / game / 'game.json').read_text())


def public_assets(contract):
    if contract['controller'] == 'controlled-search':
        return {'KINGKONG_BASE_BRIEF.md': TEMPLATES / 'KINGKONG_BASE_BRIEF-search-independent.md'}
    game = ROOT / 'configs/games' / contract['game']
    paths = {'GAME.md': game / 'GAME.md', 'SCHEMA.md': game / 'SCHEMA.md',
             'lab.py': TEMPLATES / 'lab.py', 'finish.py': TEMPLATES / 'finish.py',
             'reports.py': TEMPLATES / 'reports.py',
             'policy_bundle.py': ROOT / 'src/jaxatari_harness/policies/policy_bundle.py'}
    if contract['tools'] != 'policy-tests':
        paths['environment.py'] = TEMPLATES / 'environment.py'
    if contract['tools'] in ('classic', 'instruments', 'hypotheses'):
        paths['predictions.py'] = TEMPLATES / 'predictions.py'
    if contract['tools'] in ('instruments', 'hypotheses'):
        for name in ('instruments.py', 'repair.py', 'INSTRUMENTS.md', 'REPAIR.md'):
            paths[name] = TEMPLATES / name
    if contract['tools'] == 'hypotheses':
        for name in ('hypotheses.py', 'HYPOTHESES.md'):
            paths[name] = TEMPLATES / name
    return paths


def asset(contract, name):
    if name in TRUSTED:
        return SHARED / TRUSTED[name]
    return public_assets(contract)[name]


def text(contract, name):
    game = contract['game']
    return asset(contract, name).read_text().replace('{{GAME}}', game).replace(
        '{{GAME_TITLE}}', game_spec(game).get('title', game))
