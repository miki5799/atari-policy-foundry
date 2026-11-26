"""Breakout: JAXtari's native objects, with the ball shown only once served."""
from .projection import obj, hud


class BreakoutSensor:
    def __init__(self, env, sprites):
        pass

    def rows(self, s, o):
        return [obj('Player', o.player),
                # Native reports the ball also before FIRE, when it is not drawn.
                obj('Ball', o.ball, active=o.ball.active * (s.game_started != 0)),
                obj('Block', o.blocks_top), obj('Block', o.blocks_mid), obj('Block', o.blocks_bot),
                hud('PlayerScore', o.score), hud('Live', o.lives)]
