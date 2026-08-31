"""Where the deaths are: mode, and the nearest hazard at the impact frame."""
import sys, importlib.util, collections
from arcade.object_env import ProbeEnvironment
from arcade.life import world_signature

path = sys.argv[1] if len(sys.argv) > 1 else "envs/bankheist/policies/driver.py"
seeds = [int(s) for s in (sys.argv[2] if len(sys.argv) > 2 else "0,1,2,3,4").split(",")]
HAZARD = {"Police", "Dynamite"}
spec = importlib.util.spec_from_file_location("artifact", path)
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)

classes = collections.Counter()
totals = []
for seed in seeds:
    policy = mod.make_policy()
    with ProbeEnvironment("bankheist", seed=seed) as env:
        obs = env.reset(seed=seed); policy.reset()
        lives = env.telemetry().lives
        total = 0.0
        history, last_live, prev = [], 0, None
        for step in range(1, 20000):
            a = policy.act(obs); ex = dict(policy.explain())
            t = env.step(a)
            total += t.reward
            sig = world_signature(obs)
            if sig != prev:
                last_live, prev = len(history), sig
            history.append((step, obs, ex))
            if env.telemetry().lives < lives:
                lives = env.telemetry().lives
                s, o, e = history[last_live]
                p = o.first("Player")
                near, dist = "none", 999
                for h in o.objects:
                    if h.category in HAZARD and p:
                        d = max(abs(h.x - p.x), abs(h.y - p.y))
                        if d < dist:
                            dist, near = d, h.category
                classes[(e.get("mode"), near, min(int(dist // 4) * 4, 40))] += 1
                history, last_live, prev = [], 0, None
            obs = t.observation
            if t.terminated or t.truncated:
                break
        totals.append(total)
print("returns", totals)
for k, v in classes.most_common():
    print(f"  {v:3d}  mode={k[0]} nearest={k[1]} chebyshev~{k[2]}")
