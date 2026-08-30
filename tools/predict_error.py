"""Measure how well the belief velocities predict hostile positions k steps out."""
from __future__ import annotations
import argparse, importlib.util, statistics, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from seaquest_experiment.object_env import ArtifactEnvironment
from seaquest_experiment.temporal import TemporalStateBuilder

ap = argparse.ArgumentParser()
ap.add_argument("--policy", required=True)
ap.add_argument("--seeds", default="10,11,12")
ap.add_argument("--k", type=int, default=4)
a = ap.parse_args()
spec = importlib.util.spec_from_file_location("pol", a.policy)
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)

errx = defaultdict(list); erry = defaultdict(list)
for seed in [int(s) for s in a.seeds.split(",")]:
    env = ArtifactEnvironment(seed=seed)
    obs = env.reset(); tb = TemporalStateBuilder(); tb.reset()
    pol = mod.make_policy(); pol.reset(); prev = None
    pending = []
    for step in range(1, 6000):
        b = tb.update(obs, prev, action_meanings=env.action_meanings)
        live = {t["track_id"]: t for t in b["tracks"] if t["missed_steps"] == 0}
        # resolve predictions made k steps ago
        for due, preds in list(pending):
            if due != step: continue
            for tid, cat, pxp, pyp in preds:
                t = live.get(tid)
                if t is None: continue
                errx[cat].append(abs(t["x"] - pxp)); erry[cat].append(abs(t["y"] - pyp))
            pending.remove((due, preds))
        preds = [(t["track_id"], t["category"], t["x"] + t["vx"] * a.k, t["y"] + t["vy"] * a.k)
                 for t in live.values() if t["category"] in mod.HOSTILE]
        pending.append((step + a.k, preds))
        act = pol.act(b); tr = env.step(act)
        obs = tr.observation; prev = act
        if tr.terminated: break
    env.close()
for cat in sorted(errx):
    ex, ey = errx[cat], erry[cat]
    if not ex: continue
    ex.sort(); ey.sort()
    print(f"{cat:18s} n={len(ex):6d} |dx| mean {statistics.fmean(ex):5.2f} p90 {ex[int(.9*len(ex))]:5.1f} max {ex[-1]:5.1f}"
          f"   |dy| mean {statistics.fmean(ey):5.2f} p90 {ey[int(.9*len(ey))]:5.1f} max {ey[-1]:5.1f}")
