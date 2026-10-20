"""Public screen geometry, not native dynamics/intent or collision geometry.

Static boxes below are read from pinned level.npy at render origin (8,39).
Platform runs preserve its six holes; ladders bound the visible rungs.
Dynamic anchors follow renderer placement with semantic (not pixel-tight) sizes.
"""
import jax.numpy as jnp
from .projection import row, IDS

PLATFORMS = ((24,39,112,2),(12,59,136,2),
 (8,83,44,2),(56,83,48,2),(108,83,44,2),(8,107,144,2),
 (8,131,32,2),(44,131,72,2),(120,131,32,2),(8,155,144,2),
 (8,179,48,2),(60,179,40,2),(104,179,48,2),(8,203,144,2),(8,227,144,2))
LADDERS = ((76,43,8,14),(20,63,8,18),(132,63,8,18),(76,87,8,18),
 (12,111,8,18),(140,111,8,18),(76,135,8,18),(12,159,8,18),
 (140,159,8,18),(76,183,8,18),(12,207,8,18),(140,207,8,18))

class KingKongSensor:
    def __init__(self, env):
        self.c = env.consts

    def rows(self, s, o):
        c = self.c
        def box(cat, x, y, w, h, active=1):
            # Only on-screen portions of semantic boxes cross the boundary.
            left, top = jnp.maximum(x, 0), jnp.maximum(y, 0)
            right, bottom = jnp.minimum(x+w, c.WIDTH), jnp.minimum(y+h, c.HEIGHT)
            return row(cat, left, top, jnp.maximum(right-left,0), jnp.maximum(bottom-top,0),
                       active & (right>left) & (bottom>top))
        climbing = (s.player_state == c.PLAYER_CLIMB_IDLE) | (s.player_state == c.PLAYER_CLIMB_UP) | (s.player_state == c.PLAYER_CLIMB_DOWN)
        falling = (s.player_state == c.PLAYER_FALL) | (s.player_state == c.PLAYER_DEAD)
        right = (s.player_state == c.PLAYER_IDLE_RIGHT) | (s.player_state == c.PLAYER_MOVE_RIGHT) | (s.player_state == c.PLAYER_JUMP_RIGHT) | (s.player_state == c.PLAYER_CATAPULT_RIGHT)
        px = s.player_x + jnp.where(climbing,-3,jnp.where(falling,-2,jnp.where(right,-2,-5)))
        rows = [box('Player',px,s.player_y-c.PLAYER_SIZE[1],*c.PLAYER_SIZE,o.player.active),
                box('Kong',s.kong_x,s.kong_y-c.KONG_SIZE[1],*c.KONG_SIZE,s.kong_visible),
                box('Princess',s.princess_x+jnp.where(s.princess_waving,0,-1),s.princess_y-c.PRINCESS_SIZE[1],*c.PRINCESS_SIZE,s.princess_visible),
                box(jnp.where(s.bomb_is_magic,IDS['MagicBomb'],IDS['Bomb']),s.bomb_positions_x,s.bomb_positions_y-c.BOMB_SIZE[1],*c.BOMB_SIZE,s.bomb_active)]
        # Geometry is static and always drawn. The overlay redraws the top bar.
        rows += [row('Platform',*b) for b in PLATFORMS]
        rows += [row('Ladder',*b) for b in LADDERS]
        rows += [row('PlayerScore',0,0,0,0,value=s.score % 10000,hud=1),
                 row('BonusPoints',0,0,0,0,value=jnp.maximum(s.bonus_timer,0)%1000,hud=1),
                 row('Lives',0,0,0,0,active=s.gamestate==c.GAMESTATE_RESPAWN,
                     value=jnp.clip(s.lives,0,c.MAX_LIVES),hud=1)]
        return rows
