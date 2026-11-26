"""Current-screen Breakout sensor: walls, paddle, ball, brick runs and HUD as drawn."""
import jax.numpy as jnp
from .projection import IDS, row, hud

BRICKS = ("RedBrick", "OrangeBrick", "BrownBrick", "YellowBrick", "GreenBrick", "BlueBrick")


class BreakoutSensor:
    def __init__(self, env, sprites):
        self.c = env.consts

    def rows(self, s):
        c = self.c
        present = s.blocks == 1
        # Length of the run of bricks that starts at each cell and extends right.
        run, lengths = jnp.zeros(c.NUM_ROWS, jnp.int32), []
        for col in range(c.BLOCKS_PER_ROW - 1, -1, -1):
            run = present[:, col] * (run + 1)
            lengths.append(run)
        lengths = jnp.stack(lengths[::-1], axis=1)
        starts = present & ~jnp.pad(present, ((0, 0), (1, 0)))[:, :-1]
        xs = c.BLOCK_START_X + c.BLOCK_SIZE[0] * jnp.arange(c.BLOCKS_PER_ROW)
        ys = c.BLOCK_START_Y + c.BLOCK_SIZE[1] * jnp.arange(c.NUM_ROWS)[:, None]
        cats = jnp.array([IDS[b] for b in BRICKS])[:, None]
        return [
            row('Wall', 0, c.WALL_TOP_Y, c.WINDOW_WIDTH, c.WALL_TOP_HEIGHT),
            row('Wall', 0, 32, c.WALL_SIDE_WIDTH, 164),
            row('Wall', c.WINDOW_WIDTH - c.WALL_SIDE_WIDTH, 32, c.WALL_SIDE_WIDTH, 163),
            # The paddle sprite is always drawn full width, also when the native
            # state uses the narrower paddle for collisions.
            row('Player', s.player_x, c.PLAYER_START_Y, *c.PLAYER_SIZE),
            row('Ball', s.ball_x, s.ball_y, *c.BALL_SIZE, s.game_started != 0),
            row(cats, xs, ys, c.BLOCK_SIZE[0] * lengths, c.BLOCK_SIZE[1], starts),
            hud('PlayerScore', s.score % 1000),
            hud('Lives', jnp.clip(s.lives, 0, 9)),
        ]
