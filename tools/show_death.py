"""Print the raw frames leading into the Nth death of an episode."""
from __future__ import annotations
import argparse, importlib.util, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from seaquest_experiment.object_env import ArtifactEnvironment
from seaquest_experiment.temporal import TemporalStateBuilder

ap = argparse.ArgumentParser()
ap.add_argument("--policy", required=True)
ap.add_argument("--seed", type=int, required=True)
ap.add_argument("--which", type=int, default=1)
ap.add_argument("--back", type=int, default=14)
ap.add_argument("--surface-only", action="store_true")
a = ap.parse_args()
spec = importlib.util.spec_from_file_location("pol", a.policy)
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
def get(o, c): return [x for x in o.objects if x.category == c]
env = ArtifactEnvironment(seed=a.seed)
obs = env.reset(); tb = TemporalStateBuilder(); tb.reset()
pol = mod.make_policy(); pol.reset(); prev = None
hist = []; alive_prev = True; found = 0
for step in range(1, 100001):
    b = tb.update(obs, prev, action_meanings=env.action_meanings)
    act = pol.act(b)
    hist.append((step, obs, act))
    tr = env.step(act); o2 = tr.observation
    p = get(o2, "Player")
    if alive_prev and not p:
        j = len(hist) - 1
        def sig(o): return tuple((x.category, x.x, x.y) for x in o.objects if x.category != "PlayerScore")
        while j > 1 and sig(hist[j][1]) == sig(hist[j-1][1]): j -= 1
        pl = get(hist[j][1], "Player")
        shallow = pl and pl[0].y <= 62
        if not a.surface_only or shallow:
            found += 1
            if found == a.which:
                for k in range(max(0, j - a.back), j + 2):
                    st, o, ac = hist[k]
                    q = get(o, "Player")
                    ox = get(o, "OxygenBar")
                    print(st, ac, "P=", (q[0].x, q[0].y) if q else None,
                          "cd", len(get(o, "CollectedDiver")), "ox", ox[0].value if ox else 0,
                          [(x.category[:5], x.x, x.y) for x in o.objects
                           if x.category in ("Shark","Submarine","EnemyMissile","SurfaceSubmarine","Diver")])
                sys.exit()
    alive_prev = bool(p)
    obs = o2; prev = act
    if tr.terminated: break
print("not found")
