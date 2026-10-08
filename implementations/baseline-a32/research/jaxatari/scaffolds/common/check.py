"""Fixed-action diagnostic only; no learning or held-out evaluation."""
import argparse
import dataclasses
import hashlib
import json
from pathlib import Path
import sys
import time
import traceback

from runtime import Runtime, LOCAL, jax, jnp, np
from broker import Broker, final_episode, write_json, PolicyProcess


def digest(tree):
    h = hashlib.sha256()
    for leaf in jax.tree_util.tree_leaves(tree):
        a = np.asarray(leaf)
        h.update(str((a.shape, a.dtype)).encode()); h.update(a.tobytes())
    return h.hexdigest()


def main():
    p = argparse.ArgumentParser(); p.add_argument("game"); p.add_argument("output", type=Path)
    args = p.parse_args(); out = args.output
    if out.exists(): raise ValueError("Preserve attempts; output must be new")
    out.mkdir(parents=True)
    result = {"game": args.game, "seed": 20260907, "status": "started", "native_frames": 0}
    write_json(out / "result.json", result)
    rt = None
    try:
        rt = Runtime(args.game, training=True, max_decisions=64)
        obs = rt.reset(20260907)
        initial = obs
        for action in [1,3,4,0]: rt.step(action)
        handle = rt.capture()
        saved = digest(rt._state)
        actions = [3,3,4,1,0,2,5,6]
        first = [rt.step(a) for a in actions]
        final_state = digest(rt._state)
        before_restore = rt.total_native_frames
        rt.activate(handle)
        assert digest(rt._state) == saved
        assert rt.total_native_frames == before_restore
        second = [rt.step(a) for a in actions]
        assert first == second and digest(rt._state) == final_state
        assert digest(handle[0]) == saved
        # Hidden future streams must not change the current observation.
        native = rt._state.native
        key_name = next((k for k in ("rng_key", "key") if hasattr(native, k)), None)
        if key_name:
            altered = native.replace(**{key_name: jax.random.PRNGKey(987654)})
            assert np.array_equal(np.asarray(rt._pack(native)), np.asarray(rt._pack(altered)))
        excluded = {
            "pong": ["step_counter"],
            "frostbite": ["rng_key"],
            "kangaroo": ["current_level"],
            "montezumarevenge": ["global_items_active", "global_doors_active", "global_enemies_active", "player_vx", "player_vy"],
        }[args.game]
        for field in excluded:
            value = getattr(native, field)
            altered = native.replace(**{field: jnp.zeros_like(value) + 2})
            assert np.array_equal(np.asarray(rt._pack(native)), np.asarray(rt._pack(altered))), field
        if args.game == "montezumarevenge":
            dark = native.replace(room_id=jnp.int32(25), inventory=jnp.zeros_like(native.inventory),
                                  items_type=jnp.ones_like(native.items_type), items_active=jnp.ones_like(native.items_active),
                                  doors_active=jnp.ones_like(native.doors_active), ladders_active=jnp.ones_like(native.ladders_active))
            cats = {o["category"] for o in rt._decode(np.asarray(rt._pack(dark)), 0)["objects"]}
            assert not cats.intersection({"Gem", "Door", "Ladder", "Rope", "Conveyor"})
        policy = "class Policy:\n def reset(self): self.ready = True\n def act(self, observation):\n  assert self.ready\n  return observation['episode_step'] % 18\n"
        with PolicyProcess(policy) as worker:
            worker.reset()
            for _ in range(4):
                obs = rt.step(worker.act(obs))["observation"]
        # Prove the final process denies native state/source reads.
        guarded = "class Policy:\n def act(self, observation):\n  try:\n   open(" + repr(str(LOCAL / ("upstream/src/jaxatari/games/jax_" + args.game + ".py"))) + ")\n  except PermissionError: return 0\n  raise RuntimeError('privileged source was readable')\n"
        with PolicyProcess(guarded) as worker: assert worker.act(obs) == 0
        rt.training = False
        for operation in (rt.capture, lambda: rt.activate(handle), lambda: rt.reseed_sticky(1)):
            try: operation()
            except PermissionError: pass
            else: raise AssertionError("evaluation clone access")
        # Broker diagnostic uses the reserved seed via a direct runtime seed shim;
        # interactive public reset remains exploration-only (0..7) and is tested below.
        capsule = out / "capsule"; capsule.mkdir(); private = out / "private"; private.mkdir()
        broker = Broker(capsule, private, time.time()+180, 1000, game=args.game)
        native_reset = broker.runtime.reset
        broker.runtime.reset = lambda seed: native_reset(20260907)
        report = broker.evaluate({"source": policy, "seeds": [0], "max_decisions": 8}, "diagnostic")
        cp = report["episodes"][0]["recent_checkpoints"][0]["id"]
        probes = broker.probe({"checkpoint": cp, "actions": [[1,3],[1,3]]}, "diagnostic-probe")
        assert probes["branches"][0] == probes["branches"][1]
        assert broker.charged_frames == broker.runtime.total_native_frames
        try: broker.evaluate({"source": policy, "seeds": [999999]}, "forbidden-seed")
        except ValueError: pass
        else: raise AssertionError("held-out seed accepted")
        final = final_episode(policy, 20260907, out / "final-path.json", 8, game=args.game)
        assert final["status"] == "completed" and final["outcome"] in {"game_over", "decision_guard"}
        result.update(status="passed", observation_version=rt._sensor.version,
            initial_categories=sorted({o["category"] for o in initial["objects"]}),
            exact_replay=True, snapshot_unchanged=True, accounting_never_rewinds=True,
            rng_not_observed=True, excluded_fields_checked=excluded, policy_source_read_denied=True, eval_clone_denied=True,
            broker_and_final_path=True, final_outcome=final["outcome"],
            native_frames=rt.total_native_frames+broker.runtime.total_native_frames+final["native_frames"])
    except BaseException as exc:
        result.update(status="failed", error=repr(exc), traceback=traceback.format_exc(),
                      native_frames=rt.total_native_frames if rt else 0)
        raise
    finally:
        write_json(out / "result.json", result)


if __name__ == "__main__": main()
