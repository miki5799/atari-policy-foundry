"""Track hostile speeds as the difficulty ramps across deliveries."""
from __future__ import annotations
import argparse, importlib.util, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from seaquest_experiment.object_env import ArtifactEnvironment
from seaquest_experiment.temporal import TemporalStateBuilder

ap = argparse.ArgumentParser()
ap.add_argument("--policy", required=True)
ap.add_argument("--seed", type=int, default=13)
a = ap.parse_args()
spec = importlib.util.spec_from_file_location("pol", a.policy)
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
def get(o, c): return [x for x in o.objects if x.category == c]

env = ArtifactEnvironment(seed=a.seed)
obs = env.reset(); tb = TemporalStateBuilder(); tb.reset()
pol = mod.make_policy(); pol.reset(); prev = None
deliveries = 0; prev_cd = 0
last = {}
peak = defaultdict(lambda: defaultdict(float))
counts = defaultdict(int)
for step in range(1, 100001):
    b = tb.update(obs, prev, action_meanings=env.action_meanings)
    act = pol.act(b); tr = env.step(act); o2 = tr.observation
    cd = len(get(o2, "CollectedDiver"))
    if prev_cd >= 6 and cd == 5: deliveries += 1
    prev_cd = cd
    now = {}
    for t in b["tracks"]:
        if t["missed_steps"] or t["category"] not in mod.HOSTILE: continue
        now[t["track_id"]] = (t["category"], t["x"])
        old = last.get(t["track_id"])
        if old and old[0] == t["category"]:
            v = abs(t["x"] - old[1])
            if v < 15:
                peak[deliveries][t["category"]] = max(peak[deliveries][t["category"]], v)
    counts[deliveries] += 1
    last = now
    obs = o2; prev = act
    if tr.terminated: break
env.close()
print("seed", a.seed, "steps", step)
for d in sorted(peak):
    row = {k: round(v, 1) for k, v in sorted(peak[d].items())}
    print(f"  after {d} deliveries ({counts[d]:5d} steps): peak |vx| {row}")
