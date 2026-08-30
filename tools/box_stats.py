"""Bound the lethal relative offsets per hostile category from live frames.

Any (player, enemy) pair that co-exists on a frame the player survives is a
non-lethal configuration; the gap in the observed distribution bounds the box.
"""
from __future__ import annotations
import argparse, importlib.util, sys
from collections import defaultdict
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

PW, PH = 16.0, 11.0
alive_dy = defaultdict(set)   # x-overlapping pairs on frames the player survives
alive_dx = defaultdict(set)   # y-overlapping pairs
from collections import Counter
overlaps = defaultdict(Counter)
for seed in [int(s) for s in a.seeds.split(",")]:
    env = ArtifactEnvironment(seed=seed)
    obs = env.reset(); tb = TemporalStateBuilder(); tb.reset()
    pol = mod.make_policy(); pol.reset(); prev = None
    frames = []
    for step in range(1, 100001):
        b = tb.update(obs, prev, action_meanings=env.action_meanings)
        act = pol.act(b); tr = env.step(act)
        frames.append(obs)
        obs = tr.observation; prev = act
        if tr.terminated: break
    # a frame is only evidence of survival if the player is still drawn 18
    # decisions later; the explosion freeze keeps the sprite for about 14
    alive_at = [bool(get(f, "Player")) for f in frames]
    for i, src in enumerate(frames):
        if not all(alive_at[i:i + 18]) or i + 18 > len(frames):
            continue
        p = get(src, "Player")[0]
        for e in src.objects:
            if e.category not in mod.HOSTILE: continue
            ox = p.x <= e.x + e.width and e.x <= p.x + PW
            oy = p.y <= e.y + e.height and e.y <= p.y + PH
            if ox and oy:
                overlaps[e.category][(round(e.x - p.x), round(e.y - p.y))] += 1
            if ox:
                alive_dy[e.category].add(round(e.y - p.y))
            if oy:
                alive_dx[e.category].add(round(e.x - p.x))
    env.close()
print("=== full box overlaps observed on surviving frames ===")
for cat in sorted(overlaps):
    items = sorted(overlaps[cat].items(), key=lambda kv: -kv[1])[:14]
    print(f"  {cat}: n={sum(overlaps[cat].values())} top (dx,dy):count -> {items}")
for cat in sorted(alive_dy):
    ys = sorted(alive_dy[cat])
    # find the gap around 0
    neg = [v for v in ys if v < 0]; pos = [v for v in ys if v > 0]
    print(f"{cat}: x-overlapping frames, dy survived in [{min(ys)},{max(ys)}]")
    print(f"    closest above player: {max(neg) if neg else None}   closest below: {min(pos) if pos else None}")
    print(f"    zero/near values present: {[v for v in ys if -14 <= v <= 14]}")
for cat in sorted(alive_dx):
    xs = sorted(alive_dx[cat])
    neg = [v for v in xs if v < 0]; pos = [v for v in xs if v > 0]
    print(f"{cat}: y-overlapping frames, dx closest left {max(neg) if neg else None}, right {min(pos) if pos else None}")
