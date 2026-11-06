"""Pinned pure sensor/action-map parity, with NumPy only and no JAX imports.

AST loading excludes installation/game imports and shared compiled kernels.
Synthetic rasters and state objects exercise the two newly ported bindings.
"""
import ast
import builtins
from collections import OrderedDict
from functools import lru_cache
from pathlib import Path
import subprocess
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
ENVIRONMENTS = ROOT / "src/jaxatari_harness/environments"
PREFIX = "research/jaxatari/scaffolds/common/"
PINS = {"asterix": "98059e74c84bf253352a4858da6ce8691debac00",
        "donkeykong": "f00d4e95869338cc282c772eca804678339b4096"}


class Array(np.ndarray):
    @property
    def at(self):
        original = self

        class Update:
            def __getitem__(self, index):
                def set_value(value):
                    result = original.copy()
                    result[index] = value
                    return result
                return NS(set=set_value)
        return Update()


def arrays(value):
    if isinstance(value, np.ndarray):
        return value.view(Array)
    if isinstance(value, (list, tuple)):
        return type(value)(arrays(item) for item in value)
    return value


class NumpyJnp:
    """Pure ndarray arithmetic, including the one functional .at update used."""
    def __getattr__(self, name):
        value = getattr(np, name)
        if not callable(value) or isinstance(value, type):
            return value
        return lambda *args, **kwargs: arrays(value(*args, **kwargs))


jnp = NumpyJnp()


@lru_cache(None)
def pinned(game, filename):
    return subprocess.check_output(["git", "-C", str(ROOT), "show", PINS[game] + ":" + PREFIX + filename])


def declarations(content):
    return [node for node in ast.parse(content).body
            if isinstance(node, (ast.Assign, ast.FunctionDef, ast.ClassDef))]


def projection(content, sensors):
    def import_sensor(name, *args, **kwargs):
        if name not in sensors:
            raise AssertionError("unexpected sensor import: " + name)
        return sensors[name]
    namespace = {"jnp": jnp, "__builtins__": {**vars(builtins), "__import__": import_sensor}}
    exec(compile(ast.Module(body=declarations(content), type_ignores=[]),
                 "<pure-projection>", "exec"), namespace)
    return namespace


def sensor(content, projection_namespace):
    namespace = {"np": np, "jnp": jnp, "Path": Path,
                 "row": projection_namespace["row"],
                 "get_base_sprite_dir": lambda: "synthetic-assets"}
    exec(compile(ast.Module(body=declarations(content), type_ignores=[]),
                 "<pure-donkeykong-sensor>", "exec"), namespace)
    return namespace


def native_class(game, action_set):
    class Native:
        ACTION_SET = jnp.array(action_set)

        def step(self, *args):
            raise AssertionError("no native/game step is permitted in this check")
    return Native


def initialize(content, game, native):
    # Only class declarations and CLASSES are loaded; no runtime top-level
    # imports, asset resolver, environment reset/step, or JIT implementation.
    tree = ast.parse(content)
    selected = [node for node in tree.body if
                isinstance(node, ast.ClassDef) and node.name == "Runtime" or
                isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "CLASSES"
                                                   for target in node.targets)]
    imported = []
    def module(name):
        imported.append(name)
        class_name = "JaxAsterix" if game == "asterix" else "JaxDonkeyKong"
        return NS(**{class_name: native})
    namespace = {"jnp": jnp, "np": np, "importlib": NS(import_module=module),
                 "game_spec": lambda name: {"runtime_class": "JaxAsterix" if name == "asterix" else "JaxDonkeyKong"},
                 "Projector": lambda *args: NS(pack=lambda value: value, decode=lambda value, step: value),
                 "make_advance": lambda step, project, **kwargs: step,
                 "LegacySnapshots": type("LegacySnapshots", (), {}),
                 "OrderedDict": OrderedDict, "jax": NS(jit=lambda function: function)}
    exec(compile(ast.Module(body=selected, type_ignores=[]), "<pure-runtime-initializer>", "exec"), namespace)
    instance = namespace["Runtime"](game)
    assert imported == ["jaxatari.games.jax_" + game]
    return instance


def object_at(x, *, y=30, width=8, height=8, active=True):
    return NS(x=jnp.array(x), y=jnp.array(y), width=jnp.array(width),
              height=jnp.array(height), active=jnp.array(active), orientation=jnp.int32(0))


class NewGameBindings(unittest.TestCase):
    def test_initializers_match_source_action_maps_and_reject_native_drift(self):
        shared = (ENVIRONMENTS / "runtime.py").read_bytes()
        for game, initial in (("asterix", [0, 2, 3, 4, 5, 6, 7, 8, 9]),
                              ("donkeykong", list(range(18)))):
            with self.subTest(game=game):
                native = native_class(game, initial)
                expected = initialize(pinned(game, "runtime.py"), game, native)
                actual = initialize(shared, game, native)
                np.testing.assert_array_equal(actual._action_map, expected._action_map)
                np.testing.assert_array_equal(actual._env.ACTION_SET, expected._env.ACTION_SET)
                np.testing.assert_array_equal(native.ACTION_SET, initial)  # Asterix fix is instance-local.
                self.assertEqual(actual.startup_noops, None)
                self.assertEqual(actual.native_seed_mapping, "v4-split-first")
                if game == "asterix":
                    self.assertEqual(actual._action_map.tolist(), [0, 0, 1, 2, 3, 4, 5, 6, 7, 8, 1, 2, 3, 4, 5, 6, 7, 8])
                    self.assertEqual(actual._env.ACTION_SET.tolist(), list(range(9)))
                else:
                    self.assertEqual(actual._action_map.tolist(), list(range(18)))
                for content in (shared, pinned(game, "runtime.py")):
                    with self.assertRaisesRegex(RuntimeError, "unexpected upstream action mapping"):
                        initialize(content, game, native_class(game, [0, 1, 2]))
        runtime_class = next(node for node in ast.parse(shared).body
                             if isinstance(node, ast.ClassDef) and node.name == "Runtime")
        self.assertEqual(runtime_class.bases, [])

    def test_asterix_categories_screen_masks_and_interstitial_match_source(self):
        original = projection(pinned("asterix", "projection.py"), {})
        common = projection((ENVIRONMENTS / "projection.py").read_bytes(), {})
        x = jnp.array([-9, -8, -7, 0, 159, 160, 170])
        observation = NS(player=object_at(30, height=16),
                         enemies=object_at(x), collectibles=object_at(x))
        env = NS(consts=NS(screen_width=160, max_digits_score=6, num_lives=3),
                 _get_observation=lambda state: observation)
        reference = original["Projector"]("asterix", env)
        shared = common["Projector"]("asterix", env)
        for character in (0, 1):
            for interstitial in (0, 1):
                with self.subTest(character=character, interstitial=interstitial):
                    state = NS(character_id=jnp.int32(character), enemies=NS(x=x),
                               collectibles=NS(x=x, type_index=jnp.array([-1, 0, 1, 2, 3, 4, 5])),
                               score=1000123, lives=9, character_transition_timer=interstitial)
                    actual = shared.decode(shared.pack(state), 17)
                    expected = reference.decode(reference.pack(state), 17)
                    self.assertEqual(actual, expected)
                    self.assertEqual(actual["episode_step"], 17)
                    if interstitial:
                        self.assertEqual(actual["objects"], [])
                    else:
                        self.assertEqual(sum(o["category"] == "Lyre" for o in actual["objects"]), 3)
                        self.assertFalse(any(o["x"] in (-9, -8, 160, 170) for o in actual["objects"]
                                             if not o["hud"]))
                        self.assertEqual({o["category"]: o["value"] for o in actual["objects"] if o["hud"]},
                                         {"PlayerScore": 123, "Lives": 3})

    def test_donkeykong_sprite_geometry_platforms_and_hud_match_source(self):
        ref_sensors, shared_sensors = {}, {}
        reference = projection(pinned("donkeykong", "projection.py"), ref_sensors)
        common = projection((ENVIRONMENTS / "projection.py").read_bytes(), shared_sensors)
        source_sensor = pinned("donkeykong", "donkeykong_sensor.py")
        shared_sensor = (ENVIRONMENTS / "donkeykong_sensor.py").read_bytes()
        # Every source function/class is unchanged; import packaging differs.
        self.assertEqual(ast.dump(ast.Module(body=declarations(source_sensor), type_ignores=[])),
                         ast.dump(ast.Module(body=declarations(shared_sensor), type_ignores=[])))
        ref_sensor = sensor(source_sensor, reference)
        core_sensor = sensor(shared_sensor, common)
        ref_sensors["donkeykong_sensor"] = NS(DonkeyKongSensor=ref_sensor["DonkeyKongSensor"])
        shared_sensors["donkeykong_sensor"] = NS(DonkeyKongSensor=core_sensor["DonkeyKongSensor"])

        def raster(path):
            if "background" not in str(path):
                return np.zeros((12, 10, 4), dtype=np.uint8)
            result = np.zeros((5, 32, 4), dtype=np.uint8)
            left = 0 if "level_1" in str(path) else 16
            result[0:2, left:left + 12, 3] = 255  # merged visible platform
            result[3, 2:5, 3] = 255  # short ladder rung is excluded
            return result

        consts = NS(DONKEYKONG_X=50, DONKEYKONG_Y=20, GIRLFRIEND_X=90, GIRLFRIEND_Y=10,
                    NUMBER_OF_DIGITS_FOR_GAME_SCORE=6, NUMBER_OF_DIGITS_FOR_TIMER_SCORE=3)
        obs = NS(mario=object_at(-3, y=205), hammer=object_at(30),
                 barrels=object_at([-11, 155, 170]), fires=object_at(50),
                 traps=object_at([60, 80]), ladders=object_at(12, height=30))
        env = NS(consts=consts, _get_observation=lambda state: obs)
        with patch.object(np, "load", side_effect=raster):
            original = reference["Projector"]("donkeykong", env)
            shared = common["Projector"]("donkeykong", env)
        self.assertEqual(shared._donkeykong.platforms, [[[0, 0, 12, 2]], [[16, 0, 12, 2]]])
        for level, started, goal, expired in ((1, False, False, False), (2, True, False, True),
                                              (2, True, True, False)):
            with self.subTest(level=level, started=started, goal=goal):
                state = NS(level=level, game_started=jnp.bool_(started), mario_reached_goal=jnp.bool_(goal),
                           hammer_usage_expired=jnp.bool_(expired), traps=NS(triggered=jnp.array([False, True])),
                           game_score=1000123, game_remaining_time=1234, lives=4)
                actual = shared.decode(shared.pack(state), 9)
                self.assertEqual(actual, original.decode(original.pack(state), 9))
                objects = actual["objects"]
                self.assertEqual(sum(o["category"] == "Rivet" for o in objects), int(level == 2))
                self.assertEqual(sum(o["category"] == "Hammer" for o in objects), int(not expired))
                self.assertEqual(sum(o["category"] == "Barrel" for o in objects), 1)
                hud = {o["category"]: o["value"] for o in objects if o["hud"]}
                self.assertEqual(hud, {"Lives": 2, **({"PlayerScore": 123} if not started or goal else {"BonusPoints": 234})})
                self.assertTrue(all(0 <= o["x"] < 160 and 0 <= o["y"] < 210 for o in objects))


if __name__ == "__main__":
    unittest.main()
