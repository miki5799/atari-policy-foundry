"""After the treasure: does shooting a chamber hostile pay?

Drives with the artifact itself, which is the only thing that reliably reaches
a treasure, then branches on shooting scripts from the moment it has one.
"""
import sys, importlib.util
sys.path.insert(0, "envs/venture/tools")
from arcade.probes import Probe

spec = importlib.util.spec_from_file_location("artifact", "envs/venture/policies/warden.py")
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)

for seed in (0, 1, 2):
    policy = mod.make_policy()
    with Probe("venture", seed=seed, sticky=0.0) as p:
        policy.reset()
        snap = None
        for step in range(6000):
            a = policy.act(p.observation)
            t = p.step(a)
            if policy.explain()["mode"] == "chamber:leave":
                snap = p.env.clone_state()
                break
            if t.terminated:
                break
        if snap is None:
            print(f"seed {seed}: never got a treasure")
            continue
        obs = p.observation
        pl = obs.first("Player")
        host = [o for o in obs.objects if o.category in mod.CHAMBER_HOSTILES]
        print(f"seed {seed}: treasure taken at step {step}, P={(pl.x, pl.y)}, "
              f"hostiles={[(o.category, o.x, o.y) for o in host]}")
        for name, script in (
            ("leave (incumbent)", None),
            ("spray LEFTFIRE", ["LEFTFIRE"] * 120),
            ("spray RIGHTFIRE", ["RIGHTFIRE"] * 120),
            ("spray UPFIRE", ["UPFIRE"] * 120),
            ("stand and FIRE", ["FIRE"] * 120),
        ):
            p.restore(snap)
            rew = 0.0
            if script is None:
                pol2 = mod.make_policy()
                pol2.__dict__.update({k: v for k, v in policy.__dict__.items()})
                for _ in range(120):
                    t = p.step(pol2.act(p.observation))
                    rew += t.reward
                    if t.terminated:
                        break
            else:
                for a in script:
                    t = p.step(a)
                    rew += t.reward
                    if t.terminated:
                        break
            print(f"    {name:20s} reward over 120 decisions: {rew}")
