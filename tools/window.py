"""Summarise policy state over a step window (every k steps)."""
from __future__ import annotations
import argparse, importlib.util, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from seaquest_experiment.object_env import ArtifactEnvironment
from seaquest_experiment.temporal import TemporalStateBuilder
ap = argparse.ArgumentParser()
ap.add_argument("--policy", required=True)
ap.add_argument("--seed", type=int, required=True)
ap.add_argument("--from", dest="lo", type=int, required=True)
ap.add_argument("--to", dest="hi", type=int, required=True)
ap.add_argument("--every", type=int, default=25)
a = ap.parse_args()
spec = importlib.util.spec_from_file_location("pol", a.policy)
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
def get(o, c): return [x for x in o.objects if x.category == c]
env = ArtifactEnvironment(seed=a.seed)
obs = env.reset(); tb = TemporalStateBuilder(); tb.reset()
pol = mod.make_policy(); pol.reset(); prev = None
for step in range(1, a.hi + 1):
    b = tb.update(obs, prev, action_meanings=env.action_meanings)
    act = pol.act(b); tr = env.step(act)
    if a.lo <= step <= a.hi and step % a.every == 0:
        p = get(obs, "Player"); ox = get(obs, "OxygenBar")
        dv = get(obs, "Diver")
        print(f"{step:5d} {act:>14} P={(p[0].x, p[0].y) if p else None} "
              f"cd={len(get(obs,'CollectedDiver'))} ox={ox[0].value if ox else 0} "
              f"divers={[(d.x, d.y) for d in dv]} "
              f"hostiles={len([o for o in obs.objects if o.category in mod.HOSTILE])}")
    obs = tr.observation; prev = act
    if tr.terminated: print("terminated", step); break
env.close()
