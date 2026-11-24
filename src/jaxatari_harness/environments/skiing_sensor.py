"""Current-screen Skiing sensor: sprite boxes as drawn, clipped to the visible slope.

Native positions are sprite centres; the renderer pads sprite groups to a common
size anchored top-left, so boxes use the real sprite sizes at that anchor.
"""
from pathlib import Path
import numpy as np
import jax.numpy as jnp
from jaxatari.rendering.jax_rendering_utils import get_base_sprite_dir
from .projection import IDS, row, hud

# Skier sprite shown for each of the 10 native headings (sprite 8 is the fallen skier).
SKIER_SPRITE = (0, 1, 2, 3, 3, 4, 4, 5, 6, 7)


class SkiingSensor:
    def __init__(self, env):
        self.c = env.consts
        base = Path(get_base_sprite_dir()) / 'skiing'
        def size(name): return np.load(base / (name + '.npy')).shape[:2][::-1]
        skiers = [size(f'skiier_{i}') for i in range(8)] + [size('skier_fallen')]
        self.skiers = jnp.array(skiers, jnp.int32)
        self.skier_pad = tuple(int(v) for v in np.max(skiers, axis=0))
        self.tree = size('tree_0')
        self.mogul = size('mogul')
        blue, red = size('checkered_flag_blue'), size('checkered_flag_red')
        self.flag_pad = tuple(int(v) for v in np.maximum(blue, red))
        self.flags = jnp.array([blue, red], jnp.int32)

    def rows(self, s):
        c = self.c
        # Black side borders and the white bands above and below the slope hide sprites.
        x0, x1, y0, y1 = c.border_left, c.screen_width - c.border_right, 32, c.screen_height - 32
        def box(cat, x, y, w, h, active=True):
            left, top = jnp.maximum(x, x0), jnp.maximum(y, y0)
            right, bottom = jnp.minimum(x + w, x1), jnp.minimum(y + h, y1)
            return row(cat, left, top, jnp.maximum(right - left, 0), jnp.maximum(bottom - top, 0),
                       active & (right > left) & (bottom > top))
        fallen = (s.skier_fell > 0) & (s.collision_type >= 1) & (s.collision_type <= 3)
        sprite = jnp.where(fallen, 8, jnp.array(SKIER_SPRITE)[jnp.clip(s.skier_pos, 0, 9)])
        skier = row('Player', s.skier_x.astype(jnp.int32) - self.skier_pad[0] // 2,
                    c.skier_y - self.skier_pad[1] // 2, *self.skiers[sprite],
                    orientation=jnp.where(fallen, -1, sprite))
        # The final gate (slot 1 once 18 gates have passed) uses the red flag sprite.
        red = (jnp.arange(c.max_num_flags) == 1) & (s.gates_seen >= 18)
        fw, fh = self.flags[red.astype(jnp.int32)].T
        fx = s.flags[:, 0].astype(jnp.int32) - self.flag_pad[0] // 2
        fy = s.flags[:, 1].astype(jnp.int32) - self.flag_pad[1] // 2
        flag_cat = jnp.where(red, IDS['RedFlag'], IDS['BlueFlag'])
        seconds = s.step_count // 60
        return [
            skier,
            box(flag_cat, fx, fy, fw, fh),
            box(flag_cat, fx + c.flag_distance, fy, fw, fh),
            box('Tree', s.trees[:, 0].astype(jnp.int32) - self.tree[0] // 2,
                s.trees[:, 1].astype(jnp.int32) - self.tree[1] // 2, *self.tree),
            box('Mogul', s.moguls[:, 0].astype(jnp.int32) - self.mogul[0] // 2,
                s.moguls[:, 1].astype(jnp.int32) - self.mogul[1] // 2, *self.mogul),
            hud('GatesLeft', jnp.clip(s.successful_gates, 0, 99)),
            hud('Time', seconds % 600),
        ]
