"""Skiing: JAXtari's native objects plus the right flag of each gate and the clock.

Native reports one box per gate, at its left flag; the right flag is drawn
flag_distance pixels further right.
"""
import jax.numpy as jnp
from .projection import obj, row, hud


class SkiingSensor:
    def __init__(self, env, sprites):
        self.c = env.consts

    def rows(self, s, o):
        f = o.flags
        right_x = f.x + self.c.flag_distance
        return [obj('Player', o.skier, orientation=True), obj('Flag', f),
                row('Flag', right_x, f.y, f.width, f.height, f.active & (right_x < self.c.screen_width)),
                obj('Tree', o.trees), obj('Mogul', o.moguls),
                hud('Score', jnp.clip(o.successful_gates, 0, 99)), hud('Clock', s.step_count // 60)]
