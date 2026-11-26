"""Bank Heist: JAXtari's native objects plus the drawn city walls they lack.

Walls are the non-black parts of the city picture shown for the current map
(city blocks and the two HUD panels), never the hidden collision maps.
"""
import numpy as np
import jax.numpy as jnp
from .mspacman_sensor import wall_rectangles
from .projection import obj, row, hud


class BankHeistSensor:
    def __init__(self, env, sprites):
        layouts = []
        for i in range(1, 9):
            image = np.load(sprites / 'bankheist' / f'map_{i}.npy')
            layouts.append(wall_rectangles(image[..., :3].any(axis=-1) & (image[..., 3] > 0)))
        padded = np.zeros((len(layouts), max(map(len, layouts)), 5), np.int32)
        for i, rectangles in enumerate(layouts):
            padded[i, :len(rectangles), :4] = rectangles
            padded[i, :len(rectangles), 4] = 1
        self.walls = jnp.asarray(padded)

    def rows(self, s, o):
        walls = self.walls[s.map_id % 8]
        return [row('Wall', walls[:, 0], walls[:, 1], walls[:, 2], walls[:, 3], walls[:, 4]),
                obj('Player', o.player, orientation=True), obj('Police', o.enemies, orientation=True),
                obj('Bank', o.banks), obj('Dynamite', o.dynamite),
                row('Score', 0, 0, 0, 0, value=o.score, hud=1), hud('Life', o.lives), hud('Gas_Tank', o.fuel)]
