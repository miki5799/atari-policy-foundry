"""Where the deaths are: view, mode, and the nearest hostile at the impact.

A Venture death freezes the player and the life counter lags, so the impact is
taken as the last decision on which the player's reported position changed.
"""
import sys, importlib.util, collections
from arcade.object_env import ProbeEnvironment
from arcade.life import world_signature

path = sys.argv[1] if len(sys.argv) > 1 else "envs/venture/policies/warden.py"
seeds = [int(s) for s in (sys.argv[2] if len(sys.argv) > 2 else "0,1,2,3,4").split(",")]
limit = int(sys.argv[3]) if len(sys.argv) > 3 else 20000

HOSTILE = {"Hallmonsters", "Skeleton", "Goblin", "Serpant", "Wall", "TwoHeaded",
           "Troll", "Dragon", "Spider"}

spec = importlib.util.spec_from_file_location("artifact", path)
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)

classes = collections.Counter()
totals = []
for seed in seeds:
    policy = mod.make_policy()
    with ProbeEnvironment("venture", seed=seed) as env:
        obs = env.reset(seed=seed)
        policy.reset()
        lives = env.telemetry().lives
        total = 0.0
        history = []
        last_moving = 0
        prev_pos = None
        for step in range(1, limit + 1):
            a = policy.act(obs)
            ex = policy.explain()
            t = env.step(a)
            total += t.reward
            p = obs.first("Player")
            pos = (p.x, p.y) if p else None
            # A Venture death freezes the whole world, player and hostiles
            # alike, so the last frame in which the player moved is already
            # deep inside the freeze.  Anchor on the world instead.
            sig = world_signature(obs)
            if sig != prev_pos:
                last_moving = len(history)
                prev_pos = sig
            history.append((step, obs, dict(ex), pos))
            if env.telemetry().lives < lives:
                lives = env.telemetry().lives
                s, o, e, pos = history[last_moving]
                near, dist = None, 1e9
                for h in o.objects:
                    if h.category in HOSTILE and pos:
                        d = max(abs(h.x - pos[0]), abs(h.y - pos[1]))
                        if d < dist:
                            dist, near = d, h.category
                classes[(e.get("view"), e.get("mode"), near, min(int(dist // 4) * 4, 40))] += 1
                history, last_moving, prev_pos = [], 0, None
            obs = t.observation
            if t.terminated or t.truncated:
                break
        totals.append(total)
print("returns", totals)
for k, v in classes.most_common():
    print(f"  {v:3d}  view={k[0]} mode={k[1]} nearest={k[2]} chebyshev~{k[3]}")
