"""Gravitar: JAXtari's native objects plus the player's shots, shield, score and reactor timer.

OCAtari has no Gravitar. Map objects are classified by their native sprite id, and
planets already cleared are not drawn.
"""
import numpy as np
import jax.numpy as jnp
from .projection import IDS, obj, row, hud

MAP_CATEGORY = np.full(25, IDS['Planet'], np.int32)
MAP_CATEGORY[13], MAP_CATEGORY[14], MAP_CATEGORY[15] = IDS['Obstacle'], IDS['SpawnMarker'], IDS['Reactor']
REACTOR_ICON, REACTOR_LEVEL = 15, 4


class GravitarSensor:
    def __init__(self, env, sprites):
        self.c = env.consts
        base = sprites / 'gravitar'
        def size(name): return np.load(base / (name + '.npy')).shape[:2][::-1]
        self.bullet, self.shield = size('ship_bullet'), size('shield')
        self.map_category = jnp.asarray(MAP_CATEGORY)

    def rows(self, s, o):
        def centred(cat, x, y, w, h, active):
            return row(cat, jnp.round(x - w / 2).astype(jnp.int32), jnp.round(y - h / 2).astype(jnp.int32), w, h, active)
        p = o.planets
        cleared = s.planets_cleared_mask | ((s.planets_pi == REACTOR_ICON) & s.reactor_destroyed)
        ship = s.state
        return [row('Player', o.ship.x, o.ship.y, o.ship.width, o.ship.height, o.ship.active, ship.angle_idx),
                obj('Bunker', o.enemies), obj('FuelTank', o.fuel_tanks), obj('Saucer', o.saucer), obj('Ufo', o.ufo),
                obj(self.map_category[jnp.clip(p.visual_id, 0, 24)], p, active=p.active * ~cleared),
                obj('EnemyMissile', o.projectiles), obj('Terrain', o.terrain), obj('ReactorTarget', o.reactor_destination),
                centred('PlayerMissile', s.bullets.x, s.bullets.y, *self.bullet, s.bullets.alive),
                centred('Shield', ship.x, ship.y, *self.shield, s.shield_active),
                hud('Lives', o.lives), hud('Fuel', o.fuel.astype(jnp.int32) % 100000),
                hud('PlayerScore', s.score.astype(jnp.int32) % 1000000),
                row('ReactorTimer', 0, 0, 0, 0, (s.mode == 1) & (s.current_level == REACTOR_LEVEL),
                    value=jnp.clip(s.reactor_timer // 60, 0, 99), hud=1)]
