"""Versioned semantic current-screen sensor, not pixel-exact OCAtari emulation.

Only this explicit allowlist crosses the trusted boundary. Native object.state,
movement velocities, raw info, future timers, RNG and global room tables do not.
See SENSOR.md for visibility/geometry limits and every state-derived addition.
"""
import importlib
import jax.numpy as jnp

from ..installation import sprite_directory

CATEGORIES = (
    "Player", "Opponent", "Ball", "PlayerScore", "OpponentScore", "Lives",
    "Obstacle", "Bear", "IceWhite", "IceBlue", "IglooProgress", "Temperature",
    "SnowGoose", "Fish", "Crab", "Clam", "Platform", "Ladder", "Fruit",
    "Bell", "Child", "FallingCoconut", "Monkey", "ThrownCoconut", "Time",
    "Enemy", "Item", "Conveyor", "Door", "Rope", "Key", "Gem", "Amulet",
    "Sword", "Torch", "Skull", "Spider", "Snake", "InventoryKeys",
    "InventorySwords", "InventoryTorch", "InventoryAmulet",
    "Wall", "Pellet", "PowerPellet", "Blinky", "Pinky", "Inky", "Sue",
    "BlueGhost", "WhiteGhost", "Cherry", "Strawberry", "Orange", "Pretzel",
    "Apple", "Pear", "Banana",
    "Kong", "Princess", "Bomb", "MagicBomb", "BonusPoints",
    "Diver", "Shark", "Submarine", "SurfaceSubmarine", "PlayerMissile",
    "EnemyMissile", "OxygenBar", "CollectedDivers",
    # DonkeyKong f00d4e95869338cc282c772eca804678339b4096 and Asterix
    # 98059e74c84bf253352a4858da6ce8691debac00, common/projection.py.
    "Hammer", "Barrel", "Fireball", "Rivet", "Girlfriend",
    "Lyre", "Cauldron", "Helmet", "Shield", "Lamp", "BoarLeg", "Mug",
    # Skiing, Gravitar, Venture, Bank Heist, Asteroids, Enduro, Breakout, Phoenix.
    "RedBrick", "OrangeBrick", "BrownBrick", "YellowBrick", "GreenBrick", "BlueBrick",
    "Tree", "Mogul", "BlueFlag", "RedFlag", "GatesLeft",
    "Road", "Distance", "CarsLeft", "LevelFlags", "Day", "Weather",
    "Phoenix", "GreenPhoenix", "BlueBat", "RedBat", "BatWing", "Boss",
    "BlueBlock", "RedBlock", "GreenBlock",
    "LargeAsteroid", "MediumAsteroid", "SmallAsteroid",
    "Police", "Bank", "Dynamite", "RefillMarker", "Fuel",
    "Treasure", "Chaser", "Laser", "AimDot",
    "Terrain", "Planet", "Reactor", "SpawnMarker", "FuelTank", "Bunker", "GreenBunker", "Ufo",
    "ReactorTarget", "Saucer", "ThrusterFlame", "TractorBeam", "ReactorTimer",
)
IDS = {name: i for i, name in enumerate(CATEGORIES)}


def row(category, x, y, width, height, active=1, orientation=-1, value=-1, hud=0):
    if isinstance(category, str): category = IDS[category]
    fields = jnp.broadcast_arrays(*[jnp.atleast_1d(jnp.asarray(v)) for v in
        (category, x, y, width, height, active, orientation, value, hud)])
    return jnp.stack([v.reshape(-1) for v in fields], axis=1).astype(jnp.float32)


def obj(category, o, *, orientation=False, active=None, dy=0):
    return row(category, o.x, o.y + dy, o.width, o.height,
               o.active if active is None else active,
               o.orientation if orientation else -1)


def hud(category, value):
    return row(category, 0, 0, 0, 0, value=jnp.maximum(value, 0), hud=1)


# Games whose sensor class lives in <game>_sensor.py and exports rows(state).
SENSOR_CLASSES = {"skiing": "SkiingSensor", "gravitar": "GravitarSensor",
                  "venture": "VentureSensor", "bankheist": "BankHeistSensor", "asteroids": "AsteroidsSensor",
                  "enduro": "EnduroSensor", "breakout": "BreakoutSensor", "phoenix": "PhoenixSensor"}


class Projector:
    def __init__(self, game, env, package):
        self.game, self.env = game, env
        sprites = sprite_directory(package)
        self.version = "jaxatari-" + game + "-semantic-objects-v1"
        if game == "seaquest":
            self.version = "jaxatari-seaquest-objects-v1"
        if game in SENSOR_CLASSES:
            module = importlib.import_module("." + game + "_sensor", __package__)
            self._sensor = getattr(module, SENSOR_CLASSES[game])(env, sprites)
        if game == "kingkong":
            from .kingkong_sensor import KingKongSensor
            self._kingkong = KingKongSensor(env)
        if game == "mspacman":
            from .mspacman_sensor import MsPacmanSensor
            self._mspacman = MsPacmanSensor(env, package)
        if game == "donkeykong":
            from .donkeykong_sensor import DonkeyKongSensor
            self._donkeykong = DonkeyKongSensor(env, sprites)

    def pack(self, state):
        if self.game in SENSOR_CLASSES:
            return jnp.concatenate(self._sensor.rows(state)).reshape(-1)
        o = self.env._get_observation(state)
        if self.game == "donkeykong":
            rows = self._donkeykong.rows(state, o)
        elif self.game == "kingkong":
            rows = self._kingkong.rows(state, o)
        elif self.game == "pong":
            rows = [obj("Player", o.player), obj("Opponent", o.enemy), obj("Ball", o.ball),
                    hud("PlayerScore", o.score_player), hud("OpponentScore", o.score_enemy)]
        elif self.game == "asterix":
            # Exact v2 source branch: visible character/collectible vocabulary,
            # screen-edge masks and the full-screen wave interstitial.
            ax = jnp.array([IDS[c] for c in ("Cauldron", "Helmet", "Shield", "Lamp", "Lamp")])
            ob = jnp.array([IDS[c] for c in ("Apple", "Fish", "BoarLeg", "Mug", "Cauldron")])
            cats = jnp.where(state.character_id == 0, ax, ob)[jnp.clip(state.collectibles.type_index, 0, 4)]
            # The native observation pins x at 0; clip boxes to the part on screen instead.
            def edge(category, native, o):
                left = jnp.maximum(native.x, 0).astype(jnp.int32)
                width = jnp.minimum(native.x + o.width, self.env.consts.screen_width).astype(jnp.int32) - left
                return row(category, left, o.y, width, o.height, o.active & (width > 0))
            rows = [obj("Player", o.player), edge("Lyre", state.enemies, o.enemies),
                    edge(cats, state.collectibles, o.collectibles),
                    hud("PlayerScore", state.score % (10 ** self.env.consts.max_digits_score)),
                    hud("Lives", jnp.clip(state.lives - 1, 0, max(2, int(self.env.consts.num_lives))))]
            visible = state.character_transition_timer <= 0
            rows = [r.at[:, 5].set(r[:, 5] * visible) for r in rows]
        elif self.game == "kangaroo":
            rows = [obj(cat, getattr(o, field), orientation=(field == "player")) for field, cat in (
                ("player", "Player"), ("platforms", "Platform"), ("ladders", "Ladder"),
                ("fruits", "Fruit"), ("bell", "Bell"), ("child", "Child"),
                ("falling_coconut", "FallingCoconut"), ("monkeys", "Monkey"),
                ("thrown_coconuts", "ThrownCoconut"))]
            # Same quantities/clamps as the HUD renderer; lives are reserve icons.
            rows += [hud("PlayerScore", state.score % 1000000),
                     hud("Lives", jnp.clip(state.lives - 1, 0, 5)),
                     hud("Time", jnp.maximum(state.level.timer, 0) % 10000)]
        elif self.game == "frostbite":
            types = jnp.array([IDS[c] for c in ("SnowGoose", "Fish", "Crab", "Clam")])
            rows = [obj("Player", o.bailey, orientation=True),
                    obj(types[jnp.repeat(state.obstacle_types, 3)], o.obstacles),
                    obj("Bear", o.bear)]
            # Screen-space segments used by the native ice geometry/rendering.
            # Include clipped wrap copies; never export offscreen coordinates.
            xs = state.ice_segments_x.reshape(-1)
            ws = state.ice_segments_w.reshape(-1)
            ys = jnp.repeat(jnp.array(self.env.consts.ICE_ROW_Y), 6)
            cats = jnp.repeat(jnp.where(state.ice_colors == self.env.consts.COLOR_ICE_BLUE,
                                       IDS["IceBlue"], IDS["IceWhite"]), 6)
            for offset in (-self.env.consts.PLAYFIELD_WIDTH, 0, self.env.consts.PLAYFIELD_WIDTH):
                x = xs + offset
                left = jnp.maximum(x, self.env.consts.PLAYFIELD_LEFT)
                right = jnp.minimum(x + ws, self.env.consts.PLAYFIELD_RIGHT)
                rows.append(row(cats, left, ys, jnp.maximum(right-left, 0), 7,
                                (ws > 0) & (right > left)))
            rows += [hud("IglooProgress", jnp.clip(o.igloo_progress, 0, 16)),
                     hud("Temperature", o.temperature), hud("PlayerScore", o.score),
                     hud("Lives", jnp.clip(o.lives, 0, 9))]
        elif self.game == "seaquest":
            # Exact legacy public-only projection from f8a98e1 learning_runtime.
            # Group slots classify native public objects; no slot IDs are emitted.
            enemy_cats = jnp.array([IDS["Shark"]] * 12 + [IDS["Submarine"]] * 12 + [IDS["SurfaceSubmarine"]])
            missile_cats = jnp.array([IDS["PlayerMissile"]] + [IDS["EnemyMissile"]] * 4)
            rows = [obj("Player", o.player), obj("Diver", o.divers),
                    obj(enemy_cats, o.enemies), obj(missile_cats, o.projectiles)]
            # Preserve raw public scalar values, including any negative values;
            # do not silently use the common nonnegative HUD clamp.
            rows += [row(cat, 0, 0, 0, 0, value=value, hud=1) for cat, value in (
                ("OxygenBar", o.oxygen_level), ("PlayerScore", o.player_score),
                ("Lives", o.lives), ("CollectedDivers", o.collected_divers))]
        elif self.game == "mspacman":
            rows = self._mspacman.rows(state)
        elif self.game == "montezumarevenge":
            # jaxtari only: screen coordinates, with visibility (darkness, platform cycle) applied upstream.
            enemy_cats = jnp.where(state.enemies_type == 3, IDS["Spider"],
                                  jnp.where(state.enemies_type == 4, IDS["Snake"], IDS["Skull"]))
            item_cats = jnp.array([IDS[c] for c in ("Key","Gem","Amulet","Sword","Torch")])[state.items_type]
            flicker_off = (state.room_id == 24) & (state.items_type == 1) & (state.frame_count % 2 == 0)
            rows = [obj("Player", o.player), obj(enemy_cats, o.enemies),
                    obj(item_cats, o.items, active=o.items.active & ~flicker_off),
                    obj("Conveyor", o.conveyors), obj("Door", o.doors), obj("Rope", o.ropes),
                    obj("Platform", o.platforms), obj("Ladder", o.ladders),
                    hud("PlayerScore", jnp.sum(state.score) % 1000000), hud("Lives", state.lives)]
            rows += [hud(cat, state.inventory[i]) for i, cat in enumerate(
                ("InventoryKeys", "InventorySwords", "InventoryTorch", "InventoryAmulet"))]
        else:
            raise ValueError("unsupported sensor")
        return jnp.concatenate(rows).reshape(-1)

    def decode(self, packed, episode_step):
        objects = []
        for cat, x, y, w, h, active, ori, value, is_hud in packed.reshape(-1, 9):
            if active:
                objects.append(dict(category=CATEGORIES[int(cat)], x=int(x), y=int(y),
                    width=int(w), height=int(h), hud=bool(is_hud),
                    orientation=None if ori < 0 else int(ori), value=int(value) if is_hud else None))
        if self.game in ("mspacman", "kingkong", "donkeykong") or self.game in SENSOR_CLASSES:
            # Source bindings order public objects by visible category/geometry;
            # do not expose hidden native array slot identity.
            objects.sort(key=lambda o: (o["category"], o["x"], o["y"], o["width"], o["height"]))
        return {"objects": objects, "episode_step": int(episode_step)}
