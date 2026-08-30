"""Report per-delivery oxygen, cycle length, and death context for an episode."""
from __future__ import annotations
import argparse, importlib.util, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from seaquest_experiment.object_env import ArtifactEnvironment
from seaquest_experiment.temporal import TemporalStateBuilder

ap = argparse.ArgumentParser()
ap.add_argument("--policy", required=True)
ap.add_argument("--seeds", default="10,11,12,13,14")
a = ap.parse_args()
spec = importlib.util.spec_from_file_location("pol", a.policy)
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)

def get(o, c): return [x for x in o.objects if x.category == c]

for seed in [int(s) for s in a.seeds.split(",")]:
    env = ArtifactEnvironment(seed=seed)
    obs = env.reset(); tb = TemporalStateBuilder(); tb.reset()
    pol = mod.make_policy(); pol.reset(); prev = None
    total = 0.0
    prev_cd = 0
    last_event = 0
    events = []
    alive_prev = True
    for step in range(1, 100001):
        b = tb.update(obs, prev, action_meanings=env.action_meanings)
        act = pol.act(b); tr = env.step(act); total += tr.reward
        o2 = tr.observation
        cd = len(get(o2, "CollectedDiver"))
        ox = get(o2, "OxygenBar")
        ox = ox[0].value if ox else 0
        p = get(o2, "Player")
        if prev_cd >= 6 and cd == 5:
            events.append(("DELIVER", step, step - last_event, ox_at_full))
            last_event = step
        if prev_cd < 6 <= cd:
            ox_at_full = ox
        if alive_prev and not p:
            events.append(("DEATH", step, step - last_event, cd))
            last_event = step
        alive_prev = bool(p)
        prev_cd = cd; obs = o2; prev = act
        if tr.terminated: break
    env.close()
    print(f"seed {seed} return {total:.0f} steps {step}")
    for kind, st, dt, extra in events:
        if kind == "DELIVER":
            print(f"   DELIVER at {st:5d} (+{dt:4d} steps) oxygen_when_full={extra}")
        else:
            print(f"   DEATH   at {st:5d} (+{dt:4d} steps) cargo_lost={extra}")
