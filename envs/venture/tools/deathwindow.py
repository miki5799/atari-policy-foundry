"""Print the frames around the Nth death of an artifact on one seed."""
import sys, importlib.util
from arcade.object_env import ProbeEnvironment
from arcade import frames

path = "envs/venture/policies/warden.py"
seed = int(sys.argv[1]); which = int(sys.argv[2]) if len(sys.argv) > 2 else 1
spec = importlib.util.spec_from_file_location("artifact", path)
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
policy = mod.make_policy()
with ProbeEnvironment("venture", seed=seed) as env:
    obs = env.reset(seed=seed); policy.reset()
    lives = env.telemetry().lives; rows = []; n = 0
    for step in range(1, 20000):
        a = policy.act(obs); ex = dict(policy.explain())
        t = env.step(a)
        rows.append((step, obs, a, t.reward, env.telemetry(), ex))
        if env.telemetry().lives < lives:
            lives = env.telemetry().lives; n += 1
            if n == which:
                for (s, o, act, r, tel, e) in rows[-40:]:
                    print(f"{s:6d} {act:>10s} {frames.format_frame(s, o, telemetry=tel, reward=r)}  {e['mode']}")
                break
        obs = t.observation
        if t.terminated or t.truncated:
            break
