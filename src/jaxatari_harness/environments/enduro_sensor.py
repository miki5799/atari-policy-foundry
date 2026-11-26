"""Current-screen Enduro sensor: road spans, cars and HUD exactly as drawn.

Night and fog hide things the renderer does not draw: fog hides the road and cars
above FOG_Y, and nothing about cars beyond the drawn slots is exported.
"""
import numpy as np
import jax.numpy as jnp
from .projection import row, hud

ROAD_STEP = 6
ROAD_TOP = 50       # first track scanline (sky height)
BAR_Y = 154         # the black bottom bar hides everything from here down
FLAGS_SIZE = (32, 9)
PLAYER_SIZE = (16, 11)


class EnduroSensor:
    def __init__(self, env, sprites):
        self.env, self.c = env, env.consts

    def rows(self, s):
        c = self.c
        fog = s.weather_index == c.fog_weather_index
        def box(cat, x, y, w, h, active=True):
            left, top = jnp.maximum(x, 0), jnp.maximum(y, 0)
            right, bottom = jnp.minimum(x + w, c.screen_width), jnp.minimum(y + h, BAR_Y)
            return row(cat, left, top, jnp.maximum(right - left, 0), jnp.maximum(bottom - top, 0),
                       active & (right > left) & (bottom > top))
        # One horizontal span per sampled scanline, from the left to the right boundary line.
        left, right = self.env.renderer._generate_viewable_track_lookup(
            s.track_top_x, s.track_top_x_curve_offset)
        k = np.arange(0, c.track_height, ROAD_STEP)
        y = ROAD_TOP + k
        road = box('Road', left[k], y, right[k] - left[k] + 1, 1, ~fog | (y >= c.fog_height))
        cars = s.visible_opponent_positions.astype(jnp.int32)
        cars_y = cars[:, 1]
        car = box('Opponent', cars[:, 0], cars_y, c.car_widths, c.car_heights,
                  (cars[:, 0] != -1) & (cars_y < BAR_Y - 1) & (~fog | (cars_y >= c.fog_height)))
        # Night 2 looks exactly like night 1, so both report the same weather.
        weather = jnp.where(s.weather_index == 14, 12, s.weather_index)
        passed = s.level_passed > 0
        return [
            road, car,
            box('Player', s.player_x.astype(jnp.int32), s.player_y.astype(jnp.int32), *PLAYER_SIZE),
            box('LevelFlags', c.score_start_x - 9, c.score_start_y - 1, *FLAGS_SIZE, passed),
            hud('Distance', jnp.floor(s.distance * 10).astype(jnp.int32) % 100000),
            row('CarsLeft', 0, 0, 0, 0, ~passed, value=jnp.clip(s.cars_to_pass, 0, 999), hud=1),
            hud('Day', jnp.clip(s.level, 0, 9)),
            hud('Weather', weather),
        ]
