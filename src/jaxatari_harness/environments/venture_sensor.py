"""Venture: JAXtari's native objects plus the drawn walls of the current hall or room."""
import numpy as np
import jax.numpy as jnp
from .mspacman_sensor import wall_rectangles
from .projection import IDS, obj, row, hud

SCREENS = (("map", "room1", "room2", "room3", "room4"), ("map2", "room21", "room22", "room23", "room24"))


class VentureSensor:
    def __init__(self, env, sprites):
        layouts = []
        for world in SCREENS:
            for name in world:
                image = np.load(sprites / 'venture' / (name + '.npy'))
                layouts.append(wall_rectangles(image[..., :3].any(axis=-1) & (image[..., 3] > 0)))
        padded = np.zeros((len(layouts), max(map(len, layouts)), 5), np.int32)
        for i, rectangles in enumerate(layouts):
            padded[i, :len(rectangles), :4] = rectangles
            padded[i, :len(rectangles), 4] = 1
        self.walls = jnp.asarray(padded)

    def rows(self, s, o):
        walls = self.walls[(s.world_level - 1) * 5 + s.current_level]
        hall = s.current_level == 0
        return [row('Wall', walls[:, 0], walls[:, 1], walls[:, 2], walls[:, 3], walls[:, 4]),
                obj('Player', o.player), obj(jnp.where(hall, IDS['Hallmonsters'], IDS['Enemy']), o.monsters),
                obj('Hallmonsters', o.chaser), obj('Door', o.portals), obj('Collectable', o.chest),
                # The moving walls of the first room (OCAtari's Wall).
                obj('Wall', o.lasers), obj('Shot', o.projectile),
                hud('Score', o.score), hud('Life', o.lives)]
