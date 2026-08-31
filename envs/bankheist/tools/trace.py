"""Run one episode of an artifact against the probe env and print a trace."""
import sys, importlib.util, collections
from arcade.object_env import ProbeEnvironment
from arcade import frames

path = sys.argv[1] if len(sys.argv) > 1 else "envs/bankheist/policies/driver.py"
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 0
limit = int(sys.argv[3]) if len(sys.argv) > 3 else 4000
show = int(sys.argv[4]) if len(sys.argv) > 4 else 0
spec = importlib.util.spec_from_file_location("artifact", path)
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
policy = mod.make_policy()

rows, modes = [], collections.Counter()
with ProbeEnvironment("bankheist", seed=seed) as env:
    obs = env.reset(seed=seed); policy.reset()
    total = 0.0
    lives = env.telemetry().lives
    deaths = []
    for step in range(1, limit + 1):
        a = policy.act(obs)
        ex = policy.explain() if hasattr(policy, "explain") else {}
        modes[ex.get("mode")] += 1
        t = env.step(a)
        total += t.reward
        rows.append((step, obs, a, t.reward, env.telemetry(), dict(ex)))
        if env.telemetry().lives < lives:
            deaths.append(step); lives = env.telemetry().lives
        obs = t.observation
        if t.terminated or t.truncated:
            break
    print(f"seed {seed}: return {total} steps {step} deaths {len(deaths)} at {deaths[:8]}")
    for k, v in modes.most_common(10):
        print(f"   {k}: {v}")
    if show:
        for (s, o, a, r, tel, ex) in rows[:show]:
            print(f"{s:5d} {a:>12s} {frames.format_frame(s, o, telemetry=tel, reward=r)}  {ex}")
