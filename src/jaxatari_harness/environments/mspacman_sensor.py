"""Current rendered maze and sprite semantics; no navigation/collision tables.

Coordinator-owned perception code. Boxes are sprite envelopes, not masks.
"""
from importlib import import_module

import numpy as np
import jax.numpy as jnp
from .projection import IDS, row, hud


def wall_rectangles(mask):
    """Losslessly merge equal horizontal runs in adjacent raster rows."""
    rectangles, previous = [], {}
    for y, pixels in enumerate(mask):
        edges = np.flatnonzero(np.diff(np.r_[False, pixels, False]))
        current = {}
        for left, right in zip(edges[::2], edges[1::2]):
            key = (int(left), int(right))
            if key in previous:
                index = previous[key]
                rectangles[index][3] += 1
            else:
                index = len(rectangles)
                rectangles.append([int(left), y, int(right-left), 1])
            current[key] = index
        previous = current
    return np.asarray(rectangles, dtype=np.int32).reshape(-1, 4)


def sprite(category, positions, shape, active=True):
    positions = jnp.atleast_2d(positions).astype(jnp.int32)
    x, y = positions[:, 0], positions[:, 1] - 1
    h, w = shape
    left, top = jnp.maximum(x, 0), jnp.maximum(y, 0)
    right, bottom = jnp.minimum(x+w, 160), jnp.minimum(y+h, 210)
    return row(category, left, top, jnp.maximum(right-left, 0),
               jnp.maximum(bottom-top, 0), active & (right > left) & (bottom > top))


class MsPacmanSensor:
    def __init__(self, env, package):
        self.env = env
        self.level_maze = import_module(package + '.games.jax_mspacman').get_level_maze
        renderer = env.renderer
        # These are color rasters used for the displayed background, never DOF_MAZES.
        layouts = [wall_rectangles(bg == int(renderer.wall_id))
                   for bg in np.asarray(renderer.MAZE_BACKGROUNDS)]
        padded = np.zeros((len(layouts), max(map(len, layouts)), 5), np.int32)
        for i, rectangles in enumerate(layouts):
            padded[i, :len(rectangles), :4] = rectangles
            padded[i, :len(rectangles), 4] = 1
        self.walls = jnp.asarray(padded)
        self.player_shape = renderer.PACMAN_MASKS.shape[-2:]
        self.ghost_shape = renderer.SHAPE_MASKS['ghosts'].shape[-2:]
        self.fruit_shape = renderer.SHAPE_MASKS['fruit'].shape[-2:]

    def rows(self, state):
        walls = self.walls[self.level_maze(state.level.id)]
        gx, gy = jnp.meshgrid(jnp.arange(18), jnp.arange(14), indexing='ij')
        power = jnp.asarray(self.env.consts.POWER_PELLET_TILES, dtype=jnp.int32)
        blinking_frame = (state.step_count & 8) != 0
        # Match renderer colors; random/chase/scatter/returning/enjailed all
        # use the ordinary sprite. Do not export their distinct native modes.
        modes = state.ghosts.modes
        ghost_categories = jnp.where((modes == 3) | (modes == 4),
            jnp.where((modes == 4) & blinking_frame, IDS['WhiteGhost'], IDS['BlueGhost']),
            jnp.array([IDS[c] for c in ('Blinky','Pinky','Inky','Sue')]))
        fruit_category = jnp.array([IDS[c] for c in
            ('Cherry','Strawberry','Orange','Pretzel','Apple','Pear','Banana')])[state.fruit.type]
        return [
            row('Wall', walls[:,0], walls[:,1], walls[:,2], walls[:,3], walls[:,4]),
            row('Pellet', gx*8+jnp.where(gx<9,8,12), gy*12+9, 4, 2, state.level.pellets),
            row('PowerPellet', power[:,0]*4+4, power[:,1]*4+6, 4, 7,
                state.level.power_pellets & blinking_frame),
            sprite('Player', state.player.position, self.player_shape),
            sprite(ghost_categories, state.ghosts.positions, self.ghost_shape),
            sprite(fruit_category, state.fruit.position, self.fruit_shape, state.fruit.spawned),
            hud('PlayerScore', state.score % (10 ** self.env.consts.MAX_SCORE_DIGITS)),
            hud('Lives', jnp.clip(state.lives-1, 0, self.env.consts.MAX_LIVE_COUNT)),
        ]
