"""Asteroids: JAXtari's native objects."""
from .projection import obj, hud


class AsteroidsSensor:
    def __init__(self, env, sprites):
        pass

    def rows(self, s, o):
        return [obj('Player', o.player, orientation=True), obj('Asteroid', o.asteroids),
                obj('PlayerMissile', o.missiles), hud('PlayerScore', o.score), hud('Lives', o.lives)]
