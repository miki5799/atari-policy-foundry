"""Aggregate death context over several episodes (clone-free replay)."""
from __future__ import annotations
import argparse, importlib.util, sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from seaquest_experiment.object_env import ArtifactEnvironment
from seaquest_experiment.temporal import TemporalStateBuilder

ap = argparse.ArgumentParser()
ap.add_argument("--policy", required=True)
ap.add_argument("--seeds", default="10,11,12,13,14,15,16,17,18,19")
ap.add_argument("--set", default="")
a = ap.parse_args()
spec = importlib.util.spec_from_file_location("pol", a.policy)
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
for pair in filter(None, a.set.split(",")):
    k, v = pair.split("="); setattr(mod, k, float(v))
def get(o, c): return [x for x in o.objects if x.category == c]

lane_hist = Counter(); cargo_hist = Counter(); killer = Counter(); xband = Counter()
mode_hist = Counter(); cause_hist = Counter(); oxy_hist = Counter()
n = 0
for seed in [int(s) for s in a.seeds.split(",")]:
    env = ArtifactEnvironment(seed=seed)
    obs = env.reset(); tb = TemporalStateBuilder(); tb.reset()
    pol = mod.make_policy(); pol.reset(); prev = None
    hist = []
    alive_prev = True
    for step in range(1, 100001):
        b = tb.update(obs, prev, action_meanings=env.action_meanings)
        act = pol.act(b)
        hist.append((obs, act))
        tr = env.step(act)
        o2 = tr.observation
        p = get(o2, "Player")
        if alive_prev and not p:
            # walk back to the last frame in which the world moved
            j = len(hist) - 1
            def sig(o): return tuple((x.category, x.x, x.y) for x in o.objects if x.category != "PlayerScore")
            while j > 1 and sig(hist[j][0]) == sig(hist[j-1][0]):
                j -= 1
            src, sact = hist[j]
            pl = get(src, "Player")
            if pl:
                pl = pl[0]
                cd = len(get(src, "CollectedDiver"))
                ox = get(src, "OxygenBar")
                ox = ox[0].value if ox else 0
                n += 1
                cargo_hist[cd] += 1
                lane_hist[int((pl.y - 46) // 24)] += 1
                xband[int(pl.x // 24)] += 1
                near = sorted(((abs(o.x - pl.x) + abs(o.y - pl.y), o.category)
                               for o in src.objects if o.category in mod.HOSTILE))
                killer[near[0][1] if near else "none"] += 1
                mode_hist["surface" if pl.y <= 58 else ("deep" if pl.y >= 110 else "mid")] += 1
                cause = "oxygen" if ox <= 2 else (near[0][1] if near and near[0][0] < 40 else "unclear")
                cause_hist[cause] += 1
                oxy_hist[int(ox // 8)] += 1
                if pl.y <= 50 and cd == 0:
                    cause_hist["EMPTY_HOLD_SURFACE"] += 1
        alive_prev = bool(p)
        obs = o2; prev = act
        if tr.terminated: break
    env.close()
print("deaths:", n, " episodes:", len(a.seeds.split(",")))
print("cargo at death:", dict(sorted(cargo_hist.items())))
print("depth band (0=y46-69,1=70-93,2=94-117,3=118-141):", dict(sorted(lane_hist.items())))
print("x band (24px):", dict(sorted(xband.items())))
print("nearest hostile:", dict(killer))
print("zone:", dict(mode_hist))
print("cause (nearest within 40px):", dict(cause_hist))
print("oxygen octile at death:", dict(sorted(oxy_hist.items())))
