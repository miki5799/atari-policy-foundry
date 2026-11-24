"""Current-screen Phoenix sensor: sprites as drawn, not the smaller native hitboxes.

Sprite groups are padded top-left, so each box uses the real size of the frame the
renderer picks, anchored at the draw position. The shield is drawn only every
fourth frame; with four frames per decision that parity never changes, so it is
reported for as long as it is active. Wave type follows (level - 1) % 5:
0 and 1 phoenix formations, 2 and 3 blue/red bats, 4 the boss.
"""
from pathlib import Path
import numpy as np
import jax.numpy as jnp
from jaxatari.rendering.jax_rendering_utils import get_base_sprite_dir
from .projection import IDS, row, hud

PLAYER = ("player/player", "player/player_death_1", "player/player_death_2",
          "player/player_death_3", "player/player_move")
PHOENIX = ("enemy_phoenix/enemy_phoenix", "enemy_phoenix/enemy_phoenix_2", "enemy_phoenix/enemy_phoenix_attack",
           "enemy_phoenix/enemy_phoenix_death_1", "enemy_phoenix/enemy_phoenix_death_2")
BAT_VARIANT = (0, 3, 2, 3, 0, 1, 0)         # wing pose per animation phase
RED_ROWS, GREEN_ROWS = (20, 18, 16, 14, 12, 8, 4), (12, 10, 8, 6, 4)


def boss_blocks():
    """Static layout of the 162 barrier blocks: category, dx, dy, w, h, left/right neighbour."""
    blocks = []
    for r in range(2):
        for c in range(20):
            blocks.append(("BlueBlock", -40 + 4 * c, 2 * r, 4, 2, (0, r, c)))
    for r, n in enumerate(RED_ROWS):
        for c in range(n):
            blocks.append(("RedBlock", -2 * n + 4 * c, 4 + 3 * r, 4, 3, (1, r, c)))
    for r, n in enumerate(GREEN_ROWS):
        for c in range(n):
            if c not in (n // 2 - 1, n // 2):   # the two centre columns are empty
                blocks.append(("GreenBlock", -2 * n + 4 * c, -3 - 3 * r, 4, 3, (2, r, c)))
    key = {b[5]: i for i, b in enumerate(blocks)}
    prev = [key.get((b[5][0], b[5][1], b[5][2] - 1), -1) for b in blocks]
    nxt = [key.get((b[5][0], b[5][1], b[5][2] + 1), -1) for b in blocks]
    return blocks, np.array(prev), np.array(nxt)


class PhoenixSensor:
    def __init__(self, env):
        self.c = env.consts
        base = Path(get_base_sprite_dir()) / 'phoenix'
        def size(name): return np.load(base / (name + '.npy')).shape[:2][::-1]
        sizes = lambda names: jnp.array([size(n) for n in names], jnp.int32)
        self.player = sizes(PLAYER)
        self.player_pad = tuple(int(v) for v in np.max(self.player, axis=0))
        self.phoenix = sizes(PHOENIX)
        self.green = jnp.array(size('enemy_phoenix/green_enemy'), jnp.int32)
        self.shot = {k: size('projectiles/' + k) for k in ('player_projectile', 'enemy_projectile')}
        self.shield = size('ability')
        self.boss = size('boss/boss')
        self.bat_body = size('enemy_bats/bats_blue/bat_blue_main')
        self.bat_death = sizes(['enemy_bats/bats_blue/bat_blue_death_%d' % i for i in (1, 2, 3)])
        wing = ['enemy_bats/bats_blue/bat_blue_left_wing_' + p for p in ('middle', 'up', 'down', 'down_2')]
        self.bat_wing = sizes(wing)
        blocks, prev, nxt = boss_blocks()
        self.prev, self.nxt = jnp.array(prev), jnp.array(nxt)
        self.block_cat = jnp.array([IDS[b[0]] for b in blocks])
        self.block_dx = jnp.array([b[1] for b in blocks])
        self.block_dy = jnp.array([b[2] for b in blocks])
        self.block_size = jnp.array([b[3:5] for b in blocks])
        # Position of every block in the concatenated (blue, red, green) alive arrays.
        red_at, green_at = np.cumsum((0,) + RED_ROWS), np.cumsum((0,) + tuple(n - 2 for n in GREEN_ROWS))
        def slot(kind, r, col):
            if kind == 0: return r * 20 + col
            if kind == 1: return 40 + red_at[r] + col
            n = GREEN_ROWS[r]
            return 132 + green_at[r] + (col if col < n // 2 - 1 else col - 2)
        self.block_alive = jnp.array([slot(*b[5]) for b in blocks])

    def rows(self, s):
        c = self.c
        wave = (s.level - 1) % 5
        # Player: frame chosen like the renderer (death, shielded/moving, idle).
        seg = c.PLAYER_DEATH_DURATION // 3
        death = jnp.where(s.player_death_timer >= 2 * seg, 1, jnp.where(s.player_death_timer >= seg, 2, 3))
        moving = s.player_moving & (((s.step_counter // c.PLAYER_ANIMATION_SPEED) % 2) == 0)
        frame = jnp.where(s.player_dying, death, jnp.where(s.invincibility | moving, 4, 0))
        pw, ph = self.player[frame]
        px, py = s.player_x.astype(jnp.int32), s.player_y.astype(jnp.int32)
        rows = [row('Player', px, py, pw, ph, s.player_dying | (s.player_respawn_timer <= 0))]
        # The shot is not drawn while it overlaps the (padded) player sprite.
        sw, sh = self.shot['player_projectile']
        bx, by = s.projectile_x.astype(jnp.int32), s.projectile_y.astype(jnp.int32)
        inside = (bx + sw > px) & (bx < px + self.player_pad[0]) & (by + sh > py) & (by < py + self.player_pad[1])
        rows.append(row('PlayerMissile', bx, by, sw, sh, (s.projectile_x > -1) & ~inside))
        aw, ah = self.shield
        rows.append(row('Shield', px + (self.player_pad[0] - aw) // 2, py + (self.player_pad[1] - ah) // 2,
                        aw, ah, s.invincibility))
        boss_level = wave == 4
        ew, eh = self.shot['enemy_projectile']
        shot_visible = (s.enemy_projectile_y > -1) & (
            ~boss_level | (s.enemy_projectile_y >= s.enemies_y[0].astype(jnp.int32) + c.BOSS_PROJECTILE_Y_OFFSET
                           + c.BOSS_PROJECTILE_RENDER_DELAY_PX))
        rows.append(row('EnemyMissile', s.enemy_projectile_x.astype(jnp.int32),
                        s.enemy_projectile_y.astype(jnp.int32), ew, eh, shot_visible))
        # Phoenix ships.
        ex, ey = s.enemies_x.astype(jnp.int32), s.enemies_y.astype(jnp.int32)
        present = (s.enemies_x > -1) & (s.enemies_y < c.HEIGHT + 10)
        tol = 0.5
        vertical = (s.phoenix_do_attack & (s.enemies_y < s.phoenix_attack_target_y - tol)) \
            | (s.phoenix_do_attack & (s.enemies_y > s.phoenix_attack_target_y + tol)) \
            | (s.phoenix_returning & (jnp.abs(s.enemies_y - s.phoenix_original_y) > tol))
        toggle = ((s.step_counter // c.ENEMY_ANIMATION_SPEED) % 2) == 0
        dying = s.phoenix_dying
        pframe = jnp.where(dying, jnp.where(s.phoenix_death_timer <= c.ENEMY_DEATH_DURATION // 2, 4, 3),
                           jnp.where(vertical, 2, jnp.where(toggle, 0, 1)))
        green = (wave == 1) & ~dying & ~vertical
        pw, ph = jnp.where(green[:, None], self.green, self.phoenix[pframe]).T
        phoenix = (wave <= 1) & present
        rows.append(row(jnp.where(green, IDS['GreenPhoenix'], IDS['Phoenix']), ex, ey, pw, ph, phoenix))
        # Bats: body plus the wings that are still attached, flapping with the wave animation.
        bat = ((wave == 2) | (wave == 3)) & present
        bat_dying = s.bat_dying
        poses = jnp.array(BAT_VARIANT)[((s.step_counter // 8) % 7 + s.bat_anim_phase_offset) % 7]
        seg = c.ENEMY_DEATH_DURATION // 3
        dw, dh = self.bat_death[jnp.where(s.bat_death_timer > 2 * seg, 0, jnp.where(s.bat_death_timer > seg, 1, 2))].T
        bw, bh = self.bat_body
        cat = jnp.where(wave == 2, IDS['BlueBat'], IDS['RedBat'])
        rows.append(row(cat, jnp.where(bat_dying, ex - c.WING_WIDTH, ex), ey,
                        jnp.where(bat_dying, dw, bw), jnp.where(bat_dying, dh, bh), bat))
        ww, wh = self.bat_wing[poses].T
        alive = bat & ~bat_dying
        rows.append(row('BatWing', ex - c.WING_WIDTH, ey + 2, ww, wh, alive & ((s.bat_wings == 2) | (s.bat_wings == -1))))
        rows.append(row('BatWing', ex + c.ENEMY_WIDTH - 1, ey + 2, ww, wh, alive & ((s.bat_wings == 2) | (s.bat_wings == 1))))
        # Boss core and barrier blocks (runs of adjacent blocks in one row are merged).
        boss = s.boss
        active = boss_level & boss.active
        rows.append(row('Boss', (boss.x - c.BOSS_CORE_WIDTH / 2.0).astype(jnp.int32),
                        (boss.y + c.BOSS_CORE_Y_OFFSET).astype(jnp.int32), *self.boss, active))
        alive_all = jnp.concatenate([boss.blue_alive.reshape(-1), boss.red_alive, boss.green_alive]
                                    )[self.block_alive] & active
        length = alive_all.astype(jnp.int32)
        for _ in range(19):
            length = alive_all * (1 + jnp.where(self.nxt >= 0, length[self.nxt], 0))
        start = alive_all & ~jnp.where(self.prev >= 0, alive_all[self.prev], False)
        bossx, bossy = jnp.round(boss.x).astype(jnp.int32), jnp.round(boss.y).astype(jnp.int32)
        rows.append(row(self.block_cat, bossx + self.block_dx, bossy + self.block_dy,
                        self.block_size[:, 0] * length, self.block_size[:, 1], start))
        rows += [hud('PlayerScore', s.score % 100000), hud('Lives', jnp.clip(s.lives, 0, 9))]
        return rows
