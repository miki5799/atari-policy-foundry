"""Current-screen Venture sensor: only the screen being drawn (hall or one room).

Walls come from the drawn picture of the current hall or room. Doorway transitions,
other rooms, monster spawn tables and kill bonuses are not exported. Sprite boxes use
the real sprite sizes at the renderer's anchors (centre offsets, truncated to pixels).
"""
from pathlib import Path
import numpy as np
import jax.numpy as jnp
from jaxatari.rendering.jax_rendering_utils import get_base_sprite_dir
from .mspacman_sensor import wall_rectangles
from .projection import row, hud

SCREENS = (("map", "room1", "room2", "room3", "room4"), ("map2", "room21", "room22", "room23", "room24"))
MONSTERS = ((("main_map_monster",) * 2 + ("monster2", "monster3", "monster4")),
            ("main_map_monster2", "monster21", "monster22", "monster23", "monster24"))
CHESTS = (("reward1", "reward2", "reward3", "reward4"), ("reward21", "reward22", "reward23", "reward24"))


class VentureSensor:
    def __init__(self, env):
        self.env, self.c = env, env.consts
        base = Path(get_base_sprite_dir()) / 'venture'
        def size(name): return np.load(base / (name + '.npy')).shape[:2][::-1]
        layouts = []
        for world in SCREENS:
            for name in world:
                image = np.load(base / (name + '.npy'))
                layouts.append(wall_rectangles(image[..., :3].any(axis=-1) & (image[..., 3] > 0)))
        padded = np.zeros((len(layouts), max(map(len, layouts)), 5), np.int32)
        for i, rectangles in enumerate(layouts):
            padded[i, :len(rectangles), :4] = rectangles
            padded[i, :len(rectangles), 4] = 1
        self.walls = jnp.asarray(padded)
        self.monster = jnp.array([[size(n) for n in world] for world in MONSTERS], jnp.int32)
        self.chest = jnp.array([[size(n) for n in world] for world in CHESTS], jnp.int32)
        self.player = jnp.array([size('player_dot'), size('player_detailed')], jnp.int32)
        self.chaser = size('chaser')
        self.dot = size('player_dot')
        self.laser_span = tuple(int(v) for v in np.asarray(self.c.LASER_ROOM_SPAN))
        self.laser_thickness = int(self.c.LASER_THICKNESS)

    def rows(self, s):
        c = self.c
        world, level = s.world_level - 1, s.current_level
        room = level > 0
        def box(cat, x, y, w, h, active=True, orientation=-1):
            left, top = jnp.maximum(x, 0), jnp.maximum(y, 0)
            right, bottom = jnp.minimum(x + w, c.SCREEN_WIDTH), jnp.minimum(y + h, c.SCREEN_HEIGHT)
            return row(cat, left, top, jnp.maximum(right - left, 0), jnp.maximum(bottom - top, 0),
                       active & (right > left) & (bottom > top), orientation)
        walls = self.walls[world * 5 + level]
        # Only monsters belonging to the current screen are drawn.
        g = world * 5 + level
        index = jnp.arange(c.TOTAL_MONSTERS)
        here = (index >= c.LEVEL_OFFSETS[g]) & (index < c.LEVEL_OFFSETS[g + 1]) & s.monsters.active
        mw, mh = self.monster[world, level]
        chest_active = room & s.chests_active[jnp.maximum(level - 1, 0)] \
            & (s.collected_chest_in_current_visit != level - 1)
        chest_at = c.CHEST_POSITIONS[g]
        cw, ch = self.chest[world, jnp.maximum(level - 1, 0)]
        pw, ph = self.player[room.astype(jnp.int32)]
        p = s.player
        # Player sprite: dot on the hall map, detailed figure in a room.
        dot_dx, dot_dy = int(c.PLAYER_DOT_RENDER_WIDTH / 2), int(c.PLAYER_DOT_RENDER_HEIGHT / 2)
        px = (p.x - jnp.where(room, int(c.PLAYER_DETAILED_RENDER_WIDTH / 2), dot_dx)).astype(jnp.int32)
        py = (p.y - jnp.where(room, int(c.PLAYER_DETAILED_RENDER_HEIGHT / 2), dot_dy)).astype(jnp.int32)
        # The aiming dot trails the player in rooms until a shot is in flight.
        aim_x = p.x + p.last_dx * (c.PLAYER_DETAILED_RENDER_WIDTH / 2 + c.AIMING_DOT_OFFSET)
        aim_y = p.y + p.last_dy * (c.PLAYER_DETAILED_RENDER_HEIGHT / 2 + c.AIMING_DOT_OFFSET)
        # Four lasers exist only in the first room of the first world.
        lasers = (level == 1) & (world == 0)
        x0, x1, y0, y1 = self.laser_span
        pos, thick = s.lasers.positions, self.laser_thickness
        laser_x = jnp.array([pos[0] - thick / 2, pos[1] - thick / 2, x0, x0]).astype(jnp.int32)
        laser_y = jnp.array([y0, y0, pos[2] - thick / 2, pos[3] - thick / 2]).astype(jnp.int32)
        laser_w = jnp.array([thick, thick, x1 - x0, x1 - x0])
        laser_h = jnp.array([y1 - y0, y1 - y0, thick, thick])
        r = c.PROJECTILE_RADIUS
        return [
            row('Wall', walls[:, 0], walls[:, 1], walls[:, 2], walls[:, 3], walls[:, 4]),
            box('Enemy', (s.monsters.x - 3).astype(jnp.int32), (s.monsters.y - 5).astype(jnp.int32), mw, mh, here),
            box('Chaser', (s.chaser.x - 2).astype(jnp.int32), (s.chaser.y - 7).astype(jnp.int32), *self.chaser, s.chaser.active),
            box('Treasure', (chest_at[0] - 3).astype(jnp.int32), (chest_at[1] - 5).astype(jnp.int32), cw, ch, chest_active),
            box('Laser', laser_x, laser_y, laser_w, laser_h, lasers),
            box('Player', px, py, pw, ph),
            box('PlayerMissile', (s.projectile.x - r).astype(jnp.int32), (s.projectile.y - r).astype(jnp.int32),
                2 * r, 2 * r, s.projectile.active),
            box('AimDot', (aim_x - dot_dx).astype(jnp.int32), (aim_y - dot_dy).astype(jnp.int32),
                *self.dot, room & ~s.projectile.active),
            hud('PlayerScore', s.score % 1000000), hud('Lives', jnp.clip(s.lives - 1, 0, 3)),
        ]
