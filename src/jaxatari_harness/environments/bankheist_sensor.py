"""Current-screen Bank Heist sensor: the drawn city, cars, banks, dynamite and HUD.

Walls are the non-black parts of the city picture shown for the current map
(city blocks and the two HUD panels), never the hidden collision maps. The
dynamite blinks while it burns; the blink is ignored and it is reported while placed.
"""
from pathlib import Path
import numpy as np
import jax.numpy as jnp
from jaxatari.rendering.jax_rendering_utils import get_base_sprite_dir
from .mspacman_sensor import wall_rectangles
from .projection import row, hud


class BankHeistSensor:
    def __init__(self, env):
        self.c = env.consts
        base = Path(get_base_sprite_dir()) / 'bankheist'
        def size(name): return np.load(base / (name + '.npy')).shape[:2][::-1]
        layouts = []
        for i in range(1, 9):
            image = np.load(base / f'map_{i}.npy')
            layouts.append(wall_rectangles((image[..., :3].any(axis=-1)) & (image[..., 3] > 0)))
        padded = np.zeros((len(layouts), max(map(len, layouts)), 5), np.int32)
        for i, rectangles in enumerate(layouts):
            padded[i, :len(rectangles), :4] = rectangles
            padded[i, :len(rectangles), 4] = 1
        self.walls = jnp.asarray(padded)
        self.car = jnp.array([[size('player_front'), size('player_side')],
                              [size('police_front'), size('police_side')]], jnp.int32)
        self.bank, self.dynamite = size('bank'), size('dynamite_0')
        self.gauge = np.load(base / 'fuel_gauge.npy').shape[:2]   # (w, h): the renderer transposes this file
        self.tank = size('fuel_tank')

    def car_row(self, kind, position, direction, active):
        """Front-facing sprite for up/down is centred in the 8-wide box; side sprites fill it."""
        side = (direction >= 2).astype(jnp.int32)
        w, h = self.car[kind, side].T
        x = position[..., 0] + jnp.where(side == 0, (self.car[kind, 1, 0] - self.car[kind, 0, 0]) // 2, 0)
        # 0 front-facing (up or down), 1 right (also when idle), 2 left
        face = jnp.where(direction <= 1, 0, jnp.where(direction == 3, 2, 1))
        return row('Player' if kind == 0 else 'Police', x, position[..., 1], w, h, active, face)

    def rows(self, s):
        c = self.c
        walls = self.walls[s.map_id % 8]
        player_active = jnp.ones(1, bool)
        rows = [row('Wall', walls[:, 0], walls[:, 1], walls[:, 2], walls[:, 3], walls[:, 4]),
                self.car_row(0, s.player.position[None], s.player.direction[None], player_active),
                self.car_row(1, s.enemy_positions.position, s.enemy_positions.direction,
                             s.enemy_positions.visibility != 0),
                row('Bank', s.bank_positions.position[:, 0], s.bank_positions.position[:, 1],
                    *self.bank, s.bank_positions.visibility != 0)]
        placed = jnp.any(s.dynamite_position != -1)
        rows.append(row('Dynamite', s.dynamite_position[0], s.dynamite_position[1], *self.dynamite, placed))
        # Marker beside the tank: height of the refill the next completed city will give.
        mark = c.TANK_LEVELS[jnp.clip(s.bank_heists, 0, 9)]
        rows.append(row('RefillMarker', c.FUEL_TANK_POSITION[0] + 8, c.FUEL_TANK_POSITION[1] + c.TANK_HEIGHT - mark,
                        *self.gauge, mark > 0))
        fill = jnp.ceil(s.fuel / c.FUEL_CAPACITY * self.tank[1]).astype(jnp.int32)
        rows += [hud('Fuel', fill), hud('Lives', jnp.clip(s.player_lives, 0, c.MAX_LIVES)),
                 row('PlayerScore', 0, 0, 0, 0, value=jnp.sign(s.money) * (jnp.abs(s.money) % 10000), hud=1)]
        return rows
