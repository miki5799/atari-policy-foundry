"""What does 'adrift' actually mean: no banks, or a car off the carried map?"""
import importlib.util, collections
from arcade.object_env import ProbeEnvironment

spec = importlib.util.spec_from_file_location("artifact", "envs/bankheist/policies/driver.py")
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
counts = collections.Counter()
samples = []
for seed in (0, 3):
    policy = mod.make_policy()
    with ProbeEnvironment("bankheist", seed=seed) as env:
        obs = env.reset(seed=seed); policy.reset()
        for step in range(1, 20000):
            a = policy.act(obs); ex = policy.explain()
            if ex["mode"] in ("adrift", "hunt"):
                car = obs.first("Player")
                cell = mod.cell_of(car.x, car.y)
                key = (ex["mode"], len(obs.of("Bank")), cell in mod.TOWN, cell in mod.OPEN)
                counts[key] += 1
                if len(samples) < 12 and counts[key] < 3:
                    samples.append((seed, step, cell, [(b.x, b.y) for b in obs.of("Bank")],
                                    [(c.x, c.y) for c in obs.objects if c.category == "Police"]))
            t = env.step(a)
            obs = t.observation
            if t.terminated or t.truncated:
                break
for k, v in counts.most_common():
    print(f"  {v:5d}  mode={k[0]} banks={k[1]} in_TOWN={k[2]} in_OPEN={k[3]}")
for s in samples:
    print("   ", s)
