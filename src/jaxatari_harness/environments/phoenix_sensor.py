"""Phoenix: JAXtari's native objects plus the player's shield they lack.

The shield is drawn only every fourth frame; with four frames per decision that
parity never changes, so it is reported for as long as it is active.
"""
import numpy as np
import jax.numpy as jnp
from .projection import IDS, obj, row, hud

BLOCKS = jnp.array([IDS[c] for c in ('Boss_Block_Blue', 'Boss_Block_Red', 'Boss_Block_Green')])


class PhoenixSensor:
    def __init__(self, env, sprites):
        base = sprites / 'phoenix'
        def size(name): return np.load(base / (name + '.npy')).shape[:2][::-1]
        players = [size(n) for n in ('player/player', 'player/player_death_1', 'player/player_death_2', 'player/player_death_3', 'player/player_move')]
        self.player_pad = tuple(int(v) for v in np.max(players, axis=0))
        self.shield = size('ability')

    def rows(self, s, o):
        bats = (s.level % 5 == 3) | (s.level % 5 == 4)
        aw, ah = self.shield
        px, py = s.player_x.astype(jnp.int32), s.player_y.astype(jnp.int32)
        return [obj('Player', o.player), obj('Player_Projectile', o.player_projectile),
                obj('Enemy_Projectile', o.enemy_projectiles),
                obj(jnp.where(bats, IDS['Bat'], IDS['Phoenix']), o.enemies),
                obj('Boss', o.boss), obj(BLOCKS[jnp.clip(o.boss_blocks.visual_id, 0, 2)], o.boss_blocks),
                row('Shield', px + (self.player_pad[0] - aw) // 2, py + (self.player_pad[1] - ah) // 2,
                    aw, ah, s.invincibility),
                hud('Score', o.player_score), hud('Life', o.lives)]
