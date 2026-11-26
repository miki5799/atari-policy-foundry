"""Enduro: JAXtari's native objects and road values, plus the HUD they lack."""
import jax.numpy as jnp
from .projection import obj, row, hud


class EnduroSensor:
    def __init__(self, env, sprites):
        pass

    def rows(self, s, o):
        curve, left, right = o.road_features[0], o.road_features[1], o.road_features[2]
        return [obj('Player', o.player, active=1), obj('Car', o.enemies),
                # Road shape from native: curve offset at the horizon, distance from the
                # player to each road edge.
                row('RoadCurve', 0, 0, 0, 0, value=jnp.round(curve), hud=1),
                hud('RoadLeft', jnp.round(left)), hud('RoadRight', jnp.round(right)),
                hud('PlayerScore', jnp.floor(s.distance * 10).astype(jnp.int32) % 100000),
                # The counter is replaced by flags once the day's target is reached.
                row('NumberOfCars', 0, 0, 0, 0, s.level_passed <= 0, value=jnp.clip(s.cars_to_pass, 0, 999), hud=1),
                hud('Level', jnp.clip(s.level, 0, 9))]
