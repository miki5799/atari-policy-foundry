"""Measure the fatal player rows for the surface patrol submarine."""
from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from seaquest_experiment.object_env import SearchEnvironment

def get(o,c): return [x for x in o.objects if x.category==c]
def P(o):
    p=get(o,"Player"); return p[0] if p else None

env = SearchEnvironment(seed=18, repeat_action_probability=0.0)
obs = env.reset()
# fast-forward until a SurfaceSubmarine exists: replay the lane planner
import importlib.util
spec = importlib.util.spec_from_file_location("pol", "policies/lane_planner.py")
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
from seaquest_experiment.temporal import TemporalStateBuilder
pol = mod.make_policy(); pol.reset()
tb = TemporalStateBuilder(); tb.reset(); prev=None
found=None
for step in range(1, 4000):
    b = tb.update(obs, prev, action_meanings=env.action_meanings)
    a = pol.act(b)
    tr = env.step(a); obs = tr.observation; prev = a
    ss = get(obs, "SurfaceSubmarine")
    p = P(obs)
    if ss and p and 60 <= ss[0].x <= 130 and p.y <= 70:
        found = (step, env.clone_state(), ss[0], p)
        break
    if tr.terminated: break
if not found:
    print("no state found"); sys.exit()
step, snap, ss, p = found
print("state at step", step, "sub", (ss.x, ss.y, ss.width, ss.height), "player", (p.x, p.y))

for target_y in (46, 50, 54, 58, 62, 66):
    env.restore_state(snap)
    o = env.step("NOOP").observation
    # move to target row, and to an x just left of the sub's path
    for _ in range(30):
        pl = P(o); s2 = get(o, "SurfaceSubmarine")
        if pl is None: break
        vy = "DOWN" if pl.y < target_y - 1 else ("UP" if pl.y > target_y + 1 else "")
        tx = (s2[0].x - 40) if s2 else 60
        vx = "RIGHT" if pl.x < tx - 2 else ("LEFT" if pl.x > tx + 2 else "")
        act = (vy + vx) or "NOOP"
        o = env.step(act).observation
    pl = P(o)
    if pl is None:
        print(f"  target {target_y}: died while positioning"); continue
    # now hold still and let the sub sweep past
    died = None
    for t in range(90):
        o = env.step("NOOP").observation
        q = P(o)
        s2 = get(o, "SurfaceSubmarine")
        if q is None:
            died = t; break
    print(f"  player y={pl.y:.0f} x={pl.x:.0f}: {'DIED after %d steps' % died if died is not None else 'survived sub pass'}")
env.close()
