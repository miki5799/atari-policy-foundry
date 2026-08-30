"""Replay a policy to a given step and dump the planner's internal safety view."""
from __future__ import annotations
import argparse, importlib.util, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from seaquest_experiment.object_env import ArtifactEnvironment
from seaquest_experiment.temporal import TemporalStateBuilder

ap = argparse.ArgumentParser()
ap.add_argument("--policy", required=True)
ap.add_argument("--seed", type=int, required=True)
ap.add_argument("--steps", required=True)
a = ap.parse_args()
want = {int(v) for v in a.steps.split(",")}
spec = importlib.util.spec_from_file_location("pol", a.policy)
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
pol = mod.make_policy(); pol.reset()
env = ArtifactEnvironment(seed=a.seed)
obs = env.reset(); tb = TemporalStateBuilder(); tb.reset(); prev = None
for step in range(1, max(want) + 1):
    belief = tb.update(obs, prev, action_meanings=env.action_meanings)
    act = pol.act(belief)
    if step in want:
        tracks = [t for t in belief["tracks"] if t["missed_steps"] == 0]
        p = next((t for t in tracks if t["category"] == "Player" and not t["hud"]), None)
        enemies = [mod._Enemy(t) for t in tracks if t["category"] in mod.HOSTILE and not t["hud"]]
        near = [e for e in enemies if abs(e.x - p["x"]) < 110 and abs(e.y - p["y"]) < 60]
        print(f"\nstep {step} P=({p['x']},{p['y']}) act={act}")
        for e in near:
            print(f"   {e.cat:16s} x={e.x:6.1f} y={e.y:6.1f} w={e.w:4.0f} h={e.h:4.0f} vx={e.vx:6.2f} vy={e.vy:6.2f}")
        d = pol._survivable_depths(p["x"], p["y"], near, mod.HORIZON)
        for i, (n, dx, dy) in enumerate(mod.MOVES):
            nx = mod._clampx(p["x"] + dx*mod.STEP); ny = mod._clampy(p["y"] + dy*mod.STEP)
            blk = [t for t in range(1, mod.HORIZON+1) if pol._cell_blocked(t, nx, ny, near)]
            print(f"   {n:10s} -> ({nx:5.0f},{ny:5.0f}) depth={d[i]} blocked_at={blk}")
    tr = env.step(act)
    obs = tr.observation; prev = act
    if tr.terminated: print("terminated at", step); break
env.close()
