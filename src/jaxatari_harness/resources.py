"""Shared game documents and generic capsule components."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]



def game_spec(game):
    import json
    if not isinstance(game, str) or not game.isidentifier():
        raise ValueError('invalid game identifier')
    return json.loads((ROOT / 'configs/games' / game / 'game.json').read_text())


def asset(profile, name):
    relative = profile['capsule']['resources'][name].replace('{{GAME}}', profile['game'])
    path = ROOT / relative
    if not path.resolve().is_relative_to((ROOT / 'configs').resolve()):
        raise ValueError('capsule resource must remain within configs')
    return path


def text(profile, name):
    return asset(profile, name).read_text().replace('{{GAME}}', profile['game']).replace(
        '{{GAME_TITLE}}', game_spec(profile['game']).get('title', profile['game']))
