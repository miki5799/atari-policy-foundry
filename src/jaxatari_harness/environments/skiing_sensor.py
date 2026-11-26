"""Skiing: JAXtari's native objects plus the right flag of each gate and the clock.

Native reports one box per gate, at its left flag; the right flag is drawn
flag_distance pixels further right. Native orientation indexes an eight-angle
table with skier_pos, which has ten headings; the orientation here is the angle
of the sprite drawn for that heading.
"""
import jax.numpy as jnp
from .projection import obj, row, hud

# Drawn sprite of each skier_pos (jax_skiing's renderer) and that sprite's angle.
SPRITE = jnp.array([0, 1, 2, 3, 3, 4, 4, 5, 6, 7])
ANGLES = jnp.array([270.0, 292.5, 315.0, 337.5, 22.5, 45.0, 67.5, 90.0])


class SkiingSensor:
    def __init__(self, env, sprites):
        self.c = env.consts

    def rows(self, s, o):
        f = o.flags
        right_x = f.x + self.c.flag_distance
        p = o.skier
        heading = ANGLES[SPRITE[jnp.clip(s.skier_pos, 0, 9)]]
        return [row('Player', p.x, p.y, p.width, p.height, p.active, heading), obj('Flag', f),
                row('Flag', right_x, f.y, f.width, f.height, f.active & (right_x < self.c.screen_width)),
                obj('Tree', o.trees), obj('Mogul', o.moguls),
                hud('Score', jnp.clip(o.successful_gates, 0, 99)), hud('Clock', s.step_count // 60)]
