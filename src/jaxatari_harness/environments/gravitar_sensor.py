"""Current-screen Gravitar sensor: what the renderer draws in map, planet and arena views.

All coordinates are screen pixels. Native positions are sprite centres; boxes are the
drawn top-left corners and sprite sizes, including the renderer's centred padding of
sprite stacks. Each view exports only its own objects (planets only in the solar map,
terrain, bunkers, tanks and the UFO only inside a planet). Explosion frames are left out.
"""
from pathlib import Path
import numpy as np
import jax.numpy as jnp
from jaxatari.rendering.jax_rendering_utils import get_base_sprite_dir
from .mspacman_sensor import wall_rectangles
from .projection import IDS, row, hud

SHIPS = ('spaceship', 'spaceship_nne', 'spaceship_ne', 'spaceship_nee', 'spaceship_e', 'spaceship_see',
         'spaceship_se', 'spaceship_sse', 'spaceship_s', 'spaceship_ssw', 'spaceship_sw', 'spaceship_sww',
         'spaceship_w', 'spaceship_nww', 'spaceship_nw', 'spaceship_nnw')
TERRAINS = ('terrain1', 'terrain2', 'terrain3', 'terrain4', 'reactor_terrain')
# Map objects by native sprite id: category, sprite file.
MAP_OBJECTS = {21: ('Planet', 'planet1'), 22: ('Planet', 'planet2'), 23: ('Planet', 'planet3'),
               24: ('Planet', 'planet4'), 15: ('Reactor', 'reactor'), 13: ('Obstacle', 'obstacle'),
               14: ('SpawnMarker', 'spawn_location')}
ORANGE, GREEN, ORANGE_FLIPPED = 5, 6, 39      # native bunker sprite ids
REACTOR_ICON, REACTOR_LEVEL = 15, 4


class GravitarSensor:
    def __init__(self, env):
        self.env, self.c = env, env.consts
        base = Path(get_base_sprite_dir()) / 'gravitar'
        def size(name): return np.load(base / (name + '.npy')).shape[:2][::-1]
        self.sizes = {n: jnp.array(size(n), jnp.int32) for n in (
            'enemy_orange', 'enemy_green', 'fuel_tank', 'saucer', 'UFO', 'reactor_destination',
            'ship_bullet', 'enemy_bullet', 'shield', 'ship_thrust', 'ship_thrust_back', 'ship_crash')}
        ships = [size(n) for n in SHIPS]
        self.ship = jnp.array(ships, jnp.int32)
        self.ship_block = tuple(int(v) for v in np.max(ships, axis=0))      # top-left padded group
        # Centred padding of the ship sprites to the largest ship-like sprite.
        self.ship_pad = tuple(int(v) for v in np.max(ships + [size('ship_crash'), size('ship_thrust')], axis=0))
        ids = sorted(MAP_OBJECTS)
        dims = np.zeros((max(ids) + 1, 2), np.int32)
        category = np.zeros(max(ids) + 1, np.int32)
        for i in ids:
            dims[i] = size(MAP_OBJECTS[i][1])
            category[i] = IDS[MAP_OBJECTS[i][0]]
        self.map_dims, self.map_category = jnp.asarray(dims), jnp.asarray(category)
        self.map_pad = tuple(int(v) for v in dims.max(axis=0))
        # Terrain rectangles per planet as drawn: sprite pixels offset to the level position.
        layouts = []
        for level, name in enumerate(TERRAINS):
            image = np.load(base / (name + '.npy'))
            rectangles = wall_rectangles(image[..., :3].any(axis=-1) & (image[..., 3] > 0))
            rectangles[:, 0] += int(env.jax_level_transforms[level][1])
            rectangles[:, 1] += int(env.jax_level_transforms[level][2])
            layouts.append(rectangles)
        padded = np.zeros((len(layouts), max(map(len, layouts)), 5), np.int32)
        for i, rectangles in enumerate(layouts):
            padded[i, :len(rectangles), :4] = rectangles
            padded[i, :len(rectangles), 4] = 1
        self.terrain = jnp.asarray(padded)

    def rows(self, s):
        c = self.c
        sz = self.sizes
        map_view, planet_view, arena_view = s.mode == 0, s.mode == 1, s.mode == 2
        def centred(cat, x, y, w, h, active=True, orientation=-1):
            """Sprite of size (w, h) drawn centred on (x, y)."""
            return row(cat, jnp.round(x - w / 2).astype(jnp.int32), jnp.round(y - h / 2).astype(jnp.int32),
                       w, h, active, orientation)
        def padded(cat, x, y, pad, w, h, active=True):
            """Sprite of size (w, h) centred inside a pad-sized box that is itself centred on (x, y)."""
            return row(cat, jnp.round(x - pad[0] / 2).astype(jnp.int32) + (pad[0] - w) // 2,
                       jnp.round(y - pad[1] / 2).astype(jnp.int32) + (pad[1] - h) // 2, w, h, active)
        rows = []
        # Terrain of the planet being visited.
        t = self.terrain[jnp.clip(s.terrain_bank_idx - 1, 0, 4)]
        rows.append(row('Terrain', t[:, 0], t[:, 1], t[:, 2], t[:, 3], t[:, 4] * (planet_view & (s.terrain_bank_idx >= 1))))
        # Solar map: planets, reactor, obstacle and the start marker; cleared ones are not drawn.
        pid = jnp.clip(s.planets_pi, 0, self.map_dims.shape[0] - 1)
        cleared = s.planets_cleared_mask | ((s.planets_pi == REACTOR_ICON) & s.reactor_destroyed)
        mw, mh = self.map_dims[pid].T
        rows.append(padded(self.map_category[pid], s.planets_px, s.planets_py, self.map_pad, mw, mh,
                           map_view & (s.planets_pi >= 0) & (mw > 0) & ~cleared))
        # Inside a planet.
        tank = s.fuel_tanks
        rows.append(centred('FuelTank', tank.x, tank.y, *sz['fuel_tank'], planet_view & tank.active))
        e = s.enemies
        shown = planet_view & (e.w > 0) & (e.death_timer <= 0)
        rows.append(centred(jnp.where(e.sprite_idx == GREEN, IDS['GreenBunker'], IDS['Bunker']), e.x, e.y,
                            *sz['enemy_orange'], shown, jnp.where(e.sprite_idx == ORANGE_FLIPPED, 1, 0)))
        rows.append(centred('Ufo', s.ufo.x, s.ufo.y, *sz['UFO'], planet_view & s.ufo.alive))
        rows.append(centred('ReactorTarget', s.reactor_dest_x, s.reactor_dest_y, *sz['reactor_destination'],
                            planet_view & (s.terrain_sprite_idx == 16) & s.reactor_dest_active))
        # Saucer on the map and in the arena.
        rows.append(centred('Saucer', s.saucer.x, s.saucer.y, *sz['saucer'], (map_view | arena_view) & s.saucer.alive))
        # Shots, in every view.
        rows.append(centred('PlayerMissile', s.bullets.x, s.bullets.y, *sz['ship_bullet'], s.bullets.alive))
        rows.append(centred('EnemyMissile', s.enemy_bullets.x, s.enemy_bullets.y, *sz['enemy_bullet'],
                            s.enemy_bullets.alive))
        # Ship: orientation 0..15 clockwise from north (the drawn sprite); a crashing ship has none.
        ship, crash = s.state, s.crash_timer > 0
        w, h = self.ship[ship.angle_idx]
        bw, bh = self.ship_block
        pw, ph = self.ship_pad
        cx = jnp.round(ship.x - pw / 2).astype(jnp.int32)
        cy = jnp.round(ship.y - ph / 2).astype(jnp.int32)
        cw, ch = sz['ship_crash']
        rows.append(row('Player', jnp.where(crash, cx, cx + (pw - bw) // 2), jnp.where(crash, cy, cy + (ph - bh) // 2),
                        jnp.where(crash, cw, w), jnp.where(crash, ch, h), True,
                        jnp.where(crash, -1, ship.angle_idx)))
        fw, fh = sz['ship_thrust']
        flame_x = ship.x - jnp.cos(ship.angle) * 5.0
        flame_y = ship.y - jnp.sin(ship.angle) * 5.0
        rows.append(padded('ThrusterFlame', flame_x, flame_y, self.ship_pad, fw, fh, ship.is_thrusting & ~crash))
        rows.append(centred('Shield', ship.x, ship.y, *sz['shield'], s.shield_active))
        tractor = s.shield_active & planet_view & ((s.terrain_sprite_idx != 16) | s.allow_tractor_in_reactor)
        rows.append(centred('TractorBeam', ship.x, ship.y + 8.0, *sz['ship_thrust_back'], tractor))
        rows += [hud('Fuel', s.fuel.astype(jnp.int32) % 100000), hud('PlayerScore', s.score.astype(jnp.int32) % 1000000),
                 hud('Lives', jnp.clip(s.lives, 0, c.MAX_LIVES))]
        rows.append(row('ReactorTimer', 0, 0, 0, 0, planet_view & (s.current_level == REACTOR_LEVEL),
                        value=jnp.clip(s.reactor_timer // 60, 0, 99), hud=1))
        return rows
