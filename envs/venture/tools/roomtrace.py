"""Positions inside one chamber visit, sampled, to see whether it is making
progress toward the treasure at all."""
import sys, importlib.util
from arcade.object_env import ProbeEnvironment

room = sys.argv[1] if len(sys.argv) > 1 else "Skeleton"
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 0
spec = importlib.util.spec_from_file_location("artifact", "envs/venture/policies/warden.py")
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
policy = mod.make_policy()
with ProbeEnvironment("venture", seed=seed) as env:
    obs = env.reset(seed=seed); policy.reset()
    inside = 0
    for step in range(1, 20000):
        a = policy.act(obs); ex = policy.explain()
        t = env.step(a)
        if ex["view"] == room:
            inside += 1
            if inside % 6 == 1:
                p = obs.first("Player")
                tr = [o for o in obs.objects if o.category in mod.TREASURES]
                h = [(o.category[:4], o.x, o.y) for o in obs.objects if o.category in mod.CHAMBER_HOSTILES]
                print(f"{step:6d} {a:>10s} P={(p.x, p.y)} {ex['mode']:20s} "
                      f"T={[(o.x, o.y) for o in tr]} H={h}")
            if inside > 260:
                break
        obs = t.observation
        if t.terminated or t.truncated:
            break
