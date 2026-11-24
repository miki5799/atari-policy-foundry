"""Current-screen Asteroids sensor: sprite sizes as drawn, clipped to the playfield.

The renderer alternates player/missiles and asteroids between even and odd frames
(Atari flicker). With four frames per decision the parity never changes, so the
flicker is ignored and every live object is reported. Asteroids that are in their
explosion animation are not drawn as asteroids and are left out.
"""
from pathlib import Path
import numpy as np
import jax.numpy as jnp
from jaxatari.rendering.jax_rendering_utils import get_base_sprite_dir
from .projection import IDS, row, hud

ASTEROID_CATEGORIES = ("LargeAsteroid", "LargeAsteroid", "MediumAsteroid", "SmallAsteroid")


class AsteroidsSensor:
    def __init__(self, env):
        self.env, self.c = env, env.consts
        base = Path(get_base_sprite_dir()) / 'asteroids'
        def size(name): return np.load(base / (name + '.npy')).shape[:2][::-1]
        # 16 rotations, then the three explosion frames of the ship.
        self.player = jnp.array([size('player_pos%d' % i) for i in range(16)] +
                                [size('death_player%d' % i) for i in range(3)], jnp.int32)
        # Asteroid state 1..4 (large, large, medium, small); colour does not change the size.
        self.asteroid = jnp.array([size(n) for n in ('asteroid_big1_brown', 'asteroid_big2_brown',
                                                      'asteroid_medium_brown', 'asteroid_small_brown')], jnp.int32)
        self.missile = size('missile1')

    def rows(self, s):
        c = self.c
        # The black bars at the top and bottom hide everything outside the playfield.
        top, bottom = c.WALL_TOP_HEIGHT, c.HEIGHT - c.WALL_BOTTOM_HEIGHT
        def box(cat, x, y, w, h, active=True, orientation=-1):
            left, up = jnp.maximum(x, 0), jnp.maximum(y, top)
            right, down = jnp.minimum(x + w, c.WIDTH), jnp.minimum(y + h, bottom)
            return row(cat, left, up, jnp.maximum(right - left, 0), jnp.maximum(down - up, 0),
                       active & (right > left) & (down > up), orientation)
        t = s.respawn_timer
        frame = jnp.where((t >= 134) & (t < 136), 16, jnp.where((t >= 130) & (t < 134), 17,
                          jnp.where((t >= 126) & (t < 130), 18, s.player_rotation)))
        exploding = frame >= 16
        visible = ((t >= 126) & (t < 136)) | (t == 0)
        pw, ph = self.player[frame]
        a = s.asteroid_states
        size = a[:, 3]
        # The reset state holds zeros here, which would hide asteroid 0; real hits have a size.
        hit = s.colliding_asteroids
        dying = jnp.any((jnp.arange(c.MAX_NUMBER_OF_ASTEROIDS)[:, None] == hit[:, 0]) & (hit[:, 1] > 0), axis=1)
        aw, ah = self.asteroid[jnp.clip(size - 1, 0, 3)].T
        cat = jnp.array([IDS[n] for n in ASTEROID_CATEGORIES])[jnp.clip(size - 1, 0, 3)]
        m = s.missile_states
        return [
            row('Wall', 0, 0, c.WIDTH, top), row('Wall', 0, bottom, c.WIDTH, c.WALL_BOTTOM_HEIGHT),
            box('Player', (s.player_x // 256) * 2, (s.player_y // 256) * 2, pw, ph, visible,
                jnp.where(exploding, -1, s.player_rotation)),
            box('PlayerMissile', m[:, 0], m[:, 1], *self.missile, m[:, 5] > 0),
            box(cat, a[:, 0], a[:, 1], aw, ah, (size != c.INACTIVE) & ~dying),
            hud('PlayerScore', s.score), hud('Lives', jnp.clip(s.lives, 0, c.MAX_LIVES)),
        ]
